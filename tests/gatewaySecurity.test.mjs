import test from 'node:test';
import assert from 'node:assert/strict';
import {
  validateGatewayPath,
  getMaxBodyBytes,
  applyGatewaySecurityHeaders,
} from '../api/gateway.ts';

test('validateGatewayPath allows legitimate allowlisted endpoints', () => {
  assert.equal(validateGatewayPath('/api/sensors').ok, true);
  assert.equal(validateGatewayPath('/api/rbac').ok, true);
  assert.equal(validateGatewayPath('/video_feed').ok, true);
  assert.equal(validateGatewayPath('/static/evidence/proof_123.jpg').ok, true);
  assert.equal(validateGatewayPath('/static/items/mq135.png').ok, true);
});

test('validateGatewayPath rejects traversal, encoding tricks, and host injection', () => {
  const attacks = [
    '',
    'api/sensors',
    '//evil.com/api/sensors',
    '/api/../etc/passwd',
    '/api/%2e%2e/secret',
    '/api/%252e%252e/secret',
    '/api/..\\secret',
    '/api/foo%00bar',
    '/api/sensors@evil.com',
    '/admin/debug',
    'http://169.254.169.254/latest/meta-data/',
  ];
  for (const raw of attacks) {
    const res = validateGatewayPath(raw);
    assert.equal(res.ok, false, `Expected attack path to be rejected: ${raw}`);
  }
});

test('getMaxBodyBytes enforces strict caps for JSON vs multipart uploads', () => {
  assert.equal(getMaxBodyBytes('application/json'), 1 * 1024 * 1024);
  assert.equal(getMaxBodyBytes(null), 1 * 1024 * 1024);
  assert.equal(getMaxBodyBytes('multipart/form-data; boundary=----abc'), 12 * 1024 * 1024);
});

test('applyGatewaySecurityHeaders sets HSTS and OWASP headers', () => {
  const h = new Headers();
  applyGatewaySecurityHeaders(h, false);
  assert.match(h.get('strict-transport-security') || '', /max-age=31536000/);
  assert.equal(h.get('x-content-type-options'), 'nosniff');
  assert.equal(h.get('x-frame-options'), 'SAMEORIGIN');
  assert.equal(h.get('referrer-policy'), 'strict-origin-when-cross-origin');
  assert.equal(h.get('cache-control'), 'no-store');
});
