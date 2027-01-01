<div align="center">

<img src="./assets/hero-banner.svg" alt="SmartRiver Command — Contactless Solar IoT &amp; YOLO11n River Surveillance" width="100%" />

<br />

# SmartRiver Command

**Contactless solar IoT and YOLO11n river surveillance platform with real-time risk scoring and tamper-evident audit logging.**

<p>
  <a href="https://smartriver-command.vercel.app">
    <img src="https://img.shields.io/badge/Live_Portal-smartriver--command.vercel.app-0ea5e9?style=for-the-badge&logo=vercel&logoColor=white" alt="Live Portal" />
  </a>
  <a href="#build-verify--deploy">
    <img src="https://img.shields.io/badge/Tests-13%2F13_Passing-10b981?style=for-the-badge&logo=node.js&logoColor=white" alt="13/13 Tests Passing" />
  </a>
  <a href="#system-architecture">
    <img src="https://img.shields.io/badge/YOLO11n-97.43%25_mAP%4050-6366f1?style=for-the-badge" alt="YOLO11n 97.43% mAP@50" />
  </a>
  <a href="https://smartriver-command.vercel.app">
    <img src="https://img.shields.io/badge/PWA-Offline_Ready-f59e0b?style=for-the-badge" alt="PWA Offline Ready" />
  </a>
  <a href="https://wa.me/60107681707">
    <img src="https://img.shields.io/badge/WhatsApp-Contact_Team-25D366?style=for-the-badge&logo=whatsapp&logoColor=white" alt="WhatsApp Contact" />
  </a>
</p>

| [Live Demo](https://smartriver-command.vercel.app) | [SDG Impact](#-un-sustainable-development-goals-sdg-alignment) | [Architecture](#-system-architecture) | [ML Pipeline](./ml) | [API Gateway](./api/gateway.ts) | [Tests](./tests) | [Contact](#-contact--support) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |

</div>

---

## Why SmartRiver Command?

Conventional river monitoring depends on **manual water sampling**—which is slow, infrequent, and misses sudden dumping events—or **submerged probes** that corrode quickly in polluted tropical waterways.

**SmartRiver Command** replaces both with a **contactless, solar-powered IoT + computer-vision surveillance platform**:
- **NODE-01 Edge Box:** Mounted above the waterway, powered by an **18V solar panel → PWM charge controller → 12V 7.2Ah SLA battery**. An **ESP32S-CP2102** reads **MQ-2 gas**, **DHT11 temperature/humidity**, and **RC-filtered Sharp GP2Y1014AU0F optical dust** sensors over 4G/Wi-Fi, paired with a dedicated **9V 4G RTSP dome camera**.
- **AI Vision Pipeline (`ml/`):** A river-tuned **Ultralytics YOLO11n** model combined with a **CIE-Lab water-colour baseline** running on **AWS EC2**.
- **HQ Command Dashboard & Field Mobile PWA (`src/`):** **React 19 + TypeScript + Tailwind CSS + Leaflet/OpenStreetMap + Recharts**, backed by **Supabase PostgreSQL 17.1** with Row Level Security, PBKDF2 + Bearer RBAC, **100 m Haversine GPS geofencing**, a **60-second auto-masked Padlock PIN Vault**, **Warehouse-to-Toolbox inventory reconciliation**, and a **tamper-evident SHA-256 audit chain**.

**Measured Engineering Outcomes:** `97.43% mAP@50` · `94.50% precision` · `96.92% recall` · `28.28 ms/frame` · `0.0% false-murky rate` · `13/13 automated tests passing`.

---

## 🌍 UN Sustainable Development Goals (SDG) Alignment

SmartRiver Command directly supports **5 United Nations Sustainable Development Goals** by turning reactive water cleanup into continuous, solar-powered, evidence-backed river protection:

<div align="center">
  <img src="./assets/sdg/sdg-06.svg" width="128" alt="SDG 6: Clean Water and Sanitation" />
  &nbsp;
  <img src="./assets/sdg/sdg-09.svg" width="128" alt="SDG 9: Industry, Innovation and Infrastructure" />
  &nbsp;
  <img src="./assets/sdg/sdg-11.svg" width="128" alt="SDG 11: Sustainable Cities and Communities" />
  &nbsp;
  <img src="./assets/sdg/sdg-13.svg" width="128" alt="SDG 13: Climate Action" />
  &nbsp;
  <img src="./assets/sdg/sdg-14.svg" width="128" alt="SDG 14: Life Below Water" />
</div>

<br />

| SDG | Target Area | How SmartRiver Command Delivers Measurable Impact |
|---|---|---|
| **SDG 6** — *Clean Water and Sanitation* | Continuous water-quality & pollution surveillance | Detects surface trash (`97.43% mAP@50`), toxic gas spikes (`MQ-2`), and water-colour anomalies (`0.0% false-murky rate`) without corroding submerged sensors. |
| **SDG 9** — *Industry, Innovation and Infrastructure* | Resilient, low-maintenance environmental telemetry | Pairs contactless ESP32 edge hardware with AWS EC2 YOLO11n inference, a hardened Vercel API gateway, and a SHA-256 tamper-evident audit chain. |
| **SDG 11** — *Sustainable Cities and Communities* | Rapid municipal response to waterway hazards | Automatically triggers `>= 70%` CRITICAL alerts with CCTV snapshots and **100 m Haversine geofenced dispatch** to the nearest field operator's mobile PWA. |
| **SDG 13** — *Climate Action* | Zero-grid renewable monitoring infrastructure | NODE-01 runs off-grid on an **18V solar panel + PWM controller + 12V 7.2Ah SLA battery**, cutting field-inspection vehicle trips and grid power usage. |
| **SDG 14** — *Life Below Water* | Stopping river plastic & chemical runoff at the source | Catches illegal dumping and floating debris upstream in rivers before pollutants flow downstream into coastal and marine ecosystems. |

---

## 🏗️ System Architecture

```mermaid
flowchart LR
    subgraph Edge["Contactless Edge Box (NODE-01)"]
        S["18V Solar -> PWM -> 12V 7.2Ah SLA"]
        E["ESP32S-CP2102\n(MQ-2, DHT11, Sharp Dust)"]
        C["9V 4G RTSP Dome Camera"]
    end

    subgraph ML["AI Vision Pipeline (AWS EC2 · ml/)"]
        Y["River-Tuned YOLO11n\n+ CIE-Lab Water Baseline"]
    end

    subgraph Cloud["Cloud, Risk & Security Layer"]
        G["Hardened API Gateway\n(Vercel api/gateway.ts)"]
        DB["Supabase PostgreSQL 17.1\n(8 Tables · RLS · PBKDF2 RBAC)"]
        R["Risk Index Engine (0-100%)\n+ Tamper Override"]
        A["CRITICAL Alerts (>=70%)\n+ Snapshot + 100m Dispatch"]
        H["SHA-256 Audit Chain"]
    end

    subgraph Client["HQ Dashboard & Mobile PWA (src/)"]
        UI["React 19 + TypeScript\nLeaflet Map · Recharts · PIN Vault"]
    end

    S --> E
    E -->|4G / Wi-Fi| G
    C -->|4G RTSP| Y
    Y --> R
    G --> DB
    DB --> R
    R --> A
    A --> H
    DB --> UI
    G --> UI
```

### Transparent Risk Index Formula (`0 – 100%`)

```text
Risk (%) = min(100, Trash(max 50) + Gas(max 40) + Dust(max 15) + WaterColor(max 15) + Heat(max 10))
```
- **Tamper Protection:** Camera tamper or lens obstruction immediately forces **`Risk = 100% (CRITICAL)`**.
- **Automated Escalation:** Any reading **`>= 70%`** triggers a **CRITICAL** alert, captures a CCTV snapshot, writes a linked **SHA-256 audit entry**, and dispatches the nearest field operator within the **100 m Haversine geofence**.

---

## ⚙️ Technical Highlights

| Layer | Technology | Purpose | Why It Matters |
|---|---|---|---|
| **Edge** | ESP32S-CP2102, MQ-2, DHT11, RC-filtered Sharp GP2Y1014AU0F, 9V 4G RTSP dome camera, 18V solar + PWM + 12V 7.2Ah SLA | Contactless river telemetry & live video over 4G/Wi-Fi | Eliminates submerged probe corrosion and operates completely off-grid |
| **ML** | Ultralytics YOLO11n + CIE-Lab water-colour baseline on AWS EC2 (`ml/`) | Real-time floating trash detection & water-colour scoring | `97.43%` mAP@50, `94.50%` precision, `96.92%` recall, `28.28 ms/frame`, `0.0%` false-murky rate |
| **Dashboard** | React 19, TypeScript, Tailwind CSS, Leaflet/OpenStreetMap, Recharts (`src/`, `public/`) | HQ surveillance dashboard & installable Mobile PWA | Unified command view for HQ + offline-resilient mobile workflow via `sw.js` |
| **Database** | Supabase PostgreSQL 17.1 (8-table relational schema) | Stores telemetry, alerts, operators, inventory & audit history | End-to-end operational tracking including Warehouse-to-Toolbox reconciliation |
| **Security** | Supabase RLS, PBKDF2 + Bearer RBAC, 60s auto-masked Padlock PIN Vault, SHA-256 audit chain, Vercel `api/gateway.ts` | Secures API traffic, field site access & incident evidence | Allowlisted serverless proxy with OWASP headers, payload caps, and verifiable audit logs |
| **Deployment** | Vercel serverless + PWA (`smartriver-command.vercel.app`) & AWS EC2 (`ml/`) | Serves HQ web portal, hardened gateway & ML inference | Keeps UI delivery fast while isolating real-time video inference |
| **Testing** | Node native test runner (`node --experimental-strip-types --test tests/*.test.mjs`) | Automated unit verification across 5 test suites | **13/13 passing** with zero external test-framework bloat |

---

## ✨ What Makes SmartRiver Command Different

1. **Zero-corrosion solar hardware:** Replaces fragile submerged probes with an above-water solar ESP32 + 4G RTSP enclosure (`NODE-01`).
2. **Verified, reproducible ML metrics:** Publishes concrete river-tuned YOLO11n + CIE-Lab performance (`97.43% mAP@50`, `28.28 ms/frame`, `0.0% false-murky rate`) instead of vague claims.
3. **Tamper-evident SHA-256 audit chain:** Every `>= 70%` CRITICAL incident links its snapshot, telemetry, and dispatch action into a verifiable hash chain.
4. **Real field-ops workflows built in:** Combines **100 m Haversine geofencing**, a **60-second auto-masked Padlock PIN Vault**, and **Warehouse-to-Toolbox inventory reconciliation**.
5. **Zero-install Mobile PWA with offline fallback:** Operators open the portal straight from any phone browser with `sw.js` offline support and hardened serverless proxy fallbacks.

---

## ⚡ If You Only Have 30 Seconds

1. Open the live portal: **[https://smartriver-command.vercel.app](https://smartriver-command.vercel.app)**
2. Click a **CRITICAL Alert (`>= 70%`)** on the Leaflet GIS map or alert feed to inspect the multi-sensor Risk Index breakdown and CCTV snapshot workflow.
3. Open the **SHA-256 Audit Chain** and **Padlock PIN Vault** panels to see how field dispatch, geofencing, and tamper-evident evidence logging work together.

---

## 🚀 Quickstart

```bash
git clone https://github.com/hyik007/smartriver-command.git
cd smartriver-command
npm install
npm run dev

# Run all 5 automated test suites (13/13 passing)
node --experimental-strip-types --test tests/*.test.mjs
```

### Build, Verify & Deploy

| Command | What It Does | Expected Result |
|---|---|---|
| `npm install` | Installs React 19, TypeScript, Tailwind, Leaflet, Recharts & project dependencies | Clean install (`exit 0`) |
| `npm run dev` | Launches the local Vite dev server for the HQ Dashboard & PWA | Local portal ready in browser |
| `npm run build` | Type-checks and builds the production Vercel bundle | Clean production build in `dist/` |
| `node --experimental-strip-types --test tests/*.test.mjs` | Executes all 5 automated Node.js test suites | **13/13 passing** |

### Repository Structure

```text
smartriver-command/
├── api/          # Hardened Vercel serverless allowlisted API gateway (api/gateway.ts)
├── src/          # React 19 + TypeScript HQ Dashboard & Mobile PWA (components, lib, types)
├── public/       # PWA manifest, Service Worker (sw.js), app icons
├── tests/        # 5 automated Node.js test suites (13/13 passing)
├── ml/           # River-tuned YOLO11n training, inference & CIE-Lab water-colour scripts
├── android/      # Android WebView wrapper project
├── scripts/      # Operational & Supabase sync utilities
├── assets/       # Hero banner & UN SDG visual assets
└── docs/         # Architecture specs & project documentation
```

---

## 🤝 Contribution Roadmap

Interested in contributing? Here are 5 practical **good first issues**:
1. **Add MQ-2 calibration guide** — Document baseline warm-up and gas threshold calibration steps for `NODE-01` in `docs/`.
2. **Document Supabase RLS policies** — Map all 8 PostgreSQL 17.1 tables to their Row Level Security and PBKDF2/Bearer RBAC rules.
3. **Add Playwright smoke test for alert flow** — Automate opening the dashboard, inspecting a `>= 70%` CRITICAL alert, and verifying audit chain rendering.
4. **Improve YOLO11n inference benchmark script** — Add a reproducible CLI benchmark helper in `ml/` to verify latency (`ms/frame`) and CIE-Lab output.
5. **Add Grafana dashboard example** — Contribute an exportable JSON panel template for NODE-01 telemetry and Risk Index trends.

---

## 📦 Release Notes (`v1.0`)

- **Ships in this repo:** React 19 + TypeScript HQ Dashboard & Mobile PWA (`src/`, `public/`), hardened Vercel API gateway (`api/gateway.ts`), river-tuned YOLO11n + CIE-Lab scripts (`ml/`), Android wrapper (`android/`), operational scripts (`scripts/`), and 5 automated test suites (`tests/`).
- **Verified:** `13/13` automated tests passing; production portal live at [smartriver-command.vercel.app](https://smartriver-command.vercel.app).
- **Measured ML accuracy:** `97.43% mAP@50`, `94.50% precision`, `96.92% recall`, `28.28 ms/frame`, and `0.0% false-murky rate` on AWS EC2.
- **Security & operations included:** Supabase PostgreSQL 17.1 8-table schema with RLS, PBKDF2 + Bearer RBAC, 100 m Haversine geofencing, 60s auto-masked Padlock PIN Vault, Warehouse-to-Toolbox reconciliation, and SHA-256 audit chain.
- **Hardware deployment note:** `NODE-01` solar enclosure (`ESP32S-CP2102`, MQ-2, DHT11, RC-filtered Sharp GP2Y1014AU0F, 9V 4G RTSP dome camera) requires physical assembly and local baseline calibration per river site.

---

## 📞 Contact & Support

- **Authors:** Law Hong Yik (`D250180B`, [@hyik007](https://github.com/hyik007)) & Tan Chun Kiat (`D250184B`)
- **Supervisor:** Ts. So Yong Quay
- **Institution:** Department of Computer Science, Southern University College (`CSIS3003 / CSIS3103 · 2026C`)
- **WhatsApp:** **[+60 10-768 1707](https://wa.me/60107681707)** *(For collaboration, deployment, municipal pilots, or research inquiries, WhatsApp is fastest.)*

---

If SmartRiver Command is useful for your environmental monitoring, IoT, or computer-vision work, feel free to clone the repository, open an issue, or bookmark it with a star on GitHub.

<div align="center">
  <sub>SmartRiver Command · Southern University College · WhatsApp: <a href="https://wa.me/60107681707">+60 10-768 1707</a></sub>
</div>
