"""
SmartRiver-AI v2.0 — Hybrid River Vision & Water Quality Engine.

Designed for 1 GB RAM EC2 edge servers (single fine-tuned YOLO11n model +
CIE-Lab Mahalanobis Water Classifier + Water-Surface Saliency Tracker).
Zero external dependencies beyond cv2, numpy, torch, and ultralytics.
"""

from __future__ import annotations

import json
import math
import time
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import torch
from ultralytics import YOLO


def _iou(a: tuple[int, int, int, int], b: tuple[int, int, int, int]) -> float:
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    if ix2 <= ix1 or iy2 <= iy1:
        return 0.0
    inter = (ix2 - ix1) * (iy2 - iy1)
    area_a = max(1, (ax2 - ax1) * (ay2 - ay1))
    area_b = max(1, (bx2 - bx1) * (by2 - by1))
    return float(inter) / float(area_a + area_b - inter)


def get_class_color(cls_id: int) -> tuple[int, int, int]:
    palette = [
        (0, 215, 255),   # 0: person (amber-cyan highlight)
        (40, 145, 255),  # 1: floating_debris (orange)
        (50, 205, 50),   # 2: boat_vessel (green)
        (200, 140, 255), # 3+: other
    ]
    return palette[cls_id % len(palette)]


class FloatingDebrisTracker:
    """Pass-2 water-surface saliency + multi-frame persistence tracker."""

    def __init__(self, min_hits: int = 3, max_age_frames: int = 6):
        self.min_hits = min_hits
        self.max_age_frames = max_age_frames
        self.tracks: list[dict[str, Any]] = []

    def reset(self) -> None:
        self.tracks.clear()

    def update(
        self,
        frame: np.ndarray,
        water_lab_mean: np.ndarray,
        existing_boxes: list[tuple[int, int, int, int]],
    ) -> list[dict[str, Any]]:
        h, w = frame.shape[:2]
        rx1, ry1 = int(w * 0.08), int(h * 0.52)
        rx2, ry2 = int(w * 0.88), int(h * 0.88)
        roi = frame[ry1:ry2, rx1:rx2]
        if roi.size == 0:
            return []

        lab = cv2.cvtColor(roi, cv2.COLOR_BGR2LAB).astype(np.float32)
        local_water_med = np.median(lab.reshape(-1, 3), axis=0)
        ref_lab = 0.65 * local_water_med + 0.35 * water_lab_mean
        diff = lab - ref_lab.reshape(1, 1, 3)
        # Weight chromaticity (a*, b*) heavier than luminance (cloud reflection invariance)
        dist = np.sqrt(0.20 * diff[:, :, 0] ** 2 + 1.5 * diff[:, :, 1] ** 2 + 1.5 * diff[:, :, 2] ** 2)
        # High-frequency texture contrast highlights physical floating debris over smooth sky reflections
        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (15, 15), 0)
        local_contrast = cv2.absdiff(gray, blurred).astype(np.float32)

        salient = ((dist > 30.0) & (local_contrast > 20.0)).astype(np.uint8) * 255
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        salient = cv2.morphologyEx(salient, cv2.MORPH_CLOSE, kernel)
        salient = cv2.morphologyEx(salient, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))

        contours, _ = cv2.findContours(salient, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        roi_area = float((rx2 - rx1) * (ry2 - ry1))
        candidates: list[tuple[int, int, int, int]] = []
        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area < 120 or area > roi_area * 0.08:
                continue
            bx, by, bw, bh = cv2.boundingRect(cnt)
            aspect = max(bw / max(1, bh), bh / max(1, bw))
            if bw < 12 or bh < 10 or bw > 140 or bh > 110 or aspect > 3.8:
                continue
            gx1, gy1, gx2, gy2 = rx1 + bx, ry1 + by, rx1 + bx + bw, ry1 + by + bh
            # Skip overlap with YOLO boxes already detected
            if any(_iou((gx1, gy1, gx2, gy2), eb) > 0.25 for eb in existing_boxes):
                continue
            candidates.append((gx1, gy1, gx2, gy2))

        for tr in self.tracks:
            tr["age"] += 1

        for rect in candidates:
            cx = (rect[0] + rect[2]) / 2.0
            cy = (rect[1] + rect[3]) / 2.0
            matched = None
            best_d = 42.0
            for tr in self.tracks:
                d = math.hypot(cx - tr["cx"], cy - tr["cy"])
                if d < best_d:
                    best_d = d
                    matched = tr
            if matched is not None:
                matched["cx"] = cx
                matched["cy"] = cy
                matched["coords"] = rect
                matched["hits"] += 1
                matched["age"] = 0
            else:
                self.tracks.append(
                    {"cx": cx, "cy": cy, "coords": rect, "hits": 1, "age": 0}
                )

        self.tracks = [tr for tr in self.tracks if tr["age"] <= self.max_age_frames]
        confirmed: list[dict[str, Any]] = []
        for tr in self.tracks:
            if tr["hits"] >= self.min_hits and tr["age"] <= 1:
                confirmed.append(
                    {
                        "class": "floating_debris",
                        "conf": 0.62,
                        "coords": tr["coords"],
                        "id": 1,
                        "source": "saliency_tracker",
                    }
                )
        return confirmed[:4]


class RiverAIEngine:
    """Unified CPU-efficient edge inference engine for SmartRiver."""

    def __init__(
        self,
        model_path: str | Path,
        water_model_path: str | Path | None = None,
        training_report_path: str | Path | None = None,
    ):
        try:
            torch.set_num_threads(2)
        except Exception:
            pass

        self.model_path = str(model_path)
        self.model = YOLO(self.model_path)
        self.water_cfg = self._load_water_cfg(water_model_path)
        self.report_meta = self._load_report_meta(training_report_path)
        self.tracker = FloatingDebrisTracker(min_hits=3, max_age_frames=6)
        self.blur_streak = 0
        self.risk_ema = 0.0

    def _load_water_cfg(self, path: str | Path | None) -> dict[str, Any]:
        default = {
            "lab_mean": [147.2, 129.4, 137.5],
            "ab_mean": [129.4, 137.5],
            "ab_cov_inv": [[0.1675, 0.0077], [0.0077, 0.0288]],
            "ab_z_threshold": 4.0,
        }
        if path and Path(path).exists():
            try:
                data = json.loads(Path(path).read_text(encoding="utf-8"))
                default.update(data)
            except Exception:
                pass
        return default

    def _load_report_meta(self, path: str | Path | None) -> dict[str, Any]:
        meta = {
            "engine": "SmartRiver-AI v2.0 (YOLO11n + CIE-Lab Water ML)",
            "val_mAP50": None,
            "train_frames": None,
        }
        if path and Path(path).exists():
            try:
                rep = json.loads(Path(path).read_text(encoding="utf-8"))
                meta["engine"] = rep.get("model", meta["engine"])
                meta["val_mAP50"] = rep.get("benchmark", {}).get("val_metrics", {}).get("mAP50")
                meta["train_frames"] = rep.get("dataset", {}).get("train_imgs")
            except Exception:
                pass
        return meta

    def reset_temporal(self) -> None:
        self.blur_streak = 0
        self.risk_ema = 0.0
        self.tracker.reset()

    def classify_water_quality(self, frame: np.ndarray) -> tuple[str, float]:
        h, w = frame.shape[:2]
        roi = frame[int(h * 0.50) : int(h * 0.90), int(w * 0.08) : int(w * 0.88)]
        if roi.size == 0:
            return "NORMAL", 0.0
        lab_mean = cv2.mean(cv2.cvtColor(roi, cv2.COLOR_BGR2LAB))[:3]
        L_val, a_val, b_val = float(lab_mean[0]), float(lab_mean[1]), float(lab_mean[2])

        ab_ref = np.array(self.water_cfg["ab_mean"], dtype=np.float64)
        ab_cov_inv = np.array(self.water_cfg["ab_cov_inv"], dtype=np.float64)
        thresh = float(self.water_cfg.get("ab_z_threshold", 4.0))

        d = np.array([a_val, b_val], dtype=np.float64) - ab_ref
        z_ab = math.sqrt(max(0.0, float(d @ ab_cov_inv @ d.T)))

        if L_val < 42.0 and z_ab > 2.5:
            return "OIL / DARK EFFLUENT", round(z_ab, 2)
        if z_ab > thresh:
            if a_val < float(ab_ref[0]) - 6.0:
                return "ALGAE / GREEN BLOOM", round(z_ab, 2)
            return "MURKY / SEDIMENT SPIKE", round(z_ab, 2)
        return "NORMAL", round(z_ab, 2)

    def check_lens_obstruction(self, frame: np.ndarray) -> tuple[bool, float]:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        edges = cv2.Canny(gray, 50, 150)
        edge_pct = float(np.mean(edges > 0)) * 100.0
        if lap_var < 12.0 and edge_pct < 0.25:
            self.blur_streak += 1
        else:
            self.blur_streak = 0
        return self.blur_streak >= 4, round(lap_var, 2)

    def analyze_frame(
        self,
        frame: np.ndarray,
        conf_thresh: float = 0.28,
        smash_pct: float = 0.48,
        prox_pct: float = 0.15,
    ) -> dict[str, Any]:
        h, w = frame.shape[:2]
        screen_area = float(w * h)
        annotated = frame.copy()

        lens_obstructed, lap_var = self.check_lens_obstruction(frame)
        river_color_status, water_z = self.classify_water_quality(frame)

        results = self.model(frame, conf=conf_thresh, iou=0.45, imgsz=640, verbose=False)
        res0 = results[0]

        boxes_data: list[dict[str, Any]] = []
        tampering_detected = lens_obstructed
        human_nearby = False
        debris_cnt = 0
        best_crop = None
        active_tags: list[str] = ["tamper"] if lens_obstructed else []

        if lens_obstructed:
            cv2.putText(
                annotated,
                f"OPTICAL LENS OBSTRUCTED / BLURRY (VAR {lap_var:.1f})",
                (20, 68),
                cv2.FONT_HERSHEY_DUPLEX,
                0.65,
                (0, 210, 255),
                2,
            )

        if res0.boxes is not None and len(res0.boxes) > 0:
            for box in res0.boxes:
                cls_id = int(box.cls[0].item())
                conf = float(box.conf[0].item())
                label = str(self.model.names[cls_id])
                x1, y1, x2, y2 = map(int, box.xyxy[0].cpu().numpy())
                box_area = float((x2 - x1) * (y2 - y1))

                if label == "person" or cls_id == 0:
                    boxes_data.append(
                        {"class": "person", "conf": round(conf, 2), "coords": (x1, y1, x2, y2), "id": 0, "source": "yolo11n"}
                    )
                    if "person" not in active_tags:
                        active_tags.append("person")
                    if box_area > (screen_area * smash_pct):
                        tampering_detected = True
                        if "tamper" not in active_tags:
                            active_tags.append("tamper")
                    if box_area > (screen_area * prox_pct):
                        human_nearby = True

                    head_y2 = y1 + int((y2 - y1) * 0.45)
                    pad_x = int((x2 - x1) * 0.15)
                    cx1, cx2 = max(0, x1 - pad_x), min(w, x2 + pad_x)
                    cy1, cy2 = max(0, y1 - int((y2 - y1) * 0.08)), min(h, head_y2)
                    face_crop = frame[cy1:cy2, cx1:cx2]
                    if face_crop.size > 0:
                        best_crop = face_crop
                        if tampering_detected or human_nearby:
                            cv2.rectangle(annotated, (cx1, cy1), (cx2, cy2), (0, 255, 255), 2)
                            cv2.putText(
                                annotated,
                                "SUSPECT LOCKED",
                                (cx1, max(45, cy1 - 6)),
                                cv2.FONT_HERSHEY_SIMPLEX,
                                0.42,
                                (0, 255, 255),
                                1,
                            )
                elif label == "floating_debris" or cls_id == 1:
                    debris_cnt += 1
                    boxes_data.append(
                        {"class": "floating_debris", "conf": round(conf, 2), "coords": (x1, y1, x2, y2), "id": 1, "source": "yolo11n"}
                    )
                    if "debris" not in active_tags:
                        active_tags.append("debris")
                    if best_crop is None:
                        best_crop = frame[max(0, y1 - 20) : min(h, y2 + 20), max(0, x1 - 20) : min(w, x2 + 20)]
                elif label == "boat_vessel" or cls_id == 2:
                    boxes_data.append(
                        {"class": "boat_vessel", "conf": round(conf, 2), "coords": (x1, y1, x2, y2), "id": 2, "source": "yolo11n"}
                    )

        # Pass 2: Water-surface saliency & persistence tracker for small floating debris
        water_lab_mean = np.array(self.water_cfg.get("lab_mean", [147.2, 129.4, 137.5]), dtype=np.float32)
        tracked_debris = self.tracker.update(
            frame,
            water_lab_mean,
            [b["coords"] for b in boxes_data],
        )
        for td in tracked_debris:
            debris_cnt += 1
            boxes_data.append(td)
            if "debris" not in active_tags:
                active_tags.append("debris")
            if best_crop is None:
                x1, y1, x2, y2 = td["coords"]
                best_crop = frame[max(0, y1 - 20) : min(h, y2 + 20), max(0, x1 - 20) : min(w, x2 + 20)]

        # Draw crisp labeled bounding boxes on annotated frame
        font_scale = 0.42
        for box in boxes_data:
            x1, y1, x2, y2 = box["coords"]
            tag_src = " [TRK]" if box.get("source") == "saliency_tracker" else ""
            lbl = f"{box['class']} {int(box['conf'] * 100)}%{tag_src}"
            color = get_class_color(box["id"])
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
            (tw, th), _ = cv2.getTextSize(lbl, cv2.FONT_HERSHEY_SIMPLEX, font_scale, 1)
            ax, ay = max(10, x1), max(45 + th, y1)
            cv2.rectangle(annotated, (ax, ay - th - 6), (ax + tw + 10, ay + 2), color, -1)
            cv2.putText(annotated, lbl, (ax + 5, ay - 2), cv2.FONT_HERSHEY_SIMPLEX, font_scale, (255, 255, 255), 1, cv2.LINE_AA)

        return {
            "annotated_frame": annotated,
            "boxes_data": boxes_data,
            "tampering_detected": tampering_detected,
            "human_nearby": human_nearby,
            "debris_count": debris_cnt,
            "river_color_status": river_color_status,
            "water_anomaly_z": water_z,
            "lap_var": lap_var,
            "best_crop": best_crop,
            "active_tags": active_tags,
            "model_meta": self.report_meta,
        }
