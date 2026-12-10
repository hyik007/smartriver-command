import React from 'react';
import { AlertTriangle, BellRing, VolumeX } from 'lucide-react';
import type { NotificationItem } from '../types';

interface AlarmOverlayProps {
  open: boolean;
  notification: NotificationItem | null;
  gasLevel: number;
  riskScore: number;
  onAcknowledge: () => void;
}

export const AlarmOverlay: React.FC<AlarmOverlayProps> = ({
  open,
  notification,
  gasLevel,
  riskScore,
  onAcknowledge,
}) => {
  if (!open) return null;

  return (
    <div className="fixed inset-0 z-[100] bg-slate-950/85 backdrop-blur-md flex items-center justify-center p-4">
      <div className="w-full max-w-md rounded-3xl bg-slate-900 border-2 border-rose-500 shadow-2xl shadow-rose-500/25 p-6 text-white">
        <div className="flex items-center justify-between mb-4">
          <span className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-rose-500/20 border border-rose-400/40 text-rose-300 text-xs font-extrabold uppercase tracking-wider animate-pulse">
            <BellRing className="w-3.5 h-3.5" />
            Emergency Dispatch Alert
          </span>
          {notification?.task_id && (
            <span className="mono text-xs text-slate-400 font-semibold">
              {notification.task_id}
            </span>
          )}
        </div>

        <div className="flex items-start gap-3 mb-4">
          <div className="w-11 h-11 rounded-2xl bg-rose-500/20 text-rose-400 flex items-center justify-center shrink-0">
            <AlertTriangle className="w-6 h-6" />
          </div>
          <div>
            <h2 className="text-lg font-extrabold leading-snug">
              {notification?.title || 'Immediate Sector Intervention Required'}
            </h2>
            <p className="text-xs text-slate-300 mt-1.5 leading-relaxed">
              {notification?.message ||
                'Critical threshold breach detected at Sungai Tiram NODE-01 monitoring station.'}
            </p>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-3 mb-5">
          <div className="p-3 rounded-2xl bg-slate-800/80 border border-slate-700">
            <div className="text-[11px] font-bold uppercase text-slate-400">
              Gas (MQ-2)
            </div>
            <div className="mono text-lg font-extrabold text-rose-400 mt-0.5">
              {gasLevel} PPM
            </div>
          </div>
          <div className="p-3 rounded-2xl bg-slate-800/80 border border-slate-700">
            <div className="text-[11px] font-bold uppercase text-slate-400">
              Risk Index (ERI)
            </div>
            <div className="mono text-lg font-extrabold text-amber-400 mt-0.5">
              {riskScore}%
            </div>
          </div>
        </div>

        <button
          type="button"
          onClick={onAcknowledge}
          className="w-full py-3.5 px-5 rounded-2xl bg-rose-600 hover:bg-rose-700 text-white font-bold text-sm flex items-center justify-center gap-2 shadow-lg shadow-rose-600/30 transition cursor-pointer"
        >
          <VolumeX className="w-4 h-4" />
          Acknowledge & Silence Alarm
        </button>
      </div>
    </div>
  );
};
