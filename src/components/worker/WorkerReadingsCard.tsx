import React from 'react';
import {
  Activity,
  AlertTriangle,
  ChevronDown,
  ChevronUp,
  Flame,
  ShieldCheck,
  Thermometer,
  Waves,
  Wind,
} from 'lucide-react';
import { calculatePureMaxRisk } from '../../lib/riskScore';
import type { HazeResponse, SensorsResponse } from '../../types';

interface WorkerReadingsCardProps {
  open: boolean;
  onToggle: () => void;
  sensorsData: SensorsResponse;
  hazeData: HazeResponse;
  displayTemp: string;
  riskScore: number;
  isCritical: boolean;
  isElevated: boolean;
}

function sensorBadgeClass(score: number): string {
  if (score >= 70) return 'bg-rose-100 text-rose-800 border border-rose-300';
  if (score >= 40) return 'bg-amber-100 text-amber-900 border border-amber-300';
  return 'bg-emerald-50 text-emerald-700 border border-emerald-200';
}

function sensorStatusLabel(score: number): string {
  if (score >= 70) return `CRITICAL · ${score}%`;
  if (score >= 40) return `WARNING · ${score}%`;
  return `SAFE · ${score}%`;
}

export const WorkerReadingsCard: React.FC<WorkerReadingsCardProps> = ({
  open,
  onToggle,
  sensorsData,
  hazeData,
  displayTemp,
  riskScore,
  isCritical,
  isElevated,
}) => {
  const sensors = sensorsData.sensors;
  const tel = sensorsData.telemetry;
  const mods = sensorsData.sensor_health?.modules;
  const espState = sensorsData.sensor_health?.esp32?.state || 'OFF';
  const gasPpm = Math.round(sensors?.gas_level ?? 0);
  const dustVal = Number(sensors?.dust_density ?? 0);
  const tempVal = Number(sensors?.temperature ?? 25);
  const debrisCnt = Number(tel?.debris_count ?? 0);
  const waterColor = String(tel?.river_color || 'NORMAL');

  const pureMax = calculatePureMaxRisk({
    debrisCount: debrisCnt,
    gasPpm,
    dustMgM3: dustVal,
    riverColor: waterColor,
    temperatureC: tempVal,
  });

  const activeWarnings = (
    [
      pureMax.breakdown.gas >= 40 && `Gas ${gasPpm} ppm (${pureMax.breakdown.gas}%)`,
      pureMax.breakdown.dust >= 40 && `Dust ${dustVal.toFixed(2)} mg/m³ (${pureMax.breakdown.dust}%)`,
      pureMax.breakdown.heat >= 40 && `Heat ${tempVal.toFixed(1)}°C (${pureMax.breakdown.heat}%)`,
      pureMax.breakdown.waterColor >= 40 && `Water ${waterColor} (${pureMax.breakdown.waterColor}%)`,
      pureMax.breakdown.trash >= 40 && `Trash ${debrisCnt} items (${pureMax.breakdown.trash}%)`,
    ].filter(Boolean) as string[]
  );

  return (
    <section
      aria-label="Live River Box readings"
      className={`rounded-2xl bg-white border shadow-xs overflow-hidden ${
        isCritical
          ? 'border-rose-300 ring-1 ring-rose-200'
          : isElevated
            ? 'border-amber-300 ring-1 ring-amber-200'
            : 'border-slate-200/90'
      }`}
    >
      <button
        type="button"
        aria-expanded={open}
        onClick={onToggle}
        className="w-full px-3.5 py-3 flex items-center justify-between gap-2 text-left cursor-pointer hover:bg-slate-50 transition"
      >
        <div className="min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="text-xs font-bold text-slate-900">River Box Readings</span>
            <span
              className={`mono text-[10px] font-semibold px-1.5 py-0.5 rounded-md ${
                espState === 'ON'
                  ? 'bg-emerald-50 text-emerald-700'
                  : 'bg-slate-100 text-slate-600'
              }`}
            >
              ESP32 {espState}
            </span>
            {(isCritical || isElevated || activeWarnings.length > 0) && (
              <span
                className={`inline-flex items-center gap-1 mono text-[10px] font-bold px-1.5 py-0.5 rounded-md ${
                  isCritical
                    ? 'bg-rose-100 text-rose-800 border border-rose-300'
                    : 'bg-amber-100 text-amber-900 border border-amber-300'
                }`}
              >
                <AlertTriangle className="w-3 h-3" aria-hidden="true" />
                {isCritical ? 'SENSOR CRITICAL' : 'SENSOR WARNING'}
              </span>
            )}
          </div>
          {!open && (
            <div className="mono text-[11px] text-slate-500 mt-0.5 truncate">
              {displayTemp} · Gas {gasPpm} ppm · Dust {dustVal.toFixed(2)} · Risk {riskScore}%
            </div>
          )}
        </div>
        {open ? (
          <ChevronUp className="w-4 h-4 text-slate-400 shrink-0" aria-hidden="true" />
        ) : (
          <ChevronDown className="w-4 h-4 text-slate-400 shrink-0" aria-hidden="true" />
        )}
      </button>

      {open && (
        <div className="p-3 pt-0 space-y-2">
          {activeWarnings.length > 0 && (
            <div
              data-testid="readings-sensor-warning"
              className={`px-3 py-2 rounded-xl border text-[11px] font-semibold flex items-start gap-2 ${
                isCritical
                  ? 'bg-rose-50 border-rose-200 text-rose-900'
                  : 'bg-amber-50 border-amber-200 text-amber-900'
              }`}
            >
              <AlertTriangle className="w-3.5 h-3.5 shrink-0 mt-0.5" aria-hidden="true" />
              <span>
                Active Sensor Warnings: {activeWarnings.join(' · ')}
              </span>
            </div>
          )}

          <div className="grid grid-cols-2 gap-2" data-testid="worker-kpi-grid">
            <div
              className={`rounded-xl border p-3 ${
                pureMax.breakdown.heat >= 70
                  ? 'bg-rose-50/70 border-rose-300'
                  : pureMax.breakdown.heat >= 40
                    ? 'bg-amber-50/70 border-amber-300'
                    : 'bg-slate-50 border-slate-200/80'
              }`}
            >
              <div className="flex items-center justify-between text-slate-500 text-[11px] mb-1">
                <span>Temperature</span>
                <Thermometer className="w-3.5 h-3.5 text-amber-500" aria-hidden="true" />
              </div>
              <div className="mono text-base font-bold text-slate-900">{displayTemp}</div>
              <div className="flex items-center justify-between gap-1 mt-1">
                <span className="text-[10px] text-slate-500">
                  RH <b className="mono text-slate-700">{Math.round(sensors?.humidity ?? 72)}%</b> ·{' '}
                  {mods?.dht11?.state || 'OFF'}
                </span>
                <span className={`mono text-[9px] font-bold px-1.5 py-0.5 rounded ${sensorBadgeClass(pureMax.breakdown.heat)}`}>
                  {pureMax.breakdown.heat}%
                </span>
              </div>
            </div>

            <div
              className={`rounded-xl border p-3 ${
                pureMax.breakdown.gas >= 70
                  ? 'bg-rose-50/70 border-rose-300'
                  : pureMax.breakdown.gas >= 40
                    ? 'bg-amber-50/70 border-amber-300'
                    : 'bg-slate-50 border-slate-200/80'
              }`}
            >
              <div className="flex items-center justify-between text-slate-500 text-[11px] mb-1">
                <span>Gas (MQ-2)</span>
                <Flame className="w-3.5 h-3.5 text-orange-500" aria-hidden="true" />
              </div>
              <div className="mono text-base font-bold text-slate-900">
                {gasPpm} <span className="text-xs font-normal">ppm</span>
              </div>
              <div className="mt-1">
                <span className={`mono text-[9px] font-bold px-1.5 py-0.5 rounded ${sensorBadgeClass(pureMax.breakdown.gas)}`}>
                  {sensorStatusLabel(pureMax.breakdown.gas)}
                </span>
              </div>
            </div>

            <div
              className={`rounded-xl border p-3 ${
                pureMax.breakdown.dust >= 70
                  ? 'bg-rose-50/70 border-rose-300'
                  : pureMax.breakdown.dust >= 40
                    ? 'bg-amber-50/70 border-amber-300'
                    : 'bg-slate-50 border-slate-200/80'
              }`}
            >
              <div className="flex items-center justify-between text-slate-500 text-[11px] mb-1">
                <span>Dust Density</span>
                <Wind className="w-3.5 h-3.5 text-sky-500" aria-hidden="true" />
              </div>
              <div className="mono text-base font-bold text-slate-900">
                {dustVal.toFixed(3)} <span className="text-[10px] font-normal">mg/m³</span>
              </div>
              <div className="mt-1">
                <span className={`mono text-[9px] font-bold px-1.5 py-0.5 rounded ${sensorBadgeClass(pureMax.breakdown.dust)}`}>
                  {sensorStatusLabel(pureMax.breakdown.dust)}
                </span>
              </div>
            </div>

            <div className="rounded-xl bg-slate-50 border border-slate-200/80 p-3">
              <div className="flex items-center justify-between text-slate-500 text-[11px] mb-1">
                <span>Air Quality</span>
                <Activity className="w-3.5 h-3.5 text-emerald-500" aria-hidden="true" />
              </div>
              <div className="mono text-base font-bold text-slate-900">AQI {hazeData.aqi}</div>
              <div className="text-[11px] text-slate-500 mt-0.5">{hazeData.status}</div>
            </div>

            <div
              className={`rounded-xl border p-3 ${
                Math.max(pureMax.breakdown.waterColor, pureMax.breakdown.trash) >= 70
                  ? 'bg-rose-50/70 border-rose-300'
                  : Math.max(pureMax.breakdown.waterColor, pureMax.breakdown.trash) >= 40
                    ? 'bg-amber-50/70 border-amber-300'
                    : 'bg-slate-50 border-slate-200/80'
              }`}
            >
              <div className="flex items-center justify-between text-slate-500 text-[11px] mb-1">
                <span>Water &amp; AI Trash</span>
                <Waves className="w-3.5 h-3.5 text-teal-600" aria-hidden="true" />
              </div>
              <div className="mono text-sm font-bold text-slate-900 truncate">{waterColor}</div>
              <div className="flex items-center justify-between gap-1 mt-1">
                <span className="text-[10px] text-slate-600">{debrisCnt} floating items</span>
                <span
                  className={`mono text-[9px] font-bold px-1.5 py-0.5 rounded ${sensorBadgeClass(
                    Math.max(pureMax.breakdown.waterColor, pureMax.breakdown.trash)
                  )}`}
                >
                  {Math.max(pureMax.breakdown.waterColor, pureMax.breakdown.trash)}%
                </span>
              </div>
            </div>

            <div
              className={`rounded-xl border p-3 ${
                isCritical
                  ? 'bg-rose-50/80 border-rose-300'
                  : isElevated
                    ? 'bg-amber-50/80 border-amber-300'
                    : 'bg-slate-50 border-slate-200/80'
              }`}
            >
              <div className="flex items-center justify-between text-slate-500 text-[11px] mb-1">
                <span>Pure MAX Risk</span>
                <ShieldCheck
                  className={`w-3.5 h-3.5 ${
                    isCritical ? 'text-rose-500' : isElevated ? 'text-amber-500' : 'text-emerald-600'
                  }`}
                  aria-hidden="true"
                />
              </div>
              <div className="mono text-base font-bold text-slate-900">{riskScore}%</div>
              <div className="mt-1">
                <span className={`mono text-[9px] font-bold px-1.5 py-0.5 rounded ${sensorBadgeClass(riskScore)}`}>
                  {isCritical ? 'CRITICAL' : isElevated ? 'ELEVATED' : 'SAFE'}
                </span>
              </div>
            </div>
          </div>
        </div>
      )}
    </section>
  );
};
