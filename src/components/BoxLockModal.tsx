import React, { useEffect, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  EyeOff,
  KeyRound,
  Lock,
  MapPin,
  ShieldCheck,
  Timer,
  X,
} from 'lucide-react';
import { api, calcDistanceMeters, isAdminRole, resolveItemImg } from '../lib/api';
import { formatPinCountdown, isWeakPadlockPin } from '../lib/boxLock';
import { SUNGAI_TIRAM_BOX } from '../lib/riverMap';
import type { BoxLockConfig } from '../types';

interface BoxLockModalProps {
  open: boolean;
  userId: string;
  userRole?: string;
  lat: number;
  lon: number;
  boxLat?: number;
  boxLon?: number;
  gpsMock?: boolean;
  boxRadiusM?: number;
  boxLock?: BoxLockConfig;
  contextId?: string;
  onClose: () => void;
  onRefresh: () => void;
  showToast: (msg: string) => void;
}

const ACCESS_REASONS = [
  'Routine Ronda Check',
  'Sensor Maintenance',
  'Emergency Check',
] as const;

export const BoxLockModal: React.FC<BoxLockModalProps> = ({
  open,
  userId,
  userRole,
  lat,
  lon,
  boxLat = SUNGAI_TIRAM_BOX.lat,
  boxLon = SUNGAI_TIRAM_BOX.lon,
  gpsMock = false,
  boxRadiusM = 100,
  boxLock,
  contextId = 'BOX_CHECK',
  onClose,
  onRefresh,
  showToast,
}) => {
  const [reason, setReason] = useState<string>(ACCESS_REASONS[0]);
  const [revealedPin, setRevealedPin] = useState<string>('');
  const [secondsLeft, setSecondsLeft] = useState<number>(0);
  const [activeLogId, setActiveLogId] = useState<string>('');
  const [weakPinWarn, setWeakPinWarn] = useState<boolean>(false);
  const [relockedDone, setRelockedDone] = useState<boolean>(false);
  const [busy, setBusy] = useState<boolean>(false);
  const [errorMsg, setErrorMsg] = useState<string>('');
  const [pendingApproval, setPendingApproval] = useState<boolean>(false);

  useEffect(() => {
    if (!open) {
      setRevealedPin('');
      setSecondsLeft(0);
      setActiveLogId('');
      setErrorMsg('');
      setPendingApproval(false);
      setRelockedDone(false);
      setBusy(false);
    }
  }, [open]);

  useEffect(() => {
    if (!open || secondsLeft <= 0) {
      if (secondsLeft <= 0 && revealedPin) {
        setRevealedPin('');
      }
      return;
    }
    const timer = window.setInterval(() => {
      setSecondsLeft((prev) => {
        if (prev <= 1) {
          setRevealedPin('');
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => window.clearInterval(timer);
  }, [open, secondsLeft, revealedPin]);

  if (!open) return null;

  const isHq = isAdminRole(userRole);
  const distM = calcDistanceMeters(lat, lon, boxLat, boxLon);
  const geofenceRequired = boxLock?.require_geofence !== false;
  const atBox = distM <= boxRadiusM;
  const ttlSec = boxLock?.reveal_ttl_sec || 60;
  const pinLen = boxLock?.pin_length || 3;
  const maskDots = Array.from({ length: Math.max(3, pinLen) }, () => '•');

  const handleRequestPin = async () => {
    setBusy(true);
    setErrorMsg('');
    setPendingApproval(false);
    setRelockedDone(false);
    try {
      const res = await api.postRbac<{
        ok: boolean;
        pin?: string;
        expires_in_sec?: number;
        log_id?: string;
        weak_pin?: boolean;
        pending_approval?: boolean;
        error?: string;
      }>({
        action: 'request_lock_pin',
        user_id: userId,
        lat,
        lon,
        gps_mock: Boolean(gpsMock),
        reason,
        context_id: contextId,
      });
      if (res.pending_approval) {
        setPendingApproval(true);
        setErrorMsg(res.error || 'Waiting for HQ Admin unlock approval.');
        showToast('Unlock approval request sent to HQ Admin.');
        onRefresh();
        return;
      }
      if (!res.ok || !res.pin) {
        throw new Error(res.error || 'Could not reveal padlock PIN');
      }
      setRevealedPin(res.pin);
      setSecondsLeft(res.expires_in_sec || ttlSec);
      setActiveLogId(res.log_id || '');
      setWeakPinWarn(Boolean(res.weak_pin) || isWeakPadlockPin(res.pin));
      showToast('Padlock PIN unlocked (auto-masks in 60s).');
      onRefresh();
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Unlock failed';
      setErrorMsg(msg);
      showToast(msg);
    } finally {
      setBusy(false);
    }
  };

  const handleConfirmRelocked = async () => {
    setBusy(true);
    try {
      await api.postRbac({
        action: 'confirm_box_relocked',
        user_id: userId,
        log_id: activeLogId,
      });
      setRelockedDone(true);
      setRevealedPin('');
      setSecondsLeft(0);
      showToast('Box re-locked & dials scrambled logged to HQ.');
      onRefresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Re-lock confirmation failed');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-[70] bg-slate-950/80 backdrop-blur-xs flex items-end sm:items-center justify-center p-0 sm:p-4"
      onClick={onClose}
    >
      <div
        data-testid="box-lock-modal"
        className="w-full sm:max-w-md rounded-t-2xl sm:rounded-2xl max-h-[90dvh] overflow-y-auto bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-900 dark:text-slate-100 shadow-2xl p-5 pb-[max(1.25rem,env(safe-area-inset-bottom))] space-y-4"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-2">
          <div className="flex items-center gap-3 min-w-0">
            <img
              src={resolveItemImg('/static/items/sku_PART-LOCK.jpg')}
              alt="Sensor Box Padlock"
              className="w-12 h-12 rounded-xl object-cover border border-slate-200 dark:border-slate-700 shrink-0 bg-slate-100"
            />
            <div className="min-w-0">
              <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-1.5">
                <Lock className="w-4 h-4 text-teal-600 shrink-0" />
                Sensor Box Padlock Vault
              </h3>
              <p className="text-[11px] text-slate-500 dark:text-slate-400 truncate">
                {boxLock?.lock_model || '3-Digit Combination Padlock (PART-LOCK)'}
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close padlock dialog"
            className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-500 cursor-pointer shrink-0"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Geofence / Policy Strip */}
        <div className="flex items-center justify-between gap-2 flex-wrap p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200/80 dark:border-slate-700/80 text-xs">
          <span
            className={`inline-flex items-center gap-1.5 font-semibold ${
              atBox || isHq ? 'text-emerald-700 dark:text-emerald-300' : 'text-amber-700 dark:text-amber-300'
            }`}
          >
            <MapPin className="w-3.5 h-3.5 shrink-0" />
            {atBox ? `At Box (${distM}m)` : `${distM}m from Box (${boxRadiusM}m zone)`}
          </span>
          <span className="mono text-[10px] font-semibold px-2 py-0.5 rounded bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300">
            {geofenceRequired ? 'Geofence + Audit' : 'Audit Logged'}
            {boxLock?.require_hq_approval ? ' · 2FA' : ''}
          </span>
        </div>

        {/* Access Reason */}
        <div className="space-y-1.5">
          <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300">
            Inspection Reason (Logged to HQ)
          </label>
          <div className="flex flex-wrap gap-1.5">
            {ACCESS_REASONS.map((opt) => (
              <button
                key={opt}
                type="button"
                onClick={() => setReason(opt)}
                className={`px-2.5 py-1.5 rounded-lg text-xs font-semibold cursor-pointer border transition ${
                  reason === opt
                    ? 'bg-teal-600 text-white border-teal-600'
                    : 'bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-200 border-slate-200 dark:border-slate-700'
                }`}
              >
                {opt}
              </button>
            ))}
          </div>
        </div>

        {/* Mechanical Tumbler PIN Display */}
        <div className="p-4 rounded-2xl bg-slate-950 text-white border border-slate-800 text-center space-y-3">
          <div className="flex items-center justify-between text-[11px] text-slate-400">
            <span className="inline-flex items-center gap-1 font-semibold">
              <KeyRound className="w-3.5 h-3.5 text-teal-400" />
              Combination Dial
            </span>
            {secondsLeft > 0 ? (
              <span className="mono font-bold text-amber-400 inline-flex items-center gap-1">
                <Timer className="w-3.5 h-3.5" />
                Masks in {formatPinCountdown(secondsLeft)}
              </span>
            ) : (
              <span className="mono text-slate-400 inline-flex items-center gap-1">
                <EyeOff className="w-3.5 h-3.5" />
                Masked
              </span>
            )}
          </div>

          <div
            data-testid="revealed-lock-pin"
            className="flex items-center justify-center gap-3 py-1"
          >
            {(revealedPin ? revealedPin.split('') : maskDots).map((digit, i) => (
              <div
                key={i}
                className={`w-14 h-16 rounded-xl flex items-center justify-center mono text-3xl font-extrabold border-2 transition ${
                  revealedPin
                    ? 'bg-slate-800 border-teal-400 text-teal-300 shadow-[0_0_14px_rgba(45,212,191,0.28)]'
                    : 'bg-slate-900 border-slate-700 text-slate-500'
                }`}
              >
                {digit}
              </div>
            ))}
          </div>

          {secondsLeft > 0 && (
            <div className="w-full h-1.5 rounded-full bg-slate-800 overflow-hidden">
              <div
                className="h-full bg-teal-400 transition-all duration-1000"
                style={{ width: `${Math.min(100, Math.round((secondsLeft / ttlSec) * 100))}%` }}
              />
            </div>
          )}
        </div>

        {(weakPinWarn || boxLock?.weak_pin) && (
          <div className="p-2.5 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 text-[11px] text-amber-900 dark:text-amber-200 flex items-start gap-2">
            <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
            <span>
              <b>Security Tip:</b> Default/sequential PIN (<span className="mono font-bold">001</span>) is easy to guess. Ask HQ Admin to rotate the physical lock &amp; vault PIN to a random 3-digit code and always scramble the dials after locking.
            </span>
          </div>
        )}

        {errorMsg && (
          <div
            role="alert"
            className={`p-3 rounded-xl text-xs border ${
              pendingApproval
                ? 'bg-sky-50 border-sky-200 text-sky-900'
                : 'bg-rose-50 border-rose-200 text-rose-800'
            }`}
          >
            {errorMsg}
          </div>
        )}

        {relockedDone && (
          <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-semibold flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
            Box re-locked &amp; scrambled dials recorded in audit trail.
          </div>
        )}

        <div className="grid grid-cols-1 gap-2">
          <button
            type="button"
            data-testid="request-lock-pin-btn"
            disabled={busy || gpsMock}
            onClick={handleRequestPin}
            className="min-h-[42px] w-full px-4 py-2.5 rounded-xl bg-teal-600 hover:bg-teal-700 disabled:opacity-50 text-white text-xs font-bold flex items-center justify-center gap-2 cursor-pointer"
          >
            <KeyRound className="w-4 h-4" />
            {busy
              ? 'Verifying Location & Logging...'
              : revealedPin
                ? 'Refresh Unlock Timer (60s)'
                : 'Verify Location & Reveal PIN'}
          </button>

          {(revealedPin || activeLogId) && !relockedDone && (
            <button
              type="button"
              data-testid="confirm-relock-btn"
              disabled={busy}
              onClick={handleConfirmRelocked}
              className="min-h-[40px] w-full px-4 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 dark:bg-slate-800 dark:hover:bg-slate-700 text-white text-xs font-semibold flex items-center justify-center gap-2 cursor-pointer"
            >
              <ShieldCheck className="w-4 h-4 text-emerald-400" />
              Confirm Box Re-Locked &amp; Dials Scrambled
            </button>
          )}
        </div>
      </div>
    </div>
  );
};
