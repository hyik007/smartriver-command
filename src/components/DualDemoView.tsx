import React, { useState } from 'react';
import { Columns2, ExternalLink, Lock, Monitor, RefreshCw, Smartphone, Waves, Wifi, BatteryCharging } from 'lucide-react';

type DemoLayout = 'split' | 'hq' | 'android';

export const DualDemoView: React.FC = () => {
  const [layout, setLayout] = useState<DemoLayout>('split');
  const [reloadNonce, setReloadNonce] = useState(0);

  const nowTime = new Date().toTimeString().slice(0, 5);
  const hqSrc = `/?session=hq&v=${reloadNonce}`;
  const workerSrc = `/?session=worker&v=${reloadNonce}`;

  return (
    <div className="min-h-[100dvh] lg:h-[100dvh] w-full bg-slate-950 text-slate-100 flex flex-col overflow-x-hidden lg:overflow-hidden">
      {/* Top Demo Command Bar */}
      <header className="shrink-0 border-b border-slate-800 bg-slate-900/95 px-3 sm:px-5 py-2.5 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="w-8 h-8 rounded-xl bg-teal-600 text-white flex items-center justify-center shrink-0">
            <Waves className="w-4 h-4" />
          </div>
          <div className="min-w-0">
            <div className="text-sm font-bold text-white leading-tight truncate">
              SmartRiver · 1-Click Live Dual Demo
            </div>
            <div className="text-[11px] text-teal-300/90 truncate">
              Chrome Desktop (HQ Admin) + Android PWA (Field Worker) · Isolated Live Sessions
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          <div className="inline-flex rounded-xl bg-slate-800/90 p-1 border border-slate-700/80">
            <button
              type="button"
              onClick={() => setLayout('split')}
              className={`px-2.5 py-1 rounded-lg text-xs font-semibold flex items-center gap-1.5 cursor-pointer transition ${
                layout === 'split'
                  ? 'bg-teal-600 text-white shadow-xs'
                  : 'text-slate-300 hover:text-white'
              }`}
            >
              <Columns2 className="w-3.5 h-3.5" />
              <span>Split View</span>
            </button>
            <button
              type="button"
              onClick={() => setLayout('hq')}
              className={`px-2.5 py-1 rounded-lg text-xs font-semibold flex items-center gap-1.5 cursor-pointer transition ${
                layout === 'hq'
                  ? 'bg-teal-600 text-white shadow-xs'
                  : 'text-slate-300 hover:text-white'
              }`}
            >
              <Monitor className="w-3.5 h-3.5" />
              <span>HQ Chrome</span>
            </button>
            <button
              type="button"
              onClick={() => setLayout('android')}
              className={`px-2.5 py-1 rounded-lg text-xs font-semibold flex items-center gap-1.5 cursor-pointer transition ${
                layout === 'android'
                  ? 'bg-teal-600 text-white shadow-xs'
                  : 'text-slate-300 hover:text-white'
              }`}
            >
              <Smartphone className="w-3.5 h-3.5" />
              <span>Android Worker</span>
            </button>
          </div>

          <button
            type="button"
            onClick={() => setReloadNonce((n) => n + 1)}
            className="px-2.5 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-semibold text-slate-200 flex items-center gap-1.5 cursor-pointer transition"
            title="Reload both live frames"
          >
            <RefreshCw className="w-3.5 h-3.5 text-teal-400" />
            <span className="hidden sm:inline">Reload Both</span>
          </button>

          <button
            type="button"
            onClick={async () => {
              await fetch('/api/deactivate', { method: 'POST', credentials: 'include' }).catch(() => {});
              window.location.reload();
            }}
            className="px-2.5 py-1.5 rounded-xl bg-amber-500/15 hover:bg-amber-500/25 border border-amber-500/30 text-xs font-semibold text-amber-300 flex items-center gap-1.5 cursor-pointer transition"
            title="Lock portal and require activation code again"
          >
            <Lock className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">Lock</span>
          </button>

          <a
            href="/"
            className="px-2.5 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-semibold text-slate-300 hover:text-white flex items-center gap-1.5 transition"
          >
            <ExternalLink className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">Single Mode</span>
          </a>
        </div>
      </header>

      {/* Responsive Dual-View Stage — CSS visibility preserves signed-in sessions across view toggles */}
      <main className="flex-1 min-h-0 p-3 sm:p-4 flex flex-col lg:flex-row items-stretch justify-center gap-4 overflow-y-auto lg:overflow-hidden">
        {/* LEFT: Chrome Desktop HQ Admin Window */}
        <section
          className={`flex-1 min-w-0 min-h-[540px] lg:min-h-0 flex-col rounded-2xl overflow-hidden border border-slate-700/80 bg-slate-900 shadow-2xl ${
            layout === 'android' ? 'hidden' : 'flex'
          }`}
        >
          {/* Chrome Desktop Titlebar */}
          <div className="shrink-0 h-10 bg-slate-800/95 border-b border-slate-700/80 px-3 flex items-center justify-between gap-3">
            <div className="flex items-center gap-1.5">
              <span className="w-2.5 h-2.5 rounded-full bg-rose-500/90" />
              <span className="w-2.5 h-2.5 rounded-full bg-amber-400/90" />
              <span className="w-2.5 h-2.5 rounded-full bg-emerald-500/90" />
              <span className="ml-2 text-[11px] font-semibold text-slate-200 hidden sm:inline">
                Chrome Desktop · HQ Admin
              </span>
            </div>
            <div className="flex-1 max-w-md h-6 rounded-full bg-slate-900/90 border border-slate-700/70 px-3 flex items-center justify-between text-[11px] text-slate-400 mono truncate">
              <span className="truncate">https://smartriver-command.vercel.app</span>
              <span className="text-[10px] font-bold text-teal-400 ml-2 shrink-0">HQ-ADMIN-01</span>
            </div>
            <a
              href="/?session=hq"
              target="_blank"
              rel="noreferrer"
              className="text-[11px] text-slate-400 hover:text-teal-300 flex items-center gap-1 shrink-0"
              title="Open HQ Admin in full tab"
            >
              <ExternalLink className="w-3 h-3" />
            </a>
          </div>
          <iframe
            key={`hq-${reloadNonce}`}
            src={hqSrc}
            title="SmartRiver HQ Admin Chrome Desktop"
            className="flex-1 w-full h-full border-0 bg-white"
            allow="geolocation; camera; fullscreen"
          />
        </section>

        {/* RIGHT: Android Smartphone Worker PWA Frame */}
        <section
          className={`shrink-0 flex-col items-center justify-center ${
            layout === 'hq' ? 'hidden' : 'flex'
          } ${layout === 'android' ? 'w-full' : 'w-full lg:w-[402px] xl:w-[416px]'}`}
        >
          <div className="w-full max-w-[410px] h-[760px] lg:h-full max-h-[880px] rounded-[38px] p-[10px] bg-gradient-to-b from-slate-700 via-slate-800 to-slate-900 shadow-[0_24px_60px_rgba(0,0,0,0.65)] border border-slate-600/80 flex flex-col">
            {/* Android Screen Inner */}
            <div className="flex-1 min-h-0 rounded-[29px] overflow-hidden bg-white flex flex-col relative">
              {/* Android Status Bar with Punch-Hole Camera */}
              <div className="shrink-0 h-8 bg-slate-950 text-white px-4 flex items-center justify-between text-[11px] font-semibold select-none">
                <span className="mono">{nowTime}</span>
                <div className="w-3.5 h-3.5 rounded-full bg-slate-800 border border-slate-700" />
                <div className="flex items-center gap-1.5 text-slate-200">
                  <span className="text-[10px] text-teal-300 font-bold">5G</span>
                  <Wifi className="w-3 h-3" />
                  <BatteryCharging className="w-3.5 h-3.5 text-emerald-400" />
                </div>
              </div>

              {/* Live Worker PWA Iframe */}
              <iframe
                key={`worker-${reloadNonce}`}
                src={workerSrc}
                title="SmartRiver Field Worker Android PWA"
                className="flex-1 w-full h-full border-0 bg-white"
                allow="geolocation; camera; fullscreen"
              />

              {/* Android Gesture Navigation Pill */}
              <div className="shrink-0 h-5 bg-slate-950/95 flex items-center justify-center">
                <div className="w-28 h-1 rounded-full bg-slate-400/70" />
              </div>
            </div>
          </div>
          <div className="mt-1.5 flex items-center gap-2 text-[11px] text-slate-400">
            <Smartphone className="w-3 h-3 text-teal-400" />
            <span>Android PWA · WORKER-01</span>
            <a
              href="/?session=worker"
              target="_blank"
              rel="noreferrer"
              className="text-teal-400 hover:underline inline-flex items-center gap-0.5"
            >
              Pop out <ExternalLink className="w-2.5 h-2.5" />
            </a>
          </div>
        </section>
      </main>
    </div>
  );
};
