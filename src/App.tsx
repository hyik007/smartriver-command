import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  BellRing,
  BookOpen,
  ClipboardCheck,
  Crosshair,
  FileText,
  LayoutDashboard,
  LayoutGrid,
  LogOut,
  MapPin,
  Moon,
  Package,
  Printer,
  RotateCcw,
  Settings,
  ShieldCheck,
  Sun,
  Thermometer,
  Waves,
  X,
} from 'lucide-react';
import { Button, Glass, SegmentedControl, TabBar } from 'glisse';
import { AdminTab } from './components/AdminTab';
import { AlarmOverlay } from './components/AlarmOverlay';
import { AuthScreen } from './components/AuthScreen';
import { DossiersTab } from './components/DossiersTab';
import { DualDemoView } from './components/DualDemoView';
import { EvidenceReportModal } from './components/EvidenceReportModal';
import { GisMapTab } from './components/GisMapTab';
import { InstallAppPrompt } from './components/InstallAppPrompt';
import { InventoryTab } from './components/InventoryTab';
import { DispatchModal, DossierDetailModal, EvidenceLightboxModal, ItemEditModal, PersonnelModal, RoutineVerifyModal, WithdrawStockModal } from './components/Modals';
import { NotificationBanner } from './components/NotificationBanner';
import { OverviewTab } from './components/OverviewTab';
import { RoutineTab } from './components/RoutineTab';
import { SplashScreen } from './components/SplashScreen';
import { TrackingTab } from './components/TrackingTab';
import { TutorialModal } from './components/TutorialModal';
import { WorkerPortal } from './components/WorkerPortal';
import { api, cleanText, clearAuthToken, clearStoredAuthUser, getAndroidBridge, getAuthToken, getStoredAuthUser, isAdminRole, setStoredAuthUser } from './lib/api';
import { isSecondaryHqTab } from './lib/navLayout';
import type { DailyComplianceReportParams } from './lib/dailyReport';
import { getLiveBoxCoords, reverseGeocodeBoxName, SUNGAI_TIRAM_BOX } from './lib/riverMap';
import { subscribeSmartRiverRealtime } from './lib/supabase';
import { signOutSupabaseOperator, syncSnapshotToSupabase } from './lib/supabaseSync';
import {
  sendOsPhoneNotification,
  type BannerTone,
  type PhoneBannerNotice,
} from './lib/notifications';
import type {
  AdminTabId,
  HazeResponse,
  InventoryItem,
  MissionTask,
  NormalizedGalleryEntry,
  NotificationItem,
  RbacState,
  RbacUser,
  RoutineStep,
  SensorsResponse,
} from './types';

const INITIAL_SENSORS: SensorsResponse = {
  backend_online: true,
  active_device: 'NODE-01',
  active: 'STANDBY — Connecting to Sungai Tiram telemetry...',
  devices: {
    'NODE-01': {
      id: 'NODE-01',
      name: 'Sg. Tiram • Ulu Tiram Sector',
      lat: 1.6005,
      lng: 103.8185,
      rtsp_url: 'rtsp://•••:•••@tailscale-camera.internal:554/stream2',
      sensors: {
        temperature: 28.0,
        humidity: 82,
        gas_level: 320,
        dust_density: 0.008,
        battery_v: 12.6,
        current_ma: 0,
        battery_percent: 95,
        low_battery_warn: false,
      },
    },
  },
  sensors: {
    temperature: 28.0,
    humidity: 82,
    gas_level: 320,
    dust_density: 0.008,
    battery_v: 12.6,
    current_ma: 0,
    battery_percent: 95,
    low_battery_warn: false,
  },
  sensor_health: {
    device_id: 'NODE-01',
    esp32: {
      online: false,
      state: 'OFF',
      age_sec: null,
      last_seen: '',
      post_count: 0,
      detail: 'Connecting to telemetry backend...',
    },
    modules: {
      dht11: { name: 'DHT11 Temp & Humidity', on: false, ok: false, state: 'OFF', detail: 'Awaiting live reading' },
      mq135: { name: 'MQ-135 Gas Sensor', on: false, ok: false, state: 'OFF', detail: 'Awaiting live reading' },
      dust: { name: 'Optical Dust Sensor', on: false, ok: false, state: 'OFF', detail: 'Awaiting live reading' },
      camera: { name: '4G RTSP Camera', on: false, ok: false, state: 'OFF', detail: 'RTSP standby' },
      power: { name: 'Solar / Battery Power', on: false, ok: false, state: 'OFF', detail: 'Cached: 95% · 12.6V' },
    },
    summary: {
      total: 5,
      ok_count: 0,
      fault_count: 0,
      off_count: 5,
      overall: 'OFFLINE',
    },
  },
  telemetry: {
    incident_cat: 'NOMINAL',
    status: 'SAFE',
    reasoning: 'All environmental sensors operating within baseline.',
    risk_score: 2,
    river_color: 'NORMAL',
    debris_count: 0,
    stream_online: false,
  },
  deep_reasoning: {
    confidence: 98,
    predictive_forecast: 'ERI projected below 20%.',
    recommended_sop: 'Autonomous cloud surveillance active.',
    spatial_graph: 'No multi-entity spatial hazards locked.',
    visual_scene: 'Clear Channel',
  },
  problems: {},
  trend: [],
  history: [],
  audit: [],
  gallery: [],
};

const INITIAL_HAZE: HazeResponse = {
  aqi: 35,
  status: 'Optimal',
  color: '#16A34A',
  pm25: 8.5,
  pm10: 14.0,
};

const INITIAL_RBAC: RbacState = {
  backend_online: true,
  users: {},
  daily_workflows: {},
  inventory: [],
  stock_logs: [],
  tasks: [],
  notifications: [],
  alarm_seq: 0,
  login_audit_logs: [],
  security_stats: { ddos_blocked: 0, brute_blocked: 0 },
};

export function App() {
  const isDualDemoRoute =
    typeof window !== 'undefined' &&
    (window.location.pathname.replace(/\/+$/, '') === '/demo' ||
      new URLSearchParams(window.location.search).get('demo') === '1');

  if (isDualDemoRoute) {
    return <DualDemoView />;
  }

  return <SmartRiverMainApp />;
}

function SmartRiverMainApp() {
  const [currentUser, setCurrentUser] = useState<RbacUser | null>(() => {
    try {
      const saved = getStoredAuthUser();
      const token = getAuthToken();
      if (!saved || !token) {
        if (saved && !token) clearStoredAuthUser();
        return null;
      }
      return JSON.parse(saved) as RbacUser;
    } catch {
      return null;
    }
  });

  const [darkMode, setDarkMode] = useState<boolean>(() => {
    return localStorage.getItem('sr_theme') === 'dark';
  });

  const [tempUnit, setTempUnit] = useState<'C' | 'F'>(() => {
    return localStorage.getItem('sr_temp_unit') === 'F' ? 'F' : 'C';
  });

  const [activeTab, setActiveTab] = useState<AdminTabId>('home');
  const [mobileMoreOpen, setMobileMoreOpen] = useState(false);
  const [sensorsData, setSensorsData] = useState<SensorsResponse>(INITIAL_SENSORS);
  const [hazeData, setHazeData] = useState<HazeResponse>(INITIAL_HAZE);
  const [rbacData, setRbacData] = useState<RbacState>(INITIAL_RBAC);
  const [pingMs, setPingMs] = useState(24);
  const [initialLoaded, setInitialLoaded] = useState(false);
  const [bannerNotice, setBannerNotice] = useState<PhoneBannerNotice | null>(null);

  // Modal states
  const [dispatchOpen, setDispatchOpen] = useState(false);
  const [inspectDossier, setInspectDossier] = useState<MissionTask | null>(null);
  const [inspectEvidence, setInspectEvidence] = useState<NormalizedGalleryEntry | null>(
    null
  );
  const [withdrawItem, setWithdrawItem] = useState<InventoryItem | null>(null);
  const [editItem, setEditItem] = useState<InventoryItem | null>(null);
  const [personnelModalOpen, setPersonnelModalOpen] = useState(false);
  const [editingPersonnel, setEditingPersonnel] = useState<RbacUser | null>(null);
  const [routineStepVerify, setRoutineStepVerify] = useState<{
    step: RoutineStep;
    lat: number;
    lon: number;
  } | null>(null);
  const [mapFocus, setMapFocus] = useState<{
    lat: number;
    lon: number;
    label: string;
    ts: number;
  } | null>(null);

  // Alarm state
  const [alarmOpen, setAlarmOpen] = useState(false);
  const [alarmNotif, setAlarmNotif] = useState<NotificationItem | null>(null);
  const [tutorialOpen, setTutorialOpen] = useState(false);
  const [reportModalOpen, setReportModalOpen] = useState(false);
  const [relocateModalOpen, setRelocateModalOpen] = useState(false);
  const [relocateBusy, setRelocateBusy] = useState(false);
  const [relocateCustomName, setRelocateCustomName] = useState('');
  const [mapStartRelocate, setMapStartRelocate] = useState(false);
  const currentUserRef = useRef<RbacUser | null>(currentUser);
  currentUserRef.current = currentUser;
  const authEpochRef = useRef<number>(0);
  const requestSeqRef = useRef<number>(0);
  const refreshInFlightRef = useRef<boolean>(false);
  const sensorsDataRef = useRef<SensorsResponse>(sensorsData);
  sensorsDataRef.current = sensorsData;
  const rbacDataRef = useRef<RbacState>(rbacData);
  rbacDataRef.current = rbacData;
  const lastSeqRef = useRef<number>(
    Number(localStorage.getItem('sr_last_alarm_seq') || '0')
  );
  const lastNotifSeqRef = useRef<number>(
    Number(localStorage.getItem('sr_last_notif_seq') || '0')
  );
  const sirenAudioRef = useRef<HTMLAudioElement | null>(null);
  const toastTimerRef = useRef<number | null>(null);
  const seenTaskIdsRef = useRef<Set<string> | null>(null);

  const buildCurrentReportParams = useCallback((): DailyComplianceReportParams => {
    return {
      patrolDate: rbacData.patrol_date,
      patrolGraceMin: rbacData.security_policy?.patrol_grace_min ?? 15,
      users: rbacData.users || {},
      dailyWorkflows: rbacData.daily_workflows || {},
      sensorsData,
      hazeData,
      tasks: rbacData.tasks || [],
      accountability: rbacData.accountability,
      complianceLogs: rbacData.compliance_logs || [],
      stockLogs: rbacData.stock_logs || [],
    };
  }, [rbacData, sensorsData, hazeData]);

  // Do not ambush operators with an automatic tutorial popup; available via Guide button
  const closeTutorial = useCallback(() => {
    setTutorialOpen(false);
    const u = currentUserRef.current;
    if (u) {
      const key = isAdminRole(u.role)
        ? 'sr_tutorial_seen_admin'
        : 'sr_tutorial_seen_worker';
      localStorage.setItem(key, '1');
    }
  }, []);

  useEffect(() => {
    setMobileMoreOpen(false);
  }, [activeTab]);

  useEffect(() => {
    if (!mobileMoreOpen) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setMobileMoreOpen(false);
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [mobileMoreOpen]);

  useEffect(() => {
    const root = document.documentElement;
    if (darkMode) {
      root.classList.add('dark');
      root.setAttribute('data-theme', 'dark');
      localStorage.setItem('sr_theme', 'dark');
    } else {
      root.classList.remove('dark');
      root.setAttribute('data-theme', 'light');
      localStorage.setItem('sr_theme', 'light');
    }
  }, [darkMode]);

  useEffect(() => {
    let unlocked = false;
    const unlockAudio = () => {
      if (unlocked) return;
      unlocked = true;
      const el = sirenAudioRef.current;
      if (el) {
        try {
          el.muted = true;
          const p = el.play();
          if (p && typeof p.then === 'function') {
            p.then(() => {
              el.pause();
              el.currentTime = 0;
              el.muted = false;
            }).catch(() => {
              el.muted = false;
            });
          } else {
            el.pause();
            el.currentTime = 0;
            el.muted = false;
          }
        } catch {
          el.muted = false;
        }
      }
      window.removeEventListener('touchstart', unlockAudio);
      window.removeEventListener('pointerdown', unlockAudio);
    };
    window.addEventListener('touchstart', unlockAudio, { passive: true });
    window.addEventListener('pointerdown', unlockAudio, { passive: true });
    return () => {
      window.removeEventListener('touchstart', unlockAudio);
      window.removeEventListener('pointerdown', unlockAudio);
    };
  }, []);

  const handleChangeTempUnit = (u: 'C' | 'F') => {
    setTempUnit(u);
    localStorage.setItem('sr_temp_unit', u);
  };

  const pushBanner = useCallback(
    (
      opts: Omit<PhoneBannerNotice, 'id' | 'timeLabel'> & {
        durationMs?: number;
      }
    ) => {
      const now = new Date();
      const timeLabel = now.toTimeString().slice(0, 5);
      setBannerNotice({
        ...opts,
        id: String(Date.now()),
        timeLabel,
      });
      if (toastTimerRef.current) {
        window.clearTimeout(toastTimerRef.current);
      }
      toastTimerRef.current = window.setTimeout(
        () => setBannerNotice(null),
        opts.durationMs ?? 4500
      );
    },
    []
  );

  const showToast = useCallback(
    (msg: string) => {
      const low = msg.toLowerCase();
      const tone: BannerTone =
        low.includes('fail') || low.includes('error') || low.includes('blocked') || low.includes('missed')
          ? 'critical'
          : low.includes('warn') || low.includes('ronda') || low.includes('nudge')
            ? 'warning'
            : low.includes('verified') || low.includes('synced') || low.includes('completed') || low.includes('saved')
              ? 'success'
              : 'info';
      pushBanner({
        title: msg,
        message: '',
        tone,
        tag: tone === 'success' ? 'DONE' : tone === 'warning' ? 'NOTICE' : tone === 'critical' ? 'ALERT' : 'SMARTRIVER',
        durationMs: 3800,
      });
    },
    [pushBanner]
  );

  const stopSiren = useCallback(() => {
    setAlarmOpen(false);
    if (sirenAudioRef.current) {
      sirenAudioRef.current.pause();
      sirenAudioRef.current.currentTime = 0;
    }
    getAndroidBridge()?.stopNativeAlarm?.();
  }, []);

  const triggerSiren = useCallback((notif: NotificationItem | null) => {
    setAlarmNotif(notif);
    setAlarmOpen(true);
    if (sirenAudioRef.current) {
      sirenAudioRef.current.currentTime = 0;
      sirenAudioRef.current.play().catch(() => {});
    }
    const bridge = getAndroidBridge();
    bridge?.vibrate?.(800);
    bridge?.triggerNativeAlarm?.(
      notif?.title || 'SmartRiver Emergency Alert',
      notif?.message || 'Immediate sector inspection required.'
    );
  }, []);

  const refreshCoreData = useCallback(async (force = false) => {
    if (!force && refreshInFlightRef.current) return;
    refreshInFlightRef.current = true;
    const reqEpoch = authEpochRef.current;
    const reqSeq = ++requestSeqRef.current;
    const tokenAtStart = getAuthToken();
    const isSignedInAtStart = Boolean(currentUserRef.current || tokenAtStart);
    const t0 = performance.now();
    try {
      const [sRes, rRes] = isSignedInAtStart
        ? await Promise.all([api.getSensors(), api.getRbac()])
        : [await api.getSensors(), null];

      // Discard stale responses if login/logout or a newer forced refresh occurred while in flight
      if (reqSeq !== requestSeqRef.current || reqEpoch !== authEpochRef.current) {
        return;
      }

      setPingMs(Math.max(4, Math.round(performance.now() - t0)));
      setSensorsData((prev) => {
        if (sRes.backend_online === false && prev.backend_online !== false && prev.trend?.length) {
          return { ...prev, backend_online: false };
        }
        return sRes;
      });

      if (!rRes) {
        setInitialLoaded(true);
        return;
      }

      if (rRes.auth_required) {
        if (
          tokenAtStart &&
          tokenAtStart === getAuthToken() &&
          reqEpoch === authEpochRef.current &&
          currentUserRef.current
        ) {
          authEpochRef.current += 1;
          clearAuthToken();
          setCurrentUser(null);
          clearStoredAuthUser();
        }
        setInitialLoaded(true);
        return;
      }

      setRbacData((prev) => {
        if (
          rRes.backend_online === false &&
          prev.backend_online !== false &&
          Object.keys(prev.users || {}).length > 0
        ) {
          return { ...prev, backend_online: false };
        }
        return rRes;
      });

      const cur = currentUserRef.current;
      const incomingTasks = rRes.tasks || [];
      if (seenTaskIdsRef.current === null) {
        seenTaskIdsRef.current = new Set(incomingTasks.map((t) => t.task_id));
      } else {
        const freshAutoTask = incomingTasks.find(
          (t) =>
            Boolean(t.auto_generated) &&
            t.status === 'PENDING' &&
            !seenTaskIdsRef.current!.has(t.task_id)
        );
        incomingTasks.forEach((t) => seenTaskIdsRef.current!.add(t.task_id));
        if (freshAutoTask && cur && isAdminRole(cur.role)) {
          setInspectDossier(freshAutoTask);
          pushBanner({
            title: `Auto Task Opened · ${freshAutoTask.task_id}`,
            message: `${cleanText(freshAutoTask.problem || freshAutoTask.title)} — Live CCTV captured.`,
            tone: 'critical',
            tag: 'AUTO CCTV',
            durationMs: 8000,
          });
        }
      }
      if (cur && rRes.users?.[cur.id]) {
        const freshUser = rRes.users[cur.id];
        const changed =
          freshUser.name !== cur.name ||
          freshUser.role !== cur.role ||
          freshUser.status !== cur.status ||
          Boolean(freshUser.hazmat_shirt) !== Boolean(cur.hazmat_shirt);
        if (changed) {
          setCurrentUser(freshUser);
          setStoredAuthUser(JSON.stringify(freshUser));
        }
      }

      const latestN = rRes.notifications?.[0] || null;
      const latestSeq = Number(latestN?.seq || 0);
      if (latestSeq > 0) {
        if (lastNotifSeqRef.current === 0) {
          lastNotifSeqRef.current = latestSeq;
          localStorage.setItem('sr_last_notif_seq', String(latestSeq));
        } else if (latestSeq > lastNotifSeqRef.current) {
          lastNotifSeqRef.current = latestSeq;
          localStorage.setItem('sr_last_notif_seq', String(latestSeq));
          const forMe =
            !cur ||
            !latestN ||
            latestN.target === 'ALL' ||
            latestN.target === cur.id ||
            (isAdminRole(cur.role) && latestN.target === 'HQ-ADMIN-01');
          if (forMe && latestN) {
            const upTitle = String(latestN.title || '').toUpperCase();
            const isPatrol = upTitle.includes('RONDA') || upTitle.includes('PATROL');
            const tone: BannerTone =
              latestN.severity === 'CRITICAL'
                ? 'critical'
                : isPatrol || latestN.severity === 'WARNING'
                  ? 'patrol'
                  : 'info';
            pushBanner({
              title: latestN.title,
              message: latestN.message,
              tone,
              tag:
                latestN.severity === 'CRITICAL'
                  ? isPatrol
                    ? 'HQ REPORT'
                    : 'URGENT'
                  : isPatrol
                    ? 'RONDA WARNING'
                    : 'ALERT',
              durationMs: 7000,
            });
            sendOsPhoneNotification(
              latestN.title,
              latestN.message,
              latestN.id || 'sr-alert'
            );
          }
        }
      }

      const srvSeq = Number(rRes.alarm_seq || 0);
      if (srvSeq > 0) {
        if (lastSeqRef.current === 0) {
          lastSeqRef.current = srvSeq;
          localStorage.setItem('sr_last_alarm_seq', String(srvSeq));
        } else if (srvSeq > lastSeqRef.current) {
          lastSeqRef.current = srvSeq;
          localStorage.setItem('sr_last_alarm_seq', String(srvSeq));
          if (
            !cur ||
            !latestN ||
            latestN.target === 'ALL' ||
            latestN.target === cur.id ||
            (isAdminRole(cur.role) && latestN.target === 'HQ-ADMIN-01')
          ) {
            triggerSiren(latestN);
          }
        }
      }
      setInitialLoaded(true);
    } catch {
      setInitialLoaded(true);
    } finally {
      if (reqSeq === requestSeqRef.current) {
        refreshInFlightRef.current = false;
      }
    }
  }, [pushBanner, triggerSiren]);

  const refreshHaze = useCallback(async () => {
    try {
      const h = await api.getHaze();
      setHazeData(h);
    } catch {
      // keep previous haze
    }
  }, []);

  useEffect(() => {
    void refreshCoreData(true);
    void refreshHaze();
    const fastId = window.setInterval(() => {
      void refreshCoreData(false);
    }, 3000);
    const hazeId = window.setInterval(refreshHaze, 15000);
    return () => {
      window.clearInterval(fastId);
      window.clearInterval(hazeId);
    };
  }, [refreshCoreData, refreshHaze]);

  useEffect(() => {
    const onUnauthorized = () => {
      authEpochRef.current += 1;
      stopSiren();
      clearAuthToken();
      setCurrentUser(null);
      clearStoredAuthUser();
    };
    window.addEventListener('sr:unauthorized', onUnauthorized);
    return () => window.removeEventListener('sr:unauthorized', onUnauthorized);
  }, [stopSiren]);

  useEffect(() => {
    if (!currentUser) return;
    return subscribeSmartRiverRealtime(() => {
      void refreshCoreData(false);
    });
  }, [currentUser, refreshCoreData]);

  useEffect(() => {
    if (!currentUser) return;
    const runSync = () => {
      const u = currentUserRef.current;
      if (!u) return;
      void syncSnapshotToSupabase(
        rbacDataRef.current,
        sensorsDataRef.current,
        u.id,
        isAdminRole(u.role)
      );
    };
    const firstTimer = window.setTimeout(runSync, 5000);
    const syncId = window.setInterval(runSync, 30000);
    return () => {
      window.clearTimeout(firstTimer);
      window.clearInterval(syncId);
    };
  }, [currentUser]);

  const handleLogout = () => {
    authEpochRef.current += 1;
    stopSiren();
    void api.postRbac({ action: 'logout' }).catch(() => {});
    void signOutSupabaseOperator();
    clearAuthToken();
    getAndroidBridge()?.setAuthenticatedUser?.('', '');
    setCurrentUser(null);
    clearStoredAuthUser();
  };

  const handleBroadcastAlarm = async () => {
    try {
      await api.postRbac({
        action: 'send_alert',
        target: 'ALL',
        message: 'Priority Hazmat Dispatch Alert at Sungai Tiram NODE-01.',
      });
      showToast('Emergency alarm broadcasted to all field units.');
      refreshCoreData();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Broadcast failed');
    }
  };

  const handleNodeSwitch = async (nodeId: string) => {
    try {
      await api.postSimpleAdmin({ action: 'switch_node', node_id: nodeId });
      showToast(`Switched telemetry view to ${nodeId}`);
      refreshCoreData();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Node switch failed');
    }
  };

  const workers = useMemo(
    () => Object.values(rbacData.users || {}).filter((u) => !isAdminRole(u.role)),
    [rbacData.users]
  );

  const openTasksCount = useMemo(
    () => (rbacData.tasks || []).filter((t) => t.status !== 'COMPLETED' && t.status !== 'VERIFIED').length,
    [rbacData.tasks]
  );

  const desktopNavItems = useMemo(
    () => [
      { value: 'home', label: 'Overview' },
      {
        value: 'reports',
        label: (
          <span className="inline-flex items-center gap-1">
            Tasks
            {openTasksCount > 0 && (
              <span className="mono text-[10px] font-bold px-1.5 rounded-full bg-rose-500/15 text-rose-700">
                {openTasksCount}
              </span>
            )}
          </span>
        ),
      },
      { value: 'workflows', label: 'Routine' },
      { value: 'stock', label: 'Inventory' },
      { value: 'tracking', label: 'Tracking' },
      { value: 'map', label: 'Map' },
      { value: 'settings', label: 'Settings' },
    ],
    [openTasksCount]
  );

  const backendOnline =
    sensorsData.backend_online !== false && rbacData.backend_online !== false;

  const nodeIds = Object.keys(sensorsData.devices || {});
  const activeNodeId = sensorsData.active_device || 'NODE-01';
  const liveBox = getLiveBoxCoords(sensorsData.devices, activeNodeId, rbacData.box_location);

  const handleQuickRelocate = async (newLat: number, newLon: number, label?: string) => {
    if (!currentUser || !isAdminRole(currentUser.role)) return;
    setRelocateBusy(true);
    try {
      const explicitLabel = (label ?? relocateCustomName).trim();
      const finalName = explicitLabel || (await reverseGeocodeBoxName(newLat, newLon));
      const res = await api.postRbac<{ ok: boolean; error?: string }>({
        action: 'relocate_box',
        device_id: activeNodeId,
        lat: Number(newLat.toFixed(6)),
        lon: Number(newLon.toFixed(6)),
        name: finalName,
      });
      if (!res.ok) throw new Error(res.error || 'Relocation failed');
      setRelocateCustomName('');
      setRelocateModalOpen(false);
      showToast(`Box relocated to ${finalName} (${newLat.toFixed(5)}, ${newLon.toFixed(5)})`);
      await refreshCoreData();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to relocate box');
    } finally {
      setRelocateBusy(false);
    }
  };

  return (
    <>
      <SplashScreen ready={initialLoaded} />

      <audio ref={sirenAudioRef} src="/api/siren.wav" preload="auto" loop playsInline />

      <NotificationBanner
        notice={bannerNotice}
        onDismiss={() => setBannerNotice(null)}
      />

      <AlarmOverlay
        open={alarmOpen}
        notification={alarmNotif}
        gasLevel={Math.round(sensorsData.sensors?.gas_level ?? 0)}
        riskScore={Math.round(sensorsData.telemetry?.risk_score ?? 0)}
        onAcknowledge={stopSiren}
      />

      <InstallAppPrompt />

      {!currentUser ? (
        <AuthScreen
          backendOnline={backendOnline}
          onSuccess={(u) => {
            authEpochRef.current += 1;
            currentUserRef.current = u;
            getAndroidBridge()?.setAuthenticatedUser?.(u.id, u.role);
            setCurrentUser(u);
            void refreshCoreData(true);
          }}
        />
      ) : !isAdminRole(currentUser.role) ? (
        <WorkerPortal
          user={currentUser}
          sensorsData={sensorsData}
          hazeData={hazeData}
          rbacData={rbacData}
          pingMs={pingMs}
          tempUnit={tempUnit}
          onChangeTempUnit={handleChangeTempUnit}
          onOpenRoutineVerify={(step, lat, lon) =>
            setRoutineStepVerify({ step, lat, lon })
          }
          onWithdrawItem={(item) => setWithdrawItem(item)}
          onOpenTutorial={() => setTutorialOpen(true)}
          onTestAlarm={() =>
            triggerSiren({
              target: currentUser.id,
              title: 'Sentinel Audio Test',
              message: 'Emergency dispatch siren & audio check verified.',
              severity: 'CRITICAL',
            })
          }
          onRefresh={refreshCoreData}
          onLogout={handleLogout}
          onPushBanner={pushBanner}
          showToast={showToast}
        />
      ) : (
        <div className="sr-app-shell relative min-h-screen text-slate-900 dark:text-slate-100 pb-28 lg:pb-12">
          <div className="sr-glass-backdrop" data-glisse-backdrop="" />

          {/* Top Crisp Command Header (no nested backdrop-filter for WebKit clarity) */}
          <header className="sticky top-0 z-30 bg-white/95 dark:bg-slate-900/95 border-b border-slate-200/80 dark:border-slate-800 pt-[env(safe-area-inset-top)]">
            <div className="max-w-[1440px] mx-auto px-4 sm:px-6 h-14 flex items-center justify-between gap-2">
              {/* Brand & Station Selector */}
              <div className="flex items-center gap-2 shrink-0">
                <div className="w-8 h-8 rounded-xl bg-teal-600 text-white flex items-center justify-center shrink-0 shadow-xs">
                  <Waves className="w-4 h-4" />
                </div>
                <span className="hidden sm:inline text-sm font-bold tracking-tight text-slate-900 dark:text-white whitespace-nowrap">
                  SmartRiver
                </span>
                <span className="text-slate-300 dark:text-slate-700 hidden sm:inline">/</span>
                {nodeIds.length > 1 ? (
                  <select
                    value={activeNodeId}
                    onChange={(e) => handleNodeSwitch(e.target.value)}
                    aria-label="Select station node"
                    className="w-[122px] sm:w-[136px] 2xl:w-[165px] text-xs font-semibold text-slate-700 dark:text-slate-200 bg-white/80 dark:bg-slate-800/80 border border-slate-200/80 dark:border-slate-700 rounded-xl px-2 py-1 cursor-pointer focus:outline-none truncate"
                  >
                    {nodeIds.map((nid) => (
                      <option key={nid} value={nid} className="bg-white dark:bg-slate-900">
                        {nid} · {cleanText(nid === activeNodeId ? liveBox.name : sensorsData.devices[nid]?.name)}
                      </option>
                    ))}
                  </select>
                ) : (
                  <span className="text-xs font-medium text-slate-600 dark:text-slate-300">
                    {activeNodeId}
                  </span>
                )}
              </div>

              {/* Desktop Glisse Liquid Glass Navigation */}
              <div className="hidden lg:flex items-center">
                <SegmentedControl
                  aria-label="Command workspace navigation"
                  size="sm"
                  value={activeTab}
                  onValueChange={(v) => setActiveTab(v as AdminTabId)}
                  className="sr-seg-nav"
                  items={desktopNavItems}
                />
              </div>

              {/* Right Glisse Liquid Glass Controls */}
              <div className="flex items-center gap-1.5 shrink-0">
                <span className="hidden sm:inline-flex">
                  <Button
                    size="sm"
                    onClick={() => handleChangeTempUnit(tempUnit === 'C' ? 'F' : 'C')}
                    title="Switch temperature unit"
                  >
                    °{tempUnit}
                  </Button>
                </span>
                <Button
                  size="sm"
                  icon={darkMode ? <Sun className="w-3.5 h-3.5" /> : <Moon className="w-3.5 h-3.5" />}
                  aria-label="Switch theme"
                  onClick={() => setDarkMode(!darkMode)}
                />
                <span className="hidden sm:inline-flex">
                  <Button
                    size="sm"
                    icon={<BookOpen className="w-3.5 h-3.5" />}
                    aria-label="Operator guide"
                    onClick={() => setTutorialOpen(true)}
                  />
                </span>
                <Button
                  size="sm"
                  variant="filled"
                  destructive
                  icon={<BellRing className="w-3.5 h-3.5" />}
                  aria-label="Broadcast emergency alarm"
                  onClick={handleBroadcastAlarm}
                >
                  <span className="hidden sm:inline">Alert All</span>
                </Button>
                <Button
                  size="sm"
                  icon={<LogOut className="w-3.5 h-3.5" />}
                  aria-label={`Sign out (${currentUser.id})`}
                  onClick={handleLogout}
                  title={`Sign out (${currentUser.id})`}
                >
                  <span className="hidden sm:inline">Sign out</span>
                </Button>
              </div>
            </div>
          </header>

          {/* Main Workspace */}
          <main className="relative z-10 max-w-[1440px] mx-auto px-4 sm:px-6 pt-5">
            {activeTab === 'home' && (
              <OverviewTab
                sensorsData={sensorsData}
                hazeData={hazeData}
                rbacData={rbacData}
                tempUnit={tempUnit}
                actorId={currentUser.id}
                onOpenDispatch={() => setDispatchOpen(true)}
                onInspectDossier={(t) => setInspectDossier(t)}
                onInspectEvidence={(entry) => setInspectEvidence(entry)}
                onLocateWorker={(lat, lon, uid) => {
                  setMapFocus({ lat, lon, label: uid, ts: Date.now() });
                  setActiveTab('map');
                  showToast(`Centered GIS map on ${uid}`);
                }}
                onRelocateBox={() => setRelocateModalOpen(true)}
                onSwitchTab={(t) => setActiveTab(t)}
                onRefresh={refreshCoreData}
                showToast={showToast}
              />
            )}

            {activeTab === 'reports' && (
              <DossiersTab
                tasks={rbacData.tasks || []}
                gallery={sensorsData.gallery || []}
                actorId={currentUser.id}
                onOpenDispatch={() => setDispatchOpen(true)}
                onOpenEvidenceReport={() => setReportModalOpen(true)}
                onInspectDossier={(t) => setInspectDossier(t)}
                onInspectEvidence={(entry) => setInspectEvidence(entry)}
                onRefresh={refreshCoreData}
                showToast={showToast}
              />
            )}

            {activeTab === 'workflows' && (
              <RoutineTab
                users={rbacData.users || {}}
                dailyWorkflows={rbacData.daily_workflows || {}}
                patrolGraceMin={rbacData.security_policy?.patrol_grace_min ?? 15}
                patrolDate={rbacData.patrol_date}
                sensorsData={sensorsData}
                hazeData={hazeData}
                tasks={rbacData.tasks || []}
                accountability={rbacData.accountability}
                complianceLogs={rbacData.compliance_logs || []}
                stockLogs={rbacData.stock_logs || []}
                locationReasons={rbacData.location_reasons || []}
                onInspectProof={(entry) => setInspectEvidence(entry)}
                onOpenEvidenceReport={() => setReportModalOpen(true)}
                onRefresh={refreshCoreData}
                showToast={showToast}
              />
            )}

            {activeTab === 'stock' && (
              <InventoryTab
                inventory={rbacData.inventory || []}
                stockLogs={rbacData.stock_logs || []}
                actorId={currentUser.id}
                users={rbacData.users || {}}
                workerToolboxes={rbacData.worker_toolboxes || {}}
                onWithdrawItem={(item) => setWithdrawItem(item)}
                onEditItem={(item) => setEditItem(item)}
                onInspectProof={(entry) => setInspectEvidence(entry)}
                onRefresh={refreshCoreData}
                showToast={showToast}
              />
            )}

            {activeTab === 'tracking' && (
              <TrackingTab
                rbacData={rbacData}
                sensorsData={sensorsData}
                hazeData={hazeData}
                onInspectDossier={(t) => setInspectDossier(t)}
                onInspectProof={(entry) => setInspectEvidence(entry)}
                onLocateWorker={(lat, lon, uid) => {
                  setMapFocus({ lat, lon, label: uid, ts: Date.now() });
                  setActiveTab('map');
                  showToast(`Centered River Map on ${uid}`);
                }}
                onSwitchTab={(t) => setActiveTab(t)}
                onOpenEvidenceReport={() => setReportModalOpen(true)}
                onRefresh={refreshCoreData}
                showToast={showToast}
              />
            )}

            {activeTab === 'map' && (
              <GisMapTab
                devices={sensorsData.devices || {}}
                activeDeviceId={activeNodeId}
                users={rbacData.users || {}}
                focusTarget={mapFocus}
                accountability={rbacData.accountability}
                locationReasons={rbacData.location_reasons || []}
                boxRadiusM={rbacData.security_policy?.box_radius_m ?? 100}
                boxLocation={rbacData.box_location}
                isAdmin={isAdminRole(currentUser.role)}
                startRelocateMode={mapStartRelocate}
                onRelocateStarted={() => setMapStartRelocate(false)}
                onRefresh={refreshCoreData}
                showToast={showToast}
              />
            )}

            {activeTab === 'settings' && (
              <AdminTab
                devices={sensorsData.devices || {}}
                devicesHealth={sensorsData.devices_health}
                activeDeviceId={activeNodeId}
                users={rbacData.users || {}}
                accountability={rbacData.accountability}
                securityPolicy={rbacData.security_policy}
                boxLock={rbacData.box_lock}
                complianceLogs={rbacData.compliance_logs || []}
                loginAuditLogs={rbacData.login_audit_logs || []}
                securityStats={rbacData.security_stats || {}}
                demoVideoMode={sensorsData.telemetry?.demo_video_mode}
                onOpenPersonnelModal={(u) => {
                  setEditingPersonnel(u);
                  setPersonnelModalOpen(true);
                }}
                onRefresh={refreshCoreData}
                showToast={showToast}
              />
            )}
          </main>

          {/* Mobile More Navigation Drawer */}
          {mobileMoreOpen && (
            <div
              className="lg:hidden fixed inset-0 z-40 bg-slate-950/25 backdrop-blur-[2px] flex items-end justify-center px-3 pb-24"
              onClick={() => setMobileMoreOpen(false)}
            >
              <div
                role="dialog"
                aria-modal="true"
                aria-label="More navigation"
                onClick={(e) => e.stopPropagation()}
                className="w-full max-w-sm"
              >
                <Glass
                  variant="regular"
                  style={{ borderRadius: 24, padding: 14 }}
                  className="bg-white/95 dark:bg-slate-900/95 shadow-2xl border border-white/70 dark:border-slate-700/80 space-y-2"
                >
                  <div className="px-2 py-1 text-[11px] font-bold uppercase tracking-wider text-slate-400">
                    More Command Tools
                  </div>
                  <div className="grid grid-cols-1 gap-1.5">
                    <button
                      type="button"
                      data-testid="hq-more-tracking"
                      onClick={() => {
                        setActiveTab('tracking');
                        setMobileMoreOpen(false);
                      }}
                      className={`w-full flex items-center gap-3 px-3.5 py-3 rounded-2xl text-left text-sm font-semibold transition cursor-pointer ${
                        activeTab === 'tracking'
                          ? 'bg-teal-600 text-white'
                          : 'bg-slate-100/80 dark:bg-slate-800/80 text-slate-900 dark:text-slate-100 hover:bg-slate-200/80'
                      }`}
                    >
                      <ShieldCheck className="w-4 h-4 shrink-0" />
                      <span>Audit &amp; Tracking</span>
                    </button>
                    <button
                      type="button"
                      data-testid="hq-more-map"
                      onClick={() => {
                        setActiveTab('map');
                        setMobileMoreOpen(false);
                      }}
                      className={`w-full flex items-center gap-3 px-3.5 py-3 rounded-2xl text-left text-sm font-semibold transition cursor-pointer ${
                        activeTab === 'map'
                          ? 'bg-teal-600 text-white'
                          : 'bg-slate-100/80 dark:bg-slate-800/80 text-slate-900 dark:text-slate-100 hover:bg-slate-200/80'
                      }`}
                    >
                      <MapPin className="w-4 h-4 shrink-0" />
                      <span>Live River Map</span>
                    </button>
                    <button
                      type="button"
                      data-testid="hq-more-settings"
                      onClick={() => {
                        setActiveTab('settings');
                        setMobileMoreOpen(false);
                      }}
                      className={`w-full flex items-center gap-3 px-3.5 py-3 rounded-2xl text-left text-sm font-semibold transition cursor-pointer ${
                        activeTab === 'settings'
                          ? 'bg-teal-600 text-white'
                          : 'bg-slate-100/80 dark:bg-slate-800/80 text-slate-900 dark:text-slate-100 hover:bg-slate-200/80'
                      }`}
                    >
                      <Settings className="w-4 h-4 shrink-0" />
                      <span>Admin &amp; Settings</span>
                    </button>
                    <button
                      type="button"
                      data-testid="hq-more-evidence-report"
                      onClick={() => {
                        setMobileMoreOpen(false);
                        setReportModalOpen(true);
                      }}
                      className="w-full flex items-center gap-3 px-3.5 py-3 rounded-2xl text-left text-sm font-semibold transition cursor-pointer bg-teal-50/90 dark:bg-teal-950/60 text-teal-800 dark:text-teal-200 border border-teal-200/80 dark:border-teal-800/70 hover:bg-teal-100/90"
                    >
                      <Printer className="w-4 h-4 shrink-0 text-teal-600" />
                      <span>Evidence Report (PDF)</span>
                    </button>
                  </div>
                  <div className="pt-1 border-t border-slate-200/70 dark:border-slate-700/70 grid grid-cols-2 gap-1.5">
                    <button
                      type="button"
                      onClick={() => handleChangeTempUnit(tempUnit === 'C' ? 'F' : 'C')}
                      className="flex items-center justify-center gap-1.5 px-3 py-2 rounded-xl bg-slate-100/80 dark:bg-slate-800/80 text-xs font-semibold text-slate-700 dark:text-slate-200 cursor-pointer"
                    >
                      <Thermometer className="w-3.5 h-3.5 text-teal-600" />
                      Unit: °{tempUnit}
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        setMobileMoreOpen(false);
                        setTutorialOpen(true);
                      }}
                      className="flex items-center justify-center gap-1.5 px-3 py-2 rounded-xl bg-slate-100/80 dark:bg-slate-800/80 text-xs font-semibold text-slate-700 dark:text-slate-200 cursor-pointer"
                    >
                      <BookOpen className="w-3.5 h-3.5 text-teal-600" />
                      Operator Guide
                    </button>
                  </div>
                </Glass>
              </div>
            </div>
          )}

          {/* Mobile Floating Glisse Liquid Glass 5-Tab Bar (all 5 fit 320px-430px with zero clipping) */}
          <div className="lg:hidden fixed bottom-0 inset-x-0 z-50 flex justify-center px-2 pb-[max(0.65rem,env(safe-area-inset-bottom))] pointer-events-none">
            <div className="pointer-events-auto">
              <TabBar
                aria-label="HQ Navigation"
                data-testid="hq-mobile-nav-bar"
                className="sr-tabbar-5"
                value={mobileMoreOpen || isSecondaryHqTab(activeTab) ? 'more' : activeTab}
                onValueChange={(v) => {
                  if (v === 'more') {
                    setMobileMoreOpen((o) => !o);
                  } else {
                    setMobileMoreOpen(false);
                    setActiveTab(v as AdminTabId);
                  }
                }}
                items={[
                  { value: 'home', label: 'Home', icon: <LayoutDashboard className="w-4 h-4" /> },
                  { value: 'reports', label: 'Tasks', icon: <FileText className="w-4 h-4" /> },
                  { value: 'workflows', label: 'Ronda', icon: <ClipboardCheck className="w-4 h-4" /> },
                  { value: 'stock', label: 'Stock', icon: <Package className="w-4 h-4" /> },
                  {
                    value: 'more',
                    label:
                      activeTab === 'tracking'
                        ? 'Audit'
                        : activeTab === 'map'
                          ? 'Map'
                          : activeTab === 'settings'
                            ? 'Admin'
                            : 'More',
                    icon:
                      activeTab === 'tracking' ? (
                        <ShieldCheck className="w-4 h-4" />
                      ) : activeTab === 'map' ? (
                        <MapPin className="w-4 h-4" />
                      ) : activeTab === 'settings' ? (
                        <Settings className="w-4 h-4" />
                      ) : (
                        <LayoutGrid className="w-4 h-4" />
                      ),
                  },
                ]}
              />
            </div>
          </div>
        </div>
      )}

      {/* Shared Modals */}
      <EvidenceReportModal
        open={reportModalOpen}
        params={reportModalOpen ? buildCurrentReportParams() : null}
        onClose={() => setReportModalOpen(false)}
        onInspectImage={(url, title, subtitle) =>
          setInspectEvidence({
            id: url,
            title,
            timeLabel: subtitle || '',
            dateLabel: rbacData.patrol_date || '',
            imageUrl: url,
            report: title,
            deviceId: activeNodeId,
            locationName: 'Sungai Tiram Sector',
            raw: {},
          })
        }
        showToast={showToast}
      />
      <EvidenceLightboxModal
        entry={inspectEvidence}
        onClose={() => setInspectEvidence(null)}
      />
      <DossierDetailModal
        task={inspectDossier}
        onClose={() => setInspectDossier(null)}
        onAttachTaskCctv={async (taskId) => {
          try {
            const res = await api.postRbac<{ ok: boolean; task?: MissionTask; error?: string }>({
              action: 'attach_task_cctv',
              task_id: taskId,
            });
            if (res.ok && res.task) {
              setInspectDossier(res.task);
              showToast(`Attached live CCTV snapshot to ${taskId}`);
              refreshCoreData();
            } else {
              showToast(res.error || 'Could not capture CCTV snapshot');
            }
          } catch (err) {
            showToast(err instanceof Error ? err.message : 'Capture failed');
          }
        }}
      />
      <DispatchModal
        open={dispatchOpen}
        workers={workers}
        onClose={() => setDispatchOpen(false)}
        onSubmitted={refreshCoreData}
        showToast={showToast}
      />
      <WithdrawStockModal
        item={withdrawItem}
        actorId={currentUser?.id || 'HQ-ADMIN-01'}
        actorRole={currentUser?.role || 'HQ_ADMIN'}
        toolboxQty={
          currentUser && withdrawItem
            ? Number(
                rbacData.worker_toolboxes?.[currentUser.id]?.items?.[withdrawItem.part_id]
                  ?.qty ?? 0
              )
            : 0
        }
        gpsLat={currentUser?.gps_lat}
        gpsLon={currentUser?.gps_lon}
        gpsMock={Boolean(currentUser?.gps_mock)}
        onClose={() => setWithdrawItem(null)}
        onSuccess={refreshCoreData}
        showToast={showToast}
      />
      <ItemEditModal
        item={editItem}
        actorId={currentUser?.id || 'HQ-ADMIN-01'}
        onClose={() => setEditItem(null)}
        onSuccess={refreshCoreData}
        showToast={showToast}
      />
      <PersonnelModal
        open={personnelModalOpen}
        editingUser={editingPersonnel}
        suggestedId={`WORKER-0${Object.keys(rbacData.users || {}).length + 1}`}
        onClose={() => setPersonnelModalOpen(false)}
        onSuccess={refreshCoreData}
        showToast={showToast}
      />
      <RoutineVerifyModal
        step={routineStepVerify?.step || null}
        userId={currentUser?.id || 'WORKER-01'}
        userRole={currentUser?.role || 'FIELD_WORKER'}
        lat={routineStepVerify?.lat || liveBox.lat}
        lon={routineStepVerify?.lon || liveBox.lon}
        boxLat={liveBox.lat}
        boxLon={liveBox.lon}
        gpsMock={Boolean(currentUser?.gps_mock)}
        boxRadiusM={rbacData.security_policy?.box_radius_m ?? 100}
        boxLock={rbacData.box_lock}
        onClose={() => setRoutineStepVerify(null)}
        onSuccess={refreshCoreData}
        showToast={showToast}
      />
      <TutorialModal
        open={tutorialOpen}
        isAdmin={isAdminRole(currentUser?.role)}
        userName={cleanText(currentUser?.name || currentUser?.id || 'Operator')}
        onClose={closeTutorial}
        onSyncGps={() => {
          showToast('Live GPS synced to station telemetry.');
          refreshCoreData();
        }}
        onTestAlarm={() =>
          triggerSiren({
            target: currentUser?.id || 'ALL',
            title: 'Sentinel Audio Test',
            message: 'Emergency dispatch siren & notification check verified.',
            severity: 'CRITICAL',
          })
        }
      />

      {/* HQ Admin Only: Quick 1-Tap Box Relocation Modal */}
      {relocateModalOpen && currentUser && isAdminRole(currentUser.role) && (
        <div
          className="fixed inset-0 z-[65] bg-slate-950/75 backdrop-blur-xs flex items-center justify-center p-4"
          onClick={() => !relocateBusy && setRelocateModalOpen(false)}
        >
          <div
            data-testid="hq-relocate-modal"
            className="w-full max-w-md rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl p-5 space-y-4"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-start justify-between gap-2">
              <div>
                <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
                  <MapPin className="w-4 h-4 text-sky-600" />
                  Relocate Sensor Box ({activeNodeId})
                </h3>
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                  HQ Admin Only · Moves the {rbacData.security_policy?.box_radius_m ?? 100}m geofence &amp; worker navigation pin.
                </p>
              </div>
              <button
                type="button"
                onClick={() => setRelocateModalOpen(false)}
                className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-500 cursor-pointer"
                aria-label="Close relocation dialog"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700 text-xs space-y-1">
              <div className="text-slate-500 dark:text-slate-400">Current Box Location</div>
              <div className="font-semibold text-slate-900 dark:text-white">{cleanText(liveBox.name)}</div>
              <div className="mono text-[11px] text-teal-700 dark:text-teal-400">
                {liveBox.lat.toFixed(6)}, {liveBox.lon.toFixed(6)}
              </div>
            </div>

            <input
              type="text"
              data-testid="hq-relocate-name-input"
              value={relocateCustomName}
              onChange={(e) => setRelocateCustomName(e.target.value)}
              placeholder="Location name (auto-detected from GPS if blank)"
              className="w-full min-h-[38px] px-3 py-2 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 text-xs text-slate-900 dark:text-white"
            />

            <div className="grid grid-cols-1 gap-2">
              <button
                type="button"
                data-testid="hq-relocate-use-gps-btn"
                disabled={relocateBusy}
                onClick={() => {
                  if (!('geolocation' in navigator)) {
                    showToast('GPS unavailable; choose Tap Location on Map.');
                    return;
                  }
                  setRelocateBusy(true);
                  navigator.geolocation.getCurrentPosition(
                    (pos) => {
                      void handleQuickRelocate(pos.coords.latitude, pos.coords.longitude);
                    },
                    () => {
                      setRelocateBusy(false);
                      showToast('Could not get device GPS. Use Tap Location on Map instead.');
                    },
                    { enableHighAccuracy: true, timeout: 8000 }
                  );
                }}
                className="min-h-[42px] w-full px-4 py-2.5 rounded-xl bg-teal-600 hover:bg-teal-700 disabled:opacity-50 text-white text-xs font-bold flex items-center justify-center gap-2 cursor-pointer"
              >
                <Crosshair className="w-4 h-4" />
                {relocateBusy ? 'Updating Box GPS...' : '1-Tap: Relocate to My Current GPS'}
              </button>

              <button
                type="button"
                data-testid="hq-relocate-pick-map-btn"
                disabled={relocateBusy}
                onClick={() => {
                  setRelocateModalOpen(false);
                  setMapStartRelocate(true);
                  setActiveTab('map');
                }}
                className="min-h-[42px] w-full px-4 py-2.5 rounded-xl bg-sky-600 hover:bg-sky-700 disabled:opacity-50 text-white text-xs font-bold flex items-center justify-center gap-2 cursor-pointer"
              >
                <MapPin className="w-4 h-4" />
                Tap Location on River Map
              </button>

              <button
                type="button"
                disabled={relocateBusy}
                onClick={() =>
                  handleQuickRelocate(
                    SUNGAI_TIRAM_BOX.lat,
                    SUNGAI_TIRAM_BOX.lon,
                    'Sg. Tiram · Riverbank Sensor Box'
                  )
                }
                className="min-h-[38px] w-full px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-200 text-xs font-semibold flex items-center justify-center gap-1.5 cursor-pointer"
              >
                <RotateCcw className="w-3.5 h-3.5" />
                Reset to Default ({SUNGAI_TIRAM_BOX.lat}, {SUNGAI_TIRAM_BOX.lon})
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}

export default App;
