import React from 'react';
import { CheckCircle2, Maximize2 } from 'lucide-react';
import { cleanText } from '../../lib/api';
import type { MissionTask } from '../../types';
import { getTaskMedia } from './workerUtils';

interface WorkerCompletedCardProps {
  task: MissionTask;
  onInspect: (task: MissionTask) => void;
}

export const WorkerCompletedCard: React.FC<WorkerCompletedCardProps> = ({ task, onInspect }) => {
  const { proofImgs, cctvImg } = getTaskMedia(task);
  const isVerified = task.status === 'VERIFIED';

  return (
    <article
      data-testid={`completed-task-card-${task.task_id}`}
      className="rounded-2xl bg-white border border-slate-200/90 shadow-xs overflow-hidden hover:border-slate-300 transition"
    >
      <button
        type="button"
        data-testid={`inspect-completed-btn-${task.task_id}`}
        onClick={() => onInspect(task)}
        className="w-full p-3.5 text-left space-y-2.5 cursor-pointer focus-visible:outline-2 focus-visible:outline-teal-600"
      >
        {/* Top Row: Status + ID + Timestamp + Inspect Icon */}
        <div className="flex items-center justify-between gap-2 text-[11px]">
          <div className="flex items-center gap-1.5 min-w-0">
            <CheckCircle2
              className={`w-3.5 h-3.5 shrink-0 ${isVerified ? 'text-teal-600' : 'text-emerald-600'}`}
              aria-hidden="true"
            />
            <span className={`font-semibold ${isVerified ? 'text-teal-800' : 'text-emerald-800'}`}>
              {isVerified ? 'Verified' : 'Completed'}
            </span>
            <span className="text-slate-300" aria-hidden="true">
              ·
            </span>
            <span className="mono text-slate-600 truncate">{task.task_id}</span>
          </div>
          <div className="flex items-center gap-1.5 shrink-0 text-slate-500">
            <span className="mono">{(task.completed_at || task.updated_at || '').slice(5, 16)}</span>
            <Maximize2 className="w-3.5 h-3.5 text-teal-700" aria-hidden="true" />
          </div>
        </div>

        {/* Title Leads */}
        <h3 className="text-sm font-bold text-slate-900 leading-snug">{cleanText(task.title)}</h3>

        {/* Inline Metadata (no rainbow badge clutter) */}
        {(task.root_cause || (task.parts_used && task.parts_used !== 'None')) && (
          <div className="flex items-center gap-2 flex-wrap text-[11px] text-slate-600">
            {task.root_cause && (
              <span>
                Cause: <strong className="font-semibold text-slate-800">{task.root_cause}</strong>
              </span>
            )}
            {task.parts_used && task.parts_used !== 'None' && (
              <span>
                Part: <strong className="mono font-semibold text-teal-800">{task.parts_used}</strong>
              </span>
            )}
          </div>
        )}

        {task.worker_note && (
          <p className="text-xs text-slate-600 line-clamp-2 leading-relaxed">
            {cleanText(task.worker_note)}
          </p>
        )}

        {/* Evidence Thumbnail Strip */}
        {(cctvImg || proofImgs.length > 0) && (
          <div className="grid grid-cols-3 gap-2 pt-0.5">
            {cctvImg && (
              <div className="relative rounded-lg overflow-hidden border border-rose-200 bg-slate-950">
                <img
                  src={`/static/evidence/${cctvImg}`}
                  alt="CCTV trigger evidence"
                  className="w-full h-18 object-cover opacity-90"
                  loading="lazy"
                />
                <span className="absolute bottom-1 left-1 px-1.5 py-0.5 rounded bg-rose-600/90 text-white text-[9px] font-bold">
                  CCTV
                </span>
              </div>
            )}
            {proofImgs.slice(0, cctvImg ? 2 : 3).map((fn, idx) => (
              <div
                key={`${fn}-${idx}`}
                className="relative rounded-lg overflow-hidden border border-slate-200 bg-slate-100"
              >
                <img
                  src={`/static/evidence/${fn}`}
                  alt={`Field proof ${idx + 1}`}
                  className="w-full h-18 object-cover"
                  loading="lazy"
                />
                <span className="absolute bottom-1 left-1 px-1.5 py-0.5 rounded bg-emerald-700/90 text-white text-[9px] font-bold">
                  Proof {idx + 1}
                </span>
              </div>
            ))}
          </div>
        )}
      </button>
    </article>
  );
};
