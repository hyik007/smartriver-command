# SmartRiver Command — API Reference

All browser traffic passes through the HTTPS gateway (`api/gateway.ts` in Vercel or Vite dev proxy to `scripts/mock-edge-server.mjs` locally).

## Authentication & Error Conventions

| Status | Meaning |
|---|---|
| `200 OK` | Request succeeded |
| `400 Bad Request` | Invalid JSON, disallowed gateway path, or out-of-range telemetry value |
| `401 Unauthorized` | Activation Gate is `ON` and no valid, non-revoked `sr_access_token` cookie is present |
| `403 Forbidden` | Invalid/revoked/already-redeemed activation code, non-owner calling owner-only route, or missing `X-Gateway-Key` on direct backend request |
| `413 Payload Too Large` | Request exceeded gateway cap (`1 MB` JSON, `12 MB` image upload, or `4 KB` direct sensor POST) |
| `429 Too Many Requests` | Brute-force lockout (`5` failed `/api/activate` tries in `15` min) or sensor POST flood (`< 1.0 s` interval) |

---

## 1. Activation Gate & Owner KeyGen Endpoints

### `GET /api/access`
Check whether the Activation Gate is enabled and whether the current browser session cookie is valid.

- **Auth:** Public
- **Response (`200`):**
```json
{
  "ok": true,
  "gate_enabled": true,
  "activated": false,
  "label": null,
  "expires_at": null
}
```

### `POST /api/activate`
Redeem an Owner Master Code, static guest code, or cryptographic one-time code (`SRC-Q...` / `SRC-T...`). Sets `HttpOnly; Secure; SameSite=Lax` cookie `sr_access_token` on success.

- **Auth:** Public (rate-limited: `5` failures / `15` min → `429`)
- **Request:**
```json
{ "code": "SRC-Q1H-XXXXX-XXXX-XXXXXXXXXXXX" }
```
- **Response (`200`):**
```json
{
  "ok": true,
  "gate_enabled": true,
  "activated": true,
  "label": "OTK_1H",
  "expires_at": 1798784587527
}
```

### `POST /api/deactivate`
Clears the browser's `sr_access_token` cookie immediately (`Max-Age=0`).

### `POST /api/keygen`
Generate a signed 12-character (`48-bit`) HMAC-SHA256 guest access code.

- **Auth:** Owner cookie (`OWNER*` or `ADMIN` label) required (`403` otherwise)
- **Request:**
```json
{ "duration": "1h", "one_time": true }
```
  - Allowed `duration` values: `"15m"`, `"1h"`, `"6h"`, `"24h"`, `"7d"`
- **Response (`200`):**
```json
{
  "ok": true,
  "code": "SRC-Q1H-HUKHA-LS99-2E1B72F322F5",
  "duration": "1h",
  "one_time": true,
  "redeem_expires_at": 1798781640000,
  "session_ttl_sec": 3600
}
```

### `POST /api/gate_control`
Owner-only live control over the persistent Activation Gate state.

- **Auth:** Owner cookie required (`403` otherwise)
- **Actions:**
  - `{ "action": "status" }` → returns `gate_enabled`, `revoked_before_ms`, `redeemed_count`, `revoked_codes`
  - `{ "action": "set_gate_enabled", "enabled": false }` → toggles portal lock `OFF` / `ON` globally
  - `{ "action": "revoke_all_guests" }` → updates `revoked_before_ms` to current timestamp, invalidating all active guest cookies immediately (Owner remains active)
  - `{ "action": "revoke_code", "code": "SRC-..." }` → permanently blocks a specific issued code

---

## 2. Telemetry, Vision & Operational Endpoints

All endpoints below require an active session cookie when `gate_enabled` is `true` (`401` otherwise).

| Method & Route | Description |
|---|---|
| `GET /api/sensors` | Returns live station telemetry, Pure MAX risk score/tier, hardware module health, historical trend array, gallery, and audit entries. Falls back cleanly if edge server is offline. |
| `POST /api/sensors` | Hardware telemetry ingest (`temp`, `hum`, `mq135`/`gas`, `dust`, `debris_count`). Enforces `4 KB` cap, physical sanity bounds, and `1.0 s` per-IP rate limiting. |
| `GET /api/rbac` | Returns station GPS `box_location`, operators, `tasks` (work orders), `rondas`, `inventory`, and `audit` records. |
| `POST /api/action` | Executes operational mutations (`create_task`, task acceptance/closure with proof photos, `reveal_padlock_pin`, ronda check-in, inventory updates). |
| `GET /api/haze` | Regional PM2.5, PM10, and EPA AQI haze status (with Open-Meteo fallback when offline). |
| `GET /api/devices` | Lists registered riverbank monitoring nodes (`NODE-01`, `NODE-02`, ...). |
| `GET /api/snapshot.jpg` | Returns the latest captured JPEG frame from the active station. |
| `GET /video_feed` | Multipart MJPEG (`multipart/x-mixed-replace; boundary=frame`) live AI-annotated video stream. |

---

## 3. Local Mock Mode Helper Endpoint

Available **only** when running `scripts/mock-edge-server.mjs`:

| Method & Route | Description |
|---|---|
| `GET /health` | Returns `{ "ok": true, "mode": "mock-hardware" }` (used by Docker Compose healthcheck) |
| `POST /api/mock/next-scenario` | Cycles simulated river conditions (`Sungai Skudai Elevated` → `Sungai Johor Safe` → `Critical Gas & Oil Spike`) |
