import React from 'react';
import { AlertTriangle, Navigation, Waves } from 'lucide-react';
import { Button } from 'glisse';
import { SUNGAI_TIRAM_BOX } from '../../lib/riverMap';

interface WorkerHeaderProps {
  userId: string;
  pingMs: number;
  isAtBox: boolean;
  stationDistM: number;
  boxLat?: number;
  boxLon?: number;
  sosSending: boolean;
  sosProgress: number;
  onSosPointerDown: () => void;
  onSosPointerUp: () => void;
  onSosPointerCancel: () => void;
}

export const WorkerHeader: React.FC<WorkerHeaderProps> = ({
  userId,
  pingMs,
  isAtBox,
  stationDistM,
  boxLat = SUNGAI_TIRAM_BOX.lat,
  boxLon = SUNGAI_TIRAM_BOX.lon,
  sosSending,
  sosProgress,
  onSosPointerDown,
  onSosPointerUp,
  onSosPointerCancel,
}) => {
  return (
    <header className="sticky top-0 z-30 bg-white/95 border-b border-slate-200/80 shadow-[0_1px_2px_rgba(15,23,42,0.04)] px-3 sm:px-4 pt-[calc(env(safe-area-inset-top,0px)+0.65rem)] pb-2.5">
      <div className="max-w-xl mx-auto flex items-center justify-between gap-2">
        <div className="flex items-center gap-2.5 min-w-0">
          <div
            className="w-8 h-8 rounded-xl bg-slate-900 text-white flex items-center justify-center shrink-0"
            aria-hidden="true"
          >
            <Waves className="w-4 h-4 text-teal-400" />
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-1.5">
              <span className="text-sm font-bold text-slate-900 leading-tight truncate">
                {userId}
              </span>
              <span className="mono text-[10px] text-slate-500 shrink-0">{pingMs}ms</span>
            </div>
            <div className="flex items-center gap-1.5 text-[11px] text-slate-600">
              <span
                className={`w-1.5 h-1.5 rounded-full shrink-0 ${
                  isAtBox ? 'bg-emerald-500' : 'bg-amber-500'
                }`}
                aria-hidden="true"
              />
              <span className="truncate">
                {isAtBox
                  ? `At Box · ${stationDistM}m`
                  : `${stationDistM < 90000 ? `${stationDistM}m` : 'Away'} from Box`}
              </span>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-1.5 shrink-0">
          <a
            href={`https://www.google.com/maps/dir/?api=1&destination=${boxLat},${boxLon}`}
            target="_blank"
            rel="noopener noreferrer"
            data-testid="worker-navigate-btn"
            aria-label="Open directions to Sensor Box NODE-01"
            className="h-8 px-2.5 sm:px-3 rounded-full bg-slate-100 hover:bg-slate-200/80 border border-slate-200/80 text-slate-800 text-xs font-semibold flex items-center gap-1.5 transition"
          >
            <Navigation className="w-3.5 h-3.5 text-teal-700" />
            <span>Map</span>
          </a>

          <Button
            size="sm"
            variant="filled"
            destructive
            data-testid="worker-sos-btn"
            aria-label="Hold 2 seconds for Emergency SOS"
            disabled={sosSending}
            onPointerDown={onSosPointerDown}
            onPointerUp={onSosPointerUp}
            onPointerCancel={onSosPointerCancel}
            onPointerLeave={onSosPointerCancel}
            onContextMenu={(e) => e.preventDefault()}
            icon={<AlertTriangle className="w-3.5 h-3.5" />}
            title="Hold 2 seconds for Emergency SOS"
          >
            {sosSending ? '...' : sosProgress > 0 ? `${sosProgress}%` : 'SOS'}
          </Button>
        </div>
      </div>
    </header>
  );
};
