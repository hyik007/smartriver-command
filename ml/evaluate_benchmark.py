#!/usr/bin/env python3
"""
SmartRiver Command — Reproducible Benchmark & Evaluation CLI

Supports three modes:
  1. Zero-dataset synthetic smoke verification (pure Python stdlib):
     python ml/evaluate_benchmark.py --synthetic-smoke --out benchmark_report.json

  2. Public sample-frames evaluation on bundled Johor riverbank photos (Pillow or OpenCV):
     python ml/evaluate_benchmark.py --sample-frames --out sample_frames_report.json

  3. Full dataset evaluation (Ultralytics YOLO11n + clean-water false-positive sweep):
     python ml/evaluate_benchmark.py --weights weights/smartriver_yolo11n.pt --data dataset.yaml
"""

from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SAMPLE_EVIDENCE_DIR = REPO_ROOT / "assets" / "evidence"
PUBLIC_RIVER_SAMPLES = [
    ("sungai_johor_clean_baseline", "ai-sungai-johor-safe.jpg", "NORMAL"),
    ("sungai_skudai_elevated_frame", "ai-sungai-skudai-elevated.jpg", "NORMAL"),
    ("sungai_johor_jetty_field", "field-sungai-johor-jetty-rig.jpg", "NORMAL"),
    ("sungai_skudai_field_rig", "field-station-sungai-skudai.jpg", "NORMAL"),
]


def clamp_pct(value: float) -> int:
    if not math.isfinite(value):
        return 0
    return max(0, min(100, int(round(value))))


def pure_max_risk(
    debris_count: int = 0,
    gas_ppm: float = 0.0,
    dust_mg_m3: float = 0.0,
    water_delta_e: float = 0.0,
    temp_c: float = 0.0,
    tamper: bool = False,
) -> dict[str, Any]:
    s_trash = clamp_pct(max(0, debris_count) * 10.0)
    s_gas = clamp_pct(((max(0.0, gas_ppm) - 300.0) / 1200.0) * 100.0)
    s_dust = clamp_pct((max(0.0, dust_mg_m3) / 0.5) * 100.0)
    s_water = 100 if water_delta_e >= 30.0 else clamp_pct((max(0.0, water_delta_e) / 30.0) * 100.0)
    s_heat = clamp_pct(((temp_c - 34.0) / 16.0) * 100.0)
    s_tamper = 100 if tamper else 0

    breakdown = {
        "trash": s_trash,
        "gas": s_gas,
        "dust": s_dust,
        "water_color": s_water,
        "heat": s_heat,
        "tamper": s_tamper,
    }
    score = max(breakdown.values())
    tier = "CRITICAL" if score >= 70 else "ELEVATED" if score >= 40 else "SAFE"
    return {"score": score, "tier": tier, "breakdown": breakdown}


def rgb_to_cie_lab(r_255: float, g_255: float, b_255: float) -> tuple[float, float, float]:
    """Convert sRGB (0..255) to D65 CIE-Lab (L* 0..100, a*, b*) using pure stdlib math."""
    def lin(c: float) -> float:
        u = max(0.0, min(1.0, c / 255.0))
        return u / 12.92 if u <= 0.04045 else ((u + 0.055) / 1.055) ** 2.4

    r, g, b = lin(r_255), lin(g_255), lin(b_255)
    x = (r * 0.4124564 + g * 0.3575761 + b * 0.1804375) / 0.95047
    y = (r * 0.2126729 + g * 0.7151522 + b * 0.0721750) / 1.00000
    z = (r * 0.0193339 + g * 0.1191920 + b * 0.9503041) / 1.08883

    def f(t: float) -> float:
        return t ** (1.0 / 3.0) if t > 0.008856 else (7.787 * t) + (16.0 / 116.0)

    fx, fy, fz = f(x), f(y), f(z)
    return (116.0 * fy - 16.0, 500.0 * (fx - fy), 200.0 * (fy - fz))


def cie_lab_delta_e(sample_lab: tuple[float, float, float], baseline_lab: tuple[float, float, float]) -> float:
    return math.sqrt(
        (sample_lab[0] - baseline_lab[0]) ** 2
        + (sample_lab[1] - baseline_lab[1]) ** 2
        + (sample_lab[2] - baseline_lab[2]) ** 2
    )


def classify_water_lab(sample_lab: tuple[float, float, float], baseline_lab: tuple[float, float, float]) -> dict[str, Any]:
    delta_e = cie_lab_delta_e(sample_lab, baseline_lab)
    l_star = sample_lab[0]
    if l_star < 55.0 and delta_e >= 30.0:
        label = "OIL / DARK EFFLUENT"
    elif delta_e >= 30.0:
        label = "DISCOLORED / TURBID"
    else:
        label = "NORMAL"
    return {"label": label, "l_star": round(l_star, 2), "delta_e": round(delta_e, 2)}


def extract_water_roi_rgb(image_path: Path) -> tuple[float, float, float, int, int]:
    """Extract mean RGB from the lower-center river water ROI (y: 52%..84%, x: 20%..80%)."""
    try:
        from PIL import Image  # type: ignore

        with Image.open(image_path) as im:
            rgb = im.convert("RGB")
            w, h = rgb.size
            roi = rgb.crop((int(w * 0.20), int(h * 0.52), int(w * 0.80), int(h * 0.84)))
            roi = roi.resize((64, 36))
            pixels = list(roi.get_flattened_data() if hasattr(roi, "get_flattened_data") else roi.getdata())
            n = max(1, len(pixels))
            r_mean = sum(p[0] for p in pixels) / n
            g_mean = sum(p[1] for p in pixels) / n
            b_mean = sum(p[2] for p in pixels) / n
            return r_mean, g_mean, b_mean, w, h
    except ImportError:
        import cv2  # type: ignore

        img = cv2.imread(str(image_path))
        if img is None:
            raise RuntimeError(f"Could not decode image {image_path}")
        h, w = img.shape[:2]
        roi = img[int(h * 0.52) : int(h * 0.84), int(w * 0.20) : int(w * 0.80)]
        b_mean, g_mean, r_mean = [float(v) for v in roi.mean(axis=(0, 1))]
        return r_mean, g_mean, b_mean, w, h


def run_sample_frames_eval() -> dict[str, Any]:
    """Evaluate CIE-Lab water consistency across real bundled Johor river photos."""
    t0 = time.perf_counter()
    samples_lab: list[tuple[str, str, str, tuple[float, float, float], tuple[int, int]]] = []
    for case_name, filename, expected in PUBLIC_RIVER_SAMPLES:
        fp = SAMPLE_EVIDENCE_DIR / filename
        if not fp.exists():
            raise FileNotFoundError(f"Missing public sample frame: {fp}")
        r, g, b, w, h = extract_water_roi_rgb(fp)
        lab = rgb_to_cie_lab(r, g, b)
        samples_lab.append((case_name, filename, expected, lab, (w, h)))

    # Anchor baseline on the clean Sungai Johor riverbank reference frame
    baseline_lab = samples_lab[0][3]
    results = []
    false_murky = 0
    for case_name, filename, expected, lab, (w, h) in samples_lab:
        res = classify_water_lab(lab, baseline_lab)
        passed = res["label"] == expected
        if not passed:
            false_murky += 1
        results.append(
            {
                "case": case_name,
                "file": f"assets/evidence/{filename}",
                "resolution": f"{w}x{h}",
                "expected": expected,
                **res,
                "passed": passed,
            }
        )

    elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
    report = {
        "mode": "sample-frames",
        "elapsed_ms": elapsed_ms,
        "frames_evaluated": len(results),
        "false_murky_count": false_murky,
        "false_murky_rate": round(false_murky / max(1, len(results)), 4),
        "baseline_lab": [round(v, 2) for v in baseline_lab],
        "results": results,
    }
    assert false_murky == 0, f"Unexpected false murky detections on clean sample frames: {results}"
    return report


def run_synthetic_smoke() -> dict[str, Any]:
    t0 = time.perf_counter()
    baseline = (68.5, 2.1, 14.2)
    water_cases = [
        ("clean_johor_sun", (67.2, 2.8, 15.0), "NORMAL"),
        ("clean_johor_cloud", (64.0, 1.5, 11.8), "NORMAL"),
        ("dark_oil_sludge", (32.0, 0.5, 3.0), "OIL / DARK EFFLUENT"),
        ("bright_silt_plume", (78.0, 14.0, 42.5), "DISCOLORED / TURBID"),
    ]
    water_results = []
    for name, lab, expected in water_cases:
        res = classify_water_lab(lab, baseline)
        passed = res["label"] == expected
        water_results.append({"case": name, "expected": expected, **res, "passed": passed})
        assert passed, f"Water case {name} failed: got {res['label']}, expected {expected}"

    proof_cases = [
        ("floating_trash_pile", dict(debris_count=10), 100, "CRITICAL"),
        ("dark_oil_sludge", dict(water_delta_e=35.0), 100, "CRITICAL"),
        ("toxic_gas_spike", dict(gas_ppm=1550.0), 100, "CRITICAL"),
        ("optical_smoke_spike", dict(dust_mg_m3=0.50), 100, "CRITICAL"),
        ("extreme_heat_fire", dict(temp_c=46.0), 75, "CRITICAL"),
        ("hot_afternoon_sun", dict(temp_c=37.0), 19, "SAFE"),
        ("sungai_skudai_case", dict(debris_count=5, gas_ppm=612.0), 50, "ELEVATED"),
        ("camera_tamper", dict(tamper=True), 100, "CRITICAL"),
    ]
    risk_results = []
    for name, kwargs, exp_score, exp_tier in proof_cases:
        res = pure_max_risk(**kwargs)
        passed = res["score"] == exp_score and res["tier"] == exp_tier
        risk_results.append({"case": name, "expected_score": exp_score, "expected_tier": exp_tier, **res, "passed": passed})
        assert passed, f"Risk case {name} failed: got {res}, expected {exp_score} {exp_tier}"

    elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
    return {
        "mode": "synthetic-smoke",
        "elapsed_ms": elapsed_ms,
        "water_classifier_passed": len(water_results),
        "pure_max_cases_passed": len(risk_results),
        "water_results": water_results,
        "risk_results": risk_results,
    }


def run_yolo_eval(weights: Path, data_yaml: Path, clean_water_dir: Path | None) -> dict[str, Any]:
    try:
        from ultralytics import YOLO  # type: ignore
    except ImportError as exc:
        raise SystemExit(
            "Ultralytics is not installed. Install Python ML dependencies or run --synthetic-smoke / --sample-frames."
        ) from exc

    model = YOLO(str(weights))
    metrics = model.val(data=str(data_yaml), verbose=False)
    report: dict[str, Any] = {
        "mode": "yolo-val",
        "weights": str(weights),
        "data": str(data_yaml),
        "map50": round(float(metrics.box.map50), 5),
        "map50_95": round(float(metrics.box.map), 5),
        "precision": round(float(metrics.box.mp), 5),
        "recall": round(float(metrics.box.mr), 5),
    }

    if clean_water_dir and clean_water_dir.exists():
        imgs = [p for p in clean_water_dir.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png"}]
        false_positives = 0
        for img in imgs:
            preds = model.predict(str(img), conf=0.35, verbose=False)
            if preds and len(preds[0].boxes) > 0:
                false_positives += 1
        report["clean_water_frames"] = len(imgs)
        report["clean_water_false_positives"] = false_positives
        report["clean_water_fp_rate"] = round(false_positives / len(imgs), 5) if imgs else 0.0

    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="SmartRiver Command reproducible benchmark CLI")
    parser.add_argument("--synthetic-smoke", action="store_true", help="Run zero-dataset CIE-Lab & Pure MAX smoke checks")
    parser.add_argument("--sample-frames", action="store_true", help="Run CIE-Lab water verification on bundled Johor river sample frames")
    parser.add_argument("--weights", type=Path, help="Path to trained YOLO11n weights (.pt)")
    parser.add_argument("--data", type=Path, help="Path to YOLO dataset YAML")
    parser.add_argument("--clean-water-dir", type=Path, default=None, help="Optional folder of unseen clean-water frames")
    parser.add_argument("--out", type=Path, default=None, help="Optional JSON output report path")
    args = parser.parse_args()

    if args.synthetic_smoke:
        report = run_synthetic_smoke()
    elif args.sample_frames:
        report = run_sample_frames_eval()
    elif args.weights and args.data:
        report = run_yolo_eval(args.weights, args.data, args.clean_water_dir)
    else:
        parser.error("Specify --synthetic-smoke, --sample-frames, OR both --weights and --data.")

    text = json.dumps(report, indent=2)
    if args.out:
        args.out.write_text(text, encoding="utf-8")
        print(f"Benchmark report saved to {args.out}")
    print(text)


if __name__ == "__main__":
    main()
