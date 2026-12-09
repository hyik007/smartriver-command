/// <reference types="vite/client" />
import { createClient, type RealtimeChannel } from '@supabase/supabase-js';
import type { Database } from '../types/supabase';
import { isRecentCloudSyncWrite } from './supabaseSync';

const SUPABASE_URL =
  import.meta.env.VITE_SUPABASE_URL || 'https://nzeepryndsnmzncjmxfn.supabase.co';
const SUPABASE_PUBLISHABLE_KEY =
  import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY ||
  'sb_publishable_dO_fgIAxpQ_wIMd7Mywt8A_itnEfzo1';

export const supabase = createClient<Database>(SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY, {
  auth: {
    persistSession: true,
    autoRefreshToken: true,
    detectSessionInUrl: false,
  },
  realtime: {
    params: {
      eventsPerSecond: 4,
    },
  },
});

export const SUPABASE_PROJECT_REF = 'nzeepryndsnmzncjmxfn';
export const SUPABASE_EVIDENCE_BUCKET = 'evidence';

/**
 * Subscribe to live Postgres changes across SmartRiver operational tables.
 * Triggers `onChange` whenever tasks, rondas, telemetry, inventory, or toolboxes mutate.
 */
export function subscribeSmartRiverRealtime(onChange: () => void): () => void {
  let channel: RealtimeChannel | null = null;
  let debounceTimer: number | null = null;

  const scheduleChange = () => {
    // Ignore self-triggered Postgres change bursts emitted by syncSnapshotToSupabase
    if (isRecentCloudSyncWrite()) return;
    if (debounceTimer !== null) {
      window.clearTimeout(debounceTimer);
    }
    debounceTimer = window.setTimeout(() => {
      debounceTimer = null;
      if (!isRecentCloudSyncWrite()) {
        onChange();
      }
    }, 1200);
  };

  try {
    channel = supabase
      .channel('smartriver-live-ops')
      .on(
        'postgres_changes',
        { event: '*', schema: 'public', table: 'work_orders' },
        scheduleChange
      )
      .on(
        'postgres_changes',
        { event: '*', schema: 'public', table: 'daily_rondas' },
        scheduleChange
      )
      .on(
        'postgres_changes',
        { event: '*', schema: 'public', table: 'station_telemetry' },
        scheduleChange
      )
      .on(
        'postgres_changes',
        { event: '*', schema: 'public', table: 'worker_toolbox_items' },
        scheduleChange
      )
      .on(
        'postgres_changes',
        { event: '*', schema: 'public', table: 'inventory_items' },
        scheduleChange
      )
      .subscribe();
  } catch {
    // Fallback gracefully to EC2 polling when offline or restricted
  }

  return () => {
    if (debounceTimer !== null) {
      window.clearTimeout(debounceTimer);
    }
    if (channel) {
      void supabase.removeChannel(channel);
    }
  };
}

/**
 * Upload an evidence image to the private Supabase `evidence` Storage bucket
 * when an active Supabase Auth session is present.
 */
export async function uploadEvidenceToSupabase(
  path: string,
  file: Blob | File,
  contentType = 'image/jpeg'
): Promise<string | null> {
  try {
    const { data: sessionData } = await supabase.auth.getSession();
    if (!sessionData.session) return null;
    const { data, error } = await supabase.storage
      .from(SUPABASE_EVIDENCE_BUCKET)
      .upload(path, file, { contentType, upsert: true });
    if (error || !data) return null;
    return data.path;
  } catch {
    return null;
  }
}
