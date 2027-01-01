#!/usr/bin/env python3
"""
SmartRiver Command — Reproducible Benchmark & Evaluation CLI

Supports two modes:
  1. Full dataset evaluation (Ultralytics YOLO11n + clean-water false-positive sweep):
     python ml/evaluate_benchmark.py --weights weights/smartriver_yolo11n.pt --data dataset.yaml

  2. Zero-dataset synthetic smoke verification (runs anywhere with Python 3.10+):
     python ml/evaluate_benchmark.py --synthetic-smoke --out benchmark_report.json
"""

from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path
from typing import Any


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


def run_synthetic_smoke() -> dict[str, Any]:
    t0 = time.perf_counter()
    # Baseline clean Johor river water in CIE-Lab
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
            "Ultralytics is not installed. Install Python ML dependencies or run --synthetic-smoke."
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
    parser.add_argument("--weights", type=Path, help="Path to trained YOLO11n weights (.pt)")
    parser.add_argument("--data", type=Path, help="Path to YOLO dataset YAML")
    parser.add_argument("--clean-water-dir", type=Path, default=None, help="Optional folder of unseen clean-water frames")
    parser.add_argument("--out", type=Path, default=None, help="Optional JSON output report path")
    args = parser.parse_args()

    if args.synthetic_smoke:
        report = run_synthetic_smoke()
    elif args.weights and args.data:
        report = run_yolo_eval(args.weights, args.data, args.clean_water_dir)
    else:
        parser.error("Specify either --synthetic-smoke OR both --weights and --data.")

    text = json.dumps(report, indent=2)
    if args.out:
        args.out.write_text(text, encoding="utf-8")
        print(f"Benchmark report saved to {args.out}")
    print(text)


if __name__ == "__main__":
    main()
