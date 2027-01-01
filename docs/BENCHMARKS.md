# Benchmarks, Dataset Specification & Limitations

> **Transparency Note:** The field validation metrics below (`97.43% mAP@50`, `0.0%` clean-water false murky rate) were measured on our Johor riverbank validation dataset (`456` frames collected at Sungai Johor and Sungai Skudai). Because raw field footage includes public riverbank scenes and site-specific frames not yet anonymized for public redistribution, those dataset images are **not** bundled in Git. Anyone can run `ml/evaluate_benchmark.py --synthetic-smoke` today to verify the evaluation harness, CIE-Lab water-anomaly classifier, and Pure MAX scoring math end-to-end, or pass their own YOLO-format dataset via `--weights` and `--data`.

---

## 1. Dataset Composition (Field Validation Set)

| Subset | Count | Source & Purpose |
|---|---|---|
| Labeled Riverbank Frames | `456` images (`971` bounding boxes) | Collected across Sungai Skudai & Sungai Johor (Johor, Malaysia) across 3 classes: `person`, `floating_debris`, `boat_vessel` |
| Hard-Negative Clean Water Frames | `175` training / `24` unseen validation frames | Sun glare, ripples, bridge shadows, and clean brown/green Johor river water used to suppress false debris & false murky alarms |
| CIE-Lab Water-Color Calibration | `173` clean-river ROI samples | Establishes baseline `(L*, a*, b*)` mean/covariance for `ΔE` anomaly detection and dark oil/black sludge threshold (`L* < 55` and `ΔE >= 30`) |

---

## 2. Measured Results

| Metric | Measured Value | Hardware / Environment |
|---|---|---|
| **YOLO11n Validation `mAP@50`** | **`97.43%`** (`person 99.5%`, `floating_debris 95.3%`) | Fine-tuned `yolo11n.pt` (`5.44 MB` weights) |
| **YOLO11n `mAP@50–95`** | **`80.04%`** (`94.50%` precision, `96.92%` recall) | Validation split |
| **Clean-Water False Murky Rate** | **`0.0%`** (`0 / 24` unseen clean frames) | CIE-Lab calibrated ROI + 3-frame tracker (`min_hits = 3`) |
| **Inference Latency (GPU)** | **`28.28 ms / frame`** (`~35 FPS`) | Local CUDA GPU |
| **Inference Latency (CPU Edge)** | **`~272 ms / frame`** (`~3.7 FPS`) | CPU-only AWS EC2 (`t3` class) |
| **User Acceptance Testing (UAT)** | **`3.85 / 5`** (`N = 10`: 4 HQ Admins, 6 Field Operators) | Highest: UI Clarity (`4.4`), Monitoring (`4.2`); Lowest: Inventory (`3.5`) |

---

## 3. Reproducible Benchmark Commands

### A. Zero-Dataset Smoke Verification (Pure Python Stdlib)
Verifies the CIE-Lab ΔE water classifier (clean water vs. dark oil/sludge) and all 8 Pure MAX single-sensor proof cases, emitting a JSON report:

```bash
python ml/evaluate_benchmark.py --synthetic-smoke --out benchmark_report.json
```

### B. Real Bundled Johor River Sample-Frames Check (`assets/evidence/`)
Computes pixel-level RGB → D65 CIE-Lab water-ROI baselines across 4 bundled real Sungai Johor and Sungai Skudai field photos (`0.0%` false murky rate verified in CI):

```bash
python ml/evaluate_benchmark.py --sample-frames --out sample_frames_report.json
```

### C. Full YOLO11n + Clean-Water Evaluation (With Your Weights & YOLO Dataset)
```bash
python ml/evaluate_benchmark.py \
  --weights weights/smartriver_yolo11n.pt \
  --data path/to/river_dataset.yaml \
  --clean-water-dir path/to/unseen_clean_water_frames \
  --out benchmark_report.json
```

### C. TypeScript Pure MAX, Geofence, Activation Gate & Lockout Verification
```bash
npm run test:coverage
```

---

## 4. Known Limitations & Failure Cases

1. **Self-Reported Field Dataset:** External reviewers cannot yet re-run exact `97.43% mAP@50` on the original Johor frames until an anonymized public validation subset is released (planned on [`../ROADMAP.md`](../ROADMAP.md) for `v2.2`).
2. **Daytime RGB Vision Only:** Standard RGB optics degrade sharply at night or under intense twilight glare; IR/thermal optics are not yet integrated in V1.
3. **Heavy Rain & Lens Occlusion:** Tropical Johor downpours can blur the dome camera lens long enough to trigger `s_tamper = 100%` (false tamper) until droplets clear.
4. **Surface-Only Optical Scope:** Overhead cameras cannot detect dissolved colorless chemicals (e.g., heavy metals, dissolved pH shifts, or clear ammonia runoff) unless accompanied by volatile gas (MQ-2), surface sheen/discoloration, or debris.
5. **MQ-2 Cross-Sensitivity:** MQ-2 is an inexpensive metal-oxide early-warning sensor responsive to LPG, smoke, ethanol, and VOCs; passing boat exhaust or nearby open burning can elevate gas readings and must be confirmed by field crews or DOE lab sampling.
6. **Overcast Multi-Day Solar Autonomy:** Continuous 4G camera streaming draws steady current; prolonged 3+ day monsoon overcast conditions require ESP32 deep-sleep and duty-cycled camera wake-up (planned for `v2.2`).
7. **Small UAT Sample (`N = 10`):** UAT validates usability across both roles (`3.85 / 5`), with mobile spare-part inventory logging (`3.5 / 5`) identified as the primary UX bottleneck to simplify next.
