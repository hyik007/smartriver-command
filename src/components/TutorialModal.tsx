import React, { useEffect, useState } from 'react';
import {
  Activity,
  BellRing,
  BookOpen,
  Camera,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  ClipboardCheck,
  Cpu,
  MapPin,
  Package,
  ShieldCheck,
  Smartphone,
  Sparkles,
  X,
} from 'lucide-react';
import { openInstallPrompt } from './InstallAppPrompt';

interface TutorialModalProps {
  open: boolean;
  isAdmin: boolean;
  userName: string;
  onClose: () => void;
  onSyncGps?: () => void;
  onTestAlarm?: () => void;
}

export const TutorialModal: React.FC<TutorialModalProps> = ({
  open,
  isAdmin,
  userName,
  onClose,
  onSyncGps,
  onTestAlarm,
}) => {
  const [step, setStep] = useState(1);
  const [gpsChecked, setGpsChecked] = useState(false);
  const [alarmChecked, setAlarmChecked] = useState(false);

  useEffect(() => {
    if (open) {
      setStep(1);
    }
  }, [open]);

  if (!open) return null;

  const totalSteps = 5;

  const workerSteps = [
    {
      icon: Sparkles,
      badge: 'Welcome · Field Operations',
      title: `Welcome to SmartRiver, ${userName}`,
      subtitle:
        'This quick tour walks you through your mobile field portal for Sungai Tiram (NODE-01) inspections, emergency dispatches, and equipment logs.',
      body: (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
          <div className="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700">
            <div className="font-extrabold text-teal-600 dark:text-teal-400 mb-1">
              1. Missions & Dispatches
            </div>
            <p className="text-slate-600 dark:text-slate-300 leading-relaxed">
              Accept alerts on-site, check off SOPs in order, attach photo proof, and submit dossiers to HQ.
            </p>
          </div>
          <div className="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700">
            <div className="font-extrabold text-amber-600 dark:text-amber-400 mb-1">
              2. Shift Routine (5 Checks)
            </div>
            <p className="text-slate-600 dark:text-slate-300 leading-relaxed">
              Verify each daily safety & calibration step with your live GPS tag, reading note, and photo.
            </p>
          </div>
          <div className="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700">
            <div className="font-extrabold text-sky-600 dark:text-sky-400 mb-1">
              3. Hardware Stock Control
            </div>
            <p className="text-slate-600 dark:text-slate-300 leading-relaxed">
              Withdraw PPE or replacement sensors with photo proof, or notify HQ when stock hits zero.
            </p>
          </div>
          <div className="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700">
            <div className="font-extrabold text-emerald-600 dark:text-emerald-400 mb-1">
              4. Live GPS & Emergency Siren
            </div>
            <p className="text-slate-600 dark:text-slate-300 leading-relaxed">
              Your transponder streams live coordinates and rings an audible alarm on critical alerts.
            </p>
          </div>
        </div>
      ),
    },
    {
      icon: Cpu,
      badge: 'Step 2 · Sensor Diagnostics',
      title: 'Reading Live Sensor ON / OFF & Faults',
      subtitle:
        'Check the sensor strip at the top of your screen to know immediately whether hardware is live or offline.',
      body: (
        <div className="space-y-2.5 text-xs">
          <div className="flex items-center justify-between p-3 rounded-xl bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-800">
            <div>
              <b className="text-emerald-800 dark:text-emerald-200">ON / OK</b>
              <p className="text-emerald-700/80 dark:text-emerald-300/80 mt-0.5">
                ESP32 posted within 20s and sensor readings are valid.
              </p>
            </div>
            <span className="mono font-extrabold px-2.5 py-1 rounded-full bg-emerald-600 text-white text-[10px]">
              OK
            </span>
          </div>
          <div className="flex items-center justify-between p-3 rounded-xl bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800">
            <div>
              <b className="text-amber-800 dark:text-amber-200">ALERT / DELAYED</b>
              <p className="text-amber-700/80 dark:text-amber-300/80 mt-0.5">
                High gas concentration (≥1500 PPM) or slow ESP32 heartbeat (21–45s).
              </p>
            </div>
            <span className="mono font-extrabold px-2.5 py-1 rounded-full bg-amber-500 text-slate-950 text-[10px]">
              ALERT
            </span>
          </div>
          <div className="flex items-center justify-between p-3 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-800">
            <div>
              <b className="text-rose-800 dark:text-rose-200">FAULT</b>
              <p className="text-rose-700/80 dark:text-rose-300/80 mt-0.5">
                ESP32 is online, but a sensor returned 0 / ADC rail — inspect wiring!
              </p>
            </div>
            <span className="mono font-extrabold px-2.5 py-1 rounded-full bg-rose-600 text-white text-[10px]">
              FAULT
            </span>
          </div>
          <div className="flex items-center justify-between p-3 rounded-xl bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700">
            <div>
              <b className="text-slate-800 dark:text-slate-100">OFF</b>
              <p className="text-slate-500 dark:text-slate-400 mt-0.5">
                ESP32 or 4G RTSP camera is powered off; values shown are cached.
              </p>
            </div>
            <span className="mono font-extrabold px-2.5 py-1 rounded-full bg-slate-600 text-white text-[10px]">
              OFF
            </span>
          </div>
        </div>
      ),
    },
    {
      icon: Camera,
      badge: 'Step 3 · Field Dispatches',
      title: 'Accepting Missions & Attaching Proof Photos',
      subtitle:
        'Follow this 4-part sequence whenever HQ dispatches a mission to your unit:',
      body: (
        <ol className="space-y-2.5 text-xs">
          {[
            ['1. Accept On-Site (500m Geofence)', 'Tap "Accept Mission On-Site & Unlock" once your mandatory shift GPS is synced.'],
            ['2. Complete SOP Steps in Order', 'Verify each checkpoint (01 → 05) sequentially (10s on-site anti-rush pacing applies).'],
            ['3. Live Camera Photo Only', 'Tap "Capture Live Camera Photo" for a fresh GPS + SHA-256 watermarked photo (no old gallery duplicates).'],
            ['4. Submit Detailed Dossier', 'Select Root Cause & Component Used, enter a clear technical note (≥8 chars), and submit to HQ.'],
          ].map(([head, desc]) => (
            <li
              key={head}
              className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700"
            >
              <div className="font-extrabold text-teal-600 dark:text-teal-400">{head}</div>
              <div className="text-slate-600 dark:text-slate-300 mt-0.5">{desc}</div>
            </li>
          ))}
        </ol>
      ),
    },
    {
      icon: ClipboardCheck,
      badge: 'Step 4 · Routine & Stock',
      title: 'Shift Routine & Inventory Accountability',
      subtitle:
        'Every shift check and stock withdrawal is tamper-resistant with GPS + photo proof.',
      body: (
        <div className="space-y-3 text-xs">
          <div className="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700 flex items-start gap-3">
            <ClipboardCheck className="w-5 h-5 text-teal-500 shrink-0 mt-0.5" />
            <div>
              <div className="font-extrabold text-slate-900 dark:text-white">
                Sequential Shift Routine
              </div>
              <p className="text-slate-600 dark:text-slate-300 mt-0.5 leading-relaxed">
                Open the <b>Routine</b> tab and verify WF-01 through WF-05 in order. Enter your field reading and attach a camera or CCTV photo.
              </p>
            </div>
          </div>
          <div className="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700 flex items-start gap-3">
            <Package className="w-5 h-5 text-amber-500 shrink-0 mt-0.5" />
            <div>
              <div className="font-extrabold text-slate-900 dark:text-white">
                Stock Requisitions & Restock Alerts
              </div>
              <p className="text-slate-600 dark:text-slate-300 mt-0.5 leading-relaxed">
                Use the <b>Stock</b> tab to withdraw replacement modules with a reason + proof photo, or tap <b>Request</b> on zero-stock items to alert HQ.
              </p>
            </div>
          </div>
        </div>
      ),
    },
    {
      icon: ShieldCheck,
      badge: 'Step 5 · Readiness Check',
      title: 'Verify Your GPS & Emergency Audio',
      subtitle:
        'Run both quick checks below so HQ sees your live position and your phone rings during emergencies.',
      body: (
        <div className="space-y-3">
          <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700 flex items-center justify-between gap-3">
            <div>
              <div className="text-xs font-extrabold flex items-center gap-1.5">
                <MapPin className="w-4 h-4 text-teal-500" />
                Live GPS Transponder
              </div>
              <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">
                Syncs your current coordinates to the HQ GIS map.
              </p>
            </div>
            <button
              type="button"
              onClick={() => {
                onSyncGps?.();
                setGpsChecked(true);
              }}
              className={`px-3 py-2 rounded-xl text-xs font-bold shrink-0 cursor-pointer transition ${
                gpsChecked
                  ? 'bg-emerald-600 text-white'
                  : 'bg-teal-600 hover:bg-teal-700 text-white'
              }`}
            >
              {gpsChecked ? '✓ GPS Synced' : 'Sync Live GPS'}
            </button>
          </div>

          <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700 flex items-center justify-between gap-3">
            <div>
              <div className="text-xs font-extrabold flex items-center gap-1.5">
                <BellRing className="w-4 h-4 text-amber-500" />
                Emergency Siren & Vibration
              </div>
              <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">
                Confirms audible dispatch siren and notification alerts work.
              </p>
            </div>
            <button
              type="button"
              onClick={() => {
                onTestAlarm?.();
                setAlarmChecked(true);
              }}
              className={`px-3 py-2 rounded-xl text-xs font-bold shrink-0 cursor-pointer transition ${
                alarmChecked
                  ? 'bg-emerald-600 text-white'
                  : 'bg-slate-900 dark:bg-slate-700 hover:bg-slate-800 text-white'
              }`}
            >
              {alarmChecked ? '✓ Alarm Tested' : 'Test Alert'}
            </button>
          </div>
        </div>
      ),
    },
  ];

  const adminSteps = [
    {
      icon: Sparkles,
      badge: 'Welcome · Central Command',
      title: `Welcome to SmartRiver HQ, ${userName}`,
      subtitle:
        'Your unified command console syncs live between the protected Vercel HTTPS gateway and your private EC2 edge AI engine.',
      body: (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
          <div className="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700">
            <div className="font-extrabold text-teal-600 dark:text-teal-400 mb-1">
              Multi-Node Switcher
            </div>
            <p className="text-slate-600 dark:text-slate-300 leading-relaxed">
              Switch stations (`NODE-01`, `NODE-02`, `NODE-03`) right from the top header dropdown.
            </p>
          </div>
          <div className="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700">
            <div className="font-extrabold text-amber-600 dark:text-amber-400 mb-1">
              Live Hardware Controls
            </div>
            <p className="text-slate-600 dark:text-slate-300 leading-relaxed">
              Toggle the warning Beacon, Reset baseline counters, or Broadcast an immediate siren alarm.
            </p>
          </div>
          <div className="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700">
            <div className="font-extrabold text-sky-600 dark:text-sky-400 mb-1">
              °C / °F & Dark Mode
            </div>
            <p className="text-slate-600 dark:text-slate-300 leading-relaxed">
              Use the header buttons anytime to switch temperature units or Nordic Light / Obsidian Dark themes.
            </p>
          </div>
          <div className="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700">
            <div className="font-extrabold text-emerald-600 dark:text-emerald-400 mb-1">
              Re-open Anytime
            </div>
            <p className="text-slate-600 dark:text-slate-300 leading-relaxed">
              Click the <b>Guide</b> button in the top navigation bar whenever you want to revisit this tour.
            </p>
          </div>
        </div>
      ),
    },
    {
      icon: Activity,
      badge: 'Step 2 · Hardware Health',
      title: 'Monitoring ESP32 & Sensor Health',
      subtitle:
        'See instantly if your field hardware is ON & OK, experiencing a wiring FAULT, or powered OFF.',
      body: (
        <div className="space-y-2.5 text-xs">
          <div className="p-3 rounded-xl bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-800">
            <b className="text-emerald-800 dark:text-emerald-200">ESP32 ON / Module OK</b> — Live `POST /api/sensors` heartbeat received in last 20s and sensor readings are in valid operating bounds.
          </div>
          <div className="p-3 rounded-xl bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800">
            <b className="text-amber-800 dark:text-amber-200">ALERT / DELAYED</b> — MQ-2 gas ≥1500 PPM or slow controller heartbeat (21–45s).
          </div>
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-800">
            <b className="text-rose-800 dark:text-rose-200">FAULT</b> — Controller is online, but DHT11 (0/NaN), MQ-2 (0/4095 rail), or Dust sensor reported invalid values.
          </div>
          <div className="p-3 rounded-xl bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700">
            <b className="text-slate-800 dark:text-slate-100">OFF</b> — No ESP32 signal (&gt;45s) or RTSP camera off; KPI cards mark cached readings as `OFF`.
          </div>
        </div>
      ),
    },
    {
      icon: Camera,
      badge: 'Step 3 · AI & Evidence',
      title: 'Optical Surveillance & Forensic Vault',
      subtitle:
        'Monitor the 4G RTSP camera, YOLOv8 scene reasoning, and capture timestamped forensic frames.',
      body: (
        <div className="space-y-3 text-xs text-slate-600 dark:text-slate-300 leading-relaxed">
          <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700">
            <b className="text-slate-900 dark:text-white">Optical Feed & Standby Mode:</b> When your 4G camera is online, the live stream plays automatically. When offline, the standby card masks RTSP credentials safely and lets you force-refresh or capture a verification snapshot anytime.
          </div>
          <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700">
            <b className="text-slate-900 dark:text-white">Forensic Evidence Captures:</b> Every automated AI alert and manual <b>Capture Frame</b> is saved to the Forensic Vault and viewable in full detail under <b>Dossiers</b>.
          </div>
        </div>
      ),
    },
    {
      icon: MapPin,
      badge: 'Step 4 · Dispatch & GIS',
      title: 'Dispatching Field Units, GIS & Routines',
      subtitle:
        'Coordinate field teams in real time from incident creation to compliance closure.',
      body: (
        <div className="space-y-2.5 text-xs">
          <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700">
            <b className="text-teal-600 dark:text-teal-400">Dispatch Unit:</b> Create a CRITICAL/HIGH mission (auto-assigns Hazmat-certified responder if needed) and ring worker alarms immediately.
          </div>
          <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700">
            <b className="text-teal-600 dark:text-teal-400">GIS Map:</b> View all 3 station nodes + active 450m geofence + live responder GPS pins; click <b>Locate</b> on any worker to center the map on them.
          </div>
          <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700">
            <b className="text-teal-600 dark:text-teal-400">Shift Routine:</b> Inspect worker photo proofs for each daily WF-01..WF-05 step, send reminders, or reset steps.
          </div>
        </div>
      ),
    },
    {
      icon: ShieldCheck,
      badge: 'Step 5 · Admin & Mobile APK',
      title: 'Inventory, Security & SmartRiver APK v44.0',
      subtitle:
        'Manage spare parts, field compliance accountability, and distribute iOS Web App & Android APK v44.0.',
      body: (
        <div className="space-y-3 text-xs">
          <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 leading-relaxed">
            Use <b>Inventory</b> to track SKUs, export CSV logs, and audit withdrawal photos. Use <b>Administration</b> to manage RTSP endpoints, Strict 500m Geofence enforcement, and Anti-Cheat Compliance Flags.
          </div>
          <div className="p-4 rounded-2xl bg-teal-50 dark:bg-teal-950/30 border border-teal-200 dark:border-teal-800 flex items-center justify-between gap-3">
            <div>
              <div className="font-extrabold text-teal-900 dark:text-teal-200">
                SmartRiver iOS &amp; Android App Ready
              </div>
              <div className="text-[11px] text-teal-700 dark:text-teal-300 mt-0.5">
                Supports iPhone Add to Home Screen / WebClip plus Android APK v44.0 with live camera proof &amp; Mock-GPS guard.
              </div>
            </div>
            <button
              type="button"
              onClick={() => {
                onClose();
                openInstallPrompt();
              }}
              className="px-3.5 py-2 rounded-xl bg-teal-600 hover:bg-teal-700 text-white text-xs font-bold flex items-center gap-1.5 shrink-0 cursor-pointer"
            >
              <Smartphone className="w-3.5 h-3.5" />
              Install App
            </button>
          </div>
        </div>
      ),
    },
  ];

  const steps = isAdmin ? adminSteps : workerSteps;
  const current = steps[step - 1] || steps[0];
  const StepIcon = current.icon;

  return (
    <div
      className="fixed inset-0 z-[110] bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4"
      onClick={onClose}
    >
      <div
        className="w-full max-w-xl rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-900 dark:text-white shadow-2xl overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Top Progress Header */}
        <div className="px-6 pt-5 pb-4 border-b border-slate-100 dark:border-slate-800">
          <div className="flex items-center justify-between gap-3 mb-3">
            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-teal-50 dark:bg-teal-950/60 text-teal-700 dark:text-teal-300 text-[11px] font-extrabold">
              <BookOpen className="w-3.5 h-3.5" />
              {current.badge}
            </span>
            <div className="flex items-center gap-2">
              <span className="mono text-[11px] font-bold text-slate-400">
                {step} / {totalSteps}
              </span>
              <button
                type="button"
                onClick={onClose}
                className="p-1.5 rounded-xl hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-400 cursor-pointer"
                title="Close Guide"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          </div>

          <div className="grid grid-cols-5 gap-1.5">
            {[1, 2, 3, 4, 5].map((i) => (
              <button
                key={i}
                type="button"
                onClick={() => setStep(i)}
                className={`h-1.5 rounded-full transition-all cursor-pointer ${
                  i <= step ? 'bg-teal-600' : 'bg-slate-200 dark:bg-slate-800'
                }`}
                aria-label={`Jump to step ${i}`}
              />
            ))}
          </div>
        </div>

        {/* Step Content */}
        <div className="p-6 space-y-4 max-h-[65vh] overflow-y-auto">
          <div className="flex items-start gap-3">
            <div className="w-10 h-10 rounded-2xl bg-teal-600 text-white flex items-center justify-center shrink-0 shadow-md shadow-teal-600/20">
              <StepIcon className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-lg font-extrabold leading-snug">{current.title}</h3>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-1 leading-relaxed">
                {current.subtitle}
              </p>
            </div>
          </div>

          <div>{current.body}</div>
        </div>

        {/* Footer Controls */}
        <div className="px-6 py-4 bg-slate-50 dark:bg-slate-950/60 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between gap-2">
          <button
            type="button"
            onClick={onClose}
            className="text-xs font-bold text-slate-500 hover:text-slate-800 dark:hover:text-slate-200 cursor-pointer px-2 py-1.5"
          >
            Skip Tour
          </button>

          <div className="flex items-center gap-2">
            {step > 1 && (
              <button
                type="button"
                onClick={() => setStep((s) => Math.max(1, s - 1))}
                className="px-3.5 py-2 rounded-xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-bold flex items-center gap-1 cursor-pointer"
              >
                <ChevronLeft className="w-3.5 h-3.5" />
                Back
              </button>
            )}
            {step < totalSteps ? (
              <button
                type="button"
                onClick={() => setStep((s) => Math.min(totalSteps, s + 1))}
                className="px-4 py-2 rounded-xl bg-teal-600 hover:bg-teal-700 text-white text-xs font-bold flex items-center gap-1 shadow-sm cursor-pointer"
              >
                Next
                <ChevronRight className="w-3.5 h-3.5" />
              </button>
            ) : (
              <button
                type="button"
                onClick={onClose}
                className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold flex items-center gap-1.5 shadow-sm cursor-pointer"
              >
                <CheckCircle2 className="w-3.5 h-3.5" />
                Get Started
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
