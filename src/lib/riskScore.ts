/**
 * SmartRiver Command — Pure MAX Risk Score Calculation
 * Matches DOE Malaysia API/IPU, U.S. EPA AQI, and NEA Singapore PSI logic:
 * each sensor is scaled independently to 0–100%, and the worst hazard governs.
 */

export type RiskTier = 'SAFE' | 'ELEVATED' | 'CRITICAL';

export interface PureMaxInputs {
  debrisCount?: number;
  gasPpm?: number;
  dustMgM3?: number;
  riverColor?: string;
  waterDeltaE?: number;
  temperatureC?: number;
  cameraTamper?: boolean;
}

export interface PureMaxBreakdown {
  trash: number;
  gas: number;
  dust: number;
  waterColor: number;
  heat: number;
  tamper: number;
}

export interface PureMaxResult {
  score: number;
  tier: RiskTier;
  triggerSensor: keyof PureMaxBreakdown | 'none';
  breakdown: PureMaxBreakdown;
}

function clampPercent(value: number): number {
  if (!Number.isFinite(value)) return 0;
  return Math.max(0, Math.min(100, Math.round(value)));
}

export function getRiskTier(score: number): RiskTier {
  if (score >= 70) return 'CRITICAL';
  if (score >= 40) return 'ELEVATED';
  return 'SAFE';
}

export function calculatePureMaxRisk(inputs: PureMaxInputs): PureMaxResult {
  const debrisCount = Math.max(0, Number(inputs.debrisCount ?? 0));
  const gasPpm = Math.max(0, Number(inputs.gasPpm ?? 0));
  const dustMgM3 = Math.max(0, Number(inputs.dustMgM3 ?? 0));
  const tempC = Number(inputs.temperatureC ?? 0);
  const cameraTamper = Boolean(inputs.cameraTamper);

  // 1) Floating Trash: 10+ items / dense pile => 100% (10% per item)
  const trash = clampPercent(debrisCount * 10);

  // 2) Toxic Gas (MQ-2): baseline 300 ppm => 0%, >= 1,500 ppm => 100% (612 ppm => 26%)
  const gas = clampPercent(((gasPpm - 300) / 1200) * 100);

  // 3) Optical Dust / Smoke: >= 0.50 mg/m³ => 100%
  const dust = clampPercent((dustMgM3 / 0.5) * 100);

  // 4) Water Color (CIE-Lab ROI): ΔE >= 30 or non-NORMAL dark oil / black sludge => 100%
  let waterColor = 0;
  if (typeof inputs.waterDeltaE === 'number' && Number.isFinite(inputs.waterDeltaE)) {
    waterColor = inputs.waterDeltaE >= 30 ? 100 : clampPercent((inputs.waterDeltaE / 30) * 100);
  } else if (inputs.riverColor && String(inputs.riverColor).trim().toUpperCase() !== 'NORMAL') {
    waterColor = 100;
  }

  // 5) Heat (DHT11): baseline 34°C => 0%, 50°C => 100% (37°C => 19% SAFE, 46°C => 75% CRITICAL)
  const heat = clampPercent(((tempC - 34) / 16) * 100);

  // 6) Camera Tamper: binary 100% instant security alert
  const tamper = cameraTamper ? 100 : 0;

  const breakdown: PureMaxBreakdown = { trash, gas, dust, waterColor, heat, tamper };

  let score = 0;
  let triggerSensor: PureMaxResult['triggerSensor'] = 'none';
  for (const [key, val] of Object.entries(breakdown) as [keyof PureMaxBreakdown, number][]) {
    if (val > score) {
      score = val;
      triggerSensor = key;
    }
  }

  return {
    score,
    tier: getRiskTier(score),
    triggerSensor,
    breakdown,
  };
}
