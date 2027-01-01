# Security Policy & Threat Model

## 1. Scope & Supported Versions

| Component | Target | Status |
|---|---|---|
| Protected HTTPS Gateway & Web App (`api/gateway.ts`, `src/`) | `v2.1.x` | Actively maintained |
| Owner KeyGen Admin PWA (`/keygen`) | `v2.1.x` | Actively maintained |
| Edge AI & Gate State Service (`ml/`, EC2 Flask) | `v2.1.x` | Actively maintained |
| Mock Hardware Mode (`scripts/mock-edge-server.mjs`) | `v2.1.x` | Local dev / CI only (never expose unauthenticated to internet) |

---

## 2. Architecture & Threat Model (STRIDE)

SmartRiver Command does **not** rely on security-by-obscurity (such as repository secrecy or hiding server IP addresses). All core protections are enforced through cryptographic authentication, strict input validation, server-side authorization, and rate limiting across explicit trust boundaries:

```text
[Untrusted Browser]
   │  HTTPS + HttpOnly/Secure/SameSite=Lax HMAC Cookie
   ▼
[Vercel Edge Gateway (api/gateway.ts)]
   │  256-bit X-Gateway-Key (constant-time HMAC compare) + Route Allowlist + Payload Caps
   ▼
[Edge AI & Gate Server]  ◄── (Hardware Telemetry: POST /api/sensors — bounded + rate-limited)
   │
   ▼
[PostgreSQL 17.1 / Supabase RLS + SHA-256 Hash-Chained Audit Ledger]
```

| Threat Category | Concrete Attack Scenario | Enforced Control | Honest Residual Risk & Planned Hardening |
|---|---|---|---|
| **Spoofing** | Forging activation cookies or replaying 1-time guest codes | `HMAC-SHA256` signed cookies (`HttpOnly; Secure; SameSite=Lax`, constant-time compare) + 12-char (`48-bit`) signed 1-time codes persisted to disk on redemption | Cookie theft via compromised client browser; mitigated by short guest TTLs (`15m–7d`) and Owner `revoke_all_guests` epoch invalidation. |
| **Spoofing (Hardware)** | Spoofing fake sensor spikes to `POST /api/sensors` | Strict JSON schema validation, physical range bounds (`temp -10..90`, `gas 0..10000`, `dust 0..10`), `4 KB` body cap, and `1.0 s` per-IP rate limiting (`HTTP 429`) | Physical ESP32 currently posts without mutual TLS / per-device HMAC key to avoid field re-flash; V2.2 firmware adds `X-Sensor-Key` HMAC signing. |
| **Tampering** | Modifying historical operational logs or path-traversal against proxy | SHA-256 hash-chained `audit_ledger` + strict allowlist (`validateGatewayPath`) rejecting `..`, double-encoding, backslashes, and authority `@` injection | Audit chain detects tampering after the fact; external write-once WORM archiving is planned for municipal V2.2. |
| **Repudiation** | Off-site fake worker check-ins or padlock PIN abuse | 100 m Haversine GPS geofence (`evaluateGeofence`) + mandatory off-site reason approval + 60 s timed Padlock Vault + operator audit logging | Client GPS can be mocked on rooted devices; mitigated via photo proof (`1–5` live photos) and HQ 2FA PIN approval option. |
| **Information Disclosure** | Scraping unactivated dashboard bundle, APIs, or secrets in Git | Unauthenticated API requests fail closed (`HTTP 401`); `App.tsx` is lazy-loaded (`8.7 kB` gate shell); `sourcemap: false`; GitHub Secret Scanning + Push Protection + CI secret-leak guardrail | Public repo git history contains legacy non-secret development URLs/IPs; backend APIs remain protected by `X-Gateway-Key` (`HTTP 403`) rather than IP secrecy. |
| **Denial of Service / Brute Force** | Brute-forcing activation codes or flooding gateway uploads | Persistent per-IP lockout after `5` failed `/api/activate` attempts for `15` minutes (`HTTP 429`); strict payload caps (`1 MB` JSON, `12 MB` uploads) | Distributed botnets across many IPs could probe codes; mitigated by `48-bit` cryptographic code entropy and edge WAF rate limits. |
| **Elevation of Privilege** | Guest attempting to toggle gate ON/OFF, generate codes, or revoke users | Server-side `isOwnerLabel()` enforcement on `/api/keygen` and `/api/gate_control` (`HTTP 403` for non-owners); PostgreSQL Row Level Security (RLS) | Owner Master Code compromise grants full gate control; store only in Vercel Secrets and rotate `SMARTRIVER_GATE_SECRET` immediately via [`docs/RUNBOOK.md`](./docs/RUNBOOK.md). |

---

## 3. Automated Security Verification

Every push and Pull Request runs:
- **CodeQL SAST** (`.github/workflows/codeql.yml`) across `javascript-typescript` and `python`.
- **Dependency CVE Audit** (`npm audit --omit=dev --audit-level=high` in `.github/workflows/ci.yml` + weekly Dependabot security PRs via `.github/dependabot.yml`).
- **Secret Scanning & Push Protection** (GitHub native + CI secret guardrail).
- **Security Unit & Lockout Tests:** `tests/activationGate.test.mjs`, `tests/gatewaySecurity.test.mjs`, `tests/bruteForceLockout.test.mjs`, and `tests/geofence.test.mjs`.

---

## 4. Reporting a Vulnerability

Please report vulnerabilities **privately** — do not open public GitHub issues for unpatched security flaws or run unauthorized scans against the live deployment.

- **Private Contact:** Law Hong Yik (`@hyik007`) — WhatsApp [+60 10-768 1707](https://wa.me/60107681707) or GitHub Private Vulnerability Reporting (Security tab).
- **What to include:** Affected component/route, reproduction steps (prefer testing locally against `npm run dev:mock`), and estimated impact.
- **Response SLA:** Initial acknowledgment within **48 hours**; verified high/critical fixes targeted within **7 days**.
