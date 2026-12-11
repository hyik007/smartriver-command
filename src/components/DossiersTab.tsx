import React, { useMemo, useState } from 'react';
import {
  Camera,
  CheckCircle2,
  Download,
  Eye,
  Plus,
  Printer,
  Trash2,
} from 'lucide-react';
import { SegmentedControl } from 'glisse';
import { api, cleanText, normalizeGalleryItem } from '../lib/api';
import { dedupePhotos, resolveEvidenceUrl } from '../lib/dailyReport';
import type {
  GalleryItem,
  MissionTask,
  NormalizedGalleryEntry,
} from '../types';

interface DossiersTabProps {
  tasks: MissionTask[];
  gallery: GalleryItem[];
  actorId: string;
  onOpenDispatch: () => void;
  onOpenEvidenceReport?: () => void;
  onInspectDossier: (task: MissionTask) => void;
  onInspectEvidence: (entry: NormalizedGalleryEntry) => void;
  onRefresh: () => void;
  showToast: (msg: string) => void;
}

export const DossiersTab: React.FC<DossiersTabProps> = ({
  tasks,
  gallery,
  actorId,
  onOpenDispatch,
  onOpenEvidenceReport,
  onInspectDossier,
  onInspectEvidence,
  onRefresh,
  showToast,
}) => {
  const [filter, setFilter] = useState<'ALL' | 'ACTIVE' | 'COMPLETED'>('ALL');
  const [busyId, setBusyId] = useState('');

  const filteredTasks = useMemo(() => {
    if (filter === 'ACTIVE') return tasks.filter((t) => t.status !== 'COMPLETED' && t.status !== 'VERIFIED');
    if (filter === 'COMPLETED') return tasks.filter((t) => t.status === 'COMPLETED' || t.status === 'VERIFIED');
    return tasks;
  }, [tasks, filter]);

  const galleryEntries = useMemo(
    () => gallery.map((g, idx) => normalizeGalleryItem(g, idx)),
    [gallery]
  );

  const handleVerifyTaskHq = async (taskId: string) => {
    setBusyId(`verify-${taskId}`);
    try {
      await api.postRbac({
        action: 'verify_task_hq',
        task_id: taskId,
        note: 'Verified and closed by HQ Command',
      });
      showToast(`Work order ${taskId} HQ Verified & archived`);
      onRefresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Verification failed');
    } finally {
      setBusyId('');
    }
  };

  const handleDeleteTask = async (taskId: string) => {
    setBusyId(taskId);
    try {
      await api.postRbac({ action: 'delete_task', task_id: taskId });
      showToast(`Deleted task ${taskId}`);
      onRefresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Delete failed');
    } finally {
      setBusyId('');
    }
  };

  const handleDeleteEvidence = async (evId: string) => {
    try {
      await api.postAction('delete_one', { id: evId });
      showToast(`Deleted photo ${evId}`);
      onRefresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Delete failed');
    }
  };

  const handleCapture = async () => {
    setBusyId('capture');
    try {
      const res = await api.captureProofPhoto({
        mode: 'cctv',
        prefix: 'REPORT_SNAP',
        add_to_gallery: true,
        trigger: `Station Snapshot (${actorId})`,
      });
      if (res.ok) {
        showToast(`Saved ${res.filename}`);
        onRefresh();
      }
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Capture failed');
    } finally {
      setBusyId('');
    }
  };

  const activeCount = tasks.filter((t) => t.status !== 'COMPLETED' && t.status !== 'VERIFIED').length;
  const doneCount = tasks.filter((t) => t.status === 'COMPLETED' || t.status === 'VERIFIED').length;

  return (
    <div className="space-y-6">
      {/* Field Tasks Card */}
      <div className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-5 shadow-xs">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 pb-4 border-b border-slate-200 dark:border-slate-800">
          <div>
            <h2 className="text-base font-bold text-slate-900 dark:text-white">
              Work Orders
            </h2>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={onOpenDispatch}
              className="px-3.5 py-2 rounded-lg bg-teal-600 hover:bg-teal-700 text-white text-xs font-semibold flex items-center gap-1.5 cursor-pointer"
            >
              <Plus className="w-3.5 h-3.5" />
              New Task
            </button>
            <a
              href="/api/export_csv"
              className="px-3 py-2 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-200 text-xs font-semibold flex items-center gap-1.5"
            >
              <Download className="w-3.5 h-3.5" />
              Export CSV
            </a>
            {onOpenEvidenceReport && (
              <button
                type="button"
                data-testid="dossiers-evidence-report-btn"
                onClick={onOpenEvidenceReport}
                className="px-3 py-2 rounded-lg bg-slate-900 hover:bg-slate-800 dark:bg-slate-800 dark:hover:bg-slate-700 text-white text-xs font-semibold flex items-center gap-1.5 cursor-pointer"
              >
                <Printer className="w-3.5 h-3.5" />
                Evidence Report
              </button>
            )}
            <button
              type="button"
              disabled={busyId === 'capture'}
              onClick={handleCapture}
              className="px-3 py-2 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-200 text-xs font-semibold flex items-center gap-1.5 cursor-pointer"
            >
              <Camera className="w-3.5 h-3.5" />
              {busyId === 'capture' ? 'Saving...' : 'Camera Snapshot'}
            </button>
          </div>
        </div>

        {/* Filter Glisse Segmented Control */}
        <div className="my-4 flex">
          <SegmentedControl
            aria-label="Filter work orders"
            size="sm"
            value={filter}
            onValueChange={(v) => setFilter(v as 'ALL' | 'ACTIVE' | 'COMPLETED')}
            items={[
              { value: 'ALL', label: `All (${tasks.length})` },
              { value: 'ACTIVE', label: `Open (${activeCount})` },
              { value: 'COMPLETED', label: `Closed (${doneCount})` },
            ]}
            className="sr-seg-3"
          />
        </div>

        {filteredTasks.length === 0 ? (
          <div className="py-12 text-center text-xs text-slate-500 dark:text-slate-400">
            No tasks match this filter.
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-3.5">
            {filteredTasks.map((t) => {
              const steps = t.sop_steps || [];
              const doneCnt = steps.filter((s) => s.done).length;
              const pct = steps.length ? Math.round((doneCnt / steps.length) * 100) : 0;
              const isVerified = t.status === 'VERIFIED';
              const isDone = t.status === 'COMPLETED' || isVerified;
              const isOverdue = !isDone && (t.status === 'OVERDUE' || t.priority === 'CRITICAL');
              const isInProg = !isDone && !isOverdue && (t.status === 'IN_PROGRESS' || doneCnt > 0);
              const photoCount =
                t.completion_proof_imgs?.length ?? (t.completion_proof_img ? 1 : 0);

              const leftBar = isVerified
                ? 'border-l-teal-600'
                : isDone
                  ? 'border-l-emerald-500'
                  : isOverdue
                    ? 'border-l-rose-500'
                    : isInProg
                      ? 'border-l-sky-500'
                      : 'border-l-amber-400';

              const badgeStyle = isVerified
                ? 'bg-teal-50 text-teal-800 border-teal-300 dark:bg-teal-950/60 dark:text-teal-300 dark:border-teal-800'
                : isDone
                  ? 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/60 dark:text-emerald-300 dark:border-emerald-800'
                  : isOverdue
                    ? 'bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-950/60 dark:text-rose-300 dark:border-rose-800'
                    : isInProg
                      ? 'bg-sky-50 text-sky-700 border-sky-200 dark:bg-sky-950/60 dark:text-sky-300 dark:border-sky-800'
                      : 'bg-amber-50 text-amber-800 border-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-800';

              return (
                <div
                  key={t.task_id}
                  className={`p-4 rounded-xl border border-slate-200 dark:border-slate-800 border-l-4 ${leftBar} bg-slate-50/50 dark:bg-slate-800/30 flex flex-col justify-between gap-3`}
                >
                  <div>
                    <div className="flex items-center justify-between gap-2 flex-wrap">
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className={`px-2 py-0.5 rounded-md text-[11px] font-semibold border ${badgeStyle}`}>
                          {isVerified ? 'HQ Verified' : isDone ? 'Submitted' : isOverdue ? 'Overdue' : isInProg ? 'In Progress' : 'Pending'}
                        </span>
                        <span className="mono text-xs font-semibold text-slate-700 dark:text-slate-300">
                          {t.task_id}
                        </span>
                        {photoCount > 0 && (
                          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-medium bg-slate-200/70 dark:bg-slate-800 text-slate-700 dark:text-slate-200">
                            <Camera className="w-3 h-3" />
                            {photoCount}
                          </span>
                        )}
                      </div>
                      <span className="mono text-[11px] text-slate-500 dark:text-slate-400">
                        {t.created_at || t.updated_at}
                      </span>
                    </div>

                    <h3 className="text-sm font-bold text-slate-900 dark:text-white mt-2">
                      {cleanText(t.title)}
                    </h3>
                    <p className="text-xs text-slate-600 dark:text-slate-300 mt-1 line-clamp-2 leading-relaxed">
                      {cleanText(t.problem)}
                    </p>
                    {(() => {
                      const triggerPhotos = dedupePhotos([t.trigger_cctv_img, t.evidence_img]);
                      const triggerSet = new Set(triggerPhotos);
                      const proofPhotos = dedupePhotos([
                        ...(t.completion_proof_imgs || []),
                        t.completion_proof_img,
                      ]).filter((p) => !triggerSet.has(p));
                      const combined: Array<{ file: string; kind: 'CCTV' | 'Proof' }> = [
                        ...triggerPhotos.map((file) => ({ file, kind: 'CCTV' as const })),
                        ...proofPhotos.map((file) => ({ file, kind: 'Proof' as const })),
                      ];
                      if (combined.length === 0) {
                        return (
                          <div className="mt-2.5 text-[11px] text-slate-400 dark:text-slate-500 italic">
                            No evidence photo attached yet
                          </div>
                        );
                      }
                      const visible = combined.slice(0, 4);
                      const extraCount = combined.length - visible.length;
                      return (
                        <button
                          type="button"
                          data-testid={`task-evidence-strip-${t.task_id}`}
                          onClick={() => onInspectDossier(t)}
                          className="mt-2.5 w-full rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 p-2 text-left hover:border-teal-400 transition cursor-pointer space-y-1.5"
                        >
                          <div className="flex items-center justify-between text-[11px] font-semibold text-slate-600 dark:text-slate-300">
                            <span>Evidence Images ({combined.length})</span>
                            <span className="text-teal-700 dark:text-teal-400">Tap to inspect</span>
                          </div>
                          <div className="flex items-center gap-1.5 flex-wrap">
                            {visible.map(({ file, kind }) => (
                              <div
                                key={`${kind}-${file}`}
                                className="relative rounded overflow-hidden border border-slate-200 dark:border-slate-700 bg-slate-950 shrink-0"
                              >
                                <img
                                  src={resolveEvidenceUrl(file)}
                                  alt={`${kind} Evidence`}
                                  className="w-16 h-11 object-cover block"
                                />
                                <span
                                  className={`absolute top-0.5 left-0.5 px-1 py-0.2 rounded text-[9px] font-bold text-white ${
                                    kind === 'CCTV' ? 'bg-rose-600/90' : 'bg-emerald-600/90'
                                  }`}
                                >
                                  {kind}
                                </span>
                              </div>
                            ))}
                            {extraCount > 0 && (
                              <span className="px-2 py-1 rounded bg-slate-100 dark:bg-slate-800 text-[11px] font-bold text-slate-700 dark:text-slate-200 mono">
                                +{extraCount}
                              </span>
                            )}
                          </div>
                        </button>
                      );
                    })()}
                  </div>

                  <div className="space-y-2.5 pt-2.5 border-t border-slate-200/80 dark:border-slate-700/80">
                    <div className="flex items-center justify-between text-xs">
                      <span className="text-slate-600 dark:text-slate-300">
                        Assigned: <b className="mono text-slate-900 dark:text-white">{t.assigned_to}</b>
                      </span>
                      <span className="mono font-semibold text-slate-700 dark:text-slate-200">
                        {doneCnt}/{steps.length} steps ({pct}%)
                      </span>
                    </div>
                    <div className="w-full h-1.5 rounded-full bg-slate-200 dark:bg-slate-700 overflow-hidden">
                      <div
                        className={`h-full rounded-full transition-all ${
                          isDone ? 'bg-emerald-500' : 'bg-teal-600'
                        }`}
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                    <div className="flex items-center gap-2 pt-0.5">
                      <button
                        type="button"
                        onClick={() => onInspectDossier(t)}
                        className="flex-1 py-2 px-3 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 text-xs font-semibold text-slate-800 dark:text-slate-100 flex items-center justify-center gap-1.5 hover:border-slate-400 dark:hover:border-slate-500 cursor-pointer"
                      >
                        <Eye className="w-3.5 h-3.5" />
                        Inspect
                      </button>
                      {t.status === 'COMPLETED' && (
                        <button
                          type="button"
                          disabled={busyId === `verify-${t.task_id}`}
                          onClick={() => handleVerifyTaskHq(t.task_id)}
                          className="py-2 px-3 rounded-lg bg-teal-600 hover:bg-teal-700 text-white text-xs font-semibold flex items-center justify-center gap-1.5 cursor-pointer"
                        >
                          <CheckCircle2 className="w-3.5 h-3.5" />
                          {busyId === `verify-${t.task_id}` ? '...' : 'HQ Verify'}
                        </button>
                      )}
                      {!isVerified && (
                        <button
                          type="button"
                          disabled={busyId === t.task_id}
                          onClick={() => handleDeleteTask(t.task_id)}
                          className="p-2 rounded-lg text-slate-500 hover:text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/50 cursor-pointer"
                          title="Delete task"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Photo Evidence Log */}
      <div className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-5 shadow-xs">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 text-teal-600" />
            Photo Evidence Log ({galleryEntries.length})
          </h3>
        </div>

        {galleryEntries.length === 0 ? (
          <div className="py-10 text-center text-xs text-slate-500 dark:text-slate-400">
            No evidence photos recorded yet.
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
            {galleryEntries.map((entry) => (
              <div
                key={entry.id}
                className="rounded-xl overflow-hidden border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800/40 flex flex-col"
              >
                <div
                  onClick={() => onInspectEvidence(entry)}
                  className="aspect-video bg-slate-900 relative cursor-pointer overflow-hidden group"
                >
                  <img
                    src={entry.imageUrl}
                    alt={entry.title}
                    loading="lazy"
                    className="w-full h-full object-cover group-hover:scale-105 transition duration-300"
                  />
                </div>
                <div className="p-3 flex items-center justify-between gap-2">
                  <div className="min-w-0">
                    <div className="mono text-[11px] text-slate-500 dark:text-slate-400">
                      {entry.dateLabel} {entry.timeLabel}
                    </div>
                    <div className="text-xs font-semibold text-slate-900 dark:text-white truncate mt-0.5">
                      {entry.title}
                    </div>
                  </div>
                  {String(entry.raw.id || '').startsWith('ALERT_') && (
                    <button
                      type="button"
                      onClick={() => handleDeleteEvidence(String(entry.raw.id))}
                      className="p-1.5 rounded-lg text-slate-400 hover:text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/50 cursor-pointer shrink-0"
                      title="Delete photo"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
