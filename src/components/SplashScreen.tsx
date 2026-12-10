import React, { useEffect, useState } from 'react';
import { Waves } from 'lucide-react';

interface SplashScreenProps {
  ready: boolean;
}

export const SplashScreen: React.FC<SplashScreenProps> = ({ ready }) => {
  const [minElapsed, setMinElapsed] = useState(false);
  const [fading, setFading] = useState(false);
  const [gone, setGone] = useState(false);

  useEffect(() => {
    const t = window.setTimeout(() => setMinElapsed(true), 450);
    return () => window.clearTimeout(t);
  }, []);

  useEffect(() => {
    if (!minElapsed) return;
    const waitReady = ready ? 0 : 700;
    const tFade = window.setTimeout(() => setFading(true), waitReady);
    const tGone = window.setTimeout(() => setGone(true), waitReady + 250);
    return () => {
      window.clearTimeout(tFade);
      window.clearTimeout(tGone);
    };
  }, [minElapsed, ready]);

  if (gone) return null;

  return (
    <div
      data-testid="splash-screen"
      className={`fixed inset-0 z-[220] bg-white text-slate-900 flex flex-col items-center justify-center px-6 transition-opacity duration-300 ${
        fading ? 'opacity-0 pointer-events-none' : 'opacity-100'
      }`}
    >
      <div className="flex flex-col items-center text-center max-w-xs w-full">
        <div className="w-14 h-14 rounded-2xl bg-slate-900 text-white flex items-center justify-center shadow-sm mb-4">
          <Waves className="w-7 h-7 text-teal-400" />
        </div>
        <h1 className="text-xl font-bold tracking-tight text-slate-900">SmartRiver</h1>
        <p className="text-xs text-slate-500 mt-1">Sungai Tiram Field &amp; Station Tracking</p>
        <div className="w-36 h-1 rounded-full bg-slate-100 overflow-hidden mt-6">
          <div className="h-full w-1/2 rounded-full bg-teal-600 animate-sr-splash-bar" />
        </div>
      </div>
    </div>
  );
};
