export const ACTIVATION_COOKIE_NAME = 'sr_activation';
export const OWNER_SESSION_TTL_SEC = 7 * 24 * 60 * 60; // 7 days
export const GUEST_SESSION_TTL_SEC = 24 * 60 * 60; // 24 hours
export const ONE_TIME_REDEEM_WINDOW_MS = 10 * 60 * 1000; // 10 min quick redeem window

export type KeyDurationKey = '15m' | '1h' | '6h' | '24h' | '7d';

const DURATION_TABLE: Record<KeyDurationKey, { tag: string; sessionSec: number }> = {
  '15m': { tag: '15M', sessionSec: 15 * 60 },
  '1h': { tag: '1H', sessionSec: 60 * 60 },
  '6h': { tag: '6H', sessionSec: 6 * 60 * 60 },
  '24h': { tag: '24H', sessionSec: 24 * 60 * 60 },
  '7d': { tag: '7D', sessionSec: 7 * 24 * 60 * 60 },
};

const TAG_TO_DURATION: Record<string, { key: KeyDurationKey; sessionSec: number }> = {
  '15M': { key: '15m', sessionSec: 15 * 60 },
  '1H': { key: '1h', sessionSec: 60 * 60 },
  '6H': { key: '6h', sessionSec: 6 * 60 * 60 },
  '24H': { key: '24h', sessionSec: 24 * 60 * 60 },
  '7D': { key: '7d', sessionSec: 7 * 24 * 60 * 60 },
};

// Warm-instance single-use tracking (pruned automatically on expiry)
const redeemedOneTimeCodes = new Map<string, number>();

function pruneRedeemedCodes(nowMs: number): void {
  for (const [k, exp] of redeemedOneTimeCodes.entries()) {
    if (nowMs >= exp) redeemedOneTimeCodes.delete(k);
  }
}

export interface GeneratedOneTimeCode {
  code: string;
  durationKey: KeyDurationKey;
  oneTime: boolean;
  redeemExpiresAt: number;
  sessionTtlSec: number;
}

export async function generateSignedOneTimeCode(
  durationKey: KeyDurationKey,
  oneTime: boolean,
  secret: string,
  nowMs: number = Date.now()
): Promise<GeneratedOneTimeCode> {
  const cfg = DURATION_TABLE[durationKey] || DURATION_TABLE['1h'];
  const modeChar = oneTime ? 'Q' : 'T';
  const redeemWindowMs = oneTime
    ? Math.min(ONE_TIME_REDEEM_WINDOW_MS, cfg.sessionSec * 1000)
    : cfg.sessionSec * 1000;
  const redeemExpiresAt = nowMs + redeemWindowMs;
  const expMin = Math.ceil(redeemExpiresAt / 60_000);
  const expB36 = expMin.toString(36).toUpperCase();

  const alph = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
  const rnd = new Uint8Array(4);
  crypto.getRandomValues(rnd);
  let nonce = '';
  for (let i = 0; i < 4; i += 1) {
    nonce += alph[rnd[i] % alph.length];
  }

  const core = `${modeChar}${cfg.tag}-${expB36}-${nonce}`;
  const sigFull = await hmacSha256Hex(`OTK:${core}`, secret);
  const sig12 = sigFull.slice(0, 12).toUpperCase();
  return {
    code: `SRC-${core}-${sig12}`,
    durationKey,
    oneTime,
    redeemExpiresAt: expMin * 60_000,
    sessionTtlSec: cfg.sessionSec,
  };
}

export interface SignedCodeCheck extends ActivationVerification {
  reason?: string;
  oneTime?: boolean;
  redeemExpiresAt?: number;
}

export async function verifySignedOneTimeCode(
  inputCode: string,
  secret: string,
  nowMs: number = Date.now(),
  consume: boolean = true
): Promise<SignedCodeCheck> {
  if (!secret) return { valid: false };
  const norm = String(inputCode || '').trim().toUpperCase();
  const match = /^SRC-([QT])(15M|1H|6H|24H|7D)-([0-9A-Z]{4,8})-([0-9A-Z]{4})-([0-9A-F]{8,12})$/.exec(norm);
  if (!match) return { valid: false };

  const [, modeChar, durTag, expB36, nonce, providedSig] = match;
  const durInfo = TAG_TO_DURATION[durTag];
  if (!durInfo) return { valid: false };

  const core = `${modeChar}${durTag}-${expB36}-${nonce}`;
  const expectedSig = (await hmacSha256Hex(`OTK:${core}`, secret)).slice(0, providedSig.length).toUpperCase();
  if (!constantTimeEqual(providedSig, expectedSig)) {
    return { valid: false, reason: 'Invalid signature' };
  }

  const expMin = parseInt(expB36, 36);
  const redeemExpiresAt = expMin * 60_000;
  if (!Number.isFinite(redeemExpiresAt) || nowMs >= redeemExpiresAt) {
    return { valid: false, reason: 'This activation code has expired. Request a fresh code from Law Hong Yik.' };
  }

  const isOneTime = modeChar === 'Q';
  pruneRedeemedCodes(nowMs);
  if (isOneTime && redeemedOneTimeCodes.has(norm)) {
    return { valid: false, reason: 'This one-time code was already redeemed. Request a new code from Law Hong Yik.' };
  }
  if (isOneTime && consume) {
    redeemedOneTimeCodes.set(norm, redeemExpiresAt);
  }

  const effectiveSessionSec = isOneTime
    ? durInfo.sessionSec
    : Math.max(60, Math.floor((redeemExpiresAt - nowMs) / 1000));

  return {
    valid: true,
    label: isOneTime ? `OTK_${durTag}` : `PASS_${durTag}`,
    ttlSeconds: effectiveSessionSec,
    oneTime: isOneTime,
    redeemExpiresAt,
  };
}

export interface ActivationCodeEntry {
  label: string;
  code: string;
  ttlSeconds: number;
}

export interface ActivationVerification {
  valid: boolean;
  label?: string;
  ttlSeconds?: number;
}

export interface CookieSessionStatus {
  valid: boolean;
  label?: string;
  issuedAt?: number;
  expiresAt?: number;
}

function constantTimeEqual(a: string, b: string): boolean {
  const maxLen = Math.max(a.length, b.length);
  let diff = a.length ^ b.length;
  for (let i = 0; i < maxLen; i += 1) {
    const ca = i < a.length ? a.charCodeAt(i) : 0;
    const cb = i < b.length ? b.charCodeAt(i) : 0;
    diff |= ca ^ cb;
  }
  return diff === 0;
}

function toBase64Url(str: string): string {
  const bytes = new TextEncoder().encode(str);
  let bin = '';
  for (let i = 0; i < bytes.length; i += 1) {
    bin += String.fromCharCode(bytes[i]);
  }
  return btoa(bin).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/g, '');
}

function fromBase64Url(b64url: string): string | null {
  try {
    const padded =
      b64url.replace(/-/g, '+').replace(/_/g, '/') + '='.repeat((4 - (b64url.length % 4)) % 4);
    const bin = atob(padded);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i += 1) {
      bytes[i] = bin.charCodeAt(i);
    }
    return new TextDecoder().decode(bytes);
  } catch {
    return null;
  }
}

async function hmacSha256Hex(message: string, secret: string): Promise<string> {
  const enc = new TextEncoder();
  const key = await crypto.subtle.importKey(
    'raw',
    enc.encode(secret),
    { name: 'HMAC', hash: 'SHA-256' },
    false,
    ['sign']
  );
  const sig = await crypto.subtle.sign('HMAC', key, enc.encode(message));
  return Array.from(new Uint8Array(sig))
    .map((b) => b.toString(16).padStart(2, '0'))
    .join('');
}

export function parseActivationCodes(rawEnv: string | undefined): ActivationCodeEntry[] {
  if (!rawEnv || !rawEnv.trim()) return [];
  const entries: ActivationCodeEntry[] = [];
  for (const part of rawEnv.split(',')) {
    const trimmed = part.trim();
    if (!trimmed) continue;
    const colonIdx = trimmed.indexOf(':');
    let label = 'GUEST';
    let code = trimmed;
    if (colonIdx > 0) {
      label = trimmed.slice(0, colonIdx).trim().toUpperCase() || 'GUEST';
      code = trimmed.slice(colonIdx + 1).trim();
    }
    if (!code) continue;
    const isOwner = label.startsWith('OWNER') || label === 'ADMIN';
    entries.push({
      label,
      code: code.toUpperCase(),
      ttlSeconds: isOwner ? OWNER_SESSION_TTL_SEC : GUEST_SESSION_TTL_SEC,
    });
  }
  return entries;
}

export function verifyActivationCode(
  inputCode: string,
  rawEnv: string | undefined
): ActivationVerification {
  const normalized = String(inputCode || '').trim().toUpperCase();
  if (!normalized || normalized.length < 4 || normalized.length > 64) {
    return { valid: false };
  }
  const entries = parseActivationCodes(rawEnv);
  let matched: ActivationCodeEntry | null = null;
  for (const entry of entries) {
    if (constantTimeEqual(normalized, entry.code)) {
      matched = entry;
    }
  }
  if (!matched) return { valid: false };
  return { valid: true, label: matched.label, ttlSeconds: matched.ttlSeconds };
}

export async function createSignedActivationToken(
  label: string,
  expiresAtMs: number,
  secret: string,
  issuedAtMs: number = Date.now()
): Promise<string> {
  const payload = toBase64Url(JSON.stringify({ l: label, iat: issuedAtMs, exp: expiresAtMs }));
  const sig = await hmacSha256Hex(payload, secret);
  return `${payload}.${sig}`;
}

export function extractCookieValue(cookieHeader: string | null, name: string): string {
  if (!cookieHeader) return '';
  const parts = cookieHeader.split(';');
  for (const p of parts) {
    const eq = p.indexOf('=');
    if (eq <= 0) continue;
    const k = p.slice(0, eq).trim();
    if (k === name) {
      return p.slice(eq + 1).trim();
    }
  }
  return '';
}

export async function verifyActivationCookieHeader(
  cookieHeader: string | null,
  secret: string,
  nowMs: number = Date.now()
): Promise<CookieSessionStatus> {
  if (!secret) return { valid: false };
  const token = extractCookieValue(cookieHeader, ACTIVATION_COOKIE_NAME);
  if (!token) return { valid: false };
  const dot = token.indexOf('.');
  if (dot <= 0 || dot === token.length - 1) return { valid: false };

  const payloadB64 = token.slice(0, dot);
  const sigHex = token.slice(dot + 1);
  const expectedSig = await hmacSha256Hex(payloadB64, secret);
  if (!constantTimeEqual(sigHex, expectedSig)) {
    return { valid: false };
  }

  const jsonStr = fromBase64Url(payloadB64);
  if (!jsonStr) return { valid: false };
  try {
    const parsed = JSON.parse(jsonStr) as { l?: string; iat?: number; exp?: number };
    if (typeof parsed.exp !== 'number' || !Number.isFinite(parsed.exp) || nowMs >= parsed.exp) {
      return { valid: false };
    }
    return {
      valid: true,
      label: String(parsed.l || 'GUEST'),
      issuedAt: typeof parsed.iat === 'number' ? parsed.iat : 0,
      expiresAt: parsed.exp,
    };
  } catch {
    return { valid: false };
  }
}

export function buildActivationSetCookie(token: string, maxAgeSec: number, isHttps: boolean): string {
  const parts = [
    `${ACTIVATION_COOKIE_NAME}=${token}`,
    'Path=/',
    'HttpOnly',
    'SameSite=Lax',
    `Max-Age=${Math.max(0, Math.floor(maxAgeSec))}`,
  ];
  if (isHttps) {
    parts.push('Secure');
  }
  return parts.join('; ');
}

export const ALLOWED_GATEWAY_PREFIXES = [
  '/api/',
  '/video_feed',
  '/static/evidence/',
  '/static/items/',
  '/SmartRiver.apk',
  '/download_standalone_app',
  '/download_ios_profile',
  '/manifest.json',
  '/app_icon_192.png',
  '/app_icon_512.png',
  '/sw.js',
] as const;

export const MAX_JSON_BODY_BYTES = 1 * 1024 * 1024; // 1 MB
export const MAX_UPLOAD_BODY_BYTES = 12 * 1024 * 1024; // 12 MB

export interface GatewayPathValidation {
  ok: boolean;
  normalized?: string;
  reason?: string;
}

export function validateGatewayPath(rawTarget: string): GatewayPathValidation {
  if (!rawTarget || typeof rawTarget !== 'string') {
    return { ok: false, reason: 'Empty target path' };
  }
  if (!rawTarget.startsWith('/') || rawTarget.startsWith('//')) {
    return { ok: false, reason: 'Must start with a single leading slash' };
  }
  if (/[\x00-\x1f\x7f\\@]/.test(rawTarget)) {
    return { ok: false, reason: 'Disallowed control, backslash, or authority character' };
  }

  let decoded = rawTarget;
  for (let i = 0; i < 2; i += 1) {
    try {
      const next = decodeURIComponent(decoded);
      if (next === decoded) break;
      decoded = next;
    } catch {
      return { ok: false, reason: 'Malformed percent-encoding' };
    }
  }

  if (
    !decoded.startsWith('/') ||
    decoded.startsWith('//') ||
    decoded.includes('..') ||
    /[\x00-\x1f\x7f\\@]/.test(decoded)
  ) {
    return { ok: false, reason: 'Traversal or unsafe decoded character detected' };
  }

  const matchesPrefix = ALLOWED_GATEWAY_PREFIXES.some((prefix) => decoded.startsWith(prefix));
  if (!matchesPrefix) {
    return { ok: false, reason: 'Path outside allowlisted gateway prefixes' };
  }

  return { ok: true, normalized: rawTarget };
}

export function getMaxBodyBytes(contentType: string | null): number {
  const ct = String(contentType || '').toLowerCase();
  if (ct.includes('multipart/form-data') || ct.includes('image/')) {
    return MAX_UPLOAD_BODY_BYTES;
  }
  return MAX_JSON_BODY_BYTES;
}

export function applyGatewaySecurityHeaders(headers: Headers, isStaticAsset: boolean): void {
  headers.set('cache-control', isStaticAsset ? 'public, max-age=300' : 'no-store');
  headers.set('strict-transport-security', 'max-age=31536000; includeSubDomains');
  headers.set('x-content-type-options', 'nosniff');
  headers.set('x-frame-options', 'SAMEORIGIN');
  headers.set('referrer-policy', 'strict-origin-when-cross-origin');
  headers.set('permissions-policy', 'geolocation=(self), camera=(self), microphone=()');
}

function getBackendBaseUrl(): string {
  return (process.env.SMARTRIVER_BACKEND_URL || '').replace(/\/$/, '');
}

function calcAqiEpa(pm25: number): number {
  const breakpoints: Array<[number, number, number, number]> = [
    [0.0, 12.0, 0, 50],
    [12.1, 35.4, 51, 100],
    [35.5, 55.4, 101, 150],
    [55.5, 150.4, 151, 200],
    [150.5, 250.4, 201, 300],
    [250.5, 500.4, 301, 500],
  ];
  for (const [lo, hi, aLo, aHi] of breakpoints) {
    if (pm25 >= lo && pm25 <= hi) {
      return Math.round(((aHi - aLo) / (hi - lo)) * (pm25 - lo) + aLo);
    }
  }
  return pm25 > 500.4 ? 500 : 50;
}

async function buildHazeFallbackResponse(): Promise<Response> {
  try {
    const aqUrl =
      'https://air-quality-api.open-meteo.com/v1/air-quality?latitude=1.6005&longitude=103.8185&current=pm10,pm2_5&timezone=Asia%2FSingapore';
    const r = await fetch(aqUrl, { signal: AbortSignal.timeout(5000) });
    if (r.ok) {
      const data = (await r.json()) as { current?: { pm2_5?: number; pm10?: number } };
      const pm25 = Number(data.current?.pm2_5 ?? 14.2);
      const pm10 = Number(data.current?.pm10 ?? 22.1);
      const aqi = calcAqiEpa(pm25);
      let status = 'Optimal';
      let color = '#16A34A';
      if (aqi > 200) {
        status = 'Hazardous';
        color = '#991B1B';
      } else if (aqi > 150) {
        status = 'Unhealthy';
        color = '#DC2626';
      } else if (aqi > 100) {
        status = 'Elevated';
        color = '#EA580C';
      } else if (aqi > 50) {
        status = 'Moderate';
        color = '#D97706';
      }
      return Response.json(
        {
          aqi,
          status,
          color,
          pm25: Number(pm25.toFixed(1)),
          pm10: Number(pm10.toFixed(1)),
          hardware_active: false,
          raw_dust: 0,
          backend_online: false,
        },
        { headers: { 'Cache-Control': 'no-store' } }
      );
    }
  } catch (err) {
    console.error('[SmartRiver Gateway] Open-Meteo fallback error', err);
  }
  return Response.json(
    {
      aqi: 42,
      status: 'Optimal',
      color: '#16A34A',
      pm25: 10.1,
      pm10: 18.4,
      hardware_active: false,
      raw_dust: 0,
      backend_online: false,
    },
    { headers: { 'Cache-Control': 'no-store' } }
  );
}

function buildSensorsFallbackResponse(): Response {
  return Response.json(
    {
      backend_online: false,
      active_device: 'NODE-01',
      active: 'STANDBY — EC2 edge server offline; showing cached station baseline.',
      sensors: {
        temperature: 28.0,
        humidity: 82.0,
        gas_level: 320,
        dust_density: 0.008,
        battery_v: 12.6,
        current_ma: 195.0,
        battery_percent: 94,
        low_battery_warn: false,
      },
      sensor_health: {
        device_id: 'NODE-01',
        esp32: {
          online: false,
          state: 'OFF',
          age_sec: null,
          last_seen: '',
          post_count: 0,
          detail: 'EC2 edge server unreachable (OFF)',
        },
        modules: {
          dht11: { name: 'DHT11 Temp & Humidity', on: false, ok: false, state: 'OFF', detail: 'Server offline (cached)' },
          mq135: { name: 'MQ-135 Gas Sensor', on: false, ok: false, state: 'OFF', detail: 'Server offline (cached)' },
          dust: { name: 'Optical Dust Sensor', on: false, ok: false, state: 'OFF', detail: 'Server offline (cached)' },
          camera: { name: '4G RTSP Camera', on: false, ok: false, state: 'OFF', detail: 'Server offline (cached)' },
          power: { name: 'Solar / Battery Power', on: false, ok: false, state: 'OFF', detail: 'Cached: 94% · 12.6V' },
        },
        summary: {
          total: 5,
          ok_count: 0,
          fault_count: 0,
          off_count: 5,
          overall: 'OFFLINE',
        },
      },
      devices: {
        'NODE-01': {
          id: 'NODE-01',
          name: 'Sg. Tiram • Ulu Tiram Sector',
          lat: 1.6005,
          lng: 103.8185,
          rtsp_url: 'rtsp://***:***@tailscale-camera.internal:554/stream2',
          sensors: {
            temperature: 28.0,
            humidity: 82.0,
            gas_level: 320,
            dust_density: 0.008,
            battery_v: 12.6,
            current_ma: 195.0,
            battery_percent: 94,
            low_battery_warn: false,
          },
        },
        'NODE-02': {
          id: 'NODE-02',
          name: 'Sg. Tiram Upstream Beacon',
          lat: 1.6042,
          lng: 103.8155,
          rtsp_url: 'rtsp://***:***@tailscale-camera.internal:554/stream2',
          sensors: {
            temperature: 27.9,
            humidity: 75.0,
            gas_level: 145,
            dust_density: 0.019,
            battery_v: 12.4,
            current_ma: 215.0,
            battery_percent: 82,
            low_battery_warn: false,
          },
        },
        'NODE-03': {
          id: 'NODE-03',
          name: 'Sg. Tiram Downstream Gate',
          lat: 1.596,
          lng: 103.8225,
          rtsp_url: 'rtsp://***:***@tailscale-camera.internal:554/stream2',
          sensors: {
            temperature: 29.1,
            humidity: 70.0,
            gas_level: 195,
            dust_density: 0.031,
            battery_v: 12.5,
            current_ma: 230.0,
            battery_percent: 88,
            low_battery_warn: false,
          },
        },
      },
      telemetry: {
        incident_cat: 'STANDBY',
        status: 'OFFLINE',
        reasoning: 'EC2 edge server unreachable. Displaying cached Sungai Tiram baseline.',
        gpu_temp: 0,
        risk_score: 5,
        river_color: 'NORMAL',
        debris_count: 0,
        latest_face: null,
        detected_targets: [],
        stream_online: false,
        active_rtsp: 'rtsp://***:***@tailscale-camera.internal:554/stream2',
      },
      deep_reasoning: {
        confidence: 95,
        predictive_forecast: 'EC2 edge link unavailable. Telemetry resumes automatically when server reconnects.',
        recommended_sop: 'Verify private EC2 edge server health and Tailscale link.',
        spatial_graph: 'Awaiting optical feed connection.',
        visual_scene: 'Edge gateway offline fallback active.',
      },
      problems: {
        'Gas Hazard': 0,
        'Floating Debris': 0,
        'Perimeter Breach': 0,
        'Lens Tamper': 0,
        'Water Discoloration': 0,
      },
      trend: [],
      history: [],
      audit: [],
      gallery: [],
    },
    { headers: { 'Cache-Control': 'no-store' } }
  );
}

function buildRbacFallbackResponse(): Response {
  return Response.json(
    {
      backend_online: false,
      users: {},
      tasks: [],
      daily_workflows: {},
      inventory: [],
      stock_logs: [],
      notifications: [],
      login_audit_logs: [],
      security_stats: { ddos_blocked: 0, brute_blocked: 0 },
      alarm_seq: 1,
    },
    { headers: { 'Cache-Control': 'no-store' } }
  );
}

function getActivationConfig() {
  const rawCodes = process.env.SMARTRIVER_ACTIVATION_CODES || '';
  const entries = parseActivationCodes(rawCodes);
  const secret =
    process.env.SMARTRIVER_GATE_SECRET ||
    (rawCodes ? `sr_gate_fallback_${rawCodes.length}_${rawCodes.slice(0, 8)}` : '');
  return {
    enabled: entries.length > 0,
    rawCodes,
    secret,
  };
}

function isRequestHttps(req: Request): boolean {
  const proto = req.headers.get('x-forwarded-proto') || '';
  if (proto.toLowerCase() === 'https') return true;
  return req.url.startsWith('https://');
}

function isPublicPwaAsset(rawTarget: string): boolean {
  return (
    rawTarget === '/manifest.json' ||
    rawTarget === '/sw.js' ||
    rawTarget === '/app_icon_192.png' ||
    rawTarget === '/app_icon_512.png'
  );
}

interface RemoteGateState {
  gate_enabled: boolean;
  revoked_before_ms: number;
  redeemed_count: number;
  revoked_codes: string[];
}

let cachedGateState: { fetchedAt: number; state: RemoteGateState } | null = null;

function isOwnerLabel(label: string | undefined): boolean {
  const u = String(label || '').toUpperCase();
  return u.startsWith('OWNER') || u === 'ADMIN';
}

function getClientIp(req: Request): string {
  const fwd = req.headers.get('x-forwarded-for') || '';
  if (fwd) return fwd.split(',')[0].trim();
  return req.headers.get('x-real-ip') || 'unknown';
}

async function fetchRemoteGateState(
  cfg: { enabled: boolean; secret: string },
  bypassCache: boolean = false
): Promise<RemoteGateState> {
  const now = Date.now();
  if (!bypassCache && cachedGateState && now - cachedGateState.fetchedAt < 2000) {
    return cachedGateState.state;
  }
  // Fail-closed default: gate stays ON if backend is briefly unreachable
  const fallback: RemoteGateState = {
    gate_enabled: cfg.enabled,
    revoked_before_ms: 0,
    redeemed_count: 0,
    revoked_codes: [],
  };
  const base = getBackendBaseUrl();
  if (!base || !cfg.secret) return fallback;
  try {
    const r = await fetch(`${base}/api/internal/gate`, {
      method: 'GET',
      headers: { 'X-Gateway-Key': cfg.secret },
      signal: AbortSignal.timeout(3500),
    });
    if (!r.ok) return fallback;
    const data = (await r.json()) as Partial<RemoteGateState>;
    const state: RemoteGateState = {
      gate_enabled: typeof data.gate_enabled === 'boolean' ? data.gate_enabled : cfg.enabled,
      revoked_before_ms: Number(data.revoked_before_ms || 0),
      redeemed_count: Number(data.redeemed_count || 0),
      revoked_codes: Array.isArray(data.revoked_codes) ? data.revoked_codes : [],
    };
    cachedGateState = { fetchedAt: now, state };
    return state;
  } catch {
    return fallback;
  }
}

async function postRemoteGate(
  cfg: { secret: string },
  payload: Record<string, unknown>
): Promise<{ ok: boolean; status: number; data: Record<string, unknown> }> {
  const base = getBackendBaseUrl();
  if (!base || !cfg.secret) {
    return { ok: false, status: 503, data: { ok: false, error: 'Backend gateway not configured.' } };
  }
  try {
    const r = await fetch(`${base}/api/internal/gate`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-Gateway-Key': cfg.secret,
      },
      body: JSON.stringify(payload),
      signal: AbortSignal.timeout(4500),
    });
    const data = (await r.json().catch(() => ({}))) as Record<string, unknown>;
    cachedGateState = null;
    return { ok: r.ok, status: r.status, data };
  } catch {
    return { ok: false, status: 503, data: { ok: false, error: 'Could not reach gate state server.' } };
  }
}

function isSessionValidAgainstRevocation(
  status: CookieSessionStatus,
  revokedBeforeMs: number
): boolean {
  if (!status.valid) return false;
  if (isOwnerLabel(status.label)) return true;
  if (revokedBeforeMs > 0 && (status.issuedAt || 0) < revokedBeforeMs) {
    return false;
  }
  return true;
}

async function handleActivationEndpoint(req: Request, rawTarget: string): Promise<Response | null> {
  const cfg = getActivationConfig();
  const baseHeaders = new Headers();
  applyGatewaySecurityHeaders(baseHeaders, false);

  if (rawTarget === '/_access' && req.method === 'GET') {
    if (!cfg.enabled) {
      return Response.json(
        { ok: true, gate_enabled: false, activated: true, label: 'LOCAL_DEV' },
        { status: 200, headers: baseHeaders }
      );
    }
    const remote = await fetchRemoteGateState(cfg);
    const status = await verifyActivationCookieHeader(req.headers.get('cookie'), cfg.secret);
    const sessionOk = isSessionValidAgainstRevocation(status, remote.revoked_before_ms);
    const effectiveActivated = !remote.gate_enabled || sessionOk;
    return Response.json(
      {
        ok: true,
        gate_enabled: remote.gate_enabled,
        activated: effectiveActivated,
        label: sessionOk ? status.label || null : null,
        expires_at: sessionOk ? status.expiresAt || null : null,
      },
      { status: 200, headers: baseHeaders }
    );
  }

  if (rawTarget === '/_activate' && req.method === 'POST') {
    if (!cfg.enabled) {
      return Response.json(
        { ok: true, gate_enabled: false, activated: true, label: 'LOCAL_DEV' },
        { status: 200, headers: baseHeaders }
      );
    }
    const clientIp = getClientIp(req);
    const rl = await postRemoteGate(cfg, { action: 'check_rate_limit', ip: clientIp });
    if (rl.ok && rl.data.blocked) {
      const mins = Math.max(1, Math.ceil(Number(rl.data.retry_after_sec || 60) / 60));
      return Response.json(
        {
          ok: false,
          activated: false,
          error: `Too many failed attempts. Locked for ${mins} minute(s). Contact Law Hong Yik (+60 10-768 1707).`,
        },
        { status: 429, headers: baseHeaders }
      );
    }

    let code = '';
    try {
      const body = (await req.json()) as { code?: string };
      code = String(body?.code || '');
    } catch {
      return Response.json(
        { ok: false, error: 'Enter a valid activation code.' },
        { status: 400, headers: baseHeaders }
      );
    }

    let check: SignedCodeCheck = verifyActivationCode(code, cfg.rawCodes);
    if (!check.valid) {
      // Do not consume locally until EC2 persistent check_and_redeem confirms!
      check = await verifySignedOneTimeCode(code, cfg.secret, Date.now(), false);
    }
    if (!check.valid || !check.label || !check.ttlSeconds) {
      await postRemoteGate(cfg, { action: 'record_fail', ip: clientIp });
      return Response.json(
        {
          ok: false,
          activated: false,
          error:
            check.reason ||
            'Invalid activation code. Contact Law Hong Yik on WhatsApp (+60 10-768 1707) to request access.',
        },
        { status: 403, headers: baseHeaders }
      );
    }

    // Persistent revocation + single-use burn check on EC2 (for non-owner codes)
    if (!isOwnerLabel(check.label)) {
      const redeem = await postRemoteGate(cfg, {
        action: 'check_and_redeem',
        code: code.trim().toUpperCase(),
        one_time: Boolean(check.oneTime),
        expires_at: check.redeemExpiresAt || Date.now() + check.ttlSeconds * 1000,
      });
      if (!redeem.ok) {
        return Response.json(
          {
            ok: false,
            activated: false,
            error:
              String(redeem.data.reason || '') ||
              'This activation code is no longer valid. Request a fresh code from Law Hong Yik.',
          },
          { status: 403, headers: baseHeaders }
        );
      }
    }

    await postRemoteGate(cfg, { action: 'clear_fail', ip: clientIp });
    const nowMs = Date.now();
    const expiresAt = nowMs + check.ttlSeconds * 1000;
    const token = await createSignedActivationToken(check.label, expiresAt, cfg.secret, nowMs);
    baseHeaders.set(
      'set-cookie',
      buildActivationSetCookie(token, check.ttlSeconds, isRequestHttps(req))
    );
    return Response.json(
      { ok: true, gate_enabled: true, activated: true, label: check.label, expires_at: expiresAt },
      { status: 200, headers: baseHeaders }
    );
  }

  if (rawTarget === '/_keygen' && req.method === 'POST') {
    if (!cfg.enabled || !cfg.secret) {
      return Response.json(
        { ok: false, error: 'Activation gate is not configured on this environment.' },
        { status: 503, headers: baseHeaders }
      );
    }
    const status = await verifyActivationCookieHeader(req.headers.get('cookie'), cfg.secret);
    if (!status.valid || !isOwnerLabel(status.label)) {
      return Response.json(
        { ok: false, error: 'Owner master code required to generate access codes.' },
        { status: 403, headers: baseHeaders }
      );
    }

    let durationKey: KeyDurationKey = '1h';
    let oneTime = true;
    try {
      const body = (await req.json()) as { duration?: string; one_time?: boolean };
      const d = String(body?.duration || '1h').toLowerCase() as KeyDurationKey;
      if (d in DURATION_TABLE) {
        durationKey = d;
      }
      if (typeof body?.one_time === 'boolean') {
        oneTime = body.one_time;
      }
    } catch {
      // use defaults
    }

    const gen = await generateSignedOneTimeCode(durationKey, oneTime, cfg.secret);
    return Response.json(
      {
        ok: true,
        code: gen.code,
        duration: gen.durationKey,
        one_time: gen.oneTime,
        redeem_expires_at: gen.redeemExpiresAt,
        session_ttl_sec: gen.sessionTtlSec,
        portal_url: 'https://smartriver-command.vercel.app',
        demo_url: 'https://smartriver-command.vercel.app/demo',
      },
      { status: 200, headers: baseHeaders }
    );
  }

  if (rawTarget === '/_gate_control' && req.method === 'POST') {
    if (!cfg.enabled || !cfg.secret) {
      return Response.json(
        { ok: false, error: 'Activation gate not configured.' },
        { status: 503, headers: baseHeaders }
      );
    }
    const status = await verifyActivationCookieHeader(req.headers.get('cookie'), cfg.secret);
    if (!status.valid || !isOwnerLabel(status.label)) {
      return Response.json(
        { ok: false, error: 'Owner master code required.' },
        { status: 403, headers: baseHeaders }
      );
    }

    let body: { action?: string; enabled?: boolean; code?: string } = {};
    try {
      body = (await req.json()) as { action?: string; enabled?: boolean; code?: string };
    } catch {
      return Response.json({ ok: false, error: 'Invalid JSON body.' }, { status: 400, headers: baseHeaders });
    }

    const act = String(body.action || 'status');
    if (act === 'status') {
      const st = await fetchRemoteGateState(cfg, true);
      return Response.json({ ok: true, ...st }, { status: 200, headers: baseHeaders });
    }
    if (act === 'set_gate_enabled') {
      const r = await postRemoteGate(cfg, { action: 'set_gate_enabled', enabled: Boolean(body.enabled) });
      return Response.json(r.data, { status: r.ok ? 200 : r.status, headers: baseHeaders });
    }
    if (act === 'revoke_all_guests') {
      const r = await postRemoteGate(cfg, { action: 'revoke_all_guests' });
      return Response.json(r.data, { status: r.ok ? 200 : r.status, headers: baseHeaders });
    }
    if (act === 'revoke_code') {
      const r = await postRemoteGate(cfg, { action: 'revoke_code', code: String(body.code || '') });
      return Response.json(r.data, { status: r.ok ? 200 : r.status, headers: baseHeaders });
    }
    return Response.json({ ok: false, error: 'Unknown control action.' }, { status: 400, headers: baseHeaders });
  }

  if (rawTarget === '/_deactivate' && req.method === 'POST') {
    baseHeaders.set('set-cookie', buildActivationSetCookie('', 0, isRequestHttps(req)));
    return Response.json(
      { ok: true, gate_enabled: cfg.enabled, activated: false },
      { status: 200, headers: baseHeaders }
    );
  }

  return null;
}

async function handleProxy(req: Request): Promise<Response> {
  const reqUrl = new URL(req.url);
  const rawTarget = reqUrl.searchParams.get('p') || '';

  const gateResponse = await handleActivationEndpoint(req, rawTarget);
  if (gateResponse) {
    return gateResponse;
  }

  const validation = validateGatewayPath(rawTarget);
  if (!validation.ok) {
    return Response.json(
      { ok: false, error: 'Invalid or disallowed gateway target path.' },
      { status: 400 }
    );
  }

  // Server-enforced Activation Gate: check persistent ON/OFF state + revocation epoch
  const cfg = getActivationConfig();
  if (cfg.enabled && !isPublicPwaAsset(rawTarget)) {
    const remote = await fetchRemoteGateState(cfg);
    if (remote.gate_enabled) {
      const cookieStatus = await verifyActivationCookieHeader(req.headers.get('cookie'), cfg.secret);
      if (!isSessionValidAgainstRevocation(cookieStatus, remote.revoked_before_ms)) {
        const denyHeaders = new Headers();
        applyGatewaySecurityHeaders(denyHeaders, false);
        return Response.json(
          {
            ok: false,
            activation_required: true,
            error: 'Activation code required. Contact Law Hong Yik (+60 10-768 1707) to unlock live access.',
          },
          { status: 401, headers: denyHeaders }
        );
      }
    }
  }

  const upstreamParams = new URLSearchParams();
  reqUrl.searchParams.forEach((value, key) => {
    if (key !== 'p') {
      upstreamParams.append(key, value);
    }
  });
  const qs = upstreamParams.toString();
  const targetUrl = `${getBackendBaseUrl()}${rawTarget}${qs ? `?${qs}` : ''}`;

  const headers = new Headers();
  if (cfg.secret) {
    headers.set('x-gateway-key', cfg.secret);
  }
  const contentType = req.headers.get('content-type');
  if (contentType) {
    headers.set('content-type', contentType);
  }
  const authHeader = req.headers.get('authorization');
  if (authHeader) {
    headers.set('authorization', authHeader);
  }
  const srToken = req.headers.get('x-sr-token');
  if (srToken) {
    headers.set('x-sr-token', srToken);
  }
  const forwardedFor = req.headers.get('x-forwarded-for');
  if (forwardedFor) {
    headers.set('x-forwarded-for', forwardedFor);
  }

  const isVideoFeed = rawTarget === '/video_feed';
  const isStaticAsset =
    rawTarget.startsWith('/static/evidence/') || rawTarget.startsWith('/static/items/');

  let bodyBuffer: ArrayBuffer | undefined;
  if (req.method !== 'GET' && req.method !== 'HEAD') {
    const maxBytes = getMaxBodyBytes(contentType);
    const declaredLen = Number(req.headers.get('content-length') || '0');
    if (declaredLen > maxBytes) {
      return Response.json(
        { ok: false, error: 'Payload exceeds gateway size limit.' },
        { status: 413 }
      );
    }
    bodyBuffer = await req.arrayBuffer();
    if (bodyBuffer.byteLength > maxBytes) {
      return Response.json(
        { ok: false, error: 'Payload exceeds gateway size limit.' },
        { status: 413 }
      );
    }
  }

  try {
    const upstream = await fetch(targetUrl, {
      method: req.method,
      headers,
      body: bodyBuffer,
      redirect: 'manual',
      signal: isVideoFeed ? req.signal : AbortSignal.timeout(9000),
    });

    const respHeaders = new Headers();
    const upContentType = upstream.headers.get('content-type');
    if (upContentType) {
      respHeaders.set('content-type', upContentType);
    }
    const contentDisp = upstream.headers.get('content-disposition');
    if (contentDisp) {
      respHeaders.set('content-disposition', contentDisp);
    }
    const streamHeader = upstream.headers.get('x-stream-online');
    if (streamHeader) {
      respHeaders.set('x-stream-online', streamHeader);
    }

    if (isVideoFeed) {
      respHeaders.set('cache-control', 'no-store, no-cache, must-revalidate');
      respHeaders.set('x-accel-buffering', 'no');
      if (!upContentType) {
        respHeaders.set('content-type', 'multipart/x-mixed-replace; boundary=frame');
      }
      return new Response(upstream.body, {
        status: upstream.status,
        headers: respHeaders,
      });
    }

    applyGatewaySecurityHeaders(respHeaders, isStaticAsset);

    return new Response(upstream.body, {
      status: upstream.status,
      headers: respHeaders,
    });
  } catch (err) {
    console.error('[SmartRiver Gateway]', rawTarget, err);

    if (req.method === 'GET') {
      if (rawTarget === '/api/haze') {
        return buildHazeFallbackResponse();
      }
      if (rawTarget === '/api/sensors') {
        return buildSensorsFallbackResponse();
      }
      if (rawTarget === '/api/rbac') {
        return buildRbacFallbackResponse();
      }
      return Response.json(
        { ok: false, backend_online: false, error: 'EC2 edge server unreachable' },
        { status: 503, headers: { 'Cache-Control': 'no-store' } }
      );
    }

    return Response.json(
      { ok: false, error: 'EC2 edge server unreachable' },
      { status: 503, headers: { 'Cache-Control': 'no-store' } }
    );
  }
}

export async function GET(req: Request): Promise<Response> {
  return handleProxy(req);
}

export async function HEAD(req: Request): Promise<Response> {
  return handleProxy(req);
}

export async function POST(req: Request): Promise<Response> {
  return handleProxy(req);
}

export async function OPTIONS(): Promise<Response> {
  return new Response(null, {
    status: 204,
    headers: {
      'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type, Authorization, X-SR-Token',
    },
  });
}
