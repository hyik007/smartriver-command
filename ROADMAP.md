# SmartRiver Command Roadmap

This roadmap tracks completed milestones and planned engineering work across hardware, AI, security, and self-hosting. Issues suitable for new contributors or academic reviewers are tagged **`good first issue`**.

---

## Shipped (`v1.0` – `v2.1`)

- [x] **Rev 5.0 Off-Grid Hardware (`NODE-01`):** 18V solar + 12V SLA + `ESP32S-CP2102` + MQ-2 + Sharp optical dust + DHT11 + 4G RTSP dome camera.
- [x] **River-Tuned AI Engine:** YOLO11n (`97.43% mAP@50`, `0%` clean-water false murky rate) + CIE-Lab dark oil/sludge detection (`L* < 55`, `ΔE ≥ 30`) + Laplacian/Canny camera tamper detection.
- [x] **Pure MAX Risk Model:** Eclipsing-free `MAX(...)` risk scoring aligned with DOE Malaysia API/IPU and U.S. EPA AQI.
- [x] **Unified Web + Mobile PWA:** HQ Dashboard, Android Worker PWA, 100 m GPS Haversine Padlock Vault, Warehouse vs. Toolbox inventory, SHA-256 audit chain, Daily Compliance Reports, 1-click `/demo`, and Apple Liquid Glass `/keygen` PWA.
- [x] **Reproducibility & Security:** Zero-dependency Mock Hardware Mode (`npm run dev:mock`), Docker Compose self-hosting, CodeQL SAST, Dependabot, `npm audit` CI gate, and full threat model.

---

## Next (`v2.2` — Hardware Autonomy & UX Polish)

- [ ] **ESP32 Hardware `X-Sensor-Key` HMAC Signing:** Add per-device HMAC header authentication on `POST /api/sensors` in the next ESP32 firmware flash so hardware telemetry is cryptographically authenticated end-to-end.
- [ ] **One-Tap Mobile Spare-Part Presets (`good first issue`):** Simplify mobile inventory check-out for field operators (targeting UAT Inventory score `3.5 → 4.5+`).
- [ ] **ESP32 Deep-Sleep & Duty-Cycled Camera Wake-Up:** Extend battery autonomy across 72+ hours of continuous monsoon overcast conditions and publish real multi-day voltage discharge curves.
- [ ] **Nighttime IR / Thermal Vision Support:** Evaluate low-cost IR illumination + night-water dataset expansion for 24-hour debris and oil detection.
- [ ] **Expanded Benchmark Dataset & Public Sample Subset (`good first issue`):** Publish an anonymized public validation subset (`50–100` frames) so external researchers can independently reproduce `ml/evaluate_benchmark.py` metrics end-to-end.

---

## Future (`v3.0` — Permissive Commercial & Multi-River Scale)

- [ ] **Apache-2.0 Detector Migration:** Benchmark **RT-DETR** / **ONNX Runtime** against YOLO11n to eliminate `AGPL-3.0` copyleft constraints for commercial/municipal deployments.
- [ ] **Co-Author OSI Licensing Decision:** Formal review by both copyright holders post-graduation on dual-licensing or open-sourcing the web/gateway core (`src/`, `api/`) under Apache-2.0.
- [ ] **Multi-River Telemetry Federation:** Support 10+ concurrent riverbank stations (`Sg. Skudai`, `Sg. Johor`, `Sg. Tiram`, `Sg. Danga`, `Sg. Kempas`) with automated DOE WQI trend correlation and webhook alerting (Telegram / WhatsApp Business / Slack).
