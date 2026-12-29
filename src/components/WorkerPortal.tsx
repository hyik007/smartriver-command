import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  AlertTriangle,
  Award,
  BellRing,
  BookOpen,
  Camera,
  CheckCircle2,
  ChevronDown,
  ClipboardCheck,
  Clock,
  Eye,
  Lock,
  LogOut,
  Maximize2,
  Minimize2,
  Navigation,
  Package,
  RefreshCw,
  Smartphone,
  Trophy,
  Truck,
  User,
  Warehouse,
  WifiOff,
  Wrench,
  X,
} from 'lucide-react';
import { Progress, SegmentedControl, TabBar } from 'glisse';
import { openInstallPrompt } from './InstallAppPrompt';
import { BoxLockModal } from './BoxLockModal';
import { DossierDetailModal, RefillToolboxModal, type RefillRequestTarget } from './Modals';
import { VisualToolbox } from './VisualToolbox';
import { ShiftStatusStrip } from './worker/ShiftStatusStrip';
import { WorkerCompletedCard } from './worker/WorkerCompletedCard';
import { WorkerHeader } from './worker/WorkerHeader';
import { WorkerReadingsCard } from './worker/WorkerReadingsCard';
import {
  formatCountdownSec,
  formatHm12,
  getTaskMedia,
  loadWorkerDrafts,
  resolveStepUnix,
} from './worker/workerUtils';
import { getRondaSlotTheme } from '../lib/rondaColors';
import { mirrorEvidenceProofToSupabase } from '../lib/supabaseSync';
import {
  api,
  calcDistanceMeters,
  cleanText,
  compressImageToBase64,
  getAndroidBridge,
  getClientPlatformLabel,
  isAdminRole,
  isRunningInsideApk,
  resolveItemImg,
} from '../lib/api';
import { getLiveBoxCoords, SUNGAI_TIRAM_BOX } from '../lib/riverMap';
import { calculatePureMaxRisk } from '../lib/riskScore';
import { resolveEvidenceUrl } from '../lib/dailyReport';
import {
  getPhoneNotificationPermission,
  requestPhoneNotificationPermission,
  sendOsPhoneNotification,
  type PhoneBannerNotice,
} from '../lib/notifications';
import type {
  HazeResponse,
  InventoryItem,
  MissionTask,
  RbacState,
  RbacUser,
  RoutineStep,
  SensorsResponse,
  WorkerTabId,
} from '../types';

interface WorkerPortalProps {
  user: RbacUser;
  sensorsData: SensorsResponse;
  hazeData: HazeResponse;
  rbacData: RbacState;
  pingMs: number;
  tempUnit: 'C' | 'F';
  onChangeTempUnit?: (u: 'C' | 'F') => void;
  onOpenRoutineVerify: (step: RoutineStep, lat: number, lon: number) => void;
  onWithdrawItem: (item: InventoryItem) => void;
  onOpenTutorial: () => void;
  onTestAlarm: () => void;
  onRefresh: () => void;
  onLogout: () => void;
  onPushBanner?: (
    opts: Omit<PhoneBannerNotice, 'id' | 'timeLabel'> & { durationMs?: number }
  ) => void;
  showToast: (msg: string) => void;
}

export const WorkerPortal: React.FC<WorkerPortalProps> = ({
  user,
  sensorsData,
  hazeData,
  rbacData,
  pingMs,
  tempUnit,
  onOpenRoutineVerify,
  onWithdrawItem,
  onOpenTutorial,
  onTestAlarm,
  onRefresh,
  onLogout,
  onPushBanner,
  showToast,
}) => {
  const [tab, setTab] = useState<WorkerTabId>('missions');
  const [missionSubTab, setMissionSubTab] = useState<'active' | 'completed'>('active');
  const [routineFilter, setRoutineFilter] = useState<'ALL' | 'PENDING' | 'VERIFIED'>('ALL');
  const [gpsActive] = useState(true);
  const [lat, setLat] = useState(Number(user.gps_lat || SUNGAI_TIRAM_BOX.lat));
  const [lon, setLon] = useState(Number(user.gps_lon || SUNGAI_TIRAM_BOX.lon));
  const [mockGps, setMockGps] = useState(false);
  const latRef = useRef(lat);
  const lonRef = useRef(lon);
  latRef.current = lat;
  lonRef.current = lon;
  const initialDrafts = useMemo(() => loadWorkerDrafts(user.id), [user.id]);
  const [rootCauseMap, setRootCauseMap] = useState<Record<string, string>>(initialDrafts.rootCauses);
  const [partUsedMap, setPartUsedMap] = useState<Record<string, string>>(initialDrafts.parts);
  const [noteMap, setNoteMap] = useState<Record<string, string>>(initialDrafts.notes);
  const [offsiteReasonMap, setOffsiteReasonMap] = useState<Record<string, string>>({});
  const [reasonModalOpen, setReasonModalOpen] = useState(false);
  const [reasonDraft, setReasonDraft] = useState('');
  const [reasonBusy, setReasonBusy] = useState(false);
  const [boxLockModalOpen, setBoxLockModalOpen] = useState(false);
  const [refillTarget, setRefillTarget] = useState<RefillRequestTarget | null>(null);
  const [browserOnline, setBrowserOnline] = useState(() =>
    typeof navigator !== 'undefined' ? navigator.onLine : true
  );
  const [sosProgress, setSosProgress] = useState(0);
  const [sosSending, setSosSending] = useState(false);
  const sosTimerRef = useRef<number | null>(null);
  const sosFiredRef = useRef(false);
  const [busyTask, setBusyTask] = useState('');
  const [cardsOpen, setCardsOpen] = useState(false);
  const [previewStockItem, setPreviewStockItem] = useState<InventoryItem | null>(null);
  const [inspectTask, setInspectTask] = useState<MissionTask | null>(null);
  // Default ALL task cards to minimized; user taps Expand to work on a task
  const [expandedTasks, setExpandedTasks] = useState<Record<string, boolean>>({});
  const [stockViewTab, setStockViewTab] = useState<'toolbox' | 'warehouse'>('toolbox');
  const [notifPerm, setNotifPerm] = useState(() => getPhoneNotificationPermission());
  const patrolWarnedRef = useRef<Set<string>>(new Set());

  // Enforce Clean White Liquid Glass concept on mobile worker view
  useEffect(() => {
    document.documentElement.classList.remove('dark');
    document.documentElement.setAttribute('data-theme', 'light');
    document.body.classList.remove('sr-worker-dark');
  }, []);

  useEffect(() => {
    setRootCauseMap(initialDrafts.rootCauses);
    setPartUsedMap(initialDrafts.parts);
    setNoteMap(initialDrafts.notes);
  }, [initialDrafts]);

  useEffect(() => {
    try {
      localStorage.setItem(
        `sr_worker_drafts_${user.id}`,
        JSON.stringify({ notes: noteMap, rootCauses: rootCauseMap, parts: partUsedMap })
      );
    } catch {
      // ignore quota errors
    }
  }, [user.id, noteMap, rootCauseMap, partUsedMap]);

  useEffect(() => {
    const onOnline = () => setBrowserOnline(true);
    const onOffline = () => setBrowserOnline(false);
    window.addEventListener('online', onOnline);
    window.addEventListener('offline', onOffline);
    return () => {
      window.removeEventListener('online', onOnline);
      window.removeEventListener('offline', onOffline);
      if (sosTimerRef.current) window.clearInterval(sosTimerRef.current);
    };
  }, []);

  const [uploadingTask, setUploadingTask] = useState<Record<string, '' | 'upload'>>({});
  const [taskUploadError, setTaskUploadError] = useState<Record<string, string>>({});
  const [nowMs, setNowMs] = useState(() => Date.now());

  useEffect(() => {
    const tId = window.setInterval(() => setNowMs(Date.now()), 1000);
    return () => window.clearInterval(tId);
  }, []);

  const myRoutine = rbacData.daily_workflows?.[user.id] || [];
  const wfDoneCnt = myRoutine.filter((r) => r.done).length;

  const openTasks = useMemo(
    () =>
      (rbacData.tasks || []).filter(
        (t) =>
          t.status !== 'COMPLETED' &&
          t.status !== 'VERIFIED' &&
          (t.assigned_to === user.id || t.assigned_to === 'ALL' || !t.assigned_to)
      ),
    [rbacData.tasks, user.id]
  );

  const completedTasks = useMemo(
    () =>
      (rbacData.tasks || []).filter(
        (t) =>
          (t.status === 'COMPLETED' || t.status === 'VERIFIED') &&
          (t.assigned_to === user.id || t.assigned_to === 'ALL' || !t.assigned_to)
      ),
    [rbacData.tasks, user.id]
  );

  const inventory = rbacData.inventory || [];
  const myToolbox = rbacData.worker_toolboxes?.[user.id];
  const boxRadiusM = rbacData.security_policy?.box_radius_m ?? 100;
  const patrolGraceMin = rbacData.security_policy?.patrol_grace_min ?? 15;
  const liveBox = getLiveBoxCoords(sensorsData.devices, sensorsData.active_device, rbacData.box_location);
  const stationDistM = calcDistanceMeters(lat, lon, liveBox.lat, liveBox.lon);
  const isAtBox = !mockGps && stationDistM <= boxRadiusM;
  const myAcct = rbacData.accountability?.[user.id];

  const nowSec = nowMs / 1000;
  const nextRondaStep = myRoutine.find((s) => !s.done) || null;
  const getStepTiming = (step: RoutineStep) => {
    if (step.done) {
      return { status: 'DONE' as const, label: 'Done', sub: step.done_at || step.time, opensAt: '' };
    }
    const { dueTs, graceEndTs } = resolveStepUnix(step, patrolGraceMin);
    if (nowSec >= graceEndTs) {
      const ago = formatCountdownSec(nowSec - dueTs);
      return { status: 'MISSED_REPORTED' as const, label: 'HQ Notified', sub: `Late ${ago}`, opensAt: '' };
    }
    if (nowSec >= dueTs) {
      const left = formatCountdownSec(graceEndTs - nowSec);
      return { status: 'WARNING' as const, label: `${left} left`, sub: 'Due Now', opensAt: '' };
    }
    const inStr = formatCountdownSec(dueTs - nowSec);
    if (dueTs - nowSec <= 900) {
      return { status: 'DUE_SOON' as const, label: `In ${inStr}`, sub: 'Window Open', opensAt: '' };
    }
    const openStr = formatHm12(dueTs - 900);
    return { status: 'LOCKED_EARLY' as const, label: `Opens ${openStr}`, sub: step.time, opensAt: openStr };
  };

  const leaderboard = useMemo(() => {
    return Object.values(rbacData.users || {})
      .filter((u) => !isAdminRole(u.role))
      .map((u) => {
        const acct = rbacData.accountability?.[u.id];
        return {
          id: u.id,
          name: cleanText(u.name),
          pts: acct?.merit_points ?? 100,
          score: acct?.score ?? 100,
          streak: acct?.streak_days ?? 0,
          rankTitle: acct?.rank_title || 'Active Patrol',
          routinePct: acct?.routine_pct ?? 0,
        };
      })
      .sort((a, b) => b.pts - a.pts || b.score - a.score);
  }, [rbacData.users, rbacData.accountability]);

  const nextRondaTiming = nextRondaStep ? getStepTiming(nextRondaStep) : null;
  const routineAlertCount = myRoutine.filter((s) => {
    if (s.done) return false;
    const st = getStepTiming(s).status;
    return st === 'WARNING' || st === 'MISSED_REPORTED';
  }).length;

  useEffect(() => {
    if (!nextRondaStep || !nextRondaTiming) return;
    if (nextRondaTiming.status !== 'WARNING' && nextRondaTiming.status !== 'MISSED_REPORTED') {
      return;
    }
    const key = `${rbacData.patrol_date || 'today'}:${nextRondaStep.id}:${nextRondaTiming.status}`;
    if (patrolWarnedRef.current.has(key)) return;
    patrolWarnedRef.current.add(key);

    const isMissed = nextRondaTiming.status === 'MISSED_REPORTED';
    const title = isMissed
      ? `Missed Ronda Reported · ${nextRondaStep.id}`
      : `Ronda Due Now · ${nextRondaStep.id} (${nextRondaStep.time})`;
    const message = isMissed
      ? `${nextRondaStep.title} is overdue and reported to HQ.`
      : `Complete within ${nextRondaTiming.label} before it reports to HQ.`;

    onPushBanner?.({
      title,
      message,
      tone: isMissed ? 'critical' : 'patrol',
      tag: isMissed ? 'HQ Report' : 'Ronda Due',
      actionLabel: 'Open Ronda',
      onAction: () => setTab('workflows'),
      durationMs: 7500,
    });
    sendOsPhoneNotification(title, message, `ronda-${nextRondaStep.id}`);
  }, [nextRondaStep, nextRondaTiming, rbacData.patrol_date, onPushBanner]);

  const syncGpsToServer = async (nextLat: number, nextLon: number, acc = 5, isMock = false) => {
    try {
      await api.postRbac({
        action: 'record_worker_gps_v25',
        user_id: user.id,
        lat: nextLat,
        lon: nextLon,
        accuracy: acc,
        gps_active: true,
        gps_mock: isMock,
        client_device: getClientPlatformLabel(),
      });
    } catch {
      // silent background sync
    }
  };

  useEffect(() => {
    if (!gpsActive) return;

    const bridge = getAndroidBridge();
    if (bridge?.isGpsReady?.()) {
      const nLat = bridge.getLat?.() || 0;
      const nLon = bridge.getLon?.() || 0;
      const nAcc = bridge.getAccuracy?.() || 5;
      const isMock = Boolean(bridge.isMockGps?.());
      setMockGps(isMock);
      if (nLat !== 0 && nLon !== 0) {
        setLat(nLat);
        setLon(nLon);
        syncGpsToServer(nLat, nLon, nAcc, isMock);
      }
    }

    const nativePollId = bridge
      ? window.setInterval(() => {
          const isMock = Boolean(bridge.isMockGps?.());
          setMockGps(isMock);
          if (bridge.isGpsReady?.()) {
            const nLat = bridge.getLat?.() || 0;
            const nLon = bridge.getLon?.() || 0;
            const nAcc = bridge.getAccuracy?.() || 5;
            if (nLat !== 0 && nLon !== 0) {
              setLat(nLat);
              setLon(nLon);
              syncGpsToServer(nLat, nLon, nAcc, isMock);
            }
          }
        }, 10000)
      : null;

    if (!('geolocation' in navigator)) {
      return () => {
        if (nativePollId) window.clearInterval(nativePollId);
      };
    }
    const id = navigator.geolocation.watchPosition(
      (pos) => {
        setLat(pos.coords.latitude);
        setLon(pos.coords.longitude);
        syncGpsToServer(pos.coords.latitude, pos.coords.longitude, pos.coords.accuracy, Boolean(bridge?.isMockGps?.()));
      },
      () => {
        if (!bridge?.isGpsReady?.()) {
          syncGpsToServer(latRef.current, lonRef.current, 6, Boolean(bridge?.isMockGps?.()));
        }
      },
      { enableHighAccuracy: true, maximumAge: 10000 }
    );
    return () => {
      if (nativePollId) window.clearInterval(nativePollId);
      navigator.geolocation.clearWatch(id);
    };
  }, [gpsActive, user.id]);

  const calibrateGps = () => {
    const bridge = getAndroidBridge();
    if (bridge?.isGpsReady?.()) {
      const nLat = bridge.getLat?.() || 0;
      const nLon = bridge.getLon?.() || 0;
      const nAcc = bridge.getAccuracy?.() || 5;
      const isMock = Boolean(bridge.isMockGps?.());
      setMockGps(isMock);
      if (nLat !== 0 && nLon !== 0) {
        setLat(nLat);
        setLon(nLon);
        syncGpsToServer(nLat, nLon, nAcc, isMock);
        showToast('Android GPS synced.');
        return;
      }
    }
    if ('geolocation' in navigator) {
      navigator.geolocation.getCurrentPosition(
        (pos) => {
          setLat(pos.coords.latitude);
          setLon(pos.coords.longitude);
          syncGpsToServer(pos.coords.latitude, pos.coords.longitude, pos.coords.accuracy, mockGps);
          showToast('Live GPS calibrated.');
        },
        () => {
          setLat(liveBox.lat);
          setLon(liveBox.lon);
          syncGpsToServer(liveBox.lat, liveBox.lon, 5, mockGps);
          showToast('Synced to Sungai Tiram Box.');
        }
      );
    } else {
      syncGpsToServer(lat, lon, 5, mockGps);
      showToast('GPS synced.');
    }
  };

  const toggleSop = async (task: MissionTask, idx: number, done: boolean) => {
    setBusyTask(task.task_id);
    try {
      await api.postRbac({
        action: 'update_task',
        task_id: task.task_id,
        sop_index: idx,
        sop_done: done,
        worker_id: user.id,
        gps_lat: lat,
        gps_lon: lon,
        gps_mock: mockGps,
      });
      onRefresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Could not update step');
    } finally {
      setBusyTask('');
    }
  };

  const updateTaskStatus = async (task: MissionTask, status: string) => {
    setBusyTask(task.task_id);
    try {
      const proofList =
        task.completion_proof_imgs && task.completion_proof_imgs.length > 0
          ? task.completion_proof_imgs
          : task.completion_proof_img
            ? [task.completion_proof_img]
            : [];
      await api.postRbac({
        action: 'update_task',
        task_id: task.task_id,
        status,
        worker_id: user.id,
        root_cause: rootCauseMap[task.task_id] || 'Gas / Effluent',
        parts_used: partUsedMap[task.task_id] || 'None',
        worker_note: noteMap[task.task_id] || '',
        offsite_reason: offsiteReasonMap[task.task_id] || '',
        completion_proof_imgs: proofList,
        gps_lat: lat,
        gps_lon: lon,
        gps_mock: mockGps,
      });
      showToast(status === 'COMPLETED' ? `Task ${task.task_id} completed` : `Task ${task.task_id} started`);
      if (status === 'IN_PROGRESS') {
        setExpandedTasks((m) => ({ ...m, [task.task_id]: true }));
      }
      if (status === 'COMPLETED') {
        setNoteMap((m) => {
          const next = { ...m };
          delete next[task.task_id];
          return next;
        });
        setRootCauseMap((m) => {
          const next = { ...m };
          delete next[task.task_id];
          return next;
        });
        setPartUsedMap((m) => {
          const next = { ...m };
          delete next[task.task_id];
          return next;
        });
      }
      onRefresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Update failed');
    } finally {
      setBusyTask('');
    }
  };

  const triggerWorkerSos = async () => {
    if (sosSending) return;
    setSosSending(true);
    try {
      navigator.vibrate?.([300, 100, 300, 100, 500]);
      await api.postRbac({
        action: 'worker_sos',
        user_id: user.id,
        lat: latRef.current,
        lon: lonRef.current,
        note: 'Field Emergency SOS Panic Trigger',
      });
      onPushBanner?.({
        title: 'SOS Sent to HQ',
        message: 'Your live GPS coordinates and emergency alert were sent to HQ.',
        tone: 'critical',
        tag: 'SOS',
        durationMs: 8000,
      });
      sendOsPhoneNotification(
        'Emergency SOS Sent to HQ',
        `${user.id} SOS transmitted at ${latRef.current.toFixed(4)}, ${lonRef.current.toFixed(4)}.`,
        'worker-sos'
      );
      onRefresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to send SOS');
    } finally {
      setSosSending(false);
      setSosProgress(0);
    }
  };

  const startSosHold = () => {
    if (sosSending || sosTimerRef.current) return;
    sosFiredRef.current = false;
    const startedAt = Date.now();
    setSosProgress(5);
    sosTimerRef.current = window.setInterval(() => {
      const pct = Math.min(100, Math.round(((Date.now() - startedAt) / 2000) * 100));
      setSosProgress(pct);
      if (pct >= 100) {
        if (sosTimerRef.current) {
          window.clearInterval(sosTimerRef.current);
          sosTimerRef.current = null;
        }
        sosFiredRef.current = true;
        void triggerWorkerSos();
      }
    }, 50);
  };

  const cancelSosHold = (fromLeave = false) => {
    const hadProgress = Boolean(sosTimerRef.current);
    if (sosTimerRef.current) {
      window.clearInterval(sosTimerRef.current);
      sosTimerRef.current = null;
    }
    if (!sosFiredRef.current && hadProgress && !fromLeave) {
      onPushBanner?.({
        title: 'Hold SOS for 2 seconds',
        message: 'Press and hold the SOS button for 2 seconds to alert HQ.',
        tone: 'warning',
        tag: 'SOS',
        durationMs: 3000,
      });
    }
    setSosProgress(0);
  };

  const isConnectionDegraded =
    !browserOnline || sensorsData.backend_online === false || rbacData.backend_online === false;

  const attachMissionPhotos = async (taskId: string, files: File[], curCount = 0) => {
    const allowed = files.slice(0, Math.max(1, 5 - curCount));
    if (allowed.length === 0) {
      showToast('Maximum 5 photos per task.');
      return;
    }
    setBusyTask(taskId);
    setUploadingTask((m) => ({ ...m, [taskId]: 'upload' }));
    setTaskUploadError((m) => ({ ...m, [taskId]: '' }));
    try {
      for (const file of allowed) {
        const b64 = await compressImageToBase64(file);
        const res = await api.captureProofPhoto({
          mode: 'upload',
          prefix: 'MISSION_PROOF',
          task_id: taskId,
          image_b64: b64,
          actor_id: user.id,
          actor_role: user.role,
          gps_lat: lat,
          gps_lon: lon,
          gps_mock: mockGps,
        });
        if (!res?.ok) {
          throw new Error(res?.error || 'Photo upload failed');
        }
        // Dual-Sync: mirror proof photo to Supabase private `evidence` Storage bucket
        void mirrorEvidenceProofToSupabase('task', taskId, user.id, file);
      }
      showToast(`Added ${allowed.length} photo(s).`);
      onRefresh();
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Photo upload failed';
      setTaskUploadError((m) => ({ ...m, [taskId]: msg }));
      showToast(msg);
    } finally {
      setBusyTask('');
      setUploadingTask((m) => ({ ...m, [taskId]: '' }));
    }
  };

  const removeMissionPhoto = async (taskId: string, filename: string) => {
    setBusyTask(taskId);
    try {
      await api.postRbac({
        action: 'remove_task_photo',
        task_id: taskId,
        filename,
      });
      showToast('Photo removed.');
      onRefresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Remove failed');
    } finally {
      setBusyTask('');
    }
  };

  const handleRefillToolbox = (partId = 'ALL') => {
    setRefillTarget({
      workerId: user.id,
      workerName: cleanText(user.name),
      partId,
    });
  };

  const handleToggleTool = async (toolId: string, checked: boolean) => {
    try {
      await api.postRbac({
        action: 'toggle_toolbox_tool',
        user_id: user.id,
        tool_id: toolId,
        checked,
      });
      onRefresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Tool check failed');
    }
  };

  const handleRequestRestock = async (item: InventoryItem) => {
    await api.postRbac({
      action: 'notify_out_of_stock',
      part_id: item.part_id,
      part_name: item.name,
      worker_id: user.id,
    });
    showToast(`Restock requested for ${item.part_id}`);
  };

  const handleSubmitLocationReason = async (e: React.FormEvent) => {
    e.preventDefault();
    if (reasonDraft.trim().length < 8) {
      showToast('Please enter a brief explanation (at least 8 characters).');
      return;
    }
    setReasonBusy(true);
    try {
      await api.postRbac({
        action: 'submit_location_reason',
        user_id: user.id,
        context_id: 'BOX_PROXIMITY',
        reason: reasonDraft.trim(),
        lat,
        lon,
      });
      showToast('Location note sent to HQ.');
      setReasonDraft('');
      setReasonModalOpen(false);
      onRefresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Submit failed');
    } finally {
      setReasonBusy(false);
    }
  };

  const filteredRoutine = myRoutine.filter((s) => {
    if (routineFilter === 'PENDING') return !s.done;
    if (routineFilter === 'VERIFIED') return s.done;
    return true;
  });

  const tel = sensorsData.telemetry;
  const liveSensors = sensorsData.sensors;
  const livePureMax = calculatePureMaxRisk({
    debrisCount: Number(tel?.debris_count ?? 0),
    gasPpm: Number(liveSensors?.gas_level ?? 0),
    dustMgM3: Number(liveSensors?.dust_density ?? 0),
    riverColor: String(tel?.river_color || 'NORMAL'),
    temperatureC: Number(liveSensors?.temperature ?? 25),
    cameraTamper: String(tel?.incident_cat || '').toUpperCase().includes('TAMPER') ||
      String(tel?.incident_cat || '').toUpperCase().includes('VANDALISM'),
  });
  const riskScore = Math.max(Math.round(Number(tel?.risk_score ?? 0)), livePureMax.score);
  const statusUpper = String(tel?.status || 'SAFE').toUpperCase();
  const isCritical = riskScore >= 70 || statusUpper.includes('DANGER') || statusUpper.includes('CRITICAL');
  const isElevated = !isCritical && (riskScore >= 40 || statusUpper.includes('WARN') || statusUpper.includes('ELEVATED'));
  const liveSensorAlerts = (
    [
      livePureMax.breakdown.tamper >= 70 && 'Camera Tamper (100% CRITICAL)',
      livePureMax.breakdown.gas >= 40 && `Gas ${Math.round(liveSensors?.gas_level ?? 0)} ppm (${livePureMax.breakdown.gas}%)`,
      livePureMax.breakdown.dust >= 40 && `Dust ${Number(liveSensors?.dust_density ?? 0).toFixed(2)} mg/m³ (${livePureMax.breakdown.dust}%)`,
      livePureMax.breakdown.waterColor >= 40 && `Water ${tel?.river_color || 'ANOMALY'} (${livePureMax.breakdown.waterColor}%)`,
      livePureMax.breakdown.trash >= 40 && `AI Trash ${tel?.debris_count ?? 0} items (${livePureMax.breakdown.trash}%)`,
      livePureMax.breakdown.heat >= 40 && `Heat ${Number(liveSensors?.temperature ?? 25).toFixed(1)}°C (${livePureMax.breakdown.heat}%)`,
    ].filter(Boolean) as string[]
  );
  const needsHazmatAdvice =
    livePureMax.breakdown.gas >= 40 || livePureMax.breakdown.dust >= 40 || livePureMax.breakdown.heat >= 70;

  const displayTemp =
    tempUnit === 'F'
      ? `${((Number(sensorsData.sensors?.temperature || 25) * 9) / 5 + 32).toFixed(1)}°F`
      : `${Number(sensorsData.sensors?.temperature || 25).toFixed(1)}°C`;

  return (
    <div className="relative min-h-[100dvh] text-slate-900 pb-28">
      <div className="sr-glass-backdrop" data-glisse-backdrop="" />

      <WorkerHeader
        userId={user.id}
        pingMs={pingMs}
        isAtBox={isAtBox}
        stationDistM={stationDistM}
        boxLat={liveBox.lat}
        boxLon={liveBox.lon}
        sosSending={sosSending}
        sosProgress={sosProgress}
        onSosPointerDown={startSosHold}
        onSosPointerUp={() => cancelSosHold(false)}
        onSosPointerCancel={() => cancelSosHold(true)}
      />

      <main className="relative z-10 max-w-xl mx-auto px-3 sm:px-4 py-3.5 space-y-3.5">
        {isConnectionDegraded && (
          <div
            role="status"
            data-testid="worker-offline-banner"
            className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-amber-900 text-xs flex items-center justify-between gap-2"
          >
            <div className="flex items-center gap-2">
              <WifiOff className="w-4 h-4 text-amber-600 shrink-0" aria-hidden="true" />
              <span>Weak signal — notes are saved locally.</span>
            </div>
            <button
              type="button"
              onClick={onRefresh}
              className="px-2.5 py-1 rounded-lg bg-white border border-amber-300 text-amber-900 font-semibold shrink-0 cursor-pointer"
            >
              Retry
            </button>
          </div>
        )}

        {mockGps && (
          <div
            role="alert"
            className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 text-xs font-medium flex items-center gap-2"
          >
            <AlertTriangle className="w-4 h-4 text-rose-600 shrink-0" aria-hidden="true" />
            <span>Mock GPS detected — disable mock location to submit checks.</span>
          </div>
        )}

        {(tab === 'missions' || tab === 'workflows') && (
          <>
            <ShiftStatusStrip
              isAtBox={isAtBox}
              stationDistM={stationDistM}
              boxRadiusM={boxRadiusM}
              nextRondaStep={nextRondaStep}
              nextRondaTiming={nextRondaTiming}
              wfDoneCnt={wfDoneCnt}
              wfTotalCnt={myRoutine.length}
              trustScore={myAcct?.score ?? 100}
              meritPoints={myAcct?.merit_points ?? 100}
              onSendReason={() => setReasonModalOpen(true)}
              onOpenRonda={() => setTab('workflows')}
              onOpenAccount={() => setTab('safety')}
            />
            <button
              type="button"
              data-testid="worker-box-lock-btn"
              onClick={() => setBoxLockModalOpen(true)}
              className="w-full min-h-[42px] px-3.5 py-2.5 rounded-xl bg-white/95 border border-slate-200/90 hover:border-teal-500 text-slate-900 shadow-xs flex items-center justify-between gap-2 cursor-pointer transition"
            >
              <span className="flex items-center gap-2 text-xs font-bold">
                <Lock className="w-4 h-4 text-teal-600 shrink-0" />
                Sensor Box Padlock Vault
              </span>
              <span className="mono text-[11px] font-semibold px-2 py-0.5 rounded-md bg-teal-50 text-teal-700 border border-teal-200">
                Reveal PIN
              </span>
            </button>

            {(isCritical || isElevated || liveSensorAlerts.length > 0) && (
              <div
                role="alert"
                data-testid="worker-sensor-warning-banner"
                className={`p-3 rounded-2xl border shadow-xs space-y-1.5 ${
                  isCritical
                    ? 'bg-rose-50 border-rose-300 text-rose-950'
                    : 'bg-amber-50 border-amber-300 text-amber-950'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-1.5 text-xs font-extrabold">
                    <AlertTriangle
                      className={`w-4 h-4 shrink-0 ${isCritical ? 'text-rose-600' : 'text-amber-600'}`}
                      aria-hidden="true"
                    />
                    <span>
                      {isCritical ? 'CRITICAL SENSOR WARNING' : 'ELEVATED SENSOR WARNING'} · {riskScore}%
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={() => setCardsOpen(true)}
                    className={`px-2 py-0.5 rounded-lg text-[10px] font-bold border cursor-pointer ${
                      isCritical
                        ? 'bg-white border-rose-300 text-rose-800'
                        : 'bg-white border-amber-300 text-amber-900'
                    }`}
                  >
                    Live Sensors
                  </button>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {(liveSensorAlerts.length > 0
                    ? liveSensorAlerts
                    : [`Pure MAX Risk ${riskScore}% (${tel?.incident_cat || statusUpper})`]).map((item) => (
                    <span
                      key={item}
                      className={`mono text-[10px] font-bold px-2 py-0.5 rounded-md border ${
                        isCritical
                          ? 'bg-rose-100/90 border-rose-300 text-rose-900'
                          : 'bg-amber-100/90 border-amber-300 text-amber-900'
                      }`}
                    >
                      {item}
                    </span>
                  ))}
                </div>
                <p className="text-[11px] font-medium opacity-90">
                  {needsHazmatAdvice
                    ? 'Safety Advisory: Wear respirator / Level-B PPE before approaching NODE-01.'
                    : 'Field Advisory: Inspect riverbank sector & capture evidence before closing task.'}
                </p>
              </div>
            )}
          </>
        )}

        {/* TAB 1: TODAY / TASKS */}
        {tab === 'missions' && (
          <div className="space-y-3">
            <div className="flex justify-center">
              <SegmentedControl
                aria-label="Task filter"
                size="md"
                value={missionSubTab}
                onValueChange={(v) => setMissionSubTab(v as 'active' | 'completed')}
                items={[
                  { value: 'active', label: `Open (${openTasks.length})` },
                  { value: 'completed', label: `Completed (${completedTasks.length})` },
                ]}
                className="sr-seg-2"
              />
            </div>

            {missionSubTab === 'completed' ? (
              completedTasks.length === 0 ? (
                <div
                  role="status"
                  className="p-8 rounded-2xl bg-white border border-slate-200/90 text-center text-xs text-slate-500"
                >
                  <CheckCircle2 className="w-6 h-6 text-slate-300 mx-auto mb-2" aria-hidden="true" />
                  No completed tasks yet today.
                </div>
              ) : (
                <div className="space-y-2.5">
                  {completedTasks.map((t) => (
                    <WorkerCompletedCard key={t.task_id} task={t} onInspect={setInspectTask} />
                  ))}
                </div>
              )
            ) : openTasks.length === 0 ? (
              <div
                role="status"
                className="p-7 rounded-2xl bg-white border border-slate-200/90 text-center"
              >
                <CheckCircle2 className="w-7 h-7 text-emerald-500 mx-auto mb-2" aria-hidden="true" />
                <div className="text-sm font-bold text-slate-900">All tasks complete</div>
                <p className="text-xs text-slate-500 mt-0.5">No open field tasks right now.</p>
              </div>
            ) : (
              <div className="space-y-2.5">
                {openTasks.map((t) => {
                  const steps = t.sop_steps || [];
                  const doneCnt = steps.filter((s) => s.done).length;
                  const allDone = steps.length > 0 && doneCnt === steps.length;
                  const { proofImgs, cctvImg } = getTaskMedia(t);
                  const isSos = t.task_id.toUpperCase().startsWith('SOS-');
                  const workerNote = noteMap[t.task_id] || '';
                  const noteOk = workerNote.trim().length >= 8;
                  const slaLeftMin = t.sla_due_ts ? Math.ceil((t.sla_due_ts * 1000 - nowMs) / 60000) : null;
                  const targetLat = isSos ? Number(t.lat || liveBox.lat) : liveBox.lat;
                  const targetLon = isSos ? Number(t.lon || liveBox.lon) : liveBox.lon;
                  const targetLabel = isSos ? 'SOS Incident Pin' : 'Sensor Box NODE-01';
                  const dist = calcDistanceMeters(lat, lon, targetLat, targetLon);
                  const isOverdue = slaLeftMin !== null && slaLeftMin <= 0;
                  const needTaskReason = !mockGps && dist > boxRadiusM;
                  const taskReasonVal = offsiteReasonMap[t.task_id] || '';
                  const taskReasonOk = !needTaskReason || taskReasonVal.trim().length >= 8;
                  // Minimized by default unless explicitly expanded
                  const isMinimized = !expandedTasks[t.task_id];
                  const selectedPart = partUsedMap[t.task_id] || 'None';
                  const selectedPartTbQty =
                    selectedPart !== 'None' ? Number(myToolbox?.items?.[selectedPart]?.qty ?? 0) : 0;
                  const pctSteps = steps.length ? Math.round((doneCnt / steps.length) * 100) : 0;

                  const toggleMin = () =>
                    setExpandedTasks((m) => ({ ...m, [t.task_id]: !m[t.task_id] }));

                  const snap = t.telemetry_snapshot;
                  const snapPureMax = snap
                    ? calculatePureMaxRisk({
                        debrisCount: Number(snap.debris_count ?? 0),
                        gasPpm: Number(snap.gas_ppm ?? 0),
                        dustMgM3: Number(snap.dust_mgm3 ?? 0),
                        riverColor: String(snap.water_color || 'NORMAL'),
                        temperatureC: Number(snap.temperature ?? 25),
                      })
                    : null;
                  const taskRiskPct = Math.max(
                    Number(snap?.risk_score ?? 0),
                    snapPureMax?.score ?? 0
                  );
                  const taskIsCrit = taskRiskPct >= 70 || String(t.priority || '').toUpperCase() === 'CRITICAL';
                  const fallbackGalleryImg = sensorsData.gallery?.[0]?.scene_img || '';
                  const effectiveCctvImg = cctvImg || fallbackGalleryImg;
                  const cctvUrl = effectiveCctvImg ? resolveEvidenceUrl(effectiveCctvImg) : '';

                  if (t.status === 'PENDING') {
                    return (
                      <article
                        key={t.task_id}
                        data-testid={`worker-task-card-${t.task_id}`}
                        className="p-3.5 rounded-2xl bg-white border border-slate-200/90 shadow-xs space-y-2.5"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <button
                            type="button"
                            onClick={toggleMin}
                            className="text-left min-w-0 flex-1 cursor-pointer focus-visible:outline-2 focus-visible:outline-teal-600 rounded"
                          >
                            <h3 className="text-sm font-bold text-slate-900 leading-snug">
                              {cleanText(t.title)}
                            </h3>
                            <div className="flex items-center gap-1.5 flex-wrap mt-1 text-[11px] text-slate-600">
                              <span
                                className={`inline-flex items-center gap-1 font-semibold ${
                                  isOverdue ? 'text-rose-700' : 'text-amber-800'
                                }`}
                              >
                                <span
                                  className={`w-1.5 h-1.5 rounded-full ${
                                    isOverdue ? 'bg-rose-500' : 'bg-amber-500'
                                  }`}
                                  aria-hidden="true"
                                />
                                {isOverdue ? 'Overdue' : 'Pending'}
                              </span>
                              <span className="text-slate-300" aria-hidden="true">·</span>
                              <span className="mono">{t.task_id}</span>
                              {slaLeftMin !== null && slaLeftMin > 0 && (
                                <>
                                  <span className="text-slate-300" aria-hidden="true">·</span>
                                  <span className="mono text-amber-800 font-medium">{slaLeftMin}m left</span>
                                </>
                              )}
                              <span className="text-slate-300" aria-hidden="true">·</span>
                              <span className="mono">{dist < 90000 ? `${dist}m` : 'GPS'}</span>
                            </div>
                          </button>

                          <div className="flex items-center gap-1 shrink-0">
                            <a
                              href={`https://www.google.com/maps/dir/?api=1&destination=${targetLat},${targetLon}`}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="p-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-teal-700"
                              aria-label={`Directions to ${targetLabel}`}
                            >
                              <Navigation className="w-3.5 h-3.5" aria-hidden="true" />
                            </a>
                            <button
                              type="button"
                              data-testid={`expand-pending-btn-${t.task_id}`}
                              aria-expanded={!isMinimized}
                              onClick={toggleMin}
                              className="px-2.5 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-800 text-[11px] font-semibold flex items-center gap-1 cursor-pointer"
                            >
                              {isMinimized ? (
                                <>
                                  <ChevronDown className="w-3.5 h-3.5" aria-hidden="true" />
                                  Open
                                </>
                              ) : (
                                <>
                                  <Minimize2 className="w-3 h-3" aria-hidden="true" />
                                  Hide
                                </>
                              )}
                            </button>
                          </div>
                        </div>

                        {/* Always-visible Evidence & Sensor Warning Preview on Open Pending Tasks */}
                        {(cctvUrl || snap) && (
                          <button
                            type="button"
                            data-testid={`task-cctv-evidence-${t.task_id}`}
                            onClick={() => setInspectTask(t)}
                            className={`w-full rounded-xl border p-2 flex items-center gap-2.5 text-left transition cursor-pointer ${
                              taskIsCrit
                                ? 'border-rose-200 bg-rose-50/45 hover:bg-rose-50'
                                : 'border-amber-200 bg-amber-50/45 hover:bg-amber-50'
                            }`}
                          >
                            {cctvUrl && (
                              <img
                                src={cctvUrl}
                                alt="CCTV Problem Evidence"
                                className="w-20 h-14 rounded-lg object-cover bg-slate-950 shrink-0 border border-slate-200"
                              />
                            )}
                            <div className="min-w-0 flex-1 space-y-1">
                              <div className={`text-[11px] font-bold flex items-center gap-1 ${taskIsCrit ? 'text-rose-800' : 'text-amber-900'}`}>
                                <Camera className="w-3 h-3 shrink-0" />
                                <span>CCTV Evidence &amp; Sensor Warning</span>
                              </div>
                              <div className="flex flex-wrap gap-1 mono text-[10px] font-semibold">
                                {taskRiskPct > 0 && (
                                  <span className={`px-1.5 py-0.5 rounded ${taskIsCrit ? 'bg-rose-100 text-rose-800' : 'bg-amber-100 text-amber-900'}`}>
                                    Risk {taskRiskPct}%
                                  </span>
                                )}
                                {snap?.gas_ppm !== undefined && (
                                  <span className={`px-1.5 py-0.5 rounded ${Number(snap.gas_ppm) >= 780 ? 'bg-rose-100 text-rose-800' : 'bg-white text-slate-700 border border-slate-200'}`}>
                                    Gas {snap.gas_ppm} ppm
                                  </span>
                                )}
                                {snap?.debris_count !== undefined && Number(snap.debris_count) > 0 && (
                                  <span className="px-1.5 py-0.5 rounded bg-amber-100 text-amber-900">
                                    Trash {snap.debris_count}
                                  </span>
                                )}
                                {snap?.dust_mgm3 !== undefined && Number(snap.dust_mgm3) >= 0.15 && (
                                  <span className="px-1.5 py-0.5 rounded bg-rose-100 text-rose-800">
                                    Dust {Number(snap.dust_mgm3).toFixed(2)}
                                  </span>
                                )}
                                {snap?.water_color && snap.water_color !== 'NORMAL' && (
                                  <span className="px-1.5 py-0.5 rounded bg-rose-100 text-rose-800">
                                    {snap.water_color}
                                  </span>
                                )}
                              </div>
                            </div>
                            <Eye className={`w-4 h-4 shrink-0 ${taskIsCrit ? 'text-rose-600' : 'text-amber-700'}`} />
                          </button>
                        )}

                        {!isMinimized && t.problem && (
                          <p className="text-xs text-slate-600 leading-relaxed">
                            {cleanText(t.problem)}
                          </p>
                        )}

                        {!isMinimized && (
                          <button
                            type="button"
                            disabled={busyTask === t.task_id}
                            onClick={() => updateTaskStatus(t, 'IN_PROGRESS')}
                            className="w-full py-2.5 rounded-xl bg-teal-600 hover:bg-teal-700 text-white text-xs font-semibold flex items-center justify-center gap-1.5 cursor-pointer transition"
                          >
                            <CheckCircle2 className="w-4 h-4" aria-hidden="true" />
                            Start Task On-Site
                          </button>
                        )}
                      </article>
                    );
                  }

                  return (
                    <article
                      key={t.task_id}
                      data-testid={`worker-task-card-${t.task_id}`}
                      className="p-3.5 rounded-2xl bg-white border border-slate-200/90 shadow-xs space-y-3"
                    >
                      {/* Title-First Card Header with Minimize Toggle */}
                      <div className="flex items-start justify-between gap-2">
                        <button
                          type="button"
                          onClick={toggleMin}
                          className="text-left min-w-0 flex-1 cursor-pointer focus-visible:outline-2 focus-visible:outline-teal-600 rounded"
                        >
                          <h3 className="text-sm font-bold text-slate-900 leading-snug">
                            {cleanText(t.title)}
                          </h3>
                          <div className="flex items-center gap-1.5 flex-wrap mt-1 text-[11px] text-slate-600">
                            <span
                              className={`inline-flex items-center gap-1 font-semibold ${
                                isOverdue ? 'text-rose-700' : 'text-teal-800'
                              }`}
                            >
                              <span
                                className={`w-1.5 h-1.5 rounded-full ${
                                  isOverdue ? 'bg-rose-500' : 'bg-teal-500'
                                }`}
                                aria-hidden="true"
                              />
                              In Progress
                            </span>
                            <span className="text-slate-300" aria-hidden="true">·</span>
                            <span className="mono">{t.task_id}</span>
                            <span className="text-slate-300" aria-hidden="true">·</span>
                            <span className="mono font-semibold text-slate-800">
                              {doneCnt}/{steps.length} checks
                            </span>
                          </div>
                        </button>

                        <div className="flex items-center gap-1 shrink-0">
                          <a
                            href={`https://www.google.com/maps/dir/?api=1&destination=${targetLat},${targetLon}`}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="p-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-teal-700"
                            aria-label={`Directions to ${targetLabel}`}
                          >
                            <Navigation className="w-3.5 h-3.5" aria-hidden="true" />
                          </a>
                          <button
                            type="button"
                            data-testid={`minimize-task-btn-${t.task_id}`}
                            aria-expanded={!isMinimized}
                            onClick={toggleMin}
                            className="px-2.5 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-800 text-[11px] font-semibold flex items-center gap-1 cursor-pointer"
                          >
                            {isMinimized ? (
                              <>
                                <ChevronDown className="w-3.5 h-3.5" aria-hidden="true" />
                                Open
                              </>
                            ) : (
                              <>
                                <Minimize2 className="w-3 h-3" aria-hidden="true" />
                                Hide
                              </>
                            )}
                          </button>
                        </div>
                      </div>

                      {isMinimized ? (
                        <div className="space-y-2">
                          {(cctvUrl || snap) && (
                            <button
                              type="button"
                              data-testid={`task-cctv-evidence-${t.task_id}`}
                              onClick={() => setInspectTask(t)}
                              className={`w-full rounded-xl border p-2 flex items-center gap-2.5 text-left transition cursor-pointer ${
                                taskIsCrit
                                  ? 'border-rose-200 bg-rose-50/45 hover:bg-rose-50'
                                  : 'border-amber-200 bg-amber-50/45 hover:bg-amber-50'
                              }`}
                            >
                              {cctvUrl && (
                                <img
                                  src={cctvUrl}
                                  alt="CCTV Problem Evidence"
                                  className="w-16 h-12 rounded-lg object-cover bg-slate-950 shrink-0 border border-slate-200"
                                />
                              )}
                              <div className="min-w-0 flex-1 space-y-1">
                                <div className={`text-[11px] font-bold flex items-center gap-1 ${taskIsCrit ? 'text-rose-800' : 'text-amber-900'}`}>
                                  <Camera className="w-3 h-3 shrink-0" />
                                  <span>CCTV Evidence · Sensor Warning</span>
                                </div>
                                <div className="flex flex-wrap gap-1 mono text-[10px] font-semibold">
                                  {taskRiskPct > 0 && (
                                    <span className={`px-1.5 py-0.5 rounded ${taskIsCrit ? 'bg-rose-100 text-rose-800' : 'bg-amber-100 text-amber-900'}`}>
                                      Risk {taskRiskPct}%
                                    </span>
                                  )}
                                  {snap?.gas_ppm !== undefined && (
                                    <span className="px-1.5 py-0.5 rounded bg-white text-slate-700 border border-slate-200">
                                      Gas {snap.gas_ppm} ppm
                                    </span>
                                  )}
                                  {snap?.debris_count !== undefined && Number(snap.debris_count) > 0 && (
                                    <span className="px-1.5 py-0.5 rounded bg-amber-100 text-amber-900">
                                      Trash {snap.debris_count}
                                    </span>
                                  )}
                                </div>
                              </div>
                              <Maximize2 className="w-3.5 h-3.5 text-rose-600 shrink-0" />
                            </button>
                          )}
                          <Progress value={pctSteps} max={100} aria-label="Task step progress" />
                          <div className="flex items-center justify-between text-[11px] text-slate-500">
                            <span>
                              {doneCnt}/{steps.length} checks · {proofImgs.length}/5 photos
                            </span>
                            <button
                              type="button"
                              onClick={toggleMin}
                              className="font-semibold text-teal-700 hover:text-teal-800 cursor-pointer"
                            >
                              Resume work →
                            </button>
                          </div>
                        </div>
                      ) : (
                        t.problem && (
                          <p className="text-xs text-slate-600 leading-relaxed">
                            {cleanText(t.problem)}
                          </p>
                        )
                      )}

                      {!isMinimized && (
                        <>
                          {/* CCTV Problem Evidence & Sensor Warning Card (Tap to Inspect Big) */}
                          {(cctvUrl || snap) && (
                            <button
                              type="button"
                              data-testid={`task-cctv-evidence-${t.task_id}`}
                              onClick={() => setInspectTask(t)}
                              className={`w-full rounded-xl border overflow-hidden text-left transition cursor-pointer ${
                                taskIsCrit
                                  ? 'border-rose-200 bg-rose-50/35 hover:border-rose-300'
                                  : 'border-amber-200 bg-amber-50/35 hover:border-amber-300'
                              }`}
                            >
                              <div className={`px-3 py-1.5 border-b flex items-center justify-between text-[11px] ${
                                taskIsCrit
                                  ? 'bg-rose-50 border-rose-200/70'
                                  : 'bg-amber-50 border-amber-200/70'
                              }`}>
                                <span className={`font-bold flex items-center gap-1.5 ${taskIsCrit ? 'text-rose-800' : 'text-amber-900'}`}>
                                  <Camera className="w-3.5 h-3.5" />
                                  CCTV Evidence · Sensor Warning
                                </span>
                                <span className={`font-semibold flex items-center gap-1 ${taskIsCrit ? 'text-rose-700' : 'text-amber-800'}`}>
                                  <Maximize2 className="w-3 h-3" />
                                  Inspect Big
                                </span>
                              </div>
                              <div className="p-2 flex items-center gap-3">
                                {cctvUrl && (
                                  <img
                                    src={cctvUrl}
                                    alt="CCTV Problem Evidence"
                                    className="w-24 h-16 rounded-lg object-cover bg-slate-950 shrink-0"
                                  />
                                )}
                                <div className="min-w-0 flex-1 space-y-1">
                                  <div className="text-xs font-semibold text-slate-900 line-clamp-1">
                                    {cleanText(t.problem || t.title)}
                                  </div>
                                  <div className="mono text-[10px] font-semibold flex flex-wrap gap-1">
                                    {taskRiskPct > 0 && (
                                      <span className={`px-1.5 py-0.5 rounded ${taskIsCrit ? 'bg-rose-100 text-rose-800' : 'bg-amber-100 text-amber-900'}`}>
                                        Pure MAX {taskRiskPct}%
                                      </span>
                                    )}
                                    {snap?.gas_ppm !== undefined && (
                                      <span className="px-1.5 py-0.5 rounded bg-white text-slate-700 border border-slate-200">
                                        Gas {snap.gas_ppm} ppm
                                      </span>
                                    )}
                                    {snap?.dust_mgm3 !== undefined && (
                                      <span className="px-1.5 py-0.5 rounded bg-white text-slate-700 border border-slate-200">
                                        Dust {Number(snap.dust_mgm3).toFixed(2)}
                                      </span>
                                    )}
                                    {snap?.temperature !== undefined && (
                                      <span className="px-1.5 py-0.5 rounded bg-white text-slate-700 border border-slate-200">
                                        Temp {Number(snap.temperature).toFixed(1)}°C
                                      </span>
                                    )}
                                    {snap?.debris_count !== undefined && (
                                      <span className="px-1.5 py-0.5 rounded bg-white text-slate-700 border border-slate-200">
                                        Trash {snap.debris_count}
                                      </span>
                                    )}
                                    {snap?.water_color && snap.water_color !== 'NORMAL' && (
                                      <span className="px-1.5 py-0.5 rounded bg-rose-100 text-rose-800">
                                        Water {snap.water_color}
                                      </span>
                                    )}
                                  </div>
                                </div>
                              </div>
                            </button>
                          )}

                          {/* Compact Sequential Checklist — ZERO 10-second artificial lock */}
                          <div className="space-y-1.5">
                            {steps.map((st, idx) => {
                              const prevDone = idx === 0 || Boolean(steps[idx - 1]?.done);
                              const locked = !st.done && !prevDone;
                              return (
                                <button
                                  key={idx}
                                  type="button"
                                  disabled={locked || busyTask === t.task_id}
                                  onClick={() => toggleSop(t, idx, !st.done)}
                                  className={`w-full text-left px-3 py-2.5 rounded-xl border flex items-center gap-2.5 text-xs transition ${
                                    st.done
                                      ? 'bg-emerald-50/70 border-emerald-200 text-emerald-950'
                                      : locked
                                        ? 'bg-slate-50 border-slate-200 text-slate-400'
                                        : 'bg-white border-slate-300 text-slate-900 cursor-pointer hover:bg-slate-50'
                                  }`}
                                >
                                  <span className="shrink-0">
                                    {st.done ? (
                                      <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                                    ) : locked ? (
                                      <Lock className="w-3.5 h-3.5 text-slate-400" />
                                    ) : (
                                      <span className="w-5 h-5 rounded-full border border-slate-400 text-[10px] mono font-bold flex items-center justify-center text-slate-700">
                                        {idx + 1}
                                      </span>
                                    )}
                                  </span>
                                  <span className="font-medium leading-snug flex-1">{cleanText(st.text)}</span>
                                  {st.done && st.done_at && (
                                    <span className="mono text-[10px] text-emerald-700 shrink-0">{st.done_at}</span>
                                  )}
                                </button>
                              );
                            })}
                          </div>

                          {/* Cause & Part Used */}
                          <div className="grid grid-cols-2 gap-2">
                            <div>
                              <label className="block text-[11px] font-semibold text-slate-600 mb-1">
                                Cause
                              </label>
                              <select
                                value={rootCauseMap[t.task_id] || 'Gas / Effluent'}
                                onChange={(e) =>
                                  setRootCauseMap((m) => ({ ...m, [t.task_id]: e.target.value }))
                                }
                                className="w-full px-2.5 py-2 rounded-lg bg-white border border-slate-300 text-slate-900 text-xs"
                              >
                                <option>Gas / Effluent</option>
                                <option>Debris</option>
                                <option>Sensor Fault</option>
                              </select>
                            </div>
                            <div>
                              <label className="block text-[11px] font-semibold text-slate-600 mb-1">
                                Part Used
                              </label>
                              <select
                                value={selectedPart}
                                onChange={(e) =>
                                  setPartUsedMap((m) => ({ ...m, [t.task_id]: e.target.value }))
                                }
                                className="w-full px-2.5 py-2 rounded-lg bg-white border border-slate-300 text-slate-900 text-xs"
                              >
                                <option value="None">None</option>
                                {inventory.map((inv) => {
                                  const myQ = myToolbox?.items?.[inv.part_id]?.qty ?? 0;
                                  const whQ = Number(inv.warehouse_qty ?? inv.qty ?? 0);
                                  const outOfStock = myQ <= 0 && whQ <= 0;
                                  return (
                                    <option key={inv.part_id} value={inv.part_id} disabled={outOfStock}>
                                      {inv.part_id}{' '}
                                      {outOfStock ? '(Out of Stock)' : `(TB ${myQ} · WH ${whQ})`}
                                    </option>
                                  );
                                })}
                              </select>
                            </div>
                          </div>

                          {selectedPart !== 'None' && (
                            <div className="px-3 py-2 rounded-lg bg-sky-50 border border-sky-200 text-[11px] text-sky-900 font-medium">
                              Smart Stock Sync: Submitting will auto-deduct 1 × <b className="mono">{selectedPart}</b> from{' '}
                              <b>{selectedPartTbQty > 0 ? 'My Toolbox' : 'HQ Warehouse'}</b> &amp; attach your photo proof.
                            </div>
                          )}

                          {needTaskReason && (
                            <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 space-y-1.5">
                              <label className="block text-[11px] font-semibold text-amber-900">
                                Away from {targetLabel} ({dist}m) — Reason required
                              </label>
                              <input
                                type="text"
                                value={taskReasonVal}
                                onChange={(e) =>
                                  setOffsiteReasonMap((m) => ({ ...m, [t.task_id]: e.target.value }))
                                }
                                placeholder={`Why is this work away from ${targetLabel}?`}
                                className="w-full px-3 py-2 rounded-lg bg-white border border-amber-300 text-slate-900 text-xs"
                              />
                            </div>
                          )}

                          <div>
                            <label className="block text-[11px] font-semibold text-slate-600 mb-1">
                              Field Resolution Note
                            </label>
                            <input
                              type="text"
                              value={workerNote}
                              onChange={(e) =>
                                setNoteMap((m) => ({ ...m, [t.task_id]: e.target.value }))
                              }
                              placeholder="Describe what you checked or fixed..."
                              className="w-full px-3 py-2 rounded-lg bg-white border border-slate-300 text-slate-900 text-xs"
                            />
                            <div className="flex flex-wrap gap-1.5 mt-1.5">
                              {['Gas normal', 'Channel clear', 'Sensors clean', 'Box locked'].map((chip) => (
                                <button
                                  key={chip}
                                  type="button"
                                  onClick={() =>
                                    setNoteMap((m) => ({
                                      ...m,
                                      [t.task_id]: m[t.task_id]?.trim() ? `${m[t.task_id].trim()}; ${chip}` : chip,
                                    }))
                                  }
                                  className="px-2 py-1 rounded-md bg-slate-100 hover:bg-slate-200 text-[11px] font-medium text-slate-700 cursor-pointer"
                                >
                                  + {chip}
                                </button>
                              ))}
                            </div>
                          </div>

                          {proofImgs.length > 0 && (
                            <div className="grid grid-cols-3 gap-2">
                              {proofImgs.map((fn, idx) => (
                                <div key={`${fn}-${idx}`} className="relative">
                                  <img
                                    src={`/static/evidence/${fn}`}
                                    alt={`Proof ${idx + 1}`}
                                    onClick={() => setInspectTask(t)}
                                    className="w-full h-20 object-cover rounded-lg border border-slate-200 cursor-zoom-in"
                                  />
                                  <button
                                    type="button"
                                    onClick={() => removeMissionPhoto(t.task_id, fn)}
                                    className="absolute top-1 right-1 w-5 h-5 rounded-full bg-slate-900 text-white text-xs flex items-center justify-center cursor-pointer"
                                    aria-label="Remove photo"
                                  >
                                    ×
                                  </button>
                                </div>
                              ))}
                            </div>
                          )}

                          {taskUploadError[t.task_id] && (
                            <div className="p-2.5 rounded-lg bg-rose-50 border border-rose-200 text-rose-700 text-xs">
                              {taskUploadError[t.task_id]}
                            </div>
                          )}

                          {/* Intelligent Readiness Gate Pills */}
                          <div className="flex items-center gap-1.5 flex-wrap text-[10px] font-semibold">
                            <span
                              className={`px-2 py-0.5 rounded-full border ${
                                allDone
                                  ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                                  : 'bg-slate-50 text-slate-500 border-slate-200'
                              }`}
                            >
                              {allDone ? '✓' : '○'} SOP {doneCnt}/{steps.length}
                            </span>
                            <span
                              className={`px-2 py-0.5 rounded-full border ${
                                proofImgs.length > 0
                                  ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                                  : 'bg-slate-50 text-slate-500 border-slate-200'
                              }`}
                            >
                              {proofImgs.length > 0 ? '✓' : '○'} Photo {proofImgs.length}/5
                            </span>
                            <span
                              className={`px-2 py-0.5 rounded-full border ${
                                noteOk
                                  ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                                  : 'bg-slate-50 text-slate-500 border-slate-200'
                              }`}
                            >
                              {noteOk ? '✓' : '○'} Note
                            </span>
                            <span
                              className={`px-2 py-0.5 rounded-full border ${
                                taskReasonOk
                                  ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                                  : 'bg-amber-50 text-amber-800 border-amber-200'
                              }`}
                            >
                              {!needTaskReason ? '✓ On-Site' : taskReasonOk ? '✓ Reason OK' : '○ Reason'}
                            </span>
                          </div>

                          <div className="grid grid-cols-2 gap-2 pt-0.5">
                            <label
                              className={`flex items-center justify-center gap-1.5 py-2.5 rounded-xl bg-slate-100 hover:bg-slate-200 border border-slate-200 text-slate-900 text-xs font-semibold cursor-pointer ${
                                busyTask === t.task_id || proofImgs.length >= 5 ? 'opacity-50 pointer-events-none' : ''
                              }`}
                            >
                              <Camera className="w-4 h-4 text-teal-600" />
                              {uploadingTask[t.task_id] === 'upload'
                                ? 'Uploading...'
                                : `Photos (${proofImgs.length}/5)`}
                              <input
                                type="file"
                                accept="image/*"
                                multiple
                                capture="environment"
                                className="hidden"
                                disabled={busyTask === t.task_id || proofImgs.length >= 5}
                                onChange={(e) => {
                                  const files = Array.from(e.target.files || []);
                                  e.target.value = '';
                                  if (files.length > 0) {
                                    attachMissionPhotos(t.task_id, files, proofImgs.length);
                                  }
                                }}
                              />
                            </label>

                            <button
                              type="button"
                              disabled={!allDone || proofImgs.length === 0 || !noteOk || !taskReasonOk || busyTask === t.task_id}
                              onClick={() => updateTaskStatus(t, 'COMPLETED')}
                              className="py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 disabled:opacity-40 text-white text-xs font-semibold flex items-center justify-center gap-1.5 cursor-pointer"
                            >
                              <CheckCircle2 className="w-4 h-4" />
                              {!allDone
                                ? `${doneCnt}/${steps.length} Steps`
                                : proofImgs.length === 0
                                  ? 'Add Photo'
                                  : !noteOk
                                    ? 'Add Note'
                                    : !taskReasonOk
                                      ? 'Add Reason'
                                      : 'Submit Report'}
                            </button>
                          </div>
                        </>
                      )}
                    </article>
                  );
                })}
              </div>
            )}

            <WorkerReadingsCard
              open={cardsOpen}
              onToggle={() => setCardsOpen((o) => !o)}
              sensorsData={sensorsData}
              hazeData={hazeData}
              displayTemp={displayTemp}
              riskScore={riskScore}
              isCritical={isCritical}
              isElevated={isElevated}
            />
          </div>
        )}

        {/* TAB 2: DAILY RONDA */}
        {tab === 'workflows' && (
          <div className="space-y-3">
            <div className="flex justify-center">
              <SegmentedControl
                aria-label="Ronda filter"
                size="md"
                value={routineFilter}
                onValueChange={(v) => setRoutineFilter(v as 'ALL' | 'PENDING' | 'VERIFIED')}
                items={[
                  { value: 'ALL', label: `All (${myRoutine.length})` },
                  { value: 'PENDING', label: `Open (${myRoutine.length - wfDoneCnt})` },
                  { value: 'VERIFIED', label: `Done (${wfDoneCnt})` },
                ]}
                className="sr-seg-3"
              />
            </div>

            {filteredRoutine.map((step) => {
              const origIdx = myRoutine.findIndex((s) => s.id === step.id);
              const prevDone = origIdx <= 0 || Boolean(myRoutine[origIdx - 1]?.done);
              const timing = getStepTiming(step);
              const earlyLocked = !step.done && timing.status === 'LOCKED_EARLY';
              const locked = !step.done && (!prevDone || earlyLocked);
              const photoCount = step.proof_imgs?.length ?? (step.proof_img ? 1 : 0);
              const slotTheme = getRondaSlotTheme(step.id, origIdx);

              const accentBorder = step.done
                ? 'border-l-emerald-500'
                : timing.status === 'MISSED_REPORTED'
                  ? 'border-l-rose-500'
                  : slotTheme.leftBarClass;

              return (
                <div
                  key={step.id}
                  onClick={() => {
                    if (step.done) return;
                    if (earlyLocked) {
                      showToast(`${step.id} opens at ${timing.opensAt} (15 min before ${step.time}).`);
                      return;
                    }
                    if (!prevDone) {
                      showToast('Complete the previous checkpoint first.');
                      return;
                    }
                    onOpenRoutineVerify(step, lat, lon);
                  }}
                  className={`p-3.5 rounded-2xl bg-white border border-slate-200 border-l-4 ${accentBorder} shadow-xs flex items-center justify-between gap-3 ${
                    step.done ? '' : 'cursor-pointer hover:bg-slate-50'
                  }`}
                >
                  <div className="flex items-start gap-3 min-w-0">
                    <div
                      className={`w-8 h-8 rounded-xl flex items-center justify-center shrink-0 mt-0.5 ${
                        step.done
                          ? 'bg-emerald-50 text-emerald-600'
                          : timing.status === 'MISSED_REPORTED'
                            ? 'bg-rose-50 text-rose-600'
                            : slotTheme.iconBgClass
                      }`}
                    >
                      {step.done ? (
                        <CheckCircle2 className="w-4 h-4" />
                      ) : locked ? (
                        <Lock className="w-4 h-4" />
                      ) : (
                        <Camera className="w-4 h-4" />
                      )}
                    </div>
                    <div className="min-w-0">
                      <div className="flex items-center gap-1.5 flex-wrap mb-1">
                        <span
                          className={`mono text-[10px] font-bold px-2 py-0.5 rounded-md border inline-flex items-center gap-1 ${slotTheme.pillClass}`}
                        >
                          <span className={`w-1.5 h-1.5 rounded-full ${slotTheme.dotClass}`} />
                          {step.time} · {slotTheme.period}
                        </span>
                        <span className="mono text-[10px] text-slate-400">{step.id}</span>
                      </div>
                      <div className="text-xs font-bold text-slate-900 leading-snug">
                        {step.title}
                      </div>
                      <div className="flex items-center gap-2 flex-wrap mt-1 text-[11px] text-slate-500">
                        {photoCount > 0 && (
                          <span className="inline-flex items-center gap-1 text-emerald-700 font-medium">
                            <Camera className="w-3 h-3" />
                            {photoCount} photo{photoCount > 1 ? 's' : ''}
                          </span>
                        )}
                        {step.done && step.reading_val && <span>· {step.reading_val}</span>}
                      </div>
                    </div>
                  </div>
                  <span
                    className={`mono text-[10px] font-semibold px-2 py-1 rounded-md shrink-0 ${
                      step.done
                        ? 'bg-emerald-50 text-emerald-700'
                        : timing.status === 'MISSED_REPORTED'
                          ? 'bg-rose-600 text-white'
                          : timing.status === 'WARNING'
                            ? 'bg-amber-100 text-amber-900'
                            : timing.status === 'DUE_SOON'
                              ? 'bg-sky-50 text-sky-700'
                              : 'bg-slate-100 text-slate-600'
                    }`}
                  >
                    {timing.label}
                  </span>
                </div>
              );
            })}
          </div>
        )}

        {/* TAB 3: SPLIT IN TWO -> 1) MY TOOLBOX  |  2) HQ WAREHOUSE */}
        {tab === 'stock' && (
          <div className="space-y-3" data-testid="worker-stock-list">
            <div className="flex justify-center">
              <SegmentedControl
                aria-label="Toolbox or HQ Warehouse"
                size="md"
                value={stockViewTab}
                onValueChange={(v) => setStockViewTab(v as 'toolbox' | 'warehouse')}
                items={[
                  { value: 'toolbox', label: 'My Toolbox' },
                  {
                    value: 'warehouse',
                    label: `HQ Warehouse (${inventory.reduce((s, i) => s + Number(i.warehouse_qty ?? i.qty ?? 0), 0)})`,
                  },
                ]}
                className="sr-seg-2"
              />
            </div>

            {stockViewTab === 'toolbox' ? (
              <VisualToolbox
                workerId={user.id}
                workerName={cleanText(user.name)}
                toolbox={myToolbox}
                inventory={inventory}
                busy={false}
                onToggleTool={handleToggleTool}
                onRefillPart={handleRefillToolbox}
                onUseItem={onWithdrawItem}
                onRequestRestock={handleRequestRestock}
                onPreviewItem={setPreviewStockItem}
              />
            ) : (
              <div className="space-y-2.5" data-testid="worker-hq-warehouse-list">
                {inventory.map((item) => {
                  const whQty = Number(item.warehouse_qty ?? item.qty ?? 0);
                  const myQty = Number(myToolbox?.items?.[item.part_id]?.qty ?? 0);
                  const parQty = Number(myToolbox?.items?.[item.part_id]?.par ?? item.van_par_qty ?? 0);
                  const shortfall = Math.max(0, parQty - myQty);
                  const imgSrc = resolveItemImg(item.item_img);
                  const wear = (item.failure_rate || 'STANDARD').toUpperCase();
                  return (
                    <div
                      key={item.part_id}
                      className="rounded-2xl bg-white border border-slate-200 shadow-xs overflow-hidden"
                    >
                      <div className="px-3.5 py-2 bg-slate-50 border-b border-slate-100 flex items-center justify-between gap-2 text-[11px]">
                        <span
                          className={`mono font-semibold inline-flex items-center gap-1 px-2 py-0.5 rounded-md ${
                            whQty > 0
                              ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                              : 'bg-rose-50 text-rose-700 border border-rose-200'
                          }`}
                        >
                          <Warehouse className="w-3 h-3" />
                          HQ Warehouse: {whQty} {item.unit || 'units'}
                        </span>
                        <div className="flex items-center gap-1.5">
                          <span className="mono text-slate-600 font-semibold">
                            My TB {myQty}/{parQty}
                          </span>
                          {wear === 'HIGH' && (
                            <span className="px-1.5 py-0.5 rounded bg-rose-50 text-rose-700 font-semibold border border-rose-200">
                              High Wear
                            </span>
                          )}
                        </div>
                      </div>

                      <div className="p-3.5 flex items-start gap-3">
                        {imgSrc ? (
                          <button
                            type="button"
                            onClick={() => setPreviewStockItem(item)}
                            className="w-14 h-14 rounded-lg border border-slate-200 bg-white overflow-hidden shrink-0 cursor-pointer"
                          >
                            <img src={imgSrc} alt={item.name} className="w-full h-full object-cover" />
                          </button>
                        ) : (
                          <div className="w-14 h-14 rounded-lg bg-slate-100 text-slate-500 flex items-center justify-center shrink-0">
                            <Package className="w-5 h-5" />
                          </div>
                        )}
                        <div className="min-w-0 flex-1">
                          <div className="text-xs font-bold text-slate-900">{cleanText(item.name)}</div>
                          <div className="mono text-[11px] text-slate-500 mt-0.5">
                            {item.part_id} · {item.location || 'HQ Rack'}
                          </div>
                          {item.wear_note && (
                            <div className="text-[11px] text-slate-600 mt-1">{item.wear_note}</div>
                          )}
                          {(item.restock_eta || (item.restock_order_qty ?? 0) > 0) && (
                            <div className="inline-flex items-center gap-1 text-[11px] font-medium text-violet-700 mt-1">
                              <Truck className="w-3 h-3" />
                              Incoming +{item.restock_order_qty ?? 0} · ETA {item.restock_eta || 'TBA'}
                            </div>
                          )}
                        </div>
                      </div>

                      <div className="px-3.5 py-2.5 bg-slate-50/70 border-t border-slate-100 flex items-center gap-2">
                        {shortfall > 0 && whQty > 0 && (
                          <button
                            type="button"
                            onClick={() => handleRefillToolbox(item.part_id)}
                            className="flex-1 py-1.5 px-2.5 rounded-lg bg-white hover:bg-slate-100 border border-slate-300 text-slate-800 text-xs font-semibold cursor-pointer"
                          >
                            Refill +{Math.min(shortfall, whQty)} (Photo)
                          </button>
                        )}
                        {whQty > 0 ? (
                          <button
                            type="button"
                            onClick={() => onWithdrawItem(item)}
                            className="flex-1 py-1.5 px-2.5 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold cursor-pointer"
                          >
                            Use from WH
                          </button>
                        ) : (
                          <button
                            type="button"
                            onClick={() => handleRequestRestock(item)}
                            className="flex-1 py-1.5 px-2.5 rounded-lg bg-rose-600 hover:bg-rose-700 text-white text-xs font-semibold cursor-pointer"
                          >
                            Request HQ Order
                          </button>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        )}

        {/* TAB 4: ACCOUNT, QUICK CAMERA & MERIT */}
        {tab === 'safety' && (
          <div className="space-y-3.5">
            {/* Quick Field Report Photo */}
            <div className="p-4 rounded-2xl bg-white border border-slate-200 shadow-xs space-y-2.5">
              <div className="text-xs font-bold text-slate-900">Quick Field Camera</div>
              <label className="w-full flex items-center justify-center gap-2 py-2.5 rounded-xl bg-slate-900 hover:bg-slate-800 text-white font-semibold text-xs cursor-pointer">
                <Camera className="w-4 h-4" />
                Take &amp; Send Field Photo
                <input
                  type="file"
                  accept="image/*"
                  capture="environment"
                  className="hidden"
                  onChange={async (e) => {
                    const f = e.target.files?.[0];
                    e.target.value = '';
                    if (!f) return;
                    try {
                      const b64 = await compressImageToBase64(f);
                      const res = await api.captureProofPhoto({
                        mode: 'upload',
                        prefix: 'FIELD_REPORT',
                        add_to_gallery: true,
                        trigger: `Field Camera Report (${user.id})`,
                        image_b64: b64,
                        actor_id: user.id,
                        actor_role: user.role,
                        gps_lat: lat,
                        gps_lon: lon,
                        gps_mock: mockGps,
                      });
                      if (!res.ok) throw new Error(res.error || 'Upload failed');
                      showToast('Photo stamped & uploaded to HQ.');
                      onRefresh();
                    } catch (err) {
                      showToast(err instanceof Error ? err.message : 'Capture failed');
                    }
                  }}
                />
              </label>
            </div>

            {/* Merit & Leaderboard */}
            <div
              data-testid="worker-leaderboard-card"
              className="p-4 rounded-2xl bg-white border border-slate-200 shadow-xs space-y-3.5"
            >
              <div className="flex items-center justify-between gap-2">
                <div>
                  <div className="text-[11px] font-medium text-slate-500">Rank &amp; Merit</div>
                  <div className="text-base font-bold text-slate-900 flex items-center gap-1.5 mt-0.5">
                    <Award className="w-4 h-4 text-amber-500" />
                    {myAcct?.rank_title || 'Active Patrol'}
                  </div>
                </div>
                <div className="text-right mono">
                  <div className="text-lg font-bold text-amber-600">
                    {myAcct?.merit_points ?? 100} <span className="text-xs font-normal">pts</span>
                  </div>
                  <div className="text-[11px] text-slate-500">
                    Next rank: {myAcct?.next_rank_pts ?? 250} pts
                  </div>
                </div>
              </div>

              <div className="w-full h-1.5 rounded-full bg-slate-100 overflow-hidden">
                <div
                  className="h-full bg-teal-600 rounded-full transition-all"
                  style={{
                    width: `${Math.min(
                      100,
                      Math.round(((myAcct?.merit_points ?? 100) / Math.max(1, myAcct?.next_rank_pts ?? 250)) * 100)
                    )}%`,
                  }}
                />
              </div>

              <div className="grid grid-cols-3 gap-2 text-center">
                <div className="p-2.5 rounded-xl bg-slate-50 border border-slate-200/80">
                  <div className="text-[11px] text-slate-500">Streak</div>
                  <div className="mono text-sm font-bold text-slate-900 mt-0.5">
                    {myAcct?.streak_days ?? 0}d
                  </div>
                </div>
                <div className="p-2.5 rounded-xl bg-slate-50 border border-slate-200/80">
                  <div className="text-[11px] text-slate-500">HQ Stars</div>
                  <div className="mono text-sm font-bold text-amber-600 mt-0.5">
                    {myAcct?.hq_stars ?? 0}
                  </div>
                </div>
                <div className="p-2.5 rounded-xl bg-slate-50 border border-slate-200/80">
                  <div className="text-[11px] text-slate-500">Trust</div>
                  <div className="mono text-sm font-bold text-emerald-700 mt-0.5">
                    {myAcct?.score ?? 100}%
                  </div>
                </div>
              </div>

              <div className="space-y-1.5 pt-2 border-t border-slate-100">
                <div className="text-xs font-bold text-slate-800 flex items-center gap-1.5 mb-2">
                  <Trophy className="w-3.5 h-3.5 text-amber-500" />
                  Team Standings
                </div>
                {leaderboard.map((row, idx) => (
                  <div
                    key={row.id}
                    className={`px-3 py-2 rounded-xl flex items-center justify-between gap-2 text-xs ${
                      row.id === user.id
                        ? 'bg-teal-50/70 border border-teal-200'
                        : 'bg-slate-50 border border-slate-200/70'
                    }`}
                  >
                    <div className="flex items-center gap-2.5 min-w-0">
                      <span className="mono text-xs font-bold text-slate-500 w-5">#{idx + 1}</span>
                      <div className="min-w-0">
                        <div className="font-semibold text-slate-900 truncate">
                          {row.id} · <span className="font-normal text-slate-500">{row.rankTitle}</span>
                        </div>
                        <div className="text-[11px] text-slate-500">
                          {row.routinePct}% ronda · Trust {row.score}%
                        </div>
                      </div>
                    </div>
                    <span className="mono font-bold text-amber-700 shrink-0">{row.pts} pts</span>
                  </div>
                ))}
              </div>
            </div>

            {/* GPS & Preferences */}
            <div className="p-4 rounded-2xl bg-white border border-slate-200 shadow-xs space-y-3">
              <div className="flex items-center justify-between gap-2">
                <div className="min-w-0">
                  <div className="text-xs font-bold text-slate-900">Live GPS Coordinates</div>
                  <div className="mono text-[11px] text-slate-500 mt-0.5">
                    {lat.toFixed(5)}, {lon.toFixed(5)} ({stationDistM}m from Box)
                  </div>
                </div>
                <button
                  type="button"
                  onClick={calibrateGps}
                  className="px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-xs font-semibold text-slate-800 flex items-center gap-1.5 shrink-0 cursor-pointer"
                >
                  <RefreshCw className="w-3.5 h-3.5" />
                  Sync GPS
                </button>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-2.5">
              <button
                type="button"
                onClick={async () => {
                  const res = await requestPhoneNotificationPermission();
                  setNotifPerm(res);
                  onPushBanner?.({
                    title: res === 'granted' ? 'Phone Alerts Enabled' : 'In-App Alerts Active',
                    message: 'Daily ronda reminders and urgent alerts are active.',
                    tone: res === 'granted' ? 'success' : 'patrol',
                    tag: 'Alerts',
                    durationMs: 4000,
                  });
                  if (res === 'granted') {
                    sendOsPhoneNotification('SmartRiver Alerts Active', 'Daily ronda notifications enabled.', 'test-notif');
                  }
                }}
                className="p-3 rounded-xl bg-white border border-slate-200 text-xs font-semibold text-slate-800 flex items-center justify-center gap-2 cursor-pointer hover:bg-slate-50"
              >
                <BellRing className="w-4 h-4 text-emerald-600" />
                {notifPerm === 'granted' ? 'Alerts Enabled' : 'Enable Alerts'}
              </button>
              <button
                type="button"
                onClick={onTestAlarm}
                className="p-3 rounded-xl bg-white border border-slate-200 text-xs font-semibold text-slate-800 flex items-center justify-center gap-2 cursor-pointer hover:bg-slate-50"
              >
                <BellRing className="w-4 h-4 text-amber-500" />
                Test Siren
              </button>
              <button
                type="button"
                onClick={openInstallPrompt}
                className="p-3 rounded-xl bg-white border border-slate-200 text-xs font-semibold text-slate-800 flex items-center justify-center gap-2 cursor-pointer hover:bg-slate-50"
              >
                <Smartphone className="w-4 h-4 text-teal-600" />
                Install App
              </button>
              <button
                type="button"
                onClick={onOpenTutorial}
                className="p-3 rounded-xl bg-white border border-slate-200 text-xs font-semibold text-slate-800 flex items-center justify-center gap-2 cursor-pointer hover:bg-slate-50"
              >
                <BookOpen className="w-4 h-4 text-sky-600" />
                Guide
              </button>
            </div>

            {isRunningInsideApk() && getAndroidBridge()?.switchServer && (
              <div className="grid grid-cols-2 gap-2">
                <button
                  type="button"
                  onClick={() => getAndroidBridge()?.switchServer?.('vercel')}
                  className="py-2.5 rounded-xl bg-white border border-slate-200 text-slate-800 text-xs font-semibold cursor-pointer"
                >
                  Vercel Cloud
                </button>
                <button
                  type="button"
                  onClick={() => getAndroidBridge()?.switchServer?.('ec2')}
                  className="py-2.5 rounded-xl bg-white border border-slate-200 text-slate-800 text-xs font-semibold cursor-pointer"
                >
                  EC2 Direct
                </button>
              </div>
            )}

            <button
              type="button"
              onClick={onLogout}
              className="w-full py-3 rounded-xl bg-white hover:bg-rose-50 border border-slate-200 hover:border-rose-200 text-rose-600 text-xs font-semibold flex items-center justify-center gap-2 cursor-pointer"
            >
              <LogOut className="w-4 h-4" />
              Sign Out ({user.id})
            </button>
          </div>
        )}
      </main>

      {/* Send Away-from-Box Reason Modal */}
      {reasonModalOpen && (
        <div
          className="fixed inset-0 z-50 bg-slate-900/45 backdrop-blur-xs flex items-end sm:items-center justify-center p-0 sm:p-4"
          onClick={() => setReasonModalOpen(false)}
        >
          <div
            className="w-full sm:max-w-md rounded-t-2xl sm:rounded-2xl bg-white border border-slate-200 text-slate-900 shadow-2xl p-5 pb-[max(1.25rem,env(safe-area-inset-bottom))] space-y-3.5"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-amber-700 bg-amber-50 px-2 py-0.5 rounded-md">
                {stationDistM}m from Sensor Box ({boxRadiusM}m zone)
              </span>
              <button
                type="button"
                onClick={() => setReasonModalOpen(false)}
                className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500 cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <div>
              <h3 className="text-base font-bold text-slate-900">Send Location Note to HQ</h3>
              <p className="text-xs text-slate-500 mt-0.5">
                Explain why you are outside the 100m Sungai Tiram Box 01 area.
              </p>
            </div>
            <form onSubmit={handleSubmitLocationReason} className="space-y-3">
              <input
                type="text"
                value={reasonDraft}
                onChange={(e) => setReasonDraft(e.target.value)}
                placeholder="Enter brief explanation..."
                required
                className="w-full px-3.5 py-2.5 rounded-xl bg-white border border-slate-300 text-slate-900 text-sm"
              />
              <div className="flex flex-wrap gap-1.5">
                {[
                  'At Warehouse refilling toolbox spares',
                  'Flooded riverbank access detour',
                  'Checking upstream intake point',
                ].map((chip) => (
                  <button
                    key={chip}
                    type="button"
                    onClick={() => setReasonDraft(chip)}
                    className="px-2.5 py-1 rounded-lg bg-slate-100 hover:bg-slate-200 text-xs text-slate-700 cursor-pointer"
                  >
                    + {chip}
                  </button>
                ))}
              </div>
              <button
                type="submit"
                disabled={reasonBusy || reasonDraft.trim().length < 8}
                className="w-full py-2.5 rounded-xl bg-slate-900 hover:bg-slate-800 disabled:opacity-45 text-white font-semibold text-sm cursor-pointer"
              >
                {reasonBusy ? 'Sending...' : 'Send to HQ'}
              </button>
            </form>
          </div>
        </div>
      )}

      {/* Item Preview Modal */}
      {previewStockItem && (
        <div
          className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-xs flex items-center justify-center p-4"
          onClick={() => setPreviewStockItem(null)}
        >
          <div
            className="w-full max-w-sm rounded-2xl bg-white border border-slate-200 overflow-hidden shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="bg-slate-50 p-4 flex items-center justify-center max-h-72 overflow-hidden border-b border-slate-100">
              <img
                src={resolveItemImg(previewStockItem.item_img)}
                alt={previewStockItem.name}
                className="max-h-60 w-full object-contain"
              />
            </div>
            <div className="p-4 flex items-start justify-between gap-2">
              <div className="min-w-0">
                <span className="mono text-xs font-semibold text-teal-700">
                  {previewStockItem.part_id}
                </span>
                <h3 className="text-sm font-bold text-slate-900 mt-0.5">
                  {cleanText(previewStockItem.name)}
                </h3>
                <p className="text-xs text-slate-500 mt-0.5">
                  Warehouse: {previewStockItem.warehouse_qty ?? previewStockItem.qty} · Slot:{' '}
                  {previewStockItem.van_slot || previewStockItem.location || 'Depot'}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setPreviewStockItem(null)}
                className="p-1.5 rounded-lg bg-slate-100 text-slate-600 cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Big Completed / CCTV Task Inspector Modal */}
      <DossierDetailModal task={inspectTask} onClose={() => setInspectTask(null)} />

      {/* Geofence-Gated Padlock PIN Prompt & Re-Lock Confirmation */}
      <BoxLockModal
        open={boxLockModalOpen}
        userId={user.id}
        userRole={user.role}
        lat={lat}
        lon={lon}
        boxLat={liveBox.lat}
        boxLon={liveBox.lon}
        gpsMock={mockGps}
        boxRadiusM={boxRadiusM}
        boxLock={rbacData.box_lock}
        contextId={tab === 'workflows' ? 'RONDA_BOX_CHECK' : 'MISSION_BOX_CHECK'}
        onClose={() => setBoxLockModalOpen(false)}
        onRefresh={onRefresh}
        showToast={showToast}
      />

      {/* Photo-Verified Warehouse -> Toolbox Refill Modal */}
      <RefillToolboxModal
        target={refillTarget}
        toolbox={myToolbox}
        inventory={inventory}
        actorId={user.id}
        actorRole={user.role}
        gpsLat={lat}
        gpsLon={lon}
        gpsMock={mockGps}
        onClose={() => setRefillTarget(null)}
        onSuccess={onRefresh}
        showToast={showToast}
      />

      {/* Floating iOS 26 Glisse Liquid Glass 4-Tab Bottom Bar */}
      <div className="fixed bottom-0 inset-x-0 z-30 flex justify-center px-2 pb-[max(0.7rem,env(safe-area-inset-bottom))] pointer-events-none">
        <div className="pointer-events-auto flex justify-center">
          <TabBar
            aria-label="Field Operator Navigation"
            data-testid="worker-nav-bar"
            className="sr-tabbar-4"
            value={tab}
            onValueChange={(v) => setTab(v as WorkerTabId)}
            items={[
              {
                value: 'missions',
                label: openTasks.length > 0 ? `Today (${openTasks.length})` : 'Today',
                icon: <ClipboardCheck className="w-5 h-5" />,
              },
              {
                value: 'workflows',
                label: routineAlertCount > 0 ? `Ronda (${routineAlertCount})` : 'Ronda',
                icon: <Clock className="w-5 h-5" />,
              },
              {
                value: 'stock',
                label: 'Toolbox',
                icon: <Wrench className="w-5 h-5" />,
              },
              {
                value: 'safety',
                label: 'Account',
                icon: <User className="w-5 h-5" />,
              },
            ]}
          />
        </div>
      </div>
    </div>
  );
};
