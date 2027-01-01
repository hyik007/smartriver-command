package com.smartriver.command;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.ServiceInfo;
import android.media.RingtoneManager;
import android.net.Uri;
import android.os.Build;
import android.os.IBinder;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class BackgroundService extends Service {

    private static final String CHANNEL_SENTINEL = "smartriver_sentinel";
    private static final String CHANNEL_EMERGENCY = "smartriver_emergency";
    private static final String PREFS_NAME = "smartriver_apk_prefs";
    private static final String KEY_LAST_ALARM_SEQ = "last_alarm_seq";
    private static final String KEY_SERVER_MODE = "server_mode";
    private static final String KEY_AUTH_UID = "auth_uid";

    private static final String RBAC_VERCEL = "https://smartriver-command.vercel.app/api/rbac";
    private static final String RBAC_EC2 = "https://smartriver-command.vercel.app/api/rbac";

    private volatile boolean running = false;
    private Thread workerThread;
    private int consecutiveFailures = 0;

    @Override
    public void onCreate() {
        super.onCreate();
        ensureChannels(this);
        Notification fg = buildSentinelNotification();
        if (Build.VERSION.SDK_INT >= 29) {
            startForeground(1001, fg, ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC);
        } else {
            startForeground(1001, fg);
        }
        startPolling();
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        return START_STICKY;
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }

    @Override
    public void onDestroy() {
        running = false;
        if (workerThread != null) {
            workerThread.interrupt();
        }
        super.onDestroy();
    }

    private Notification buildSentinelNotification() {
        Intent launch = new Intent(this, MainActivity.class);
        launch.setFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        PendingIntent pi = PendingIntent.getActivity(
                this, 0, launch, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);

        Notification.Builder nb = Build.VERSION.SDK_INT >= 26
                ? new Notification.Builder(this, CHANNEL_SENTINEL)
                : new Notification.Builder(this);

        nb.setContentTitle("SmartRiver Sentinel Active")
                .setContentText("Monitoring Sungai Tiram dispatches & alarms")
                .setSmallIcon(R.drawable.ic_notif)
                .setContentIntent(pi)
                .setOngoing(true);
        return nb.build();
    }

    private void startPolling() {
        if (running) return;
        running = true;
        workerThread = new Thread(new Runnable() {
            @Override
            public void run() {
                while (running) {
                    long sleepMs = 12000L;
                    try {
                        boolean ok = pollOnce();
                        consecutiveFailures = ok ? 0 : Math.min(4, consecutiveFailures + 1);
                        sleepMs = consecutiveFailures >= 2 ? 25000L : 12000L;
                        Thread.sleep(sleepMs);
                    } catch (InterruptedException ie) {
                        break;
                    } catch (Exception ignored) {
                        consecutiveFailures = Math.min(4, consecutiveFailures + 1);
                        try {
                            Thread.sleep(consecutiveFailures >= 2 ? 25000L : 12000L);
                        } catch (InterruptedException ie) {
                            break;
                        }
                    }
                }
            }
        }, "SmartRiverSentinel");
        workerThread.setDaemon(true);
        workerThread.start();
    }

    private boolean pollOnce() {
        SharedPreferences sp = getSharedPreferences(PREFS_NAME, MODE_PRIVATE);
        String mode = sp.getString(KEY_SERVER_MODE, "vercel");
        String firstUrl = "ec2".equalsIgnoreCase(mode) ? RBAC_EC2 : RBAC_VERCEL;
        String fallbackUrl = "ec2".equalsIgnoreCase(mode) ? RBAC_VERCEL : RBAC_EC2;

        String body = httpGet(firstUrl);
        if (body == null) {
            body = httpGet(fallbackUrl);
        }
        if (body == null || body.isEmpty()) return false;

        Matcher seqM = Pattern.compile("\"alarm_seq\"\\s*:\\s*(\\d+)").matcher(body);
        if (!seqM.find()) return true;
        long seq = Long.parseLong(seqM.group(1));

        long prev = sp.getLong(KEY_LAST_ALARM_SEQ, 0L);
        if (prev == 0L) {
            sp.edit().putLong(KEY_LAST_ALARM_SEQ, seq).apply();
            return true;
        }
        if (seq > prev) {
            sp.edit().putLong(KEY_LAST_ALARM_SEQ, seq).apply();
            String authUid = sp.getString(KEY_AUTH_UID, "");
            String target = extractFirstField(body, "target", "ALL");
            String ring = extractFirstBool(body, "ring_siren", true);
            boolean forMe = authUid.isEmpty() || "ALL".equalsIgnoreCase(target) || authUid.equalsIgnoreCase(target);
            if (forMe && "true".equalsIgnoreCase(ring)) {
                String title = extractFirstField(body, "title", "SmartRiver Emergency Dispatch");
                String msg = extractFirstField(body, "message", "Immediate intervention required at NODE-01.");
                showEmergencyNotification(getApplicationContext(), title, msg);
            }
        }
        return true;
    }

    private static String extractFirstBool(String json, String key, boolean fallback) {
        int idx = json.indexOf("\"notifications\"");
        String slice = idx >= 0 ? json.substring(idx) : json;
        Matcher m = Pattern.compile("\"" + key + "\"\\s*:\\s*(true|false)").matcher(slice);
        if (m.find()) {
            return m.group(1);
        }
        return fallback ? "true" : "false";
    }

    private static String extractFirstField(String json, String key, String fallback) {
        int idx = json.indexOf("\"notifications\"");
        String slice = idx >= 0 ? json.substring(idx) : json;
        Matcher m = Pattern.compile("\"" + key + "\"\\s*:\\s*\"([^\"]{1,160})\"").matcher(slice);
        if (m.find()) {
            return m.group(1).replace("\\\"", "\"");
        }
        return fallback;
    }

    private String httpGet(String urlStr) {
        HttpURLConnection conn = null;
        try {
            URL url = new URL(urlStr);
            conn = (HttpURLConnection) url.openConnection();
            conn.setConnectTimeout(5000);
            conn.setReadTimeout(6000);
            conn.setRequestMethod("GET");
            int code = conn.getResponseCode();
            if (code >= 200 && code < 300) {
                try (BufferedReader br = new BufferedReader(
                        new InputStreamReader(conn.getInputStream(), StandardCharsets.UTF_8))) {
                    StringBuilder sb = new StringBuilder();
                    String line;
                    while ((line = br.readLine()) != null) {
                        sb.append(line);
                    }
                    return sb.toString();
                }
            }
        } catch (Exception ignored) {
        } finally {
            if (conn != null) conn.disconnect();
        }
        return null;
    }

    public static void ensureChannels(Context ctx) {
        if (Build.VERSION.SDK_INT < 26) return;
        NotificationManager nm = (NotificationManager) ctx.getSystemService(Context.NOTIFICATION_SERVICE);
        if (nm == null) return;

        if (nm.getNotificationChannel(CHANNEL_SENTINEL) == null) {
            NotificationChannel ch1 = new NotificationChannel(
                    CHANNEL_SENTINEL, "SmartRiver Sentinel", NotificationManager.IMPORTANCE_LOW);
            ch1.setDescription("Background connection indicator");
            nm.createNotificationChannel(ch1);
        }
        if (nm.getNotificationChannel(CHANNEL_EMERGENCY) == null) {
            NotificationChannel ch2 = new NotificationChannel(
                    CHANNEL_EMERGENCY, "Emergency Dispatches", NotificationManager.IMPORTANCE_HIGH);
            ch2.setDescription("Critical river sensor and hazmat dispatch alarms");
            ch2.enableVibration(true);
            nm.createNotificationChannel(ch2);
        }
    }

    public static void showEmergencyNotification(Context ctx, String title, String message) {
        ensureChannels(ctx);
        NotificationManager nm = (NotificationManager) ctx.getSystemService(Context.NOTIFICATION_SERVICE);
        if (nm == null) return;

        Intent launch = new Intent(ctx, MainActivity.class);
        launch.setFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        PendingIntent pi = PendingIntent.getActivity(
                ctx, 1, launch, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);

        Notification.Builder nb = Build.VERSION.SDK_INT >= 26
                ? new Notification.Builder(ctx, CHANNEL_EMERGENCY)
                : new Notification.Builder(ctx);

        nb.setContentTitle(title)
                .setContentText(message)
                .setStyle(new Notification.BigTextStyle().bigText(message))
                .setSmallIcon(R.drawable.ic_notif)
                .setContentIntent(pi)
                .setAutoCancel(true);

        if (Build.VERSION.SDK_INT < 26) {
            Uri sound = RingtoneManager.getDefaultUri(RingtoneManager.TYPE_ALARM);
            if (sound != null) nb.setSound(sound);
            nb.setPriority(Notification.PRIORITY_HIGH);
        }

        nm.notify((int) (System.currentTimeMillis() % 100000), nb.build());
    }
}
