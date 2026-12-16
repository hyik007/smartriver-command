import React from 'react';
import {
  Activity,
  ChevronDown,
  ChevronUp,
  Flame,
  ShieldCheck,
  Thermometer,
  Waves,
  Wind,
} from 'lucide-react';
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

  return (
    <section
      aria-label="Live River Box readings"
      className="rounded-2xl bg-white border border-slate-200/90 shadow-xs overflow-hidden"
    >
      <button
        type="button"
        aria-expanded={open}
        onClick={onToggle}
        className="w-full px-3.5 py-3 flex items-center justify-between gap-2 text-left cursor-pointer hover:bg-slate-50 transition"
      >
        <div className="min-w-0">
          <div className="flex items-center gap-2">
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
          </div>
          {!open && (
            <div className="mono text-[11px] text-slate-500 mt-0.5 truncate">
              {displayTemp} · Gas {gasPpm} ppm · Risk {riskScore}%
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
        <div className="p-3 pt-0 grid grid-cols-2 gap-2" data-testid="worker-kpi-grid">
          <div className="rounded-xl bg-slate-50 border border-slate-200/80 p-3">
            <div className="flex items-center justify-between text-slate-500 text-[11px] mb-1">
              <span>Temperature</span>
              <Thermometer className="w-3.5 h-3.5 text-amber-500" aria-hidden="true" />
            </div>
            <div className="mono text-base font-bold text-slate-900">{displayTemp}</div>
            <div className="text-[11px] text-slate-500 mt-0.5">
              RH <b className="mono text-slate-700">{Math.round(sensors?.humidity ?? 72)}%</b> ·{' '}
              {mods?.dht11?.state || 'OFF'}
            </div>
          </div>

          <div className="rounded-xl bg-slate-50 border border-slate-200/80 p-3">
            <div className="flex items-center justify-between text-slate-500 text-[11px] mb-1">
              <span>Gas (MQ-2)</span>
              <Flame className="w-3.5 h-3.5 text-orange-500" aria-hidden="true" />
            </div>
            <div className="mono text-base font-bold text-slate-900">
              {gasPpm} <span className="text-xs font-normal">ppm</span>
            </div>
            <div className="text-[11px] text-slate-500 mt-0.5">
              {gasPpm > 1500 ? 'Elevated' : 'Normal'}
            </div>
          </div>

          <div className="rounded-xl bg-slate-50 border border-slate-200/80 p-3">
            <div className="flex items-center justify-between text-slate-500 text-[11px] mb-1">
              <span>Dust Density</span>
              <Wind className="w-3.5 h-3.5 text-sky-500" aria-hidden="true" />
            </div>
            <div className="mono text-base font-bold text-slate-900">
              {Number(sensors?.dust_density ?? 0).toFixed(3)}
            </div>
            <div className="text-[11px] text-slate-500 mt-0.5">mg/m³</div>
          </div>

          <div className="rounded-xl bg-slate-50 border border-slate-200/80 p-3">
            <div className="flex items-center justify-between text-slate-500 text-[11px] mb-1">
              <span>Air Quality</span>
              <Activity className="w-3.5 h-3.5 text-emerald-500" aria-hidden="true" />
            </div>
            <div className="mono text-base font-bold text-slate-900">AQI {hazeData.aqi}</div>
            <div className="text-[11px] text-slate-500 mt-0.5">{hazeData.status}</div>
          </div>

          <div className="rounded-xl bg-slate-50 border border-slate-200/80 p-3">
            <div className="flex items-center justify-between text-slate-500 text-[11px] mb-1">
              <span>Water Surface</span>
              <Waves className="w-3.5 h-3.5 text-teal-600" aria-hidden="true" />
            </div>
            <div className="mono text-base font-bold text-slate-900">
              {tel?.river_color || 'NORMAL'}
            </div>
            <div className="text-[11px] text-slate-500 mt-0.5">
              {tel?.debris_count ?? 0} floating items
            </div>
          </div>

          <div className="rounded-xl bg-slate-50 border border-slate-200/80 p-3">
            <div className="flex items-center justify-between text-slate-500 text-[11px] mb-1">
              <span>Risk Level</span>
              <ShieldCheck
                className={`w-3.5 h-3.5 ${
                  isCritical ? 'text-rose-500' : isElevated ? 'text-amber-500' : 'text-emerald-600'
                }`}
                aria-hidden="true"
              />
            </div>
            <div className="mono text-base font-bold text-slate-900">{riskScore}%</div>
            <div className="text-[11px] text-slate-500 mt-0.5">
              {isCritical ? 'Critical' : isElevated ? 'Elevated' : 'Normal'}
            </div>
          </div>
        </div>
      )}
    </section>
  );
};
