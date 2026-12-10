import React from 'react';
import {
  AlertTriangle,
  BellRing,
  CheckCircle2,
  Clock,
  Info,
  X,
} from 'lucide-react';
import type { PhoneBannerNotice } from '../lib/notifications';

interface NotificationBannerProps {
  notice: PhoneBannerNotice | null;
  onDismiss: () => void;
}

export const NotificationBanner: React.FC<NotificationBannerProps> = ({
  notice,
  onDismiss,
}) => {
  if (!notice) return null;

  const toneConfig = {
    critical: {
      accent: 'bg-rose-600',
      badge: 'bg-rose-50 text-rose-700 border-rose-200',
      iconColor: 'text-rose-600',
      icon: AlertTriangle,
      defaultTag: 'Urgent',
    },
    patrol: {
      accent: 'bg-amber-500',
      badge: 'bg-amber-50 text-amber-800 border-amber-200',
      iconColor: 'text-amber-600',
      icon: Clock,
      defaultTag: 'Ronda Due',
    },
    warning: {
      accent: 'bg-amber-500',
      badge: 'bg-amber-50 text-amber-800 border-amber-200',
      iconColor: 'text-amber-600',
      icon: BellRing,
      defaultTag: 'Reminder',
    },
    success: {
      accent: 'bg-emerald-600',
      badge: 'bg-emerald-50 text-emerald-700 border-emerald-200',
      iconColor: 'text-emerald-600',
      icon: CheckCircle2,
      defaultTag: 'Verified',
    },
    info: {
      accent: 'bg-teal-600',
      badge: 'bg-teal-50 text-teal-700 border-teal-200',
      iconColor: 'text-teal-600',
      icon: Info,
      defaultTag: 'SmartRiver',
    },
  }[notice.tone];

  const ToneIcon = toneConfig.icon;

  return (
    <div
      data-testid="phone-notification-banner"
      className="fixed top-[max(0.75rem,env(safe-area-inset-top))] inset-x-3 sm:left-auto sm:right-4 sm:w-[380px] z-[170] animate-sr-banner-in pointer-events-auto"
    >
      <div className="relative overflow-hidden rounded-2xl bg-white/95 text-slate-900 backdrop-blur-xl border border-slate-200 shadow-xl shadow-slate-900/10 p-3.5 flex items-start gap-3">
        <span className={`absolute left-0 inset-y-0 w-1 ${toneConfig.accent}`} />

        <div className="w-9 h-9 rounded-xl bg-slate-100 flex items-center justify-center shrink-0 ml-1">
          <ToneIcon className={`w-4 h-4 ${toneConfig.iconColor}`} />
        </div>

        <div className="min-w-0 flex-1">
          <div className="flex items-center justify-between gap-2">
            <span
              className={`text-[10px] font-semibold px-2 py-0.5 rounded-md border ${toneConfig.badge}`}
            >
              {notice.tag || toneConfig.defaultTag}
            </span>
            <span className="mono text-[10px] text-slate-500 shrink-0">
              {notice.timeLabel}
            </span>
          </div>
          <div className="text-xs font-bold text-slate-900 mt-1 leading-snug">
            {notice.title}
          </div>
          {notice.message && (
            <div className="text-xs text-slate-600 mt-0.5 leading-snug">
              {notice.message}
            </div>
          )}
          {notice.actionLabel && notice.onAction && (
            <button
              type="button"
              onClick={() => {
                notice.onAction?.();
                onDismiss();
              }}
              className="mt-2 px-3 py-1 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold cursor-pointer"
            >
              {notice.actionLabel}
            </button>
          )}
        </div>

        <button
          type="button"
          onClick={onDismiss}
          className="p-1 rounded-lg hover:bg-slate-100 text-slate-400 hover:text-slate-700 cursor-pointer shrink-0"
          aria-label="Dismiss notification"
        >
          <X className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
};
