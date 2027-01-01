import React, { useEffect, useRef, useState } from 'react';
import {
  Check,
  Clock,
  Copy,
  Download,
  ExternalLink,
  KeyRound,
  Lock,
  LogOut,
  MessageCircle,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  ShieldOff,
  Smartphone,
  Sparkles,
  Trash2,
} from 'lucide-react';
import { LiquidGlassCard, LiquidGlassPill } from './LiquidGlassCard';

type DurationKey = '15m' | '1h' | '6h' | '24h' | '7d';

interface GeneratedRecord {
  code: string;
  recipient: string;
  duration: DurationKey;
  oneTime: boolean;
  createdAt: number;
  redeemExpiresAt: number;
  sessionTtlSec: number;
}

interface BeforeInstallPromptEvent extends Event {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: 'accepted' | 'dismissed' }>;
}

const HISTORY_KEY = 'sr_keygen_history_v1';

const DURATIONS: Array<{ key: DurationKey; label: string; desc: string }> = [
  { key: '15m', label: '15 min', desc: 'Quick peek' },
  { key: '1h', label: '1 hour', desc: 'FYP demo' },
  { key: '6h', label: '6 hours', desc: 'Half-day' },
  { key: '24h', label: '24 hours', desc: '1-day review' },
  { key: '7d', label: '7 days', desc: 'Pilot test' },
];

function formatDurationLabel(key: DurationKey): string {
  return DURATIONS.find((d) => d.key === key)?.label || key;
}

function formatClock(ts: number): string {
  try {
    return new Date(ts).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  } catch {
    return '';
  }
}

function loadHistory(): GeneratedRecord[] {
  try {
    const raw = localStorage.getItem(HISTORY_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw) as GeneratedRecord[];
    return Array.isArray(parsed) ? parsed.slice(0, 20) : [];
  } catch {
    return [];
  }
}

/**
 * Luminous layered ocean/river twilight backdrop so `liquid-glass-react`
 * SVG refraction and chromatic edge aberration visibly bend real light and geometry.
 */
const LiquidBackdrop: React.FC<{ gateOpen: boolean }> = ({ gateOpen }) => (
  <div
    aria-hidden="true"
    className="fixed inset-0 z-0 overflow-hidden pointer-events-none select-none"
    style={{
      background:
        'radial-gradient(120% 90% at 50% 0%, #091d36 0%, #040d1e 55%, #020612 100%)',
    }}
  >
    {/* Drifting aurora color fields */}
    <div
      className={`animate-sr-liquid-float absolute -top-28 -left-24 w-[460px] h-[460px] rounded-full blur-[95px] transition-colors duration-700 ${
        gateOpen ? 'bg-amber-400/35' : 'bg-teal-400/35'
      }`}
    />
    <div
      className={`animate-sr-liquid-float-reverse absolute top-[22%] -right-28 w-[440px] h-[440px] rounded-full blur-[100px] transition-colors duration-700 ${
        gateOpen ? 'bg-orange-500/28' : 'bg-cyan-400/30'
      }`}
    />
    <div className="animate-sr-liquid-float absolute bottom-[-120px] left-[18%] w-[520px] h-[420px] rounded-full bg-indigo-500/30 blur-[110px]" />
    <div className="absolute top-[52%] left-[8%] w-[260px] h-[260px] rounded-full bg-emerald-400/20 blur-[80px]" />

    {/* Crisp geometric wave rings & prism grid that bend visibly through LiquidGlass edges */}
    <svg
      className="absolute inset-0 w-full h-full opacity-[0.26]"
      xmlns="http://www.w3.org/2000/svg"
      preserveAspectRatio="xMidYMid slice"
    >
      <defs>
        <pattern id="sr-lg-grid" width="56" height="56" patternUnits="userSpaceOnUse">
          <path
            d="M 56 0 L 0 0 0 56"
            fill="none"
            stroke="rgba(148, 232, 245, 0.22)"
            strokeWidth="1"
          />
        </pattern>
        <linearGradient id="sr-lg-ribbon" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor={gateOpen ? '#fbbf24' : '#2dd4bf'} stopOpacity="0.65" />
          <stop offset="50%" stopColor="#38bdf8" stopOpacity="0.45" />
          <stop offset="100%" stopColor="#818cf8" stopOpacity="0.55" />
        </linearGradient>
      </defs>
      <rect width="100%" height="100%" fill="url(#sr-lg-grid)" />
      <circle cx="16%" cy="22%" r="220" fill="none" stroke="url(#sr-lg-ribbon)" strokeWidth="1.5" />
      <circle cx="16%" cy="22%" r="320" fill="none" stroke="url(#sr-lg-ribbon)" strokeWidth="1" strokeDasharray="8 10" />
      <circle cx="84%" cy="62%" r="260" fill="none" stroke="url(#sr-lg-ribbon)" strokeWidth="1.5" />
      <path
        d="M -80 280 Q 240 160 540 310 T 1280 240"
        fill="none"
        stroke="url(#sr-lg-ribbon)"
        strokeWidth="2.5"
      />
      <path
        d="M -80 560 Q 320 430 680 590 T 1320 510"
        fill="none"
        stroke="url(#sr-lg-ribbon)"
        strokeWidth="2"
        opacity="0.7"
      />
    </svg>
  </div>
);

export const KeyGenAdminPwa: React.FC = () => {
  const stageRef = useRef<HTMLDivElement>(null);

  const [checking, setChecking] = useState(true);
  const [isOwner, setIsOwner] = useState(false);
  const [ownerCodeInput, setOwnerCodeInput] = useState('');
  const [authBusy, setAuthBusy] = useState(false);
  const [authError, setAuthError] = useState('');

  const [recipient, setRecipient] = useState('');
  const [duration, setDuration] = useState<DurationKey>('1h');
  const [oneTime, setOneTime] = useState(true);
  const [genBusy, setGenBusy] = useState(false);
  const [genError, setGenError] = useState('');
  const [latest, setLatest] = useState<GeneratedRecord | null>(null);
  const [history, setHistory] = useState<GeneratedRecord[]>(() => loadHistory());
  const [copiedId, setCopiedId] = useState('');

  const [installPrompt, setInstallPrompt] = useState<BeforeInstallPromptEvent | null>(null);
  const [isStandalone, setIsStandalone] = useState(false);
  const [showIosGuide, setShowIosGuide] = useState(false);
  const [nowMs, setNowMs] = useState(() => Date.now());

  // Live Global Gate Controls (ON/OFF + Revoke All + Revoked Codes)
  const [gateEnabled, setGateEnabled] = useState<boolean>(true);
  const [revokedCodes, setRevokedCodes] = useState<string[]>([]);
  const [controlBusy, setControlBusy] = useState('');
  const [controlMsg, setControlMsg] = useState('');

  useEffect(() => {
    const t = window.setInterval(() => setNowMs(Date.now()), 15_000);
    return () => window.clearInterval(t);
  }, []);

  useEffect(() => {
    const standalone =
      window.matchMedia?.('(display-mode: standalone)').matches ||
      Boolean((window.navigator as Navigator & { standalone?: boolean }).standalone);
    setIsStandalone(standalone);

    const onBeforeInstall = (e: Event) => {
      e.preventDefault();
      setInstallPrompt(e as BeforeInstallPromptEvent);
    };
    window.addEventListener('beforeinstallprompt', onBeforeInstall);
    return () => window.removeEventListener('beforeinstallprompt', onBeforeInstall);
  }, []);

  const refreshGateControl = async () => {
    try {
      const r = await fetch('/api/gate_control', {
        method: 'POST',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action: 'status' }),
      });
      if (!r.ok) return;
      const d = (await r.json()) as {
        gate_enabled?: boolean;
        revoked_codes?: string[];
      };
      if (typeof d.gate_enabled === 'boolean') setGateEnabled(d.gate_enabled);
      if (Array.isArray(d.revoked_codes)) setRevokedCodes(d.revoked_codes);
    } catch {
      // ignore transient error
    }
  };

  useEffect(() => {
    fetch('/api/access', { credentials: 'include', cache: 'no-store' })
      .then((r) => (r.ok ? r.json() : null))
      .then((data: { activated?: boolean; label?: string | null; gate_enabled?: boolean } | null) => {
        if (typeof data?.gate_enabled === 'boolean') setGateEnabled(data.gate_enabled);
        const lbl = String(data?.label || '').toUpperCase();
        const ownerOk = Boolean(data?.activated && (lbl.startsWith('OWNER') || lbl === 'ADMIN'));
        setIsOwner(ownerOk);
        if (ownerOk) void refreshGateControl();
      })
      .catch(() => setIsOwner(false))
      .finally(() => setChecking(false));
  }, []);

  const handleToggleGate = async () => {
    setControlBusy('toggle');
    setControlMsg('');
    const nextVal = !gateEnabled;
    try {
      const r = await fetch('/api/gate_control', {
        method: 'POST',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action: 'set_gate_enabled', enabled: nextVal }),
      });
      const d = (await r.json().catch(() => ({}))) as { ok?: boolean; gate_enabled?: boolean; error?: string };
      if (!r.ok || !d.ok) {
        setControlMsg(d.error || 'Could not update Activation Gate.');
        return;
      }
      setGateEnabled(Boolean(d.gate_enabled));
      setControlMsg(
        d.gate_enabled
          ? 'Activation Gate is ON — all visitors must enter a valid code.'
          : 'Activation Gate is OFF — live portal is temporarily open without a code.'
      );
    } finally {
      setControlBusy('');
    }
  };

  const handleRevokeAllGuests = async () => {
    setControlBusy('revoke_all');
    setControlMsg('');
    try {
      const r = await fetch('/api/gate_control', {
        method: 'POST',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action: 'revoke_all_guests' }),
      });
      const d = (await r.json().catch(() => ({}))) as { ok?: boolean; error?: string };
      if (r.ok && d.ok) {
        setControlMsg('All active guest sessions revoked immediately.');
      } else {
        setControlMsg(d.error || 'Revoke failed.');
      }
    } finally {
      setControlBusy('');
    }
  };

  const handleRevokeSingleCode = async (codeToRevoke: string) => {
    setControlBusy(`rev-${codeToRevoke}`);
    setControlMsg('');
    try {
      const r = await fetch('/api/gate_control', {
        method: 'POST',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action: 'revoke_code', code: codeToRevoke }),
      });
      const d = (await r.json().catch(() => ({}))) as { ok?: boolean; revoked_codes?: string[] };
      if (r.ok && d.ok) {
        if (Array.isArray(d.revoked_codes)) setRevokedCodes(d.revoked_codes);
        setControlMsg(`Revoked code ${codeToRevoke}.`);
      }
    } finally {
      setControlBusy('');
    }
  };

  const persistHistory = (items: GeneratedRecord[]) => {
    const trimmed = items.slice(0, 20);
    setHistory(trimmed);
    try {
      localStorage.setItem(HISTORY_KEY, JSON.stringify(trimmed));
    } catch {
      // ignore storage quota errors
    }
  };

  const handleOwnerUnlock = async (e: React.FormEvent) => {
    e.preventDefault();
    const cleaned = ownerCodeInput.trim();
    if (!cleaned) {
      setAuthError('Enter your Owner Master Code.');
      return;
    }
    setAuthBusy(true);
    setAuthError('');
    try {
      const res = await fetch('/api/activate', {
        method: 'POST',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code: cleaned }),
      });
      const data = (await res.json().catch(() => ({}))) as {
        activated?: boolean;
        label?: string;
        error?: string;
      };
      if (!res.ok || !data.activated) {
        setAuthError(data.error || 'Invalid Owner Master Code.');
        return;
      }
      const lbl = String(data.label || '').toUpperCase();
      if (!lbl.startsWith('OWNER') && lbl !== 'ADMIN') {
        setAuthError('Guest codes cannot open KeyGen Admin. Use your Owner Master Code.');
        return;
      }
      setIsOwner(true);
      setOwnerCodeInput('');
      void refreshGateControl();
    } catch {
      setAuthError('Network error while verifying Owner code.');
    } finally {
      setAuthBusy(false);
    }
  };

  const handleGenerate = async () => {
    setGenBusy(true);
    setGenError('');
    try {
      const res = await fetch('/api/keygen', {
        method: 'POST',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ duration, one_time: oneTime }),
      });
      const data = (await res.json().catch(() => ({}))) as {
        ok?: boolean;
        code?: string;
        duration?: DurationKey;
        one_time?: boolean;
        redeem_expires_at?: number;
        session_ttl_sec?: number;
        error?: string;
      };
      if (!res.ok || !data.ok || !data.code) {
        if (res.status === 403) setIsOwner(false);
        setGenError(data.error || 'Failed to generate code.');
        return;
      }
      const rec: GeneratedRecord = {
        code: data.code,
        recipient: recipient.trim() || 'Guest',
        duration: data.duration || duration,
        oneTime: Boolean(data.one_time),
        createdAt: Date.now(),
        redeemExpiresAt: Number(data.redeem_expires_at || Date.now() + 600_000),
        sessionTtlSec: Number(data.session_ttl_sec || 3600),
      };
      setLatest(rec);
      persistHistory([rec, ...history]);
      setRecipient('');
    } catch {
      setGenError('Could not reach KeyGen server. Check your connection.');
    } finally {
      setGenBusy(false);
    }
  };

  const buildShareMessage = (rec: GeneratedRecord) => {
    const durLabel = formatDurationLabel(rec.duration);
    const kindText = rec.oneTime
      ? `one-time code (valid to enter for 10 min; unlocks a ${durLabel} session)`
      : `timed access code (valid for ${durLabel})`;
    return [
      `Hi${rec.recipient && rec.recipient !== 'Guest' ? ` ${rec.recipient}` : ''}! Here is your SmartRiver Command ${kindText}:`,
      ``,
      `Activation Code: ${rec.code}`,
      `Live Dual Demo: https://smartriver-command.vercel.app/demo`,
      `Main Portal: https://smartriver-command.vercel.app`,
    ].join('\n');
  };

  const copyText = async (text: string, tag: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(tag);
      window.setTimeout(() => setCopiedId((cur) => (cur === tag ? '' : cur)), 2000);
    } catch {
      // fallback ignored
    }
  };

  const handleInstallPwa = async () => {
    if (installPrompt) {
      await installPrompt.prompt();
      await installPrompt.userChoice;
      setInstallPrompt(null);
    } else {
      setShowIosGuide((v) => !v);
    }
  };

  const handleLock = async () => {
    await fetch('/api/deactivate', { method: 'POST', credentials: 'include' }).catch(() => {});
    setIsOwner(false);
    setLatest(null);
  };

  if (checking) {
    return (
      <div className="relative min-h-[100dvh] text-slate-200 flex items-center justify-center p-6 overflow-hidden">
        <LiquidBackdrop gateOpen={false} />
        <div className="relative z-10 w-full max-w-xs">
          <LiquidGlassCard cornerRadius={999} contentClassName="px-5 py-3.5" tint="teal">
            <div className="flex items-center justify-center gap-2.5 text-xs font-semibold text-white">
              <RefreshCw className="w-4 h-4 text-teal-300 animate-spin" />
              Checking Owner KeyGen session...
            </div>
          </LiquidGlassCard>
        </div>
      </div>
    );
  }

  return (
    <div
      ref={stageRef}
      className="relative min-h-[100dvh] text-slate-100 pb-14 overflow-x-clip"
    >
      <LiquidBackdrop gateOpen={isOwner && !gateEnabled} />

      {/* Floating Liquid Glass Header Bar */}
      <header className="sticky top-0 z-30 px-4 pt-3 pb-2">
        <div className="max-w-lg mx-auto">
          <LiquidGlassCard
            cornerRadius={26}
            displacementScale={48}
            blurAmount={0.12}
            saturation={165}
            aberrationIntensity={2.4}
            elasticity={0.04}
            mouseContainer={stageRef}
            contentClassName="px-3.5 py-2.5"
            tint="neutral"
          >
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2.5 min-w-0">
                <div className="w-9 h-9 rounded-2xl bg-gradient-to-br from-teal-400 to-emerald-600 text-white flex items-center justify-center shrink-0 shadow-[0_6px_20px_rgba(20,184,166,0.45)] ring-1 ring-white/30">
                  <KeyRound className="w-4 h-4" />
                </div>
                <div className="min-w-0">
                  <h1 className="text-sm font-extrabold text-white leading-tight truncate tracking-tight">
                    SmartRiver KeyGen
                  </h1>
                  <p className="text-[11px] text-teal-200/90 truncate">
                    Owner One-Time Code Admin PWA
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-2 shrink-0">
                {!isStandalone && (
                  <LiquidGlassPill
                    testId="keygen-install-btn"
                    onClick={handleInstallPwa}
                    mouseContainer={stageRef}
                    contentClassName="px-3 py-2 bg-teal-500/25 text-teal-100"
                  >
                    <Download className="w-3.5 h-3.5 text-teal-200" />
                    <span>Install App</span>
                  </LiquidGlassPill>
                )}
                {isOwner && (
                  <LiquidGlassPill
                    onClick={handleLock}
                    mouseContainer={stageRef}
                    title="Lock Owner Admin"
                    ariaLabel="Lock Owner Admin"
                    contentClassName="p-2 bg-white/10 text-slate-100"
                  >
                    <LogOut className="w-4 h-4" />
                  </LiquidGlassPill>
                )}
              </div>
            </div>
          </LiquidGlassCard>
        </div>
      </header>

      <main className="relative z-10 max-w-lg mx-auto px-4 pt-3 space-y-4">
        {showIosGuide && !isStandalone && (
          <LiquidGlassCard
            cornerRadius={24}
            mouseContainer={stageRef}
            tint="sky"
            contentClassName="p-4 text-xs text-sky-100 space-y-1.5"
          >
            <div className="font-bold flex items-center gap-1.5 text-sky-200">
              <Smartphone className="w-4 h-4" />
              Install SR KeyGen on Your Phone or PC
            </div>
            <p className="text-sky-100/90 leading-relaxed">
              • <b>Android Chrome:</b> Tap menu (⋮) → <b>Add to Home screen / Install app</b>.
              <br />• <b>iPhone Safari:</b> Tap <b>Share</b> → <b>Add to Home Screen</b>.
              <br />• <b>Desktop Chrome/Edge:</b> Click the <b>Install</b> icon in the address bar.
            </p>
          </LiquidGlassCard>
        )}

        {!isOwner ? (
          /* OWNER MASTER CODE LOGIN CARD — LIQUID GLASS */
          <div className="pt-4">
            <LiquidGlassCard
              cornerRadius={30}
              displacementScale={58}
              blurAmount={0.12}
              saturation={165}
              aberrationIntensity={2.6}
              elasticity={0.04}
              mouseContainer={stageRef}
              tint="teal"
              contentClassName="p-5 sm:p-6 space-y-4"
            >
              <div className="flex items-center gap-2 text-amber-200 text-xs font-bold">
                <Lock className="w-4 h-4" />
                <span>Owner-Only Access · Master Code Required</span>
              </div>
              <p className="text-xs text-slate-200/85 leading-relaxed">
                Enter your Owner Master Code (<span className="mono text-white font-semibold">SRC-OWN-...</span>) to
                control the portal lock and issue one-time guest access codes. Guest codes cannot open this panel.
              </p>

              <form onSubmit={handleOwnerUnlock} className="space-y-3.5">
                <input
                  type="password"
                  data-testid="keygen-owner-input"
                  autoComplete="off"
                  spellCheck={false}
                  value={ownerCodeInput}
                  onChange={(e) => {
                    setOwnerCodeInput(e.target.value);
                    if (authError) setAuthError('');
                  }}
                  placeholder="SRC-OWN-XXXX-XXXX"
                  className="w-full px-4 py-3 rounded-2xl bg-slate-950/45 border border-white/20 focus:border-teal-300/80 focus:bg-slate-950/60 focus:outline-none text-sm mono text-white placeholder:text-slate-400 backdrop-blur-md transition"
                />
                {authError && (
                  <div
                    role="alert"
                    className="p-2.5 rounded-2xl bg-rose-500/20 border border-rose-300/40 text-rose-100 text-xs backdrop-blur-md"
                  >
                    {authError}
                  </div>
                )}
                <button
                  type="submit"
                  data-testid="keygen-owner-submit"
                  disabled={authBusy}
                  className="w-full py-3 rounded-2xl bg-gradient-to-r from-teal-400/90 via-emerald-400/90 to-cyan-400/90 hover:from-teal-300 hover:to-cyan-300 disabled:opacity-50 text-slate-950 text-sm font-extrabold flex items-center justify-center gap-2 cursor-pointer transition shadow-[0_10px_30px_rgba(20,184,166,0.35)] ring-1 ring-white/40"
                >
                  <ShieldCheck className="w-4 h-4" />
                  {authBusy ? 'Verifying Owner...' : 'Unlock KeyGen Admin'}
                </button>
              </form>
            </LiquidGlassCard>
          </div>
        ) : (
          <>
            {/* MASTER ACTIVATION GATE ON/OFF & KILL-SWITCH — LIQUID GLASS */}
            <LiquidGlassCard
              testId="keygen-master-switch-card"
              cornerRadius={28}
              displacementScale={54}
              blurAmount={0.11}
              saturation={160}
              aberrationIntensity={2.4}
              elasticity={0.035}
              mouseContainer={stageRef}
              tint={gateEnabled ? 'emerald' : 'amber'}
              contentClassName="p-4 sm:p-5 space-y-3.5"
            >
              <div className="flex items-center justify-between gap-3">
                <div className="min-w-0">
                  <div className="flex items-center gap-2 flex-wrap">
                    {gateEnabled ? (
                      <ShieldCheck className="w-4 h-4 text-emerald-300 shrink-0" />
                    ) : (
                      <ShieldOff className="w-4 h-4 text-amber-300 shrink-0" />
                    )}
                    <span className="text-xs font-extrabold text-white tracking-tight">
                      Portal Activation Gate
                    </span>
                    <span
                      className={`mono text-[10px] font-bold px-2.5 py-0.5 rounded-full backdrop-blur-md ${
                        gateEnabled
                          ? 'bg-emerald-400/20 text-emerald-200 border border-emerald-300/45 shadow-[0_0_16px_rgba(16,185,129,0.28)]'
                          : 'bg-amber-400/25 text-amber-100 border border-amber-300/50 shadow-[0_0_16px_rgba(251,191,36,0.28)]'
                      }`}
                    >
                      {gateEnabled ? 'ON · LOCKED' : 'OFF · OPEN'}
                    </span>
                  </div>
                  <p className="text-[11px] text-slate-200/80 mt-1.5 leading-relaxed">
                    {gateEnabled
                      ? 'Visitors must enter a valid code before loading dashboard or APIs.'
                      : 'Open access mode active. Flip back ON right after your stage demo.'}
                  </p>
                </div>

                <LiquidGlassPill
                  testId="keygen-gate-toggle-btn"
                  disabled={controlBusy === 'toggle'}
                  onClick={handleToggleGate}
                  mouseContainer={stageRef}
                  contentClassName={`px-4 py-2.5 text-xs font-extrabold ${
                    gateEnabled
                      ? 'bg-amber-400/85 text-slate-950'
                      : 'bg-emerald-400/85 text-slate-950'
                  }`}
                >
                  {controlBusy === 'toggle'
                    ? 'Saving...'
                    : gateEnabled
                      ? 'Turn OFF'
                      : 'Turn ON'}
                </LiquidGlassPill>
              </div>

              <div className="flex items-center justify-between gap-2 pt-3 border-t border-white/15">
                <span className="text-[11px] text-slate-200/80">
                  Emergency kill-switch for active guest browsers:
                </span>
                <button
                  type="button"
                  data-testid="keygen-revoke-all-btn"
                  disabled={controlBusy === 'revoke_all'}
                  onClick={handleRevokeAllGuests}
                  className="px-3 py-1.5 rounded-full bg-rose-500/20 hover:bg-rose-500/35 border border-rose-300/40 text-rose-100 text-[11px] font-bold flex items-center gap-1.5 shrink-0 cursor-pointer backdrop-blur-md transition"
                >
                  <ShieldAlert className="w-3.5 h-3.5 text-rose-300" />
                  {controlBusy === 'revoke_all' ? 'Revoking...' : 'Revoke All Guests'}
                </button>
              </div>

              {controlMsg && (
                <div className="px-3.5 py-2 rounded-2xl bg-slate-950/50 border border-white/15 text-[11px] text-teal-200 font-medium backdrop-blur-md">
                  {controlMsg}
                </div>
              )}
            </LiquidGlassCard>

            {/* CODE GENERATOR PANEL — LIQUID GLASS */}
            <LiquidGlassCard
              cornerRadius={28}
              displacementScale={52}
              blurAmount={0.11}
              saturation={160}
              aberrationIntensity={2.3}
              elasticity={0.03}
              mouseContainer={stageRef}
              tint="neutral"
              contentClassName="p-5 space-y-4"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-extrabold text-teal-200 flex items-center gap-1.5 tracking-tight">
                  <Sparkles className="w-4 h-4 text-teal-300" />
                  Generate New Access Code
                </span>
                <a
                  href="/demo"
                  className="text-[11px] font-semibold text-slate-200/80 hover:text-teal-200 inline-flex items-center gap-1 transition"
                >
                  Open Dual Demo <ExternalLink className="w-3 h-3" />
                </a>
              </div>

              {/* Optional Recipient Label */}
              <div>
                <label className="block text-[11px] font-semibold text-slate-200/85 mb-1.5">
                  Who is this code for? (saved on your device only)
                </label>
                <input
                  type="text"
                  value={recipient}
                  onChange={(e) => setRecipient(e.target.value)}
                  placeholder="e.g. Examiner Dr. Lim, Recruiter, MBJB Officer"
                  className="w-full px-3.5 py-2.5 rounded-2xl bg-slate-950/40 border border-white/18 focus:border-teal-300/80 focus:bg-slate-950/55 focus:outline-none text-xs text-white placeholder:text-slate-400 backdrop-blur-md transition"
                />
              </div>

              {/* Duration Selector */}
              <div>
                <label className="block text-[11px] font-semibold text-slate-200/85 mb-1.5">
                  Unlocked Session Duration
                </label>
                <div className="grid grid-cols-5 gap-1.5">
                  {DURATIONS.map((d) => (
                    <button
                      key={d.key}
                      type="button"
                      onClick={() => setDuration(d.key)}
                      className={`py-2 px-1 rounded-2xl border text-center cursor-pointer backdrop-blur-md transition ${
                        duration === d.key
                          ? 'bg-teal-400/30 border-teal-200/80 text-white shadow-[0_6px_18px_rgba(45,212,191,0.3)]'
                          : 'bg-white/[0.05] border-white/12 text-slate-200/85 hover:bg-white/[0.1] hover:border-white/25'
                      }`}
                    >
                      <div className="text-xs font-bold leading-tight">{d.label}</div>
                      <div className="text-[9px] opacity-80 mt-0.5 truncate">{d.desc}</div>
                    </button>
                  ))}
                </div>
              </div>

              {/* One-Time vs Timed Pass Mode */}
              <div className="grid grid-cols-2 gap-2">
                <button
                  type="button"
                  onClick={() => setOneTime(true)}
                  className={`p-3 rounded-2xl border text-left cursor-pointer backdrop-blur-md transition ${
                    oneTime
                      ? 'bg-teal-400/22 border-teal-300/70 text-white shadow-[0_6px_18px_rgba(20,184,166,0.22)]'
                      : 'bg-white/[0.04] border-white/12 text-slate-300 hover:bg-white/[0.08]'
                  }`}
                >
                  <div className="text-xs font-bold">One-Time Quick Pass</div>
                  <div className="text-[10px] opacity-80 mt-0.5">
                    1x use · 10 min redeem window
                  </div>
                </button>
                <button
                  type="button"
                  onClick={() => setOneTime(false)}
                  className={`p-3 rounded-2xl border text-left cursor-pointer backdrop-blur-md transition ${
                    !oneTime
                      ? 'bg-teal-400/22 border-teal-300/70 text-white shadow-[0_6px_18px_rgba(20,184,166,0.22)]'
                      : 'bg-white/[0.04] border-white/12 text-slate-300 hover:bg-white/[0.08]'
                  }`}
                >
                  <div className="text-xs font-bold">Scheduled Timed Pass</div>
                  <div className="text-[10px] opacity-80 mt-0.5">
                    Valid until full duration ends
                  </div>
                </button>
              </div>

              {genError && (
                <div
                  role="alert"
                  className="p-2.5 rounded-2xl bg-rose-500/20 border border-rose-300/40 text-rose-100 text-xs backdrop-blur-md"
                >
                  {genError}
                </div>
              )}

              <button
                type="button"
                data-testid="keygen-generate-btn"
                disabled={genBusy}
                onClick={handleGenerate}
                className="w-full py-3.5 rounded-2xl bg-gradient-to-r from-teal-400/90 via-emerald-400/90 to-cyan-400/90 hover:from-teal-300 hover:to-cyan-300 disabled:opacity-50 text-slate-950 text-sm font-extrabold flex items-center justify-center gap-2 cursor-pointer transition shadow-[0_12px_32px_rgba(20,184,166,0.38)] ring-1 ring-white/45"
              >
                <KeyRound className="w-4 h-4" />
                {genBusy
                  ? 'Signing Cryptographic Code...'
                  : `Generate ${oneTime ? 'One-Time' : 'Timed'} Code (${formatDurationLabel(duration)})`}
              </button>
            </LiquidGlassCard>

            {/* FRESHLY GENERATED CODE CARD — LIQUID GLASS */}
            {latest && (
              <LiquidGlassCard
                testId="keygen-result-card"
                cornerRadius={28}
                displacementScale={58}
                blurAmount={0.11}
                saturation={170}
                aberrationIntensity={2.6}
                elasticity={0.04}
                mouseContainer={stageRef}
                tint="teal"
                contentClassName="p-5 space-y-3.5"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-extrabold text-teal-200">
                    Ready for {latest.recipient}
                  </span>
                  <span className="mono text-[10px] font-bold px-2.5 py-0.5 rounded-full bg-teal-400/20 text-teal-100 border border-teal-300/40">
                    {latest.oneTime ? '1x · 10m window' : formatDurationLabel(latest.duration)}
                  </span>
                </div>

                <div className="rounded-2xl bg-slate-950/50 border border-white/18 px-3.5 py-3.5 text-center backdrop-blur-md">
                  <div
                    data-testid="keygen-generated-code"
                    className="mono text-base sm:text-lg font-extrabold tracking-wider text-white select-all break-all"
                  >
                    {latest.code}
                  </div>
                  <div className="text-[11px] text-slate-200/80 mt-1.5 flex items-center justify-center gap-1.5">
                    <Clock className="w-3 h-3 text-teal-300" />
                    Redeem by {formatClock(latest.redeemExpiresAt)} · Grants{' '}
                    {formatDurationLabel(latest.duration)} session
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-2">
                  <button
                    type="button"
                    onClick={() => copyText(latest.code, 'code')}
                    className="py-2.5 px-3 rounded-2xl bg-white/[0.1] hover:bg-white/[0.18] border border-white/18 text-white text-xs font-bold flex items-center justify-center gap-1.5 cursor-pointer backdrop-blur-md transition"
                  >
                    {copiedId === 'code' ? (
                      <Check className="w-3.5 h-3.5 text-emerald-300" />
                    ) : (
                      <Copy className="w-3.5 h-3.5" />
                    )}
                    {copiedId === 'code' ? 'Copied!' : 'Copy Code'}
                  </button>
                  <button
                    type="button"
                    onClick={() => copyText(buildShareMessage(latest), 'msg')}
                    className="py-2.5 px-3 rounded-2xl bg-white/[0.1] hover:bg-white/[0.18] border border-white/18 text-white text-xs font-bold flex items-center justify-center gap-1.5 cursor-pointer backdrop-blur-md transition"
                  >
                    {copiedId === 'msg' ? (
                      <Check className="w-3.5 h-3.5 text-emerald-300" />
                    ) : (
                      <Copy className="w-3.5 h-3.5" />
                    )}
                    {copiedId === 'msg' ? 'Message Copied!' : 'Copy Message'}
                  </button>
                </div>

                <a
                  href={`https://wa.me/?text=${encodeURIComponent(buildShareMessage(latest))}`}
                  target="_blank"
                  rel="noreferrer"
                  className="w-full py-2.5 px-4 rounded-2xl bg-emerald-400/85 hover:bg-emerald-300 text-slate-950 text-xs font-extrabold flex items-center justify-center gap-2 transition shadow-[0_8px_24px_rgba(16,185,129,0.35)] ring-1 ring-white/35"
                >
                  <MessageCircle className="w-4 h-4" />
                  Send via WhatsApp
                </a>
              </LiquidGlassCard>
            )}

            {/* LOCAL ISSUED HISTORY — LIQUID GLASS */}
            <LiquidGlassCard
              cornerRadius={28}
              displacementScale={48}
              blurAmount={0.11}
              saturation={155}
              aberrationIntensity={2.1}
              elasticity={0.03}
              mouseContainer={stageRef}
              tint="neutral"
              contentClassName="p-4 sm:p-5 space-y-2.5"
            >
              <div className="flex items-center justify-between">
                <h2 className="text-xs font-extrabold text-white tracking-tight">
                  Recent Issued Codes ({history.length})
                </h2>
                {history.length > 0 && (
                  <button
                    type="button"
                    onClick={() => persistHistory([])}
                    className="text-[11px] text-slate-300/80 hover:text-rose-300 flex items-center gap-1 cursor-pointer transition"
                  >
                    <Trash2 className="w-3 h-3" />
                    Clear
                  </button>
                )}
              </div>

              {history.length === 0 ? (
                <p className="text-xs text-slate-300/75 py-3 text-center">
                  No codes generated on this device yet.
                </p>
              ) : (
                <div className="space-y-2">
                  {history.map((item) => {
                    const expired = nowMs >= item.redeemExpiresAt;
                    const isRevoked = revokedCodes.includes(item.code.toUpperCase());
                    return (
                      <div
                        key={`${item.code}-${item.createdAt}`}
                        className="rounded-2xl bg-slate-950/40 border border-white/14 px-3.5 py-2.5 flex items-center justify-between gap-2 backdrop-blur-md"
                      >
                        <div className="min-w-0">
                          <div className="flex items-center gap-1.5 flex-wrap">
                            <span className="text-xs font-bold text-white truncate">
                              {item.recipient}
                            </span>
                            <span
                              className={`mono text-[9px] font-bold px-2 py-0.5 rounded-full border ${
                                isRevoked
                                  ? 'bg-rose-500/20 text-rose-200 border-rose-400/35'
                                  : expired
                                    ? 'bg-white/10 text-slate-300 border-white/15'
                                    : 'bg-emerald-500/20 text-emerald-200 border-emerald-400/35'
                              }`}
                            >
                              {isRevoked ? 'REVOKED' : expired ? 'EXPIRED' : 'ACTIVE'}
                            </span>
                            <span className="mono text-[9px] text-slate-300/80">
                              {formatDurationLabel(item.duration)}
                            </span>
                          </div>
                          <div className="mono text-[11px] text-teal-200/95 truncate mt-0.5">
                            {item.code}
                          </div>
                        </div>
                        <div className="flex items-center gap-1.5 shrink-0">
                          {!isRevoked && !expired && (
                            <button
                              type="button"
                              disabled={controlBusy === `rev-${item.code}`}
                              onClick={() => handleRevokeSingleCode(item.code)}
                              className="px-2.5 py-1.5 rounded-xl bg-rose-500/20 hover:bg-rose-500/35 border border-rose-300/35 text-rose-100 text-[10px] font-bold cursor-pointer transition"
                            >
                              Revoke
                            </button>
                          )}
                          <button
                            type="button"
                            onClick={() => copyText(item.code, item.code)}
                            className="p-2 rounded-xl bg-white/[0.1] hover:bg-white/[0.18] border border-white/15 text-slate-100 shrink-0 cursor-pointer transition"
                            aria-label={`Copy ${item.code}`}
                          >
                            {copiedId === item.code ? (
                              <Check className="w-3.5 h-3.5 text-emerald-300" />
                            ) : (
                              <Copy className="w-3.5 h-3.5" />
                            )}
                          </button>
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </LiquidGlassCard>
          </>
        )}
      </main>
    </div>
  );
};
