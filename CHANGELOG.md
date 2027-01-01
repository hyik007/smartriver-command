# Changelog

All notable changes to **SmartRiver Command** are documented in this file.

## [2.2.0] — 2027-01-01
### Added
- **Zero-Hardware Reproducibility & Self-Hosting:** Zero-dependency mock edge server (`scripts/mock-edge-server.mjs`), Malaysian river seed data (`scripts/seed-mock-data.json`), 1-command `npm run dev:mock`, and `Dockerfile` + `docker-compose.yml`.
- **Expanded Core Tests & Coverage (`22/22` across 9 suites):** Added Haversine 100 m GPS geofence tests (`tests/geofence.test.mjs`), end-to-end brute-force lockout / single-use burn / hardware bounds tests (`tests/bruteForceLockout.test.mjs`), `npm run typecheck`, and native Node.js coverage reporting (`npm run test:coverage`).
- **Reproducible Evaluation CLI (`ml/evaluate_benchmark.py`):** Added `--synthetic-smoke` and real bundled Johor river `--sample-frames` CIE-Lab verification (both verified in GitHub Actions CI).
- **License Rationale, AGPL-3.0 Audit & STRIDE Threat Model:** Added `LICENSE-RATIONALE.md`, updated `THIRD_PARTY_LICENSES.md` with explicit Ultralytics `AGPL-3.0` compatibility obligations, rewrote `SECURITY.md` with a full STRIDE threat model, and added `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `ROADMAP.md`, plus `docs/` (`ARCHITECTURE`, `API_REFERENCE`, `DEPLOYMENT`, `RUNBOOK`, `BENCHMARKS`, `ESP32_SENSOR_AUTH`).
- **Supply-Chain Security & Governance:** Enabled CodeQL SAST (`javascript-typescript` & `python`), grouped weekly Dependabot updates, `npm audit` CI gate, `main` branch protection, and upgraded GitHub Actions to Node 24-ready `checkout@v7`, `setup-node@v7`, and `codeql-action@v4`.

---

## [2.1.0] — 2027-01-01
### Added
- **Apple Liquid Glass KeyGen Admin PWA (`/keygen`):** Installable owner-only PWA built with `liquid-glass-react`, luminous ocean-aurora backdrop, global **Portal Activation Gate ON / OFF** master switch, **Revoke All Guests** kill-switch, and per-code revocation.
- **Hardened 5-Layer Security Architecture:**
  - Direct AWS EC2 IP lock (`403 Forbidden` without 256-bit `X-Gateway-Key`, preserving ESP32 `POST /api/sensors`).
  - Persistent EC2 gate state (`gate_enabled`, `revoked_before_ms`, redeemed 1-time codes, revoked codes, and 5-fail / 15-min `HTTP 429` IP rate limiting).
  - Upgraded 12-character (`48-bit`) HMAC-SHA256 one-time code signatures.
  - Lazy-loaded `App.tsx` bundle (`8.7 kB` gate shell for unactivated visitors) and `sourcemap: false`.
- **Legal & Repository Governance:** Strengthened proprietary no-commercial-reuse `LICENSE` (Malaysian Copyright Act 1987 & Computer Crimes Act 1997), `NOTICE`, `THIRD_PARTY_LICENSES.md`, `SECURITY.md`, `CITATION.cff`, GitHub Actions CI + leak-guardrail workflow, and 16 real project evidence photos in `README.md`.

### Security
- Switched `hyik007/smartriver-command` to **Private** and scrubbed every remaining hardcoded internal EC2/Tailscale IP and Supabase fallback across web, API, Vite, and Android sources (`19/19` unit tests + `12/12` live penetration tests verified).

---

## [2.0.0] — 2026-12-29
### Added
- **Pure MAX Risk Score Engine (`src/lib/riskScore.ts` & EC2 `/home/ubuntu/app.py`):** Replaced weighted-sum scoring with eclipsing-free `MAX(Trash %, Gas %, Dust %, Water Color %, Heat %, Tamper %)` aligned with DOE Malaysia API/IPU, U.S. EPA AQI, and NEA Singapore PSI.
- **1-Click Dual-Role Stage Demo (`/demo`):** Side-by-side Chrome Desktop HQ Admin and Android Worker PWA with zero-reload layout switching.
- **Evidence-First Open Tasks & Worker Safety Banners:** Attached triggering CCTV snapshots and live Pure MAX sensor PPE alerts directly to field operator task cards.
- **Dark Oil / Black Sludge Detection Fix:** Added `L* < 55` and 3D `ΔE ≥ 30` CIE-Lab detection in `ml/smartriver_ai.py`.
- **Hidden Demo Video Switch:** Added owner-only toggle in HQ Settings to switch between real hardware RTSP and recorded Sungai Skudai field video.

---

## [1.5.0] — 2026-12-20
### Added
- **Supabase PostgreSQL 17.1 8-Table Schema + Realtime Sync:** `sensor_nodes`, `station_telemetry`, `work_orders`, `daily_rondas`, `operators`, `audit_ledger`, `inventory_items`, and `worker_toolbox_items`.
- **100 m Haversine GPS Geofence & 60 s Padlock PIN Vault:** Protects physical riverbank enclosure access with optional HQ 2FA approval.
- **Daily Compliance Report & SHA-256 Audit Ledger:** Printable regulatory report aligned with EQA 1974, OSHA 1994, and ISO 14001/45001.
- **Field Validation:** Deployed Rev 5.0 hardware at Sungai Johor (`0% SAFE`) and Sungai Skudai (`5` floating trash, `50% ELEVATED`); completed UAT (`3.85 / 5`, `N = 10`).

---

## [1.0.0] — 2026-11-30
### Added
- Initial contactless solar `ESP32S-CP2102` + MQ-2 + Sharp GP2Y1014AU0F + DHT11 prototype (`NODE-01`), Tailscale 4G RTSP tunnel, river-tuned YOLO11n (`97.43% mAP@50`, `0%` clean-water false murky rate), and Android WebView wrapper.
