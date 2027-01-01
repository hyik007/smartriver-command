<div align="center">

<img src="./assets/hero-banner.svg" alt="SmartRiver Command — Contactless Solar IoT and YOLO11n River Surveillance" width="100%" />

<br />

# SmartRiver Command

Contactless solar IoT and YOLO11n river monitoring built for Malaysian waterways.  
Detects floating trash, oil slicks, toxic gas, smoke, and camera tampering in real time, then dispatches field crews with photo proof and safety warnings.

<p>
  <a href="https://smartriver-command.vercel.app">
    <img src="https://img.shields.io/badge/Live_App-smartriver--command.vercel.app-0d9488?style=for-the-badge&logo=vercel&logoColor=white" alt="Live App" />
  </a>
  <a href="https://smartriver-command.vercel.app/demo">
    <img src="https://img.shields.io/badge/Split_Demo-HQ_%2B_Android_Worker-0284c7?style=for-the-badge&logo=googlechrome&logoColor=white" alt="Dual Role Demo" />
  </a>
  <a href="#testing-and-local-setup">
    <img src="https://img.shields.io/badge/Unit_Tests-18%2F18_Passing-16a34a?style=for-the-badge&logo=node.js&logoColor=white" alt="18/18 Tests Passing" />
  </a>
  <a href="#field-results-and-ai-benchmarks">
    <img src="https://img.shields.io/badge/YOLO11n-97.43%25_mAP%4050-4f46e5?style=for-the-badge" alt="YOLO11n 97.43% mAP@50" />
  </a>
  <a href="https://wa.me/60107681707">
    <img src="https://img.shields.io/badge/WhatsApp-Contact_Team-25D366?style=for-the-badge&logo=whatsapp&logoColor=white" alt="WhatsApp Contact" />
  </a>
</p>

[Live Portal](https://smartriver-command.vercel.app) · [1-Click Split Demo](https://smartriver-command.vercel.app/demo) · [Pure MAX Risk Model](#pure-max-risk-scoring) · [Field Proof](#field-results-and-ai-benchmarks) · [Architecture](#system-architecture) · [Run Locally](#testing-and-local-setup) · [Contact](#team-and-contact)

</div>

---

## The problem we built this for

Manual water sampling in Johor rivers happens too late to stop acute dumping. Submerged probes have a different problem: algae, silt, and acidic runoff foul them within weeks, and crews spend more time cleaning sensors than catching pollution.

In late 2025, a burst sand-mining washing pond on Sungai Johor spiked turbidity from roughly 400 NTU to 37,400 NTU and shut down four water treatment plants. Meanwhile, urban tributaries feeding Sungai Skudai (such as Sungai Danga, Sungai Kempas, and Sungai Melana) drop to DOE Class III and IV from sewage, illegal dumping, and floating waste.

SmartRiver Command mounts everything **above the riverbank with zero water contact**. A solar ESP32 box reads gas, dust, and temperature every 2 seconds while a 4G camera streams video into a river-tuned YOLO11n + CIE-Lab pipeline on AWS EC2. When something spikes, HQ sees the live frame and risk score, and the field operator's Android PWA pops a sensor warning banner and an open task with the CCTV photo attached.

---

## Live demo (activation protected)

- **Main Portal:** [https://smartriver-command.vercel.app](https://smartriver-command.vercel.app)
- **1-Click Dual-Role Demo:** [https://smartriver-command.vercel.app/demo](https://smartriver-command.vercel.app/demo) — opens the Chrome Desktop HQ Admin dashboard on the left and the Android Field Worker PWA on the right in isolated live sessions, with zero-reload switching between Split View, HQ Chrome, and Android Worker.
- **Activation Code Required:** Both the live portal and all backend proxy APIs (`/api/sensors`, `/api/rbac`, `/video_feed`, evidence images) are protected by a server-enforced HMAC activation gate. To request a guest demo code, message **Law Hong Yik on WhatsApp at [+60 10-768 1707](https://wa.me/60107681707)**.

---

## What the system actually does

### 1. Contactless riverbank hardware (`NODE-01`, Rev 5.0)
- **Power:** 18V solar panel, PWM charge controller, 12V 7.2Ah SLA battery, and regulated 5V/3.3V rails (off-grid operation).
- **Sensors:** `ESP32S-CP2102` polling an **MQ-2** combustible/VOC gas sensor, **Sharp GP2Y1014AU0F** RC-filtered optical dust sensor, and **DHT11** temperature/humidity sensor (3.3V, data on GPIO 4) every 2 seconds over 4G/Wi-Fi.
- **Vision & Security:** Weatherproof 4G RTSP dome camera routed through a Tailscale WireGuard tunnel (no 4G CGNAT port-forwarding hacks), plus a physical combination padlock (`PART-LOCK`) tied to the app's geofenced Padlock Vault.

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
| **Automated Code Tests** | **`18 / 18` passing** (7 test suites) | Activation Gate, Pure MAX, 100 m GPS, Padlock PIN, Gateway security, Reports, Mobile nav |
| **User Acceptance Testing** | **`3.85 / 5`** (`N = 10`: 4 HQ, 6 Operators) | Highest: UI Clarity (`4.4`) & Monitoring (`4.2`); lowest: Inventory (`3.5`) |

---

## System architecture

<p align="center">
  <img src="./assets/architecture.svg" alt="SmartRiver Command System Architecture" width="100%" />
</p>

| Layer | Stack | Role |
|---|---|---|
| **Edge Box** | ESP32S-CP2102, MQ-2, DHT11, Sharp GP2Y1014AU0F, 4G RTSP camera, 18V solar + 12V SLA | Above-bank sensing and video over 4G/Wi-Fi |
| **Tunnel & AI Server** | Tailscale WireGuard + AWS EC2 Flask + OpenCV + Ultralytics YOLO11n | Live inference, CIE-Lab water scoring, Pure MAX engine, snapshot capture |
| **API Gateway** | Vercel Serverless Edge Proxy ([`api/gateway.ts`](./api/gateway.ts)) | HTTPS termination, strict route allowlist, payload caps, OWASP/HSTS headers, offline fallback |
| **Database & Auth** | Supabase PostgreSQL 17.1 (8 tables + RLS), PBKDF2 + Bearer tokens | Stores `sensor_nodes`, `station_telemetry`, `work_orders`, `daily_rondas`, `inventory_items`, `worker_toolbox_items`, `operators`, `audit_ledger` |
| **Client Apps** | React 19, TypeScript, Vite, Tailwind CSS, Leaflet, Recharts, `sw.js` | HQ Desktop Dashboard, installable Android PWA, and `/demo` dual-view stage |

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

## Testing and local setup

```bash
git clone https://github.com/hyik007/smartriver-command.git
cd smartriver-command
npm install
npm run dev
```

Run the automated test suite and production build:

```bash
# Run all 7 Node.js test suites (18/18 passing)
node --experimental-strip-types --test tests/*.test.mjs

# Type-check and build production bundle
npm run build
```

### Repository layout

```text
smartriver-command/
├── api/          # Vercel allowlisted HTTPS gateway + OWASP headers (api/gateway.ts)
├── src/          # React 19 + TypeScript HQ Dashboard, Worker PWA, DualDemoView, Pure MAX engine
├── public/       # PWA manifest, Service Worker (sw.js), icons
├── tests/        # 6 Node.js test suites (15/15 passing)
├── ml/           # YOLO11n training, inference, and CIE-Lab water calibration scripts
├── android/      # Android WebView wrapper project
├── scripts/      # Operational and Supabase sync helpers
├── assets/       # Hero banner, architecture diagram, UN SDG icons
└── docs/         # Specs and design documentation
```

---

## Known V1 limits and next steps

- **Daytime optical scope:** V1 relies on a standard RGB camera; adding IR or thermal optics is planned for 24-hour visual detection.
- **Overcast battery autonomy:** Continuous 4G streaming draws steady power; ESP32 deep-sleep and duty-cycled camera wake-up are planned for multi-day monsoon cloud cover.
- **Mobile spare-part logging:** UAT testers gave Inventory the lowest score (`3.5 / 5`), so adding one-tap common spare-part presets for field operators is next on the UI backlog.
- **Relative gas sensing:** MQ-2 acts as a fast early-warning VOC/smoke trigger rather than lab-grade gas chromatography, designed to dispatch certified DOE/JAS sampling quickly.

---

## License and contact

- **License:** Proprietary — All Rights Reserved ([`LICENSE`](./LICENSE)). Academic inspection is permitted for Southern University College FYP evaluation; commercial use, redistribution, or re-hosting requires written permission.
- **Built by:** Law Hong Yik (`D250180B`, [@hyik007](https://github.com/hyik007)) and Tan Chun Kiat (`D250184B`)
- **Supervisor:** Ts. So Yong Quay
- **Programme:** Department of Computer Science, Southern University College (`CSIS3003 / CSIS3103 · 2026C`)
- **WhatsApp:** [+60 10-768 1707](https://wa.me/60107681707) (activation codes, pilots, demos, or technical questions)
