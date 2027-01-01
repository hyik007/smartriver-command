# Security Policy

## Supported Deployment

| Component | Endpoint / Target | Status |
|---|---|---|
| Protected HTTPS Gateway & Web App | `https://smartriver-command.vercel.app` | Actively monitored (`v2.1.x`) |
| Owner KeyGen Admin PWA | `https://smartriver-command.vercel.app/keygen` | Actively monitored (`v2.1.x`) |
| AWS EC2 Edge AI Engine | Private behind `X-Gateway-Key` | Actively monitored (`v2.1.x`) |
| Physical Sensor Station (`NODE-01`) | ESP32S-CP2102 Rev 5.0 | Actively monitored |

---

## Defense-in-Depth Architecture

SmartRiver Command enforces five independent security layers:

1. **Private Source Repository & Secret Hygiene:** Zero hardcoded backend IPs, database tokens, or activation secrets in Git. Automated CI checks (`security-leak-guard`) block secret commits.
2. **Direct Backend IP Lock (`403 Forbidden`):** The AWS EC2 Flask API rejects all direct external traffic lacking the 256-bit `X-Gateway-Key` header shared exclusively with the Vercel HTTPS proxy (while preserving physical ESP32 `POST /api/sensors` telemetry).
3. **Server-Enforced HMAC Activation Gate:** Every data and live camera route enforces signed `HttpOnly; Secure; SameSite=Lax` cookies. Unauthenticated visitors receive `HTTP 401` and only download the `8.7 kB` gate shell (`App.tsx` is code-split and lazy-loaded only after activation; `sourcemap: false`).
4. **Persistent Single-Use Codes & Rate Limiting:** Guest codes use 12-character (`48-bit`) HMAC-SHA256 signatures, single-use burns persist on disk, and 5 failed attempts trigger a 15-minute `HTTP 429` IP lockout.
5. **Owner KeyGen Kill-Switch & Tamper-Evident Audit:** `/keygen` provides a live Activation Gate ON/OFF master switch, instant **Revoke All Guests** kill-switch, per-code revocation, and a SHA-256 hash-chained operational audit ledger.

---

## Reporting a Vulnerability

Do **not** open public issues or probe live production endpoints without authorization. Unauthorized penetration testing, scraping, or access-control circumvention is prohibited under [`LICENSE`](./LICENSE) and the **Computer Crimes Act 1997 (Act 563, Malaysia)**.

To report a suspected security issue privately:

- **Contact:** Law Hong Yik (`@hyik007`) — WhatsApp [+60 10-768 1707](https://wa.me/60107681707)
- **Include:** Steps to reproduce, affected route/component, and impact assessment.
- **Response target:** Initial acknowledgment within **24–48 hours**.
