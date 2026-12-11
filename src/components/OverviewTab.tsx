import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  Activity,
  Camera,
  CheckCircle2,
  Cpu,
  ExternalLink,
  Eye,
  Flame,
  MapPin,
  Maximize2,
  Radio,
  RefreshCw,
  RotateCcw,
  Send,
  ShieldCheck,
  Smartphone,
  Thermometer,
  Video,
  Waves,
  Wind,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  api,
  calcDistanceMeters,
  cleanText,
  isAdminRole,
  maskRtspUrl,
  normalizeGalleryItem,
} from '../lib/api';
import { getLiveBoxCoords, SUNGAI_TIRAM_BOX } from '../lib/riverMap';
import { dedupePhotos, resolveEvidenceUrl } from '../lib/dailyReport';
import type {
  AdminTabId,
  HazeResponse,
  MissionTask,
  NormalizedGalleryEntry,
  RbacState,
  SensorsResponse,
} from '../types';

interface OverviewTabProps {
  sensorsData: SensorsResponse;
  hazeData: HazeResponse;
  rbacData: RbacState;
  tempUnit: 'C' | 'F';
  actorId: string;
  onOpenDispatch: () => void;
  onInspectDossier: (task: MissionTask) => void;
  onInspectEvidence: (entry: NormalizedGalleryEntry) => void;
  onLocateWorker: (lat: number, lon: number, label: string) => void;
  onRelocateBox?: () => void;
  onSwitchTab: (tab: AdminTabId) => void;
  onRefresh: () => void;
  showToast: (msg: string) => void;
}

type TrendMetric = 'gas' | 'risk' | 'temp' | 'dust';

export const OverviewTab: React.FC<OverviewTabProps> = ({
  sensorsData,
  hazeData,
  rbacData,
  tempUnit,
  actorId,
  onOpenDispatch,
  onInspectDossier,
  onInspectEvidence,
  onLocateWorker,
  onRelocateBox,
  onSwitchTab,
  onRefresh,
  showToast,
}) => {
  const [forceLiveFeed, setForceLiveFeed] = useState(false);
  const [streamNonce, setStreamNonce] = useState(() => Date.now());
  const [trendMetric, setTrendMetric] = useState<TrendMetric>('gas');
  const [busyAction, setBusyAction] = useState('');
  const prevStreamOnlineRef = useRef<boolean>(Boolean(sensorsData.telemetry?.stream_online));
  const streamRetryTimerRef = useRef<number | null>(null);

  const activeDevId = sensorsData.active_device || 'NODE-01';
  const activeNode = sensorsData.devices?.[activeDevId];
  const liveBox = getLiveBoxCoords(sensorsData.devices, activeDevId, rbacData.box_location);
  const nodeLat = liveBox.lat;
  const nodeLon = liveBox.lon;
  const sensors = sensorsData.sensors;
  const tel = sensorsData.telemetry;
  const dr = sensorsData.deep_reasoning;
  const boxRadiusM = rbacData.security_policy?.box_radius_m ?? 100;

  const riskScore = Math.round(Number(tel?.risk_score ?? 7));
  const statusUpper = String(tel?.status || 'SAFE').toUpperCase();
  const isCritical = riskScore >= 70 || statusUpper.includes('DANGER') || statusUpper.includes('CRITICAL');
  const isElevated = !isCritical && (riskScore >= 40 || statusUpper.includes('WARN') || statusUpper.includes('ELEVATED'));

  const bannerTone = isCritical
    ? {
        border: 'border-l-rose-500',
        badge: 'bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-950/60 dark:text-rose-300 dark:border-rose-800',
        title: `Critical Alert · ${tel?.incident_cat || 'River Hazard'}`,
      }
    : isElevated
      ? {
          border: 'border-l-amber-500',
          badge: 'bg-amber-50 text-amber-800 border-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-800',
          title: `Elevated Reading · ${tel?.incident_cat || 'Advisory'}`,
        }
      : {
          border: 'border-l-emerald-500',
          badge: 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/60 dark:text-emerald-300 dark:border-emerald-800',
          title: 'Normal Conditions',
        };

  const displayTemp =
    tempUnit === 'F'
      ? `${((Number(sensors?.temperature || 25) * 9) / 5 + 32).toFixed(1)}°F`
      : `${Number(sensors?.temperature || 25).toFixed(1)}°C`;

  const workers = useMemo(
    () => Object.values(rbacData.users || {}).filter((u) => !isAdminRole(u.role)),
    [rbacData.users]
  );

  const openTasks = useMemo(
    () => (rbacData.tasks || []).filter((t) => t.status !== 'COMPLETED' && t.status !== 'VERIFIED'),
    [rbacData.tasks]
  );

  useEffect(() => {
    const onlineNow = Boolean(tel?.stream_online);
    if (onlineNow && !prevStreamOnlineRef.current) {
      setStreamNonce(Date.now());
    }
    prevStreamOnlineRef.current = onlineNow;
    if (onlineNow && forceLiveFeed) {
      setForceLiveFeed(false);
    }
  }, [tel?.stream_online, forceLiveFeed]);

  useEffect(() => {
    return () => {
      if (streamRetryTimerRef.current !== null) {
        window.clearTimeout(streamRetryTimerRef.current);
      }
    };
  }, []);

  const handleStreamError = () => {
    if (streamRetryTimerRef.current !== null) return;
    streamRetryTimerRef.current = window.setTimeout(() => {
      streamRetryTimerRef.current = null;
      setStreamNonce(Date.now());
    }, 1500);
  };

  const galleryEntries = useMemo(
    () => (sensorsData.gallery || []).slice(0, 4).map((g, i) => normalizeGalleryItem(g, i)),
    [sensorsData.gallery]
  );

  const chartData = useMemo(() => {
    const raw = sensorsData.trend || [];
    if (raw.length > 0) {
      return raw.slice(-24).map((pt, idx) => ({
        time: pt.time || pt.timestamp || `#${idx + 1}`,
        gas: Number(pt.gas ?? pt.gas_level ?? sensors?.gas_level ?? 0),
        risk: Number(pt.risk ?? pt.risk_score ?? riskScore),
        temp: Number(pt.temp ?? pt.temperature ?? sensors?.temperature ?? 28),
        dust: Number(pt.dust ?? pt.dust_density ?? sensors?.dust_density ?? 0),
      }));
    }
    return [
      {
        time: 'Now',
        gas: Number(sensors?.gas_level ?? 0),
        risk: riskScore,
        temp: Number(sensors?.temperature ?? 28),
        dust: Number(sensors?.dust_density ?? 0),
      },
    ];
  }, [sensorsData.trend, sensors, riskScore]);

  const handleHardwareAction = async (act: 'reset') => {
    setBusyAction(act);
    try {
      await api.postAction(act);
      showToast('Sensors reset.');
      onRefresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Action failed');
    } finally {
      setBusyAction('');
    }
  };

  const handleCaptureFrame = async () => {
    setBusyAction('snap');
    try {
      const res = await api.captureProofPhoto({
        mode: 'cctv',
        prefix: 'REPORT_SNAP',
        add_to_gallery: true,
        trigger: `Station Snapshot (${actorId})`,
      });
      if (res.ok) {
        showToast(`Saved photo ${res.filename}`);
        onRefresh();
      }
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Capture failed');
    } finally {
      setBusyAction('');
    }
  };

  const toggleStreamFullscreen = () => {
    const el = document.getElementById('sr-cam-frame-wrap');
    if (!el) return;
    if (!document.fullscreenElement) {
      el.requestFullscreen?.();
    } else {
      document.exitFullscreen?.();
    }
  };

  const metricConfig: Record<TrendMetric, { label: string; color: string }> = {
    gas: { label: 'Gas (ppm)', color: '#0D9488' },
    risk: { label: 'Risk (%)', color: '#E11D48' },
    temp: { label: 'Temp (°C)', color: '#F59E0B' },
    dust: { label: 'Dust (mg/m³)', color: '#6366F1' },
  };

  const streamActive = Boolean(tel?.stream_online) || forceLiveFeed;
  const sh = sensorsData.sensor_health;
  const esp = sh?.esp32;
  const mods = sh?.modules;
  const sum = sh?.summary;

  const healthPillStyle = (state?: string) => {
    const s = String(state || 'OFF').toUpperCase();
    if (s === 'ON' || s === 'OK') {
      return 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300';
    }
    if (s === 'FAULT') {
      return 'bg-rose-50 text-rose-700 dark:bg-rose-950/60 dark:text-rose-300';
    }
    if (s === 'ALERT' || s === 'DELAYED' || s === 'LOW') {
      return 'bg-amber-50 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300';
    }
    return 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300';
  };

  const kpiBadge = (state?: string) => (
    <span className={`mono text-[10px] font-semibold px-1.5 py-0.5 rounded ${healthPillStyle(state)}`}>
      {state || 'OFF'}
    </span>
  );

  return (
    <div className="space-y-5">
      {/* 1. Station Summary Bar */}
      <div
        className={`rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 border-l-4 ${bannerTone.border} p-4 sm:p-5 shadow-xs flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4`}
      >
        <div className="space-y-1">
          <div className="flex items-center gap-2 flex-wrap">
            <span className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-md text-xs font-semibold border ${bannerTone.badge}`}>
              <span className="w-1.5 h-1.5 rounded-full bg-current" />
              {bannerTone.title}
            </span>
            <span
              data-testid="overview-box-location-name"
              className="text-xs font-medium text-slate-600 dark:text-slate-300"
            >
              {activeDevId} · {cleanText(liveBox.name)}
            </span>
            <span
              data-testid="overview-box-coords"
              className="mono text-[11px] font-medium px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-teal-700 dark:text-teal-300"
            >
              {nodeLat.toFixed(5)}, {nodeLon.toFixed(5)}
            </span>
          </div>
          <p className="text-xs text-slate-600 dark:text-slate-400">
            {cleanText(tel?.reasoning || sensorsData.active)}
          </p>
        </div>

        <div className="grid grid-cols-2 sm:flex sm:flex-wrap items-stretch sm:items-center gap-2 shrink-0 w-full lg:w-auto">
          <button
            type="button"
            onClick={onOpenDispatch}
            className="min-h-[38px] px-3.5 py-2 rounded-lg bg-teal-600 hover:bg-teal-700 text-white text-xs font-semibold flex items-center justify-center gap-1.5 cursor-pointer transition whitespace-nowrap"
          >
            <Send className="w-3.5 h-3.5 shrink-0" />
            Assign Task
          </button>
          {onRelocateBox && (
            <button
              type="button"
              data-testid="hq-relocate-box-btn"
              onClick={onRelocateBox}
              className="min-h-[38px] px-3 py-2 rounded-lg bg-sky-600 hover:bg-sky-700 text-white text-xs font-semibold flex items-center justify-center gap-1.5 cursor-pointer transition whitespace-nowrap"
            >
              <MapPin className="w-3.5 h-3.5 shrink-0" />
              Relocate Box
            </button>
          )}
          <button
            type="button"
            disabled={busyAction === 'reset'}
            onClick={() => handleHardwareAction('reset')}
            className={`${onRelocateBox ? 'col-span-2 sm:col-span-1 ' : ''}min-h-[38px] px-3 py-2 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-200 text-xs font-semibold flex items-center justify-center gap-1.5 cursor-pointer transition whitespace-nowrap`}
          >
            <RotateCcw className="w-3.5 h-3.5 shrink-0" />
            Reset Sensors
          </button>
        </div>
      </div>

      {/* 2. Live Sensor Metrics */}
      <div className="grid grid-cols-2 sm:grid-cols-3 xl:grid-cols-6 gap-3">
        <div className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-3.5 shadow-xs">
          <div className="flex items-center justify-between text-slate-500 dark:text-slate-400 mb-2">
            <span className="text-xs font-medium">Temperature</span>
            <div className="flex items-center gap-1">
              {kpiBadge(mods?.dht11?.state)}
              <Thermometer className="w-4 h-4 text-amber-500" />
            </div>
          </div>
          <div className="mono text-2xl font-bold text-slate-900 dark:text-white">{displayTemp}</div>
          <div className="text-xs text-slate-600 dark:text-slate-400 mt-1">
            Humidity <b className="mono text-slate-800 dark:text-slate-200">{Math.round(sensors?.humidity ?? 72)}%</b>
          </div>
        </div>

        <div className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-3.5 shadow-xs">
          <div className="flex items-center justify-between text-slate-500 dark:text-slate-400 mb-2">
            <span className="text-xs font-medium">Gas (MQ-2)</span>
            <div className="flex items-center gap-1">
              {kpiBadge(mods?.mq135?.state)}
              <Flame className="w-4 h-4 text-orange-500" />
            </div>
          </div>
          <div className="mono text-2xl font-bold text-slate-900 dark:text-white">
            {Math.round(sensors?.gas_level ?? 0)}
          </div>
          <div className="mt-1 flex items-center justify-between text-xs text-slate-600 dark:text-slate-400">
            <span>ppm</span>
            <span className={`font-semibold ${(sensors?.gas_level ?? 0) > 1500 ? 'text-rose-600' : 'text-emerald-600 dark:text-emerald-400'}`}>
              {(sensors?.gas_level ?? 0) > 1500 ? 'High' : 'Normal'}
            </span>
          </div>
        </div>

        <div className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-3.5 shadow-xs">
          <div className="flex items-center justify-between text-slate-500 dark:text-slate-400 mb-2">
            <span className="text-xs font-medium">Dust Density</span>
            <div className="flex items-center gap-1">
              {kpiBadge(mods?.dust?.state)}
              <Wind className="w-4 h-4 text-indigo-500" />
            </div>
          </div>
          <div className="mono text-2xl font-bold text-slate-900 dark:text-white">
            {Number(sensors?.dust_density ?? 0).toFixed(3)}
          </div>
          <div className="text-xs text-slate-600 dark:text-slate-400 mt-1">mg/m³</div>
        </div>

        <div className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-3.5 shadow-xs">
          <div className="flex items-center justify-between text-slate-500 dark:text-slate-400 mb-2">
            <span className="text-xs font-medium">Air Quality</span>
            <Activity className="w-4 h-4 text-emerald-500" />
          </div>
          <div className="flex items-baseline gap-2">
            <span className="mono text-2xl font-bold text-slate-900 dark:text-white">{hazeData.aqi}</span>
            <span className="text-xs font-semibold text-emerald-600 dark:text-emerald-400">
              {hazeData.status}
            </span>
          </div>
          <div className="text-xs text-slate-600 dark:text-slate-400 mt-1 mono">
            PM2.5 {hazeData.pm25 ?? '—'} · PM10 {hazeData.pm10 ?? '—'}
          </div>
        </div>

        <div className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-3.5 shadow-xs">
          <div className="flex items-center justify-between text-slate-500 dark:text-slate-400 mb-2">
            <span className="text-xs font-medium">Water Surface</span>
            <div className="flex items-center gap-1">
              {kpiBadge(mods?.camera?.state)}
              <Waves className="w-4 h-4 text-sky-500" />
            </div>
          </div>
          <div className="mono text-2xl font-bold text-slate-900 dark:text-white">
            {tel?.river_color || 'NORMAL'}
          </div>
          <div className="text-xs text-slate-600 dark:text-slate-400 mt-1">
            <b className="mono text-slate-800 dark:text-slate-200">{tel?.debris_count ?? 0}</b> floating items
          </div>
        </div>

        <div className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-3.5 shadow-xs">
          <div className="flex items-center justify-between text-slate-500 dark:text-slate-400 mb-2">
            <span className="text-xs font-medium">Risk Index</span>
            <ShieldCheck
              className={`w-4 h-4 ${
                isCritical ? 'text-rose-500' : isElevated ? 'text-amber-500' : 'text-teal-600'
              }`}
            />
          </div>
          <div className="mono text-2xl font-bold text-slate-900 dark:text-white">{riskScore}%</div>
          <div className="w-full h-1.5 rounded-full bg-slate-100 dark:bg-slate-800 mt-2 overflow-hidden">
            <div
              className={`h-full rounded-full transition-all ${
                isCritical ? 'bg-rose-500' : isElevated ? 'bg-amber-500' : 'bg-teal-600'
              }`}
              style={{ width: `${Math.min(100, Math.max(4, riskScore))}%` }}
            />
          </div>
        </div>
      </div>

      {/* 2B. Hardware Module Health */}
      <div className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-4 shadow-xs">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-3">
          <div className="flex items-center gap-2">
            <Cpu className="w-4 h-4 text-teal-600" />
            <h3 className="text-sm font-bold text-slate-900 dark:text-white">
              Box Hardware Modules ({activeDevId})
            </h3>
            <span className={`mono text-[11px] font-semibold px-2 py-0.5 rounded-md ${healthPillStyle(esp?.state)}`}>
              ESP32 {esp?.state || 'OFF'}
            </span>
          </div>
          <div className="mono text-xs text-slate-600 dark:text-slate-400">
            {sum?.ok_count ?? 0}/{sum?.total ?? 4} online
            {esp?.last_seen ? ` · Last signal ${esp.last_seen}` : ''}
          </div>
        </div>

        <div className="grid grid-cols-2 lg:grid-cols-4 gap-2.5">
          {[
            { key: 'dht11' as const, icon: Thermometer, iconColor: 'text-amber-500' },
            { key: 'mq135' as const, icon: Flame, iconColor: 'text-orange-500' },
            { key: 'dust' as const, icon: Wind, iconColor: 'text-indigo-500' },
            { key: 'camera' as const, icon: Camera, iconColor: 'text-sky-500' },
          ].map(({ key, icon: Icon, iconColor }) => {
            const mod = mods?.[key];
            const st = mod?.state || 'OFF';
            return (
              <div
                key={key}
                className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/50 border border-slate-200/80 dark:border-slate-700/80"
              >
                <div className="flex items-center justify-between gap-1.5">
                  <div className="flex items-center gap-1.5 min-w-0">
                    <Icon className={`w-3.5 h-3.5 shrink-0 ${iconColor}`} />
                    <span className="text-xs font-semibold text-slate-800 dark:text-slate-100 truncate">
                      {mod?.name || key.toUpperCase()}
                    </span>
                  </div>
                  <span className={`mono text-[10px] font-semibold px-1.5 py-0.5 rounded shrink-0 ${healthPillStyle(st)}`}>
                    {st}
                  </span>
                </div>
                <div className="text-[11px] text-slate-500 dark:text-slate-400 truncate mt-1">
                  {mod?.detail || 'Standby'}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* 3. Main Split Grid */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        {/* Left 7 Columns: Camera + Trend + Station Advisory */}
        <div className="xl:col-span-7 space-y-5">
          <div className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-4 sm:p-5 shadow-xs">
            <div className="flex items-center justify-between gap-3 flex-wrap mb-3">
              <div>
                <div className="flex items-center gap-2">
                  <Video className="w-4 h-4 text-teal-600" />
                  <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                    Live River Camera · {activeDevId}
                  </h3>
                </div>
                <p className="mono text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">
                  {maskRtspUrl(tel?.active_rtsp || activeNode?.rtsp_url)}
                </p>
              </div>
              <span
                className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-semibold ${
                  tel?.stream_online
                    ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300'
                    : 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300'
                }`}
              >
                <span
                  className={`w-1.5 h-1.5 rounded-full ${
                    tel?.stream_online ? 'bg-emerald-500' : 'bg-slate-400'
                  }`}
                />
                {tel?.stream_online ? 'Live' : 'Standby'}
              </span>
            </div>

            <div
              id="sr-cam-frame-wrap"
              className="relative rounded-xl overflow-hidden bg-slate-950 aspect-video border border-slate-800 flex items-center justify-center"
            >
              {streamActive ? (
                <>
                  <img
                    key={streamNonce}
                    src={`/video_feed?t=${streamNonce}`}
                    alt="Live Stream"
                    onError={handleStreamError}
                    className="w-full h-full object-cover"
                  />
                  {!tel?.stream_online && (
                    <div className="absolute top-2.5 left-2.5 right-2.5 flex items-center justify-between gap-2 pointer-events-none">
                      <span className="px-2.5 py-1 rounded-md bg-amber-500/90 text-slate-950 text-[11px] font-bold shadow">
                        RTSP Reconnecting · Standby Feed
                      </span>
                      <button
                        type="button"
                        onClick={() => setForceLiveFeed(false)}
                        className="pointer-events-auto px-2 py-1 rounded-md bg-slate-900/85 hover:bg-slate-800 text-white text-[11px] font-semibold border border-slate-700 cursor-pointer"
                      >
                        Standby
                      </button>
                    </div>
                  )}
                </>
              ) : (
                <div className="text-center p-4 sm:p-6 max-w-sm space-y-2">
                  <div className="w-9 h-9 rounded-xl bg-slate-900 border border-slate-800 text-slate-400 flex items-center justify-center mx-auto">
                    <Radio className="w-4 h-4" />
                  </div>
                  <div className="text-xs font-semibold text-slate-200">
                    4G Camera Link in Standby
                  </div>
                  <p className="text-[11px] sm:text-xs text-slate-400 leading-relaxed break-all">
                    Waiting for camera stream at{' '}
                    <span className="mono text-slate-300">
                      {maskRtspUrl(tel?.active_rtsp || activeNode?.rtsp_url)}
                    </span>
                  </p>
                </div>
              )}
            </div>

            {/* Clean Responsive Camera Controls Bar (zero video overlay overlap on mobile/desktop) */}
            <div className="mt-3 grid grid-cols-3 sm:flex sm:flex-wrap sm:items-center sm:justify-end gap-2">
              {streamActive ? (
                <button
                  type="button"
                  data-testid="cam-refresh-btn"
                  onClick={() => setStreamNonce((n) => n + 1)}
                  className="min-h-[38px] px-2.5 sm:px-3 py-2 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-800 dark:text-slate-100 text-xs font-semibold border border-slate-200 dark:border-slate-700 flex items-center justify-center gap-1.5 cursor-pointer whitespace-nowrap"
                >
                  <RefreshCw className="w-3.5 h-3.5 shrink-0" />
                  Refresh
                </button>
              ) : (
                <button
                  type="button"
                  data-testid="cam-connect-btn"
                  onClick={() => {
                    setForceLiveFeed(true);
                    setStreamNonce((n) => n + 1);
                  }}
                  className="min-h-[38px] px-2.5 sm:px-3 py-2 rounded-lg bg-slate-900 dark:bg-slate-800 hover:bg-slate-800 text-white text-xs font-semibold border border-slate-700 flex items-center justify-center gap-1.5 cursor-pointer whitespace-nowrap"
                >
                  <Radio className="w-3.5 h-3.5 shrink-0 text-teal-400" />
                  Connect
                </button>
              )}
              <button
                type="button"
                data-testid="cam-save-frame-btn"
                disabled={busyAction === 'snap'}
                onClick={handleCaptureFrame}
                className="min-h-[38px] px-2.5 sm:px-3.5 py-2 rounded-lg bg-teal-600 hover:bg-teal-700 text-white text-xs font-semibold flex items-center justify-center gap-1.5 cursor-pointer whitespace-nowrap"
              >
                <Camera className="w-3.5 h-3.5 shrink-0" />
                {busyAction === 'snap' ? 'Saving...' : 'Save Frame'}
              </button>
              <button
                type="button"
                data-testid="cam-expand-btn"
                onClick={toggleStreamFullscreen}
                className="min-h-[38px] px-2.5 sm:px-3 py-2 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-800 dark:text-slate-100 text-xs font-semibold border border-slate-200 dark:border-slate-700 flex items-center justify-center gap-1.5 cursor-pointer whitespace-nowrap"
              >
                <Maximize2 className="w-3.5 h-3.5 shrink-0" />
                Expand
              </button>
            </div>
          </div>

          {/* Sensor Trend Chart */}
          <div className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-4 sm:p-5 shadow-xs">
            <div className="flex items-center justify-between flex-wrap gap-2 mb-3">
              <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                Sensor Reading History
              </h3>
              <div className="grid grid-cols-2 sm:flex sm:flex-wrap items-center gap-1.5 w-full sm:w-auto">
                {(Object.keys(metricConfig) as TrendMetric[]).map((m) => (
                  <button
                    key={m}
                    type="button"
                    onClick={() => setTrendMetric(m)}
                    className={`min-h-[34px] px-2.5 py-1 rounded-lg text-xs font-semibold transition cursor-pointer whitespace-nowrap text-center ${
                      trendMetric === m
                        ? 'bg-slate-900 text-white dark:bg-white dark:text-slate-900'
                        : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white'
                    }`}
                  >
                    {metricConfig[m].label}
                  </button>
                ))}
              </div>
            </div>
            <div className="h-52 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={chartData} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
                  <defs>
                    <linearGradient id="srTrendGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor={metricConfig[trendMetric].color} stopOpacity={0.28} />
                      <stop offset="95%" stopColor={metricConfig[trendMetric].color} stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#94a3b8" strokeOpacity={0.2} />
                  <XAxis dataKey="time" tick={{ fontSize: 11, fill: '#64748b' }} />
                  <YAxis tick={{ fontSize: 11, fill: '#64748b' }} />
                  <Tooltip
                    contentStyle={{
                      borderRadius: 10,
                      border: '1px solid #334155',
                      backgroundColor: '#0f172a',
                      color: '#f8fafc',
                      fontSize: 12,
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey={trendMetric}
                    stroke={metricConfig[trendMetric].color}
                    strokeWidth={2}
                    fill="url(#srTrendGrad)"
                    isAnimationActive={false}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Station Assessment */}
          <div className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-4 sm:p-5 shadow-xs">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                Station Assessment &amp; Recommended Action
              </h3>
              <span className="mono text-xs text-slate-500 dark:text-slate-400">
                {dr?.confidence ?? 96}% confidence
              </span>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
              <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/50 border border-slate-200/70 dark:border-slate-700/70">
                <div className="text-[11px] font-semibold text-slate-500 dark:text-slate-400 mb-1">
                  Camera Observation
                </div>
                <p className="text-slate-800 dark:text-slate-200 leading-relaxed">
                  {dr?.visual_scene || 'Clear river channel, no surface discoloration.'}
                </p>
              </div>
              <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/50 border border-slate-200/70 dark:border-slate-700/70">
                <div className="text-[11px] font-semibold text-slate-500 dark:text-slate-400 mb-1">
                  30-Minute Outlook
                </div>
                <p className="text-slate-800 dark:text-slate-200 leading-relaxed">
                  {dr?.predictive_forecast || 'Stable conditions expected.'}
                </p>
              </div>
              <div className="sm:col-span-2 p-3 rounded-lg bg-teal-50/60 dark:bg-teal-950/30 border border-teal-200/70 dark:border-teal-800/60">
                <div className="text-[11px] font-semibold text-teal-700 dark:text-teal-300 mb-0.5">
                  Next Step
                </div>
                <p className="text-slate-900 dark:text-slate-100 font-medium leading-relaxed">
                  {dr?.recommended_sop || 'Continue scheduled daily ronda inspections.'}
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* Right 5 Columns: Field Team Proximity + Open Tasks */}
        <div className="xl:col-span-5 space-y-5">
          {/* Field Team & Sensor Box Proximity */}
          <div className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-4 sm:p-5 shadow-xs">
            <div className="flex items-center justify-between mb-3.5">
              <div className="flex items-center gap-2">
                <MapPin className="w-4 h-4 text-teal-600" />
                <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                  Field Team &amp; Box Proximity
                </h3>
              </div>
              <button
                type="button"
                onClick={() => onSwitchTab('map')}
                className="px-2.5 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-200 text-xs font-semibold cursor-pointer flex items-center gap-1"
              >
                River Map
                <ExternalLink className="w-3 h-3" />
              </button>
            </div>

            <div className="space-y-2.5">
              {workers.length === 0 ? (
                <div className="text-xs text-slate-500 py-4 text-center">No field operators registered.</div>
              ) : (
                workers.map((w) => {
                  const lat = Number(w.gps_lat || SUNGAI_TIRAM_BOX.lat);
                  const lon = Number(w.gps_lon || SUNGAI_TIRAM_BOX.lon);
                  const dist = calcDistanceMeters(lat, lon, nodeLat, nodeLon);
                  const atBox = dist <= boxRadiusM;
                  const acct = rbacData.accountability?.[w.id];
                  const trustScore = acct?.score ?? 100;
                  return (
                    <div
                      key={w.id}
                      className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/40 border border-slate-200 dark:border-slate-800 flex items-center justify-between gap-3"
                    >
                      <div className="min-w-0">
                        <div className="flex items-center gap-2 flex-wrap">
                          <span className="text-xs font-bold text-slate-900 dark:text-white">
                            {w.id} · {cleanText(w.name)}
                          </span>
                          <span
                            className={`px-2 py-0.5 rounded-md text-[11px] font-semibold ${
                              atBox
                                ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300'
                                : 'bg-amber-50 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300'
                            }`}
                          >
                            {atBox ? `At Box · ${dist}m` : `${dist < 90000 ? `${dist}m` : 'Away'} from Box`}
                          </span>
                        </div>
                        <div className="mono text-[11px] text-slate-600 dark:text-slate-300 mt-1">
                          Trust {trustScore}% · {lat.toFixed(5)}, {lon.toFixed(5)}
                        </div>
                        <div className="flex items-center gap-1.5 text-[11px] text-slate-500 dark:text-slate-400 mt-0.5 truncate">
                          <Smartphone className="w-3 h-3 shrink-0" />
                          <span className="truncate">{cleanText(w.login_device || 'Mobile App')}</span>
                        </div>
                      </div>
                      <div className="flex items-center gap-1.5 shrink-0">
                        <button
                          type="button"
                          disabled={busyAction === `nudge-${w.id}`}
                          onClick={async () => {
                            setBusyAction(`nudge-${w.id}`);
                            try {
                              await api.postRbac({ action: 'nudge_worker', worker_id: w.id });
                              showToast(`Sent alert nudge to ${w.id}`);
                              onRefresh();
                            } catch (err) {
                              showToast(err instanceof Error ? err.message : 'Nudge failed');
                            } finally {
                              setBusyAction('');
                            }
                          }}
                          className="px-2.5 py-1.5 rounded-lg bg-amber-50 dark:bg-amber-950/60 border border-amber-200 dark:border-amber-800 text-xs font-semibold text-amber-800 dark:text-amber-200 cursor-pointer"
                        >
                          Nudge
                        </button>
                        <button
                          type="button"
                          onClick={() => onLocateWorker(lat, lon, w.id)}
                          className="px-2.5 py-1.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 text-xs font-semibold text-slate-700 dark:text-slate-200 cursor-pointer"
                        >
                          Map
                        </button>
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </div>

          {/* Open Field Tasks */}
          <div className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-4 sm:p-5 shadow-xs">
            <div className="flex items-center justify-between mb-3.5">
              <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                Open Field Tasks ({openTasks.length})
              </h3>
              <button
                type="button"
                onClick={() => onSwitchTab('reports')}
                className="px-2.5 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-200 text-xs font-semibold hover:bg-slate-200 dark:hover:bg-slate-700 cursor-pointer"
              >
                View All
              </button>
            </div>

            <div className="space-y-2.5">
              {openTasks.length === 0 ? (
                <div className="p-6 rounded-xl bg-emerald-50/50 dark:bg-emerald-950/20 border border-emerald-200/70 dark:border-emerald-900/50 text-center">
                  <CheckCircle2 className="w-6 h-6 text-emerald-600 mx-auto mb-1.5" />
                  <div className="text-xs font-semibold text-slate-900 dark:text-white">
                    No open tasks
                  </div>
                </div>
              ) : (
                openTasks.slice(0, 5).map((t) => {
                  const steps = t.sop_steps || [];
                  const doneCnt = steps.filter((s) => s.done).length;
                  const pct = steps.length ? Math.round((doneCnt / steps.length) * 100) : 0;
                  const isUrgent = t.status === 'OVERDUE' || t.priority === 'CRITICAL';
                  const isInProg = !isUrgent && (t.status === 'IN_PROGRESS' || doneCnt > 0);
                  const leftBar = isUrgent
                    ? 'border-l-rose-500'
                    : isInProg
                      ? 'border-l-sky-500'
                      : 'border-l-amber-400';

                  return (
                    <div
                      key={t.task_id}
                      className={`p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/40 border border-slate-200 dark:border-slate-800 border-l-4 ${leftBar} space-y-2`}
                    >
                      <div className="flex items-start justify-between gap-2">
                        <div className="min-w-0">
                          <div className="flex items-center gap-2 flex-wrap">
                            <span className="mono text-xs font-bold text-slate-900 dark:text-white">
                              {t.task_id}
                            </span>
                            <span
                              className={`px-2 py-0.5 rounded-md text-[10px] font-semibold ${
                                isUrgent
                                  ? 'bg-rose-50 text-rose-700 dark:bg-rose-950 dark:text-rose-300'
                                  : isInProg
                                    ? 'bg-sky-50 text-sky-700 dark:bg-sky-950 dark:text-sky-300'
                                    : 'bg-amber-50 text-amber-800 dark:bg-amber-950 dark:text-amber-300'
                              }`}
                            >
                              {t.status}
                            </span>
                          </div>
                          <div className="text-xs font-semibold text-slate-800 dark:text-slate-100 mt-1">
                            {cleanText(t.title)}
                          </div>
                          {t.problem && (
                            <p className="text-[11px] text-slate-600 dark:text-slate-300 mt-0.5 line-clamp-2">
                              {cleanText(t.problem)}
                            </p>
                          )}
                        </div>
                        <button
                          type="button"
                          onClick={() => onInspectDossier(t)}
                          className="px-2.5 py-1.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 text-xs font-semibold text-slate-700 dark:text-slate-200 flex items-center gap-1 cursor-pointer shrink-0"
                        >
                          <Eye className="w-3.5 h-3.5" />
                          Details
                        </button>
                      </div>
                      {(() => {
                        const problemPhotos = dedupePhotos([t.trigger_cctv_img, t.evidence_img]);
                        if (problemPhotos.length === 0) return null;
                        return (
                          <button
                            type="button"
                            data-testid={`overview-task-cctv-${t.task_id}`}
                            onClick={() => onInspectDossier(t)}
                            className="w-full rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 p-2 flex items-center gap-2.5 hover:border-teal-500 transition cursor-pointer text-left"
                          >
                            <img
                              src={resolveEvidenceUrl(problemPhotos[0])}
                              alt={`${t.task_id} CCTV Capture`}
                              className="w-20 h-12 rounded object-cover border border-slate-200 dark:border-slate-700 shrink-0 bg-slate-950"
                            />
                            <div className="min-w-0 flex-1">
                              <div className="text-[11px] font-bold text-slate-800 dark:text-slate-100">
                                CCTV Problem Capture
                              </div>
                              <div className="mono text-[10px] text-slate-500 dark:text-slate-400 truncate">
                                {problemPhotos[0]} · Tap to inspect
                              </div>
                            </div>
                          </button>
                        );
                      })()}
                      <div className="flex items-center justify-between text-xs text-slate-600 dark:text-slate-300">
                        <span>
                          Assigned: <b className="mono text-slate-900 dark:text-white">{t.assigned_to}</b>
                        </span>
                        <span className="mono font-semibold">{doneCnt}/{steps.length} steps</span>
                      </div>
                      <div className="w-full h-1.5 rounded-full bg-slate-200 dark:bg-slate-700 overflow-hidden">
                        <div
                          className="h-full bg-teal-600 rounded-full transition-all"
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </div>
        </div>
      </div>

      {/* 4. Recent Evidence Photos */}
      <div className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-4 sm:p-5 shadow-xs">
        <div className="flex items-center justify-between flex-wrap gap-2 mb-4">
          <h3 className="text-sm font-bold text-slate-900 dark:text-white">
            Recent Field &amp; Station Photos
          </h3>
          <button
            type="button"
            disabled={busyAction === 'snap'}
            onClick={handleCaptureFrame}
            className="px-3 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-200 text-xs font-semibold cursor-pointer flex items-center gap-1.5"
          >
            <Camera className="w-3.5 h-3.5" />
            {busyAction === 'snap' ? 'Saving...' : 'Save Camera Frame'}
          </button>
        </div>

        {galleryEntries.length === 0 ? (
          <div className="text-xs text-slate-500 py-8 text-center">No photos saved yet.</div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {galleryEntries.map((item) => (
              <div
                key={item.id}
                onClick={() => onInspectEvidence(item)}
                className="group rounded-xl overflow-hidden border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800/40 cursor-pointer hover:border-teal-500 transition"
              >
                <div className="relative aspect-video bg-slate-900 overflow-hidden">
                  <img
                    src={item.imageUrl}
                    alt={item.title}
                    loading="lazy"
                    className="w-full h-full object-cover group-hover:scale-105 transition duration-300"
                  />
                </div>
                <div className="p-3">
                  <div className="mono text-[11px] text-slate-500 dark:text-slate-400">
                    {item.dateLabel ? `${item.dateLabel} · ` : ''}
                    {item.timeLabel}
                  </div>
                  <div className="text-xs font-semibold text-slate-900 dark:text-slate-100 mt-0.5 truncate">
                    {item.title}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
