import React, { useEffect, useState } from 'react';
import {
  Camera,
  CheckCircle2,
  Lock,
  MapPin,
  Trash2,
  Upload,
  Warehouse,
  Wrench,
  X,
} from 'lucide-react';
import { BoxLockModal } from './BoxLockModal';
import {
  api,
  calcDistanceMeters,
  cleanText,
  compressImageToBase64,
  isAdminRole,
  resolveItemImg,
} from '../lib/api';
import { SUNGAI_TIRAM_BOX } from '../lib/riverMap';
import type {
  BoxLockConfig,
  InventoryItem,
  MissionTask,
  NormalizedGalleryEntry,
  RbacUser,
  RoutineStep,
  WorkerToolbox,
} from '../types';

/* 1. Photo Evidence Lightbox Modal */
export const EvidenceLightboxModal: React.FC<{
  entry: NormalizedGalleryEntry | null;
  onClose: () => void;
}> = ({ entry, onClose }) => {
  if (!entry) return null;
  return (
    <div
      className="fixed inset-0 z-[70] bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4"
      onClick={onClose}
    >
      <div
        className="w-full max-w-4xl rounded-2xl overflow-hidden bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl grid grid-cols-1 md:grid-cols-12 max-h-[90vh]"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="md:col-span-7 bg-slate-950 flex items-center justify-center p-4 min-h-[260px]">
          {entry.imageUrl ? (
            <img
              src={entry.imageUrl}
              alt={entry.title}
              className="max-h-[75vh] w-full object-contain rounded-lg"
            />
          ) : (
            <div className="text-slate-400 text-sm">No image available</div>
          )}
        </div>
        <div className="md:col-span-5 p-6 flex flex-col justify-between overflow-y-auto">
          <div>
            <div className="flex items-start justify-between gap-2 mb-4">
              <div>
                <span className="mono text-[11px] font-semibold px-2 py-0.5 rounded-md bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300">
                  {entry.deviceId}
                </span>
                <h3 className="text-base font-bold text-slate-900 dark:text-white mt-2">
                  {entry.title}
                </h3>
                <p className="mono text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                  {entry.dateLabel} {entry.timeLabel}
                </p>
              </div>
              <button
                type="button"
                onClick={onClose}
                className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-500 cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <pre className="whitespace-pre-wrap font-sans text-xs leading-relaxed text-slate-700 dark:text-slate-300 bg-slate-50 dark:bg-slate-800/70 p-4 rounded-xl border border-slate-200 dark:border-slate-700">
              {entry.report}
            </pre>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="mt-5 w-full py-2.5 rounded-xl bg-slate-900 dark:bg-slate-800 text-white text-xs font-semibold cursor-pointer"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
};

/* 2. Big Task & Completed History Inspector Modal */
export const DossierDetailModal: React.FC<{
  task: MissionTask | null;
  onClose: () => void;
  onAttachTaskCctv?: (taskId: string) => Promise<void>;
}> = ({ task, onClose, onAttachTaskCctv }) => {
  const [zoomImgUrl, setZoomImgUrl] = useState<string | null>(null);
  const [selectedProofIdx, setSelectedProofIdx] = useState(0);
  const [capturingCctv, setCapturingCctv] = useState(false);

  useEffect(() => {
    setZoomImgUrl(null);
    setSelectedProofIdx(0);
    setCapturingCctv(false);
  }, [task?.task_id]);

  if (!task) return null;

  const proofImgs =
    task.completion_proof_imgs && task.completion_proof_imgs.length > 0
      ? task.completion_proof_imgs
      : task.completion_proof_img
        ? [task.completion_proof_img]
        : [];

  const cctvImg =
    task.trigger_cctv_img ||
    (task.evidence_img && !proofImgs.includes(task.evidence_img) ? task.evidence_img : '');

  const activeProof = proofImgs[Math.min(selectedProofIdx, Math.max(0, proofImgs.length - 1))] || '';
  const trigTel = task.telemetry_snapshot;
  const closeTel = task.closure_telemetry;
  const isCompleted = task.status === 'COMPLETED' || task.status === 'VERIFIED';
  const durSec = task.resolution_duration_sec;
  const durLabel =
    typeof durSec === 'number' && durSec > 0
      ? durSec >= 3600
        ? `${Math.floor(durSec / 3600)}h ${Math.floor((durSec % 3600) / 60)}m`
        : durSec >= 60
          ? `${Math.floor(durSec / 60)}m ${durSec % 60}s`
          : `${durSec}s`
      : null;

  return (
    <div
      className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-2.5 sm:p-5"
      onClick={onClose}
    >
      <div
        data-testid="big-task-inspector-modal"
        className="w-full max-w-4xl max-h-[92vh] overflow-y-auto rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl p-4 sm:p-6"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Top Header */}
        <div className="flex items-start justify-between gap-3 pb-4 border-b border-slate-200 dark:border-slate-800">
          <div className="min-w-0">
            <div className="flex items-center gap-2 flex-wrap">
              <span className="mono text-sm font-bold text-teal-700 dark:text-teal-400">
                {task.task_id}
              </span>
              <span
                className={`px-2 py-0.5 rounded-md text-[11px] font-semibold border ${
                  isCompleted
                    ? 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/60 dark:text-emerald-300 dark:border-emerald-800'
                    : 'bg-sky-50 text-sky-700 border-sky-200 dark:bg-sky-950/60 dark:text-sky-300 dark:border-sky-800'
                }`}
              >
                {task.status}
              </span>
              <span className="px-2 py-0.5 rounded-md text-[11px] font-semibold bg-rose-50 dark:bg-rose-950/60 text-rose-700 dark:text-rose-300 border border-rose-200 dark:border-rose-800">
                {task.priority || 'HIGH'}
              </span>
              {durLabel && (
                <span className="mono px-2 py-0.5 rounded-md text-[11px] font-medium bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300">
                  Resolved in {durLabel}
                </span>
              )}
            </div>
            <h3 className="text-base sm:text-lg font-bold text-slate-900 dark:text-white mt-1.5">
              {cleanText(task.title)}
            </h3>
            <div className="flex items-center gap-x-3 gap-y-1 flex-wrap text-xs text-slate-500 dark:text-slate-400 mt-1">
              <span>{cleanText(task.location || 'NODE-01 · Sungai Tiram Box')}</span>
              <span>
                Operator: <b className="mono text-slate-800 dark:text-slate-200">{task.assigned_to}</b>
              </span>
              {task.created_at && <span className="mono">Created: {task.created_at}</span>}
              {task.completed_at && (
                <span className="mono text-emerald-700 dark:text-emerald-400 font-medium">
                  Completed: {task.completed_at}
                </span>
              )}
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-2 rounded-xl hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-500 cursor-pointer shrink-0"
            aria-label="Close inspector"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="space-y-4 mt-4">
          {/* Problem Statement */}
          <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700">
            <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400 mb-1">
              Detected Problem &amp; Trigger Summary
            </div>
            <p className="text-xs sm:text-sm text-slate-800 dark:text-slate-200 leading-relaxed">
              {cleanText(task.problem)}
            </p>
            {task.ai_details && (
              <p className="text-xs text-slate-600 dark:text-slate-400 mt-1 leading-relaxed">
                {cleanText(task.ai_details)}
              </p>
            )}
          </div>

          {/* Big Side-by-Side Visual Evidence: CCTV Problem Snapshot vs Worker Completion Proof */}
          <div className={`grid gap-4 ${proofImgs.length > 0 ? 'grid-cols-1 md:grid-cols-2' : 'grid-cols-1'}`}>
            <div
              data-testid="dossier-cctv-evidence-card"
              className="rounded-xl border border-rose-200 dark:border-rose-900/60 bg-rose-50/30 dark:bg-rose-950/20 overflow-hidden"
            >
              <div className="px-3.5 py-2.5 bg-rose-50 dark:bg-rose-950/50 border-b border-rose-200/70 dark:border-rose-900/60 flex items-center justify-between gap-2 flex-wrap">
                <span className="text-xs font-bold text-rose-800 dark:text-rose-300 flex items-center gap-1.5">
                  <Camera className="w-3.5 h-3.5 shrink-0" />
                  CCTV Evidence (Problem View)
                </span>
                <div className="flex items-center gap-2 flex-wrap">
                  {onAttachTaskCctv && (
                    <button
                      type="button"
                      data-testid="dossier-capture-cctv-btn"
                      disabled={capturingCctv}
                      onClick={async () => {
                        setCapturingCctv(true);
                        try {
                          await onAttachTaskCctv(task.task_id);
                        } finally {
                          setCapturingCctv(false);
                        }
                      }}
                      className="min-h-[30px] px-2.5 py-1 rounded-lg bg-rose-600 hover:bg-rose-700 disabled:opacity-50 text-white text-[11px] font-semibold cursor-pointer whitespace-nowrap"
                    >
                      {capturingCctv
                        ? 'Capturing...'
                        : cctvImg
                          ? 'Refresh CCTV'
                          : 'Capture Live CCTV'}
                    </button>
                  )}
                  {cctvImg && (
                    <button
                      type="button"
                      onClick={() => setZoomImgUrl(`/static/evidence/${cctvImg}`)}
                      className="min-h-[30px] px-2 py-1 rounded-lg bg-white/80 dark:bg-slate-900/80 text-[11px] font-semibold text-rose-700 dark:text-rose-300 border border-rose-200 dark:border-rose-800 cursor-pointer whitespace-nowrap"
                    >
                      Fullscreen
                    </button>
                  )}
                </div>
              </div>
              {cctvImg ? (
                <div className="p-2.5 bg-slate-950">
                  <img
                    src={`/static/evidence/${cctvImg}`}
                    alt="CCTV Problem Evidence"
                    onClick={() => setZoomImgUrl(`/static/evidence/${cctvImg}`)}
                    className="w-full h-56 sm:h-64 object-contain rounded-lg cursor-zoom-in mx-auto"
                  />
                </div>
              ) : (
                <div className="p-6 bg-slate-950/90 text-center space-y-2">
                  <Camera className="w-6 h-6 text-slate-400 mx-auto" />
                  <p className="text-xs text-slate-300">
                    No CCTV snapshot linked to this task yet.
                  </p>
                  {onAttachTaskCctv && (
                    <button
                      type="button"
                      disabled={capturingCctv}
                      onClick={async () => {
                        setCapturingCctv(true);
                        try {
                          await onAttachTaskCctv(task.task_id);
                        } finally {
                          setCapturingCctv(false);
                        }
                      }}
                      className="min-h-[34px] px-3 py-1.5 rounded-lg bg-teal-600 hover:bg-teal-700 text-white text-xs font-semibold cursor-pointer"
                    >
                      {capturingCctv ? 'Capturing...' : 'Capture Live CCTV Now'}
                    </button>
                  )}
                </div>
              )}
              {trigTel && (
                <div className="px-3 py-2 flex items-center gap-2 flex-wrap text-[11px] mono text-slate-700 dark:text-slate-300 bg-white dark:bg-slate-900 border-t border-slate-200/70 dark:border-slate-800">
                  {trigTel.risk_score !== undefined && (
                    <span className={`font-bold px-1.5 py-0.5 rounded ${
                      trigTel.risk_score >= 70
                        ? 'bg-rose-100 text-rose-800'
                        : trigTel.risk_score >= 40
                          ? 'bg-amber-100 text-amber-900'
                          : 'bg-emerald-50 text-emerald-700'
                    }`}>
                      Pure MAX {trigTel.risk_score}%
                    </span>
                  )}
                  {trigTel.gas_ppm !== undefined && <span>· Gas {trigTel.gas_ppm} ppm</span>}
                  {trigTel.dust_mgm3 !== undefined && <span>· Dust {Number(trigTel.dust_mgm3).toFixed(2)} mg/m³</span>}
                  {trigTel.temperature !== undefined && <span>· Temp {Number(trigTel.temperature).toFixed(1)}°C</span>}
                  {trigTel.water_color && <span>· Water {trigTel.water_color}</span>}
                  {trigTel.debris_count !== undefined && <span>· Trash {trigTel.debris_count}</span>}
                </div>
              )}
            </div>

            {proofImgs.length > 0 && (
              <div className="rounded-xl border border-emerald-200 dark:border-emerald-900/60 bg-emerald-50/30 dark:bg-emerald-950/20 overflow-hidden">
                <div className="px-3.5 py-2.5 bg-emerald-50 dark:bg-emerald-950/50 border-b border-emerald-200/70 dark:border-emerald-900/60 flex items-center justify-between gap-2 flex-wrap">
                  <span className="text-xs font-bold text-emerald-800 dark:text-emerald-300 flex items-center gap-1.5">
                    <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />
                    Worker Submission Proof ({proofImgs.length})
                  </span>
                  <button
                    type="button"
                    onClick={() => setZoomImgUrl(`/static/evidence/${activeProof}`)}
                    className="min-h-[30px] px-2 py-1 rounded-lg bg-white/80 dark:bg-slate-900/80 text-[11px] font-semibold text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800 cursor-pointer whitespace-nowrap"
                  >
                    Fullscreen
                  </button>
                </div>
                <div className="p-2.5 bg-slate-950">
                  <img
                    src={`/static/evidence/${activeProof}`}
                    alt={`Submission Proof ${selectedProofIdx + 1}`}
                    onClick={() => setZoomImgUrl(`/static/evidence/${activeProof}`)}
                    className="w-full h-56 sm:h-64 object-contain rounded-lg cursor-zoom-in mx-auto"
                  />
                </div>
                {proofImgs.length > 1 && (
                  <div className="px-2.5 py-2 bg-white dark:bg-slate-900 border-t border-slate-200/70 dark:border-slate-800 flex items-center gap-1.5 overflow-x-auto">
                    {proofImgs.map((fn, idx) => (
                      <button
                        key={`${fn}-${idx}`}
                        type="button"
                        onClick={() => setSelectedProofIdx(idx)}
                        className={`w-12 h-12 rounded-lg overflow-hidden border-2 shrink-0 cursor-pointer ${
                          idx === selectedProofIdx
                            ? 'border-emerald-600'
                            : 'border-slate-200 dark:border-slate-700 opacity-70 hover:opacity-100'
                        }`}
                      >
                        <img
                          src={`/static/evidence/${fn}`}
                          alt={`Thumb ${idx + 1}`}
                          className="w-full h-full object-cover"
                        />
                      </button>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Before -> After Telemetry Comparison (Intelligent Closure Audit) */}
          {(trigTel || closeTel) && (
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 text-xs">
              <div>
                <div className="text-[11px] text-slate-500">Gas (Before → After)</div>
                <div className="mono font-bold text-slate-900 dark:text-white mt-0.5">
                  {trigTel?.gas_ppm ?? '—'} → {closeTel?.gas_ppm ?? '—'} ppm
                </div>
              </div>
              <div>
                <div className="text-[11px] text-slate-500">Risk Index</div>
                <div className="mono font-bold text-slate-900 dark:text-white mt-0.5">
                  {trigTel?.risk_score ?? '—'}% → {closeTel?.risk_score ?? '—'}%
                </div>
              </div>
              <div>
                <div className="text-[11px] text-slate-500">Box Proximity</div>
                <div className="mono font-bold text-slate-900 dark:text-white mt-0.5">
                  {typeof task.completed_distance_m === 'number'
                    ? `${Math.round(task.completed_distance_m)}m from Box`
                    : typeof task.proof_distance_m === 'number'
                      ? `${Math.round(task.proof_distance_m)}m from Box`
                      : 'GPS Logged'}
                </div>
              </div>
              <div>
                <div className="text-[11px] text-slate-500">Photo Integrity</div>
                <div className="mono font-bold text-emerald-700 dark:text-emerald-400 mt-0.5">
                  {task.proof_hash ? `SHA256:${task.proof_hash.slice(0, 8)}` : proofImgs.length > 0 ? 'Watermarked' : 'Pending'}
                </div>
              </div>
            </div>
          )}

          {task.offsite_reason && (
            <div className="p-3.5 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 text-xs">
              <div className="font-semibold text-amber-800 dark:text-amber-300">
                Off-Site Explanation ({task.offsite_distance_m ?? '?'}m from Box)
              </div>
              <div className="text-slate-900 dark:text-white mt-0.5">
                {cleanText(task.offsite_reason)}
              </div>
            </div>
          )}

          {/* Resolution Details */}
          {(task.root_cause || task.parts_used || task.worker_note) && (
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 text-xs">
              <div>
                <div className="text-[11px] text-slate-500 dark:text-slate-400">Root Cause</div>
                <div className="font-semibold text-slate-900 dark:text-white mt-0.5">
                  {task.root_cause || '—'}
                </div>
              </div>
              <div>
                <div className="text-[11px] text-slate-500 dark:text-slate-400">Part Used</div>
                <div className="font-semibold mono text-slate-900 dark:text-white mt-0.5">
                  {task.parts_used || 'None'}
                  {task.parts_source && task.parts_used && task.parts_used !== 'None' && (
                    <span className="ml-1.5 px-1.5 py-0.5 rounded bg-sky-50 text-sky-700 text-[10px]">
                      {task.parts_source}
                    </span>
                  )}
                </div>
              </div>
              <div>
                <div className="text-[11px] text-slate-500 dark:text-slate-400">Field Resolution Note</div>
                <div className="font-semibold text-slate-900 dark:text-white mt-0.5">
                  {task.worker_note || '—'}
                </div>
              </div>
            </div>
          )}

          {/* SOP Audit Trail */}
          {task.sop_steps && task.sop_steps.length > 0 && (
            <div>
              <div className="text-xs font-semibold text-slate-700 dark:text-slate-300 mb-2">
                Verification Checklist Trail ({task.sop_steps.filter((s) => s.done).length}/{task.sop_steps.length})
              </div>
              <div className="space-y-1.5">
                {task.sop_steps.map((s, idx) => (
                  <div
                    key={idx}
                    className={`flex items-start gap-2.5 p-2.5 rounded-lg border text-xs ${
                      s.done
                        ? 'bg-emerald-50/70 dark:bg-emerald-950/30 border-emerald-200 dark:border-emerald-800 text-emerald-900 dark:text-emerald-200'
                        : 'bg-slate-50 dark:bg-slate-800/50 border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-300'
                    }`}
                  >
                    <CheckCircle2
                      className={`w-4 h-4 shrink-0 mt-0.5 ${
                        s.done ? 'text-emerald-600' : 'text-slate-400'
                      }`}
                    />
                    <div className="flex-1">
                      <span className="font-medium">{cleanText(s.text)}</span>
                      {s.done_at && (
                        <span className="mono text-[10px] ml-2 opacity-75">({s.done_at})</span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Fullscreen Zoom Overlay */}
        {zoomImgUrl && (
          <div
            className="fixed inset-0 z-[60] bg-slate-950/95 flex items-center justify-center p-4"
            onClick={() => setZoomImgUrl(null)}
          >
            <button
              type="button"
              onClick={() => setZoomImgUrl(null)}
              className="absolute top-4 right-4 p-2.5 rounded-full bg-white/15 hover:bg-white/25 text-white cursor-pointer"
              aria-label="Close fullscreen photo"
            >
              <X className="w-5 h-5" />
            </button>
            <img
              src={zoomImgUrl}
              alt="Fullscreen Evidence"
              className="max-w-full max-h-[90vh] object-contain rounded-xl shadow-2xl"
              onClick={(e) => e.stopPropagation()}
            />
          </div>
        )}
      </div>
    </div>
  );
};

/* 3. Assign Task Modal */
export const DispatchModal: React.FC<{
  open: boolean;
  workers: RbacUser[];
  onClose: () => void;
  onSubmitted: () => void;
  showToast: (msg: string) => void;
}> = ({ open, workers, onClose, onSubmitted, showToast }) => {
  const [title, setTitle] = useState('Inspect Gas & Water Reading at River Box');
  const [problem, setProblem] = useState('Check sensor box readings and clear debris around intake.');
  const [assignedTo, setAssignedTo] = useState('AUTO_HAZMAT');
  const [priority, setPriority] = useState('HIGH');
  const [hazmat, setHazmat] = useState(true);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (assignedTo !== 'AUTO_HAZMAT' && workers.length > 0 && !workers.some((w) => w.id === assignedTo)) {
      setAssignedTo('AUTO_HAZMAT');
    }
  }, [workers, assignedTo]);

  if (!open) return null;

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    try {
      await api.postRbac({
        action: 'create_task',
        title,
        problem,
        assigned_to: assignedTo,
        priority,
        hazmat_required: hazmat,
      });
      showToast(`Task assigned to ${assignedTo}`);
      onSubmitted();
      onClose();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to create task');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 bg-slate-950/75 backdrop-blur-sm flex items-center justify-center p-4"
      onClick={onClose}
    >
      <div
        className="w-full max-w-lg rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl p-6"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-base font-bold text-slate-900 dark:text-white">Assign Field Task</h3>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-500 cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <form onSubmit={submit} className="space-y-3.5">
          <div>
            <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
              Task Title
            </label>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              required
              className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
              Instructions
            </label>
            <textarea
              rows={2}
              value={problem}
              onChange={(e) => setProblem(e.target.value)}
              required
              className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-sm"
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                Assign To
              </label>
              <select
                value={assignedTo}
                onChange={(e) => setAssignedTo(e.target.value)}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-xs font-semibold"
              >
                <option value="AUTO_HAZMAT">Nearest Available Operator</option>
                {workers.map((w) => (
                  <option key={w.id} value={w.id}>
                    {w.id} · {cleanText(w.name)}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                Priority
              </label>
              <select
                value={priority}
                onChange={(e) => setPriority(e.target.value)}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-xs font-semibold"
              >
                <option value="CRITICAL">CRITICAL</option>
                <option value="HIGH">HIGH</option>
                <option value="MEDIUM">MEDIUM</option>
              </select>
            </div>
          </div>

          <label className="flex items-center gap-2 text-xs text-slate-700 dark:text-slate-300 cursor-pointer">
            <input
              type="checkbox"
              checked={hazmat}
              onChange={(e) => setHazmat(e.target.checked)}
              className="accent-teal-600"
            />
            Protective PPE required
          </label>

          <button
            type="submit"
            disabled={busy}
            className="w-full py-2.5 rounded-xl bg-teal-600 hover:bg-teal-700 text-white font-semibold text-sm cursor-pointer"
          >
            {busy ? 'Sending...' : 'Assign Task'}
          </button>
        </form>
      </div>
    </div>
  );
};

/* 4. Use / Withdraw Part Modal (Toolbox vs Warehouse + Multi-Photo) */
export const WithdrawStockModal: React.FC<{
  item: InventoryItem | null;
  actorId: string;
  actorRole?: string;
  toolboxQty?: number;
  gpsLat?: number;
  gpsLon?: number;
  gpsMock?: boolean;
  onClose: () => void;
  onSuccess: () => void;
  showToast: (msg: string) => void;
}> = ({ item, actorId, actorRole, toolboxQty, gpsLat, gpsLon, gpsMock, onClose, onSuccess, showToast }) => {
  const isHq = isAdminRole(actorRole);
  const tbAvail = toolboxQty ?? item?.van_qty ?? 0;
  const whAvail = item?.warehouse_qty ?? item?.qty ?? 0;

  const [stockSource, setStockSource] = useState<'TOOLBOX' | 'WAREHOUSE'>('WAREHOUSE');
  const [qty, setQty] = useState(1);
  const [where, setWhere] = useState('NODE-01 · Sungai Tiram Box');
  const [reason, setReason] = useState('');
  const [proofFiles, setProofFiles] = useState<string[]>([]);
  const [uploadMode, setUploadMode] = useState<'' | 'upload' | 'cctv'>('');
  const [uploadError, setUploadError] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const defSrc = !isHq && (toolboxQty ?? item?.van_qty ?? 0) > 0 ? 'TOOLBOX' : 'WAREHOUSE';
    setStockSource(defSrc);
    setQty(1);
    setReason('');
    setProofFiles([]);
    setUploadMode('');
    setUploadError('');
    setBusy(false);
  }, [item?.part_id, isHq, toolboxQty, item?.van_qty]);

  if (!item) return null;

  const poolMax = stockSource === 'TOOLBOX' ? tbAvail : whAvail;

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files || []).slice(0, Math.max(1, 5 - proofFiles.length));
    e.target.value = '';
    if (files.length === 0) return;
    setBusy(true);
    setUploadMode('upload');
    setUploadError('');
    try {
      const added: string[] = [];
      for (const file of files) {
        const b64 = await compressImageToBase64(file);
        const res = await api.captureProofPhoto({
          mode: 'upload',
          prefix: 'STOCK_TAKE',
          image_b64: b64,
          actor_id: actorId,
          actor_role: actorRole,
          gps_lat: gpsLat,
          gps_lon: gpsLon,
          gps_mock: gpsMock,
        });
        if (res.ok && res.filename) {
          added.push(res.filename);
        } else {
          throw new Error(res.error || 'Upload failed');
        }
      }
      setProofFiles((prev) => [...prev, ...added].slice(0, 5));
      showToast(`Added ${added.length} photo(s).`);
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Upload failed';
      setUploadError(msg);
      showToast(msg);
    } finally {
      setBusy(false);
      setUploadMode('');
    }
  };

  const handleCctv = async () => {
    setBusy(true);
    setUploadMode('cctv');
    setUploadError('');
    try {
      const res = await api.captureProofPhoto({
        mode: 'cctv',
        prefix: 'STOCK_CCTV',
        actor_id: actorId,
        actor_role: actorRole,
        gps_lat: gpsLat,
        gps_lon: gpsLon,
        gps_mock: gpsMock,
      });
      if (res.ok && res.filename) {
        setProofFiles((prev) => [...prev, res.filename!].slice(0, 5));
        showToast('Saved camera snapshot.');
      } else {
        throw new Error(res.error || 'Snapshot failed');
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Capture failed';
      setUploadError(msg);
      showToast(msg);
    } finally {
      setBusy(false);
      setUploadMode('');
    }
  };

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (reason.trim().length < 6 || proofFiles.length === 0) {
      setUploadError('Enter a brief reason and attach at least 1 photo.');
      return;
    }
    setBusy(true);
    setUploadError('');
    try {
      await api.postRbac({
        action: 'adjust_stock',
        part_id: item.part_id,
        delta: -Math.abs(qty),
        stock_source: stockSource,
        worker_id: actorId,
        use_where: where,
        reason: reason.trim(),
        proof_img: proofFiles[0],
        proof_imgs: proofFiles,
      });
      showToast(
        `Used ${qty} × ${item.part_id} from ${stockSource === 'TOOLBOX' ? 'Toolbox' : 'Warehouse'}`
      );
      onSuccess();
      onClose();
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Adjustment failed';
      setUploadError(msg);
      showToast(msg);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-end sm:items-center justify-center p-0 sm:p-4"
      onClick={onClose}
    >
      <div
        className="w-full sm:max-w-md rounded-t-2xl sm:rounded-2xl max-h-[88dvh] overflow-y-auto bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl p-5 pb-[max(1.25rem,env(safe-area-inset-bottom))] text-slate-900 dark:text-slate-100"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between gap-3 mb-4">
          <div className="flex items-center gap-3 min-w-0">
            {resolveItemImg(item.item_img) && (
              <img
                src={resolveItemImg(item.item_img)}
                alt={item.name}
                className="w-12 h-12 rounded-lg object-cover bg-white border border-slate-200 dark:border-slate-700 shrink-0"
              />
            )}
            <div className="min-w-0">
              <span className="mono text-xs font-semibold text-teal-600 dark:text-teal-400">
                {item.part_id}
              </span>
              <h3 className="text-sm font-bold text-slate-900 dark:text-white truncate">
                {cleanText(item.name)}
              </h3>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-500 cursor-pointer shrink-0"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <form onSubmit={submit} className="space-y-3.5">
          {!isHq && (
            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                disabled={tbAvail <= 0}
                onClick={() => setStockSource('TOOLBOX')}
                className={`py-2 px-3 rounded-lg text-xs font-semibold border flex items-center justify-center gap-1.5 cursor-pointer disabled:opacity-40 ${
                  stockSource === 'TOOLBOX'
                    ? 'bg-sky-600 text-white border-sky-600'
                    : 'bg-slate-50 dark:bg-slate-800 text-slate-700 dark:text-slate-200 border-slate-200 dark:border-slate-700'
                }`}
              >
                <Wrench className="w-3.5 h-3.5" />
                My Toolbox ({tbAvail})
              </button>
              <button
                type="button"
                disabled={whAvail <= 0}
                onClick={() => setStockSource('WAREHOUSE')}
                className={`py-2 px-3 rounded-lg text-xs font-semibold border flex items-center justify-center gap-1.5 cursor-pointer disabled:opacity-40 ${
                  stockSource === 'WAREHOUSE'
                    ? 'bg-teal-600 text-white border-teal-600'
                    : 'bg-slate-50 dark:bg-slate-800 text-slate-700 dark:text-slate-200 border-slate-200 dark:border-slate-700'
                }`}
              >
                <Warehouse className="w-3.5 h-3.5" />
                Warehouse ({whAvail})
              </button>
            </div>
          )}

          <div className="grid grid-cols-[96px_1fr] gap-2.5">
            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
                Qty (max {poolMax})
              </label>
              <input
                type="number"
                min={1}
                max={Math.max(1, poolMax)}
                value={qty}
                onChange={(e) => setQty(Number(e.target.value))}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-sm font-semibold mono"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
                Used At
              </label>
              <input
                type="text"
                value={where}
                onChange={(e) => setWhere(e.target.value)}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-xs"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
              Reason
            </label>
            <input
              type="text"
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              placeholder="Why is this part needed?"
              required
              className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-sm"
            />
            <div className="flex flex-wrap gap-1.5 mt-1.5">
              {['Sensor replacement', 'Shift PPE use', 'Box repair'].map((chip) => (
                <button
                  key={chip}
                  type="button"
                  onClick={() => setReason((r) => (r.trim() ? `${r.trim()}; ${chip}` : chip))}
                  className="px-2 py-1 rounded-md bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-xs text-slate-700 dark:text-slate-200 cursor-pointer"
                >
                  + {chip}
                </button>
              ))}
            </div>
          </div>

          <div className={isHq ? 'grid grid-cols-2 gap-2' : ''}>
            <label
              className={`flex items-center justify-center gap-1.5 py-2.5 px-3 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white text-xs font-semibold cursor-pointer ${
                busy || proofFiles.length >= 5 ? 'opacity-50 pointer-events-none' : ''
              }`}
            >
              <Camera className="w-4 h-4 text-teal-600 dark:text-teal-400" />
              {uploadMode === 'upload'
                ? 'Uploading...'
                : `Add Photos (${proofFiles.length}/5)`}
              <input
                type="file"
                accept="image/*"
                multiple
                capture="environment"
                className="hidden"
                disabled={busy || proofFiles.length >= 5}
                onChange={handleUpload}
              />
            </label>
            {isHq && (
              <button
                type="button"
                onClick={handleCctv}
                disabled={busy || proofFiles.length >= 5}
                className="flex items-center justify-center gap-1.5 py-2.5 px-3 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-800 dark:text-white text-xs font-semibold cursor-pointer disabled:opacity-50"
              >
                <Upload className="w-3.5 h-3.5" />
                {uploadMode === 'cctv' ? 'Saving...' : 'Camera Frame'}
              </button>
            )}
          </div>

          {uploadError && (
            <div className="p-2.5 rounded-lg bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-200 text-xs">
              {uploadError}
            </div>
          )}

          {proofFiles.length > 0 && (
            <div className="grid grid-cols-3 gap-2">
              {proofFiles.map((fn, idx) => (
                <div key={`${fn}-${idx}`} className="relative">
                  <img
                    src={`/static/evidence/${fn}`}
                    alt={`Proof ${idx + 1}`}
                    className="w-full h-20 object-cover rounded-lg border border-slate-200 dark:border-slate-700"
                  />
                  <button
                    type="button"
                    onClick={() => setProofFiles((prev) => prev.filter((_, i) => i !== idx))}
                    className="absolute top-1 right-1 w-5 h-5 rounded-full bg-slate-900/85 text-white text-xs flex items-center justify-center cursor-pointer"
                    aria-label="Remove photo"
                  >
                    ×
                  </button>
                </div>
              ))}
            </div>
          )}

          <button
            type="submit"
            disabled={busy || proofFiles.length === 0 || reason.trim().length < 6 || poolMax <= 0}
            className="w-full py-2.5 rounded-xl bg-teal-600 hover:bg-teal-700 disabled:opacity-40 text-white font-semibold text-sm flex items-center justify-center gap-1.5 cursor-pointer"
          >
            <CheckCircle2 className="w-4 h-4" />
            {busy ? 'Saving...' : 'Confirm Withdrawal'}
          </button>
        </form>
      </div>
    </div>
  );
};

/* 5. Routine Checkpoint Verification Modal */
export const RoutineVerifyModal: React.FC<{
  step: RoutineStep | null;
  userId: string;
  userRole?: string;
  lat: number;
  lon: number;
  boxLat?: number;
  boxLon?: number;
  gpsMock?: boolean;
  boxRadiusM?: number;
  boxLock?: BoxLockConfig;
  onClose: () => void;
  onSuccess: () => void;
  showToast: (msg: string) => void;
}> = ({
  step,
  userId,
  userRole,
  lat,
  lon,
  boxLat = SUNGAI_TIRAM_BOX.lat,
  boxLon = SUNGAI_TIRAM_BOX.lon,
  gpsMock,
  boxRadiusM = 100,
  boxLock,
  onClose,
  onSuccess,
  showToast,
}) => {
  const [reading, setReading] = useState('');
  const [offsiteReason, setOffsiteReason] = useState('');
  const [proofFiles, setProofFiles] = useState<string[]>([]);
  const [uploadMode, setUploadMode] = useState<'' | 'upload' | 'cctv'>('');
  const [uploadError, setUploadError] = useState('');
  const [busy, setBusy] = useState(false);
  const [lockPromptOpen, setLockPromptOpen] = useState(false);

  useEffect(() => {
    let savedDraft = '';
    if (step?.id) {
      try {
        savedDraft = localStorage.getItem(`sr_routine_draft_${userId}_${step.id}`) || '';
      } catch {
        savedDraft = '';
      }
    }
    setReading(savedDraft);
    setOffsiteReason('');
    setProofFiles([]);
    setUploadMode('');
    setUploadError('');
    setBusy(false);
  }, [step?.id, userId]);

  useEffect(() => {
    if (!step?.id) return;
    try {
      const key = `sr_routine_draft_${userId}_${step.id}`;
      if (reading) localStorage.setItem(key, reading);
      else localStorage.removeItem(key);
    } catch {
      // ignore
    }
  }, [reading, step?.id, userId]);

  if (!step) return null;

  const isHq = isAdminRole(userRole);
  const boxDistM = calcDistanceMeters(lat, lon, boxLat, boxLon);
  const isNearBox = boxDistM <= boxRadiusM;
  const needReason = !isHq && !isNearBox;

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files || []).slice(0, Math.max(1, 5 - proofFiles.length));
    e.target.value = '';
    if (files.length === 0) return;
    setBusy(true);
    setUploadMode('upload');
    setUploadError('');
    try {
      const added: string[] = [];
      for (const file of files) {
        const b64 = await compressImageToBase64(file);
        const res = await api.captureProofPhoto({
          mode: 'upload',
          prefix: `ROUTINE_${step.id}`,
          image_b64: b64,
          actor_id: userId,
          actor_role: userRole,
          gps_lat: lat,
          gps_lon: lon,
          gps_mock: gpsMock,
        });
        if (res.ok && res.filename) {
          added.push(res.filename);
        } else {
          throw new Error(res.error || 'Upload failed');
        }
      }
      setProofFiles((prev) => [...prev, ...added].slice(0, 5));
      showToast(`Added ${added.length} photo(s).`);
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Upload failed';
      setUploadError(msg);
      showToast(msg);
    } finally {
      setBusy(false);
      setUploadMode('');
    }
  };

  const handleCctv = async () => {
    setBusy(true);
    setUploadMode('cctv');
    setUploadError('');
    try {
      const res = await api.captureProofPhoto({
        mode: 'cctv',
        prefix: 'ROUTINE_CCTV',
        actor_id: userId,
        actor_role: userRole,
        gps_lat: lat,
        gps_lon: lon,
        gps_mock: gpsMock,
      });
      if (res.ok && res.filename) {
        setProofFiles((prev) => [...prev, res.filename!].slice(0, 5));
        showToast('Saved camera snapshot.');
      } else {
        throw new Error(res.error || 'Snapshot failed');
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Capture failed';
      setUploadError(msg);
      showToast(msg);
    } finally {
      setBusy(false);
      setUploadMode('');
    }
  };

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (reading.trim().length < 6 || proofFiles.length === 0) {
      setUploadError('Enter an observation note and attach at least 1 photo.');
      return;
    }
    if (needReason && offsiteReason.trim().length < 8) {
      setUploadError(`You are ${boxDistM}m from Sensor Box NODE-01. Walk within ${boxRadiusM}m or enter a brief reason.`);
      return;
    }
    setBusy(true);
    setUploadError('');
    try {
      await api.postRbac({
        action: 'verify_workflow_v36',
        user_id: userId,
        wf_id: step.id,
        reading_val: reading.trim(),
        proof_img: proofFiles[0],
        proof_imgs: proofFiles,
        offsite_reason: offsiteReason.trim(),
        gps_lat: lat,
        gps_lon: lon,
        gps_mock: Boolean(gpsMock),
      });
      try {
        localStorage.removeItem(`sr_routine_draft_${userId}_${step.id}`);
      } catch {
        // ignore
      }
      showToast(`${step.id} verified.`);
      onSuccess();
      onClose();
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Verification failed';
      setUploadError(msg);
      showToast(msg);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-end sm:items-center justify-center p-0 sm:p-4"
      onClick={onClose}
    >
      <div
        className="w-full sm:max-w-md rounded-t-2xl sm:rounded-2xl max-h-[88dvh] overflow-y-auto bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-900 dark:text-slate-100 shadow-2xl p-5 pb-[max(1.25rem,env(safe-area-inset-bottom))]"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between mb-1.5">
          <span className="mono text-xs font-semibold text-teal-600 dark:text-teal-400">
            {step.id} · {step.time}
          </span>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-500 cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
        <h3 className="text-base font-bold text-slate-900 dark:text-white mb-2">{step.title}</h3>
        <div className="mb-3.5 flex items-center justify-between gap-2 flex-wrap">
          <span
            className={`inline-flex items-center gap-1.5 text-xs font-semibold px-2.5 py-1 rounded-md ${
              isNearBox
                ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/70 dark:text-emerald-300'
                : 'bg-amber-50 text-amber-800 dark:bg-amber-950/70 dark:text-amber-300'
            }`}
          >
            <MapPin className="w-3.5 h-3.5" />
            {isNearBox
              ? `At Sensor Box (${boxDistM}m)`
              : `Away from Sensor Box (${boxDistM}m — ${boxRadiusM}m zone)`}
          </span>
          <button
            type="button"
            data-testid="routine-box-lock-btn"
            onClick={() => setLockPromptOpen(true)}
            className="inline-flex items-center gap-1 text-xs font-bold px-2.5 py-1 rounded-md bg-teal-50 dark:bg-teal-950/60 text-teal-700 dark:text-teal-300 border border-teal-200 dark:border-teal-800 hover:bg-teal-100 cursor-pointer"
          >
            <Lock className="w-3.5 h-3.5" />
            Box Lock PIN
          </button>
        </div>

        <BoxLockModal
          open={lockPromptOpen}
          userId={userId}
          userRole={userRole}
          lat={lat}
          lon={lon}
          boxLat={boxLat}
          boxLon={boxLon}
          gpsMock={gpsMock}
          boxRadiusM={boxRadiusM}
          boxLock={boxLock}
          contextId={step.id}
          onClose={() => setLockPromptOpen(false)}
          onRefresh={onSuccess}
          showToast={showToast}
        />

        <form onSubmit={submit} className="space-y-3.5">
          <div>
            <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
              Observation Note
            </label>
            <input
              type="text"
              value={reading}
              onChange={(e) => setReading(e.target.value)}
              placeholder="What did you inspect?"
              required
              className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-sm"
            />
            <div className="flex flex-wrap gap-1.5 mt-1.5">
              {['PPE checked', 'Sensors clean', 'Channel clear', 'Box locked'].map((chip) => (
                <button
                  key={chip}
                  type="button"
                  onClick={() => setReading((r) => (r.trim() ? `${r.trim()}; ${chip}` : chip))}
                  className="px-2 py-1 rounded-md bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-xs text-slate-700 dark:text-slate-200 cursor-pointer"
                >
                  + {chip}
                </button>
              ))}
            </div>
          </div>

          {needReason && (
            <div className="p-3 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 space-y-2">
              <label className="block text-xs font-semibold text-amber-800 dark:text-amber-300">
                Away from Box ({boxDistM}m) — Reason required
              </label>
              <input
                type="text"
                value={offsiteReason}
                onChange={(e) => setOffsiteReason(e.target.value)}
                placeholder="Explain why you are away from NODE-01 Box..."
                required
                className="w-full px-3 py-2 rounded-lg bg-white dark:bg-slate-900 border border-amber-300 dark:border-amber-700 text-xs text-slate-900 dark:text-white"
              />
              <div className="flex flex-wrap gap-1.5">
                {['Collecting warehouse spares', 'Riverbank flood detour', 'Inspecting upstream point'].map((rc) => (
                  <button
                    key={rc}
                    type="button"
                    onClick={() => setOffsiteReason(rc)}
                    className="px-2 py-1 rounded-md bg-white dark:bg-slate-800 text-[11px] text-amber-800 dark:text-amber-200 border border-amber-200 dark:border-amber-700 cursor-pointer"
                  >
                    + {rc}
                  </button>
                ))}
              </div>
            </div>
          )}

          <div className={isHq ? 'grid grid-cols-2 gap-2' : ''}>
            <label
              className={`flex items-center justify-center gap-1.5 py-2.5 px-3 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white text-xs font-semibold cursor-pointer ${
                busy || proofFiles.length >= 5 ? 'opacity-50 pointer-events-none' : ''
              }`}
            >
              <Camera className="w-4 h-4 text-teal-600 dark:text-teal-400" />
              {uploadMode === 'upload'
                ? 'Uploading...'
                : `Add Photos (${proofFiles.length}/5)`}
              <input
                type="file"
                accept="image/*"
                multiple
                capture="environment"
                className="hidden"
                disabled={busy || proofFiles.length >= 5}
                onChange={handleUpload}
              />
            </label>
            {isHq && (
              <button
                type="button"
                onClick={handleCctv}
                disabled={busy || proofFiles.length >= 5}
                className="flex items-center justify-center gap-1.5 py-2.5 px-3 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-800 dark:text-white text-xs font-semibold cursor-pointer disabled:opacity-50"
              >
                <Upload className="w-3.5 h-3.5" />
                {uploadMode === 'cctv' ? 'Saving...' : 'Camera Frame'}
              </button>
            )}
          </div>

          {uploadError && (
            <div className="p-2.5 rounded-lg bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-200 text-xs">
              {uploadError}
            </div>
          )}

          {proofFiles.length > 0 && (
            <div className="grid grid-cols-3 gap-2">
              {proofFiles.map((fn, idx) => (
                <div key={`${fn}-${idx}`} className="relative">
                  <img
                    src={`/static/evidence/${fn}`}
                    alt={`Proof ${idx + 1}`}
                    className="w-full h-20 object-cover rounded-lg border border-slate-200 dark:border-slate-700"
                  />
                  <button
                    type="button"
                    onClick={() => setProofFiles((prev) => prev.filter((_, i) => i !== idx))}
                    className="absolute top-1 right-1 w-5 h-5 rounded-full bg-slate-900/85 text-white text-xs flex items-center justify-center cursor-pointer"
                    aria-label="Remove photo"
                  >
                    ×
                  </button>
                </div>
              ))}
            </div>
          )}

          <button
            type="submit"
            disabled={busy || proofFiles.length === 0 || reading.trim().length < 6 || (needReason && offsiteReason.trim().length < 8)}
            className="w-full py-2.5 rounded-xl bg-teal-600 hover:bg-teal-700 disabled:opacity-40 text-white font-semibold text-sm flex items-center justify-center gap-1.5 cursor-pointer"
          >
            <CheckCircle2 className="w-4 h-4" />
            {busy ? 'Saving...' : 'Complete Checkpoint'}
          </button>
        </form>
      </div>
    </div>
  );
};

/* 6. Operator Create/Edit Modal */
export const PersonnelModal: React.FC<{
  open: boolean;
  editingUser: RbacUser | null;
  suggestedId: string;
  onClose: () => void;
  onSuccess: () => void;
  showToast: (msg: string) => void;
}> = ({ open, editingUser, suggestedId, onClose, onSuccess, showToast }) => {
  const [userId, setUserId] = useState('');
  const [name, setName] = useState('');
  const [role, setRole] = useState('FIELD_WORKER');
  const [password, setPassword] = useState('123');
  const [hazmat, setHazmat] = useState(true);
  const [status, setStatus] = useState('AVAILABLE');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (editingUser) {
      setUserId(editingUser.id);
      setName(cleanText(editingUser.name));
      setRole(
        String(editingUser.role || '').toUpperCase().includes('ADMIN')
          ? 'HQ_ADMIN'
          : 'FIELD_WORKER'
      );
      setPassword(editingUser.password || '123');
      setHazmat(Boolean(editingUser.hazmat_shirt));
      setStatus(editingUser.status || 'AVAILABLE');
    } else {
      setUserId(suggestedId);
      setName('');
      setRole('FIELD_WORKER');
      setPassword('123');
      setHazmat(true);
      setStatus('AVAILABLE');
    }
  }, [editingUser, suggestedId, open]);

  if (!open) return null;

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    try {
      await api.postRbac({
        action: 'save_user_v20',
        orig_id: editingUser?.id || '',
        user_id: userId.trim().toUpperCase(),
        role,
        name: name.trim() || userId.trim().toUpperCase(),
        password: password.trim() || '123',
        hazmat_shirt: hazmat,
        status,
      });
      showToast(`Saved ${userId.toUpperCase()}`);
      onSuccess();
      onClose();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Save failed');
    } finally {
      setBusy(false);
    }
  };

  const handleDelete = async () => {
    if (!editingUser || editingUser.id === 'HQ-ADMIN-01') return;
    setBusy(true);
    try {
      await api.postRbac({ action: 'delete_user', user_id: editingUser.id });
      showToast(`Removed ${editingUser.id}`);
      onSuccess();
      onClose();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Delete failed');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 bg-slate-950/75 backdrop-blur-sm flex items-center justify-center p-4"
      onClick={onClose}
    >
      <div
        className="w-full max-w-md rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl p-6"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-base font-bold text-slate-900 dark:text-white">
            {editingUser ? `Edit ${editingUser.id}` : 'Add Operator'}
          </h3>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-500 cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <form onSubmit={submit} className="space-y-3.5">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
                Operator ID
              </label>
              <input
                type="text"
                value={userId}
                onChange={(e) => setUserId(e.target.value)}
                required
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-sm mono font-semibold"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
                Role
              </label>
              <select
                value={role}
                onChange={(e) => setRole(e.target.value)}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-xs font-semibold"
              >
                <option value="FIELD_WORKER">Field Operator</option>
                <option value="HQ_ADMIN">HQ Control</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
              Unit Callsign
            </label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Field Patrol Unit 02"
              className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-sm"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
                Passcode
              </label>
              <input
                type="text"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-sm mono"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
                Status
              </label>
              <select
                value={status}
                onChange={(e) => setStatus(e.target.value)}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-xs font-semibold"
              >
                <option value="AVAILABLE">AVAILABLE</option>
                <option value="ON-SITE">ON-SITE</option>
                <option value="EN ROUTE">EN ROUTE</option>
                <option value="ONLINE">ONLINE</option>
              </select>
            </div>
          </div>

          <label className="flex items-center gap-2 text-xs text-slate-700 dark:text-slate-300 cursor-pointer">
            <input
              type="checkbox"
              checked={hazmat}
              onChange={(e) => setHazmat(e.target.checked)}
              className="accent-teal-600"
            />
            PPE / Hazmat certified
          </label>

          <div className="flex gap-2 pt-1">
            <button
              type="submit"
              disabled={busy}
              className="flex-1 py-2.5 rounded-xl bg-teal-600 hover:bg-teal-700 text-white text-sm font-semibold cursor-pointer"
            >
              {busy ? 'Saving...' : 'Save Operator'}
            </button>
            {editingUser && editingUser.id !== 'HQ-ADMIN-01' && (
              <button
                type="button"
                onClick={handleDelete}
                disabled={busy}
                className="px-3.5 py-2.5 rounded-xl bg-rose-600 hover:bg-rose-700 text-white text-sm font-semibold flex items-center cursor-pointer"
              >
                <Trash2 className="w-4 h-4" />
              </button>
            )}
          </div>
        </form>
      </div>
    </div>
  );
};

/* 7. Edit Part Modal */
export const ItemEditModal: React.FC<{
  item: InventoryItem | null;
  actorId: string;
  onClose: () => void;
  onSuccess: () => void;
  showToast: (msg: string) => void;
}> = ({ item, actorId, onClose, onSuccess, showToast }) => {
  const [name, setName] = useState('');
  const [category, setCategory] = useState('');
  const [warehouseQty, setWarehouseQty] = useState(0);
  const [vanParQty, setVanParQty] = useState(1);
  const [vanSlot, setVanSlot] = useState('Toolbox Spare Tray');
  const [failureRate, setFailureRate] = useState('STANDARD');
  const [wearNote, setWearNote] = useState('');
  const [orderQty, setOrderQty] = useState(0);
  const [orderEta, setOrderEta] = useState('');
  const [minQty, setMinQty] = useState(2);
  const [location, setLocation] = useState('');
  const [imgB64, setImgB64] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (item) {
      setName(cleanText(item.name));
      setCategory(item.category || 'Telemetry Sensor');
      setWarehouseQty(item.warehouse_qty ?? item.qty);
      setVanParQty(item.van_par_qty ?? 1);
      setVanSlot(item.van_slot || 'Toolbox Spare Tray');
      setFailureRate(item.failure_rate || 'STANDARD');
      setWearNote(item.wear_note || '');
      setOrderQty(item.restock_order_qty ?? 0);
      setOrderEta(item.restock_eta || '');
      setMinQty(item.min_qty ?? 2);
      setLocation(item.location || 'Warehouse Rack A1');
      setImgB64('');
    }
  }, [item]);

  if (!item) return null;

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    try {
      await api.postRbac({
        action: 'edit_stock_item_v20',
        worker_id: actorId,
        part_id: item.part_id,
        name,
        category,
        warehouse_qty: warehouseQty,
        van_par_qty: vanParQty,
        van_slot: vanSlot,
        failure_rate: failureRate,
        wear_note: wearNote,
        restock_order_qty: orderQty,
        restock_eta: orderEta,
        min_qty: minQty,
        unit: item.unit || 'units',
        location,
        item_img_b64: imgB64,
      });
      showToast(`Saved ${item.part_id}`);
      onSuccess();
      onClose();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Save failed');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 bg-slate-950/75 backdrop-blur-sm flex items-center justify-center p-4"
      onClick={onClose}
    >
      <div
        className="w-full max-w-md max-h-[90dvh] overflow-y-auto rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl p-6 text-slate-900 dark:text-slate-100"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-base font-bold">Edit {item.part_id}</h3>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-500 cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
        <form onSubmit={submit} className="space-y-3">
          <div>
            <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
              Part Name
            </label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
              className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-sm"
            />
          </div>
          <div className="grid grid-cols-3 gap-2.5">
            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
                Warehouse
              </label>
              <input
                type="number"
                min={0}
                value={warehouseQty}
                onChange={(e) => setWarehouseQty(Number(e.target.value))}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-sm mono font-semibold"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
                Toolbox Par
              </label>
              <input
                type="number"
                min={0}
                value={vanParQty}
                onChange={(e) => setVanParQty(Number(e.target.value))}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-sm mono font-semibold"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
                Low Alert
              </label>
              <input
                type="number"
                min={0}
                value={minQty}
                onChange={(e) => setMinQty(Number(e.target.value))}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-sm mono font-semibold"
              />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
                Warehouse Shelf
              </label>
              <input
                type="text"
                value={location}
                onChange={(e) => setLocation(e.target.value)}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-xs"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
                Toolbox Slot
              </label>
              <input
                type="text"
                value={vanSlot}
                onChange={(e) => setVanSlot(e.target.value)}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-xs"
              />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
                Wear Rate
              </label>
              <select
                value={failureRate}
                onChange={(e) => setFailureRate(e.target.value)}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-xs font-semibold"
              >
                <option value="HIGH">High Wear</option>
                <option value="MEDIUM">Medium Wear</option>
                <option value="STANDARD">Standard</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
                Category
              </label>
              <input
                type="text"
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-xs"
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
              Carry Guidance
            </label>
            <input
              type="text"
              value={wearNote}
              onChange={(e) => setWearNote(e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-xs"
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
                Incoming Order Qty
              </label>
              <input
                type="number"
                min={0}
                value={orderQty}
                onChange={(e) => setOrderQty(Number(e.target.value))}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-sm mono font-semibold"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
                Arrival ETA
              </label>
              <input
                type="date"
                value={orderEta}
                onChange={(e) => setOrderEta(e.target.value)}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-xs mono"
              />
            </div>
          </div>
          <label className="flex items-center justify-center gap-2 py-2 px-3 rounded-lg bg-slate-100 dark:bg-slate-800 text-xs font-semibold cursor-pointer">
            <Upload className="w-3.5 h-3.5" />
            {imgB64 ? 'New Photo Selected' : 'Replace Photo (Optional)'}
            <input
              type="file"
              accept="image/*"
              className="hidden"
              onChange={async (e) => {
                const f = e.target.files?.[0];
                if (f) setImgB64(await compressImageToBase64(f));
              }}
            />
          </label>
          <button
            type="submit"
            disabled={busy}
            className="w-full py-2.5 rounded-xl bg-teal-600 hover:bg-teal-700 text-white text-sm font-semibold cursor-pointer"
          >
            {busy ? 'Saving...' : 'Save Changes'}
          </button>
        </form>
      </div>
    </div>
  );
};

/* 8. Photo-Verified Warehouse -> Toolbox Refill Modal */
export interface RefillRequestTarget {
  workerId: string;
  workerName?: string;
  partId: string; // 'ALL' or specific part_id
}

export const RefillToolboxModal: React.FC<{
  target: RefillRequestTarget | null;
  toolbox?: WorkerToolbox;
  inventory: InventoryItem[];
  actorId: string;
  actorRole?: string;
  gpsLat?: number;
  gpsLon?: number;
  gpsMock?: boolean;
  onClose: () => void;
  onSuccess: () => void;
  showToast: (msg: string) => void;
}> = ({
  target,
  toolbox,
  inventory,
  actorId,
  actorRole,
  gpsLat,
  gpsLon,
  gpsMock,
  onClose,
  onSuccess,
  showToast,
}) => {
  const [reason, setReason] = useState('');
  const [proofFiles, setProofFiles] = useState<string[]>([]);
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    setReason('');
    setProofFiles([]);
    setUploading(false);
    setUploadError('');
  }, [target?.workerId, target?.partId]);

  if (!target) return null;

  const tbItems = toolbox?.items || {};
  const transferPlan = inventory
    .filter((it) => target.partId === 'ALL' || it.part_id === target.partId)
    .map((it) => {
      const curTb = Number(tbItems[it.part_id]?.qty ?? 0);
      const par = Number(tbItems[it.part_id]?.par ?? it.van_par_qty ?? 1);
      const wh = Number(it.warehouse_qty ?? it.qty ?? 0);
      const move = Math.min(Math.max(0, par - curTb), wh);
      return { item: it, curTb, par, wh, move };
    })
    .filter((row) => row.move > 0);

  const totalMoving = transferPlan.reduce((s, r) => s + r.move, 0);

  const handleUploadPhotos = async (files: File[]) => {
    const remaining = Math.max(0, 5 - proofFiles.length);
    const chosen = files.slice(0, remaining);
    if (!chosen.length) {
      showToast('Maximum 5 photos per refill transfer.');
      return;
    }
    setUploading(true);
    setUploadError('');
    try {
      const uploaded: string[] = [];
      for (const f of chosen) {
        const b64 = await compressImageToBase64(f);
        const res = await api.captureProofPhoto({
          mode: 'upload',
          prefix: `REFILL_${target.workerId}`,
          image_b64: b64,
          actor_id: actorId,
          actor_role: actorRole || 'FIELD_WORKER',
          gps_lat: gpsLat,
          gps_lon: gpsLon,
          gps_mock: Boolean(gpsMock),
        });
        if (!res.ok || !res.filename) {
          throw new Error(res.error || 'Refill photo upload failed');
        }
        uploaded.push(res.filename);
      }
      setProofFiles((prev) => [...prev, ...uploaded].slice(0, 5));
      showToast(`Attached ${uploaded.length} watermarked handover photo${uploaded.length > 1 ? 's' : ''}.`);
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Photo upload failed';
      setUploadError(msg);
      showToast(msg);
    } finally {
      setUploading(false);
    }
  };

  const handleConfirm = async (e: React.FormEvent) => {
    e.preventDefault();
    if (proofFiles.length === 0) {
      showToast('Attach at least 1 live photo of the parts / warehouse shelf.');
      return;
    }
    if (reason.trim().length < 6) {
      showToast('Enter a clear handover note (min 6 chars).');
      return;
    }
    setBusy(true);
    try {
      const res = await api.postRbac<{ ok: boolean; moved_total?: number }>({
        action: 'refill_van_from_warehouse',
        worker_id: target.workerId,
        actor_id: actorId,
        part_id: target.partId,
        reason: reason.trim(),
        proof_imgs: proofFiles,
        proof_img: proofFiles[0],
        gps_lat: gpsLat,
        gps_lon: gpsLon,
        gps_mock: Boolean(gpsMock),
      });
      showToast(
        `Verified & refilled +${res.moved_total ?? totalMoving} part(s) into ${target.workerId} toolbox.`
      );
      onSuccess();
      onClose();
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Refill failed';
      setUploadError(msg);
      showToast(msg);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 bg-slate-950/75 backdrop-blur-sm flex items-end sm:items-center justify-center p-0 sm:p-4"
      onClick={onClose}
    >
      <div
        data-testid="refill-toolbox-proof-modal"
        className="w-full max-w-lg max-h-[92vh] overflow-y-auto rounded-t-2xl sm:rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl p-5"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-2 pb-3 border-b border-slate-100 dark:border-slate-800">
          <div>
            <div className="inline-flex items-center gap-1.5 text-[11px] font-bold text-teal-700 dark:text-teal-400">
              <Warehouse className="w-3.5 h-3.5" />
              HQ Warehouse → {target.workerId} Toolbox
            </div>
            <h3 className="text-base font-bold text-slate-900 dark:text-white mt-0.5">
              Photo-Verified Toolbox Refill
            </h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-500 cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <form onSubmit={handleConfirm} className="space-y-4 mt-4">
          {/* Transfer Manifest */}
          <div className="rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 p-3 space-y-2">
            <div className="flex items-center justify-between text-[11px] font-bold text-slate-700 dark:text-slate-200">
              <span>Transfer Manifest</span>
              <span className="mono text-teal-700 dark:text-teal-400">+{totalMoving} total unit(s)</span>
            </div>
            {transferPlan.length === 0 ? (
              <div className="text-xs text-slate-500">
                No refillable shortfall (toolbox is full or warehouse has 0 stock).
              </div>
            ) : (
              <div className="divide-y divide-slate-200/70 dark:divide-slate-700/70">
                {transferPlan.map((row) => (
                  <div
                    key={row.item.part_id}
                    className="py-1.5 flex items-center justify-between gap-2 text-xs"
                  >
                    <div className="min-w-0">
                      <span className="mono font-bold text-slate-900 dark:text-white">
                        {row.item.part_id}
                      </span>{' '}
                      <span className="text-slate-600 dark:text-slate-300 truncate">
                        · {cleanText(row.item.name)}
                      </span>
                      <div className="mono text-[10px] text-slate-500">
                        WH {row.wh} → {row.wh - row.move} · TB {row.curTb} → {row.curTb + row.move}/{row.par}
                      </div>
                    </div>
                    <span className="mono px-2 py-0.5 rounded-md bg-teal-50 text-teal-800 border border-teal-200 font-bold shrink-0">
                      +{row.move}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Handover Note */}
          <div>
            <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
              Handover / Shelf Verification Note (Required)
            </label>
            <input
              type="text"
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              placeholder="e.g., Picked from HQ Rack A2, packed into sensor tray"
              required
              className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-xs"
            />
            <div className="flex flex-wrap gap-1.5 mt-1.5">
              {[
                'Picked from HQ rack & sealed in tray',
                'Pre-shift toolbox top-up verified',
                'Replaced high-wear spares from WH',
              ].map((chip) => (
                <button
                  key={chip}
                  type="button"
                  onClick={() => setReason(chip)}
                  className="px-2 py-1 rounded-md bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 text-[11px] text-slate-700 dark:text-slate-200 cursor-pointer"
                >
                  + {chip}
                </button>
              ))}
            </div>
          </div>

          {/* Watermarked Photo Evidence */}
          <div className="space-y-2">
            <label className="flex items-center justify-center gap-2 py-2.5 px-3 rounded-xl bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white text-xs font-semibold cursor-pointer">
              <Camera className="w-4 h-4 text-teal-600" />
              {uploading
                ? 'Stamping & uploading...'
                : `Capture / Attach Refill Proof Photo (${proofFiles.length}/5)`}
              <input
                type="file"
                accept="image/*"
                multiple
                capture="environment"
                className="hidden"
                disabled={uploading || proofFiles.length >= 5}
                onChange={(e) => {
                  const files = Array.from(e.target.files || []);
                  e.target.value = '';
                  if (files.length > 0) handleUploadPhotos(files);
                }}
              />
            </label>

            {proofFiles.length > 0 && (
              <div className="grid grid-cols-3 gap-2">
                {proofFiles.map((fn, idx) => (
                  <div key={`${fn}-${idx}`} className="relative">
                    <img
                      src={`/static/evidence/${fn}`}
                      alt={`Refill proof ${idx + 1}`}
                      className="w-full h-20 object-cover rounded-lg border border-slate-200"
                    />
                    <button
                      type="button"
                      onClick={() => setProofFiles((prev) => prev.filter((x) => x !== fn))}
                      className="absolute top-1 right-1 w-5 h-5 rounded-full bg-slate-900 text-white text-xs flex items-center justify-center cursor-pointer"
                      aria-label="Remove refill photo"
                    >
                      ×
                    </button>
                  </div>
                ))}
              </div>
            )}

            {uploadError && (
              <div className="p-2.5 rounded-lg bg-rose-50 border border-rose-200 text-rose-700 text-xs">
                {uploadError}
              </div>
            )}
          </div>

          <button
            type="submit"
            disabled={busy || uploading || totalMoving === 0 || proofFiles.length === 0 || reason.trim().length < 6}
            className="w-full py-2.5 rounded-xl bg-slate-900 hover:bg-slate-800 disabled:opacity-40 text-white text-xs font-semibold flex items-center justify-center gap-1.5 cursor-pointer"
          >
            <CheckCircle2 className="w-4 h-4" />
            {busy
              ? 'Transferring...'
              : proofFiles.length === 0
                ? 'Attach Handover Photo First'
                : reason.trim().length < 6
                  ? 'Add Handover Note'
                  : `Confirm Refill (+${totalMoving} Parts)`}
          </button>
        </form>
      </div>
    </div>
  );
};
