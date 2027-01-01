# ESP32 Hardware Telemetry Authentication (`X-Sensor-Key` Upgrade Guide)

By default, `POST /api/sensors` on the edge backend enforces strict JSON validation, physical sensor range bounds (`temp -10..90`, `gas 0..10000`, `dust 0..10`), a `4 KB` payload cap, and a `1.0 s` per-IP rate limit so existing Rev 5.0 ESP32 units work without re-flashing.

When you next flash your `ESP32S-CP2102` firmware, follow the 2 steps below to enable full cryptographic per-device authentication on `POST /api/sensors`:

---

## Step 1: Add 1 Header Line in ESP32 Arduino Firmware

```cpp
// In your ESP32 HTTPClient telemetry loop (every 2 seconds):
const char* SENSOR_API_KEY = "replace-with-32-byte-hex-secret"; // store in secrets.h (gitignored)

HTTPClient http;
http.begin(serverUrl);
http.addHeader("Content-Type", "application/json");
http.addHeader("X-Sensor-Key", SENSOR_API_KEY);
int httpCode = http.POST(jsonPayload);
http.end();
```

---

## Step 2: Enable Strict `X-Sensor-Key` Enforcement on Edge Server

1. Store the identical secret on your edge server:
   ```bash
   echo -n "replace-with-32-byte-hex-secret" > /home/ubuntu/.smartriver_sensor_key
   chmod 600 /home/ubuntu/.smartriver_sensor_key
   ```
2. Inside `_enforce_gateway_secret_guard()` in `/home/ubuntu/app.py`, require constant-time verification of `request.headers.get("X-Sensor-Key", "")` whenever `/home/ubuntu/.smartriver_sensor_key` exists, returning `403 Forbidden` on mismatch.
3. Verify with `curl`:
   - Without `X-Sensor-Key` → `403 Forbidden`
   - With valid `X-Sensor-Key` → `200 OK`
