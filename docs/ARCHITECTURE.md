# SmartRiver Command — System Architecture

<p align="center">
  <img src="../assets/architecture.svg" alt="SmartRiver Command System Architecture" width="100%" />
</p>

## 1. Architectural Principles

1. **Zero Water Contact (Anti-Fouling Edge):** All hardware mounts above the riverbank (18V solar + 12V SLA battery + IP65 ESP32 enclosure + 4G RTSP dome camera), avoiding biofouling, silt abrasion, and chemical corrosion of submerged probes.
2. **Eclipsing-Free Risk Aggregation (Pure MAX):** Rather than summing weighted sensor scores (which dilutes a single critical hazard when other sensors read zero), every sensor scales independently to `0–100%` and the worst hazard governs (`src/lib/riskScore.ts`):
   ```text
   Risk Score = MAX(Trash %, Gas %, Dust %, Water Color %, Heat %, Tamper %)
   ```
3. **Process-Isolated AI Engine:** The React/TypeScript web app (`src/`) and Edge API Gateway (`api/gateway.ts`) communicate with the Python computer-vision server (`ml/`) purely over HTTP/JSON and MJPEG streams, preserving clean deployment and licensing boundaries (see [`../THIRD_PARTY_LICENSES.md`](../THIRD_PARTY_LICENSES.md)).
4. **Defense-in-Depth Without Obscurity:** Security relies on cryptographic tokens (`HMAC-SHA256` cookies, 256-bit `X-Gateway-Key` service auth, PBKDF2 operator auth, PostgreSQL RLS, and SHA-256 hash-chained audit logs) — never on hiding code or server IPs.

---

## 2. End-to-End Data Flow

```text
[ESP32S-CP2102 Rev 5.0] ──(POST /api/sensors, 2s)──┐
   MQ-2, Sharp Dust, DHT11                         │
                                                   ▼
[4G RTSP Dome Camera] ──(WireGuard/Tailscale)──► [Edge AI & API Server (Flask / Mock Edge)]
                                                   │  • YOLO11n + 3-frame tracker
                                                   │  • CIE-Lab ΔE water-color ML
                                                   │  • Laplacian/Canny tamper check
                                                   │  • Pure MAX engine + Gate state
                                                   ▼
                                          [HTTPS Edge Proxy (api/gateway.ts)]
                                             • HMAC Activation Gate & Rate Limiter
                                             • Strict Route Allowlist & OWASP Headers
                                                   │
                         ┌─────────────────────────┴──────────────────────────┐
                         ▼                                                    ▼
              [Browser Clients (React 19)]                         [PostgreSQL 17.1 (8 Tables)]
               • HQ Desktop Command Console                         • Realtime work_orders & rondas
               • Android Field Worker PWA                           • Warehouse & toolbox inventory
               • /demo Split-Screen Stage                           • SHA-256 audit_ledger
               • /keygen Liquid Glass Admin PWA
```

---

## 3. Database Schema (8 Tables, PostgreSQL 17.1)

<p align="center">
  <img src="../assets/evidence/db-erd-8tables.png" alt="SmartRiver 8-Table PostgreSQL ERD" width="100%" />
</p>

| Table | Purpose |
|---|---|
| `sensor_nodes` | Station metadata, GPS coordinates, RTSP metadata, and hashed physical padlock PIN (`padlock_pin_hash`) |
| `station_telemetry` | Time-series telemetry snapshots (`temperature`, `humidity`, `gas_level`, `dust_density`, `debris_count`, `river_color`, `risk_score`) |
| `work_orders` | Auto-dispatched & manual field tasks including triggering CCTV snapshot and `proof_imgs` JSONB closure photos |
| `daily_rondas` | Routine patrol check-ins with Haversine distance-to-station (`<= 100 m`) or mandatory off-site approval note |
| `operators` | HQ Admin and Field Operator identities, roles, and PBKDF2 password hashes |
| `inventory_items` | Central HQ Warehouse spare parts, min-stock thresholds, and High-Wear flags |
| `worker_toolbox_items` | Per-operator vehicle toolbox spares deducted automatically on field repair closure |
| `audit_ledger` | Append-only SHA-256 hash-chained operational and compliance events (`prev_hash` → `hash`) |

---

## 4. Client Bundle Isolation

- `index.html` (`src/main.tsx`) loads **only** the `~8.7 kB` `ActivationGate` shell.
- `src/App.tsx` (HQ Dashboard + Worker PWA + `/demo`) is lazy-loaded via `React.lazy()` only after `/api/access` confirms an active session or open-gate mode.
- `keygen.html` (`src/keygenMain.tsx`) is an independent Vite entry point for the installable Owner KeyGen Admin PWA (`/keygen`).
- Production builds enforce `sourcemap: false` (verified automatically by `.github/workflows/ci.yml`).
