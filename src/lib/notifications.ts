import { getAndroidBridge } from './api';

export type BannerTone = 'info' | 'success' | 'warning' | 'critical' | 'patrol';

export interface PhoneBannerNotice {
  id: string;
  title: string;
  message: string;
  tone: BannerTone;
  tag?: string;
  timeLabel: string;
  actionLabel?: string;
  onAction?: () => void;
}

export async function requestPhoneNotificationPermission(): Promise<
  NotificationPermission | 'unsupported'
> {
  if (typeof window === 'undefined' || !('Notification' in window)) {
    return 'unsupported';
  }
  try {
    if (Notification.permission === 'granted' || Notification.permission === 'denied') {
      return Notification.permission;
    }
    return await Notification.requestPermission();
  } catch {
    return 'unsupported';
  }
}

export function getPhoneNotificationPermission(): NotificationPermission | 'unsupported' {
  if (typeof window === 'undefined' || !('Notification' in window)) {
    return 'unsupported';
  }
  return Notification.permission;
}

export function sendOsPhoneNotification(
  title: string,
  body: string,
  tag = 'smartriver-alert'
): void {
  try {
    getAndroidBridge()?.vibrate?.(450);
    if (typeof navigator !== 'undefined' && 'vibrate' in navigator) {
      navigator.vibrate([160, 70, 160]);
    }
  } catch {
    /* ignore */
  }

  if (typeof window === 'undefined' || !('Notification' in window)) return;
  if (Notification.permission !== 'granted') return;

  const options: NotificationOptions & { renotify?: boolean } = {
    body,
    icon: '/apple-touch-icon.png',
    badge: '/app_icon_192.png',
    tag,
    renotify: true,
  };

  try {
    if ('serviceWorker' in navigator) {
      navigator.serviceWorker.ready
        .then((reg) => {
          reg.showNotification(title, options).catch(() => {
            try {
              new Notification(title, options);
            } catch {
              /* ignore */
            }
          });
        })
        .catch(() => {
          try {
            new Notification(title, options);
          } catch {
            /* ignore */
          }
        });
      return;
    }
    new Notification(title, options);
  } catch {
    /* ignore */
  }
}
