import test from 'node:test';
import assert from 'node:assert/strict';
import {
  ACTIVATION_COOKIE_NAME,
  buildActivationSetCookie,
  createSignedActivationToken,
  generateSignedOneTimeCode,
  parseActivationCodes,
  verifyActivationCode,
  verifyActivationCookieHeader,
  verifySignedOneTimeCode,
} from '../api/gateway.ts';

const SAMPLE_ENV = 'OWNER:SRC-OWN-9999,GUEST1:SRC-DEMO-1111,GUEST2:SRC-DEMO-2222';
const SAMPLE_SECRET = 'test_hmac_secret_32_bytes_minimum_value';

test('parseActivationCodes parses owner and guest labels with distinct TTLs', () => {
  const entries = parseActivationCodes(SAMPLE_ENV);
  assert.equal(entries.length, 3);
  assert.equal(entries[0].label, 'OWNER');
  assert.equal(entries[0].ttlSeconds, 7 * 24 * 60 * 60);
  assert.equal(entries[1].label, 'GUEST1');
  assert.equal(entries[1].ttlSeconds, 24 * 60 * 60);
});

test('verifyActivationCode accepts valid codes case-insensitively and rejects invalid ones', () => {
  const okOwner = verifyActivationCode('src-own-9999', SAMPLE_ENV);
  assert.equal(okOwner.valid, true);
  assert.equal(okOwner.label, 'OWNER');

  const okGuest = verifyActivationCode('  SRC-DEMO-2222 ', SAMPLE_ENV);
  assert.equal(okGuest.valid, true);
  assert.equal(okGuest.label, 'GUEST2');

  assert.equal(verifyActivationCode('WRONG-CODE', SAMPLE_ENV).valid, false);
  assert.equal(verifyActivationCode('', SAMPLE_ENV).valid, false);
});

test('signed activation cookies validate cleanly and reject tampered or expired tokens', async () => {
  const now = Date.now();
  const token = await createSignedActivationToken('OWNER', now + 60_000, SAMPLE_SECRET);
  const cookieHeader = `foo=bar; ${ACTIVATION_COOKIE_NAME}=${token}`;

  const ok = await verifyActivationCookieHeader(cookieHeader, SAMPLE_SECRET, now + 1000);
  assert.equal(ok.valid, true);
  assert.equal(ok.label, 'OWNER');

  // Tampered signature must fail (always flip last 2 hex chars deterministically)
  const flippedCookieTail = token.slice(-2) === '00' ? 'ff' : '00';
  const tampered = `${ACTIVATION_COOKIE_NAME}=${token.slice(0, -2)}${flippedCookieTail}`;
  assert.equal((await verifyActivationCookieHeader(tampered, SAMPLE_SECRET, now + 1000)).valid, false);

  // Expired token must fail
  assert.equal((await verifyActivationCookieHeader(cookieHeader, SAMPLE_SECRET, now + 120_000)).valid, false);

  // Set-Cookie flags include HttpOnly, SameSite=Lax, and Secure on HTTPS
  const setCookie = buildActivationSetCookie(token, 3600, true);
  assert.match(setCookie, /HttpOnly/);
  assert.match(setCookie, /SameSite=Lax/);
  assert.match(setCookie, /Secure/);
});

test('generated one-time codes validate once, reject replay, reject tamper, and expire cleanly', async () => {
  const now = Date.now();
  const gen = await generateSignedOneTimeCode('1h', true, SAMPLE_SECRET, now);
  assert.match(gen.code, /^SRC-Q1H-[0-9A-Z]+-[0-9A-Z]{4}-[0-9A-F]{12}$/);

  // Tampered code must fail (always flip last 2 hex chars deterministically)
  const flippedCodeTail = gen.code.slice(-2) === '00' ? 'FF' : '00';
  const bad = `${gen.code.slice(0, -2)}${flippedCodeTail}`;
  assert.equal((await verifySignedOneTimeCode(bad, SAMPLE_SECRET, now + 1000, false)).valid, false);

  // Expired code (after 10-min redeem window) must fail
  const expiredRes = await verifySignedOneTimeCode(gen.code, SAMPLE_SECRET, now + 15 * 60_000, false);
  assert.equal(expiredRes.valid, false);

  // First redemption succeeds
  const first = await verifySignedOneTimeCode(gen.code, SAMPLE_SECRET, now + 5000, true);
  assert.equal(first.valid, true);
  assert.equal(first.ttlSeconds, 3600);

  // Second redemption of same One-Time code must fail (replay protection)
  const second = await verifySignedOneTimeCode(gen.code, SAMPLE_SECRET, now + 6000, true);
  assert.equal(second.valid, false);
  assert.match(String(second.reason || ''), /already redeemed/i);
});
