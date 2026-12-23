export const WEAK_PADLOCK_PINS = new Set([
  '000',
  '001',
  '111',
  '123',
  '234',
  '321',
  '777',
  '888',
  '999',
  '0000',
  '1234',
  '4321',
]);

export function isWeakPadlockPin(pin?: string | null): boolean {
  const clean = String(pin || '').trim();
  if (!clean) return false;
  if (WEAK_PADLOCK_PINS.has(clean)) return true;
  if (/^(\d)\1+$/.test(clean)) return true;
  return false;
}

export function formatPinCountdown(seconds: number): string {
  const s = Math.max(0, Math.floor(seconds));
  const mins = Math.floor(s / 60);
  const rem = s % 60;
  return `${mins}:${rem.toString().padStart(2, '0')}`;
}
