import test from 'node:test';
import assert from 'node:assert/strict';
import {
  ACTIVATION_COOKIE_NAME,
  buildActivationSetCookie,
  createSignedActivationToken,
  parseActivationCodes,
  verifyActivationCode,
  verifyActivationCookieHeader,
} from '../api/activation.ts';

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

  // Tampered signature must fail
  const tampered = `${ACTIVATION_COOKIE_NAME}=${token.slice(0, -2)}00`;
  assert.equal((await verifyActivationCookieHeader(tampered, SAMPLE_SECRET, now + 1000)).valid, false);

  // Expired token must fail
  assert.equal((await verifyActivationCookieHeader(cookieHeader, SAMPLE_SECRET, now + 120_000)).valid, false);

  // Set-Cookie flags include HttpOnly, SameSite=Lax, and Secure on HTTPS
  const setCookie = buildActivationSetCookie(token, 3600, true);
  assert.match(setCookie, /HttpOnly/);
  assert.match(setCookie, /SameSite=Lax/);
  assert.match(setCookie, /Secure/);
});
