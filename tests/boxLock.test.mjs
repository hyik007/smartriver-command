import test from 'node:test';
import assert from 'node:assert/strict';

import { formatPinCountdown, isWeakPadlockPin } from '../src/lib/boxLock.ts';

test('isWeakPadlockPin flags default/repeating/sequential PINs and accepts strong ones', () => {
  assert.equal(isWeakPadlockPin('001'), true);
  assert.equal(isWeakPadlockPin('000'), true);
  assert.equal(isWeakPadlockPin('555'), true);
  assert.equal(isWeakPadlockPin('123'), true);
  assert.equal(isWeakPadlockPin('749'), false);
  assert.equal(isWeakPadlockPin('382'), false);
  assert.equal(isWeakPadlockPin(''), false);
});

test('formatPinCountdown formats mm:ss cleanly without negative values', () => {
  assert.equal(formatPinCountdown(60), '1:00');
  assert.equal(formatPinCountdown(9), '0:09');
  assert.equal(formatPinCountdown(-5), '0:00');
});
