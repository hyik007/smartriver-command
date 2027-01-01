import React, { useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Eye,
  EyeOff,
  KeyRound,
  Lock,
  Plus,
  Radio,
  RefreshCw,
  Shield,
  Trash2,
  UserPlus,
  Users,
} from 'lucide-react';
import { Switch } from 'glisse';
import { api, cleanText, isAdminRole, maskRtspUrl, resolveItemImg } from '../lib/api';
import { isWeakPadlockPin } from '../lib/boxLock';
import { SUNGAI_TIRAM_BOX } from '../lib/riverMap';
import type {
  BoxLockConfig,
  ComplianceLogItem,
  DeviceNode,
  LoginAuditItem,
  RbacUser,
  SecurityPolicy,
  SensorHealthReport,
  WorkerAccountability,
} from '../types';

interface AdminTabProps {
  devices: Record<string, DeviceNode>;
  devicesHealth?: Record<string, SensorHealthReport>;
  activeDeviceId: string;
  users: Record<string, RbacUser>;
  accountability?: Record<string, WorkerAccountability>;
  securityPolicy?: SecurityPolicy;
  boxLock?: BoxLockConfig;
  complianceLogs?: ComplianceLogItem[];
  loginAuditLogs: LoginAuditItem[];
  securityStats: { ddos_blocked?: number; brute_blocked?: number };
  demoVideoMode?: boolean;
  onOpenPersonnelModal: (user: RbacUser | null) => void;
  onRefresh: () => void;
  showToast: (msg: string) => void;
}

export const AdminTab: React.FC<AdminTabProps> = ({
  devices,
  devicesHealth,
  activeDeviceId,
  users,
  accountability,
  securityPolicy,
  boxLock,
  complianceLogs = [],
  loginAuditLogs,
  securityStats,
  demoVideoMode,
  onOpenPersonnelModal,
  onRefresh,
  showToast,
}) => {
  const [rtspDraft, setRtspDraft] = useState('');
  const [newNodeId, setNewNodeId] = useState('');
  const [newNodeName, setNewNodeName] = useState('');
  const [newNodeRtsp, setNewNodeRtsp] = useState('');
  const [newNodeLat, setNewNodeLat] = useState(String(SUNGAI_TIRAM_BOX.lat));
  const [newNodeLon, setNewNodeLon] = useState(String(SUNGAI_TIRAM_BOX.lon));
  const [busy, setBusy] = useState('');
  const [showCurrentPin, setShowCurrentPin] = useState(false);
  const [newLockPin, setNewLockPin] = useState('');
  const [hiddenDrawerOpen, setHiddenDrawerOpen] = useState(false);
  const [, setSecretTapCount] = useState(0);
  const [localDemoMode, setLocalDemoMode] = useState<boolean>(() => {
    if (typeof demoVideoMode === 'boolean') return demoVideoMode;
    try {
      return sessionStorage.getItem('sr_demo_video_mode') === '1';
    } catch {
      return false;
    }
  });
  const effectiveDemoMode = typeof demoVideoMode === 'boolean' ? demoVideoMode : localDemoMode;

  const handleRevealSecretDrawer = () => {
    setSecretTapCount((c) => {
      const next = c + 1;
      if (next >= 2) {
        setHiddenDrawerOpen((v) => !v);
        return 0;
      }
      return next;
    });
  };

  const handleToggleDemoVideo = async (enabled: boolean) => {
    setBusy('demo_video');
    try {
      const res = await api.postSimpleAdmin({ action: 'toggle_demo_video', enabled });
      const nextState = typeof res?.demo_video_mode === 'boolean' ? res.demo_video_mode : enabled;
      setLocalDemoMode(nextState);
      try {
        sessionStorage.setItem('sr_demo_video_mode', nextState ? '1' : '0');
      } catch {
        // ignore storage errors
      }
      showToast(nextState ? 'Demo sample video feed ON.' : 'Demo sample video feed OFF (live RTSP only).');
      onRefresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Toggle failed');
    } finally {
      setBusy('');
    }
  };

  const nodeList = Object.values(devices || {});
  const userList = Object.values(users || {});

  const handleUnlockSecurity = async () => {
    setBusy('unlock');
    try {
      await api.postRbac({ action: 'clear_security_lockouts_v33' });
      showToast('Sign-in lockout counters cleared.');
      onRefresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Reset failed');
    } finally {
      setBusy('');
    }
  };

  const handleToggleStrictGeofence = async () => {
    setBusy('policy');
    const nextVal = !Boolean(securityPolicy?.strict_geofence);
    try {
      await api.postRbac({
        action: 'set_security_policy',
        strict_geofence: nextVal,
      });
      showToast(
        nextVal
          ? 'Strict geofence lock enabled.'
          : 'Geofence set to reason-allowed mode.'
      );
      onRefresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Policy update failed');
    } finally {
      setBusy('');
    }
  };

  const handleSwitchNode = async (nodeId: string) => {
    try {
      await api.postSimpleAdmin({ action: 'switch_node', node_id: nodeId });
      showToast(`Active station switched to ${nodeId}`);
      onRefresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Switch failed');
    }
  };

  const handleUpdateRtsp = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!rtspDraft.trim()) return;
    setBusy('rtsp');
    try {
      await api.postSimpleAdmin({
        action: 'update_rtsp',
        node_id: activeDeviceId,
        rtsp_url: rtspDraft.trim(),
      });
      showToast(`Updated RTSP stream for ${activeDeviceId}`);
      setRtspDraft('');
      onRefresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Update failed');
    } finally {
      setBusy('');
    }
  };

  const handleAddNode = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newNodeName.trim()) return;
    setBusy('add_node');
    try {
      const res = await api.postSimpleAdmin({
        action: 'add_camera',
        node_id: newNodeId.trim().toUpperCase(),
        name: newNodeName.trim(),
        rtsp_url: newNodeRtsp.trim() || 'rtsp://tailscale-camera.internal:554/stream2',
        lat: Number(newNodeLat) || SUNGAI_TIRAM_BOX.lat,
        lon: Number(newNodeLon) || SUNGAI_TIRAM_BOX.lon,
      });
      showToast(`Added station ${res.node_id || newNodeId}`);
      setNewNodeId('');
      setNewNodeName('');
      setNewNodeRtsp('');
      onRefresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to add station');
    } finally {
      setBusy('');
    }
  };

  const handleDeleteNode = async (nodeId: string) => {
    try {
      await api.postSimpleAdmin({ action: 'delete_camera', node_id: nodeId });
      showToast(`Removed station ${nodeId}`);
      onRefresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Delete failed');
    }
  };

  const handleDeleteUser = async (uid: string) => {
    if (uid === 'HQ-ADMIN-01') return;
    try {
      await api.postRbac({ action: 'delete_user', user_id: uid });
      showToast(`Removed ${uid}`);
      onRefresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Delete failed');
    }
  };

  return (
    <div className="space-y-5">
      {/* 1. Field Verification Rules */}
      <div className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-5 shadow-xs space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-center gap-2.5 flex-wrap">
            <h2 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <Shield className="w-4 h-4 text-teal-600" />
              Security &amp; Patrol Policy
            </h2>
            <span className="mono text-[11px] font-semibold px-2 py-0.5 rounded-md bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
              {securityPolicy?.box_radius_m ?? 100}m Box · {securityPolicy?.patrol_grace_min ?? 15}m Grace · PBKDF2 + Bearer
            </span>
          </div>
          <div className="flex items-center gap-3 flex-wrap">
            <label className="inline-flex items-center gap-2 text-xs font-semibold text-slate-800 dark:text-slate-200 cursor-pointer">
              <span>Strict 100m Geofence</span>
              <Switch
                aria-label="Strict 100m Geofence"
                checked={Boolean(securityPolicy?.strict_geofence)}
                disabled={busy === 'policy'}
                onCheckedChange={() => {
                  void handleToggleStrictGeofence();
                }}
              />
            </label>
            <button
              type="button"
              disabled={busy === 'unlock'}
              onClick={handleUnlockSecurity}
              className="px-3 py-2 rounded-lg bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-200 text-xs font-semibold flex items-center gap-1.5 cursor-pointer"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              Clear Lockouts ({securityStats.brute_blocked ?? 0})
            </button>
          </div>
        </div>

        <div className="rounded-lg bg-slate-50 dark:bg-slate-800/50 border border-slate-200/80 dark:border-slate-700/80 p-3.5">
          <div className="text-xs font-semibold text-slate-700 dark:text-slate-200 mb-2">
            Recent Verification Flags ({complianceLogs.length})
          </div>
          {complianceLogs.length === 0 ? (
            <div className="text-xs text-slate-500 dark:text-slate-400 py-1">
              No verification flags recorded.
            </div>
          ) : (
            <div className="space-y-1.5 max-h-40 overflow-y-auto pr-1">
              {complianceLogs.slice(0, 12).map((c, idx) => (
                <div
                  key={idx}
                  className="text-xs flex items-start justify-between gap-2 py-1.5 border-b border-slate-200/60 dark:border-slate-700/60 last:border-b-0"
                >
                  <div className="min-w-0">
                    <span className="mono text-[10px] font-semibold px-1.5 py-0.5 rounded bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300 mr-2">
                      {c.type}
                    </span>
                    <span className="mono font-semibold text-slate-800 dark:text-slate-200 mr-1.5">
                      {c.user_id}
                    </span>
                    <span className="text-slate-600 dark:text-slate-300">{c.detail}</span>
                  </div>
                  <span className="mono text-[11px] text-slate-500 dark:text-slate-400 shrink-0">
                    {c.time}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* 1b. Physical Sensor Box Padlock Vault (HQ Admin Controls) */}
      <div
        data-testid="hq-padlock-vault"
        className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-5 shadow-xs space-y-4"
      >
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <img
              src={resolveItemImg('/static/items/sku_PART-LOCK.jpg')}
              alt="Box Padlock"
              className="w-11 h-11 rounded-xl object-cover border border-slate-200 dark:border-slate-700 shrink-0 bg-slate-100"
            />
            <div>
              <h2 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
                <Lock className="w-4 h-4 text-teal-600" />
                Box Padlock Security Vault (PART-LOCK)
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Current PIN:{' '}
                <span className="mono font-bold text-slate-900 dark:text-white">
                  {showCurrentPin ? boxLock?.pin || '001' : '• • •'}
                </span>{' '}
                · Last rotated {boxLock?.last_rotated_at || '2026-12-14'}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2 flex-wrap">
            <button
              type="button"
              onClick={() => setShowCurrentPin((v) => !v)}
              className="px-2.5 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-200 text-xs font-semibold flex items-center gap-1.5 cursor-pointer"
            >
              {showCurrentPin ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
              {showCurrentPin ? 'Hide PIN' : 'Show PIN'}
            </button>
            {(boxLock?.weak_pin || isWeakPadlockPin(boxLock?.pin)) && (
              <span className="inline-flex items-center gap-1 px-2 py-1 rounded-md bg-amber-100 text-amber-900 text-[11px] font-semibold">
                <AlertTriangle className="w-3 h-3" />
                Weak PIN (Rotate Physical + App)
              </span>
            )}
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
          <div className="lg:col-span-6 space-y-3">
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                const cleaned = newLockPin.trim();
                if (!/^\d{3,6}$/.test(cleaned)) {
                  showToast('PIN must be 3 to 6 numeric digits.');
                  return;
                }
                setBusy('lock_pin');
                try {
                  await api.postRbac({ action: 'update_box_lock_config', pin: cleaned });
                  showToast(`Padlock PIN rotated to ${cleaned}. Update physical dial to match.`);
                  setNewLockPin('');
                  onRefresh();
                } catch (err) {
                  showToast(err instanceof Error ? err.message : 'PIN update failed');
                } finally {
                  setBusy('');
                }
              }}
              className="flex flex-wrap items-center gap-2"
            >
              <input
                type="text"
                inputMode="numeric"
                maxLength={6}
                data-testid="hq-rotate-pin-input"
                value={newLockPin}
                onChange={(e) => setNewLockPin(e.target.value.replace(/\D/g, ''))}
                placeholder="New 3-6 digit PIN (e.g. 749)"
                className="flex-1 min-w-[160px] px-3 py-2 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-xs mono text-slate-900 dark:text-white"
              />
              <button
                type="submit"
                data-testid="hq-rotate-pin-btn"
                disabled={busy === 'lock_pin'}
                className="px-3.5 py-2 rounded-lg bg-teal-600 hover:bg-teal-700 disabled:opacity-50 text-white text-xs font-semibold cursor-pointer"
              >
                {busy === 'lock_pin' ? 'Saving...' : 'Rotate PIN'}
              </button>
            </form>

            <div className="flex flex-wrap items-center gap-4 text-xs">
              <label className="inline-flex items-center gap-2 font-semibold text-slate-800 dark:text-slate-200 cursor-pointer">
                <span>Require 100m Geofence</span>
                <Switch
                  aria-label="Require 100m Geofence"
                  checked={boxLock?.require_geofence !== false}
                  disabled={busy === 'lock_geo'}
                  onCheckedChange={async () => {
                    setBusy('lock_geo');
                    try {
                      await api.postRbac({
                        action: 'update_box_lock_config',
                        require_geofence: !(boxLock?.require_geofence !== false),
                      });
                      onRefresh();
                    } finally {
                      setBusy('');
                    }
                  }}
                />
              </label>

              <label className="inline-flex items-center gap-2 font-semibold text-slate-800 dark:text-slate-200 cursor-pointer">
                <span>Require HQ Approval (2FA)</span>
                <Switch
                  aria-label="Require HQ Approval"
                  checked={Boolean(boxLock?.require_hq_approval)}
                  disabled={busy === 'lock_2fa'}
                  onCheckedChange={async () => {
                    setBusy('lock_2fa');
                    try {
                      await api.postRbac({
                        action: 'update_box_lock_config',
                        require_hq_approval: !Boolean(boxLock?.require_hq_approval),
                      });
                      onRefresh();
                    } finally {
                      setBusy('');
                    }
                  }}
                />
              </label>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              {userList
                .filter((u) => !isAdminRole(u.role))
                .map((w) => (
                  <button
                    key={w.id}
                    type="button"
                    onClick={async () => {
                      await api.postRbac({
                        action: 'update_box_lock_config',
                        approve_worker_id: w.id,
                      });
                      showToast(`Granted 10-min unlock window to ${w.id}.`);
                      onRefresh();
                    }}
                    className="px-2.5 py-1.5 rounded-lg bg-sky-50 dark:bg-sky-950/60 border border-sky-200 dark:border-sky-800 text-sky-800 dark:text-sky-200 text-xs font-semibold cursor-pointer"
                  >
                    Approve 10m Unlock: {w.id}
                  </button>
                ))}
            </div>
          </div>

          <div className="lg:col-span-6 rounded-lg bg-slate-50 dark:bg-slate-800/50 border border-slate-200/80 dark:border-slate-700/80 p-3.5">
            <div className="text-xs font-semibold text-slate-700 dark:text-slate-200 mb-2">
              Recent Padlock Access Log ({boxLock?.unlock_logs?.length || 0})
            </div>
            {!boxLock?.unlock_logs || boxLock.unlock_logs.length === 0 ? (
              <div className="text-xs text-slate-500 dark:text-slate-400 py-1">
                No padlock unlocks logged yet.
              </div>
            ) : (
              <div className="space-y-1.5 max-h-36 overflow-y-auto pr-1">
                {boxLock.unlock_logs.slice(0, 10).map((lg) => (
                  <div
                    key={lg.id}
                    className="text-xs flex items-center justify-between gap-2 py-1 border-b border-slate-200/60 dark:border-slate-700/60 last:border-b-0"
                  >
                    <div className="min-w-0 truncate">
                      <span className="mono font-bold text-slate-900 dark:text-white mr-1.5">
                        {lg.user_id}
                      </span>
                      <span className="mono text-[11px] text-slate-500 mr-1.5">{lg.dist_m}m</span>
                      <span className="text-slate-600 dark:text-slate-300">{lg.reason}</span>
                    </div>
                    <div className="flex items-center gap-1.5 shrink-0">
                      {lg.relocked ? (
                        <span className="inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded bg-emerald-100 text-emerald-800 text-[10px] font-semibold">
                          <CheckCircle2 className="w-3 h-3" />
                          Re-Locked
                        </span>
                      ) : (
                        <span className="px-1.5 py-0.5 rounded bg-amber-100 text-amber-800 text-[10px] font-semibold">
                          Open
                        </span>
                      )}
                      <span className="mono text-[11px] text-slate-500">{lg.time}</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* 2. Station Nodes & RTSP */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <div className="xl:col-span-7 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-5 shadow-xs space-y-4">
          <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <Radio className="w-4 h-4 text-teal-600" />
            River Sensor Stations ({nodeList.length})
          </h3>
          <div className="space-y-2.5">
            {nodeList.map((n) => {
              const isAct = n.id === activeDeviceId;
              const nodeEspState = devicesHealth?.[n.id]?.esp32?.state || 'OFF';
              return (
                <div
                  key={n.id}
                  className={`p-3.5 rounded-xl border flex flex-col sm:flex-row sm:items-center justify-between gap-3 ${
                    isAct
                      ? 'border-teal-500 bg-teal-50/30 dark:bg-teal-950/20'
                      : 'border-slate-200 dark:border-slate-800 bg-slate-50/60 dark:bg-slate-800/40'
                  }`}
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="mono text-xs font-bold text-slate-900 dark:text-white">{n.id}</span>
                      {isAct && (
                        <span className="px-2 py-0.5 rounded-md text-[10px] font-semibold bg-teal-600 text-white">
                          Active
                        </span>
                      )}
                      <span className="mono px-2 py-0.5 rounded-md text-[10px] font-semibold bg-slate-200/80 dark:bg-slate-800 text-slate-700 dark:text-slate-300">
                        ESP32 {nodeEspState}
                      </span>
                    </div>
                    <div className="text-xs font-semibold text-slate-800 dark:text-slate-100 mt-1">
                      {cleanText(n.name)}
                    </div>
                    <div className="mono text-[11px] text-slate-500 dark:text-slate-400 truncate mt-0.5">
                      {maskRtspUrl(n.rtsp_url)} · {n.lat}, {n.lng ?? n.lon}
                    </div>
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    {!isAct && (
                      <button
                        type="button"
                        onClick={() => handleSwitchNode(n.id)}
                        className="px-3 py-1.5 rounded-lg bg-teal-600 hover:bg-teal-700 text-white text-xs font-semibold cursor-pointer"
                      >
                        Select
                      </button>
                    )}
                    {n.id !== 'NODE-01' && (
                      <button
                        type="button"
                        onClick={() => handleDeleteNode(n.id)}
                        className="p-1.5 rounded-lg text-slate-400 hover:text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/50 cursor-pointer"
                        title="Remove station"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    )}
                  </div>
                </div>
              );
            })}
          </div>

          <form onSubmit={handleUpdateRtsp} className="pt-3 border-t border-slate-200 dark:border-slate-800 flex gap-2">
            <input
              type="text"
              value={rtspDraft}
              onChange={(e) => setRtspDraft(e.target.value)}
              placeholder={`New RTSP URL for ${activeDeviceId}...`}
              className="flex-1 px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-xs mono"
            />
            <button
              type="submit"
              disabled={busy === 'rtsp'}
              className="px-4 py-2 rounded-lg bg-slate-900 dark:bg-teal-600 text-white text-xs font-semibold cursor-pointer"
            >
              Save RTSP
            </button>
          </form>
        </div>

        <div className="xl:col-span-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-5 shadow-xs">
          <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2 mb-3.5">
            <Plus className="w-4 h-4 text-teal-600" />
            Add River Station
          </h3>
          <form onSubmit={handleAddNode} className="space-y-3">
            <div className="grid grid-cols-2 gap-3">
              <input
                type="text"
                value={newNodeId}
                onChange={(e) => setNewNodeId(e.target.value)}
                placeholder="NODE-04"
                className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-xs mono font-semibold"
              />
              <input
                type="text"
                value={newNodeName}
                onChange={(e) => setNewNodeName(e.target.value)}
                placeholder="Station Name"
                required
                className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-xs"
              />
            </div>
            <input
              type="text"
              value={newNodeRtsp}
              onChange={(e) => setNewNodeRtsp(e.target.value)}
              placeholder="rtsp://100.x.x.x:554/stream2"
              className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-xs mono"
            />
            <div className="grid grid-cols-2 gap-3">
              <input
                type="text"
                value={newNodeLat}
                onChange={(e) => setNewNodeLat(e.target.value)}
                placeholder="Latitude"
                className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-xs mono"
              />
              <input
                type="text"
                value={newNodeLon}
                onChange={(e) => setNewNodeLon(e.target.value)}
                placeholder="Longitude"
                className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-xs mono"
              />
            </div>
            <button
              type="submit"
              disabled={busy === 'add_node'}
              className="w-full py-2.5 rounded-lg bg-teal-600 hover:bg-teal-700 text-white text-xs font-semibold cursor-pointer"
            >
              Add Station
            </button>
          </form>
        </div>
      </div>

      {/* 3. Team Directory + Sign-In Log */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <div className="xl:col-span-7 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-5 shadow-xs">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <Users className="w-4 h-4 text-teal-600" />
              Operators &amp; Field Team ({userList.length})
            </h3>
            <button
              type="button"
              onClick={() => onOpenPersonnelModal(null)}
              className="px-3 py-1.5 rounded-lg bg-teal-600 hover:bg-teal-700 text-white text-xs font-semibold flex items-center gap-1.5 cursor-pointer"
            >
              <UserPlus className="w-3.5 h-3.5" />
              Add Operator
            </button>
          </div>
          <div className="space-y-2.5">
            {userList.map((u) => (
              <div
                key={u.id}
                className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/40 border border-slate-200 dark:border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
              >
                <div>
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="mono text-xs font-bold text-slate-900 dark:text-white">{u.id}</span>
                    <span
                      className={`px-2 py-0.5 rounded-md text-[10px] font-semibold ${
                        isAdminRole(u.role)
                          ? 'bg-indigo-50 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300'
                          : 'bg-teal-50 text-teal-700 dark:bg-teal-950 dark:text-teal-300'
                      }`}
                    >
                      {isAdminRole(u.role) ? 'HQ Control' : 'Field Operator'}
                    </span>
                    {!isAdminRole(u.role) && accountability?.[u.id] && (
                      <span className="mono px-2 py-0.5 rounded-md text-[10px] font-semibold bg-slate-200/80 dark:bg-slate-700 text-slate-800 dark:text-slate-100">
                        Trust {accountability[u.id].score}%
                      </span>
                    )}
                  </div>
                  <div className="text-xs font-semibold text-slate-800 dark:text-slate-100 mt-1">
                    {cleanText(u.name)}
                  </div>
                  <div className="mono text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">
                    {cleanText(u.login_device || 'Web')} ·{' '}
                    {Number(u.gps_lat || SUNGAI_TIRAM_BOX.lat).toFixed(5)},{' '}
                    {Number(u.gps_lon || SUNGAI_TIRAM_BOX.lon).toFixed(5)}
                  </div>
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  <button
                    type="button"
                    onClick={() => onOpenPersonnelModal(u)}
                    className="px-3 py-1.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 text-xs font-semibold text-slate-800 dark:text-slate-200 cursor-pointer"
                  >
                    Edit
                  </button>
                  {u.id !== 'HQ-ADMIN-01' && (
                    <button
                      type="button"
                      onClick={() => handleDeleteUser(u.id)}
                      className="p-1.5 rounded-lg text-slate-400 hover:text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/50 cursor-pointer"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="xl:col-span-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-5 shadow-xs">
          <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2 mb-3.5">
            <KeyRound className="w-4 h-4 text-teal-600" />
            Recent Sign-Ins
          </h3>
          <div className="space-y-2 max-h-96 overflow-y-auto pr-1">
            {loginAuditLogs.length === 0 ? (
              <div className="text-xs text-slate-500 dark:text-slate-400 py-4 text-center">
                No sign-in activity recorded.
              </div>
            ) : (
              loginAuditLogs.slice(0, 20).map((log, i) => (
                <div
                  key={i}
                  className="p-2.5 rounded-lg bg-slate-50 dark:bg-slate-800/50 border border-slate-200/70 dark:border-slate-700/70 flex items-center justify-between gap-2 text-xs"
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="mono font-bold text-slate-900 dark:text-white">{log.user_id}</span>
                      <span
                        className={`px-1.5 py-0.5 rounded text-[10px] font-semibold ${
                          log.ok
                            ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300'
                            : 'bg-rose-50 text-rose-700 dark:bg-rose-950 dark:text-rose-300'
                        }`}
                      >
                        {log.ok ? 'Success' : 'Failed'}
                      </span>
                    </div>
                    <div className="text-[11px] text-slate-600 dark:text-slate-400 truncate mt-0.5">
                      {cleanText(log.device || 'Browser')} {log.ip ? `· ${log.ip}` : ''}
                    </div>
                  </div>
                  <span className="mono text-[11px] text-slate-500 dark:text-slate-400 shrink-0">
                    {log.time}
                  </span>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Discreet hidden footer trigger — double-click / tap twice to open hidden Demo Video switch */}
      <div className="pt-2 pb-1 flex flex-col items-center gap-2">
        <button
          type="button"
          data-testid="hq-secret-footer-trigger"
          onClick={handleRevealSecretDrawer}
          className="text-[11px] mono text-slate-400/70 hover:text-slate-500 dark:text-slate-600 dark:hover:text-slate-400 select-none cursor-default transition"
        >
          SmartRiver Command Engine · v2.0 · Build 2026B
        </button>

        {hiddenDrawerOpen && (
          <div
            data-testid="hq-hidden-demo-panel"
            className="w-full max-w-md rounded-xl bg-slate-50 dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 px-4 py-3 flex items-center justify-between gap-3 shadow-xs"
          >
            <div className="min-w-0">
              <div className="text-xs font-bold text-slate-800 dark:text-slate-100">
                Sample River Video Feed
              </div>
              <div className="text-[11px] text-slate-500 dark:text-slate-400">
                {effectiveDemoMode
                  ? 'ON · Running Sungai Skudai sample through live YOLO11n AI'
                  : 'OFF · Hardware 4G RTSP stream only'}
              </div>
            </div>
            <div className="flex items-center gap-2.5 shrink-0">
              <Switch
                aria-label="Sample River Video Feed"
                checked={effectiveDemoMode}
                disabled={busy === 'demo_video'}
                onCheckedChange={(checked) => {
                  void handleToggleDemoVideo(Boolean(checked));
                }}
              />
              <button
                type="button"
                onClick={() => setHiddenDrawerOpen(false)}
                className="text-[11px] font-semibold text-slate-400 hover:text-slate-700 dark:hover:text-slate-200 cursor-pointer"
              >
                Hide
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
