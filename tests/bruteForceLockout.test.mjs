import test from 'node:test';
import assert from 'node:assert/strict';
import { createMockEdgeServer } from '../scripts/mock-edge-server.mjs';

async function jsonReq(baseUrl, pathname, method = 'GET', body = undefined, headers = {}) {
  const res = await fetch(`${baseUrl}${pathname}`, {
    method,
    headers: {
      ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}),
      ...headers,
    },
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  return { status: res.status, data };
}

test('brute-force lockout enforces 5-fail/15-min block, expiry, clear_fail & single-use code burn', async () => {
  let fakeNow = 1_800_000_000_000;
  const SECRET = 'unit-test-256bit-gateway-secret-0123456789abcdef';
  const { server } = createMockEdgeServer({
    gateSecret: SECRET,
    gateEnabled: true,
    maxFailedAttempts: 5,
    lockoutWindowMs: 15 * 60 * 1000,
    sensorRateLimitMs: 1000,
    now: () => fakeNow,
  });

  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
  const { port } = server.address();
  const baseUrl = `http://127.0.0.1:${port}`;
  const authHeaders = { 'X-Gateway-Key': SECRET };

  try {
    // 1. Service-to-service gate API rejects missing or forged X-Gateway-Key (403)
    const noKey = await jsonReq(baseUrl, '/api/internal/gate', 'GET');
    assert.equal(noKey.status, 403);
    const badKey = await jsonReq(baseUrl, '/api/internal/gate', 'GET', undefined, {
      'X-Gateway-Key': 'wrong-secret',
    });
    assert.equal(badKey.status, 403);

    // 2. Brute-force 5 failed attempts from attacker IP triggers lockout
    const ip = '203.0.113.42';
    for (let i = 1; i <= 4; i += 1) {
      await jsonReq(baseUrl, '/api/internal/gate', 'POST', { action: 'record_fail', ip }, authHeaders);
      const chk = await jsonReq(baseUrl, '/api/internal/gate', 'POST', { action: 'check_rate_limit', ip }, authHeaders);
      assert.equal(chk.data.blocked, false);
      assert.equal(chk.data.attempts, i);
    }

    // 5th failure locks the IP out
    await jsonReq(baseUrl, '/api/internal/gate', 'POST', { action: 'record_fail', ip }, authHeaders);
    const locked = await jsonReq(baseUrl, '/api/internal/gate', 'POST', { action: 'check_rate_limit', ip }, authHeaders);
    assert.equal(locked.data.blocked, true);
    assert.equal(locked.data.attempts, 5);
    assert.ok(locked.data.retry_after_sec > 0);

    // Another unrelated IP is NOT affected
    const otherIp = await jsonReq(
      baseUrl,
      '/api/internal/gate',
      'POST',
      { action: 'check_rate_limit', ip: '198.51.100.7' },
      authHeaders
    );
    assert.equal(otherIp.data.blocked, false);

    // 3. Sliding 15-minute window expires cleanly
    fakeNow += 15 * 60 * 1000 + 1000;
    const afterExpiry = await jsonReq(baseUrl, '/api/internal/gate', 'POST', { action: 'check_rate_limit', ip }, authHeaders);
    assert.equal(afterExpiry.data.blocked, false);
    assert.equal(afterExpiry.data.attempts, 0);

    // 4. clear_fail immediately clears failure counter on valid login
    await jsonReq(baseUrl, '/api/internal/gate', 'POST', { action: 'record_fail', ip }, authHeaders);
    await jsonReq(baseUrl, '/api/internal/gate', 'POST', { action: 'clear_fail', ip }, authHeaders);
    const cleared = await jsonReq(baseUrl, '/api/internal/gate', 'POST', { action: 'check_rate_limit', ip }, authHeaders);
    assert.equal(cleared.data.attempts, 0);

    // 5. Persistent 1-time code redemption blocks replay & revoked codes
    const oneTimeCode = 'SRC-Q1H-TEST-1234-ABCDEF123456';
    const firstRedeem = await jsonReq(
      baseUrl,
      '/api/internal/gate',
      'POST',
      { action: 'check_and_redeem', code: oneTimeCode, one_time: true, expires_at: fakeNow + 600_000 },
      authHeaders
    );
    assert.equal(firstRedeem.status, 200);

    const replay = await jsonReq(
      baseUrl,
      '/api/internal/gate',
      'POST',
      { action: 'check_and_redeem', code: oneTimeCode, one_time: true, expires_at: fakeNow + 600_000 },
      authHeaders
    );
    assert.equal(replay.status, 403);
    assert.match(String(replay.data.reason || ''), /already been redeemed/i);

    const revCode = 'SRC-T1H-TEST-9999-ABCDEF123456';
    await jsonReq(baseUrl, '/api/internal/gate', 'POST', { action: 'revoke_code', code: revCode }, authHeaders);
    const revAttempt = await jsonReq(
      baseUrl,
      '/api/internal/gate',
      'POST',
      { action: 'check_and_redeem', code: revCode, one_time: false },
      authHeaders
    );
    assert.equal(revAttempt.status, 403);
    assert.match(String(revAttempt.data.reason || ''), /revoked/i);

    // 6. Mock hardware POST /api/sensors enforces bounds & flood rate-limit
    const badTemp = await jsonReq(baseUrl, '/api/sensors', 'POST', { temp: 9999, mq135: 400 });
    assert.equal(badTemp.status, 400);

    const validPost = await jsonReq(baseUrl, '/api/sensors', 'POST', {
      temp: 31.0,
      hum: 72.0,
      mq135: 612,
      dust: 0.04,
      debris_count: 5,
    });
    assert.equal(validPost.status, 200);
    assert.equal(validPost.data.risk_score, 50);
    assert.equal(validPost.data.risk_tier, 'ELEVATED');

    const floodPost = await jsonReq(baseUrl, '/api/sensors', 'POST', { temp: 31.0, mq135: 612 });
    assert.equal(floodPost.status, 429);
  } finally {
    await new Promise((resolve) => server.close(resolve));
  }
});
