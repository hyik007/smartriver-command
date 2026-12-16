import React from 'react';
import { ChevronRight, Clock, MapPin, ShieldCheck, Star } from 'lucide-react';
import type { RoutineStep } from '../../types';

interface StepTiming {
  status: 'DONE' | 'MISSED_REPORTED' | 'WARNING' | 'DUE_SOON' | 'LOCKED_EARLY';
  label: string;
  sub: string;
}

interface ShiftStatusStripProps {
  isAtBox: boolean;
  stationDistM: number;
  boxRadiusM: number;
  nextRondaStep: RoutineStep | null;
  nextRondaTiming: StepTiming | null;
  wfDoneCnt: number;
  wfTotalCnt: number;
  trustScore: number;
  meritPoints: number;
  onSendReason: () => void;
  onOpenRonda: () => void;
  onOpenAccount: () => void;
}

export const ShiftStatusStrip: React.FC<ShiftStatusStripProps> = ({
  isAtBox,
  stationDistM,
  boxRadiusM,
  nextRondaStep,
  nextRondaTiming,
  wfDoneCnt,
  wfTotalCnt,
  trustScore,
  meritPoints,
  onSendReason,
  onOpenRonda,
  onOpenAccount,
}) => {
  const isMissed = nextRondaTiming?.status === 'MISSED_REPORTED';
  const isWarn = nextRondaTiming?.status === 'WARNING';

  return (
    <section
      aria-label="Shift summary"
      className="rounded-2xl bg-white border border-slate-200/90 shadow-xs divide-y divide-slate-100 overflow-hidden"
    >
      {/* Row 1: Compact Proximity + Trust/Merit */}
      <div
        data-testid="worker-box-status-banner"
        className="px-3.5 py-2.5 flex items-center justify-between gap-2 flex-wrap"
      >
        <div className="flex items-center gap-2 min-w-0">
          <MapPin
            className={`w-4 h-4 shrink-0 ${isAtBox ? 'text-emerald-600' : 'text-amber-600'}`}
            aria-hidden="true"
          />
          <span className="text-xs font-semibold text-slate-900 truncate">
            {isAtBox
              ? `On-site · ${stationDistM}m`
              : `Off-site · ${stationDistM < 90000 ? `${stationDistM}m` : 'GPS'} (${boxRadiusM}m zone)`}
          </span>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          <button
            type="button"
            data-testid="worker-motivation-card"
            onClick={onOpenAccount}
            aria-label={`Trust score ${trustScore} percent, ${meritPoints} merit points`}
            className="inline-flex items-center gap-2 px-2 py-1 rounded-lg bg-slate-100/90 hover:bg-slate-200/70 text-[11px] font-semibold text-slate-700 transition cursor-pointer"
          >
            <span className="inline-flex items-center gap-1 text-teal-800">
              <ShieldCheck className="w-3 h-3" aria-hidden="true" />
              {trustScore}%
            </span>
            <span className="text-slate-300" aria-hidden="true">
              ·
            </span>
            <span className="inline-flex items-center gap-0.5 mono text-amber-800">
              <Star className="w-3 h-3 fill-amber-400 text-amber-500" aria-hidden="true" />
              {meritPoints}
            </span>
          </button>

          {!isAtBox && (
            <button
              type="button"
              data-testid="worker-give-reason-btn"
              onClick={onSendReason}
              className="px-2.5 py-1 rounded-lg bg-amber-600 hover:bg-amber-700 text-white text-[11px] font-semibold cursor-pointer transition"
            >
              Reason
            </button>
          )}
        </div>
      </div>

      {/* Row 2: Compact Next Ronda Checkpoint */}
      <button
        type="button"
        data-testid="worker-ronda-timer-card"
        onClick={onOpenRonda}
        className="w-full px-3.5 py-2.5 text-left flex items-center justify-between gap-2 hover:bg-slate-50 transition cursor-pointer"
      >
        <div className="flex items-center gap-2 min-w-0">
          <Clock
            className={`w-4 h-4 shrink-0 ${
              !nextRondaStep
                ? 'text-emerald-600'
                : isMissed
                  ? 'text-rose-600'
                  : isWarn
                    ? 'text-amber-600'
                    : 'text-slate-500'
            }`}
            aria-hidden="true"
          />
          <div className="min-w-0">
            <div className="text-xs font-semibold text-slate-900 truncate">
              {!nextRondaStep
                ? `All ${wfTotalCnt} daily rondas done`
                : `${nextRondaStep.id} (${nextRondaStep.time}) · ${
                    isMissed ? nextRondaTiming?.sub : nextRondaTiming?.label
                  }`}
            </div>
          </div>
        </div>

        <div className="flex items-center gap-1.5 shrink-0">
          <span className="mono text-[11px] font-semibold text-slate-500">
            {wfDoneCnt}/{wfTotalCnt}
          </span>
          {nextRondaStep && (
            <span
              className={`mono text-[10px] font-bold px-2 py-0.5 rounded-md ${
                isMissed
                  ? 'bg-rose-600 text-white'
                  : isWarn
                    ? 'bg-amber-100 text-amber-900'
                    : 'bg-slate-100 text-slate-700'
              }`}
            >
              {nextRondaTiming?.label}
            </span>
          )}
          <ChevronRight className="w-4 h-4 text-slate-400" aria-hidden="true" />
        </div>
      </button>
    </section>
  );
};
