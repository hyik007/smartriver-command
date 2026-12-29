import type {
  GalleryItem,
  HazeResponse,
  InventoryItem,
  NormalizedGalleryEntry,
  RbacState,
  SensorsResponse,
} from '../types';

export function cleanText(str: string | undefined | null): string {
  if (typeof str !== 'string') return '';
  return str.replace(/\(/g, ' · ').replace(/\)/g, '').replace(/\s+/g, ' ').trim();
}

export function maskRtspUrl(url: string | undefined | null): string {
  if (!url) return 'Not configured';
  return url.replace(/^(rtsps?:\/\/)([^:@\s]+):([^@\s]+)@/i, '$1•••:•••@');
}

export function isAdminRole(role?: string): boolean {
  const r = String(role || '').toUpperCase();
  return r.includes('ADMIN') || r.includes('COMMANDER') || r.includes('HQ');
}

export interface AndroidAppBridge {
  getAppVersion?: () => string;
  getDeviceModel?: () => string;
  isGpsReady?: () => boolean;
  getLat?: () => number;
  getLon?: () => number;
  getAccuracy?: () => number;
  isMockGps?: () => boolean;
  getGpsAgeSeconds?: () => number;
  setAuthenticatedUser?: (uid: string, role: string) => void;
  vibrate?: (ms: number) => void;
  triggerNativeAlarm?: (title: string, message: string) => void;
  stopNativeAlarm?: () => void;
  saveTextFile?: (filename: string, mimeType: string, content: string) => boolean;
  getCurrentServer?: () => string;
  switchServer?: (mode: 'vercel' | 'ec2') => void;
}

export function getAndroidBridge(): AndroidAppBridge | null {
  if (typeof window === 'undefined') return null;
  const w = window as unknown as { AndroidApp?: AndroidAppBridge };
  return w.AndroidApp || null;
}

export function isRunningInsideApk(): boolean {
  if (typeof window === 'undefined') return false;
  const q = window.location.search || '';
  const ua = navigator.userAgent || '';
  return (
    Boolean(getAndroidBridge()) ||
    q.includes('client=apk') ||
    ua.includes('SmartRiverAPK/') ||
    ua.includes('; wv)') ||
    localStorage.getItem('sr_is_apk_client') === 'yes'
  );
}

export function isRunningInsideIosApp(): boolean {
  if (typeof window === 'undefined') return false;
  const q = window.location.search || '';
  const nav = navigator as Navigator & { standalone?: boolean };
  const isIosStandalone =
    Boolean(nav.standalone) ||
    window.matchMedia?.('(display-mode: standalone)').matches === true;
  const isIosDevice =
    /iPhone|iPad|iPod/i.test(navigator.userAgent || '') ||
    (navigator.platform === 'MacIntel' && (navigator.maxTouchPoints || 0) > 1);
  if (q.includes('client=ios_app') || q.includes('from_app=1')) {
    try {
      localStorage.setItem('sr_is_ios_app', 'yes');
    } catch {
      /* ignore */
    }
    return true;
  }
  return Boolean(
    (isIosDevice && isIosStandalone) ||
      localStorage.getItem('sr_is_ios_app') === 'yes'
  );
}

export function isStandaloneInstalledApp(): boolean {
  if (typeof window === 'undefined') return false;
  const nav = navigator as Navigator & { standalone?: boolean };
  return Boolean(
    isRunningInsideApk() ||
      isRunningInsideIosApp() ||
      nav.standalone === true ||
      window.matchMedia?.('(display-mode: standalone)').matches
  );
}

export function detectMobileOs(): 'ios' | 'android' | 'other' {
  if (typeof navigator === 'undefined') return 'other';
  const ua = navigator.userAgent || '';
  if (/iPhone|iPad|iPod/i.test(ua)) return 'ios';
  if (navigator.platform === 'MacIntel' && (navigator.maxTouchPoints || 0) > 1) {
    return 'ios';
  }
  if (/Android/i.test(ua)) return 'android';
  return 'other';
}

export function getClientPlatformLabel(): string {
  const bridge = getAndroidBridge();
  if (bridge) {
    const ver = bridge.getAppVersion?.() || '44.0';
    const model = bridge.getDeviceModel?.();
    return model ? `SmartRiver APK v${ver} · ${model}` : `SmartRiver Android APK v${ver}`;
  }
  if (isRunningInsideApk()) return 'SmartRiver Android APK';
  if (isRunningInsideIosApp()) return 'SmartRiver iOS App';
  if (typeof navigator === 'undefined') return 'Web Workstation';
  const ua = navigator.userAgent || '';
  if (/Android/i.test(ua)) return 'Android Mobile Web';
  if (/iPhone|iPad|iPod/i.test(ua) || (navigator.platform === 'MacIntel' && (navigator.maxTouchPoints || 0) > 1)) {
    return 'iOS Safari Web';
  }
  if (/Windows/i.test(ua)) return 'Windows Workstation';
  if (/Macintosh/i.test(ua)) return 'macOS Workstation';
  return 'Web Workstation';
}

export function calcDistanceMeters(
  lat1: number,
  lon1: number,
  lat2: number,
  lon2: number
): number {
  if (!lat1 || !lon1 || !lat2 || !lon2) return 999999;
  const R = 6371000;
  const dLat = ((lat2 - lat1) * Math.PI) / 180;
  const dLon = ((lon2 - lon1) * Math.PI) / 180;
  const a =
    Math.sin(dLat / 2) * Math.sin(dLat / 2) +
    Math.cos((lat1 * Math.PI) / 180) *
      Math.cos((lat2 * Math.PI) / 180) *
      Math.sin(dLon / 2) *
      Math.sin(dLon / 2);
  return Math.round(R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a)));
}

export function normalizeGalleryItem(
  item: GalleryItem,
  idx = 0
): NormalizedGalleryEntry {
  const imgFile = item.scene_img || item.crop_img || '';
  const imageUrl = imgFile.startsWith('http') || imgFile.startsWith('/')
    ? imgFile
    : imgFile
      ? `/static/evidence/${imgFile}`
      : '';
  const timeFromFull = item.full_time ? item.full_time.split(' ')[1] || item.full_time : '';
  const timeLabel = item.time_str || timeFromFull || 'Recent';
  const dateLabel =
    item.date_str || (item.full_time ? item.full_time.split(' ')[0] : '');
  const title = cleanText(item.trigger || item.category || 'Telemetry Snapshot');
  return {
    id: String(item.id || `${imgFile}-${idx}`),
    title,
    timeLabel,
    dateLabel,
    imageUrl,
    report: item.report || `Timestamp: ${dateLabel} ${timeLabel}\nSource: ${title}`,
    deviceId: item.device_id || 'NODE-01',
    locationName: item.location_name || 'Sungai Tiram Sector',
    raw: item,
  };
}

export async function compressImageToBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const useObjectUrl = typeof URL !== 'undefined' && typeof URL.createObjectURL === 'function';
    const objectUrl = useObjectUrl ? URL.createObjectURL(file) : '';

    const drawToCanvas = (srcUrl: string, revokeAfter: boolean) => {
      const img = new Image();
      img.onerror = () => {
        if (revokeAfter && objectUrl) URL.revokeObjectURL(objectUrl);
        reject(new Error('Invalid or unreadable image format'));
      };
      img.onload = () => {
        try {
          const maxDim = 960;
          let w = img.naturalWidth || img.width || 640;
          let h = img.naturalHeight || img.height || 480;
          if (w > maxDim || h > maxDim) {
            if (w >= h) {
              h = Math.max(1, Math.round((h * maxDim) / w));
              w = maxDim;
            } else {
              w = Math.max(1, Math.round((w * maxDim) / h));
              h = maxDim;
            }
          }
          const canvas = document.createElement('canvas');
          canvas.width = w;
          canvas.height = h;
          const ctx = canvas.getContext('2d');
          if (!ctx) {
            if (revokeAfter && objectUrl) URL.revokeObjectURL(objectUrl);
            reject(new Error('Canvas context unavailable'));
            return;
          }
          ctx.drawImage(img, 0, 0, w, h);
          const dataUrl = canvas.toDataURL('image/jpeg', 0.78);
          if (revokeAfter && objectUrl) URL.revokeObjectURL(objectUrl);
          resolve(dataUrl);
        } catch (err) {
          if (revokeAfter && objectUrl) URL.revokeObjectURL(objectUrl);
          reject(err instanceof Error ? err : new Error('Failed to compress photo'));
        }
      };
      img.src = srcUrl;
    };

    if (objectUrl) {
      drawToCanvas(objectUrl, true);
      return;
    }

    const reader = new FileReader();
    reader.onerror = () => reject(new Error('Failed to read image file'));
    reader.onload = () => drawToCanvas(String(reader.result), false);
    reader.readAsDataURL(file);
  });
}

export function resolveItemImg(itemImg?: string): string {
  const s = String(itemImg || '').trim();
  if (!s) return '';
  if (s.startsWith('data:') || s.startsWith('/') || s.startsWith('http')) return s;
  return `/static/items/${s}`;
}

export function exportInventoryCsv(items: InventoryItem[]): void {
  const headers = ['Part ID', 'Component Name', 'Category', 'Quantity', 'Min Threshold', 'Unit', 'Locker Location'];
  const rows = items.map((i) => [
    i.part_id,
    i.name,
    i.category,
    String(i.qty),
    String(i.min_qty ?? 2),
    i.unit ?? 'units',
    i.location ?? 'Depot',
  ]);
  const csv = [headers, ...rows]
    .map((r) => r.map((c) => `"${String(c).replace(/"/g, '""')}"`).join(','))
    .join('\n');
  const filename = `smartriver_inventory_${new Date().toISOString().slice(0, 10)}.csv`;
  const bridge = getAndroidBridge();
  if (bridge?.saveTextFile?.(filename, 'text/csv', csv)) {
    return;
  }
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

const AUTH_TOKEN_KEY = 'sr_auth_token';
const AUTH_USER_KEY = 'sr_strict_auth_user';

export function getSessionScope(): string {
  try {
    if (typeof window === 'undefined') return '';
    const s = new URLSearchParams(window.location.search).get('session') || '';
    return s.replace(/[^a-zA-Z0-9_-]/g, '').slice(0, 24);
  } catch {
    return '';
  }
}

function getAuthStorage(): Storage {
  return getSessionScope() ? sessionStorage : localStorage;
}

function scopedKey(base: string): string {
  const scope = getSessionScope();
  return scope ? `${base}_${scope}` : base;
}

export function getAuthToken(): string {
  try {
    return getAuthStorage().getItem(scopedKey(AUTH_TOKEN_KEY)) || '';
  } catch {
    return '';
  }
}

export function setAuthToken(token: string): void {
  try {
    const store = getAuthStorage();
    const key = scopedKey(AUTH_TOKEN_KEY);
    if (token) store.setItem(key, token);
    else store.removeItem(key);
  } catch {
    /* ignore */
  }
}

export function clearAuthToken(): void {
  try {
    getAuthStorage().removeItem(scopedKey(AUTH_TOKEN_KEY));
  } catch {
    /* ignore */
  }
}

export function getStoredAuthUser(): string | null {
  try {
    return getAuthStorage().getItem(scopedKey(AUTH_USER_KEY));
  } catch {
    return null;
  }
}

export function setStoredAuthUser(json: string): void {
  try {
    getAuthStorage().setItem(scopedKey(AUTH_USER_KEY), json);
  } catch {
    /* ignore */
  }
}

export function clearStoredAuthUser(): void {
  try {
    getAuthStorage().removeItem(scopedKey(AUTH_USER_KEY));
  } catch {
    /* ignore */
  }
}

async function fetchJson<T>(url: string, init?: RequestInit): Promise<T> {
  const token = getAuthToken();
  const hdrs = new Headers(init?.headers || undefined);
  if (token && !hdrs.has('Authorization')) {
    hdrs.set('Authorization', `Bearer ${token}`);
  }
  const res = await fetch(url, { cache: 'no-store', ...init, headers: hdrs });
  const text = await res.text();
  let data: unknown;
  try {
    data = JSON.parse(text);
  } catch {
    throw new Error(`Unexpected response (${res.status})`);
  }
  if (!res.ok) {
    if (
      res.status === 401 &&
      token &&
      token === getAuthToken() &&
      !String(init?.body || '').includes('"action":"login"')
    ) {
      clearAuthToken();
      if (typeof window !== 'undefined') {
        window.dispatchEvent(new Event('sr:unauthorized'));
      }
    }
    const errMsg =
      typeof data === 'object' && data && 'error' in data
        ? String((data as { error: unknown }).error)
        : `Request failed (${res.status})`;
    throw new Error(errMsg);
  }
  return data as T;
}

export const api = {
  getSensors: () => fetchJson<SensorsResponse>('/api/sensors'),
  getHaze: () => fetchJson<HazeResponse>('/api/haze'),
  getRbac: () => fetchJson<RbacState>('/api/rbac'),

  postRbac: <T = { ok: boolean; error?: string; [key: string]: unknown }>(
    payload: Record<string, unknown>
  ) =>
    fetchJson<T>('/api/rbac', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  postAction: (action: string, extra?: Record<string, unknown>) =>
    fetchJson<{ status: string }>('/api/action', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action, ...extra }),
    }),

  postSimpleAdmin: <T = { ok: boolean; error?: string; message?: string; node_id?: string; demo_video_mode?: boolean }>(
    payload: Record<string, unknown>
  ) =>
    fetchJson<T>('/api/simple_admin', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  captureProofPhoto: (payload: {
    mode: 'upload' | 'cctv';
    prefix?: string;
    image_b64?: string;
    task_id?: string;
    add_to_gallery?: boolean;
    trigger?: string;
    actor_id?: string;
    actor_role?: string;
    gps_lat?: number;
    gps_lon?: number;
    gps_mock?: boolean;
  }) =>
    fetchJson<{ ok: boolean; filename: string; url: string; proof_hash?: string; distance_m?: number; error?: string }>(
      '/api/capture_proof_photo',
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      }
    ),
};
