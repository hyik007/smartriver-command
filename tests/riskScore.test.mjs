import test from 'node:test';
import assert from 'node:assert/strict';
import { calculatePureMaxRisk, getRiskTier } from '../src/lib/riskScore.ts';

test('Pure MAX Single-Sensor Proof Table (all 8 scenarios)', () => {
  // 1. Floating Trash (10+ items / dense pile) => 100% CRITICAL
  const trash = calculatePureMaxRisk({ debrisCount: 10 });
  assert.equal(trash.breakdown.trash, 100);
  assert.equal(trash.score, 100);
  assert.equal(trash.tier, 'CRITICAL');

  // 2. Dark Oil / Black Sludge (ΔE >= 30 across ROI) => 100% CRITICAL
  const oil = calculatePureMaxRisk({ waterDeltaE: 30, riverColor: 'OIL / DARK EFFLUENT' });
  assert.equal(oil.breakdown.waterColor, 100);
  assert.equal(oil.score, 100);
  assert.equal(oil.tier, 'CRITICAL');

  // 3. Toxic Gas (> 1,500 ppm) => 100% CRITICAL
  const gas = calculatePureMaxRisk({ gasPpm: 1550 });
  assert.equal(gas.breakdown.gas, 100);
  assert.equal(gas.score, 100);
  assert.equal(gas.tier, 'CRITICAL');

  // 4. Optical Dust / Smoke (>= 0.50 mg/m³) => 100% CRITICAL
  const dust = calculatePureMaxRisk({ dustMgM3: 0.5 });
  assert.equal(dust.breakdown.dust, 100);
  assert.equal(dust.score, 100);
  assert.equal(dust.tier, 'CRITICAL');

  // 5. Extreme Heat / Fire (46°C) => 75% CRITICAL
  const fire = calculatePureMaxRisk({ temperatureC: 46 });
  assert.equal(fire.breakdown.heat, 75);
  assert.equal(fire.score, 75);
  assert.equal(fire.tier, 'CRITICAL');

  // 6. Normal Hot Afternoon (37°C sun only) => 19% SAFE (zero false alarms)
  const hotSun = calculatePureMaxRisk({ temperatureC: 37 });
  assert.equal(hotSun.breakdown.heat, 19);
  assert.equal(hotSun.score, 19);
  assert.equal(hotSun.tier, 'SAFE');

  // 7. Sungai Skudai Case (5 trash, 612 ppm gas) => max(50, 26) = 50% ELEVATED
  const skudai = calculatePureMaxRisk({ debrisCount: 5, gasPpm: 612 });
  assert.equal(skudai.breakdown.trash, 50);
  assert.equal(skudai.breakdown.gas, 26);
  assert.equal(skudai.score, 50);
  assert.equal(skudai.tier, 'ELEVATED');
  assert.equal(skudai.triggerSensor, 'trash');

  // 8. Camera Tamper => 100% CRITICAL
  const tamper = calculatePureMaxRisk({ cameraTamper: true });
  assert.equal(tamper.breakdown.tamper, 100);
  assert.equal(tamper.score, 100);
  assert.equal(tamper.tier, 'CRITICAL');
});

test('Pure MAX alert band boundaries (0-39 SAFE, 40-69 ELEVATED, 70-100 CRITICAL)', () => {
  assert.equal(getRiskTier(0), 'SAFE');
  assert.equal(getRiskTier(39), 'SAFE');
  assert.equal(getRiskTier(40), 'ELEVATED');
  assert.equal(getRiskTier(69), 'ELEVATED');
  assert.equal(getRiskTier(70), 'CRITICAL');
  assert.equal(getRiskTier(100), 'CRITICAL');
});
