#!/usr/bin/env node
/**
 * SmartRiver Command — Zero-Dependency Mock Hardware & Edge AI Server
 *
 * Enables 100% reproducible local development, UI testing, and self-hosting
 * WITHOUT physical ESP32 hardware, solar rig, AWS EC2, Vercel, or Supabase.
 *
 * Usage:
 *   node scripts/mock-edge-server.mjs
 *   PORT=8080 MOCK_GATE_ENFORCED=false node scripts/mock-edge-server.mjs
 */

import crypto from 'node:crypto';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, '..');
const SEED_PATH = path.join(__dirname, 'seed-mock-data.json');
const SAMPLE_FRAME_PATH = path.join(REPO_ROOT, 'assets', 'evidence', 'ai-sungai-skudai-elevated.jpg');

function clampPct(v) {
  if (!Number.isFinite(v)) return 0;
  return Math.max(0, Math.min(100, Math.round(v)));
}

export function computePureMax(reading) {
  const trash = clampPct(Math.max(0, Number(reading.debris_count ?? 0)) * 10);
  const gas = clampPct(((Math.max(0, Number(reading.gas_level ?? 0)) - 300) / 1200) * 100);
  const dust = clampPct((Math.max(0, Number(reading.dust_density ?? 0)) / 0.5) * 100);
  const color =
    reading.river_color && String(reading.river_color).trim().toUpperCase() !== 'NORMAL' ? 100 : 0;
  const heat = clampPct(((Number(reading.temperature ?? 0) - 34) / 16) * 100);
  const tamper = reading.tamper ? 100 : 0;
  const score = Math.max(trash, gas, dust, color, heat, tamper);
  const tier = score >= 70 ? 'CRITICAL' : score >= 40 ? 'ELEVATED' : 'SAFE';
  return { score, tier, breakdown: { trash, gas, dust, color, heat, tamper } };
}

function sha256Hex(input) {
  return crypto.createHash('sha256').update(input).digest('hex');
}

function readJsonBody(req, maxBytes = 1024 * 1024) {
  return new Promise((resolve, reject) => {
    let total = 0;
    const chunks = [];
    req.on('data', (chunk) => {
      total += chunk.length;
      if (total > maxBytes) {
        reject(Object.assign(new Error('Payload too large'), { statusCode: 413 }));
        req.destroy();
        return;
      }
      chunks.push(chunk);
    });
    req.on('end', () => {
      if (chunks.length === 0) return resolve({});
      try {
        resolve(JSON.parse(Buffer.concat(chunks).toString('utf8')));
      } catch {
        reject(Object.assign(new Error('Invalid JSON body'), { statusCode: 400 }));
      }
    });
    req.on('error', reject);
  });
}

function sendJson(res, status, data, extraHeaders = {}) {
  const payload = JSON.stringify(data);
  res.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Cache-Control': 'no-store',
    'X-Content-Type-Options': 'nosniff',
    ...extraHeaders,
  });
  res.end(payload);
}

/**
 * Create a self-contained mock SmartRiver edge server.
 * Used both for `npm run dev:mock` / Docker Compose and automated lockout tests.
 */
export function createMockEdgeServer(options = {}) {
  const seed = JSON.parse(fs.readFileSync(SEED_PATH, 'utf8'));
  const gateSecret = options.gateSecret ?? process.env.SMARTRIVER_GATE_SECRET ?? '';
  const initialGateEnabled =
    typeof options.gateEnabled === 'boolean'
      ? options.gateEnabled
      : String(process.env.MOCK_GATE_ENFORCED || 'false').toLowerCase() === 'true';
  const maxFailedAttempts = Number(options.maxFailedAttempts ?? 5);
  const lockoutWindowMs = Number(options.lockoutWindowMs ?? 15 * 60 * 1000);
  const sensorRateLimitMs = Number(options.sensorRateLimitMs ?? 1000);
  const nowFn = typeof options.now === 'function' ? options.now : () => Date.now();

  let scenarioIdx = 0;
  let postCount = 0;
  let lastSensorPostByIp = new Map();

  const state = {
    active_device: seed.active_device,
    box_location: structuredClone(seed.box_location),
    devices: structuredClone(seed.devices),
    users: structuredClone(seed.users),
    tasks: structuredClone(seed.tasks),
    rondas: structuredClone(seed.rondas),
    inventory: structuredClone(seed.inventory),
    audit: structuredClone(seed.audit),
    padlock_pin: '4829',
    telemetry: {
      debris_count: seed.scenarios[0].debris_count,
      gas_level: seed.scenarios[0].gas_level,
      dust_density: seed.scenarios[0].dust_density,
      temperature: seed.scenarios[0].temperature,
      humidity: seed.scenarios[0].humidity,
      river_color: seed.scenarios[0].river_color,
      tamper: false,
    },
    gate: {
      gate_enabled: initialGateEnabled,
      revoked_before_ms: 0,
      redeemed_codes: new Map(),
      revoked_codes: new Set(),
      failed_ips: new Map(),
    },
  };

  function appendAudit(actor, action, detail) {
    const prev = state.audit[state.audit.length - 1];
    const seq = (prev?.seq || 0) + 1;
    const prevHash = prev?.hash || '0'.repeat(64);
    const ts = new Date(nowFn()).toISOString();
    const hash = sha256Hex(`${seq}|${ts}|${actor}|${action}|${detail}|${prevHash}`);
    state.audit.push({ seq, ts, actor, action, detail, prev_hash: prevHash, hash });
  }

  function pruneGate(nowMs) {
    for (const [code, exp] of state.gate.redeemed_codes.entries()) {
      if (nowMs >= exp) state.gate.redeemed_codes.delete(code);
    }
    for (const [ip, arr] of state.gate.failed_ips.entries()) {
      const fresh = arr.filter((t) => nowMs - t < lockoutWindowMs).slice(-10);
      if (fresh.length > 0) state.gate.failed_ips.set(ip, fresh);
      else state.gate.failed_ips.delete(ip);
    }
  }

  function checkGatewaySecret(req) {
    if (!gateSecret) return true;
    const provided = String(req.headers['x-gateway-key'] || '');
    if (provided.length !== gateSecret.length) return false;
    return crypto.timingSafeEqual(Buffer.from(provided), Buffer.from(gateSecret));
  }

  const server = http.createServer(async (req, res) => {
    const reqUrl = new URL(req.url || '/', 'http://127.0.0.1');
    const pathname = reqUrl.pathname;
    const method = req.method || 'GET';
    const remoteIp = String(req.headers['x-forwarded-for'] || req.socket.remoteAddress || '127.0.0.1')
      .split(',')[0]
      .trim();

    // 0. Health check
    if (pathname === '/health' && method === 'GET') {
      return sendJson(res, 200, { ok: true, mode: 'mock-hardware', gate_enabled: state.gate.gate_enabled });
    }

    // 1. Local Mock Activation Endpoints (so `vite` dev proxy works with zero Vercel runtime)
    if (pathname === '/api/access' && method === 'GET') {
      return sendJson(res, 200, {
        ok: true,
        gate_enabled: state.gate.gate_enabled,
        activated: !state.gate.gate_enabled,
        label: state.gate.gate_enabled ? null : 'MOCK_LOCAL_DEV',
        expires_at: null,
      });
    }

    if (pathname === '/api/internal/gate') {
      if (!checkGatewaySecret(req)) {
        return sendJson(res, 403, { ok: false, error: 'Forbidden' });
      }
      const nowMs = nowFn();
      pruneGate(nowMs);

      if (method === 'GET') {
        return sendJson(res, 200, {
          ok: true,
          gate_enabled: state.gate.gate_enabled,
          revoked_before_ms: state.gate.revoked_before_ms,
          redeemed_count: state.gate.redeemed_codes.size,
          revoked_codes: Array.from(state.gate.revoked_codes),
        });
      }

      if (method === 'POST') {
        let body;
        try {
          body = await readJsonBody(req, 64 * 1024);
        } catch (err) {
          return sendJson(res, err.statusCode || 400, { ok: false, error: err.message });
        }
        const act = String(body.action || '').trim();

        if (act === 'set_gate_enabled') {
          state.gate.gate_enabled = Boolean(body.enabled);
          return sendJson(res, 200, { ok: true, gate_enabled: state.gate.gate_enabled });
        }
        if (act === 'revoke_all_guests') {
          state.gate.revoked_before_ms = nowMs;
          return sendJson(res, 200, { ok: true, revoked_before_ms: state.gate.revoked_before_ms });
        }
        if (act === 'revoke_code') {
          const code = String(body.code || '').trim().toUpperCase();
          if (code) state.gate.revoked_codes.add(code);
          return sendJson(res, 200, { ok: true, revoked_codes: Array.from(state.gate.revoked_codes) });
        }
        if (act === 'check_and_redeem') {
          const code = String(body.code || '').trim().toUpperCase();
          const oneTime = Boolean(body.one_time);
          const expMs = Number(body.expires_at || nowMs + 3600_000);
          if (state.gate.revoked_codes.has(code)) {
            return sendJson(res, 403, { ok: false, reason: 'This activation code was revoked by the owner.' });
          }
          if (oneTime && state.gate.redeemed_codes.has(code)) {
            return sendJson(res, 403, { ok: false, reason: 'This one-time activation code has already been redeemed.' });
          }
          if (oneTime) state.gate.redeemed_codes.set(code, expMs);
          return sendJson(res, 200, { ok: true });
        }
        if (act === 'check_rate_limit') {
          const ip = String(body.ip || remoteIp).slice(0, 64);
          const fails = state.gate.failed_ips.get(ip) || [];
          const blocked = fails.length >= maxFailedAttempts;
          const retryAfterSec =
            blocked && fails.length > 0
              ? Math.max(1, Math.ceil((fails[0] + lockoutWindowMs - nowMs) / 1000))
              : 0;
          return sendJson(res, 200, {
            ok: true,
            blocked,
            attempts: fails.length,
            retry_after_sec: retryAfterSec,
          });
        }
        if (act === 'record_fail') {
          const ip = String(body.ip || remoteIp).slice(0, 64);
          const fails = [...(state.gate.failed_ips.get(ip) || []), nowMs].slice(-10);
          state.gate.failed_ips.set(ip, fails);
          return sendJson(res, 200, { ok: true, attempts: fails.length });
        }
        if (act === 'clear_fail') {
          const ip = String(body.ip || remoteIp).slice(0, 64);
          state.gate.failed_ips.delete(ip);
          return sendJson(res, 200, { ok: true });
        }
        return sendJson(res, 400, { ok: false, error: 'Unknown gate action' });
      }
    }

    // 2. Simulated ESP32 Sensor Telemetry Endpoint (GET + POST with sanity bounds & rate limit)
    if (pathname === '/api/sensors' && method === 'POST') {
      let body;
      try {
        body = await readJsonBody(req, 4096);
      } catch (err) {
        return sendJson(res, err.statusCode || 400, { ok: false, error: err.message });
      }

      const hasSensorField = ['temp', 'temperature', 'hum', 'humidity', 'mq135', 'gas', 'gas_level', 'dust', 'dust_density', 'debris_count'].some(
        (k) => k in body
      );
      if (!hasSensorField) {
        return sendJson(res, 400, { ok: false, error: 'Invalid ESP32 sensor telemetry payload' });
      }

      const bounds = [
        ['temp', -10, 90],
        ['temperature', -10, 90],
        ['hum', 0, 100],
        ['humidity', 0, 100],
        ['mq135', 0, 10000],
        ['gas', 0, 10000],
        ['gas_level', 0, 10000],
        ['dust', 0, 10],
        ['dust_density', 0, 10],
      ];
      for (const [k, lo, hi] of bounds) {
        if (k in body && body[k] !== null && body[k] !== undefined) {
          const v = Number(body[k]);
          if (!Number.isFinite(v) || v < lo || v > hi) {
            return sendJson(res, 400, { ok: false, error: `Out-of-range telemetry value for ${k}` });
          }
        }
      }

      const nowMs = nowFn();
      const prevTs = lastSensorPostByIp.get(remoteIp) || 0;
      if (sensorRateLimitMs > 0 && nowMs - prevTs < sensorRateLimitMs) {
        return sendJson(res, 429, { ok: false, error: 'Sensor telemetry rate limit exceeded' });
      }
      lastSensorPostByIp.set(remoteIp, nowMs);

      postCount += 1;
      const t = state.telemetry;
      if (body.temp ?? body.temperature !== undefined) t.temperature = Number(body.temp ?? body.temperature);
      if (body.hum ?? body.humidity !== undefined) t.humidity = Number(body.hum ?? body.humidity);
      if (body.mq135 ?? body.gas ?? body.gas_level !== undefined) {
        t.gas_level = Number(body.mq135 ?? body.gas ?? body.gas_level);
      }
      if (body.dust ?? body.dust_density !== undefined) t.dust_density = Number(body.dust ?? body.dust_density);
      if (body.debris_count !== undefined) t.debris_count = Number(body.debris_count);
      if (body.river_color !== undefined) t.river_color = String(body.river_color);
      if (body.tamper !== undefined) t.tamper = Boolean(body.tamper);

      const dev = state.devices[state.active_device];
      if (dev) {
        dev.sensors.temperature = t.temperature;
        dev.sensors.humidity = t.humidity;
        dev.sensors.gas_level = t.gas_level;
        dev.sensors.dust_density = t.dust_density;
      }

      const risk = computePureMax(t);
      return sendJson(res, 200, {
        status: 'success',
        device_id: state.active_device,
        post_count: postCount,
        risk_score: risk.score,
        risk_tier: risk.tier,
      });
    }

    if (pathname === '/api/sensors' && method === 'GET') {
      const risk = computePureMax(state.telemetry);
      const nowIso = new Date(nowFn()).toISOString();
      return sendJson(res, 200, {
        backend_online: true,
        mock_mode: true,
        active_device: state.active_device,
        active: `MOCK MODE (${seed.scenarios[scenarioIdx].name})`,
        devices: state.devices,
        sensor_health: {
          device_id: state.active_device,
          esp32: { online: true, state: 'ON', post_count: postCount, detail: 'Mock ESP32 heartbeat active' },
          summary: { ok_count: 4, fault_count: 0, off_count: 0, total: 4, overall: 'HEALTHY' },
        },
        telemetry: {
          incident_cat: risk.tier === 'CRITICAL' ? 'POLLUTION_ALERT' : risk.tier === 'ELEVATED' ? 'FLOATING_DEBRIS' : 'NOMINAL',
          status: risk.tier,
          reasoning: `Pure MAX risk ${risk.score}% (${risk.tier}) from mock hardware telemetry.`,
          gpu_temp: 44,
          risk_score: risk.score,
          river_color: state.telemetry.river_color,
          debris_count: state.telemetry.debris_count,
          latest_face: null,
          detected_targets: state.telemetry.debris_count > 0 ? ['floating_debris'] : [],
          stream_online: true,
          active_rtsp: 'mock://river-stream/node-01',
        },
        deep_reasoning: {
          confidence: 96,
          predictive_forecast: 'Mock mode active — run POST /api/mock/next-scenario to cycle river conditions.',
          recommended_sop: risk.tier === 'CRITICAL' ? 'SOP-03 Immediate Hazmat Dispatch' : risk.tier === 'ELEVATED' ? 'SOP-02 Field Debris Verification' : 'SOP-00 Routine Monitoring',
          spatial_graph: 'NODE-01 ROI clear of unauthorized personnel.',
          visual_scene: 'Simulated Sungai Skudai optical feed.',
        },
        trend: [
          { time: '08:00', risk: 12, gas: 340, dust: 0.02, temp: 29.8 },
          { time: '08:15', risk: 26, gas: 520, dust: 0.03, temp: 30.5 },
          { time: '08:30', risk: risk.score, gas: state.telemetry.gas_level, dust: state.telemetry.dust_density, temp: state.telemetry.temperature },
        ],
        history: [],
        audit: state.audit,
        gallery: [{ filename: 'mock-skudai.jpg', url: '/api/snapshot.jpg', ts: nowIso }],
      });
    }

    if (pathname === '/api/mock/next-scenario' && method === 'POST') {
      scenarioIdx = (scenarioIdx + 1) % seed.scenarios.length;
      const sc = seed.scenarios[scenarioIdx];
      state.telemetry = { ...sc };
      const risk = computePureMax(sc);
      appendAudit('MOCK_SIM', 'SCENARIO_SWITCH', `${sc.name} -> ${risk.score}% ${risk.tier}`);
      return sendJson(res, 200, { ok: true, scenario: sc.name, risk });
    }

    if (pathname === '/api/rbac' && method === 'GET') {
      return sendJson(res, 200, {
        ok: true,
        mock_mode: true,
        box_location: state.box_location,
        users: state.users,
        tasks: state.tasks,
        rondas: state.rondas,
        inventory: state.inventory,
        audit: state.audit,
      });
    }

    if (pathname === '/api/action' && method === 'POST') {
      let body;
      try {
        body = await readJsonBody(req);
      } catch (err) {
        return sendJson(res, err.statusCode || 400, { ok: false, error: err.message });
      }
      const action = String(body.action || '');
      if (action === 'reveal_padlock_pin') {
        appendAudit(String(body.actor || 'WORKER-01'), 'PADLOCK_PIN_REVEAL', 'Mock 60s vault access');
        return sendJson(res, 200, { ok: true, pin: state.padlock_pin, ttl_sec: 60 });
      }
      if (action === 'create_task') {
        const task = {
          id: `MOCK-TASK-${String(state.tasks.length + 1).padStart(3, '0')}`,
          title: String(body.title || 'Mock Field Inspection'),
          station_id: state.active_device,
          severity: String(body.severity || 'ELEVATED'),
          status: 'OPEN',
          assigned_to: String(body.assigned_to || 'WORKER-01'),
          created_at: new Date(nowFn()).toISOString(),
          snapshot_url: '/api/snapshot.jpg',
          notes: String(body.notes || ''),
        };
        state.tasks.unshift(task);
        appendAudit(String(body.actor || 'HQ-ADMIN'), 'TASK_CREATED', task.id);
        return sendJson(res, 200, { ok: true, task });
      }
      appendAudit(String(body.actor || 'MOCK'), `ACTION_${action.toUpperCase()}`, 'Processed in mock mode');
      return sendJson(res, 200, { ok: true, mock_mode: true, action });
    }

    if (pathname === '/api/haze' && method === 'GET') {
      return sendJson(res, 200, {
        ok: true,
        source: 'Mock Local Haze Provider',
        pm25: 14.2,
        pm10: 26.8,
        aqi: 55,
        category: 'Moderate',
      });
    }

    if (pathname === '/api/devices' && method === 'GET') {
      return sendJson(res, 200, { ok: true, devices: state.devices });
    }

    if ((pathname === '/api/snapshot.jpg' || pathname === '/video_feed') && method === 'GET') {
      if (fs.existsSync(SAMPLE_FRAME_PATH)) {
        const img = fs.readFileSync(SAMPLE_FRAME_PATH);
        if (pathname === '/video_feed') {
          res.writeHead(200, {
            'Content-Type': 'multipart/x-mixed-replace; boundary=frame',
            'Cache-Control': 'no-store',
          });
          res.write(`--frame\r\nContent-Type: image/jpeg\r\nContent-Length: ${img.length}\r\n\r\n`);
          res.write(img);
          res.write('\r\n');
          const timer = setInterval(() => {
            if (res.writableEnded) return clearInterval(timer);
            res.write(`--frame\r\nContent-Type: image/jpeg\r\nContent-Length: ${img.length}\r\n\r\n`);
            res.write(img);
            res.write('\r\n');
          }, 1500);
          req.on('close', () => clearInterval(timer));
          return;
        }
        res.writeHead(200, { 'Content-Type': 'image/jpeg', 'Cache-Control': 'no-store' });
        return res.end(img);
      }
      return sendJson(res, 404, { ok: false, error: 'Sample frame missing' });
    }

    return sendJson(res, 404, { ok: false, error: `Unknown mock endpoint: ${pathname}` });
  });

  return { server, state };
}

const isDirectRun =
  process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);

if (isDirectRun) {
  const port = Number(process.env.PORT || 8080);
  const host = process.env.HOST || '127.0.0.1';
  const { server } = createMockEdgeServer();
  server.listen(port, host, () => {
    console.log(`[SmartRiver Mock Edge] Listening on http://${host}:${port}`);
    console.log('[SmartRiver Mock Edge] No ESP32, AWS EC2, Vercel, or Supabase required.');
    console.log('[SmartRiver Mock Edge] Cycle river scenarios: POST /api/mock/next-scenario');
  });
}
