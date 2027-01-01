export const ACTIVATION_COOKIE_NAME = 'sr_activation';
export const OWNER_SESSION_TTL_SEC = 7 * 24 * 60 * 60; // 7 days
export const GUEST_SESSION_TTL_SEC = 24 * 60 * 60; // 24 hours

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
    const padded = b64url.replace(/-/g, '+').replace(/_/g, '/') + '='.repeat((4 - (b64url.length % 4)) % 4);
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
  secret: string
): Promise<string> {
  const payload = toBase64Url(JSON.stringify({ l: label, exp: expiresAtMs }));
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
    const parsed = JSON.parse(jsonStr) as { l?: string; exp?: number };
    if (typeof parsed.exp !== 'number' || !Number.isFinite(parsed.exp) || nowMs >= parsed.exp) {
      return { valid: false };
    }
    return {
      valid: true,
      label: String(parsed.l || 'GUEST'),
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
