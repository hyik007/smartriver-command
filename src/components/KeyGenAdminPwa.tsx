import React, { useEffect, useState } from 'react';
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

export const KeyGenAdminPwa: React.FC = () => {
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
      <div className="min-h-[100dvh] bg-slate-950 text-slate-300 flex items-center justify-center p-6">
        <div className="flex items-center gap-2.5 text-xs font-semibold">
          <RefreshCw className="w-4 h-4 text-teal-400 animate-spin" />
          Checking Owner KeyGen session...
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-[100dvh] bg-slate-950 text-slate-100 pb-12">
      {/* Top App Bar */}
      <header className="sticky top-0 z-20 border-b border-slate-800/90 bg-slate-950/90 backdrop-blur px-4 py-3">
        <div className="max-w-lg mx-auto flex items-center justify-between gap-2">
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="w-9 h-9 rounded-xl bg-teal-600 text-white flex items-center justify-center shrink-0 shadow-md">
              <KeyRound className="w-4 h-4" />
            </div>
            <div className="min-w-0">
              <h1 className="text-sm font-extrabold text-white leading-tight truncate">
                SmartRiver KeyGen
              </h1>
              <p className="text-[11px] text-teal-300/90 truncate">
                Owner One-Time Code Admin PWA
              </p>
            </div>
          </div>

          <div className="flex items-center gap-1.5 shrink-0">
            {!isStandalone && (
              <button
                type="button"
                data-testid="keygen-install-btn"
                onClick={handleInstallPwa}
                className="px-2.5 py-1.5 rounded-xl bg-teal-600/20 hover:bg-teal-600/30 border border-teal-500/40 text-teal-300 text-xs font-bold flex items-center gap-1.5 cursor-pointer transition"
              >
                <Download className="w-3.5 h-3.5" />
                <span>Install App</span>
              </button>
            )}
            {isOwner && (
              <button
                type="button"
                onClick={handleLock}
                className="p-2 rounded-xl bg-slate-900 hover:bg-slate-800 border border-slate-800 text-slate-300 cursor-pointer"
                title="Lock Owner Admin"
                aria-label="Lock Owner Admin"
              >
                <LogOut className="w-4 h-4" />
              </button>
            )}
          </div>
        </div>
      </header>

      <main className="max-w-lg mx-auto px-4 pt-4 space-y-4">
        {showIosGuide && !isStandalone && (
          <div className="rounded-2xl bg-sky-950/60 border border-sky-500/30 p-3.5 text-xs text-sky-100 space-y-1">
            <div className="font-bold flex items-center gap-1.5 text-sky-300">
              <Smartphone className="w-4 h-4" />
              Install SR KeyGen on Your Phone or PC
            </div>
            <p className="text-sky-200/90 leading-relaxed">
              • <b>Android Chrome:</b> Tap menu (⋮) → <b>Add to Home screen / Install app</b>.
              <br />• <b>iPhone Safari:</b> Tap <b>Share</b> → <b>Add to Home Screen</b>.
              <br />• <b>Desktop Chrome/Edge:</b> Click the <b>Install</b> icon in the address bar.
            </p>
          </div>
        )}

        {!isOwner ? (
          /* OWNER MASTER CODE LOGIN CARD */
          <section className="rounded-3xl bg-slate-900 border border-slate-800 p-5 sm:p-6 shadow-2xl space-y-4">
            <div className="flex items-center gap-2 text-amber-300 text-xs font-bold">
              <Lock className="w-4 h-4" />
              <span>Owner-Only Access · Master Code Required</span>
            </div>
            <p className="text-xs text-slate-400 leading-relaxed">
              Enter your Owner Master Code (<span className="mono text-slate-200">SRC-OWN-...</span>) to
              generate on-time guest access codes for SmartRiver Command. Guest codes cannot open this panel.
            </p>

            <form onSubmit={handleOwnerUnlock} className="space-y-3">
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
                className="w-full px-3.5 py-3 rounded-xl bg-slate-950 border border-slate-700 focus:border-teal-500 focus:outline-none text-sm mono text-white placeholder:text-slate-500"
              />
              {authError && (
                <div role="alert" className="p-2.5 rounded-xl bg-rose-500/15 border border-rose-500/40 text-rose-200 text-xs">
                  {authError}
                </div>
              )}
              <button
                type="submit"
                data-testid="keygen-owner-submit"
                disabled={authBusy}
                className="w-full py-3 rounded-xl bg-teal-600 hover:bg-teal-500 disabled:opacity-50 text-white text-sm font-bold flex items-center justify-center gap-2 cursor-pointer transition"
              >
                <ShieldCheck className="w-4 h-4" />
                {authBusy ? 'Verifying Owner...' : 'Unlock KeyGen Admin'}
              </button>
            </form>
          </section>
        ) : (
          <>
            {/* MASTER ACTIVATION GATE ON/OFF & KILL-SWITCH */}
            <section
              data-testid="keygen-master-switch-card"
              className={`rounded-3xl border p-4 sm:p-5 shadow-xl space-y-3 ${
                gateEnabled
                  ? 'bg-slate-900 border-emerald-500/40'
                  : 'bg-amber-950/35 border-amber-500/50'
              }`}
            >
              <div className="flex items-center justify-between gap-3">
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    {gateEnabled ? (
                      <ShieldCheck className="w-4 h-4 text-emerald-400 shrink-0" />
                    ) : (
                      <ShieldOff className="w-4 h-4 text-amber-400 shrink-0" />
                    )}
                    <span className="text-xs font-extrabold text-white">
                      Portal Activation Gate
                    </span>
                    <span
                      className={`mono text-[10px] font-bold px-2 py-0.5 rounded-full ${
                        gateEnabled
                          ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/40'
                          : 'bg-amber-500/20 text-amber-300 border border-amber-500/40'
                      }`}
                    >
                      {gateEnabled ? 'ON · LOCKED' : 'OFF · OPEN'}
                    </span>
                  </div>
                  <p className="text-[11px] text-slate-400 mt-1">
                    {gateEnabled
                      ? 'Visitors must enter a valid code before loading dashboard or APIs.'
                      : 'Open access mode active. Flip back ON right after your stage demo.'}
                  </p>
                </div>
                <button
                  type="button"
                  data-testid="keygen-gate-toggle-btn"
                  disabled={controlBusy === 'toggle'}
                  onClick={handleToggleGate}
                  className={`px-3.5 py-2 rounded-xl text-xs font-extrabold shrink-0 cursor-pointer transition ${
                    gateEnabled
                      ? 'bg-amber-500 hover:bg-amber-400 text-slate-950'
                      : 'bg-emerald-600 hover:bg-emerald-500 text-white'
                  }`}
                >
                  {controlBusy === 'toggle'
                    ? 'Saving...'
                    : gateEnabled
                      ? 'Turn OFF'
                      : 'Turn ON'}
                </button>
              </div>

              <div className="flex items-center justify-between gap-2 pt-2 border-t border-slate-800/80">
                <span className="text-[11px] text-slate-400">
                  Emergency kill-switch for active guest browsers:
                </span>
                <button
                  type="button"
                  data-testid="keygen-revoke-all-btn"
                  disabled={controlBusy === 'revoke_all'}
                  onClick={handleRevokeAllGuests}
                  className="px-3 py-1.5 rounded-lg bg-rose-500/15 hover:bg-rose-500/25 border border-rose-500/40 text-rose-300 text-[11px] font-bold flex items-center gap-1.5 shrink-0 cursor-pointer transition"
                >
                  <ShieldAlert className="w-3.5 h-3.5" />
                  {controlBusy === 'revoke_all' ? 'Revoking...' : 'Revoke All Guests'}
                </button>
              </div>

              {controlMsg && (
                <div className="px-3 py-2 rounded-xl bg-slate-950/80 border border-slate-800 text-[11px] text-teal-300 font-medium">
                  {controlMsg}
                </div>
              )}
            </section>

            {/* CODE GENERATOR PANEL */}
            <section className="rounded-3xl bg-slate-900 border border-slate-800 p-5 shadow-xl space-y-4">
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-bold text-teal-300 flex items-center gap-1.5">
                  <Sparkles className="w-4 h-4" />
                  Generate New Access Code
                </span>
                <a
                  href="/demo"
                  className="text-[11px] font-semibold text-slate-400 hover:text-teal-300 inline-flex items-center gap-1"
                >
                  Open Dual Demo <ExternalLink className="w-3 h-3" />
                </a>
              </div>

              {/* Optional Recipient Label */}
              <div>
                <label className="block text-[11px] font-semibold text-slate-400 mb-1.5">
                  Who is this code for? (saved on your device only)
                </label>
                <input
                  type="text"
                  value={recipient}
                  onChange={(e) => setRecipient(e.target.value)}
                  placeholder="e.g. Examiner Dr. Lim, Recruiter, MBJB Officer"
                  className="w-full px-3.5 py-2.5 rounded-xl bg-slate-950 border border-slate-700 focus:border-teal-500 focus:outline-none text-xs text-white placeholder:text-slate-500"
                />
              </div>

              {/* Duration Selector */}
              <div>
                <label className="block text-[11px] font-semibold text-slate-400 mb-1.5">
                  Unlocked Session Duration
                </label>
                <div className="grid grid-cols-5 gap-1.5">
                  {DURATIONS.map((d) => (
                    <button
                      key={d.key}
                      type="button"
                      onClick={() => setDuration(d.key)}
                      className={`py-2 px-1 rounded-xl border text-center cursor-pointer transition ${
                        duration === d.key
                          ? 'bg-teal-600 border-teal-400 text-white shadow-sm'
                          : 'bg-slate-950 border-slate-800 text-slate-300 hover:border-slate-700'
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
                  className={`p-3 rounded-xl border text-left cursor-pointer transition ${
                    oneTime
                      ? 'bg-teal-950/70 border-teal-500 text-white'
                      : 'bg-slate-950 border-slate-800 text-slate-400'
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
                  className={`p-3 rounded-xl border text-left cursor-pointer transition ${
                    !oneTime
                      ? 'bg-teal-950/70 border-teal-500 text-white'
                      : 'bg-slate-950 border-slate-800 text-slate-400'
                  }`}
                >
                  <div className="text-xs font-bold">Scheduled Timed Pass</div>
                  <div className="text-[10px] opacity-80 mt-0.5">
                    Valid until full duration ends
                  </div>
                </button>
              </div>

              {genError && (
                <div role="alert" className="p-2.5 rounded-xl bg-rose-500/15 border border-rose-500/40 text-rose-200 text-xs">
                  {genError}
                </div>
              )}

              <button
                type="button"
                data-testid="keygen-generate-btn"
                disabled={genBusy}
                onClick={handleGenerate}
                className="w-full py-3 rounded-xl bg-teal-600 hover:bg-teal-500 disabled:opacity-50 text-white text-sm font-extrabold flex items-center justify-center gap-2 cursor-pointer transition shadow-lg"
              >
                <KeyRound className="w-4 h-4" />
                {genBusy ? 'Signing Cryptographic Code...' : `Generate ${oneTime ? 'One-Time' : 'Timed'} Code (${formatDurationLabel(duration)})`}
              </button>
            </section>

            {/* FRESHLY GENERATED CODE CARD */}
            {latest && (
              <section
                data-testid="keygen-result-card"
                className="rounded-3xl bg-gradient-to-br from-teal-950/90 to-slate-900 border border-teal-500/50 p-5 shadow-2xl space-y-3.5"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-bold text-teal-300">
                    Ready for {latest.recipient}
                  </span>
                  <span className="mono text-[10px] font-bold px-2 py-0.5 rounded-full bg-teal-500/20 text-teal-200 border border-teal-500/30">
                    {latest.oneTime ? '1x · 10m window' : formatDurationLabel(latest.duration)}
                  </span>
                </div>

                <div className="rounded-2xl bg-slate-950/90 border border-slate-800 px-3.5 py-3 text-center">
                  <div
                    data-testid="keygen-generated-code"
                    className="mono text-base sm:text-lg font-extrabold tracking-wider text-white select-all break-all"
                  >
                    {latest.code}
                  </div>
                  <div className="text-[11px] text-slate-400 mt-1 flex items-center justify-center gap-1.5">
                    <Clock className="w-3 h-3 text-teal-400" />
                    Redeem by {formatClock(latest.redeemExpiresAt)} · Grants {formatDurationLabel(latest.duration)} session
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-2">
                  <button
                    type="button"
                    onClick={() => copyText(latest.code, 'code')}
                    className="py-2.5 px-3 rounded-xl bg-slate-800 hover:bg-slate-700 text-white text-xs font-bold flex items-center justify-center gap-1.5 cursor-pointer transition"
                  >
                    {copiedId === 'code' ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                    {copiedId === 'code' ? 'Copied!' : 'Copy Code'}
                  </button>
                  <button
                    type="button"
                    onClick={() => copyText(buildShareMessage(latest), 'msg')}
                    className="py-2.5 px-3 rounded-xl bg-slate-800 hover:bg-slate-700 text-white text-xs font-bold flex items-center justify-center gap-1.5 cursor-pointer transition"
                  >
                    {copiedId === 'msg' ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                    {copiedId === 'msg' ? 'Message Copied!' : 'Copy Message'}
                  </button>
                </div>

                <a
                  href={`https://wa.me/?text=${encodeURIComponent(buildShareMessage(latest))}`}
                  target="_blank"
                  rel="noreferrer"
                  className="w-full py-2.5 px-4 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-extrabold flex items-center justify-center gap-2 transition"
                >
                  <MessageCircle className="w-4 h-4" />
                  Send via WhatsApp
                </a>
              </section>
            )}

            {/* LOCAL ISSUED HISTORY */}
            <section className="rounded-3xl bg-slate-900 border border-slate-800 p-4 space-y-2.5">
              <div className="flex items-center justify-between">
                <h2 className="text-xs font-bold text-slate-300">
                  Recent Issued Codes ({history.length})
                </h2>
                {history.length > 0 && (
                  <button
                    type="button"
                    onClick={() => persistHistory([])}
                    className="text-[11px] text-slate-500 hover:text-rose-400 flex items-center gap-1 cursor-pointer"
                  >
                    <Trash2 className="w-3 h-3" />
                    Clear
                  </button>
                )}
              </div>

              {history.length === 0 ? (
                <p className="text-xs text-slate-500 py-3 text-center">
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
                        className="rounded-xl bg-slate-950/80 border border-slate-800/90 px-3 py-2.5 flex items-center justify-between gap-2"
                      >
                        <div className="min-w-0">
                          <div className="flex items-center gap-1.5 flex-wrap">
                            <span className="text-xs font-bold text-white truncate">
                              {item.recipient}
                            </span>
                            <span
                              className={`mono text-[9px] font-bold px-1.5 py-0.5 rounded ${
                                isRevoked
                                  ? 'bg-rose-500/20 text-rose-300'
                                  : expired
                                    ? 'bg-slate-800 text-slate-400'
                                    : 'bg-emerald-500/20 text-emerald-300'
                              }`}
                            >
                              {isRevoked ? 'REVOKED' : expired ? 'EXPIRED' : 'ACTIVE'}
                            </span>
                            <span className="mono text-[9px] text-slate-400">
                              {formatDurationLabel(item.duration)}
                            </span>
                          </div>
                          <div className="mono text-[11px] text-teal-300/90 truncate mt-0.5">
                            {item.code}
                          </div>
                        </div>
                        <div className="flex items-center gap-1.5 shrink-0">
                          {!isRevoked && !expired && (
                            <button
                              type="button"
                              disabled={controlBusy === `rev-${item.code}`}
                              onClick={() => handleRevokeSingleCode(item.code)}
                              className="px-2 py-1.5 rounded-lg bg-rose-500/15 hover:bg-rose-500/25 border border-rose-500/30 text-rose-300 text-[10px] font-bold cursor-pointer"
                            >
                              Revoke
                            </button>
                          )}
                          <button
                            type="button"
                            onClick={() => copyText(item.code, item.code)}
                            className="p-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 shrink-0 cursor-pointer"
                            aria-label={`Copy ${item.code}`}
                          >
                            {copiedId === item.code ? (
                              <Check className="w-3.5 h-3.5 text-emerald-400" />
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
            </section>
          </>
        )}
      </main>
    </div>
  );
};
