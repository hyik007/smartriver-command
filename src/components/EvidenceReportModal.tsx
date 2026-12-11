import React, { useEffect, useMemo } from 'react';
import {
  ArrowLeft,
  Camera,
  CheckCircle2,
  ClipboardCheck,
  Download,
  FileText,
  Package,
  Printer,
  ShieldAlert,
} from 'lucide-react';
import { cleanText, isAdminRole } from '../lib/api';
import {
  dedupePhotos,
  downloadDailyComplianceReport,
  resolveEvidenceUrl,
  type DailyComplianceReportParams,
} from '../lib/dailyReport';

interface EvidenceReportModalProps {
  open: boolean;
  params: DailyComplianceReportParams | null;
  onClose: () => void;
  onInspectImage?: (url: string, title: string, subtitle?: string) => void;
  showToast?: (msg: string) => void;
}

export const EvidenceReportModal: React.FC<EvidenceReportModalProps> = ({
  open,
  params,
  onClose,
  onInspectImage,
  showToast,
}) => {
  useEffect(() => {
    if (!open) return;
    const onAfterPrint = () => {
      document.body.classList.remove('sr-printing-report');
    };
    window.addEventListener('afterprint', onAfterPrint);
    return () => {
      window.removeEventListener('afterprint', onAfterPrint);
      document.body.classList.remove('sr-printing-report');
    };
  }, [open]);

  const summary = useMemo(() => {
    if (!params) return null;
    const dateStr =
      params.patrolDate ||
      new Date().toLocaleDateString('en-CA', { timeZone: 'Asia/Kuala_Lumpur' });
    const mytNow = new Date().toLocaleString('en-MY', {
      timeZone: 'Asia/Kuala_Lumpur',
      hour12: false,
    });
    const workers = Object.values(params.users || {}).filter((u) => !isAdminRole(u.role));
    const tasks = params.tasks || [];
    const gallery = (params.sensorsData?.gallery || []).slice(0, 16);
    const refillLogs = (params.stockLogs || [])
      .filter((s) => Boolean(s.proof_img) || (s.proof_imgs && s.proof_imgs.length > 0))
      .slice(0, 20);

    let totalPhotos = 0;
    workers.forEach((w) => {
      const steps = params.dailyWorkflows?.[w.id] || [];
      steps.forEach((st) => {
        totalPhotos += Math.min(3, dedupePhotos([...(st.proof_imgs || []), st.proof_img]).length);
      });
    });
    tasks.slice(0, 25).forEach((t) => {
      const trig = dedupePhotos([t.trigger_cctv_img, t.evidence_img]);
      const trigSet = new Set(trig);
      const proof = dedupePhotos([...(t.completion_proof_imgs || []), t.completion_proof_img]).filter(
        (p) => !trigSet.has(p)
      );
      totalPhotos += Math.min(4, trig.length) + Math.min(4, proof.length);
    });
    gallery.forEach((g) => {
      totalPhotos += Math.min(4, dedupePhotos([g.scene_img, g.crop_img, ...(g.proof_imgs || [])]).length);
    });
    refillLogs.forEach((r) => {
      totalPhotos += Math.min(4, dedupePhotos([...(r.proof_imgs || []), r.proof_img]).length);
    });

    return {
      dateStr,
      mytNow,
      workers,
      tasks: tasks.slice(0, 25),
      gallery,
      refillLogs,
      totalPhotos,
    };
  }, [params]);

  if (!open || !params || !summary) return null;

  const sensors = params.sensorsData?.sensors;
  const tel = params.sensorsData?.telemetry;
  const espState = params.sensorsData?.sensor_health?.esp32?.state || 'OFF';
  const complianceLogs = (params.complianceLogs || []).slice(0, 20);

  const handlePrint = () => {
    document.body.classList.add('sr-printing-report');
    window.setTimeout(() => {
      try {
        window.print();
      } catch {
        showToast?.('Use Download to save HTML report on this device.');
      } finally {
        window.setTimeout(() => {
          document.body.classList.remove('sr-printing-report');
        }, 1500);
      }
    }, 60);
  };

  const handleDownload = () => {
    const filename = downloadDailyComplianceReport(params);
    showToast?.(`Downloaded ${filename}`);
  };

  const openPhoto = (rawFile: string, title: string, subtitle?: string) => {
    const url = resolveEvidenceUrl(rawFile);
    if (!url) return;
    if (onInspectImage) {
      onInspectImage(url, title, subtitle);
    } else {
      window.open(url, '_blank', 'noopener,noreferrer');
    }
  };

  return (
    <div
      data-testid="evidence-report-modal"
      role="dialog"
      aria-modal="true"
      aria-label="Daily Compliance and Evidence Report"
      className="sr-print-modal fixed inset-0 z-[60] bg-slate-100 dark:bg-slate-950 overflow-y-auto flex flex-col"
    >
      {/* Sticky Top Action Bar (hidden when printing) */}
      <div className="sr-no-print sticky top-0 z-20 bg-slate-900 text-white border-b border-slate-800 px-3 sm:px-6 py-2.5 pt-[calc(env(safe-area-inset-top,0px)+0.65rem)] shadow-md">
        <div className="max-w-5xl mx-auto flex items-center justify-between gap-2 flex-wrap">
          <div className="flex items-center gap-2 min-w-0">
            <button
              type="button"
              data-testid="evidence-report-back-btn"
              onClick={onClose}
              className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-white text-xs font-semibold inline-flex items-center gap-1.5 cursor-pointer shrink-0"
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              Back
            </button>
            <div className="min-w-0">
              <div className="text-xs sm:text-sm font-bold truncate">
                Evidence &amp; Compliance Report
              </div>
              <div className="mono text-[10px] text-slate-300 truncate">
                {summary.dateStr} · {summary.totalPhotos} photo{summary.totalPhotos === 1 ? '' : 's'} attached
              </div>
            </div>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <button
              type="button"
              data-testid="evidence-report-print-btn"
              onClick={handlePrint}
              className="px-3 py-1.5 rounded-lg bg-teal-600 hover:bg-teal-500 text-white text-xs font-semibold inline-flex items-center gap-1.5 cursor-pointer"
            >
              <Printer className="w-3.5 h-3.5" />
              Print / PDF
            </button>
            <button
              type="button"
              data-testid="evidence-report-download-btn"
              onClick={handleDownload}
              className="px-3 py-1.5 rounded-lg bg-white text-slate-900 hover:bg-slate-100 text-xs font-semibold inline-flex items-center gap-1.5 cursor-pointer"
            >
              <Download className="w-3.5 h-3.5" />
              Download
            </button>
          </div>
        </div>
      </div>

      {/* Printable Report Sheet */}
      <div className="flex-1 px-3 sm:px-6 py-4 sm:py-6 pb-20">
        <article className="sr-print-sheet max-w-5xl mx-auto bg-white text-slate-900 rounded-2xl border border-slate-200 shadow-sm p-4 sm:p-8 space-y-6">
          {/* Title & Metadata */}
          <header className="border-b border-slate-200 pb-4">
            <h1 className="text-lg sm:text-xl font-extrabold tracking-tight text-slate-900">
              SmartRiver Command — Daily Ronda &amp; Evidence Compliance Audit
            </h1>
            <div className="flex flex-wrap gap-x-4 gap-y-1 text-[11px] text-slate-600 mt-1.5">
              <span>
                Station: <b className="text-slate-900">NODE-01 · Sungai Tiram</b>
              </span>
              <span>
                Patrol Date (MYT): <b className="mono text-slate-900">{summary.dateStr}</b>
              </span>
              <span>
                Grace Window: <b className="mono text-slate-900">{params.patrolGraceMin}m</b>
              </span>
              <span>
                Evidence Photos: <b className="mono text-teal-700">{summary.totalPhotos}</b>
              </span>
              <span className="mono">Generated: {summary.mytNow}</span>
            </div>
          </header>

          {/* 1. Live Telemetry Snapshot */}
          <section className="space-y-2">
            <h2 className="text-xs font-bold uppercase tracking-wider text-teal-800 border-b border-slate-200 pb-1">
              Live Station Telemetry Snapshot (ESP32 {espState})
            </h2>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-2.5">
                <div className="text-[10px] font-bold uppercase text-slate-500">Temperature / RH</div>
                <div className="mono text-sm font-extrabold text-slate-900 mt-0.5">
                  {sensors ? Number(sensors.temperature).toFixed(1) : '—'}°C ·{' '}
                  {sensors ? Math.round(sensors.humidity) : '—'}%
                </div>
              </div>
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-2.5">
                <div className="text-[10px] font-bold uppercase text-slate-500">Gas MQ-2</div>
                <div className="mono text-sm font-extrabold text-slate-900 mt-0.5">
                  {sensors ? Math.round(sensors.gas_level) : '—'} PPM
                </div>
              </div>
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-2.5">
                <div className="text-[10px] font-bold uppercase text-slate-500">Dust / AQI</div>
                <div className="mono text-sm font-extrabold text-slate-900 mt-0.5">
                  {sensors ? Number(sensors.dust_density).toFixed(3) : '—'} · AQI{' '}
                  {params.hazeData?.aqi ?? '—'}
                </div>
              </div>
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-2.5">
                <div className="text-[10px] font-bold uppercase text-slate-500">Surface / Risk ERI</div>
                <div className="mono text-sm font-extrabold text-slate-900 mt-0.5">
                  {tel?.river_color || 'NORMAL'} · {tel ? Math.round(tel.risk_score) : '—'}%
                </div>
              </div>
            </div>
          </section>

          {/* 2. Work Order & Incident Reports with Per-Report Evidence Images */}
          <section className="space-y-3">
            <h2 className="text-xs font-bold uppercase tracking-wider text-teal-800 border-b border-slate-200 pb-1 flex items-center gap-1.5">
              <FileText className="w-3.5 h-3.5" />
              Mission / Incident Reports &amp; Photo Evidence ({summary.tasks.length})
            </h2>
            {summary.tasks.length === 0 ? (
              <p className="text-xs text-slate-500">No mission reports recorded.</p>
            ) : (
              <div className="space-y-3">
                {summary.tasks.map((t) => {
                  const triggerPhotos = dedupePhotos([t.trigger_cctv_img, t.evidence_img]);
                  const triggerSet = new Set(triggerPhotos);
                  const proofPhotos = dedupePhotos([
                    ...(t.completion_proof_imgs || []),
                    t.completion_proof_img,
                  ]).filter((p) => !triggerSet.has(p));

                  return (
                    <div
                      key={t.task_id}
                      className="rounded-xl border border-slate-200 bg-slate-50/70 p-3 space-y-2 break-inside-avoid"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-2 flex-wrap">
                          <span className="mono text-xs font-bold text-slate-900">{t.task_id}</span>
                          <span className="px-1.5 py-0.5 rounded bg-slate-200 text-slate-800 mono text-[10px] font-bold">
                            {t.priority || 'HIGH'}
                          </span>
                          <span className="px-1.5 py-0.5 rounded bg-teal-100 text-teal-800 mono text-[10px] font-bold">
                            {t.status}
                          </span>
                          <span className="text-xs font-bold text-slate-900">
                            {cleanText(t.title)}
                          </span>
                        </div>
                        <div className="mono text-[11px] text-slate-500">
                          {t.assigned_to || 'ALL'} · {t.completed_at || t.updated_at || t.created_at || '—'}
                        </div>
                      </div>

                      {(t.worker_note || t.root_cause || (t.parts_used && t.parts_used !== 'None') || t.proof_hash) && (
                        <div className="text-xs text-slate-700 space-y-0.5">
                          {(t.worker_note || t.root_cause) && (
                            <div>{cleanText(t.worker_note || t.root_cause)}</div>
                          )}
                          <div className="flex flex-wrap gap-3 text-[11px] text-slate-500">
                            {t.parts_used && t.parts_used !== 'None' && (
                              <span>Parts: {cleanText(t.parts_used)}</span>
                            )}
                            {t.proof_hash && (
                              <span className="mono">Hash: {t.proof_hash.slice(0, 12)}</span>
                            )}
                          </div>
                        </div>
                      )}

                      {/* Evidence Images Strip */}
                      {triggerPhotos.length > 0 || proofPhotos.length > 0 ? (
                        <div className="flex flex-wrap gap-2 pt-1">
                          {triggerPhotos.slice(0, 4).map((p) => {
                            const url = resolveEvidenceUrl(p);
                            return (
                              <button
                                key={`trig-${p}`}
                                type="button"
                                onClick={() => openPhoto(p, `${t.task_id} · CCTV Trigger`, cleanText(t.title))}
                                className="relative rounded-lg overflow-hidden border border-slate-300 bg-slate-900 cursor-pointer group"
                              >
                                <img
                                  src={url}
                                  alt={`${t.task_id} CCTV evidence`}
                                  className="w-24 h-16 object-cover group-hover:opacity-90"
                                />
                                <span className="absolute top-1 left-1 px-1 py-0.5 rounded bg-rose-700/90 text-white text-[9px] font-bold">
                                  CCTV
                                </span>
                              </button>
                            );
                          })}
                          {proofPhotos.slice(0, 4).map((p) => {
                            const url = resolveEvidenceUrl(p);
                            return (
                              <button
                                key={`proof-${p}`}
                                type="button"
                                onClick={() => openPhoto(p, `${t.task_id} · Field Proof`, cleanText(t.title))}
                                className="relative rounded-lg overflow-hidden border border-slate-300 bg-slate-900 cursor-pointer group"
                              >
                                <img
                                  src={url}
                                  alt={`${t.task_id} worker proof`}
                                  className="w-24 h-16 object-cover group-hover:opacity-90"
                                />
                                <span className="absolute top-1 left-1 px-1 py-0.5 rounded bg-emerald-700/90 text-white text-[9px] font-bold">
                                  Proof
                                </span>
                              </button>
                            );
                          })}
                        </div>
                      ) : (
                        <div className="text-[11px] text-slate-400 italic">
                          No evidence photo attached yet
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </section>

          {/* 3. Field Unit Daily Ronda Checkpoints */}
          <section className="space-y-3">
            <h2 className="text-xs font-bold uppercase tracking-wider text-teal-800 border-b border-slate-200 pb-1 flex items-center gap-1.5">
              <ClipboardCheck className="w-3.5 h-3.5" />
              Field Unit Daily Ronda Checkpoints (WF-01 – WF-05)
            </h2>
            {summary.workers.length === 0 ? (
              <p className="text-xs text-slate-500">No field workers registered.</p>
            ) : (
              summary.workers.map((w) => {
                const steps = params.dailyWorkflows?.[w.id] || [];
                const doneCnt = steps.filter((s) => s.done).length;
                const pct = steps.length ? Math.round((doneCnt / steps.length) * 100) : 0;
                const acct = params.accountability?.[w.id];
                return (
                  <div
                    key={w.id}
                    className="rounded-xl border border-slate-200 p-3 space-y-2 break-inside-avoid"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                      <div>
                        <strong className="mono">{w.id}</strong> · {cleanText(w.name)}
                      </div>
                      <div className="flex flex-wrap gap-3 text-[11px] text-slate-600">
                        <span>
                          Trust: <b>{acct?.score ?? 100}%</b>
                        </span>
                        <span>
                          Ronda: <b>{doneCnt}/{steps.length} ({pct}%)</b>
                        </span>
                        <span>
                          Flags: <b>{acct?.flags_count ?? w.compliance_flags ?? 0}</b>
                        </span>
                      </div>
                    </div>
                    <div className="overflow-x-auto">
                      <table className="w-full text-[11px] border-collapse">
                        <thead>
                          <tr className="bg-slate-100 text-slate-700">
                            <th className="border border-slate-200 px-2 py-1 text-left">ID</th>
                            <th className="border border-slate-200 px-2 py-1 text-left">Time</th>
                            <th className="border border-slate-200 px-2 py-1 text-left">Checkpoint</th>
                            <th className="border border-slate-200 px-2 py-1 text-left">Status</th>
                            <th className="border border-slate-200 px-2 py-1 text-left">Reading</th>
                            <th className="border border-slate-200 px-2 py-1 text-left">Evidence</th>
                          </tr>
                        </thead>
                        <tbody>
                          {steps.map((st) => {
                            const rondaPhotos = dedupePhotos([...(st.proof_imgs || []), st.proof_img]);
                            return (
                              <tr key={st.id}>
                                <td className="border border-slate-200 px-2 py-1 mono">{st.id}</td>
                                <td className="border border-slate-200 px-2 py-1 mono">{st.time}</td>
                                <td className="border border-slate-200 px-2 py-1">{cleanText(st.title)}</td>
                                <td className="border border-slate-200 px-2 py-1 font-semibold">
                                  {st.done
                                    ? `VERIFIED (${st.done_at || st.time})`
                                    : st.reported_hq
                                      ? 'MISSED'
                                      : 'PENDING'}
                                </td>
                                <td className="border border-slate-200 px-2 py-1">
                                  {st.reading_val ? cleanText(st.reading_val) : '—'}
                                </td>
                                <td className="border border-slate-200 px-2 py-1">
                                  {rondaPhotos.length > 0 ? (
                                    <div className="flex flex-wrap gap-1">
                                      {rondaPhotos.slice(0, 3).map((p) => (
                                        <button
                                          key={p}
                                          type="button"
                                          onClick={() => openPhoto(p, `${w.id} · ${st.id} Ronda Proof`, st.done_at || st.time)}
                                          className="cursor-pointer rounded overflow-hidden border border-slate-300"
                                        >
                                          <img
                                            src={resolveEvidenceUrl(p)}
                                            alt={`${st.id} proof`}
                                            className="w-16 h-11 object-cover block"
                                          />
                                        </button>
                                      ))}
                                    </div>
                                  ) : (
                                    '—'
                                  )}
                                </td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    </div>
                  </div>
                );
              })
            )}
          </section>

          {/* 4. Station Forensic Evidence Gallery */}
          <section className="space-y-3">
            <h2 className="text-xs font-bold uppercase tracking-wider text-teal-800 border-b border-slate-200 pb-1 flex items-center gap-1.5">
              <Camera className="w-3.5 h-3.5" />
              Station Forensic Evidence Gallery ({summary.gallery.length})
            </h2>
            {summary.gallery.length === 0 ? (
              <p className="text-xs text-slate-500">No forensic snapshots recorded.</p>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {summary.gallery.map((g, idx) => {
                  const photos = dedupePhotos([g.scene_img, g.crop_img, ...(g.proof_imgs || [])]);
                  const timeLabel =
                    g.full_time || [g.date_str, g.time_str].filter(Boolean).join(' ') || 'Recent';
                  const titleText = cleanText(g.trigger || g.category || 'Telemetry Snapshot');
                  return (
                    <div
                      key={String(g.id || idx)}
                      className="rounded-xl border border-slate-200 bg-slate-50 p-3 space-y-2 break-inside-avoid"
                    >
                      <div className="flex items-center justify-between gap-2 text-[10px]">
                        <span className="px-1.5 py-0.5 rounded bg-slate-200 text-slate-800 font-bold">
                          {g.category || 'CCTV'}
                        </span>
                        <span className="mono text-slate-500">{timeLabel}</span>
                      </div>
                      <div className="text-xs font-bold text-slate-900">{titleText}</div>
                      {photos.length > 0 && (
                        <div className="flex flex-wrap gap-2">
                          {photos.slice(0, 4).map((p) => (
                            <button
                              key={p}
                              type="button"
                              onClick={() => openPhoto(p, titleText, timeLabel)}
                              className="rounded-lg overflow-hidden border border-slate-300 bg-slate-900 cursor-pointer"
                            >
                              <img
                                src={resolveEvidenceUrl(p)}
                                alt={titleText}
                                className="w-28 h-20 object-cover block"
                              />
                            </button>
                          ))}
                        </div>
                      )}
                      {g.report && (
                        <div className="text-[11px] text-slate-600 whitespace-pre-line">
                          {cleanText(g.report)}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </section>

          {/* 5. Stock & Toolbox Refill Proofs + Compliance Alerts */}
          <section className="space-y-3">
            <h2 className="text-xs font-bold uppercase tracking-wider text-teal-800 border-b border-slate-200 pb-1 flex items-center gap-1.5">
              <Package className="w-3.5 h-3.5" />
              Stock &amp; Toolbox Refill Evidence ({summary.refillLogs.length})
            </h2>
            {summary.refillLogs.length === 0 ? (
              <p className="text-xs text-slate-500">No photo-verified refills recorded.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-[11px] border-collapse">
                  <thead>
                    <tr className="bg-slate-100 text-slate-700">
                      <th className="border border-slate-200 px-2 py-1 text-left">Time</th>
                      <th className="border border-slate-200 px-2 py-1 text-left">Worker</th>
                      <th className="border border-slate-200 px-2 py-1 text-left">Part</th>
                      <th className="border border-slate-200 px-2 py-1 text-left">Detail</th>
                      <th className="border border-slate-200 px-2 py-1 text-left">Evidence</th>
                    </tr>
                  </thead>
                  <tbody>
                    {summary.refillLogs.map((s, idx) => {
                      const photos = dedupePhotos([...(s.proof_imgs || []), s.proof_img]);
                      return (
                        <tr key={`${s.log_id || idx}-${s.time}`}>
                          <td className="border border-slate-200 px-2 py-1 mono">{s.time}</td>
                          <td className="border border-slate-200 px-2 py-1 mono">
                            {s.worker_id || s.actor_id || '—'}
                          </td>
                          <td className="border border-slate-200 px-2 py-1">
                            <b>{s.part_id}</b> · {cleanText(s.part_name)}
                          </td>
                          <td className="border border-slate-200 px-2 py-1">
                            {cleanText(s.reason || s.use_where || s.action || 'REFILL')}
                          </td>
                          <td className="border border-slate-200 px-2 py-1">
                            <div className="flex flex-wrap gap-1">
                              {photos.slice(0, 3).map((p) => (
                                <button
                                  key={p}
                                  type="button"
                                  onClick={() => openPhoto(p, `${s.part_id} Refill Proof`, s.time)}
                                  className="cursor-pointer rounded overflow-hidden border border-slate-300"
                                >
                                  <img
                                    src={resolveEvidenceUrl(p)}
                                    alt={`${s.part_id} refill`}
                                    className="w-16 h-11 object-cover block"
                                  />
                                </button>
                              ))}
                            </div>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </section>

          {complianceLogs.length > 0 && (
            <section className="space-y-2">
              <h2 className="text-xs font-bold uppercase tracking-wider text-teal-800 border-b border-slate-200 pb-1 flex items-center gap-1.5">
                <ShieldAlert className="w-3.5 h-3.5" />
                Compliance &amp; Audit Flags ({complianceLogs.length})
              </h2>
              <div className="overflow-x-auto">
                <table className="w-full text-[11px] border-collapse">
                  <thead>
                    <tr className="bg-slate-100 text-slate-700">
                      <th className="border border-slate-200 px-2 py-1 text-left">Time</th>
                      <th className="border border-slate-200 px-2 py-1 text-left">Type</th>
                      <th className="border border-slate-200 px-2 py-1 text-left">Unit</th>
                      <th className="border border-slate-200 px-2 py-1 text-left">Detail</th>
                    </tr>
                  </thead>
                  <tbody>
                    {complianceLogs.map((l, idx) => (
                      <tr key={`${l.time}-${idx}`}>
                        <td className="border border-slate-200 px-2 py-1 mono">{l.time}</td>
                        <td className="border border-slate-200 px-2 py-1 mono font-semibold">{l.type}</td>
                        <td className="border border-slate-200 px-2 py-1 mono">{l.user_id}</td>
                        <td className="border border-slate-200 px-2 py-1">{cleanText(l.detail)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          )}

          {/* Footer Verification */}
          <footer className="pt-3 border-t border-slate-200 flex items-center justify-between text-[11px] text-slate-500">
            <span className="inline-flex items-center gap-1 text-teal-700 font-semibold">
              <CheckCircle2 className="w-3.5 h-3.5" />
              SmartRiver Evidence Audit Verified
            </span>
            <span className="mono">{summary.dateStr}</span>
          </footer>
        </article>
      </div>
    </div>
  );
};
