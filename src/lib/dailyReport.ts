import { cleanText, getAndroidBridge, isAdminRole } from './api.ts';
import type {
  ComplianceLogItem,
  HazeResponse,
  MissionTask,
  RbacUser,
  RoutineStep,
  SensorsResponse,
  StockLog,
  WorkerAccountability,
} from '../types';

function esc(val: unknown): string {
  return String(val ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

export function dedupePhotos(items: Array<string | undefined | null>): string[] {
  const seen = new Set<string>();
  const out: string[] = [];
  for (const item of items) {
    const clean = String(item ?? '').trim();
    if (!clean || seen.has(clean)) continue;
    seen.add(clean);
    out.push(clean);
  }
  return out;
}

export function resolveEvidenceUrl(raw: string, origin = ''): string {
  const clean = String(raw ?? '').trim();
  if (!clean) return '';
  if (clean.startsWith('http://') || clean.startsWith('https://')) {
    return clean;
  }
  if (clean.startsWith('/')) {
    return origin ? `${origin}${clean}` : clean;
  }
  const encoded = encodeURIComponent(clean);
  return origin ? `${origin}/static/evidence/${encoded}` : `/static/evidence/${encoded}`;
}

function renderEvidenceThumbs(
  files: string[],
  origin: string,
  label?: string
): string {
  if (!files.length) return '';
  return files
    .slice(0, 4)
    .map((file) => {
      const url = resolveEvidenceUrl(file, origin);
      const badge = label ? `<span class="ev-tag">${esc(label)}</span>` : '';
      return `<a href="${esc(url)}" target="_blank" rel="noopener noreferrer" class="ev-link" title="${esc(file)}">${badge}<img src="${esc(url)}" alt="${esc(label || 'Evidence')} photo ${esc(file)}" class="thumb" /></a>`;
    })
    .join('');
}

export interface DailyComplianceReportParams {
  patrolDate?: string;
  patrolGraceMin: number;
  users: Record<string, RbacUser>;
  dailyWorkflows: Record<string, RoutineStep[]>;
  sensorsData?: SensorsResponse;
  hazeData?: HazeResponse;
  tasks?: MissionTask[];
  accountability?: Record<string, WorkerAccountability>;
  complianceLogs?: ComplianceLogItem[];
  stockLogs?: StockLog[];
  baseOrigin?: string;
}

export function buildDailyComplianceReportHtml({
  patrolDate,
  patrolGraceMin,
  users,
  dailyWorkflows,
  sensorsData,
  hazeData,
  tasks = [],
  accountability = {},
  complianceLogs = [],
  stockLogs = [],
  baseOrigin,
}: DailyComplianceReportParams): { html: string; dateStr: string } {
  const mytNow = new Date().toLocaleString('en-MY', {
    timeZone: 'Asia/Kuala_Lumpur',
    hour12: false,
  });
  const dateStr =
    patrolDate ||
    new Date().toLocaleDateString('en-CA', { timeZone: 'Asia/Kuala_Lumpur' });

  const workers = Object.values(users).filter((u) => !isAdminRole(u.role));
  const sensors = sensorsData?.sensors;
  const tel = sensorsData?.telemetry;
  const espState = sensorsData?.sensor_health?.esp32?.state || 'OFF';
  const origin =
    baseOrigin !== undefined
      ? baseOrigin
      : typeof window !== 'undefined'
        ? window.location.origin
        : '';

  let totalEmbeddedPhotos = 0;

  const workerSections = workers
    .map((w) => {
      const steps = dailyWorkflows[w.id] || [];
      const doneCnt = steps.filter((s) => s.done).length;
      const pct = steps.length ? Math.round((doneCnt / steps.length) * 100) : 0;
      const acct = accountability[w.id];
      const rows = steps
        .map((st) => {
          const statusText = st.done
            ? `VERIFIED (${esc(st.done_at || st.time)})`
            : st.reported_hq
              ? `MISSED · HQ REPORTED (${esc(st.reported_hq_at || 'Late')})`
              : st.warn_sent
                ? 'WARNING (Due)'
                : 'PENDING';
          const statusCls = st.done
            ? 'badge-ok'
            : st.reported_hq
              ? 'badge-crit'
              : st.warn_sent
                ? 'badge-warn'
                : 'badge-muted';
          const rondaPhotos = dedupePhotos([...(st.proof_imgs || []), st.proof_img]);
          totalEmbeddedPhotos += Math.min(3, rondaPhotos.length);
          const evidenceHtml = rondaPhotos.length
            ? `<div class="ev-wrap">${renderEvidenceThumbs(rondaPhotos.slice(0, 3), origin, 'Ronda')}</div>`
            : '—';
          return `
            <tr>
              <td class="mono">${esc(st.id)}</td>
              <td class="mono">${esc(st.time)}</td>
              <td>${esc(cleanText(st.title))}</td>
              <td><span class="badge ${statusCls}">${statusText}</span></td>
              <td>${esc(st.reading_val ? cleanText(st.reading_val) : '—')}</td>
              <td class="mono">${esc(st.gps_stamp || (st.distance_m != null ? `${st.distance_m}m` : '—'))}</td>
              <td>${evidenceHtml}</td>
            </tr>`;
        })
        .join('');

      return `
        <section class="card">
          <div class="card-head">
            <div>
              <strong>${esc(w.id)}</strong> · ${esc(cleanText(w.name))}
            </div>
            <div class="meta-pills">
              <span>Trust Score: <b>${acct?.score ?? 100}%</b></span>
              <span>Box Visit: <b>${acct?.visited_box_today ? `Yes (${esc(acct.last_at_box_time || 'On-site')})` : 'Not verified'}</b></span>
              <span>Ronda: <b>${doneCnt}/${steps.length} (${pct}%)</b></span>
              <span>Flags: <b>${acct?.flags_count ?? w.compliance_flags ?? 0}</b></span>
            </div>
          </div>
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>Schedule</th>
                <th>Checkpoint</th>
                <th>Status</th>
                <th>Field Note / Reading</th>
                <th>GPS Stamp</th>
                <th>Evidence</th>
              </tr>
            </thead>
            <tbody>${rows || '<tr><td colspan="7">No checkpoints configured.</td></tr>'}</tbody>
          </table>
        </section>`;
    })
    .join('');

  const logsRows = complianceLogs
    .slice(0, 20)
    .map(
      (l) => `
      <tr>
        <td class="mono">${esc(l.time)}</td>
        <td class="mono"><b>${esc(l.type)}</b></td>
        <td class="mono">${esc(l.user_id)}</td>
        <td>${esc(cleanText(l.detail))}</td>
      </tr>`
    )
    .join('');

  const missionRows = tasks
    .slice(0, 25)
    .map((t) => {
      const triggerPhotos = dedupePhotos([t.trigger_cctv_img, t.evidence_img]);
      const triggerSet = new Set(triggerPhotos);
      const proofPhotos = dedupePhotos([
        ...(t.completion_proof_imgs || []),
        t.completion_proof_img,
      ]).filter((p) => !triggerSet.has(p));

      totalEmbeddedPhotos +=
        Math.min(4, triggerPhotos.length) + Math.min(4, proofPhotos.length);

      const proofParts = [
        renderEvidenceThumbs(triggerPhotos, origin, 'CCTV'),
        renderEvidenceThumbs(proofPhotos, origin, 'Proof'),
      ].filter(Boolean);
      const proofHtml = proofParts.length
        ? `<div class="ev-wrap">${proofParts.join('')}</div>`
        : '—';

      const noteLines: string[] = [];
      if (t.worker_note || t.root_cause) {
        noteLines.push(esc(cleanText(t.worker_note || t.root_cause)));
      }
      if (t.parts_used && t.parts_used !== 'None') {
        noteLines.push(`<span class="sub-line">Parts: ${esc(cleanText(t.parts_used))}</span>`);
      }
      if (t.proof_hash) {
        noteLines.push(
          `<span class="sub-line mono">Hash: ${esc(t.proof_hash.slice(0, 10))}</span>`
        );
      }

      return `
      <tr>
        <td class="mono">${esc(t.task_id)}</td>
        <td class="mono">${esc(t.priority || 'HIGH')}</td>
        <td class="mono">${esc(t.status)}</td>
        <td>${esc(cleanText(t.title))}</td>
        <td class="mono">${esc(t.assigned_to || 'ALL')}</td>
        <td>${noteLines.length ? noteLines.join('<br/>') : '—'}</td>
        <td class="mono">${esc(t.completed_at || t.updated_at || t.created_at || '—')}</td>
        <td>${proofHtml}</td>
      </tr>`;
    })
    .join('');

  const galleryItems = (sensorsData?.gallery || []).slice(0, 16);
  const galleryCards = galleryItems
    .map((g) => {
      const photos = dedupePhotos([
        g.scene_img,
        g.crop_img,
        ...(g.proof_imgs || []),
      ]);
      totalEmbeddedPhotos += Math.min(4, photos.length);
      const timeLabel = g.full_time || [g.date_str, g.time_str].filter(Boolean).join(' ') || 'Recent';
      const titleText = cleanText(g.trigger || g.category || 'Telemetry Snapshot');
      const reportText = cleanText(g.report || '');
      return `
      <div class="ev-card">
        <div class="ev-card-head">
          <span class="badge badge-muted">${esc(g.category || 'CCTV')}</span>
          <span class="mono">${esc(timeLabel)}</span>
        </div>
        <div class="ev-card-title">${esc(titleText)}</div>
        <div class="ev-card-meta">${esc(g.device_id || 'NODE-01')} · ${esc(cleanText(g.location_name || 'Sungai Tiram Sector'))}</div>
        ${photos.length ? `<div class="ev-wrap">${renderEvidenceThumbs(photos, origin, 'CCTV')}</div>` : '<div class="sub">No image file attached</div>'}
        ${reportText ? `<div class="ev-card-report">${esc(reportText)}</div>` : ''}
      </div>`;
    })
    .join('');

  const refillWithProofs = stockLogs
    .filter((s) => Boolean(s.proof_img) || (s.proof_imgs && s.proof_imgs.length > 0))
    .slice(0, 20);
  const refillRows = refillWithProofs
    .map((s) => {
      const photos = dedupePhotos([...(s.proof_imgs || []), s.proof_img]);
      totalEmbeddedPhotos += Math.min(4, photos.length);
      const deltaLabel =
        typeof s.delta === 'number'
          ? `${s.delta > 0 ? '+' : ''}${s.delta}`
          : s.action || 'REFILL';
      const noteText = [s.action, s.reason, s.use_where]
        .filter(Boolean)
        .map((x) => cleanText(String(x)))
        .join(' · ');
      return `
      <tr>
        <td class="mono">${esc(s.time)}</td>
        <td class="mono">${esc(s.worker_id || s.actor_id || '—')}</td>
        <td><b>${esc(s.part_id)}</b> · ${esc(cleanText(s.part_name))}</td>
        <td class="mono">${esc(deltaLabel)}</td>
        <td>${esc(noteText || '—')}</td>
        <td><div class="ev-wrap">${renderEvidenceThumbs(photos, origin, 'Refill')}</div></td>
      </tr>`;
    })
    .join('');

  const html = `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>SmartRiver Daily Compliance & Evidence Report · ${esc(dateStr)}</title>
<style>
  * { box-sizing: border-box; }
  body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; color: #0f172a; background: #f8fafc; margin: 0; padding: 24px; font-size: 12px; line-height: 1.45; }
  .toolbar { max-width: 980px; margin: 0 auto 16px; display: flex; align-items: center; justify-content: space-between; gap: 12px; background: #0f172a; color: #fff; padding: 12px 16px; border-radius: 10px; }
  .toolbar button { background: #0d9488; color: #fff; border: 0; padding: 8px 16px; border-radius: 8px; font-weight: 700; cursor: pointer; font-size: 12px; }
  .sheet { max-width: 980px; margin: 0 auto; background: #fff; padding: 28px; border: 1px solid #cbd5e1; border-radius: 12px; }
  h1 { margin: 0; font-size: 19px; letter-spacing: -0.02em; }
  h2 { font-size: 13px; text-transform: uppercase; letter-spacing: 0.06em; color: #0f766e; margin: 22px 0 8px; border-bottom: 1.5px solid #e2e8f0; padding-bottom: 4px; }
  .sub { color: #475569; font-size: 11px; margin-top: 4px; }
  .sub-line { display: inline-block; font-size: 10.5px; color: #475569; margin-top: 2px; }
  .grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; margin-top: 10px; }
  .kpi { border: 1px solid #e2e8f0; border-radius: 8px; padding: 10px; background: #f8fafc; }
  .kpi-label { font-size: 10px; font-weight: 700; color: #64748b; text-transform: uppercase; }
  .kpi-val { font-size: 15px; font-weight: 800; margin-top: 2px; font-family: ui-monospace, SFMono-Regular, monospace; }
  .card { border: 1px solid #cbd5e1; border-radius: 8px; padding: 12px; margin-bottom: 12px; }
  .card-head { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; margin-bottom: 8px; font-size: 12.5px; }
  .meta-pills { display: flex; gap: 12px; flex-wrap: wrap; font-size: 11px; color: #334155; }
  table { width: 100%; border-collapse: collapse; font-size: 11px; }
  th, td { border: 1px solid #e2e8f0; padding: 6px 8px; text-align: left; vertical-align: top; }
  th { background: #f1f5f9; font-weight: 700; color: #334155; }
  .mono { font-family: ui-monospace, SFMono-Regular, monospace; }
  .badge { display: inline-block; padding: 2px 6px; border-radius: 4px; font-weight: 700; font-size: 10px; }
  .badge-ok { background: #dcfce7; color: #166534; }
  .badge-crit { background: #fee2e2; color: #991b1b; }
  .badge-warn { background: #fef3c7; color: #92400e; }
  .badge-muted { background: #f1f5f9; color: #475569; }
  .ev-wrap { display: flex; flex-wrap: wrap; gap: 6px; align-items: flex-start; }
  .ev-link { position: relative; display: inline-block; text-decoration: none; }
  .ev-tag { position: absolute; left: 3px; top: 3px; background: rgba(15, 23, 42, 0.78); color: #fff; font-size: 9px; font-weight: 700; padding: 1px 4px; border-radius: 3px; line-height: 1.2; }
  .thumb { width: 76px; height: 52px; object-fit: cover; border-radius: 4px; border: 1px solid #cbd5e1; display: block; background: #f1f5f9; }
  .evidence-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
  .ev-card { border: 1px solid #cbd5e1; border-radius: 8px; padding: 10px; background: #f8fafc; break-inside: avoid; }
  .ev-card-head { display: flex; justify-content: space-between; align-items: center; gap: 6px; margin-bottom: 4px; font-size: 10.5px; color: #475569; }
  .ev-card-title { font-weight: 700; font-size: 12px; color: #0f172a; }
  .ev-card-meta { font-size: 10.5px; color: #64748b; margin: 2px 0 6px; }
  .ev-card-report { font-size: 10.5px; color: #334155; margin-top: 6px; white-space: pre-line; }
  @media print {
    body { background: #fff; padding: 0; }
    .no-print { display: none !important; }
    .sheet { border: 0; padding: 0; max-width: 100%; }
  }
</style>
</head>
<body>
  <div class="toolbar no-print">
    <div><strong>SmartRiver Command</strong> · Daily Compliance &amp; Evidence Report (${esc(dateStr)})</div>
    <button type="button" onclick="window.print()">Print / Save as PDF</button>
  </div>
  <div class="sheet">
    <h1>SmartRiver Command — Daily Ronda &amp; Evidence Compliance Audit</h1>
    <div class="sub">
      Station: <b>NODE-01 · Sungai Tiram</b> &nbsp;|&nbsp;
      Patrol Date (MYT): <b>${esc(dateStr)}</b> &nbsp;|&nbsp;
      Grace Window: <b>${patrolGraceMin}m</b> &nbsp;|&nbsp;
      Evidence Photos Embedded: <b>${totalEmbeddedPhotos}</b> &nbsp;|&nbsp;
      Generated: <span class="mono">${esc(mytNow)}</span>
    </div>

    <h2>Live Station Telemetry Snapshot (ESP32 ${esc(espState)})</h2>
    <div class="grid">
      <div class="kpi"><div class="kpi-label">Temperature / RH</div><div class="kpi-val">${sensors ? Number(sensors.temperature).toFixed(1) : '—'}°C · ${sensors ? Math.round(sensors.humidity) : '—'}%</div></div>
      <div class="kpi"><div class="kpi-label">Gas MQ-2</div><div class="kpi-val">${sensors ? Math.round(sensors.gas_level) : '—'} PPM</div></div>
      <div class="kpi"><div class="kpi-label">Dust / AQI</div><div class="kpi-val">${sensors ? Number(sensors.dust_density).toFixed(3) : '—'} · AQI ${hazeData?.aqi ?? '—'}</div></div>
      <div class="kpi"><div class="kpi-label">Surface / Risk ERI</div><div class="kpi-val">${esc(tel?.river_color || 'NORMAL')} · ${tel ? Math.round(tel.risk_score) : '—'}%</div></div>
    </div>

    <h2>Field Unit Daily Ronda Checkpoints (WF-01 – WF-05)</h2>
    ${workerSections || '<p>No field workers registered.</p>'}

    <h2>Compliance &amp; Audit Flags (Latest 20)</h2>
    <table>
      <thead><tr><th>Time</th><th>Event Type</th><th>Unit</th><th>Detail</th></tr></thead>
      <tbody>${logsRows || '<tr><td colspan="4">No compliance alerts logged.</td></tr>'}</tbody>
    </table>

    <h2>Mission Dossiers &amp; Forensic Evidence</h2>
    <table>
      <thead><tr><th>ID</th><th>Prio</th><th>Status</th><th>Title</th><th>Unit</th><th>Note / Cause</th><th>Time</th><th>Photo Evidence</th></tr></thead>
      <tbody>${missionRows || '<tr><td colspan="8">No mission dossiers recorded.</td></tr>'}</tbody>
    </table>

    <h2>Station Forensic Evidence Gallery (CCTV &amp; Snapshots)</h2>
    ${galleryCards ? `<div class="evidence-grid">${galleryCards}</div>` : '<p class="sub">No forensic gallery snapshots recorded.</p>'}

    <h2>Stock &amp; Toolbox Refill Evidence</h2>
    <table>
      <thead><tr><th>Time</th><th>Worker</th><th>Part</th><th>Action / Delta</th><th>Detail</th><th>Photo Evidence</th></tr></thead>
      <tbody>${refillRows || '<tr><td colspan="6">No photo-verified stock or toolbox refills recorded.</td></tr>'}</tbody>
    </table>
  </div>
</body>
</html>`;

  return { html, dateStr };
}

export function downloadDailyComplianceReport(
  params: DailyComplianceReportParams
): string {
  const { html, dateStr } = buildDailyComplianceReportHtml(params);
  const filename = `SmartRiver_Evidence_Report_${dateStr}.html`;
  const bridge = getAndroidBridge();
  if (bridge?.saveTextFile?.(filename, 'text/html', html)) {
    return filename;
  }
  const blob = new Blob([html], { type: 'text/html;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  return filename;
}

export function openDailyComplianceReport(
  params: DailyComplianceReportParams
): 'opened' | 'downloaded' {
  const { html } = buildDailyComplianceReportHtml(params);
  const win = window.open('', '_blank', 'width=1020,height=820');
  if (win) {
    win.document.open();
    win.document.write(html);
    win.document.close();
    win.focus();
    return 'opened';
  }
  downloadDailyComplianceReport(params);
  return 'downloaded';
}
