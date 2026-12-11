import React, { useMemo, useState } from 'react';
import {
  Award,
  BellRing,
  CheckCircle2,
  ClipboardCheck,
  Clock,
  Flame,
  MapPin,
  Printer,
  RotateCcw,
  Star,
} from 'lucide-react';
import { api, cleanText, isAdminRole } from '../lib/api';
import { openDailyComplianceReport } from '../lib/dailyReport';
import { getRondaSlotTheme } from '../lib/rondaColors';
import type {
  ComplianceLogItem,
  HazeResponse,
  LocationReasonItem,
  MissionTask,
  NormalizedGalleryEntry,
  RbacUser,
  RoutineStep,
  SensorsResponse,
  StockLog,
  WorkerAccountability,
} from '../types';

interface RoutineTabProps {
  users: Record<string, RbacUser>;
  dailyWorkflows: Record<string, RoutineStep[]>;
  patrolGraceMin?: number;
  patrolDate?: string;
  sensorsData?: SensorsResponse;
  hazeData?: HazeResponse;
  tasks?: MissionTask[];
  accountability?: Record<string, WorkerAccountability>;
  complianceLogs?: ComplianceLogItem[];
  stockLogs?: StockLog[];
  locationReasons?: LocationReasonItem[];
  onInspectProof: (entry: NormalizedGalleryEntry) => void;
  onOpenEvidenceReport?: () => void;
  onRefresh: () => void;
  showToast: (msg: string) => void;
}

export const RoutineTab: React.FC<RoutineTabProps> = ({
  users,
  dailyWorkflows,
  patrolGraceMin = 15,
  patrolDate,
  sensorsData,
  hazeData,
  tasks,
  accountability,
  complianceLogs,
  stockLogs = [],
  locationReasons = [],
  onInspectProof,
  onOpenEvidenceReport,
  onRefresh,
  showToast,
}) => {
  const [busyKey, setBusyKey] = useState('');
  const [schedOpen, setSchedOpen] = useState(false);
  const [graceMin, setGraceMin] = useState<number>(patrolGraceMin);
  const [draftTimes, setDraftTimes] = useState<Record<string, string>>({});

  const workers = useMemo(
    () => Object.values(users).filter((u) => !isAdminRole(u.role)),
    [users]
  );

  const handleResetStep = async (uid: string, wfId: string) => {
    setBusyKey(`${uid}-${wfId}`);
    try {
      await api.postRbac({
        action: 'toggle_workflow',
        user_id: uid,
        wf_id: wfId,
        done: false,
      });
      showToast(`Reset ${wfId} for ${uid}`);
      onRefresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to reset step');
    } finally {
      setBusyKey('');
    }
  };

  const handleResetUnitRoutine = async (uid: string) => {
    setBusyKey(`reset-unit-${uid}`);
    try {
      await api.postRbac({ action: 'reset_workflows', user_id: uid });
      showToast(uid === 'ALL' ? 'All daily routines reset.' : `Reset routine for ${uid}.`);
      onRefresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to reset routine');
    } finally {
      setBusyKey('');
    }
  };

  const handleRemindWorker = async (uid: string) => {
    setBusyKey(`remind-${uid}`);
    try {
      await api.postRbac({
        action: 'nudge_worker',
        worker_id: uid,
        message: 'HQ reminder: Please complete your open daily ronda checkpoints.',
      });
      showToast(`Sent alert nudge to ${uid}`);
      onRefresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Reminder failed');
    } finally {
      setBusyKey('');
    }
  };

  const handleReviewReason = async (reasonId: string, decision: 'APPROVED' | 'REJECTED') => {
    setBusyKey(`reason-${reasonId}`);
    try {
      await api.postRbac({
        action: 'review_location_reason',
        reason_id: reasonId,
        decision,
        reviewed_by: 'HQ-ADMIN-01',
      });
      showToast(`Explanation ${decision.toLowerCase()}.`);
      onRefresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Review failed');
    } finally {
      setBusyKey('');
    }
  };

  const handleAwardStar = async (uid: string) => {
    setBusyKey(`star-${uid}`);
    try {
      await api.postRbac({
        action: 'award_worker_star',
        worker_id: uid,
        points: 20,
        note: 'HQ commendation for punctual patrol and thorough verification.',
      });
      showToast(`Awarded +20 merit points to ${uid}`);
      onRefresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to award star');
    } finally {
      setBusyKey('');
    }
  };

  const sampleSteps = Object.values(dailyWorkflows)[0] || [];

  const handleSavePatrolSchedule = async () => {
    setBusyKey('save-schedule');
    try {
      const schedule = sampleSteps.map((s, idx) => ({
        id: s.id,
        due_hm: draftTimes[s.id] || s.due_hm || ['08:00', '09:30', '11:30', '14:30', '17:00'][idx] || '17:00',
        title: s.title,
      }));
      await api.postRbac({
        action: 'update_patrol_schedule',
        schedule,
        grace_min: graceMin,
      });
      showToast('Daily ronda schedule saved.');
      setSchedOpen(false);
      onRefresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to save schedule');
    } finally {
      setBusyKey('');
    }
  };

  const handleExportReport = () => {
    if (onOpenEvidenceReport) {
      onOpenEvidenceReport();
      return;
    }
    const mode = openDailyComplianceReport({
      patrolDate,
      patrolGraceMin,
      users,
      dailyWorkflows,
      sensorsData,
      hazeData,
      tasks,
      accountability,
      complianceLogs,
      stockLogs,
    });
    showToast(
      mode === 'opened'
        ? 'Daily report opened for print / PDF.'
        : 'Daily report downloaded.'
    );
  };

  return (
    <div className="space-y-5">
      {/* Header Controls */}
      <div className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-5 shadow-xs space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-center gap-2.5 flex-wrap">
            <h2 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <ClipboardCheck className="w-4 h-4 text-teal-600" />
              Daily Ronda Schedule
            </h2>
            <span className="mono text-[11px] font-semibold px-2 py-0.5 rounded-md bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
              {patrolDate || 'Today'} · {patrolGraceMin}m grace
            </span>
          </div>
          <div className="flex items-center gap-2 flex-wrap">
            <button
              type="button"
              data-testid="export-daily-report-btn"
              onClick={handleExportReport}
              className="px-3.5 py-2 rounded-lg bg-teal-600 hover:bg-teal-700 text-white text-xs font-semibold flex items-center gap-1.5 cursor-pointer"
            >
              <Printer className="w-3.5 h-3.5" />
              Print Report
            </button>
            <button
              type="button"
              onClick={() => setSchedOpen((o) => !o)}
              className="px-3 py-2 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-200 text-xs font-semibold flex items-center gap-1.5 cursor-pointer"
            >
              <Clock className="w-3.5 h-3.5" />
              {schedOpen ? 'Close Times' : 'Edit Times'}
            </button>
            <button
              type="button"
              disabled={busyKey === 'reset-unit-ALL'}
              onClick={() => handleResetUnitRoutine('ALL')}
              className="px-3 py-2 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-200 text-xs font-semibold flex items-center gap-1.5 cursor-pointer"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              Reset All
            </button>
          </div>
        </div>

        {schedOpen && sampleSteps.length > 0 && (
          <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 space-y-3">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <div className="text-xs font-semibold text-slate-800 dark:text-slate-100">
                Checkpoint Times &amp; Grace Period
              </div>
              <div className="flex items-center gap-1.5 text-xs">
                <span className="text-slate-600 dark:text-slate-300">Grace:</span>
                {[5, 10, 15, 30].map((m) => (
                  <button
                    key={m}
                    type="button"
                    onClick={() => setGraceMin(m)}
                    className={`px-2.5 py-1 rounded-md mono font-semibold cursor-pointer ${
                      graceMin === m
                        ? 'bg-teal-600 text-white'
                        : 'bg-white dark:bg-slate-900 text-slate-700 dark:text-slate-200 border border-slate-200 dark:border-slate-700'
                    }`}
                  >
                    {m}m
                  </button>
                ))}
              </div>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-2.5">
              {sampleSteps.map((st, idx) => (
                <div
                  key={st.id}
                  className="p-2.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 space-y-1"
                >
                  <div className="mono text-[11px] font-bold text-teal-600 dark:text-teal-400">
                    {st.id}
                  </div>
                  <div className="text-[11px] text-slate-700 dark:text-slate-200 truncate">
                    {st.title}
                  </div>
                  <input
                    type="time"
                    value={
                      draftTimes[st.id] ||
                      st.due_hm ||
                      ['08:00', '09:30', '11:30', '14:30', '17:00'][idx] ||
                      '17:00'
                    }
                    onChange={(e) =>
                      setDraftTimes((d) => ({ ...d, [st.id]: e.target.value }))
                    }
                    className="w-full px-2 py-1 rounded-md border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white text-xs mono font-semibold"
                  />
                </div>
              ))}
            </div>
            <button
              type="button"
              disabled={busyKey === 'save-schedule'}
              onClick={handleSavePatrolSchedule}
              className="px-4 py-2 rounded-lg bg-teal-600 hover:bg-teal-700 text-white text-xs font-semibold cursor-pointer"
            >
              {busyKey === 'save-schedule' ? 'Saving...' : 'Save Schedule'}
            </button>
          </div>
        )}
      </div>

      {/* Worker Routine Cards */}
      {workers.length === 0 ? (
        <div className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-8 text-center text-xs text-slate-500">
          No field operators configured.
        </div>
      ) : (
        workers.map((w) => {
          const steps = dailyWorkflows[w.id] || [];
          const doneCnt = steps.filter((s) => s.done).length;
          const pct = steps.length ? Math.round((doneCnt / steps.length) * 100) : 0;
          const acct = accountability?.[w.id];

          return (
            <div
              key={w.id}
              className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-5 shadow-xs"
            >
              <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-3 pb-4 border-b border-slate-200 dark:border-slate-800">
                <div>
                  <div className="flex items-center gap-2 flex-wrap">
                    <h3 className="text-base font-bold text-slate-900 dark:text-white">
                      {w.id} · {cleanText(w.name)}
                    </h3>
                    <span className="mono text-xs font-semibold px-2.5 py-0.5 rounded-md bg-slate-100 dark:bg-slate-800 text-slate-800 dark:text-slate-200">
                      {doneCnt}/{steps.length} done ({pct}%)
                    </span>
                    <span className="inline-flex items-center gap-1 text-xs font-semibold px-2 py-0.5 rounded-md bg-amber-50 dark:bg-amber-950/50 text-amber-800 dark:text-amber-300">
                      <Award className="w-3.5 h-3.5" />
                      {acct?.rank_title || 'Active Patrol'} · {acct?.merit_points ?? 100} pts
                    </span>
                    <span className="inline-flex items-center gap-1 text-xs font-semibold px-2 py-0.5 rounded-md bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-200">
                      <Flame className="w-3.5 h-3.5 text-amber-500" />
                      {acct?.streak_days ?? 0}d · Trust {acct?.score ?? 100}%
                    </span>
                    {acct?.at_box_now ? (
                      <span className="inline-flex items-center gap-1 text-xs font-semibold px-2.5 py-0.5 rounded-md bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300">
                        <MapPin className="w-3 h-3" />
                        At Sensor Box ({acct.last_distance_m ?? 0}m)
                      </span>
                    ) : acct?.visited_box_today ? (
                      <span className="inline-flex items-center gap-1 text-xs font-semibold px-2.5 py-0.5 rounded-md bg-teal-50 dark:bg-teal-950/60 text-teal-700 dark:text-teal-300">
                        <CheckCircle2 className="w-3 h-3" />
                        Visited Box ({acct.last_at_box_time || 'Today'})
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 text-xs font-semibold px-2.5 py-0.5 rounded-md bg-rose-50 dark:bg-rose-950/60 text-rose-700 dark:text-rose-300">
                        <MapPin className="w-3 h-3" />
                        Not at Box Today ({acct?.last_distance_m ?? '?'}m)
                      </span>
                    )}
                  </div>
                  <div className="w-full max-w-xs h-1.5 rounded-full bg-slate-100 dark:bg-slate-800 mt-2.5 overflow-hidden">
                    <div
                      className="h-full bg-emerald-500 rounded-full transition-all"
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>

                <div className="flex items-center gap-2 flex-wrap">
                  <button
                    type="button"
                    data-testid={`award-star-btn-${w.id}`}
                    disabled={busyKey === `star-${w.id}`}
                    onClick={() => handleAwardStar(w.id)}
                    className="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold flex items-center gap-1.5 cursor-pointer"
                  >
                    <Star className="w-3.5 h-3.5 fill-white" />
                    Award +20 pts
                  </button>
                  <button
                    type="button"
                    disabled={busyKey === `remind-${w.id}`}
                    onClick={() => handleRemindWorker(w.id)}
                    className="px-3 py-1.5 rounded-lg bg-amber-50 dark:bg-amber-950/60 border border-amber-200 dark:border-amber-800 text-amber-800 dark:text-amber-200 text-xs font-semibold flex items-center gap-1.5 cursor-pointer"
                  >
                    <BellRing className="w-3.5 h-3.5" />
                    Nudge
                  </button>
                  <button
                    type="button"
                    disabled={busyKey === `reset-unit-${w.id}`}
                    onClick={() => handleResetUnitRoutine(w.id)}
                    className="px-3 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-200 text-xs font-semibold flex items-center gap-1.5 cursor-pointer"
                  >
                    <RotateCcw className="w-3.5 h-3.5" />
                    Reset
                  </button>
                </div>
              </div>

              <div className="space-y-2 mt-3.5">
                {steps.length === 0 ? (
                  <div className="py-6 text-xs text-slate-500">
                    Checklist initializes when {w.id} signs in.
                  </div>
                ) : (
                  steps.map((step, sIdx) => {
                    const imgs =
                      step.proof_imgs && step.proof_imgs.length > 0
                        ? step.proof_imgs
                        : step.proof_img
                          ? [step.proof_img]
                          : [];

                    const slotTheme = getRondaSlotTheme(step.id, sIdx);
                    const leftAccent = step.done
                      ? 'border-l-emerald-500'
                      : step.patrol_status === 'MISSED_REPORTED'
                        ? 'border-l-rose-500'
                        : slotTheme.leftBarClass;

                    return (
                      <div
                        key={step.id}
                        className={`p-3.5 rounded-xl border border-slate-200 dark:border-slate-800 border-l-4 ${leftAccent} bg-slate-50/60 dark:bg-slate-800/30 flex flex-col md:flex-row md:items-center justify-between gap-3`}
                      >
                        <div className="flex items-start gap-3">
                          <div
                            className={`w-8 h-8 rounded-lg flex items-center justify-center shrink-0 mt-0.5 ${
                              step.done
                                ? 'bg-emerald-50 dark:bg-emerald-950 text-emerald-600 dark:text-emerald-300'
                                : step.patrol_status === 'MISSED_REPORTED'
                                  ? 'bg-rose-50 dark:bg-rose-950 text-rose-600 dark:text-rose-300'
                                  : slotTheme.iconBgClass
                            }`}
                          >
                            {step.done ? (
                              <CheckCircle2 className="w-4 h-4" />
                            ) : (
                              <Clock className="w-4 h-4" />
                            )}
                          </div>
                          <div>
                            <div className="flex items-center gap-2 flex-wrap">
                              <span
                                className={`mono text-[11px] font-bold px-2 py-0.5 rounded-md border inline-flex items-center gap-1.5 ${slotTheme.pillClass}`}
                              >
                                <span className={`w-1.5 h-1.5 rounded-full ${slotTheme.dotClass}`} />
                                {step.id} · {step.time} · {slotTheme.period}
                              </span>
                              <span className="px-2 py-0.5 rounded-md text-[10px] font-semibold bg-slate-200/80 dark:bg-slate-800 text-slate-700 dark:text-slate-300">
                                {step.category}
                              </span>
                              {step.done && step.done_at ? (
                                <span className="text-xs font-semibold text-emerald-700 dark:text-emerald-300">
                                  Verified at {step.done_at}
                                </span>
                              ) : step.patrol_status === 'MISSED_REPORTED' ? (
                                <span className="px-2 py-0.5 rounded-md text-[10px] font-semibold bg-rose-600 text-white">
                                  Missed · HQ Notified{step.reported_hq_at ? ` (${step.reported_hq_at})` : ''}
                                </span>
                              ) : step.patrol_status === 'WARNING' ? (
                                <span className="px-2 py-0.5 rounded-md text-[10px] font-semibold bg-amber-400 text-slate-950">
                                  Due Now
                                </span>
                              ) : (
                                <span className="px-2 py-0.5 rounded-md text-[10px] font-semibold bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                                  Scheduled
                                </span>
                              )}
                            </div>
                            <div className="text-xs sm:text-sm font-semibold text-slate-900 dark:text-white mt-1">
                              {step.title}
                            </div>
                            {(step.reading_val || step.gps_stamp || step.offsite_reason) && (
                              <div className="flex flex-wrap items-center gap-2.5 mt-1.5 text-xs text-slate-600 dark:text-slate-300">
                                {step.reading_val && <span>Note: {step.reading_val}</span>}
                                {step.gps_stamp && (
                                  <span className="mono inline-flex items-center gap-1 text-teal-700 dark:text-teal-300">
                                    <MapPin className="w-3 h-3" />
                                    {step.gps_stamp}
                                    {step.distance_m !== undefined ? ` (${step.distance_m}m)` : ''}
                                  </span>
                                )}
                                {step.offsite_reason && (
                                  <span className="px-2 py-0.5 rounded-md bg-amber-50 text-amber-900 dark:bg-amber-950/60 dark:text-amber-200 border border-amber-200 dark:border-amber-800">
                                    Reason: {step.offsite_reason}
                                  </span>
                                )}
                              </div>
                            )}
                          </div>
                        </div>

                        <div className="flex items-center gap-2 shrink-0 pl-11 md:pl-0 flex-wrap">
                          {imgs.map((fn, idx) => (
                            <img
                              key={fn + idx}
                              src={`/static/evidence/${fn}`}
                              alt={`Proof ${idx + 1}`}
                              onClick={() =>
                                onInspectProof({
                                  id: `${step.id}-${idx}`,
                                  title: `${w.id} · ${step.title} (${idx + 1}/${imgs.length})`,
                                  timeLabel: step.done_at || step.time,
                                  dateLabel: 'Routine Verification',
                                  imageUrl: `/static/evidence/${fn}`,
                                  report: `Operator: ${w.id}\nNote: ${step.reading_val || 'N/A'}\nGPS: ${step.gps_stamp || 'N/A'}${step.offsite_reason ? `\nReason: ${step.offsite_reason}` : ''}`,
                                  deviceId: 'NODE-01',
                                  locationName: 'Sungai Tiram Sector',
                                  raw: { scene_img: fn, proof_imgs: imgs },
                                })
                              }
                              className="w-12 h-10 object-cover rounded-lg border border-slate-200 dark:border-slate-700 cursor-pointer hover:ring-2 hover:ring-teal-500"
                            />
                          ))}
                          {step.done && (
                            <button
                              type="button"
                              disabled={busyKey === `${w.id}-${step.id}`}
                              onClick={() => handleResetStep(w.id, step.id)}
                              className="px-2.5 py-1.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 text-xs font-semibold text-slate-700 dark:text-slate-200 flex items-center gap-1 cursor-pointer"
                            >
                              <RotateCcw className="w-3 h-3" />
                              Reset
                            </button>
                          )}
                        </div>
                      </div>
                    );
                  })
                )}
              </div>
            </div>
          );
        })
      )}

      {/* Off-Site Explanations Review */}
      <div
        data-testid="hq-location-reasons"
        className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-5 shadow-xs space-y-3"
      >
        <div>
          <h3 className="text-sm sm:text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <MapPin className="w-4 h-4 text-amber-500" />
            Off-Site Location Notes ({locationReasons.length})
          </h3>
          <p className="text-xs text-slate-600 dark:text-slate-400 mt-0.5">
            Explanations sent by operators working outside the 100m NODE-01 sensor box zone
          </p>
        </div>
        {locationReasons.length === 0 ? (
          <div className="text-xs text-slate-500 dark:text-slate-400 py-2">
            No off-site explanations submitted today.
          </div>
        ) : (
          <div className="space-y-2.5">
            {locationReasons.map((r) => (
              <div
                key={r.id}
                className="p-3.5 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800/40 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
              >
                <div className="min-w-0">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="mono text-xs font-bold text-slate-900 dark:text-white">
                      {r.user_id}
                    </span>
                    <span className="mono text-[11px] px-2 py-0.5 rounded-md bg-slate-200/80 dark:bg-slate-700 text-slate-800 dark:text-slate-200">
                      {r.distance_m}m from box
                    </span>
                    <span
                      className={`text-[11px] font-semibold px-2 py-0.5 rounded-md ${
                        r.hq_status === 'APPROVED'
                          ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300'
                          : r.hq_status === 'REJECTED'
                            ? 'bg-rose-50 text-rose-700 dark:bg-rose-950 dark:text-rose-300'
                            : 'bg-amber-50 text-amber-800 dark:bg-amber-950 dark:text-amber-300'
                      }`}
                    >
                      {r.hq_status}
                    </span>
                    <span className="mono text-[11px] text-slate-500 dark:text-slate-400">
                      {r.time}
                    </span>
                  </div>
                  <div className="text-xs font-medium text-slate-800 dark:text-slate-100 mt-1">
                    {r.reason}
                  </div>
                </div>
                {r.hq_status === 'PENDING' && (
                  <div className="flex items-center gap-2 shrink-0">
                    <button
                      type="button"
                      disabled={busyKey === `reason-${r.id}`}
                      onClick={() => handleReviewReason(r.id, 'APPROVED')}
                      className="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold cursor-pointer"
                    >
                      Approve
                    </button>
                    <button
                      type="button"
                      disabled={busyKey === `reason-${r.id}`}
                      onClick={() => handleReviewReason(r.id, 'REJECTED')}
                      className="px-3 py-1.5 rounded-lg bg-rose-600 hover:bg-rose-700 text-white text-xs font-semibold cursor-pointer"
                    >
                      Reject
                    </button>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
