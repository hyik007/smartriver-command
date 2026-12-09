import { supabase, uploadEvidenceToSupabase } from './supabase';
import type { RbacState, SensorsResponse } from '../types';
import type { Json } from '../types/supabase';

export function buildOperatorAuthEmail(operatorId: string): string {
  const slug = operatorId.trim().toLowerCase().replace(/[^a-z0-9._-]/g, '-');
  return `${slug}@smartriver.local`;
}

export function buildOperatorAuthPassword(operatorId: string, passcode: string): string {
  return `sr-op::${operatorId.trim().toUpperCase()}::${passcode}`;
}

export interface SupabaseAuthSyncResult {
  signedIn: boolean;
  email: string;
  role?: string;
}

/**
 * Dual-Sync sign-in against Supabase Auth using the operator's ID + passcode.
 * Never throws so EC2 offline/fallback logins still succeed gracefully.
 */
export async function signInSupabaseOperator(
  operatorId: string,
  passcode: string
): Promise<SupabaseAuthSyncResult> {
  const email = buildOperatorAuthEmail(operatorId);
  const password = buildOperatorAuthPassword(operatorId, passcode);
  try {
    const { data, error } = await supabase.auth.signInWithPassword({ email, password });
    if (error || !data.session) {
      return { signedIn: false, email };
    }
    const appRole = String(data.user?.app_metadata?.role || 'worker');
    return { signedIn: true, email, role: appRole };
  } catch {
    return { signedIn: false, email };
  }
}

export async function signOutSupabaseOperator(): Promise<void> {
  try {
    await supabase.auth.signOut();
  } catch {
    // ignore offline sign-out errors
  }
}

/**
 * Mirrors live operational state (work_orders, daily_rondas, inventory_items,
 * worker_toolbox_items, station_telemetry) into Supabase Postgres whenever an
 * authenticated admin session is active, and syncs worker-scoped updates for workers.
 */
let lastCloudSyncAt = 0;
let lastCloudSyncWriteAt = 0;

export function isRecentCloudSyncWrite(windowMs = 4500): boolean {
  return Date.now() - lastCloudSyncWriteAt < windowMs;
}

export async function syncSnapshotToSupabase(
  rbac: RbacState,
  sensors: SensorsResponse,
  currentOperatorId: string,
  isAdmin: boolean
): Promise<boolean> {
  const now = Date.now();
  if (now - lastCloudSyncAt < 25000) return false;
  lastCloudSyncAt = now;

  try {
    const { data: sessData } = await supabase.auth.getSession();
    if (!sessData.session) return false;

    lastCloudSyncWriteAt = Date.now();

    if (isAdmin) {
      // 1. Sync latest telemetry reading for active node
      const nodeId = sensors.active_device || 'NODE-01';
      const s = sensors.sensors;
      if (s) {
        await supabase.from('station_telemetry').insert({
          node_id: nodeId,
          gas_ppm: Number(s.gas_level ?? 0),
          dust_ug: Number(s.dust_density ?? 0),
          temperature_c: Number(s.temperature ?? 0),
          humidity_pct: Number(s.humidity ?? 0),
          risk_score: Math.max(0, Math.min(100, Math.round(Number(sensors.telemetry?.risk_score ?? 0)))),
          status: String(sensors.telemetry?.status || 'SAFE'),
          esp32_state: String(sensors.sensor_health?.esp32?.state || 'OFF'),
          payload: {},
        });
      }

      // 2. Upsert inventory items
      if (Array.isArray(rbac.inventory) && rbac.inventory.length > 0) {
        const invRows = rbac.inventory.map((it) => ({
          sku: it.part_id,
          name: it.name,
          category: it.category || 'sensors',
          warehouse_qty: Math.max(0, Number(it.warehouse_qty ?? it.qty ?? 0)),
          par_per_toolbox: Math.max(0, Number(it.van_par_qty ?? it.min_qty ?? 1)),
          critical: String(it.failure_rate || '').toUpperCase() === 'HIGH',
          image_url: it.item_img || null,
        }));
        await supabase.from('inventory_items').upsert(invRows, { onConflict: 'sku' });
      }

      // 3. Upsert work orders
      if (Array.isArray(rbac.tasks) && rbac.tasks.length > 0) {
        const validOps = new Set(['HQ-ADMIN-01', 'WORKER-01', 'WORKER-02']);
        const taskRows = rbac.tasks.slice(0, 40).map((t) => {
          const st = String(t.status || 'PENDING').toUpperCase();
          const normStatus =
            st === 'VERIFIED' || st === 'COMPLETED' || st === 'IN_PROGRESS' ? st : 'PENDING';
          const prio = String(t.priority || 'ELEVATED').toUpperCase();
          const sev = t.task_id.toUpperCase().startsWith('SOS-')
            ? 'SOS'
            : prio.includes('CRITICAL') || prio.includes('HIGH')
              ? 'CRITICAL'
              : 'ELEVATED';
          return {
            task_id: t.task_id,
            title: t.title || t.task_id,
            problem: t.problem || null,
            status: normStatus,
            severity: sev,
            assigned_to: t.assigned_to && validOps.has(t.assigned_to) ? t.assigned_to : null,
            root_cause: t.root_cause || null,
            parts_used: t.parts_used || null,
            worker_note: t.worker_note || null,
            trigger_cctv_img: t.trigger_cctv_img || null,
            proof_imgs: (t.completion_proof_imgs ||
              (t.completion_proof_img ? [t.completion_proof_img] : [])) as unknown as NonNullable<Json>,
            sop_steps: (t.sop_steps || []) as unknown as NonNullable<Json>,
            telemetry_snapshot: (t.telemetry_snapshot || {}) as unknown as NonNullable<Json>,
          };
        });
        await supabase.from('work_orders').upsert(taskRows, { onConflict: 'task_id' });
      }
    } else if (currentOperatorId) {
      // Worker-scoped heartbeat (allowed by RLS: operators_update_own_or_admin)
      await supabase
        .from('operators')
        .update({ last_seen_at: new Date().toISOString() })
        .eq('operator_id', currentOperatorId);
    }

    lastCloudSyncWriteAt = Date.now();
    return true;
  } catch {
    return false;
  }
}

/**
 * Mirrors an uploaded task/ronda/refill proof photo into Supabase Storage (`evidence` bucket)
 * and logs an append-only audit entry in `public.audit_ledger`.
 */
export async function mirrorEvidenceProofToSupabase(
  category: 'task' | 'ronda' | 'refill',
  targetId: string,
  actorId: string,
  file: Blob | File
): Promise<string | null> {
  const safeTarget = targetId.replace(/[^a-zA-Z0-9_-]/g, '_');
  const storagePath = `${category}/${safeTarget}/${Date.now()}.jpg`;
  const uploadedPath = await uploadEvidenceToSupabase(storagePath, file, file.type || 'image/jpeg');
  if (uploadedPath) {
    try {
      await supabase.from('audit_ledger').insert({
        event_type: `EVIDENCE_UPLOAD_${category.toUpperCase()}`,
        actor_id: actorId,
        target_id: targetId,
        payload: { storage_path: uploadedPath },
        prev_hash: 'supabase-mirror',
        entry_hash: `sb-${Date.now()}`,
      });
    } catch {
      // non-fatal mirror log
    }
  }
  return uploadedPath;
}
