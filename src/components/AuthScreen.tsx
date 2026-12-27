import React, { useState } from 'react';
import { AlertCircle, ArrowRight, Columns2, Lock, Smartphone, User, UserPlus, Waves } from 'lucide-react';
import { Button, Checkbox, Glass, Input, SegmentedControl } from 'glisse';
import { api, cleanText, getClientPlatformLabel, getSessionScope, setAuthToken, setStoredAuthUser } from '../lib/api';
import { signInSupabaseOperator } from '../lib/supabaseSync';
import { openInstallPrompt } from './InstallAppPrompt';
import type { RbacUser } from '../types';

interface AuthScreenProps {
  onSuccess: (user: RbacUser) => void;
  backendOnline: boolean;
}

export const AuthScreen: React.FC<AuthScreenProps> = ({ onSuccess, backendOnline }) => {
  const [registerMode, setRegisterMode] = useState(false);
  const [userId, setUserId] = useState(() => {
    const scope = getSessionScope().toLowerCase();
    if (scope === 'hq' || scope === 'admin') return 'HQ-ADMIN-01';
    if (scope === 'worker' || scope === 'android') return 'WORKER-01';
    return '';
  });
  const [fullName, setFullName] = useState('');
  const [password, setPassword] = useState('');
  const [remember, setRemember] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const uid = userId.trim().toUpperCase();
    const pwd = password.trim();
    if (!uid || !pwd) {
      setError('Enter both operator ID and passcode.');
      return;
    }
    setError('');
    setLoading(true);
    try {
      const payload = registerMode
        ? {
            action: 'save_user_v20',
            user_id: uid,
            role: 'FIELD_WORKER',
            name: fullName.trim() || uid,
            password: pwd,
            hazmat_shirt: true,
            status: 'AVAILABLE',
            client_device: getClientPlatformLabel(),
          }
        : {
            action: 'login',
            user_id: uid,
            password: pwd,
            client_device: getClientPlatformLabel(),
          };
      const res = await api.postRbac<{ ok: boolean; user?: RbacUser; token?: string; error?: string }>(payload);
      if (res.ok && res.user) {
        if (res.token) {
          setAuthToken(res.token);
        }
        // Dual-Sync Supabase Auth session (non-blocking if offline)
        void signInSupabaseOperator(res.user.id || uid, pwd);
        if (remember) {
          setStoredAuthUser(JSON.stringify(res.user));
        }
        onSuccess(res.user);
      } else {
        setError(cleanText(res.error || 'Incorrect ID or passcode.'));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to reach station server.');
    } finally {
      setLoading(false);
    }
  };

  const quickVal = ['WORKER-01', 'WORKER-02', 'HQ-ADMIN-01'].includes(userId.trim().toUpperCase())
    ? userId.trim().toUpperCase()
    : null;

  return (
    <div className="relative min-h-[100dvh] text-slate-900 flex flex-col justify-center py-8 px-4 sm:px-6">
      <div className="sr-glass-backdrop" data-glisse-backdrop="" />

      <div className="relative z-10 w-full max-w-md mx-auto">
        <div className="flex items-center justify-between mb-6">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-2xl bg-slate-900 text-white flex items-center justify-center shadow-md">
              <Waves className="w-5 h-5 text-teal-400" />
            </div>
            <div>
              <div className="text-base font-bold text-slate-900 leading-tight">SmartRiver</div>
              <div className="text-xs text-slate-500">Sungai Tiram Operations</div>
            </div>
          </div>
          <Glass
            variant="regular"
            style={{ borderRadius: 999, padding: '5px 12px' }}
            className="inline-flex items-center gap-1.5 text-xs font-semibold"
          >
            <span
              className={`w-1.5 h-1.5 rounded-full ${
                backendOnline ? 'bg-emerald-500' : 'bg-amber-500'
              }`}
            />
            <span className={backendOnline ? 'text-emerald-700' : 'text-amber-800'}>
              {backendOnline ? 'Online' : 'Standby'}
            </span>
          </Glass>
        </div>

        <Glass
          variant="regular"
          style={{ borderRadius: 28, padding: 28 }}
          className="shadow-[0_16px_48px_rgba(15,23,42,0.08)]"
        >
          <div className="flex items-center justify-between gap-2">
            <h1 className="text-lg font-bold text-slate-900">
              {registerMode ? 'Register Operator' : 'Sign In'}
            </h1>
            <span className="mono text-[10px] font-semibold px-2 py-0.5 rounded-full bg-teal-50 text-teal-700 border border-teal-200">
              Supabase · RLS
            </span>
          </div>

          {!registerMode && (
            <div className="mt-4 flex justify-center">
              <SegmentedControl
                aria-label="Quick select operator"
                size="md"
                value={quickVal}
                onValueChange={(v) => setUserId(v)}
                items={[
                  { value: 'WORKER-01', label: 'WORKER-01' },
                  { value: 'WORKER-02', label: 'WORKER-02' },
                  { value: 'HQ-ADMIN-01', label: 'HQ-ADMIN' },
                ]}
                className="sr-seg-3"
              />
            </div>
          )}

          {error && (
            <div className="mt-4 p-3 rounded-2xl bg-rose-50/90 border border-rose-200 flex items-start gap-2 text-xs text-rose-700">
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-4 space-y-3.5">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                Operator ID
              </label>
              <Input
                aria-label="Operator ID"
                size="lg"
                icon={<User className="w-4 h-4 text-slate-500" />}
                value={userId}
                onValueChange={setUserId}
                placeholder="WORKER-01 or HQ-ADMIN-01"
                clearable
                required
                className="w-full mono font-semibold"
              />
            </div>

            {registerMode && (
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                  Unit Name
                </label>
                <Input
                  aria-label="Unit Name"
                  size="lg"
                  value={fullName}
                  onValueChange={setFullName}
                  placeholder="Field Patrol Unit 03"
                  className="w-full"
                />
              </div>
            )}

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                Passcode
              </label>
              <Input
                aria-label="Passcode"
                type="password"
                size="lg"
                icon={<Lock className="w-4 h-4 text-slate-500" />}
                value={password}
                onValueChange={setPassword}
                placeholder="Enter passcode"
                required
                className="w-full"
              />
            </div>

            <div className="flex items-center justify-between pt-1">
              <label className="inline-flex items-center gap-2 text-xs text-slate-700 cursor-pointer">
                <Checkbox checked={remember} onCheckedChange={setRemember} />
                <span>Keep me signed in</span>
              </label>
              <button
                type="button"
                onClick={() => {
                  setRegisterMode(!registerMode);
                  setError('');
                }}
                className="text-xs font-semibold text-teal-700 hover:underline cursor-pointer"
              >
                {registerMode ? 'Back to Sign In' : 'New operator?'}
              </button>
            </div>

            <Button
              type="submit"
              variant="filled"
              size="lg"
              loading={loading}
              icon={registerMode ? <UserPlus className="w-4 h-4" /> : <ArrowRight className="w-4 h-4" />}
              className="w-full justify-center"
            >
              {registerMode ? 'Create Operator Account' : 'Sign In'}
            </Button>
          </form>
        </Glass>

        <div className="mt-5 flex flex-wrap items-center justify-center gap-2">
          <Button
            size="sm"
            icon={<Smartphone className="w-3.5 h-3.5" />}
            onClick={openInstallPrompt}
          >
            Install Mobile App
          </Button>
          {!getSessionScope() && (
            <Button
              size="sm"
              icon={<Columns2 className="w-3.5 h-3.5" />}
              onClick={() => {
                window.location.href = '/demo';
              }}
            >
              1-Click Dual Demo
            </Button>
          )}
        </div>
      </div>
    </div>
  );
};
