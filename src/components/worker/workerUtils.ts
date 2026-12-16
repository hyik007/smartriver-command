import type { MissionTask, RoutineStep } from '../../types';

export function formatCountdownSec(totalSec: number): string {
  const s = Math.max(0, Math.floor(totalSec));
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const rem = s % 60;
  if (h > 0) return `${h}h ${m}m`;
  if (m > 0) return `${m}m ${String(rem).padStart(2, '0')}s`;
  return `${rem}s`;
}

export function formatHm12(unixSec: number): string {
  return new Date(unixSec * 1000).toLocaleTimeString([], {
    hour: '2-digit',
    minute: '2-digit',
  });
}

export function resolveStepUnix(
  step: RoutineStep,
  graceMin: number
): { dueTs: number; graceEndTs: number } {
  if (step.due_ts && step.grace_end_ts) {
    return { dueTs: step.due_ts, graceEndTs: step.grace_end_ts };
  }
  const d = new Date();
  let hh = 8;
  let mm = 0;
  if (step.due_hm && step.due_hm.includes(':')) {
    const [a, b] = step.due_hm.split(':').map(Number);
    if (!Number.isNaN(a) && !Number.isNaN(b)) {
      hh = a;
      mm = b;
    }
  } else {
    const m = String(step.time || '').match(/(\d{1,2}):(\d{2})\s*(AM|PM)/i);
    if (m) {
      hh = (Number(m[1]) % 12) + (m[3].toUpperCase() === 'PM' ? 12 : 0);
      mm = Number(m[2]);
    }
  }
  d.setHours(hh, mm, 0, 0);
  const dueTs = d.getTime() / 1000;
  return { dueTs, graceEndTs: dueTs + graceMin * 60 };
}

export function loadWorkerDrafts(userId: string): {
  notes: Record<string, string>;
  rootCauses: Record<string, string>;
  parts: Record<string, string>;
} {
  try {
    const raw = localStorage.getItem(`sr_worker_drafts_${userId}`);
    if (raw) {
      const parsed = JSON.parse(raw);
      return {
        notes: parsed?.notes && typeof parsed.notes === 'object' ? parsed.notes : {},
        rootCauses:
          parsed?.rootCauses && typeof parsed.rootCauses === 'object' ? parsed.rootCauses : {},
        parts: parsed?.parts && typeof parsed.parts === 'object' ? parsed.parts : {},
      };
    }
  } catch {
    // ignore storage errors
  }
  return { notes: {}, rootCauses: {}, parts: {} };
}

export function getTaskMedia(task: MissionTask): { proofImgs: string[]; cctvImg: string } {
  const proofImgs =
    task.completion_proof_imgs && task.completion_proof_imgs.length > 0
      ? task.completion_proof_imgs
      : task.completion_proof_img
        ? [task.completion_proof_img]
        : [];
  const isSos = task.task_id.toUpperCase().startsWith('SOS-');
  const cctvImg = !isSos
    ? task.trigger_cctv_img ||
      (task.evidence_img && !proofImgs.includes(task.evidence_img) ? task.evidence_img : '')
    : '';
  return { proofImgs, cctvImg };
}
