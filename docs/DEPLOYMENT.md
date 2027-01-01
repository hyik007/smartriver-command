# Deployment & Self-Hosting Guide

SmartRiver Command does **not** require Vercel, AWS, or Supabase to run. You can run it completely locally in Mock Hardware Mode, self-host it on any Linux VPS or Raspberry Pi using Docker, or deploy it to managed cloud services.

---

## Option 1: Zero-Hardware Local Development (Fastest — 60 Seconds)

Requires only **Node.js 22+**. No ESP32, camera, AWS, Vercel, or Supabase account needed.

```bash
git clone https://github.com/hyik007/smartriver-command.git
cd smartriver-command
npm ci
npm run dev:mock
```

- **Frontend UI:** `http://localhost:5173` (and Split Demo at `http://localhost:5173/demo`)
- **Mock Hardware Edge API:** `http://127.0.0.1:8080`
- **Mock Demo Credentials (dev seed data in `scripts/seed-mock-data.json`):**
  - HQ Admin: `HQ-ADMIN` / `admin123`
  - Field Operator: `WORKER-01` / `1234`
- **Simulate River Events:**
  ```bash
  # Cycle Safe / Elevated / Critical scenarios
  curl -X POST http://127.0.0.1:8080/api/mock/next-scenario

  # Or inject a simulated ESP32 hardware reading directly
  curl -X POST http://127.0.0.1:8080/api/sensors \
    -H "Content-Type: application/json" \
    -d '{"temp":32.0,"hum":74.0,"mq135":1550,"dust":0.08,"debris_count":6}'
  ```

---

## Option 2: Self-Hosted Docker Compose (Zero Cloud Lock-In)

Requires **Docker** and **Docker Compose**:

```bash
docker compose up --build
```

This launches two networked containers:
- `smartriver-mock-edge` on port `8080` (with built-in `/health` check)
- `smartriver-web` on port `4173` proxying `/api/*` and `/video_feed` to `mock-edge:8080`

Open **`http://localhost:4173`** in your browser.

---

## Option 3: Self-Hosted Production on Any Linux Server (No Vercel / No AWS / No Supabase)

If you want to host SmartRiver Command on your own on-premise server or VPS:

1. **Build the static frontend:**
   ```bash
   cp .env.example .env.local
   # Optional: configure self-hosted PostgreSQL/Supabase URL or omit for edge-only JSON persistence
   npm ci
   npm run build
   ```
2. **Run the Python AI Edge Server (`ml/` + Flask):**
   - Install Python 3.10+, OpenCV, PyTorch, NumPy, Flask, and your chosen detector (see [`../THIRD_PARTY_LICENSES.md`](../THIRD_PARTY_LICENSES.md) for Ultralytics AGPL-3.0 vs. Apache-2.0 detector obligations).
   - Generate a 256-bit shared gateway secret:
     ```bash
     openssl rand -hex 32 > /home/ubuntu/.smartriver_gate_secret
     chmod 600 /home/ubuntu/.smartriver_gate_secret
     ```
3. **Terminate HTTPS with Nginx or Caddy:**
   - Serve `dist/` (`index.html` and `keygen.html`) over HTTPS (Let's Encrypt).
   - Proxy `/api/*` and `/video_feed` to your local backend on `127.0.0.1:8080`, injecting `X-Gateway-Key` only after validating your authentication layer.
4. **Optional Private Camera Tunnel (No Vendor Lock-In):**
   - Use **Tailscale** or self-hosted **WireGuard / Headscale** to connect 4G riverbank cameras without exposing RTSP ports to the public internet.
5. **Optional Database:**
   - Use standard **PostgreSQL 17** or self-hosted **Supabase Docker** with the 8-table schema shown in [`./ARCHITECTURE.md`](./ARCHITECTURE.md).

---

## Option 4: Managed Cloud Deployment (Vercel + AWS EC2 + Supabase)

1. **Vercel Environment Variables** (Production & Preview):
   - `SMARTRIVER_BACKEND_URL` (Secret): private edge server origin (`http://<ec2-host>:8080`)
   - `SMARTRIVER_GATE_SECRET` (Secret): 64-hex random key matching EC2 `/home/ubuntu/.smartriver_gate_secret`
   - `SMARTRIVER_ACTIVATION_CODES` (Secret): `OWNER:SRC-OWN-...,GUEST1:SRC-DEMO-...`
   - `VITE_SUPABASE_URL` & `VITE_SUPABASE_PUBLISHABLE_KEY` (Config): Supabase project client credentials
2. **Deploy:**
   ```bash
   npx vercel --prod --yes
   ```
3. **Post-Deploy Verification:**
   - Confirm `GET /api/access` returns `gate_enabled: true, activated: false`
   - Confirm `GET /api/sensors` without cookie returns `401`
   - Confirm direct backend `GET http://<ec2-host>:8080/api/sensors` without `X-Gateway-Key` returns `403`
