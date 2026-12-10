import React, { useEffect, useState } from 'react';
import {
  CheckCircle2,
  Compass,
  Download,
  ExternalLink,
  PlusSquare,
  Share,
  ShieldCheck,
  Smartphone,
  Sparkles,
  X,
} from 'lucide-react';
import { detectMobileOs, isStandaloneInstalledApp } from '../lib/api';

interface BeforeInstallPromptEvent extends Event {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: 'accepted' | 'dismissed' }>;
}

const HTTPS_APP_URL = 'https://smartriver-command.vercel.app/';

export function openInstallPrompt(): void {
  if (typeof window !== 'undefined') {
    window.dispatchEvent(new CustomEvent('sr-open-install-prompt'));
  }
}

export const InstallAppPrompt: React.FC = () => {
  const [open, setOpen] = useState(false);
  const [dismissed, setDismissed] = useState(() => {
    try {
      return sessionStorage.getItem('sr_install_dismissed') === '1';
    } catch {
      return false;
    }
  });
  const [osTab, setOsTab] = useState<'ios' | 'android'>(() =>
    detectMobileOs() === 'android' ? 'android' : 'ios'
  );
  const [deferredPrompt, setDeferredPrompt] =
    useState<BeforeInstallPromptEvent | null>(null);
  const [pwaInstalled, setPwaInstalled] = useState(false);

  const isStandalone = isStandaloneInstalledApp();
  const isInsecureHttp =
    typeof window !== 'undefined' &&
    window.location.protocol === 'http:' &&
    window.location.hostname !== 'localhost' &&
    window.location.hostname !== '127.0.0.1';

  useEffect(() => {
    const mobileOs = detectMobileOs();
    if (mobileOs === 'android') setOsTab('android');
    else if (mobileOs === 'ios') setOsTab('ios');

    const handleBeforeInstall = (e: Event) => {
      e.preventDefault();
      setDeferredPrompt(e as BeforeInstallPromptEvent);
      if (detectMobileOs() !== 'ios') {
        setOsTab('android');
      }
    };

    const handleAppInstalled = () => {
      setPwaInstalled(true);
      setDeferredPrompt(null);
      setOpen(false);
    };

    const handleManualOpen = () => {
      const os = detectMobileOs();
      if (os === 'android') setOsTab('android');
      else if (os === 'ios') setOsTab('ios');
      setOpen(true);
    };

    window.addEventListener('beforeinstallprompt', handleBeforeInstall);
    window.addEventListener('appinstalled', handleAppInstalled);
    window.addEventListener('sr-open-install-prompt', handleManualOpen);

    return () => {
      window.removeEventListener('beforeinstallprompt', handleBeforeInstall);
      window.removeEventListener('appinstalled', handleAppInstalled);
      window.removeEventListener('sr-open-install-prompt', handleManualOpen);
    };
  }, [isStandalone]);

  const dismissPrompt = () => {
    setOpen(false);
    setDismissed(true);
    try {
      sessionStorage.setItem('sr_install_dismissed', '1');
    } catch {
      /* ignore */
    }
  };

  const triggerNativePwaInstall = async () => {
    if (!deferredPrompt) return;
    await deferredPrompt.prompt();
    const choice = await deferredPrompt.userChoice;
    if (choice.outcome === 'accepted') {
      setPwaInstalled(true);
      setOpen(false);
    }
    setDeferredPrompt(null);
  };

  if (isStandalone || pwaInstalled || (!open && dismissed)) {
    return null;
  }

  return (
    <>
      {open && (
        <div
          className="fixed inset-0 z-[130] bg-slate-950/75 backdrop-blur-sm flex items-end sm:items-center justify-center p-0 sm:p-4"
          onClick={dismissPrompt}
          data-testid="install-app-modal"
        >
          <div
            className="w-full sm:max-w-md rounded-t-3xl sm:rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-900 dark:text-white shadow-2xl overflow-hidden pb-[max(0.75rem,env(safe-area-inset-bottom))]"
            onClick={(e) => e.stopPropagation()}
          >
            {/* Compact Header */}
            <div className="bg-slate-950 text-white px-4 py-3.5 flex items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <img
                  src="/apple-touch-icon.png"
                  alt="SmartRiver App Icon"
                  className="w-10 h-10 rounded-xl border border-teal-400/40 shadow-md shrink-0"
                />
                <div>
                  <div className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-teal-500/20 text-teal-300 text-[10px] font-extrabold uppercase tracking-wider mb-0.5">
                    <Sparkles className="w-2.5 h-2.5" />
                    Phone Detected
                  </div>
                  <h3 className="text-sm font-extrabold tracking-tight leading-tight">
                    Install SmartRiver
                  </h3>
                </div>
              </div>
              <button
                type="button"
                onClick={dismissPrompt}
                aria-label="Dismiss install prompt"
                className="p-2 rounded-xl bg-slate-800/80 hover:bg-slate-700 text-slate-300 cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* Compact HTTP -> HTTPS bar for iPhone GPS/Camera */}
            {isInsecureHttp && (
              <div className="mx-4 mt-3 px-3 py-2 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-300 dark:border-amber-700 text-amber-900 dark:text-amber-200 flex items-center justify-between gap-2 text-xs">
                <span className="font-bold flex items-center gap-1.5 truncate">
                  <ShieldCheck className="w-4 h-4 text-amber-600 shrink-0" />
                  HTTPS needed for GPS &amp; Cam
                </span>
                <a
                  href={HTTPS_APP_URL}
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-amber-600 text-white text-[11px] font-bold shrink-0"
                >
                  <ExternalLink className="w-3 h-3" />
                  Open
                </a>
              </div>
            )}

            {/* OS Selector Tabs */}
            <div className="px-4 pt-3">
              <div className="grid grid-cols-2 gap-1.5 p-1 rounded-2xl bg-slate-100 dark:bg-slate-800">
                <button
                  type="button"
                  onClick={() => setOsTab('ios')}
                  className={`py-2 px-2.5 rounded-xl text-xs font-extrabold transition cursor-pointer flex items-center justify-center gap-1.5 ${
                    osTab === 'ios'
                      ? 'bg-white dark:bg-slate-900 text-slate-900 dark:text-white shadow-sm'
                      : 'text-slate-500 dark:text-slate-400'
                  }`}
                >
                  <Compass className="w-3.5 h-3.5 text-teal-600" />
                  iPhone / iOS
                </button>
                <button
                  type="button"
                  onClick={() => setOsTab('android')}
                  className={`py-2 px-2.5 rounded-xl text-xs font-extrabold transition cursor-pointer flex items-center justify-center gap-1.5 ${
                    osTab === 'android'
                      ? 'bg-white dark:bg-slate-900 text-slate-900 dark:text-white shadow-sm'
                      : 'text-slate-500 dark:text-slate-400'
                  }`}
                >
                  <Smartphone className="w-3.5 h-3.5 text-emerald-600" />
                  Android APK
                </button>
              </div>
            </div>

            {/* Body */}
            <div className="p-4 space-y-3">
              {osTab === 'ios' ? (
                <>
                  <div className="grid grid-cols-3 gap-2 text-center">
                    <div className="p-2.5 rounded-2xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700 flex flex-col items-center gap-1">
                      <Share className="w-5 h-5 text-sky-500" />
                      <div className="text-[11px] font-extrabold">1. Share</div>
                      <div className="text-[10px] text-slate-500">Safari bar</div>
                    </div>
                    <div className="p-2.5 rounded-2xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700 flex flex-col items-center gap-1">
                      <PlusSquare className="w-5 h-5 text-teal-500" />
                      <div className="text-[11px] font-extrabold">2. Home</div>
                      <div className="text-[10px] text-slate-500">Add to Home</div>
                    </div>
                    <div className="p-2.5 rounded-2xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700 flex flex-col items-center gap-1">
                      <CheckCircle2 className="w-5 h-5 text-emerald-500" />
                      <div className="text-[11px] font-extrabold">3. Add</div>
                      <div className="text-[10px] text-slate-500">Full screen</div>
                    </div>
                  </div>

                  <a
                    href="/download_ios_profile"
                    className="w-full py-3 px-4 rounded-2xl bg-teal-600 hover:bg-teal-700 text-white text-xs font-extrabold flex items-center justify-center gap-2 shadow-sm transition"
                  >
                    <Download className="w-4 h-4" />
                    1-Tap iOS Profile
                  </a>
                </>
              ) : (
                <>
                  {deferredPrompt && (
                    <button
                      type="button"
                      onClick={triggerNativePwaInstall}
                      className="w-full py-2.5 px-4 rounded-2xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-extrabold flex items-center justify-center gap-2 shadow-md cursor-pointer transition"
                    >
                      <CheckCircle2 className="w-4 h-4" />
                      Quick Install Web App
                    </button>
                  )}

                  <div className="grid grid-cols-3 gap-2 text-center">
                    <div className="py-2 rounded-xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700 text-[11px] font-bold text-teal-600 dark:text-teal-300">
                      GPS Lock
                    </div>
                    <div className="py-2 rounded-xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700 text-[11px] font-bold text-sky-600 dark:text-sky-300">
                      Live Cam
                    </div>
                    <div className="py-2 rounded-xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700 text-[11px] font-bold text-amber-600 dark:text-amber-300">
                      Siren Alert
                    </div>
                  </div>

                  <a
                    href="/SmartRiver.apk"
                    download="SmartRiver.apk"
                    className="w-full py-3 px-4 rounded-2xl bg-teal-600 hover:bg-teal-700 text-white text-xs font-extrabold flex items-center justify-center gap-2 shadow-sm transition"
                  >
                    <Download className="w-4 h-4" />
                    Download APK v44.0
                  </a>
                </>
              )}

              <button
                type="button"
                onClick={dismissPrompt}
                className="w-full py-2.5 rounded-xl bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-600 dark:text-slate-300 text-xs font-bold cursor-pointer transition"
              >
                Continue in Browser
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
};
