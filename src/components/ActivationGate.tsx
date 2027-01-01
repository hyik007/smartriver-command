import React, { useEffect, useState } from 'react';
import { KeyRound, Lock, MessageCircle, ShieldCheck, Waves } from 'lucide-react';

interface ActivationGateProps {
  children: React.ReactNode;
}

const WHATSAPP_URL =
  'https://wa.me/60107681707?text=' +
  encodeURIComponent(
    "Hi Hong Yik, I'd like to request an activation code to test SmartRiver Command."
  );

export const ActivationGate: React.FC<ActivationGateProps> = ({ children }) => {
  const [checking, setChecking] = useState(true);
  const [activated, setActivated] = useState(false);
  const [code, setCode] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    let alive = true;
    fetch('/api/access', { credentials: 'include', cache: 'no-store' })
      .then(async (res) => {
        if (!res.ok) {
          // If local dev server doesn't host /api/access, allow local dev seamlessly
          if (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1') {
            if (alive) setActivated(true);
            return;
          }
          if (alive) setActivated(false);
          return;
        }
        const data = (await res.json()) as { gate_enabled?: boolean; activated?: boolean };
        if (alive) {
          setActivated(Boolean(data.activated || data.gate_enabled === false));
        }
      })
      .catch(() => {
        if (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1') {
          if (alive) setActivated(true);
        } else if (alive) {
          setActivated(false);
        }
      })
      .finally(() => {
        if (alive) setChecking(false);
      });
    return () => {
      alive = false;
    };
  }, []);

  const handleActivate = async (e: React.FormEvent) => {
    e.preventDefault();
    const cleaned = code.trim();
    if (!cleaned) {
      setError('Please enter your activation code.');
      return;
    }
    setSubmitting(true);
    setError('');
    try {
      const res = await fetch('/api/activate', {
        method: 'POST',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code: cleaned }),
      });
      const data = (await res.json().catch(() => ({}))) as { activated?: boolean; error?: string };
      if (!res.ok || !data.activated) {
        setError(data.error || 'Invalid activation code. Please contact Law Hong Yik for access.');
        return;
      }
      setActivated(true);
      setCode('');
    } catch {
      setError('Could not verify code right now. Please check your connection and try again.');
    } finally {
      setSubmitting(false);
    }
  };

  if (checking) {
    return (
      <div className="min-h-[100dvh] w-full bg-slate-950 text-slate-200 flex items-center justify-center p-6">
        <div className="flex flex-col items-center gap-3 text-center">
          <div className="w-11 h-11 rounded-2xl bg-teal-600/20 border border-teal-500/40 flex items-center justify-center">
            <Waves className="w-5 h-5 text-teal-400 animate-pulse" />
          </div>
          <div className="text-xs font-semibold text-slate-400 tracking-wide">
            Verifying SmartRiver Command access...
          </div>
        </div>
      </div>
    );
  }

  if (activated) {
    return <>{children}</>;
  }

  return (
    <div className="min-h-[100dvh] w-full bg-slate-950 text-slate-100 flex items-center justify-center p-4 sm:p-6">
      <div className="w-full max-w-md rounded-3xl bg-slate-900/95 border border-slate-800 shadow-2xl overflow-hidden">
        {/* Top Accent Strip */}
        <div className="h-1.5 w-full bg-gradient-to-r from-teal-500 via-sky-500 to-emerald-500" />

        <div className="p-6 sm:p-7 space-y-5">
          {/* Header */}
          <div className="flex items-start justify-between gap-3">
            <div className="flex items-center gap-3">
              <div className="w-11 h-11 rounded-2xl bg-teal-600 text-white flex items-center justify-center shadow-md shrink-0">
                <Waves className="w-5 h-5" />
              </div>
              <div>
                <h1 className="text-base font-bold text-white leading-tight">
                  SmartRiver Command
                </h1>
                <p className="text-xs text-slate-400 mt-0.5">
                  Solar IoT &amp; YOLO11n River Surveillance
                </p>
              </div>
            </div>
            <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-amber-500/15 border border-amber-500/30 text-amber-300 text-[11px] font-bold shrink-0">
              <Lock className="w-3 h-3" />
              Protected
            </span>
          </div>

          {/* Clear Notice */}
          <div className="rounded-2xl bg-slate-800/70 border border-slate-700/80 p-3.5 text-xs text-slate-300 leading-relaxed space-y-1.5">
            <div className="flex items-center gap-1.5 text-teal-300 font-bold">
              <ShieldCheck className="w-4 h-4 shrink-0" />
              <span>Activation Code Required</span>
            </div>
            <p>
              This live monitoring portal is connected to active field hardware and cloud AI
              services. Enter an activation code to unlock the HQ Dashboard and Field Worker PWA.
            </p>
          </div>

          {/* Activation Form */}
          <form onSubmit={handleActivate} className="space-y-3">
            <div>
              <label
                htmlFor="sr-activation-code"
                className="block text-xs font-semibold text-slate-300 mb-1.5"
              >
                Activation Code
              </label>
              <div className="relative">
                <KeyRound className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
                <input
                  id="sr-activation-code"
                  data-testid="activation-code-input"
                  type="password"
                  autoComplete="off"
                  spellCheck={false}
                  value={code}
                  onChange={(e) => {
                    setCode(e.target.value);
                    if (error) setError('');
                  }}
                  placeholder="Enter activation code (e.g. SRC-...)"
                  className="w-full pl-10 pr-3.5 py-2.5 rounded-xl bg-slate-950 border border-slate-700 focus:border-teal-500 focus:outline-none text-sm mono text-white placeholder:text-slate-500"
                />
              </div>
            </div>

            {error && (
              <div
                role="alert"
                data-testid="activation-error"
                className="p-2.5 rounded-xl bg-rose-500/15 border border-rose-500/40 text-rose-200 text-xs font-medium"
              >
                {error}
              </div>
            )}

            <button
              type="submit"
              data-testid="activation-submit-btn"
              disabled={submitting}
              className="w-full py-2.5 rounded-xl bg-teal-600 hover:bg-teal-500 disabled:opacity-50 text-white text-sm font-bold flex items-center justify-center gap-2 cursor-pointer transition"
            >
              <Lock className="w-4 h-4" />
              {submitting ? 'Verifying Code...' : 'Unlock Live System'}
            </button>
          </form>

          {/* Contact Owner CTA */}
          <div className="pt-3 border-t border-slate-800 space-y-2.5">
            <p className="text-[11px] text-slate-400 text-center">
              Need a demo code for evaluation, municipal pilot, or review?
            </p>
            <a
              href={WHATSAPP_URL}
              target="_blank"
              rel="noreferrer"
              className="w-full py-2.5 px-4 rounded-xl bg-emerald-600/20 hover:bg-emerald-600/30 border border-emerald-500/40 text-emerald-300 text-xs font-bold flex items-center justify-center gap-2 transition"
            >
              <MessageCircle className="w-4 h-4" />
              Contact Law Hong Yik on WhatsApp (+60 10-768 1707)
            </a>
          </div>

          <p className="text-[10px] text-slate-500 text-center leading-relaxed">
            © 2026–2027 Law Hong Yik &amp; Tan Chun Kiat · Southern University College · All Rights Reserved
          </p>
        </div>
      </div>
    </div>
  );
};
