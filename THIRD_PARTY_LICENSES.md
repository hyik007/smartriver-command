# Third-Party Open-Source Licenses & Attributions

SmartRiver Command itself is licensed under its own Proprietary License ([`LICENSE`](./LICENSE)).  
This project is built on top of the open-source libraries, AI frameworks, cloud platforms, map datasets, and fonts listed below. Each third-party component remains subject to its own respective license.

---

## 1. Frontend & UI Packages (`package.json`)

| Package | Version | Role in SmartRiver Command | License | Upstream |
|---|---|---|---|---|
| `react` & `react-dom` | `19.1.0` | Core UI runtime for HQ Dashboard, Worker PWA, `/demo`, and `/keygen` | **MIT** | https://github.com/facebook/react |
| `@supabase/supabase-js` | `2.120.0` | PostgreSQL client, Realtime subscriptions, Auth & Evidence Storage | **MIT** | https://github.com/supabase/supabase-js |
| `liquid-glass-react` | `^1.1.1` | Apple Liquid Glass SVG refraction & specular effects on `/keygen` | **MIT** | https://github.com/rdev/liquid-glass-react |
| `glisse` | `^1.0.2` | Liquid Glass segmented controls & mobile navigation tab bars | **MIT** | https://www.npmjs.com/package/glisse |
| `leaflet` | `^1.9.4` | Interactive GIS river map & 100 m Haversine geofence circle | **BSD-2-Clause** | https://github.com/Leaflet/Leaflet |
| `recharts` | `^2.15.3` | Historical sensor telemetry charts & risk trends | **MIT** | https://github.com/recharts/recharts |
| `lucide-react` | `^0.511.0` | Vector UI iconography across HQ & Worker views | **ISC** | https://github.com/lucide-icons/lucide |
| `tailwindcss` & `@tailwindcss/vite` | `^4.1.8` | Utility-first styling & responsive design tokens | **MIT** | https://github.com/tailwindlabs/tailwindcss |
| `vite` | `^6.3.5` | Multi-entry bundler (`index.html` + `keygen.html`) & code-splitting | **MIT** | https://github.com/vitejs/vite |
| `typescript` | `~5.8.3` | Static type checking across client, Pure MAX engine, and gateway | **Apache-2.0** | https://github.com/microsoft/TypeScript |

---

## 2. AI, Computer Vision & Edge Server Stack (`ml/` & EC2)

| Component | Role in SmartRiver Command | License | Upstream |
|---|---|---|---|
| **Ultralytics YOLO11n** (`ultralytics`) | River-tuned object detection (`person`, `floating_debris`, `boat_vessel`) | **AGPL-3.0** *(academic/research use; commercial enterprise license required for closed commercial redistribution)* | https://github.com/ultralytics/ultralytics |
| **PyTorch** (`torch`) | Neural network inference & model training runtime | **BSD-3-Clause** | https://github.com/pytorch/pytorch |
| **OpenCV** (`opencv-python`) | RTSP frame decoding, CIE-Lab water-color analysis, Laplacian/Canny tamper detection | **Apache-2.0** | https://github.com/opencv/opencv |
| **NumPy** (`numpy`) | Vectorized pixel-space ΔE and statistical baseline computation | **BSD-3-Clause** | https://github.com/numpy/numpy |
| **Flask** | Edge REST API, MJPEG `/video_feed` streamer & persistent gate state store | **BSD-3-Clause** | https://github.com/pallets/flask |

---

## 3. Cloud Infrastructure, Database & Networking

| Platform / Component | Role in SmartRiver Command | License / Terms | Upstream |
|---|---|---|---|
| **Supabase** | Managed PostgreSQL 17.1 (8 tables + RLS), Realtime & Storage | **Apache-2.0** (platform) / **PostgreSQL License** (DB) | https://github.com/supabase/supabase |
| **Vercel** | Global CDN, Serverless HTTPS Proxy (`api/gateway.ts`) & Secrets | Vercel Platform Terms | https://vercel.com |
| **Tailscale** | Private WireGuard mesh tunnel linking 4G RTSP camera to EC2 | **BSD-3-Clause** (open-source client) | https://github.com/tailscale/tailscale |
| **AWS EC2 (Ubuntu)** | Cloud compute host for live YOLO11n + Flask edge backend | AWS Customer Agreement / Ubuntu Licenses | https://aws.amazon.com |

---

## 4. Embedded Hardware Firmware (`NODE-01`)

| Library / SDK | Role in SmartRiver Command | License | Upstream |
|---|---|---|---|
| **Arduino Core for ESP32 (Espressif)** | Firmware runtime on `ESP32S-CP2102` (2-second telemetry POST loop) | **LGPL-2.1** | https://github.com/espressif/arduino-esp32 |
| **Adafruit DHT Sensor Library** | Reading temperature & humidity from DHT11 on GPIO 4 | **MIT** | https://github.com/adafruit/DHT-sensor-library |

---

## 5. Map Data, External APIs, Typography & Icons

| Resource | Role in SmartRiver Command | License / Attribution |
|---|---|---|
| **OpenStreetMap & Nominatim** | Street map tiles & reverse geocoding for river station coordinates | **ODbL 1.0** — `© OpenStreetMap contributors` |
| **Esri World Imagery** | Satellite basemap option in GIS River Map | Esri ArcGIS Online Attribution / Master License |
| **Open-Meteo Air Quality API** | Offline fallback regional PM2.5 / PM10 / EPA AQI haze lookup | **CC BY 4.0** (non-commercial / academic) |
| **Plus Jakarta Sans** & **JetBrains Mono** | UI display & monospace telemetry/code typography via Google Fonts | **SIL Open Font License 1.1 (OFL-1.1)** |
| **UN SDG Icons** | Sustainability alignment visual badges in documentation | United Nations SDG Communication Guidelines |

---

## Compliance Notice

- All third-party trademarks, logos, and copyrights belong to their respective owners.
- Full license texts for all npm dependencies are preserved in `node_modules/*/LICENSE` during installation and builds.
- For commercial deployment of SmartRiver Command, review the **Ultralytics AGPL-3.0 / Enterprise** terms and **Open-Meteo Commercial API** terms alongside the SmartRiver Command proprietary license ([`LICENSE`](./LICENSE)).
