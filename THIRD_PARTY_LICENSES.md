# Third-Party Licenses & Compatibility Audit

SmartRiver Command itself is governed by a **Proprietary License** ([`LICENSE`](./LICENSE); see [`LICENSE-RATIONALE.md`](./LICENSE-RATIONALE.md) for why this repository does **not** claim permissive OSI open-source reuse).

Every third-party package, AI framework, map dataset, and cloud service used by this project is listed below with its verified license and compatibility obligations.

---

## Critical Compatibility Note: Ultralytics YOLO11n (`AGPL-3.0`)

The computer-vision scripts in [`ml/smartriver_ai.py`](./ml/smartriver_ai.py) and [`ml/train_smartriver_ml.py`](./ml/train_smartriver_ml.py) import `ultralytics` (YOLO11n), which is dual-licensed by Ultralytics under **GNU AGPL-3.0** and a paid **Ultralytics Enterprise License**.

**What this means legally and architecturally:**
- **Academic & non-commercial research:** Permitted under AGPL-3.0 when corresponding source code of the AGPL-covered service is made available in compliance with AGPL-3.0 terms.
- **Process boundary:** The React/TypeScript web app (`src/`), Vercel gateway (`api/`), and unit test suite (`tests/`) use **only permissive licenses** (`MIT`, `Apache-2.0`, `BSD-2/3-Clause`, `ISC`) and never import `ultralytics` directly; they communicate with the edge inference server strictly over HTTP/JSON and MJPEG streams.
- **Commercial deployment requirement:** Before any closed-source commercial or municipal deployment of SmartRiver Command, operators **must** either:
  1. Obtain an official **Ultralytics Enterprise License**, **or**
  2. Comply fully with **AGPL-3.0** network-disclosure obligations for the Python inference service, **or**
  3. Swap the `ml/` detector to a permissively licensed **Apache-2.0** alternative (e.g., **RT-DETR** / **ONNX Runtime**).
- **No false claims:** Because of both the proprietary root [`LICENSE`](./LICENSE) and the `AGPL-3.0` detector in `ml/`, this repository explicitly does **not** advertise permissive open-source redistribution.

---

## 1. Frontend & Tooling Packages (`package.json` — All Permissive)

| Package | Version | Role | Verified License | Compatible with Permissive Web Build? |
|---|---|---|---|---|
| `react` & `react-dom` | `19.1.0` | UI runtime (HQ, Worker PWA, `/demo`, `/keygen`) | **MIT** | Yes |
| `@supabase/supabase-js` | `2.120.0` | PostgreSQL client, Realtime, Auth & Storage | **MIT** | Yes |
| `liquid-glass-react` | `^1.1.1` | SVG refraction & specular effects on `/keygen` | **MIT** | Yes |
| `glisse` | `^1.0.2` | Segmented controls & mobile tab bars | **MIT** | Yes |
| `leaflet` | `^1.9.4` | Interactive GIS river map & 100 m geofence | **BSD-2-Clause** | Yes |
| `recharts` | `^2.15.3` | Historical sensor telemetry charts | **MIT** | Yes |
| `lucide-react` | `^0.511.0` | Vector UI iconography | **ISC** | Yes |
| `tailwindcss` & `@tailwindcss/vite` | `^4.1.8` | Utility CSS & build plugin | **MIT** | Yes |
| `vite` | `^6.3.5` | Multi-entry bundler & dev server | **MIT** | Yes |
| `typescript` | `~5.8.3` | Static type checking | **Apache-2.0** | Yes |

---

## 2. AI, Computer Vision & Edge Server (`ml/` & EC2)

| Component | Role | Verified License | Copyleft / Commercial Obligation |
|---|---|---|---|
| **Ultralytics YOLO11n** (`ultralytics`) | River object detection (`person`, `floating_debris`, `boat_vessel`) | **AGPL-3.0** | **Strong network copyleft** — requires AGPL-3.0 compliance, Enterprise License, or Apache-2.0 replacement for closed commercial use |
| **PyTorch** (`torch`) | Neural network training & inference | **BSD-3-Clause** | Permissive (retain copyright notice) |
| **OpenCV** (`opencv-python`) | RTSP decoding, CIE-Lab water analysis, Laplacian/Canny tamper check | **Apache-2.0** | Permissive (retain LICENSE & NOTICE) |
| **NumPy** (`numpy`) | Array & ΔE distance calculations | **BSD-3-Clause** | Permissive (retain copyright notice) |
| **Flask** | Edge REST API, `/video_feed` streamer & persistent gate state | **BSD-3-Clause** | Permissive (retain copyright notice) |

---

## 3. Infrastructure, Firmware, Maps & External APIs

| Resource | Role | License / Terms | Notes |
|---|---|---|---|
| **Supabase / PostgreSQL 17.1** | Managed Postgres, RLS, Realtime & Storage | **Apache-2.0** / **PostgreSQL License** | Self-hostable via open-source Supabase or standard PostgreSQL |
| **Tailscale** | Private WireGuard VPN tunnel for 4G RTSP | **BSD-3-Clause** (client) | Can be replaced with self-hosted WireGuard / Headscale |
| **Arduino Core for ESP32** | Firmware runtime on `ESP32S-CP2102` | **LGPL-2.1** | Standard Espressif ESP32 SDK terms |
| **Adafruit DHT Library** | DHT11 temperature/humidity driver | **MIT** | Permissive |
| **OpenStreetMap & Nominatim** | Street tiles & reverse geocoding | **ODbL 1.0** | Attribution required (`© OpenStreetMap contributors`); respect Nominatim usage policy |
| **Esri World Imagery** | Optional satellite basemap | Esri ArcGIS Online Terms | Attribution required; commercial SLA required for high-volume commercial apps |
| **Open-Meteo Air Quality API** | Offline fallback PM2.5 / PM10 / AQI | **CC BY 4.0** (non-commercial) | Commercial API plan required for commercial deployment |
| **Plus Jakarta Sans & JetBrains Mono** | UI & monospace typography | **SIL OFL-1.1** | Permissive font license |
| **UN SDG Icons** | Sustainability badges in docs | UN SDG Guidelines | Informational / educational alignment use |
