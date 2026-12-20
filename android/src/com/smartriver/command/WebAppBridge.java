package com.smartriver.command;

import android.content.ContentValues;
import android.content.Context;
import android.media.Ringtone;
import android.media.RingtoneManager;
import android.net.Uri;
import android.os.Build;
import android.os.Environment;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.provider.MediaStore;
import android.webkit.JavascriptInterface;
import android.widget.Toast;

import java.io.File;
import java.io.FileOutputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;

public class WebAppBridge {

    private final MainActivity activity;
    private volatile Ringtone activeRingtone;

    public WebAppBridge(MainActivity activity) {
        this.activity = activity;
    }

    @JavascriptInterface
    public String getAppVersion() {
        return "44.0";
    }

    @JavascriptInterface
    public boolean isMockGps() {
        return activity.latestMockGps;
    }

    @JavascriptInterface
    public long getGpsAgeSeconds() {
        if (!activity.gpsReady || activity.latestFixElapsedRealtimeMs <= 0L) return 9999L;
        return Math.max(0L, (android.os.SystemClock.elapsedRealtime() - activity.latestFixElapsedRealtimeMs) / 1000L);
    }

    @JavascriptInterface
    public void setAuthenticatedUser(String uid, String role) {
        activity.saveAuthenticatedUser(uid, role);
    }

    @JavascriptInterface
    public String getDeviceModel() {
        String mfg = Build.MANUFACTURER != null ? Build.MANUFACTURER : "";
        String mdl = Build.MODEL != null ? Build.MODEL : "Android";
        return (mfg + " " + mdl).trim();
    }

    @JavascriptInterface
    public boolean isGpsReady() {
        return activity.gpsReady;
    }

    @JavascriptInterface
    public double getLat() {
        return activity.latestLat;
    }

    @JavascriptInterface
    public double getLon() {
        return activity.latestLon;
    }

    @JavascriptInterface
    public float getAccuracy() {
        return activity.latestAcc;
    }

    @JavascriptInterface
    public void vibrate(long ms) {
        try {
            Vibrator vib = (Vibrator) activity.getSystemService(Context.VIBRATOR_SERVICE);
            if (vib == null || !vib.hasVibrator()) return;
            long dur = Math.max(50L, Math.min(ms, 3000L));
            if (Build.VERSION.SDK_INT >= 26) {
                vib.vibrate(VibrationEffect.createOneShot(dur, VibrationEffect.DEFAULT_AMPLITUDE));
            } else {
                vibrateLegacy(vib, dur);
            }
        } catch (Exception ignored) {
        }
    }

    @SuppressWarnings("deprecation")
    private void vibrateLegacy(Vibrator vib, long dur) {
        vib.vibrate(dur);
    }

    @JavascriptInterface
    public void triggerNativeAlarm(String title, String message) {
        vibrate(900L);
        try {
            Uri alarmUri = RingtoneManager.getDefaultUri(RingtoneManager.TYPE_ALARM);
            if (alarmUri == null) {
                alarmUri = RingtoneManager.getDefaultUri(RingtoneManager.TYPE_NOTIFICATION);
            }
            if (alarmUri != null) {
                if (activeRingtone != null && activeRingtone.isPlaying()) {
                    activeRingtone.stop();
                }
                activeRingtone = RingtoneManager.getRingtone(activity.getApplicationContext(), alarmUri);
                if (activeRingtone != null) {
                    activeRingtone.play();
                }
            }
        } catch (Exception ignored) {
        }
        BackgroundService.showEmergencyNotification(
                activity.getApplicationContext(),
                title != null && !title.isEmpty() ? title : "SmartRiver Emergency Alert",
                message != null && !message.isEmpty() ? message : "Immediate sector inspection requested."
        );
    }

    @JavascriptInterface
    public void stopNativeAlarm() {
        try {
            if (activeRingtone != null && activeRingtone.isPlaying()) {
                activeRingtone.stop();
            }
        } catch (Exception ignored) {
        }
        try {
            Vibrator vib = (Vibrator) activity.getSystemService(Context.VIBRATOR_SERVICE);
            if (vib != null) vib.cancel();
        } catch (Exception ignored) {
        }
    }

    @JavascriptInterface
    public boolean saveTextFile(final String filename, String mimeType, String content) {
        String safeName = (filename == null || filename.trim().isEmpty())
                ? "smartriver_export.csv"
                : filename.replaceAll("[^a-zA-Z0-9._-]", "_");
        String safeMime = (mimeType == null || mimeType.isEmpty()) ? "text/csv" : mimeType;
        byte[] data = (content != null ? content : "").getBytes(StandardCharsets.UTF_8);

        try {
            if (Build.VERSION.SDK_INT >= 29) {
                ContentValues cv = new ContentValues();
                cv.put(MediaStore.Downloads.DISPLAY_NAME, safeName);
                cv.put(MediaStore.Downloads.MIME_TYPE, safeMime);
                cv.put(MediaStore.Downloads.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS);
                Uri uri = activity.getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, cv);
                if (uri != null) {
                    try (OutputStream os = activity.getContentResolver().openOutputStream(uri)) {
                        if (os != null) os.write(data);
                    }
                    showToast("Saved to Downloads/" + safeName);
                    return true;
                }
            } else {
                File dir = Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS);
                if (dir != null && (dir.exists() || dir.mkdirs())) {
                    File out = new File(dir, safeName);
                    try (FileOutputStream fos = new FileOutputStream(out)) {
                        fos.write(data);
                    }
                    showToast("Saved to Downloads/" + safeName);
                    return true;
                }
            }
        } catch (Exception ignored) {
        }

        // Fallback to app external files directory
        try {
            File extDir = activity.getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS);
            if (extDir != null && (extDir.exists() || extDir.mkdirs())) {
                File out = new File(extDir, safeName);
                try (FileOutputStream fos = new FileOutputStream(out)) {
                    fos.write(data);
                }
                showToast("Saved to app Downloads/" + safeName);
                return true;
            }
        } catch (Exception ignored) {
        }
        return false;
    }

    @JavascriptInterface
    public String getCurrentServer() {
        return activity.getServerMode();
    }

    @JavascriptInterface
    public void switchServer(String mode) {
        activity.switchServerMode(mode);
    }

    private void showToast(final String msg) {
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                Toast.makeText(activity, msg, Toast.LENGTH_SHORT).show();
            }
        });
    }
}
