<div align="center">

<img src="./assets/hero-banner.svg" alt="SmartRiver Command — Contactless Solar IoT and YOLO11n River Surveillance" width="100%" />

<br />

# SmartRiver Command

Contactless solar IoT and YOLO11n river monitoring built for Malaysian waterways.  
Detects floating trash, oil slicks, toxic gas, smoke, and camera tampering in real time, then dispatches field crews with photo proof and safety warnings.

<p>
  <a href="https://smartriver-command.vercel.app">
    <img src="https://img.shields.io/badge/Live_App-Activation_Protected-0d9488?style=for-the-badge&logo=vercel&logoColor=white" alt="Live App (Activation Protected)" />
  </a>
  <a href="https://smartriver-command.vercel.app/demo">
    <img src="https://img.shields.io/badge/Split_Demo-HQ_%2B_Android_Worker-0284c7?style=for-the-badge&logo=googlechrome&logoColor=white" alt="Dual Role Demo" />
  </a>
  <a href="./.github/workflows/ci.yml">
    <img src="https://img.shields.io/badge/CI_%26_Coverage-22%2F22_Passing-16a34a?style=for-the-badge&logo=githubactions&logoColor=white" alt="CI & Coverage 22/22 Passing" />
  </a>
  <a href="./SECURITY.md">
    <img src="https://img.shields.io/badge/CodeQL_SAST_%2B_Pen--Tests-Verified-059669?style=for-the-badge&logo=securityscorecard&logoColor=white" alt="CodeQL SAST & Pen-Tests Verified" />
  </a>
  <a href="https://github.com/hyik007/smartriver-command/releases/tag/v2.2.0">
    <img src="https://img.shields.io/badge/Release-v2.2.0_Latest-0f172a?style=for-the-badge&logo=github&logoColor=white" alt="Release v2.2.0 Latest" />
  </a>
  <a href="https://wa.me/60107681707">
    <img src="https://img.shields.io/badge/WhatsApp-Request_Code-25D366?style=for-the-badge&logo=whatsapp&logoColor=white" alt="WhatsApp Contact" />
  </a>
</p>

<p>
  <a href="#field-results-and-ai-benchmarks">
    <img src="https://img.shields.io/badge/YOLO11n-97.43%25_mAP%4050-4f46e5?style=flat-square" alt="YOLO11n 97.43% mAP@50" />
  </a>
  <a href="#field-results-and-ai-benchmarks">
    <img src="https://img.shields.io/badge/False_Murky_Alarms-0.0%25_Verified-10b981?style=flat-square" alt="0.0% False Murky Alarms" />
  </a>
  <a href="#field-results-and-ai-benchmarks">
    <img src="https://img.shields.io/badge/UAT_Score-3.85_%2F_5_(N%3D10)-f59e0b?style=flat-square" alt="UAT 3.85/5" />
  </a>
  <a href="#pure-max-risk-scoring">
    <img src="https://img.shields.io/badge/Risk_Model-Pure_MAX_(DOE_API%2FIPU)-0ea5e9?style=flat-square" alt="Pure MAX DOE API/IPU" />
  </a>
  <a href="./SECURITY.md">
    <img src="https://img.shields.io/badge/Hardcoded_IP_%26_Secret_Leaks-0_Verified-16a34a?style=flat-square" alt="0 IP & Secret Leaks" />
  </a>
  <a href="./LICENSE">
    <img src="https://img.shields.io/badge/Compliance-EQA_1974_%C2%B7_OSHA_1994_%C2%B7_ISO_14001-334155?style=flat-square" alt="EQA 1974 OSHA 1994 ISO 14001" />
  </a>
  <a href="./LICENSE">
    <img src="https://img.shields.io/badge/License-Proprietary_%C2%B7_MY_Copyright_Act_1987-dc2626?style=flat-square" alt="Proprietary License Malaysia Copyright Act 1987" />
  </a>
</p>

<p>
  <img src="https://img.shields.io/badge/React_19-20232A?style=flat-square&logo=react&logoColor=61DAFB" alt="React 19" />
  <img src="https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white" alt="TypeScript" />
  <img src="https://img.shields.io/badge/Vite-646CFF?style=flat-square&logo=vite&logoColor=white" alt="Vite" />
  <img src="https://img.shields.io/badge/Tailwind_CSS-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white" alt="Tailwind CSS" />
  <img src="https://img.shields.io/badge/Supabase_PostgreSQL-3ECF8E?style=flat-square&logo=supabase&logoColor=white" alt="Supabase PostgreSQL" />
  <img src="https://img.shields.io/badge/ESP32_Solar_IoT-E7352C?style=flat-square&logo=espressif&logoColor=white" alt="ESP32 Solar IoT" />
  <img src="https://img.shields.io/badge/OpenCV_%2B_PyTorch-5C3EE8?style=flat-square&logo=opencv&logoColor=white" alt="OpenCV + PyTorch" />
  <img src="https://img.shields.io/badge/AWS_EC2_%2B_Tailscale-232F3E?style=flat-square&logo=amazonwebservices&logoColor=FF9900" alt="AWS EC2 + Tailscale" />
  <img src="https://img.shields.io/badge/UN_SDG-6_%C2%B7_9_%C2%B7_11_%C2%B7_13_%C2%B7_14-009EDB?style=flat-square" alt="UN SDG 6 9 11 13 14" />
</p>

[Quick Start (Mock Mode)](#reproducible-local-setup--mock-hardware-mode) · [Photo Evidence](#project-photo-evidence) · [Pure MAX](#pure-max-risk-scoring) · [Benchmarks](./docs/BENCHMARKS.md) · [Architecture](./docs/ARCHITECTURE.md) · [API](./docs/API_REFERENCE.md) · [Self-Hosting](./docs/DEPLOYMENT.md) · [Runbook](./docs/RUNBOOK.md) · [Security](./SECURITY.md) · [Licenses](./LICENSE-RATIONALE.md)

</div>

---

## The problem we built this for

Manual water sampling in Johor rivers happens too late to stop acute dumping. Submerged probes have a different problem: algae, silt, and acidic runoff foul them within weeks, and crews spend more time cleaning sensors than catching pollution.

In late 2025, a burst sand-mining washing pond on Sungai Johor spiked turbidity from roughly 400 NTU to 37,400 NTU and shut down four water treatment plants. Meanwhile, urban tributaries feeding Sungai Skudai (such as Sungai Danga, Sungai Kempas, and Sungai Melana) drop to DOE Class III and IV from sewage, illegal dumping, and floating waste.

SmartRiver Command mounts everything **above the riverbank with zero water contact**. A solar ESP32 box reads gas, dust, and temperature every 2 seconds while a 4G camera streams video into a river-tuned YOLO11n + CIE-Lab pipeline on AWS EC2. When something spikes, HQ sees the live frame and risk score, and the field operator's Android PWA pops a sensor warning banner and an open task with the CCTV photo attached.

---

## Project photo evidence

### 1. Real riverbank hardware & field deployment (`NODE-01`, Rev 5.0)

<table>
  <tr>
    <td align="center" width="34%">
      <img src="./assets/evidence/field-station-sungai-skudai.jpg" alt="Outdoor field deployment on Johor riverbank" width="100%" /><br />
      <sub><b>Sungai Skudai Field Rig</b> — Off-grid solar station deployed along the riverbank</sub>
    </td>
    <td align="center" width="34%">
      <img src="./assets/evidence/field-solar-camera-closeup.jpg" alt="18V solar panel and 4G RTSP dome camera" width="100%" /><br />
      <sub><b>18V Solar + 4G Dome Cam</b> — Contactless overhead optical monitoring above water</sub>
    </td>
    <td align="center" width="32%">
      <img src="./assets/evidence/field-enclosure-full-rig.jpg" alt="Full weatherproof IP65 ESP32 pole assembly" height="210" /><br />
      <sub><b>IP65 Sensor Enclosure</b> — Pole-mounted ESP32, MQ-2, Dust, DHT11 & 12V SLA rig</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%" colspan="2">
      <img src="./assets/evidence/field-sungai-johor-jetty-rig.jpg" alt="Sungai Johor Kota Tinggi riverside deployment" width="100%" /><br />
      <sub><b>Sungai Johor (Kota Tinggi)</b> — Live deployment overlooking Johor's raw-water lifeline</sub>
    </td>
    <td align="center" width="50%">
      <img src="./assets/evidence/field-sungai-skudai-landmark.jpg" alt="Sungai Skudai on-site landmark verification" width="100%" /><br />
      <sub><b>Sungai Skudai Site Proof</b> — Verified on-site river testing location in Johor Bahru</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%" colspan="2">
      <img src="./assets/evidence/field-kota-tinggi-bridge-laptop.jpg" alt="Live field telemetry verification on bridge" height="260" /><br />
      <sub><b>On-Site Telemetry Audit</b> — Live bridge calibration & 4G RTSP stream verification</sub>
    </td>
    <td align="center" width="50%">
      <img src="./assets/evidence/hardware-physical-padlock.jpg" alt="Physical combination padlock on IP65 enclosure" height="260" /><br />
      <sub><b>Physical Padlock (<code>PART-LOCK</code>)</b> — Secured enclosure linked to the 100 m GPS Padlock PIN Vault</sub>
    </td>
  </tr>
</table>

<p align="center">
  <img src="./assets/evidence/hardware-circuit-rev5.png" alt="SmartRiver NODE-01 Rev 5.0 Hardware Circuit Schematic" width="100%" /><br />
  <sub><b>Rev 5.0 Circuit Schematic</b> — 18V solar input, PWM charge controller, 12V 7.2Ah battery, regulated 5V/3.3V rails, ESP32S-CP2102, MQ-2, Sharp GP2Y1014AU0F, and DHT11 (GPIO 4)</sub>
</p>

### 2. Real two-river live AI detection & Pure MAX HUD proof

<table>
  <tr>
    <td align="center" width="50%">
      <img src="./assets/evidence/ai-sungai-johor-safe.jpg" alt="Sungai Johor clean baseline 0 percent safe" width="100%" /><br />
      <sub><b>Sungai Johor (Clean Baseline)</b> — <code>0</code> floating trash, <code>NORMAL</code> water, <b>0% SAFE</b></sub>
    </td>
    <td align="center" width="50%">
      <img src="./assets/evidence/ai-sungai-skudai-elevated.jpg" alt="Sungai Skudai 5 floating trash detected 50 percent elevated" width="100%" /><br />
      <sub><b>Sungai Skudai (Live Detection)</b> — <code>5</code> floating trash tracked, <b>50% ELEVATED</b> (auto task opened)</sub>
    </td>
  </tr>
  <tr>
    <td align="center" colspan="2">
      <img src="./assets/evidence/ai-live-critical-pure-max.jpg" alt="Live EC2 YOLO11n and Pure MAX 100 percent Critical HUD" width="82%" /><br />
      <sub><b>Live Pure MAX <code>100% [CRITICAL]</code> Alert Frame</b> — Real-time YOLO11n bounding boxes fused with multi-sensor telemetry (<code>Gas: 1580 PPM · Dust: 0.32 mg/m³ · Temp: 37.2°C</code>)</sub>
    </td>
  </tr>
</table>

### 3. HQ command dashboard, split-screen demo & Liquid Glass KeyGen

<table>
  <tr>
    <td align="center" width="50%">
      <img src="./assets/evidence/ui-hq-dashboard.png" alt="HQ Admin Command Dashboard" width="100%" /><br />
      <sub><b>HQ Admin Overview</b> — Live Pure MAX risk card, sensor modules, AI CCTV stream & open tasks</sub>
    </td>
    <td align="center" width="50%">
      <img src="./assets/evidence/ui-hq-inventory.png" alt="HQ Warehouse and Vehicle Toolbox Inventory" width="100%" /><br />
      <sub><b>Warehouse & Vehicle Toolbox</b> — Separate HQ stock vs. operator spares with High-Wear alerts</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./assets/evidence/ui-hq-gis-map.png" alt="GIS River Map with 100m GPS Geofence" width="100%" /><br />
      <sub><b>GIS River Map & 100 m Geofence</b> — Live station pin with Haversine check-in boundary</sub>
    </td>
    <td align="center" width="50%">
      <img src="./assets/evidence/ui-dual-demo-split.png" alt="1-Click Dual-Role Split Demo HQ Chrome and Android Worker" width="100%" /><br />
      <sub><b>1-Click Split Demo (<code>/demo</code>)</b> — Chrome Desktop HQ Admin & Android Worker PWA side-by-side</sub>
    </td>
  </tr>
  <tr>
    <td align="center" colspan="2">
      <img src="./assets/evidence/ui-keygen-liquid-glass.png" alt="Owner-Only Liquid Glass KeyGen Admin PWA" width="82%" /><br />
      <sub><b>Owner KeyGen PWA (<code>/keygen</code>)</b> — Apple Liquid Glass admin console for global Gate ON/OFF, 1x guest codes & emergency kill-switch</sub>
    </td>
  </tr>
</table>

### 4. Android field worker PWA (diagnostics, alerts, GIS map & padlock vault)

<table>
  <tr>
    <td align="center" width="25%">
      <img src="./assets/evidence/ui-worker-pwa-live.jpg" alt="Android Field Worker live sensor diagnostics and river feed" height="360" /><br />
      <sub><b>Live Diagnostics</b> — ESP32 module health & mobile river feed</sub>
    </td>
    <td align="center" width="25%">
      <img src="./assets/evidence/ui-worker-pwa-alert.jpg" alt="Android Field Worker critical alert with CCTV snapshot" height="360" /><br />
      <sub><b>Evidence-Backed Alert</b> — Triggering CCTV photo & sensor proof</sub>
    </td>
    <td align="center" width="25%">
      <img src="./assets/evidence/ui-worker-mobile-gis-map.jpg" alt="Android Field Worker mobile GIS map with 100m GPS geofence" height="360" /><br />
      <sub><b>Mobile 100 m Geofence</b> — On-site GPS check-in radius</sub>
    </td>
    <td align="center" width="25%">
      <img src="./assets/evidence/ui-worker-padlock-vault.png" alt="100m GPS Geofenced Padlock PIN Vault" height="360" /><br />
      <sub><b>60 s Padlock Vault</b> — Reveals physical box PIN only on-site</sub>
    </td>
  </tr>
</table>

---

## Live demo & access control

- **Main Portal:** [https://smartriver-command.vercel.app](https://smartriver-command.vercel.app)
- **1-Click Dual-Role Demo:** [https://smartriver-command.vercel.app/demo](https://smartriver-command.vercel.app/demo) — opens the Chrome Desktop HQ Admin dashboard on the left and the Android Field Worker PWA on the right in isolated live sessions, with zero-reload switching between Split View, HQ Chrome, and Android Worker.
- **Activation Code Required:** Both the live portal and all backend proxy APIs (`/api/sensors`, `/api/rbac`, `/video_feed`, evidence images) are protected by a server-enforced HMAC activation gate. To request a one-time demo code, message **Law Hong Yik on WhatsApp at [+60 10-768 1707](https://wa.me/60107681707)**.

---

## Security and access control

SmartRiver Command does **not** rely on security-by-obscurity (such as repository secrecy or hiding IP addresses). Core security controls are enforced cryptographically across explicit trust boundaries (see full STRIDE threat model and disclosure policy in [`SECURITY.md`](./SECURITY.md)):

- **Service-to-Service Authentication (`X-Gateway-Key`):** The edge backend rejects direct external API calls (`HTTP 403`) unless authenticated with a 256-bit shared gateway key via constant-time HMAC comparison. Direct ESP32 hardware telemetry (`POST /api/sensors`) enforces `4 KB` size caps, physical range validation, and `1.0 s` per-IP rate limiting (`HTTP 429`).
- **Cryptographic Session Gate & Lazy Bundle Split:** Unauthenticated requests fail closed (`HTTP 401`) and browsers receive only the `8.7 kB` gate shell (`App.tsx` is lazy-loaded only after activation, with `sourcemap: false`).
- **Single-Use 48-Bit HMAC Codes & Brute-Force Lockout:** Issued guest codes use 12-character (`48-bit`) HMAC-SHA256 signatures, single-use burns persist on disk, and 5 failed `/api/activate` tries trigger a 15-minute `HTTP 429` IP lockout (tested in [`tests/bruteForceLockout.test.mjs`](./tests/bruteForceLockout.test.mjs)).
- **Owner KeyGen PWA (`/keygen`):** Installable owner-only control panel with a live **Portal Activation Gate ON / OFF** toggle, **Revoke All Guests** epoch kill-switch, and per-code revocation.
- **Automated Supply-Chain & Static Scanning:** GitHub **CodeQL SAST** (`javascript-typescript` + `python`), `npm audit --omit=dev --audit-level=high`, **Dependabot** weekly security updates, and **Secret Scanning + Push Protection**.

---

## What the system actually does

### 1. Contactless riverbank hardware (`NODE-01`, Rev 5.0)
- **Power:** 18V solar panel, PWM charge controller, 12V 7.2Ah SLA battery, and regulated 5V/3.3V rails (off-grid operation).
- **Sensors:** `ESP32S-CP2102` polling an **MQ-2** combustible/VOC gas sensor, **Sharp GP2Y1014AU0F** RC-filtered optical dust sensor, and **DHT11** temperature/humidity sensor (3.3V, data on GPIO 4) every 2 seconds over 4G/Wi-Fi.
- **Vision & Security:** Weatherproof 4G RTSP dome camera routed through a private Tailscale WireGuard tunnel (no 4G CGNAT port-forwarding hacks), plus a physical combination padlock (`PART-LOCK`) tied to the app's geofenced Padlock Vault.

### 2. River-tuned AI engine (`ml/`)
- **Object detection:** Ultralytics **YOLO11n** (`5.44 MB` weights) trained on `456` riverbank frames (`971` boxes) and `175` hard-negative clean-water reflection frames across 3 classes (`person`, `floating_debris`, `boat_vessel`), paired with a 3-frame temporal tracker (`min_hits = 3`) so passing ripples and cloud glare get ignored.
- **Water-colour anomaly ML:** Calibrated on `173` clean-river samples in **CIE-Lab** colour space to detect algae blooms, sediment spikes, and pitch-black oil/sludge (`L* < 55` and 3D `ΔE ≥ 30`).
- **Camera tamper & scene graph:** Laplacian sharpness + Canny edge-drop check flags covered or smashed lenses after 4 consecutive blank/blurred frames (`100% CRITICAL`), while spatial relations track proximity breaches near the enclosure.

### 3. HQ command dashboard & Android worker PWA (`src/`, `public/`)
- **Evidence-first work orders:** Auto-dispatched and manual tasks attach the triggering CCTV snapshot and exact sensor readings (`Risk %`, `Gas`, `Dust`, `Temp`, `Water`, `Trash`) directly on open task cards before the worker even accepts the job.
- **Live worker sensor warnings:** Whenever live telemetry enters Elevated (`40–69%`) or Critical (`70–100%`), the worker's phone displays a top safety banner naming the triggering sensor and PPE advice (for example, respirator / Level-B hazmat guidance before opening `NODE-01`).
- **100 m Haversine GPS geofence & 60 s Padlock Vault:** Covers real ±5–50 m GPS drift under concrete river bridges while blocking fake off-site check-ins and mock GPS apps. Inside 100 m, workers can reveal the physical box PIN for 60 seconds (with optional HQ 2FA approval).
- **Warehouse vs. vehicle toolbox inventory:** Tracks HQ Warehouse stock (`43` parts) separately from personal vehicle toolboxes (`24` parts) with High-Wear alerts and automatic deduction during repairs, cutting wasted second trips.
- **Compliance & tamper-evident logs:** 4-gate task closure (sequential SOP steps, 1–5 live proof photos, resolution note, GPS/off-site reason), a **SHA-256 hash-chained audit ledger**, and a one-click printable **Daily Compliance Report** aligned with **EQA 1974 (Sec 25 & 29)**, **OSHA 1994 (Sec 15 & 24)**, and **ISO 14001 / 45001**.

---

## Pure MAX risk scoring

Instead of adding arbitrary weighted sums (which dilute a single severe hazard when other sensors read zero, a flaw known as *eclipsing*), SmartRiver Command scales all 6 sensors independently from `0` to `100%` and takes the maximum:

```text
Risk Score = MAX(Trash %, Gas %, Dust %, Water Color %, Heat %, Tamper %)
```

- **0 – 39% SAFE:** Normal monitoring (`SOP-00`), zero false alarms.
- **40 – 69% ELEVATED:** Opens a Field Task automatically with CCTV snapshot and sensor snapshot.
- **70 – 100% CRITICAL:** Audible siren, CCTV capture, SHA-256 audit entry, worker PPE warning, and priority dispatch.

### Single-sensor proof table (all other sensors = 0%)

| Scenario | Sub-Index Input | Pure MAX Output | System Action |
|---|---|---|---|
| Floating Trash (10+ items / dense pile) | `s_trash = 100%` | **100% CRITICAL** | Siren + Snapshot + Dispatch |
| Dark Oil / Black Sludge (`ΔE ≥ 30` across ROI) | `s_water = 100%` | **100% CRITICAL** | Siren + Snapshot + Dispatch |
| Toxic Gas (`> 1,500 ppm`, baseline `300 ppm`) | `s_gas = 100%` | **100% CRITICAL** | Siren + Snapshot + Dispatch |
| Optical Dust / Smoke (`≥ 0.50 mg/m³`) | `s_dust = 100%` | **100% CRITICAL** | Siren + Snapshot + Dispatch |
| Extreme Heat / Fire (`46°C`) | `s_heat = 75%` | **75% CRITICAL** | Siren + Snapshot + Dispatch |
| Normal Hot Afternoon (`37°C` sun only) | `s_heat = 19%` | **19% SAFE** | No false alarm |
| Sungai Skudai Field Test (`5` trash, `612 ppm` gas) | `max(50, 26)` | **50% ELEVATED** | Opens Field Task |
| Camera Tamper / Lens Blocked | `s_tamper = 100%` | **100% CRITICAL** | Instant security alert |

This operator mirrors **DOE Malaysia's API / IPU**, the **U.S. EPA AQI (EPA-403/B-26-003)**, and **NEA Singapore's PSI**, and follows peer-reviewed environmental index literature (**Ott, 1978**; **Smith, 1990** river MIN operator mirrored to 0–100; **Abbasi & Abbasi, 2012**; **Uddin et al., 2021**). The TypeScript implementation lives in [`src/lib/riskScore.ts`](./src/lib/riskScore.ts) and is unit-tested across all 8 cases in [`tests/riskScore.test.mjs`](./tests/riskScore.test.mjs).

---

## Field results and AI benchmarks

<table>
  <tr>
    <td align="center" width="50%">
      <img src="./assets/evidence/bench-pr-curve.png" alt="YOLO11n Precision-Recall Curve 97.43 percent mAP50" width="100%" /><br />
      <sub><b>YOLO11n Precision-Recall Curve</b> — <code>97.43%</code> mAP@50 (<code>person 99.5%</code>, <code>floating_debris 95.3%</code>)</sub>
    </td>
    <td align="center" width="50%">
      <img src="./assets/evidence/bench-uat-scores.png" alt="UAT Scores by Role HQ Admin vs Field Operator" width="100%" /><br />
      <sub><b>User Acceptance Testing (N = 10)</b> — Overall <code>3.85 / 5</code> across 4 HQ Admins & 6 Operators</sub>
    </td>
  </tr>
</table>

### Two-river field comparison (same `NODE-01` box)

| Field Site | DOE River Context | Live AI Detection | Telemetry & Pure MAX Output |
|---|---|---|---|
| **Sungai Johor** (Kota Tinggi) | Baseline Class II (`WQI 76.5–92.7`) | `0` floating trash, `NORMAL` water | **0% SAFE** (clean baseline) |
| **Sungai Skudai** (Johor Bahru) | Borderline Class II–III (tributaries III–IV) | `5` floating trash flagged live | `max(50, 26)` = **50% ELEVATED** (auto task opened) |

### Verified metrics

| Area | Measured Result | Details |
|---|---|---|
| **YOLO11n Validation** | **`97.43%` mAP@50** (`80.04%` mAP@50–95) | `94.50%` precision, `96.92%` recall (`person 99.5%`, `floating_debris 95.3%`) |
| **Clean-Water False Murky Rate** | **`0.0%`** (`0 / 24` unseen clean frames) | Down from `1` false murky and `6` false positives on legacy baseline |
| **Inference Speed** | **`28.28 ms/frame`** (GPU) / `~272 ms` (EC2 CPU) | `~35 FPS` on GPU, `~3.7 FPS` live on CPU-only AWS EC2 |
| **Automated Code Tests** | **`22 / 22` passing** (9 test suites + coverage) | Pure MAX, 100 m Haversine GPS geofence, HMAC Activation Gate, Brute-Force Lockout (`429`), Padlock PIN, Gateway security, Reports, Mobile nav |
| **User Acceptance Testing** | **`3.85 / 5`** (`N = 10`: 4 HQ, 6 Operators) | Highest: UI Clarity (`4.4`) & Monitoring (`4.2`); lowest: Inventory (`3.5`) |

> **Reproducibility & Transparency:** Field validation (`97.43% mAP@50`) was measured on our Johor riverbank validation split (`456` frames). See [`docs/BENCHMARKS.md`](./docs/BENCHMARKS.md) for dataset composition, failure cases, and reproducible commands via [`ml/evaluate_benchmark.py`](./ml/evaluate_benchmark.py) (`python ml/evaluate_benchmark.py --synthetic-smoke`).

---

## System architecture & database schema

<p align="center">
  <img src="./assets/architecture.svg" alt="SmartRiver Command System Architecture" width="100%" />
</p>

<p align="center">
  <img src="./assets/evidence/db-erd-8tables.png" alt="SmartRiver 8-Table Supabase PostgreSQL ERD" width="100%" /><br />
  <sub><b>8-Table PostgreSQL 17.1 Schema</b> — <code>sensor_nodes</code>, <code>station_telemetry</code>, <code>work_orders</code>, <code>daily_rondas</code>, <code>operators</code>, <code>audit_ledger</code>, <code>inventory_items</code>, and <code>worker_toolbox_items</code></sub>
</p>

| Layer | Stack | Role |
|---|---|---|
| **Edge Box** | ESP32S-CP2102, MQ-2, DHT11, Sharp GP2Y1014AU0F, 4G RTSP camera, 18V solar + 12V SLA | Above-bank sensing and video over 4G/Wi-Fi |
| **Tunnel & AI Server** | Tailscale WireGuard + AWS EC2 Flask + OpenCV + Ultralytics YOLO11n | Live inference, CIE-Lab water scoring, Pure MAX engine, persistent gate state |
| **API Gateway** | Vercel Serverless Edge Proxy ([`api/gateway.ts`](./api/gateway.ts)) | HTTPS termination, `X-Gateway-Key` signing, HMAC activation gate, OWASP/HSTS headers |
| **Database & Auth** | Supabase PostgreSQL 17.1 (8 tables + RLS), PBKDF2 + Bearer tokens | Stores telemetry, work orders, rondas, warehouse/toolbox inventory, and SHA-256 audit chain |
| **Client Apps** | React 19, TypeScript, Vite, Tailwind CSS, Leaflet, Recharts, `liquid-glass-react` | HQ Desktop Dashboard, installable Android PWA, `/demo` split stage, and `/keygen` admin PWA |

---

## UN SDG alignment

<div align="center">
  <img src="./assets/sdg/sdg-06.svg" width="112" alt="SDG 6: Clean Water and Sanitation" />
  &nbsp;
  <img src="./assets/sdg/sdg-09.svg" width="112" alt="SDG 9: Industry, Innovation and Infrastructure" />
  &nbsp;
  <img src="./assets/sdg/sdg-11.svg" width="112" alt="SDG 11: Sustainable Cities and Communities" />
  &nbsp;
  <img src="./assets/sdg/sdg-13.svg" width="112" alt="SDG 13: Climate Action" />
  &nbsp;
  <img src="./assets/sdg/sdg-14.svg" width="112" alt="SDG 14: Life Below Water" />
</div>

<br />

- **SDG 6 (Clean Water and Sanitation):** Spots surface trash, oil slicks, and volatile gas spikes without submerged probe fouling.
- **SDG 9 (Industry, Innovation and Infrastructure):** Low-cost solar ESP32 telemetry paired with hardened cloud APIs and verifiable SHA-256 audit logs.
- **SDG 11 (Sustainable Cities and Communities):** Cuts urban river incident response time through automated photo-backed dispatch and 100 m GPS check-ins.
- **SDG 13 (Climate Action):** Runs off-grid on an 18V solar panel and 12V battery, reducing unnecessary patrol vehicle trips.
- **SDG 14 (Life Below Water):** Catches plastic waste and chemical discharge in inland rivers before it reaches coastal waters.

---

## Reproducible local setup & mock hardware mode

You do **not** need an ESP32 station, AWS EC2, Vercel, or Supabase account to run SmartRiver Command locally.

### Option A: 1-Command Mock Hardware Mode (Node.js 22+)
```bash
git clone https://github.com/hyik007/smartriver-command.git
cd smartriver-command
npm ci
npm run dev:mock
```
Opens the live UI at `http://localhost:5173` backed by [`scripts/mock-edge-server.mjs`](./scripts/mock-edge-server.mjs) and [`scripts/seed-mock-data.json`](./scripts/seed-mock-data.json) (`HQ-ADMIN / admin123` or `WORKER-01 / 1234`). Cycle simulated river states anytime via `curl -X POST http://127.0.0.1:8080/api/mock/next-scenario`.

### Option B: Self-Hosted Docker Compose
```bash
docker compose up --build
```
Launches the self-hosted `mock-edge` backend (`:8080`) and web frontend (`:4173`) with zero cloud dependencies. See [`docs/DEPLOYMENT.md`](./docs/DEPLOYMENT.md) for full self-hosting instructions.

### Run Typecheck, Tests, Coverage & Benchmark Smoke
```bash
npm run typecheck                                        # Static TypeScript check
npm run test:coverage                                    # 9 test suites (22/22) + native coverage report
python ml/evaluate_benchmark.py --synthetic-smoke        # Reproducible CIE-Lab & Pure MAX eval check
python ml/evaluate_benchmark.py --sample-frames          # Real Johor river sample-frame CIE-Lab check
npm run build                                            # Production bundle build (sourcemap: false)
```

---

## Documentation index

| Document | Purpose |
|---|---|
| [`docs/ARCHITECTURE.md`](./docs/ARCHITECTURE.md) | System architecture, trust boundaries, 8-table ERD & bundle isolation |
| [`docs/API_REFERENCE.md`](./docs/API_REFERENCE.md) | Full HTTP endpoint schemas, auth headers & error status codes |
| [`docs/DEPLOYMENT.md`](./docs/DEPLOYMENT.md) | Zero-hardware mock mode, Docker Compose, Linux self-hosting & cloud setup |
| [`docs/RUNBOOK.md`](./docs/RUNBOOK.md) | Production operations, secret rotation, kill-switch & ESP32 fault triage |
| [`docs/BENCHMARKS.md`](./docs/BENCHMARKS.md) | Dataset spec, reproducible CLI commands, metrics & known failure cases |
| [`LICENSE-RATIONALE.md`](./LICENSE-RATIONALE.md) | Why the repo is currently proprietary, what is permitted & V3.0 OSI path |
| [`THIRD_PARTY_LICENSES.md`](./THIRD_PARTY_LICENSES.md) | Full dependency audit including Ultralytics `AGPL-3.0` compatibility obligations |
| [`SECURITY.md`](./SECURITY.md) | STRIDE threat model, residual risks & private vulnerability disclosure |
| [`CONTRIBUTING.md`](./CONTRIBUTING.md) & [`ROADMAP.md`](./ROADMAP.md) | Local dev workflow, PR checklist, `good first issue` guide & V2.2/V3.0 plan |

### Repository layout

```text
smartriver-command/
├── .github/                  # CI + coverage + secret guard, CodeQL SAST, Dependabot, Issue/PR templates
├── api/                      # Allowlisted HTTPS gateway, HMAC activation gate & KeyGen endpoints
├── src/                      # React 19 + TypeScript HQ Dashboard, Worker PWA, DualDemoView, KeyGen PWA
├── scripts/                  # Mock hardware edge server, local seed data & 1-command dev runner
├── tests/                    # 9 Node.js test suites (22/22 passing: Pure MAX, Geofence, HMAC, Lockout)
├── ml/                       # YOLO11n training, inference, CIE-Lab calibration & evaluate_benchmark.py
├── docs/                     # Architecture, API Reference, Self-Hosting Deployment, Runbook & Benchmarks
├── android/                  # Android WebView wrapper project
├── assets/                   # Hero banner, architecture diagram, UN SDG icons & 23 real evidence photos
├── Dockerfile                # Multi-stage self-hosted container build
├── docker-compose.yml        # 1-command local/self-hosted mock-edge + web stack
├── .env.example              # Documented environment variable template (zero secrets)
├── LICENSE & LICENSE-RATIONALE.md
├── THIRD_PARTY_LICENSES.md   # Full dependency & AGPL-3.0 compatibility audit
├── SECURITY.md               # STRIDE threat model & disclosure policy
├── CONTRIBUTING.md, CODE_OF_CONDUCT.md, ROADMAP.md, CHANGELOG.md & CITATION.cff
```

---

## Known V1 limits and next steps

- **Daytime optical scope:** V1 relies on a standard RGB camera; adding IR or thermal optics is planned for 24-hour visual detection.
- **Overcast battery autonomy:** Continuous 4G streaming draws steady power; ESP32 deep-sleep and duty-cycled camera wake-up are planned for multi-day monsoon cloud cover.
- **Mobile spare-part logging:** UAT testers gave Inventory the lowest score (`3.5 / 5`), so adding one-tap common spare-part presets for field operators is next on the UI backlog.
- **Relative gas sensing:** MQ-2 acts as a fast early-warning VOC/smoke trigger rather than lab-grade gas chromatography, designed to dispatch certified DOE/JAS sampling quickly.

---

## Licenses and open-source credits

### Project license (explicit decision — see [`LICENSE-RATIONALE.md`](./LICENSE-RATIONALE.md))
- **SmartRiver Command:** Currently Proprietary — All Rights Reserved ([`LICENSE`](./LICENSE) · [`NOTICE`](./NOTICE)). We intentionally retained the proprietary license rather than silently switching to MIT/Apache-2.0 because of joint FYP co-authorship, anti-commercial-copying intent, and the `AGPL-3.0` detector boundary in `ml/`.
- **What Is Permitted:** Public code inspection, academic citation ([`CITATION.cff`](./CITATION.cff)), and running locally in Mock Hardware Mode for evaluation and verification. Commercial reuse, SaaS re-hosting, and derivative commercial products require a signed license. See [`LICENSE-RATIONALE.md`](./LICENSE-RATIONALE.md) for the planned V3.0 OSI-licensing checklist.
- **Third-Party License Compatibility:** We do **not** claim permissive open-source reuse across `ml/` while Ultralytics YOLO11n (`AGPL-3.0`) is used. Full compatibility obligations and Apache-2.0 detector migration paths are documented in [`THIRD_PARTY_LICENSES.md`](./THIRD_PARTY_LICENSES.md).

### Third-party open-source stack
SmartRiver Command builds on open-source software, AI models, and public datasets. Full versions, upstream links, and attribution notices live in [`THIRD_PARTY_LICENSES.md`](./THIRD_PARTY_LICENSES.md).

| Category | Technologies & Libraries Used | License |
|---|---|---|
| **Database & Cloud** | [Supabase](https://github.com/supabase/supabase) (`@supabase/supabase-js` · MIT, Platform · Apache-2.0), PostgreSQL 17.1 (PostgreSQL License), [Tailscale](https://github.com/tailscale/tailscale) (BSD-3-Clause), Vercel, AWS EC2 | MIT / Apache-2.0 / BSD-3-Clause |
| **AI & Computer Vision** | [Ultralytics YOLO11n](https://github.com/ultralytics/ultralytics) (AGPL-3.0, academic/research use), [PyTorch](https://github.com/pytorch/pytorch) (BSD-3-Clause), [OpenCV](https://github.com/opencv/opencv) (Apache-2.0), [NumPy](https://github.com/numpy/numpy) (BSD-3-Clause), [Flask](https://github.com/pallets/flask) (BSD-3-Clause) | AGPL-3.0 / BSD-3-Clause / Apache-2.0 |
| **Frontend & Liquid Glass UI** | [React 19](https://github.com/facebook/react) (MIT), [TypeScript](https://github.com/microsoft/TypeScript) (Apache-2.0), [Vite](https://github.com/vitejs/vite) (MIT), [Tailwind CSS](https://github.com/tailwindlabs/tailwindcss) (MIT), [liquid-glass-react](https://github.com/rdev/liquid-glass-react) (MIT), [Glisse](https://www.npmjs.com/package/glisse) (MIT), [Recharts](https://github.com/recharts/recharts) (MIT), [Lucide](https://github.com/lucide-icons/lucide) (ISC), [Leaflet](https://github.com/Leaflet/Leaflet) (BSD-2-Clause) | MIT / Apache-2.0 / ISC / BSD-2-Clause |
| **ESP32 Firmware** | [Arduino Core for ESP32](https://github.com/espressif/arduino-esp32) (LGPL-2.1), [Adafruit DHT Library](https://github.com/adafruit/DHT-sensor-library) (MIT) | LGPL-2.1 / MIT |
| **Maps, Data & Fonts** | [OpenStreetMap & Nominatim](https://www.openstreetmap.org/copyright) (ODbL 1.0), Esri World Imagery, [Open-Meteo Air Quality API](https://open-meteo.com) (CC BY 4.0), Plus Jakarta Sans & JetBrains Mono (SIL OFL-1.1) | ODbL 1.0 / CC BY 4.0 / OFL-1.1 |

---

## Team and contact

- **Built by:** Law Hong Yik (`D250180B`, [@hyik007](https://github.com/hyik007)) and Tan Chun Kiat (`D250184B`)
- **Supervisor:** Ts. So Yong Quay
- **Programme:** Department of Computer Science, Southern University College (`CSIS3003 / CSIS3103 · 2026C`)
- **WhatsApp:** [+60 10-768 1707](https://wa.me/60107681707) (activation codes, pilots, demos, or technical questions)
