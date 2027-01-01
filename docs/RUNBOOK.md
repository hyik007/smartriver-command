# Operations & Incident Response Runbook

This runbook covers routine operations, emergency response, and troubleshooting for live SmartRiver Command deployments.

---

## 1. Access Control & Activation Gate Operations

### Temporarily Opening Portal for a Stage Presentation
1. Open `/keygen` and authenticate with your `OWNER` master code.
2. Click **Turn OFF** on the **Portal Activation Gate** card (`ON · LOCKED` → `OFF · OPEN`).
3. Immediately after the demo ends, click **Turn ON** (`ON · LOCKED`).

### Emergency Kill-Switch (Suspected Code Leak or Unauthorized Guest)
1. Open `/keygen` → click **Revoke All Guests** (`POST /api/gate_control { "action": "revoke_all_guests" }`).
2. All existing guest session cookies immediately receive `HTTP 401` on their next request while Owner sessions stay active.
3. For a single leaked unredeemed code, click **Revoke** beside that code in *Recent Issued Codes*.

### Rotating `SMARTRIVER_GATE_SECRET`
Rotate immediately if you suspect the shared gateway secret or signing key was exposed:
1. Generate a new 64-hex secret (`openssl rand -hex 32`).
2. Update `SMARTRIVER_GATE_SECRET` in Vercel (`production` and `preview`) via `vercel env add SMARTRIVER_GATE_SECRET production --force`.
3. Write the identical secret to `/home/ubuntu/.smartriver_gate_secret` (`chmod 600`) on the edge server.
4. Redeploy Vercel (`npx vercel --prod --yes`) — all previously issued cookies and one-time codes are invalidated immediately.

---

## 2. Edge AI Server & RTSP Camera Recovery

### Symptom: Dashboard shows `OFFLINE` / `503` on `/api/sensors`
1. SSH to the edge server and verify the Flask process is alive (`pgrep -af app.py`).
2. Inspect recent stdout/stderr logs for Python tracebacks or OOM kills.
3. Verify `/home/ubuntu/.smartriver_gate_secret` exists, has mode `600`, and matches Vercel's `SMARTRIVER_GATE_SECRET` (mismatch causes `403` from backend).
4. Restart the edge server and confirm `curl -s http://127.0.0.1:8080/api/sensors` returns `200 OK`.

### Symptom: Live `/video_feed` frozen or camera offline
1. Check Tailscale / WireGuard link status (`tailscale status`) to verify the 4G camera tunnel is reachable.
2. Check 12V SLA battery voltage in `/api/sensors` — if `< 11.4V`, the 4G camera has powered down under low-sun conditions; dispatch a battery swap task.
3. Verify no camera lens occlusion/tamper alert (`s_tamper = 100%`) was triggered by debris, cobwebs, or vandalism.

---

## 3. ESP32 Hardware Sensor Fault Diagnostics

| Module Status | Likely Cause | Field Recovery Action |
|---|---|---|
| `DHT11: FAULT` (zero/NaN) | Loose GPIO 4 data jumper or moisture ingress | Inspect 3.3V rail & GPIO 4 pin; replace DHT11 from vehicle toolbox |
| `MQ-2: FAULT` (ADC rail) | Heater coil unpowered (`5V` rail drop) or loose analog pin | Verify `5V` buck converter output; allow 2-minute preheat stabilization |
| `Dust: FAULT` (out-of-range) | Dirty optical chamber or loose `150 Ω` / `220 µF` RC filter | Blow clean optical slot gently; check Sharp GP2Y1014AU0F wiring |
| `ESP32: OFFLINE` (`> 60 s`) | 4G hotspot dropout or brownout | Verify solar PWM controller load LED & 12V SLA voltage |

---

## 4. Triage of False-Positive Alerts & Audit Verification

1. **False Floating-Debris Alert:** Inspect the auto-captured snapshot in the open task card; if caused by reflections or birds, close the task with a clear note and save the frame into the hard-negative training set for the next `ml/train_smartriver_ml.py` retrain.
2. **Brute-Force Lockout (`HTTP 429`) on a Legitimate Tester:** Lockouts auto-expire after `15` minutes. An operator with SSH access can inspect `/home/ubuntu/gate_state.json` (`failed_ips`) if immediate clearance is required.
3. **Verifying SHA-256 Audit Integrity:** Export the Daily Compliance Report from HQ Admin and confirm sequential `prev_hash` → `hash` linkage across all incident and padlock-reveal records.
