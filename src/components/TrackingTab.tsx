import React, { useMemo, useState } from 'react';
import {
  BellRing,
  CheckCircle2,
  ClipboardCheck,
  Download,
  Eye,
  Link2,
  Lock,
  MapPin,
  Package,
  Printer,
  ShieldCheck,
  Wrench,
  XCircle,
} from 'lucide-react';
import { Button, SearchField, SegmentedControl } from 'glisse';
import { api, cleanText, isAdminRole } from '../lib/api';
import { openDailyComplianceReport } from '../lib/dailyReport';
import { SUNGAI_TIRAM_BOX } from '../lib/riverMap';
import type {
  AdminTabId,
  HazeResponse,
  MissionTask,
  NormalizedGalleryEntry,
  RbacState,
  SensorsResponse,
} from '../types';

interface TrackingTabProps {
  rbacData: RbacState;
  sensorsData: SensorsResponse;
  hazeData: HazeResponse;
  onInspectDossier: (task: MissionTask) => void;
  onInspectProof: (entry: NormalizedGalleryEntry) => void;
  onLocateWorker: (lat: number, lon: number, uid: string) => void;
  onSwitchTab: (tab: AdminTabId) => void;
  onOpenEvidenceReport?: () => void;
  onRefresh: () => void;
  showToast: (msg: string) => void;
}

type AuditCategory = 'ALL' | 'STOCK' | 'RONDA' | 'TASKS' | 'LOCATION' | 'FLAGS';
type TrackingSection = 'ledger' | 'operators' | 'reconciliation' | 'chain';

interface AuditRow {
  id: string;
  time: string;
  category: Exclude<AuditCategory, 'ALL'>;
  operator: string;
  title: string;
  detail: string;
  status: string;
  statusTone: 'emerald' | 'amber' | 'rose' | 'sky' | 'slate';
  proofImgs: string[];
  taskRef?: MissionTask;
  locationReasonId?: string;
  locationStatus?: string;
  lat?: number;
  lon?: number;
}

function csvCell(val: unknown): string {
  const s = String(val ?? '').replace(/"/g, '""');
  return `"${s}"`;
}

export const TrackingTab: React.FC<TrackingTabProps> = ({
  rbacData,
  sensorsData,
  hazeData,
  onInspectDossier,
  onInspectProof,
  onLocateWorker,
  onSwitchTab,
  onOpenEvidenceReport,
  onRefresh,
  showToast,
}) => {
  const [section, setSection] = useState<TrackingSection>('ledger');
  const [filter, setFilter] = useState<AuditCategory>('ALL');
  const [operatorFilter, setOperatorFilter] = useState<string>('ALL');
  const [search, setSearch] = useState('');
  const [busyKey, setBusyKey] = useState('');
  const [verifiedChain, setVerifiedChain] = useState<{
    valid: boolean;
    count: number;
    head_hash: string;
    broken_seq: number | null;
  } | null>(null);

  const policy = rbacData.security_policy;
  const boxRadius = policy?.box_radius_m ?? 100;
  const graceMin = policy?.patrol_grace_min ?? 15;
  const auditChain = rbacData.audit_chain || [];
  const chainStatus = verifiedChain || rbacData.audit_chain_status || null;

  const workers = useMemo(
    () => Object.values(rbacData.users || {}).filter((u) => !isAdminRole(u.role)),
    [rbacData.users]
  );

  const accMap = rbacData.accountability || {};
  const inventory = rbacData.inventory || [];
  const stockLogs = rbacData.stock_logs || [];
  const tasks = rbacData.tasks || [];
  const complianceLogs = rbacData.compliance_logs || [];
  const locationReasons = rbacData.location_reasons || [];
  const dailyWorkflows = rbacData.daily_workflows || {};
  const workerToolboxes = rbacData.worker_toolboxes || {};

  // Aggregate live operational metrics
  const visitedBoxCount = workers.filter((w) => accMap[w.id]?.visited_box_today).length;
  const pendingReasons = locationReasons.filter((r) => r.hq_status === 'PENDING').length;

  let rondaDone = 0;
  let rondaTotal = 0;
  let rondaMissed = 0;
  Object.values(dailyWorkflows).forEach((steps) => {
    steps.forEach((st) => {
      rondaTotal += 1;
      if (st.done) rondaDone += 1;
      if (st.patrol_status === 'MISSED_REPORTED' || st.reported_hq) rondaMissed += 1;
    });
  });

  // Exact Stock Reconciliation: WH + Sum(Worker Toolboxes) == Total
  const reconciliationRows = useMemo(() => {
    return inventory.map((item) => {
      const whQty = Number(item.warehouse_qty ?? item.qty ?? 0);
      const perWorker = workers.map((w) => {
        const entry = workerToolboxes[w.id]?.items?.[item.part_id];
        return {
          workerId: w.id,
          qty: Number(entry?.qty ?? 0),
          par: Number(entry?.par ?? item.van_par_qty ?? 0),
        };
      });
      const tbSum = perWorker.reduce((s, r) => s + r.qty, 0);
      const parSum = perWorker.reduce((s, r) => s + r.par, 0);
      const expectedTotal = whQty + tbSum;
      const recordedTotal = Number(item.qty ?? expectedTotal);
      const balanced = expectedTotal === recordedTotal;
      const lastLog = stockLogs.find((l) => l.part_id === item.part_id) || null;
      return {
        item,
        whQty,
        tbSum,
        parSum,
        perWorker,
        expectedTotal,
        recordedTotal,
        balanced,
        lastLog,
      };
    });
  }, [inventory, workers, workerToolboxes, stockLogs]);

  const allStockBalanced = reconciliationRows.every((r) => r.balanced);
  const warehouseUnits = reconciliationRows.reduce((s, r) => s + r.whQty, 0);
  const toolboxUnits = reconciliationRows.reduce((s, r) => s + r.tbSum, 0);

  const totalVerifiedPhotos = useMemo(() => {
    let n = 0;
    tasks.forEach((t) => {
      const arr = t.completion_proof_imgs?.length
        ? t.completion_proof_imgs
        : t.completion_proof_img
          ? [t.completion_proof_img]
          : [];
      n += arr.length;
    });
    Object.values(dailyWorkflows).forEach((steps) => {
      steps.forEach((st) => {
        const arr = st.proof_imgs?.length
          ? st.proof_imgs
          : st.proof_img
            ? [st.proof_img]
            : [];
        n += arr.length;
      });
    });
    stockLogs.forEach((l) => {
      const arr = l.proof_imgs?.length ? l.proof_imgs : l.proof_img ? [l.proof_img] : [];
      n += arr.length;
    });
    return n;
  }, [tasks, dailyWorkflows, stockLogs]);

  const rows = useMemo<AuditRow[]>(() => {
    const out: AuditRow[] = [];

    stockLogs.forEach((log, idx) => {
      const imgs = log.proof_imgs?.length
        ? log.proof_imgs
        : log.proof_img
          ? [log.proof_img]
          : [];
      const deltaStr =
        typeof log.delta === 'number'
          ? log.delta >= 0
            ? `+${log.delta}`
            : String(log.delta)
          : '';
      out.push({
        id: `stk-${log.log_id || idx}`,
        time: log.time || '--:--',
        category: 'STOCK',
        operator: log.worker_id || 'HQ-ADMIN-01',
        title: `${log.part_id} ${deltaStr} · ${log.stock_source || 'Warehouse'}`,
        detail: `${log.reason || log.action || cleanText(log.part_name)} · WH ${
          log.warehouse_remaining ?? '—'
        } · TB ${log.van_remaining ?? '—'} · Total ${log.remaining}`,
        status: imgs.length > 0 ? `${imgs.length} Photo Verified` : 'No Photo',
        statusTone: imgs.length > 0 ? 'emerald' : 'amber',
        proofImgs: imgs,
      });
    });

    Object.entries(dailyWorkflows).forEach(([uid, steps]) => {
      steps.forEach((st) => {
        if (!st.done && st.patrol_status !== 'MISSED_REPORTED' && st.patrol_status !== 'WARNING') {
          return;
        }
        const imgs = st.proof_imgs?.length ? st.proof_imgs : st.proof_img ? [st.proof_img] : [];
        const isDone = Boolean(st.done);
        out.push({
          id: `ronda-${uid}-${st.id}`,
          time: st.done_at || st.reported_hq_at || st.due_hm || st.time || '--:--',
          category: 'RONDA',
          operator: uid,
          title: `${st.id} (${st.time}) · ${cleanText(st.title)}`,
          detail: isDone
            ? `Verified ${st.on_time ? 'On-Time' : 'Late'} · ${
                typeof st.distance_m === 'number' ? `${Math.round(st.distance_m)}m from Box` : 'GPS logged'
              }${st.reading_val ? ` · Reading: ${st.reading_val}` : ''}${
                st.offsite_reason ? ` · Reason: ${st.offsite_reason}` : ''
              }`
            : st.patrol_status === 'MISSED_REPORTED'
              ? `Missed fixed slot (${st.time}) · Escalated to HQ`
              : `Past slot time (${st.time}) · Grace window active`,
          status: isDone
            ? st.on_time
              ? 'On-Time'
              : 'Completed Late'
            : st.patrol_status === 'MISSED_REPORTED'
              ? 'Missed · HQ Alert'
              : 'Grace Warning',
          statusTone: isDone ? (st.on_time ? 'emerald' : 'amber') : 'rose',
          proofImgs: imgs,
        });
      });
    });

    tasks.forEach((t) => {
      const imgs = t.completion_proof_imgs?.length
        ? t.completion_proof_imgs
        : t.completion_proof_img
          ? [t.completion_proof_img]
          : [];
      const sopDone = (t.sop_steps || []).filter((s) => s.done).length;
      const sopTotal = (t.sop_steps || []).length;
      out.push({
        id: `task-${t.task_id}`,
        time: t.completed_at || t.updated_at || t.created_at || '--:--',
        category: 'TASKS',
        operator: t.assigned_to || 'Unassigned',
        title: `${t.task_id} · ${cleanText(t.title)}`,
        detail: `SOP ${sopDone}/${sopTotal} · ${
          typeof t.completed_distance_m === 'number'
            ? `${Math.round(t.completed_distance_m)}m from target`
            : cleanText(t.location || 'NODE-01 Box')
        }${t.parts_used && t.parts_used !== 'None' ? ` · Part: ${t.parts_used}` : ''}${
          t.worker_note ? ` · Note: ${cleanText(t.worker_note)}` : ''
        }`,
        status: t.status,
        statusTone:
          t.status === 'COMPLETED'
            ? 'emerald'
            : t.status === 'IN_PROGRESS'
              ? 'sky'
              : 'amber',
        proofImgs: imgs,
        taskRef: t,
      });
    });

    locationReasons.forEach((lr) => {
      out.push({
        id: `loc-${lr.id}`,
        time: lr.time || '--:--',
        category: 'LOCATION',
        operator: lr.user_id,
        title: `Off-Site Explanation (${
          typeof lr.distance_m === 'number' ? `${Math.round(lr.distance_m)}m from Box` : 'Offsite'
        })`,
        detail: `"${lr.reason}"${lr.hq_note ? ` · HQ Note: ${lr.hq_note}` : ''}`,
        status: lr.hq_status || 'PENDING',
        statusTone:
          lr.hq_status === 'APPROVED'
            ? 'emerald'
            : lr.hq_status === 'REJECTED'
              ? 'rose'
              : 'amber',
        proofImgs: [],
        locationReasonId: lr.id,
        locationStatus: lr.hq_status,
        lat: lr.lat,
        lon: lr.lon,
      });
    });

    complianceLogs.forEach((cl, idx) => {
      out.push({
        id: `flag-${idx}-${cl.time}`,
        time: cl.time || '--:--',
        category: 'FLAGS',
        operator: cl.user_id,
        title: cl.type.replace(/_/g, ' '),
        detail: cl.detail,
        status: cl.type === 'HQ_FLAGS_RESOLVED' ? 'Resolved' : 'Audit Flag',
        statusTone: cl.type === 'HQ_FLAGS_RESOLVED' ? 'emerald' : 'rose',
        proofImgs: [],
      });
    });

    return out;
  }, [stockLogs, dailyWorkflows, tasks, locationReasons, complianceLogs]);

  const operatorIds = useMemo(() => {
    const s = new Set<string>();
    workers.forEach((w) => s.add(w.id));
    s.add('HQ-ADMIN-01');
    return Array.from(s);
  }, [workers]);

  const filteredRows = useMemo(() => {
    return rows.filter((r) => {
      if (filter !== 'ALL' && r.category !== filter) return false;
      if (operatorFilter !== 'ALL' && r.operator !== operatorFilter) return false;
      if (search.trim()) {
        const hay = `${r.time} ${r.category} ${r.operator} ${r.title} ${r.detail} ${r.status}`.toLowerCase();
        if (!hay.includes(search.toLowerCase())) return false;
      }
      return true;
    });
  }, [rows, filter, operatorFilter, search]);

  const handleReviewReason = async (reasonId: string, decision: 'APPROVED' | 'REJECTED') => {
    setBusyKey(reasonId);
    try {
      await api.postRbac({
        action: 'review_location_reason',
        reason_id: reasonId,
        decision,
        hq_note:
          decision === 'APPROVED'
            ? 'Verified & accepted by HQ Audit'
            : 'Rejected — return to NODE-01 Sensor Box',
      });
      showToast(`Location reason marked ${decision}`);
      onRefresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Review failed');
    } finally {
      setBusyKey('');
    }
  };

  const handleResolveWorkerFlags = async (workerId: string) => {
    setBusyKey(`flags-${workerId}`);
    try {
      await api.postRbac({
        action: 'resolve_worker_flags',
        worker_id: workerId,
        note: 'Reviewed in HQ Tracking Ledger and cleared',
      });
      showToast(`Cleared compliance flags for ${workerId}`);
      onRefresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to clear flags');
    } finally {
      setBusyKey('');
    }
  };

  const handleVerifyChain = async () => {
    setBusyKey('verify-chain');
    try {
      const res = await api.postRbac<{
        ok: boolean;
        valid: boolean;
        count: number;
        head_hash: string;
        broken_seq: number | null;
      }>({ action: 'verify_audit_chain' });
      setVerifiedChain({
        valid: Boolean(res.valid),
        count: Number(res.count || 0),
        head_hash: String(res.head_hash || ''),
        broken_seq: res.broken_seq ?? null,
      });
      showToast(
        res.valid
          ? `Audit chain verified: ${res.count}/${res.count} SHA-256 hashes valid`
          : `Integrity fault detected at seq #${res.broken_seq}`
      );
      onRefresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Chain verification failed');
    } finally {
      setBusyKey('');
    }
  };

  const handleVerifyTaskHq = async (taskId: string) => {
    setBusyKey(`verify-${taskId}`);
    try {
      await api.postRbac({
        action: 'verify_task_hq',
        task_id: taskId,
        note: 'HQ Audit Sign-Off',
      });
      showToast(`Work order ${taskId} HQ Verified`);
      onRefresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Verification failed');
    } finally {
      setBusyKey('');
    }
  };

  const handleNudgeWorker = async (workerId: string) => {
    setBusyKey(`nudge-${workerId}`);
    try {
      await api.postRbac({
        action: 'remind_worker',
        worker_id: workerId,
        message: 'HQ Audit Check: Verify position near NODE-01 Box and complete pending checkpoints.',
      });
      showToast(`Audit check reminder sent to ${workerId}`);
      onRefresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to send reminder');
    } finally {
      setBusyKey('');
    }
  };

  const handleExportCsv = () => {
    const header = ['Time', 'Category', 'Operator', 'Event', 'Detail', 'Status', 'ProofPhotos'];
    const lines = [
      header.map(csvCell).join(','),
      ...filteredRows.map((r) =>
        [
          r.time,
          r.category,
          r.operator,
          r.title,
          r.detail,
          r.status,
          r.proofImgs.join('; '),
        ]
          .map(csvCell)
          .join(',')
      ),
    ];
    const blob = new Blob([lines.join('\r\n')], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `SmartRiver_Audit_Ledger_${rbacData.patrol_date || 'export'}.csv`;
    a.click();
    URL.revokeObjectURL(url);
    showToast(`Exported ${filteredRows.length} audit rows to CSV.`);
  };

  const handleExportAudit = () => {
    if (onOpenEvidenceReport) {
      onOpenEvidenceReport();
      return;
    }
    openDailyComplianceReport({
      patrolDate: rbacData.patrol_date,
      patrolGraceMin: graceMin,
      users: rbacData.users || {},
      dailyWorkflows,
      sensorsData,
      hazeData,
      tasks,
      accountability: accMap,
      complianceLogs,
      stockLogs,
    });
  };

  const badgeToneClass = (tone: AuditRow['statusTone']) => {
    if (tone === 'emerald') return 'bg-emerald-50 text-emerald-700 border-emerald-200';
    if (tone === 'amber') return 'bg-amber-50 text-amber-800 border-amber-200';
    if (tone === 'rose') return 'bg-rose-50 text-rose-700 border-rose-200';
    if (tone === 'sky') return 'bg-sky-50 text-sky-700 border-sky-200';
    return 'bg-slate-100 text-slate-700 border-slate-200';
  };

  const catBadgeClass = (cat: AuditRow['category']) => {
    if (cat === 'STOCK') return 'bg-teal-50 text-teal-700';
    if (cat === 'RONDA') return 'bg-sky-50 text-sky-700';
    if (cat === 'TASKS') return 'bg-indigo-50 text-indigo-700';
    if (cat === 'LOCATION') return 'bg-amber-50 text-amber-800';
    return 'bg-rose-50 text-rose-700';
  };

  return (
    <div data-testid="tracking-audit-tab" className="space-y-5">
      {/* Top Operational Header */}
      <div className="rounded-2xl bg-white border border-slate-200 p-4 sm:p-5 shadow-xs flex flex-col lg:flex-row lg:items-center justify-between gap-3">
        <div className="flex items-center gap-2.5 flex-wrap">
          <ShieldCheck className="w-5 h-5 text-teal-600" />
          <h1 className="text-base font-bold text-slate-900">
            Tracking &amp; Audit
          </h1>
          <span className="mono text-[11px] font-semibold px-2 py-0.5 rounded-md bg-slate-100 text-slate-700">
            NODE-01 · {boxRadius}m · PBKDF2 + Bearer RBAC
          </span>
          {chainStatus && (
            <span
              className={`mono text-[11px] font-bold px-2 py-0.5 rounded-md border ${
                chainStatus.valid
                  ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                  : 'bg-rose-50 text-rose-700 border-rose-200'
              }`}
            >
              {chainStatus.valid ? `SHA-256 Chain OK (${chainStatus.count})` : 'Chain Fault'}
            </span>
          )}
        </div>
        <div className="flex items-center gap-2 flex-wrap shrink-0">
          <Button
            variant="filled"
            size="sm"
            data-testid="verify-audit-chain-btn"
            loading={busyKey === 'verify-chain'}
            icon={<Lock className="w-3.5 h-3.5" />}
            onClick={handleVerifyChain}
          >
            Verify Chain
          </Button>
          <Button
            size="sm"
            data-testid="tracking-export-csv-btn"
            icon={<Download className="w-3.5 h-3.5" />}
            onClick={handleExportCsv}
          >
            Export CSV
          </Button>
          <Button
            size="sm"
            icon={<Printer className="w-3.5 h-3.5" />}
            onClick={handleExportAudit}
          >
            Print Report
          </Button>
        </div>
      </div>

      {/* 4 Live Integrity KPIs */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3.5">
        <div className="rounded-xl bg-white border border-slate-200 p-4 shadow-xs">
          <div className="text-xs font-medium text-slate-500 flex items-center gap-1.5">
            <MapPin className="w-3.5 h-3.5 text-teal-600" />
            Box 01 ({boxRadius}m)
          </div>
          <div className="mono text-xl font-bold text-slate-900 mt-1">
            {visitedBoxCount}/{workers.length} visited
          </div>
          <div className="text-[11px] text-slate-500 mt-0.5">
            {pendingReasons} pending reviews
          </div>
        </div>

        <div className="rounded-xl bg-white border border-slate-200 p-4 shadow-xs">
          <div className="text-xs font-medium text-slate-500 flex items-center gap-1.5">
            <ClipboardCheck className="w-3.5 h-3.5 text-sky-600" />
            Rondas &amp; Work Orders
          </div>
          <div className="mono text-xl font-bold text-slate-900 mt-1">
            {rondaDone}/{rondaTotal} · {tasks.filter((t) => t.status === 'COMPLETED' || t.status === 'VERIFIED').length}/{tasks.length}
          </div>
          <div className="text-[11px] text-slate-500 mt-0.5">
            {tasks.filter((t) => t.status === 'VERIFIED').length} HQ verified · {rondaMissed} escalated
          </div>
        </div>

        <div className="rounded-xl bg-white border border-slate-200 p-4 shadow-xs">
          <div className="text-xs font-medium text-slate-500 flex items-center gap-1.5">
            <Package className="w-3.5 h-3.5 text-emerald-600" />
            Stock Balance
          </div>
          <div className="mono text-xl font-bold text-emerald-700 mt-1">
            {allStockBalanced ? 'Reconciled' : 'Mismatch'}
          </div>
          <div className="mono text-[11px] text-slate-500 mt-0.5">
            WH {warehouseUnits} + TB {toolboxUnits} = {warehouseUnits + toolboxUnits}
          </div>
        </div>

        <div className="rounded-xl bg-white border border-slate-200 p-4 shadow-xs">
          <div className="text-xs font-medium text-slate-500 flex items-center gap-1.5">
            <Link2 className="w-3.5 h-3.5 text-violet-600" />
            Audit Chain &amp; Photos
          </div>
          <div className="mono text-xl font-bold text-slate-900 mt-1">
            {chainStatus?.count ?? auditChain.length} links · {totalVerifiedPhotos} img
          </div>
          <div className="mono text-[11px] text-slate-500 mt-0.5 truncate">
            {chainStatus?.head_hash ? `Head ${chainStatus.head_hash.slice(0, 12)}` : 'SHA-256 active'}
          </div>
        </div>
      </div>

      {/* 4 Working Glisse Sub-Tabs */}
      <div className="flex overflow-x-auto">
        <SegmentedControl
          aria-label="Tracking section"
          size="md"
          value={section}
          onValueChange={(v) => setSection(v as TrackingSection)}
          items={[
            { value: 'ledger', label: `Audit (${rows.length})` },
            { value: 'operators', label: `Operators (${workers.length})` },
            { value: 'reconciliation', label: `Stock (${inventory.length})` },
            { value: 'chain', label: `Chain (${chainStatus?.count ?? auditChain.length})` },
          ]}
          className="sr-seg-4"
        />
      </div>

      {/* VIEW 1: ACTIONABLE AUDIT TRAIL */}
      {section === 'ledger' && (
        <div className="rounded-2xl bg-white border border-slate-200 shadow-xs overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-100 space-y-3">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
              <div className="flex items-center gap-1.5 flex-wrap">
                {(['ALL', 'STOCK', 'RONDA', 'TASKS', 'LOCATION', 'FLAGS'] as const).map((cat) => {
                  const count =
                    cat === 'ALL' ? rows.length : rows.filter((r) => r.category === cat).length;
                  const active = filter === cat;
                  return (
                    <button
                      key={cat}
                      type="button"
                      onClick={() => setFilter(cat)}
                      className={`px-2.5 py-1 rounded-lg text-xs font-semibold cursor-pointer transition ${
                        active
                          ? 'bg-slate-900 text-white'
                          : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                      }`}
                    >
                      {cat} ({count})
                    </button>
                  );
                })}
              </div>
              <div className="flex items-center gap-2 flex-wrap">
                <select
                  value={operatorFilter}
                  onChange={(e) => setOperatorFilter(e.target.value)}
                  aria-label="Filter by operator"
                  className="px-2.5 py-1.5 rounded-lg border border-slate-300 bg-white text-slate-800 text-xs font-semibold"
                >
                  <option value="ALL">All Operators</option>
                  {operatorIds.map((oid) => (
                    <option key={oid} value={oid}>
                      {oid}
                    </option>
                  ))}
                </select>
                <div className="w-52">
                  <SearchField
                    aria-label="Search audit records"
                    size="sm"
                    value={search}
                    onValueChange={setSearch}
                    placeholder="Search task, part, note..."
                    className="w-full"
                  />
                </div>
              </div>
            </div>
          </div>

          <div className="divide-y divide-slate-100 max-h-[560px] overflow-y-auto">
            {filteredRows.length === 0 ? (
              <div className="p-8 text-center text-xs text-slate-500">
                No audit records match the current filter.
              </div>
            ) : (
              filteredRows.slice(0, 80).map((row) => (
                <div
                  key={row.id}
                  className="px-5 py-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-3 hover:bg-slate-50/80 transition"
                >
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="mono text-[11px] font-semibold text-slate-500">
                        {row.time}
                      </span>
                      <span
                        className={`text-[10px] font-bold px-2 py-0.5 rounded uppercase ${catBadgeClass(
                          row.category
                        )}`}
                      >
                        {row.category}
                      </span>
                      <span className="mono text-xs font-bold text-slate-900">{row.operator}</span>
                      <span
                        className={`text-[10px] font-semibold px-2 py-0.5 rounded-full border ${badgeToneClass(
                          row.statusTone
                        )}`}
                      >
                        {row.status}
                      </span>
                    </div>
                    <div className="text-xs font-semibold text-slate-900 mt-1">{row.title}</div>
                    <div className="text-xs text-slate-600 mt-0.5 break-words">{row.detail}</div>
                  </div>

                  <div className="flex items-center gap-2 shrink-0 flex-wrap">
                    {row.taskRef && (
                      <>
                        <button
                          type="button"
                          onClick={() => onInspectDossier(row.taskRef!)}
                          className="px-2.5 py-1.5 rounded-lg bg-white hover:bg-slate-100 border border-slate-300 text-slate-800 text-xs font-semibold flex items-center gap-1 cursor-pointer"
                        >
                          <Eye className="w-3.5 h-3.5 text-teal-600" />
                          Inspect
                        </button>
                        {row.taskRef.status === 'COMPLETED' && (
                          <button
                            type="button"
                            disabled={busyKey === `verify-${row.taskRef.task_id}`}
                            onClick={() => handleVerifyTaskHq(row.taskRef!.task_id)}
                            className="px-2.5 py-1.5 rounded-lg bg-teal-600 hover:bg-teal-700 text-white text-xs font-semibold flex items-center gap-1 cursor-pointer"
                          >
                            <CheckCircle2 className="w-3.5 h-3.5" />
                            HQ Verify
                          </button>
                        )}
                      </>
                    )}

                    {row.lat !== undefined && row.lon !== undefined && (
                      <button
                        type="button"
                        onClick={() => onLocateWorker(row.lat!, row.lon!, row.operator)}
                        className="px-2.5 py-1.5 rounded-lg bg-white hover:bg-slate-100 border border-slate-300 text-slate-800 text-xs font-semibold flex items-center gap-1 cursor-pointer"
                      >
                        <MapPin className="w-3.5 h-3.5 text-teal-600" />
                        Map
                      </button>
                    )}

                    {row.locationReasonId && row.locationStatus === 'PENDING' && (
                      <div className="flex items-center gap-1.5">
                        <button
                          type="button"
                          disabled={busyKey === row.locationReasonId}
                          onClick={() => handleReviewReason(row.locationReasonId!, 'APPROVED')}
                          className="px-2.5 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold flex items-center gap-1 cursor-pointer"
                        >
                          <CheckCircle2 className="w-3.5 h-3.5" />
                          Approve
                        </button>
                        <button
                          type="button"
                          disabled={busyKey === row.locationReasonId}
                          onClick={() => handleReviewReason(row.locationReasonId!, 'REJECTED')}
                          className="px-2.5 py-1.5 rounded-lg bg-rose-600 hover:bg-rose-700 text-white text-xs font-semibold flex items-center gap-1 cursor-pointer"
                        >
                          <XCircle className="w-3.5 h-3.5" />
                          Reject
                        </button>
                      </div>
                    )}

                    {row.proofImgs.length > 0 && (
                      <div className="flex items-center gap-1">
                        {row.proofImgs.slice(0, 3).map((fn, pi) => (
                          <img
                            key={fn + pi}
                            src={`/static/evidence/${fn}`}
                            alt={`Audit proof ${pi + 1}`}
                            onClick={() =>
                              onInspectProof({
                                id: `${row.id}-${pi}`,
                                title: `${row.title} (${pi + 1}/${row.proofImgs.length})`,
                                timeLabel: row.time,
                                dateLabel: row.category,
                                imageUrl: `/static/evidence/${fn}`,
                                report: `${row.operator}\n${row.title}\n${row.detail}`,
                                deviceId: row.operator,
                                locationName: 'Sungai Tiram Sector',
                                raw: { scene_img: fn, proof_imgs: row.proofImgs },
                              })
                            }
                            className="w-10 h-10 rounded-lg object-cover border border-slate-200 cursor-pointer hover:opacity-90"
                          />
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* VIEW 2: LIVE OPERATOR ACCOUNTABILITY & TRUST FORMULA */}
      {section === 'operators' && (
        <div className="space-y-3.5" data-testid="tracking-operators-panel">
          {workers.map((w) => {
            const acct = accMap[w.id];
            const bd = acct?.score_breakdown;
            const tb = workerToolboxes[w.id];
            const tbCur = Object.values(tb?.items || {}).reduce((s, r) => s + Number(r?.qty ?? 0), 0);
            const tbPar = Object.values(tb?.items || {}).reduce((s, r) => s + Number(r?.par ?? 0), 0);
            const wfSteps = dailyWorkflows[w.id] || [];
            const wfDone = wfSteps.filter((s) => s.done).length;
            const wLat = Number(w.gps_lat || SUNGAI_TIRAM_BOX.lat);
            const wLon = Number(w.gps_lon || SUNGAI_TIRAM_BOX.lon);

            return (
              <div
                key={w.id}
                className="rounded-2xl bg-white border border-slate-200 p-5 shadow-xs space-y-3.5"
              >
                <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="mono text-sm font-bold text-slate-900">{w.id}</span>
                      <span className="text-xs text-slate-600">· {cleanText(w.name)}</span>
                      <span
                        className={`mono text-xs font-bold px-2 py-0.5 rounded-full border ${
                          (acct?.score ?? 100) >= 80
                            ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                            : (acct?.score ?? 100) >= 50
                              ? 'bg-amber-50 text-amber-800 border-amber-200'
                              : 'bg-rose-50 text-rose-700 border-rose-200'
                        }`}
                      >
                        Trust {acct?.score ?? 100}%
                      </span>
                      <span
                        className={`text-[11px] font-semibold px-2 py-0.5 rounded-md ${
                          acct?.at_box_now
                            ? 'bg-emerald-50 text-emerald-700'
                            : acct?.visited_box_today
                              ? 'bg-teal-50 text-teal-700'
                              : 'bg-amber-50 text-amber-800'
                        }`}
                      >
                        {acct?.at_box_now
                          ? `At Box 01 (${acct.last_distance_m}m)`
                          : acct?.visited_box_today
                            ? `Visited Box (${acct.last_at_box_time})`
                            : `${acct?.last_distance_m ?? '?'}m from Box 01`}
                      </span>
                    </div>
                    <div className="mono text-[11px] text-slate-500 mt-1">
                      GPS: {wLat.toFixed(5)}, {wLon.toFixed(5)} · {acct?.gps_fresh ? 'Live' : `Last ping ${acct?.idle_minutes ?? '?'}m ago`}
                    </div>
                  </div>

                  <div className="flex items-center gap-2 flex-wrap">
                    <button
                      type="button"
                      onClick={() => onLocateWorker(wLat, wLon, w.id)}
                      className="px-3 py-1.5 rounded-lg bg-white hover:bg-slate-50 border border-slate-300 text-slate-800 text-xs font-semibold flex items-center gap-1.5 cursor-pointer"
                    >
                      <MapPin className="w-3.5 h-3.5 text-teal-600" />
                      Locate on Map
                    </button>
                    <button
                      type="button"
                      onClick={() => onSwitchTab('stock')}
                      className="px-3 py-1.5 rounded-lg bg-white hover:bg-slate-50 border border-slate-300 text-slate-800 text-xs font-semibold flex items-center gap-1.5 cursor-pointer"
                    >
                      <Wrench className="w-3.5 h-3.5 text-sky-600" />
                      Toolbox ({tbCur}/{tbPar})
                    </button>
                    <button
                      type="button"
                      disabled={busyKey === `nudge-${w.id}`}
                      onClick={() => handleNudgeWorker(w.id)}
                      className="px-3 py-1.5 rounded-lg bg-amber-50 hover:bg-amber-100 border border-amber-200 text-amber-900 text-xs font-semibold flex items-center gap-1.5 cursor-pointer"
                    >
                      <BellRing className="w-3.5 h-3.5" />
                      Nudge
                    </button>
                    {(acct?.flags_count ?? 0) > 0 && (
                      <button
                        type="button"
                        disabled={busyKey === `flags-${w.id}`}
                        onClick={() => handleResolveWorkerFlags(w.id)}
                        className="px-3 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold flex items-center gap-1.5 cursor-pointer"
                      >
                        <CheckCircle2 className="w-3.5 h-3.5" />
                        Clear {acct?.flags_count} Flag(s)
                      </button>
                    )}
                  </div>
                </div>

                {/* Transparent Trust Score Formula Breakdown */}
                <div className="grid grid-cols-2 sm:grid-cols-5 gap-2 p-3 rounded-xl bg-slate-50 border border-slate-200/80 text-xs">
                  <div>
                    <div className="text-[11px] text-slate-500">Daily Ronda</div>
                    <div className="mono font-bold text-slate-900 mt-0.5">
                      {wfDone}/{wfSteps.length} ({acct?.routine_pct ?? 0}%)
                    </div>
                  </div>
                  <div>
                    <div className="text-[11px] text-slate-500">Tasks Closed / Overdue</div>
                    <div className="mono font-bold text-slate-900 mt-0.5">
                      {acct?.tasks_completed ?? 0} done · <span className="text-rose-600">{acct?.overdue_count ?? 0} overdue</span>
                    </div>
                  </div>
                  <div>
                    <div className="text-[11px] text-slate-500">Compliance Flags</div>
                    <div className="mono font-bold text-slate-900 mt-0.5">
                      {acct?.flags_today ?? 0} today · {acct?.flags_count ?? 0} total
                    </div>
                  </div>
                  <div className="col-span-2">
                    <div className="text-[11px] text-slate-500">Trust Score Formula (Live Math)</div>
                    <div className="mono text-[11px] font-semibold text-slate-800 mt-0.5">
                      {bd
                        ? `${bd.base} − ${bd.flags_penalty}(flags) − ${bd.overdue_penalty}(overdue) − ${bd.stale_penalty}(gps)${
                            bd.mock_penalty ? ` − ${bd.mock_penalty}(mock)` : ''
                          }${bd.perfect_bonus ? ` + ${bd.perfect_bonus}(bonus)` : ''} = ${acct?.score}%`
                        : `Current Score: ${acct?.score ?? 100}%`}
                    </div>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* VIEW 3: STRICT WAREHOUSE <-> TOOLBOX STOCK RECONCILIATION */}
      {section === 'reconciliation' && (
        <div
          data-testid="tracking-reconciliation-panel"
          className="rounded-2xl bg-white border border-slate-200 shadow-xs overflow-hidden"
        >
          <div className="px-5 py-4 border-b border-slate-100 flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-bold text-slate-900">
              Warehouse ↔ Field Toolbox Reconciliation
            </h2>
            <span
              className={`mono text-xs font-bold px-2.5 py-1 rounded-lg border ${
                allStockBalanced
                  ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                  : 'bg-rose-50 text-rose-700 border-rose-200'
              }`}
            >
              {allStockBalanced ? '✓ 100% Reconciled' : 'Variance Detected'}
            </span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 border-b border-slate-200 text-[11px] font-bold text-slate-600">
                <tr>
                  <th className="px-4 py-3">Part / SKU</th>
                  <th className="px-4 py-3">HQ Warehouse</th>
                  <th className="px-4 py-3">Worker Toolboxes</th>
                  <th className="px-4 py-3">Equation Check</th>
                  <th className="px-4 py-3">Incoming PO</th>
                  <th className="px-4 py-3">Last Verified Move</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {reconciliationRows.map((r) => {
                  const lastImgs = r.lastLog?.proof_imgs?.length
                    ? r.lastLog.proof_imgs
                    : r.lastLog?.proof_img
                      ? [r.lastLog.proof_img]
                      : [];
                  return (
                    <tr key={r.item.part_id} className="hover:bg-slate-50/70">
                      <td className="px-4 py-3">
                        <div className="mono font-bold text-slate-900">{r.item.part_id}</div>
                        <div className="text-[11px] text-slate-600">{cleanText(r.item.name)}</div>
                      </td>
                      <td className="px-4 py-3 mono font-bold text-emerald-700">{r.whQty}</td>
                      <td className="px-4 py-3">
                        <div className="flex flex-wrap gap-1">
                          {r.perWorker.map((pw) => (
                            <span
                              key={pw.workerId}
                              className={`mono text-[10px] font-semibold px-1.5 py-0.5 rounded border ${
                                pw.qty < pw.par
                                  ? 'bg-amber-50 text-amber-800 border-amber-200'
                                  : 'bg-sky-50 text-sky-700 border-sky-200'
                              }`}
                            >
                              {pw.workerId}: {pw.qty}/{pw.par}
                            </span>
                          ))}
                        </div>
                      </td>
                      <td className="px-4 py-3 mono">
                        <span
                          className={`px-2 py-0.5 rounded font-semibold ${
                            r.balanced ? 'bg-emerald-50 text-emerald-700' : 'bg-rose-50 text-rose-700'
                          }`}
                        >
                          {r.whQty} + {r.tbSum} = {r.recordedTotal}
                        </span>
                      </td>
                      <td className="px-4 py-3 mono text-[11px] text-violet-700">
                        {(r.item.restock_order_qty ?? 0) > 0
                          ? `+${r.item.restock_order_qty} · ${r.item.restock_eta || 'TBA'}`
                          : '—'}
                      </td>
                      <td className="px-4 py-3">
                        {r.lastLog ? (
                          <div className="flex items-center gap-2">
                            <div className="min-w-0">
                              <div className="mono text-[10px] text-slate-500">{r.lastLog.time}</div>
                              <div className="text-[11px] text-slate-800 truncate max-w-[180px]">
                                {r.lastLog.worker_id} · {r.lastLog.stock_source || 'Move'}
                              </div>
                            </div>
                            {lastImgs.length > 0 && (
                              <button
                                type="button"
                                onClick={() =>
                                  onInspectProof({
                                    id: `${r.item.part_id}-last`,
                                    title: `${r.item.part_id} Last Verified Movement`,
                                    timeLabel: r.lastLog!.time,
                                    dateLabel: 'Stock Audit',
                                    imageUrl: `/static/evidence/${lastImgs[0]}`,
                                    report: `Part: ${r.item.part_id}\nOperator: ${r.lastLog!.worker_id}\nSource: ${r.lastLog!.stock_source || ''}\nReason: ${r.lastLog!.reason || ''}`,
                                    deviceId: r.item.part_id,
                                    locationName: r.lastLog!.use_where || 'Depot',
                                    raw: { scene_img: lastImgs[0], proof_imgs: lastImgs },
                                  })
                                }
                                className="px-2 py-1 rounded-md bg-slate-100 hover:bg-slate-200 text-slate-800 text-[10px] font-semibold cursor-pointer shrink-0"
                              >
                                Photo
                              </button>
                            )}
                          </div>
                        ) : (
                          <span className="text-slate-400">No moves yet</span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* VIEW 4: TAMPER-EVIDENT SHA-256 HASH CHAIN */}
      {section === 'chain' && (
        <div
          data-testid="tracking-hash-chain-panel"
          className="rounded-2xl bg-white border border-slate-200 shadow-xs overflow-hidden"
        >
          <div className="px-5 py-4 border-b border-slate-100 flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Link2 className="w-4 h-4 text-teal-600" />
              <h2 className="text-sm font-bold text-slate-900">
                SHA-256 Immutable Audit Chain
              </h2>
            </div>
            <div className="flex items-center gap-2">
              {chainStatus && (
                <span
                  className={`mono text-xs font-bold px-2.5 py-1 rounded-lg border ${
                    chainStatus.valid
                      ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                      : 'bg-rose-50 text-rose-700 border-rose-200'
                  }`}
                >
                  {chainStatus.valid
                    ? `✓ Verified (${chainStatus.count}/${chainStatus.count})`
                    : `Broken at #${chainStatus.broken_seq}`}
                </span>
              )}
              <button
                type="button"
                disabled={busyKey === 'verify-chain'}
                onClick={handleVerifyChain}
                className="px-3 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold cursor-pointer"
              >
                {busyKey === 'verify-chain' ? 'Checking...' : 'Re-Verify Hashes'}
              </button>
            </div>
          </div>

          <div className="overflow-x-auto max-h-[520px] overflow-y-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 border-b border-slate-200 text-[11px] font-bold text-slate-600 sticky top-0">
                <tr>
                  <th className="px-4 py-3">Seq</th>
                  <th className="px-4 py-3">Timestamp</th>
                  <th className="px-4 py-3">Actor</th>
                  <th className="px-4 py-3">Action</th>
                  <th className="px-4 py-3">Target</th>
                  <th className="px-4 py-3">Prev Hash</th>
                  <th className="px-4 py-3">Entry SHA-256</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {auditChain.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="px-4 py-8 text-center text-slate-500">
                      No chained entries recorded yet.
                    </td>
                  </tr>
                ) : (
                  auditChain.map((entry) => (
                    <tr key={`${entry.seq}-${entry.entry_hash}`} className="hover:bg-slate-50/70">
                      <td className="px-4 py-2.5 mono font-bold text-slate-900">#{entry.seq}</td>
                      <td className="px-4 py-2.5 mono text-[11px] text-slate-600">{entry.time}</td>
                      <td className="px-4 py-2.5">
                        <span className="mono font-bold text-slate-900">{entry.actor_id}</span>{' '}
                        <span className="text-[10px] text-slate-500">{entry.role}</span>
                      </td>
                      <td className="px-4 py-2.5">
                        <span className="mono text-[10px] font-bold px-2 py-0.5 rounded bg-slate-100 text-slate-800">
                          {entry.action}
                        </span>
                      </td>
                      <td className="px-4 py-2.5 text-slate-700 max-w-[200px] truncate">
                        {entry.target} · {entry.summary}
                      </td>
                      <td className="px-4 py-2.5 mono text-[10px] text-slate-500">
                        {entry.prev_hash.slice(0, 12)}
                      </td>
                      <td className="px-4 py-2.5 mono text-[10px] font-semibold text-teal-700">
                        {entry.entry_hash.slice(0, 16)}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
