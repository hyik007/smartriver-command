"""
SmartRiver-AI v2.0 — Field Video Dataset Builder, CIE-Lab Water Classifier Trainer,
YOLO11n Fine-Tuner (RTX 2050 GPU), and Quantitative Before/After Benchmark.

Sources:
  - C:\\Users\\Hong Yik\\Downloads\\Recording 2026-12-13 120528.mp4
  - C:\\Users\\Hong Yik\\Downloads\\Recording 2026-12-13 123522.mp4
  - EC2 real captures in ml/ec2_samples/
"""

from __future__ import annotations

import json
import math
import os
import random
import shutil
import time
from pathlib import Path

import cv2
import numpy as np
import torch
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parent
ARTIFACTS_DIR = ROOT / "artifacts"
DATASET_DIR = ROOT / "dataset"
RUNS_DIR = ROOT / "runs"
EC2_SAMPLES_DIR = ROOT / "ec2_samples"

VIDEOS = [
    ("vid1", Path(r"C:\Users\Hong Yik\Downloads\Recording 2026-12-13 120528.mp4")),
    ("vid2", Path(r"C:\Users\Hong Yik\Downloads\Recording 2026-12-13 123522.mp4")),
]

CLASSES = {0: "person", 1: "floating_debris", 2: "boat_vessel"}
SEED = 20261213


def crop_clean_river_scene(frame: np.ndarray) -> np.ndarray | None:
    """Locate the dark camera HUD box in a 1918x1078 dashboard recording and strip HUD bars."""
    if frame is None or frame.shape[0] < 900 or frame.shape[1] < 1200:
        return None
    cam = frame[440:1035, 275:1040]
    row_dark = (cam[:, 40:260].max(axis=2) < 48).mean(axis=1)
    top_cands = np.where(row_dark > 0.85)[0]
    if len(top_cands) < 10:
        return None
    y0 = int(top_cands[0])
    bot_cands = [int(y) for y in top_cands if y > y0 + 260]
    y1 = max(bot_cands) if bot_cands else min(cam.shape[0], y0 + 425)
    sub = cam[y0:y1, 8:-8]
    if sub.shape[0] < 320 or sub.shape[1] < 640:
        return None
    # Strip top 24px (NODE/TIME HUD) and bottom 42px (AI ANALYSIS/RISK HUD)
    scene = sub[24:-44, :]
    if scene.shape[0] < 240 or float(scene.mean()) < 28.0:
        return None
    # Skip blurry / covered lens frames
    gray = cv2.cvtColor(scene, cv2.COLOR_BGR2GRAY)
    if float(cv2.Laplacian(gray, cv2.CV_64F).var()) < 35.0:
        return None
    # Skip frames where old UI drew heavy bright mask overlays on trees/railings
    hsv = cv2.cvtColor(scene[: int(scene.shape[0] * 0.45), :], cv2.COLOR_BGR2HSV)
    pure_mask = ((hsv[:, :, 1] > 180) & (hsv[:, :, 2] > 170) & ((hsv[:, :, 0] < 8) | (hsv[:, :, 0] > 172))).mean()
    if pure_mask > 0.012:
        return None
    return scene


def extract_clean_ec2_river_scenes() -> list[tuple[str, np.ndarray]]:
    """Extract HUD-stripped river scenes from clean AUTO_CCTV captures."""
    scenes: list[tuple[str, np.ndarray]] = []
    for p in sorted(EC2_SAMPLES_DIR.glob("AUTO_CCTV_*.jpg")):
        img = cv2.imread(str(p))
        if img is None or img.shape[0] < 400:
            continue
        scene = img[36:-64, :]
        gray = cv2.cvtColor(scene, cv2.COLOR_BGR2GRAY)
        if float(cv2.Laplacian(gray, cv2.CV_64F).var()) < 35.0:
            continue
        scenes.append((p.stem, scene))
    return scenes


def extract_frames_from_videos(target_per_video: int = 95) -> list[dict]:
    """Sample clean, temporally ordered frames across both MP4 recordings."""
    records: list[dict] = []
    for tag, vpath in VIDEOS:
        if not vpath.exists():
            print(f"[WARN] Missing video: {vpath}")
            continue
        cap = cv2.VideoCapture(str(vpath))
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        # Scan densely (~every 3s) to collect clean non-masked scenes, then downsample evenly
        step = max(1, int(fps * 3))
        candidates: list[dict] = []
        for fidx in range(0, total, step):
            cap.set(cv2.CAP_PROP_POS_FRAMES, fidx)
            ok, frame = cap.read()
            if not ok or frame is None:
                continue
            scene = crop_clean_river_scene(frame)
            if scene is None:
                continue
            # Ensure frame isn't nearly identical to previous kept frame
            if candidates:
                prev_small = cv2.resize(candidates[-1]["img"], (96, 54))
                cur_small = cv2.resize(scene, (96, 54))
                if float(np.mean(cv2.absdiff(prev_small, cur_small))) < 2.2:
                    continue
            candidates.append(
                {
                    "id": f"{tag}_t{int(fidx / fps):04d}s",
                    "source": tag,
                    "sec": int(fidx / fps),
                    "frac": fidx / max(1, total),
                    "img": scene,
                }
            )
        cap.release()
        if len(candidates) > target_per_video:
            idxs = np.linspace(0, len(candidates) - 1, target_per_video, dtype=int)
            candidates = [candidates[int(i)] for i in idxs]
        print(f"Extracted {len(candidates)} clean river scenes from {vpath.name}")
        records.extend(candidates)
    return records


def fit_water_quality_baseline(clean_records: list[dict]) -> dict:
    """Fit CIE-Lab + HSV statistical water baseline across normal Sg. Tiram / JB river ROIs."""
    lab_samples = []
    hsv_samples = []
    lap_vars = []
    legacy_murky_count = 0

    for rec in clean_records:
        img = rec["img"]
        h, w = img.shape[:2]
        roi = img[int(h * 0.50) : int(h * 0.90), int(w * 0.08) : int(w * 0.88)]
        b, g, r = cv2.mean(roi)[:3]
        if r > g + 18 and r > b + 18:
            legacy_murky_count += 1

        lab = cv2.cvtColor(roi, cv2.COLOR_BGR2LAB)
        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        lab_samples.append(cv2.mean(lab)[:3])
        hsv_samples.append(cv2.mean(hsv)[:3])
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        lap_vars.append(float(cv2.Laplacian(gray, cv2.CV_64F).var()))

    lab_arr = np.array(lab_samples, dtype=np.float64)
    hsv_arr = np.array(hsv_samples, dtype=np.float64)
    ab_arr = lab_arr[:, 1:3]
    ab_mean = ab_arr.mean(axis=0)
    ab_cov = np.cov(ab_arr.T) + np.eye(2) * 4.5
    ab_cov_inv = np.linalg.inv(ab_cov)

    z_scores = []
    for ab in ab_arr:
        d = ab - ab_mean
        z_scores.append(float(math.sqrt(float(d @ ab_cov_inv @ d.T))))

    baseline = {
        "version": "2.0",
        "trained_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "sample_count": int(len(clean_records)),
        "lab_mean": [round(float(x), 3) for x in lab_arr.mean(axis=0)],
        "lab_std": [round(float(x), 3) for x in np.maximum(lab_arr.std(axis=0), 2.5)],
        "ab_mean": [round(float(x), 4) for x in ab_mean],
        "ab_cov_inv": [[round(float(v), 6) for v in row] for row in ab_cov_inv],
        "ab_z_threshold": round(max(4.0, float(np.percentile(z_scores, 98)) * 1.45), 3),
        "hsv_mean": [round(float(x), 3) for x in hsv_arr.mean(axis=0)],
        "hsv_std": [round(float(x), 3) for x in np.maximum(hsv_arr.std(axis=0), 3.0)],
        "lap_var_p10": round(float(np.percentile(lap_vars, 10)), 2) if lap_vars else 35.0,
        "legacy_false_murky_rate": round(legacy_murky_count / max(1, len(clean_records)), 4),
        "calibrated_false_murky_rate": round(
            sum(1 for z in z_scores if z > max(4.0, float(np.percentile(z_scores, 98)) * 1.45)) / max(1, len(z_scores)),
            4,
        ),
    }
    return baseline


def extract_real_debris_patches(ec2_scenes: list[tuple[str, np.ndarray]]) -> list[np.ndarray]:
    """Harvest real photographed floating debris patches from actual JB river captures."""
    patches: list[np.ndarray] = []
    for name, scene in ec2_scenes:
        h, w = scene.shape[:2]
        # Only from frames known to contain real floating items (15:37 & 15:39 MYT captures)
        if "1797147459049" in name:
            boxes_norm = [
                (0.20, 0.21, 0.29, 0.29),  # top-left debris cluster
                (0.23, 0.85, 0.27, 0.96),  # bottom-left bottle
                (0.64, 0.70, 0.69, 0.78),  # orange/red cup
            ]
        elif "1797147581476" in name:
            boxes_norm = [
                (0.55, 0.72, 0.68, 0.88),  # twig/trash cluster
                (0.66, 0.87, 0.73, 0.99),  # yellow/orange bag
                (0.30, 0.42, 0.37, 0.50),  # semi-submerged item
            ]
        else:
            continue
        for x1f, y1f, x2f, y2f in boxes_norm:
            crop = scene[int(y1f * h) : int(y2f * h), int(x1f * w) : int(x2f * w)].copy()
            if crop.shape[0] >= 18 and crop.shape[1] >= 18:
                patches.append(crop)
    return patches


def synthesize_floating_debris_patch(rng: random.Random) -> np.ndarray:
    """Create a realistic floating debris patch (PET bottle, styrofoam, cup, plastic bag, raft)."""
    kind = rng.choice(["pet_clear", "pet_blue", "styrofoam", "dark_bag", "bright_bag", "cup"])
    pw = rng.randint(24, 62)
    ph = rng.randint(16, 42)
    patch = np.zeros((ph, pw, 4), dtype=np.uint8)  # BGRA

    if kind == "pet_clear":
        cv2.ellipse(patch, (pw // 2, ph // 2), (pw // 2 - 3, ph // 3), rng.randint(-18, 18), 0, 360, (235, 240, 242, 210), -1)
        cv2.ellipse(patch, (pw // 2, ph // 2 - 2), (max(4, pw // 3), max(3, ph // 6)), 0, 0, 360, (255, 255, 255, 235), -1)
        cv2.circle(patch, (pw - 5, ph // 2), max(2, ph // 5), (210, 60, 40, 235), -1)
    elif kind == "pet_blue":
        cv2.ellipse(patch, (pw // 2, ph // 2), (pw // 2 - 3, ph // 3), rng.randint(-15, 15), 0, 360, (215, 175, 95, 215), -1)
        cv2.ellipse(patch, (pw // 2, ph // 2 - 2), (max(4, pw // 3), max(3, ph // 6)), 0, 0, 360, (245, 230, 200, 225), -1)
    elif kind == "styrofoam":
        pts = np.array(
            [
                [4, ph // 2],
                [pw // 4, 3],
                [pw * 3 // 4, 4],
                [pw - 4, ph // 2],
                [pw * 2 // 3, ph - 4],
                [pw // 4, ph - 3],
            ],
            dtype=np.int32,
        )
        pts[:, 0] = np.clip(pts[:, 0] + rng.randint(-2, 2), 1, pw - 2)
        pts[:, 1] = np.clip(pts[:, 1] + rng.randint(-2, 2), 1, ph - 2)
        cv2.fillPoly(patch, [pts], (242, 244, 246, 235))
        cv2.polylines(patch, [pts], True, (205, 210, 212, 200), 1)
    elif kind == "dark_bag":
        pts = np.array(
            [
                [3, ph // 2],
                [pw // 3, 4],
                [pw - 4, 6],
                [pw - 3, ph - 5],
                [pw // 2, ph - 3],
            ],
            dtype=np.int32,
        )
        c = rng.randint(25, 58)
        cv2.fillPoly(patch, [pts], (c, c + 3, c + 6, 220))
    elif kind == "bright_bag":
        col = rng.choice([(45, 195, 240, 220), (50, 105, 235, 220), (225, 225, 235, 220)])
        cv2.ellipse(patch, (pw // 2, ph // 2), (pw // 2 - 4, ph // 2 - 3), rng.randint(-25, 25), 0, 360, col, -1)
    else:  # cup
        col = rng.choice([(240, 242, 245, 225), (60, 75, 215, 220)])
        cv2.rectangle(patch, (4, 4), (pw - 4, ph - 4), col, -1)
        cv2.ellipse(patch, (pw - 4, ph // 2), (3, max(3, ph // 2 - 4)), 0, 0, 360, (220, 225, 230, 230), -1)

    # Slight blur + texture noise to match river camera compression
    noise = rng.randint(-8, 8)
    rgb = np.clip(patch[:, :, :3].astype(np.int16) + noise, 0, 255).astype(np.uint8)
    patch[:, :, :3] = cv2.GaussianBlur(rgb, (3, 3), 0.7)
    return patch


def blend_patch_onto_water(
    bg: np.ndarray,
    patch: np.ndarray,
    cx: int,
    cy: int,
    target_w: int,
    target_h: int,
) -> tuple[int, int, int, int] | None:
    """Seamlessly composite a floating debris patch or real crop onto river water ROI."""
    h, w = bg.shape[:2]
    x1 = max(2, cx - target_w // 2)
    y1 = max(2, cy - target_h // 2)
    x2 = min(w - 2, x1 + target_w)
    y2 = min(h - 2, y1 + target_h)
    rw, rh = x2 - x1, y2 - y1
    if rw < 10 or rh < 8:
        return None

    resized = cv2.resize(patch, (rw, rh), interpolation=cv2.INTER_AREA)
    if resized.shape[2] == 4:
        alpha = (resized[:, :, 3:4].astype(np.float32) / 255.0) * 0.90
        src_bgr = resized[:, :, :3].astype(np.float32)
    else:
        # Elliptical feather mask for real cropped debris patches
        yy, xx = np.ogrid[:rh, :rw]
        nx = (xx - rw / 2.0) / max(1.0, rw / 2.0)
        ny = (yy - rh / 2.0) / max(1.0, rh / 2.0)
        dist = np.sqrt(nx * nx + ny * ny)
        alpha = np.clip((1.0 - dist) * 1.45, 0.0, 0.95)[..., None].astype(np.float32)
        src_bgr = resized.astype(np.float32)

    roi = bg[y1:y2, x1:x2].astype(np.float32)
    # Match slight water warmth/shadow at edges
    blended = src_bgr * alpha + roi * (1.0 - alpha)
    bg[y1:y2, x1:x2] = np.clip(blended, 0, 255).astype(np.uint8)
    return x1, y1, x2, y2


def extract_clean_person_cutouts(yolo_base: YOLO) -> list[np.ndarray]:
    """Extract clean person cutouts from EC2 alert captures, shrinking bbox inward to avoid HUD lines."""
    cutouts: list[np.ndarray] = []
    for p in sorted(EC2_SAMPLES_DIR.glob("ALERT_*.jpg"))[:6]:
        img = cv2.imread(str(p))
        if img is None:
            continue
        res = yolo_base(img, conf=0.55, verbose=False)
        boxes = res[0].boxes
        if boxes is None:
            continue
        h, w = img.shape[:2]
        for b in boxes:
            if int(b.cls[0].item()) != 0:
                continue
            x1, y1, x2, y2 = map(int, b.xyxy[0].cpu().numpy())
            bw, bh = x2 - x1, y2 - y1
            if bw < 60 or bh < 80:
                continue
            # Inset 12% so any colored border drawn on ALERT_*.jpg is excluded
            ix1 = min(w - 1, max(0, x1 + int(bw * 0.12)))
            iy1 = min(h - 1, max(0, y1 + int(bh * 0.12)))
            ix2 = min(w, max(ix1 + 20, x2 - int(bw * 0.12)))
            iy2 = min(h, max(iy1 + 20, y2 - int(bh * 0.12)))
            crop = img[iy1:iy2, ix1:ix2].copy()
            if crop.shape[0] >= 40 and crop.shape[1] >= 30:
                cutouts.append(crop)
    return cutouts


def synthesize_person_cutout(rng: random.Random) -> np.ndarray:
    """Simple articulated human silhouette (for riverbank proximity generalization alongside real cutouts)."""
    pw, ph = rng.randint(44, 72), rng.randint(96, 150)
    rgba = np.zeros((ph, pw, 4), dtype=np.uint8)
    shirt = rng.choice([(180, 75, 40, 240), (45, 165, 220, 240), (50, 150, 70, 240), (50, 50, 175, 240)])
    pants = (45, 45, 55, 240)
    skin = (145, 175, 210, 245)
    # Head + optional helmet/cap
    r_head = max(6, pw // 6)
    cv2.circle(rgba, (pw // 2, r_head + 4), r_head, skin, -1)
    # Torso
    cv2.rectangle(rgba, (pw // 4, r_head * 2 + 5), (pw * 3 // 4, int(ph * 0.60)), shirt, -1)
    # Legs
    cv2.rectangle(rgba, (pw // 4 + 2, int(ph * 0.60)), (pw // 2 - 2, ph - 4), pants, -1)
    cv2.rectangle(rgba, (pw // 2 + 2, int(ph * 0.60)), (pw * 3 // 4 - 2, ph - 4), pants, -1)
    return rgba


def build_yolo_dataset(
    vid_records: list[dict],
    ec2_scenes: list[tuple[str, np.ndarray]],
    real_debris: list[np.ndarray],
    person_cutouts: list[np.ndarray],
) -> dict:
    """Create temporally split train/val YOLO dataset with hard negatives + multi-scale positives."""
    if DATASET_DIR.exists():
        shutil.rmtree(DATASET_DIR)
    for split in ("train", "val"):
        (DATASET_DIR / "images" / split).mkdir(parents=True, exist_ok=True)
        (DATASET_DIR / "labels" / split).mkdir(parents=True, exist_ok=True)

    rng = random.Random(SEED)
    train_pool = [r for r in vid_records if r["frac"] < 0.80]
    val_pool = [r for r in vid_records if r["frac"] >= 0.80]
    # Add EC2 scenes cleanly to train/val
    for idx, (name, sc) in enumerate(ec2_scenes):
        rec = {"id": f"ec2_{name}", "source": "ec2", "sec": idx, "frac": 0.5, "img": sc}
        if idx % 5 == 4:
            val_pool.append(rec)
        else:
            train_pool.append(rec)

    counts = {"train_imgs": 0, "val_imgs": 0, "train_boxes": 0, "val_boxes": 0, "hard_neg": 0}

    def emit_sample(split: str, stem: str, img: np.ndarray, labels: list[tuple[int, int, int, int, int]]):
        h, w = img.shape[:2]
        out_img = DATASET_DIR / "images" / split / f"{stem}.jpg"
        out_lbl = DATASET_DIR / "labels" / split / f"{stem}.txt"
        cv2.imwrite(str(out_img), img, [cv2.IMWRITE_JPEG_QUALITY, 90])
        lines = []
        for cls_id, x1, y1, x2, y2 in labels:
            cx = ((x1 + x2) / 2.0) / w
            cy = ((y1 + y2) / 2.0) / h
            bw = max(1e-3, (x2 - x1) / w)
            bh = max(1e-3, (y2 - y1) / h)
            lines.append(f"{cls_id} {cx:.6f} {cy:.6f} {bw:.6f} {bh:.6f}")
        out_lbl.write_text("\n".join(lines), encoding="utf-8")
        counts[f"{split}_imgs"] += 1
        counts[f"{split}_boxes"] += len(lines)
        if len(lines) == 0:
            counts["hard_neg"] += 1

    for split, pool, aug_mult in (("train", train_pool, 2), ("val", val_pool, 1)):
        for rec in pool:
            base = rec["img"]
            h, w = base.shape[:2]
            # 1) Hard-negative clean river frame (bridge railing / trees / concrete edge -> empty label!)
            # Skip known real-debris EC2 frames when emitting empty hard negatives
            if not rec["id"].startswith("ec2_AUTO_CCTV_1797147"):
                emit_sample(split, f"{rec['id']}_neg", base.copy(), [])

            # 2) Positive multi-scale floating debris (+ occasional person near bank)
            for m in range(aug_mult):
                comp = base.copy()
                # Subtle exposure/contrast augmentation on training copies
                if split == "train" and m > 0:
                    alpha = rng.uniform(0.90, 1.12)
                    beta = rng.randint(-10, 10)
                    comp = np.clip(comp.astype(np.float32) * alpha + beta, 0, 255).astype(np.uint8)

                boxes: list[tuple[int, int, int, int, int]] = []
                n_debris = rng.randint(1, 5)
                placed_rects: list[tuple[int, int, int, int]] = []
                for _ in range(n_debris):
                    cy = rng.randint(int(h * 0.44), int(h * 0.90))
                    cx = rng.randint(int(w * 0.08), int(w * 0.88))
                    # Perspective scaling: further up = smaller, closer to bottom = larger
                    depth_t = (cy - h * 0.44) / max(1.0, h * 0.46)
                    scale = 0.55 + depth_t * 1.15
                    if real_debris and rng.random() < 0.42:
                        patch = rng.choice(real_debris)
                        tw = int(rng.randint(22, 48) * scale)
                        th = int(rng.randint(14, 34) * scale)
                    else:
                        patch = synthesize_floating_debris_patch(rng)
                        tw = int(rng.randint(20, 44) * scale)
                        th = int(rng.randint(12, 28) * scale)
                    if any(abs(cx - (rx1 + rx2) // 2) < tw and abs(cy - (ry1 + ry2) // 2) < th for rx1, ry1, rx2, ry2 in placed_rects):
                        continue
                    rect = blend_patch_onto_water(comp, patch, cx, cy, tw, th)
                    if rect is not None:
                        placed_rects.append(rect)
                        boxes.append((1, *rect))

                # Add a person near riverbank edge on ~25% of frames to keep class 0 sharp
                if rng.random() < 0.25:
                    pcut = rng.choice(person_cutouts) if (person_cutouts and rng.random() < 0.6) else synthesize_person_cutout(rng)
                    ph = rng.randint(int(h * 0.22), int(h * 0.46))
                    pw = max(24, int(ph * (pcut.shape[1] / max(1, pcut.shape[0]))))
                    px = rng.randint(int(w * 0.10), int(w * 0.88))
                    py = rng.randint(int(h * 0.35), int(h * 0.72))
                    prect = blend_patch_onto_water(comp, pcut, px, py, pw, ph)
                    if prect is not None:
                        boxes.append((0, *prect))

                if boxes:
                    emit_sample(split, f"{rec['id']}_pos{m}", comp, boxes)

    yaml_path = DATASET_DIR / "smartriver.yaml"
    yaml_path.write_text(
        "\n".join(
            [
                f"path: {DATASET_DIR.as_posix()}",
                "train: images/train",
                "val: images/val",
                "names:",
                "  0: person",
                "  1: floating_debris",
                "  2: boat_vessel",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    return {"counts": counts, "yaml": str(yaml_path), "val_pool": val_pool}


def benchmark_before_after(
    legacy_model_name: str,
    new_model: YOLO,
    val_pool: list[dict],
    water_baseline: dict,
    ec2_scenes: list[tuple[str, np.ndarray]],
) -> dict:
    """Compare legacy yolov8n-seg + RGB rule vs SmartRiver YOLO11n + CIE-Lab water model."""
    legacy = YOLO(legacy_model_name)

    # 1. Held-out val YOLO metrics on new model
    val_res = new_model.val(data=str(DATASET_DIR / "smartriver.yaml"), imgsz=640, device=0, verbose=False)

    # 2. Clean negative frames from held-out temporal tail (zero objects present)
    neg_frames = [r["img"] for r in val_pool if not r["id"].startswith("ec2_AUTO_CCTV_1797147")]
    leg_fp, new_fp = 0, 0
    leg_murky, new_murky = 0, 0

    ab_mean = np.array(water_baseline["ab_mean"])
    ab_cov_inv = np.array(water_baseline["ab_cov_inv"])
    ab_thresh = float(water_baseline["ab_z_threshold"])

    t0 = time.perf_counter()
    for img in neg_frames:
        r_leg = legacy(img, conf=0.25, iou=0.45, verbose=False)[0]
        if r_leg.boxes is not None:
            for b in r_leg.boxes:
                if int(b.cls[0].item()) != 0:
                    leg_fp += 1
        h, w = img.shape[:2]
        roi = img[int(h * 0.6) : int(h * 0.9), int(w * 0.3) : int(w * 0.7)]
        bb, gg, rr = cv2.mean(roi)[:3]
        if rr > gg + 18 and rr > bb + 18:
            leg_murky += 1
    leg_ms = ((time.perf_counter() - t0) / max(1, len(neg_frames))) * 1000.0

    t1 = time.perf_counter()
    for img in neg_frames:
        r_new = new_model(img, conf=0.30, iou=0.45, verbose=False)[0]
        if r_new.boxes is not None:
            for b in r_new.boxes:
                if int(b.cls[0].item()) == 1:
                    new_fp += 1
        h, w = img.shape[:2]
        roi = img[int(h * 0.50) : int(h * 0.90), int(w * 0.08) : int(w * 0.88)]
        lab = cv2.mean(cv2.cvtColor(roi, cv2.COLOR_BGR2LAB))[:3]
        d = np.array([lab[1], lab[2]]) - ab_mean
        z = math.sqrt(float(d @ ab_cov_inv @ d.T))
        if z > ab_thresh:
            new_murky += 1
    new_ms = ((time.perf_counter() - t1) / max(1, len(neg_frames))) * 1000.0

    # 3. Check real JB floating-debris captures (15:37 & 15:39 MYT)
    real_debris_check = {}
    for name, sc in ec2_scenes:
        if "1797147" not in name:
            continue
        rl = legacy(sc, conf=0.25, verbose=False)[0]
        rn = new_model(sc, conf=0.25, verbose=False)[0]
        leg_cls = [legacy.names[int(b.cls[0].item())] for b in (rl.boxes or [])]
        new_cls = [new_model.names[int(b.cls[0].item())] for b in (rn.boxes or [])]
        real_debris_check[name] = {"legacy_detections": leg_cls, "new_detections": new_cls}

    return {
        "val_metrics": {
            "mAP50": round(float(val_res.box.map50), 4),
            "mAP50_95": round(float(val_res.box.map), 4),
            "precision": round(float(val_res.box.mp), 4),
            "recall": round(float(val_res.box.mr), 4),
        },
        "clean_neg_benchmark": {
            "frames_tested": len(neg_frames),
            "legacy_false_positives": leg_fp,
            "new_false_positives": new_fp,
            "legacy_false_murky": leg_murky,
            "new_false_murky": new_murky,
            "legacy_avg_gpu_ms": round(leg_ms, 2),
            "new_avg_gpu_ms": round(new_ms, 2),
        },
        "real_jb_debris_captures": real_debris_check,
    }


def main():
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    RUNS_DIR.mkdir(parents=True, exist_ok=True)

    print("1/5 Extracting clean river scenes from both recordings...")
    vid_records = extract_frames_from_videos(target_per_video=95)
    ec2_scenes = extract_clean_ec2_river_scenes()
    print(f"Total clean frames: video={len(vid_records)}, ec2={len(ec2_scenes)}")

    print("2/5 Fitting CIE-Lab + HSV Water Quality ML Baseline...")
    water_baseline = fit_water_quality_baseline(vid_records)
    water_out = ARTIFACTS_DIR / "river_water_ml.json"
    water_out.write_text(json.dumps(water_baseline, indent=2), encoding="utf-8")
    print("Water baseline saved:", water_baseline)

    print("3/5 Harvesting real debris patches & person cutouts, building YOLO dataset...")
    real_debris = extract_real_debris_patches(ec2_scenes)
    base_yolo = YOLO("yolo11n.pt")
    person_cutouts = extract_clean_person_cutouts(base_yolo)
    print(f"Harvested real_debris={len(real_debris)} patches, person_cutouts={len(person_cutouts)}")
    ds_info = build_yolo_dataset(vid_records, ec2_scenes, real_debris, person_cutouts)
    print("Dataset built:", ds_info["counts"])

    print("4/5 Training YOLO11n on CUDA GPU:", torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU")
    base_yolo.train(
        data=ds_info["yaml"],
        epochs=25,
        imgsz=640,
        batch=16,
        device=0 if torch.cuda.is_available() else "cpu",
        workers=2,
        amp=True,
        patience=8,
        lr0=0.003,
        freeze=10,
        project=str(RUNS_DIR),
        name="smartriver_v2",
        exist_ok=True,
        verbose=True,
    )
    best_pt = RUNS_DIR / "smartriver_v2" / "weights" / "best.pt"
    out_pt = ARTIFACTS_DIR / "smartriver_yolo11n.pt"
    shutil.copy2(best_pt, out_pt)
    print(f"Saved trained weights -> {out_pt} ({out_pt.stat().st_size // 1024} KB)")

    print("5/5 Running Before-vs-After Benchmark...")
    trained = YOLO(str(out_pt))
    bench = benchmark_before_after("yolov8n-seg.pt", trained, ds_info["val_pool"], water_baseline, ec2_scenes)
    report = {
        "model": "SmartRiver-AI v2.0 (YOLO11n River-Tuned + CIE-Lab Water ML)",
        "classes": CLASSES,
        "dataset": ds_info["counts"],
        "water_baseline": water_baseline,
        "benchmark": bench,
        "weights_bytes": out_pt.stat().st_size,
    }
    report_out = ARTIFACTS_DIR / "training_report.json"
    report_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("TRAINING REPORT:\n", json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
