package com.smartriver.command;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.Activity;
import android.app.DownloadManager;
import android.content.ClipData;
import android.content.ContentValues;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.location.Location;
import android.location.LocationListener;
import android.location.LocationManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.provider.MediaStore;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.webkit.CookieManager;
import android.webkit.DownloadListener;
import android.webkit.GeolocationPermissions;
import android.webkit.PermissionRequest;
import android.webkit.URLUtil;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.TextView;
import android.widget.Toast;

import java.io.File;
import java.io.FileOutputStream;
import java.util.ArrayList;
import java.util.List;

public class MainActivity extends Activity {

    public static final String URL_VERCEL = "https://smartriver-command.vercel.app/?client=apk_v44";
    public static final String URL_EC2 = "https://smartriver-command.vercel.app/?client=apk_v44";
    private static final String PREFS_NAME = "smartriver_apk_prefs";
    private static final String KEY_SERVER_MODE = "server_mode";
    private static final String KEY_PENDING_CAMERA_FILE = "pending_camera_file";
    private static final String KEY_PENDING_CAMERA_URI = "pending_camera_uri";
    private static final String KEY_AUTH_UID = "auth_uid";
    private static final String KEY_AUTH_ROLE = "auth_role";
    private static final int REQ_PERMISSIONS = 1001;
    private static final int REQ_FILE_CHOOSER = 1002;
    private static final int REQ_CAMERA_CHOOSER = 1003;

    private WebView webView;
    private FrameLayout rootLayout;
    private FrameLayout fullscreenContainer;
    private LinearLayout splashOverlay;
    private LinearLayout errorOverlay;
    private TextView errorSubtext;

    private View customView;
    private WebChromeClient.CustomViewCallback customViewCallback;
    private WebChromeClient myChromeClient;

    private ValueCallback<Uri[]> pendingFileCallback;
    private Uri cameraImageUri;
    private File pendingCameraFile;
    private boolean pendingForceCamera = false;

    private LocationManager locationManager;
    private LocationListener locationListener;
    public volatile double latestLat = 0.0;
    public volatile double latestLon = 0.0;
    public volatile float latestAcc = 0.0f;
    public volatile boolean gpsReady = false;
    public volatile boolean latestMockGps = false;
    public volatile long latestFixElapsedRealtimeMs = 0L;

    private boolean triedAutoFailover = false;
    private long lastBackPressMs = 0L;

    @SuppressLint("SetJavaScriptEnabled")
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        rootLayout = new FrameLayout(this);
        rootLayout.setBackgroundColor(Color.parseColor("#090D16"));

        webView = new WebView(this);
        webView.setBackgroundColor(Color.parseColor("#090D16"));
        configureWebView();
        rootLayout.addView(webView, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));

        fullscreenContainer = new FrameLayout(this);
        fullscreenContainer.setBackgroundColor(Color.BLACK);
        fullscreenContainer.setVisibility(View.GONE);
        rootLayout.addView(fullscreenContainer, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));

        buildSplashOverlay();
        buildErrorOverlay();

        setContentView(rootLayout);

        requestRuntimePermissions();
        initLocationUpdates();
        startSentinelService();
        pruneOldCaptures();
        restorePendingCameraState();

        loadConfiguredUrl();
    }

    @SuppressLint("SetJavaScriptEnabled")
    private void configureWebView() {
        WebSettings ws = webView.getSettings();
        ws.setJavaScriptEnabled(true);
        ws.setDomStorageEnabled(true);
        ws.setDatabaseEnabled(true);
        ws.setGeolocationEnabled(true);
        ws.setAllowFileAccess(true);
        ws.setAllowContentAccess(true);
        ws.setLoadWithOverviewMode(true);
        ws.setUseWideViewPort(true);
        ws.setSupportZoom(false);
        ws.setBuiltInZoomControls(false);
        ws.setDisplayZoomControls(false);
        ws.setTextZoom(100);
        ws.setMediaPlaybackRequiresUserGesture(false);
        ws.setMixedContentMode(WebSettings.MIXED_CONTENT_COMPATIBILITY_MODE);
        ws.setCacheMode(WebSettings.LOAD_DEFAULT);
        ws.setUserAgentString(ws.getUserAgentString() + " SmartRiverAPK/44.0");

        CookieManager cm = CookieManager.getInstance();
        cm.setAcceptCookie(true);
        cm.setAcceptThirdPartyCookies(webView, true);

        webView.addJavascriptInterface(new WebAppBridge(this), "AndroidApp");

        webView.setWebViewClient(new WebViewClient() {
            @Override
            public void onPageFinished(WebView view, String url) {
                super.onPageFinished(view, url);
                if (splashOverlay.getVisibility() == View.VISIBLE) {
                    splashOverlay.animate().alpha(0f).setDuration(260).withEndAction(new Runnable() {
                        @Override
                        public void run() {
                            splashOverlay.setVisibility(View.GONE);
                        }
                    }).start();
                }
            }

            @Override
            public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                super.onReceivedError(view, request, error);
                if (request != null && request.isForMainFrame()) {
                    String failingUrl = request.getUrl() != null ? request.getUrl().toString() : "";
                    if (!triedAutoFailover && failingUrl.contains("vercel.app")) {
                        triedAutoFailover = true;
                        setServerMode("ec2");
                        webView.loadUrl(URL_EC2);
                        return;
                    }
                    showConnectionError(failingUrl);
                }
            }

            @Override
            @SuppressWarnings("deprecation")
            public void onReceivedError(WebView view, int errorCode, String description, String failingUrl) {
                super.onReceivedError(view, errorCode, description, failingUrl);
                if (Build.VERSION.SDK_INT < 23) {
                    if (!triedAutoFailover && failingUrl != null && failingUrl.contains("vercel.app")) {
                        triedAutoFailover = true;
                        setServerMode("ec2");
                        webView.loadUrl(URL_EC2);
                        return;
                    }
                    showConnectionError(failingUrl != null ? failingUrl : "");
                }
            }

            @Override
            public boolean onRenderProcessGone(WebView view, android.webkit.RenderProcessGoneDetail detail) {
                try {
                    if (webView != null) {
                        webView.reload();
                    }
                    return true;
                } catch (Exception ignored) {
                    return false;
                }
            }
        });

        myChromeClient = new WebChromeClient() {
            @Override
            public void onGeolocationPermissionsShowPrompt(String origin, GeolocationPermissions.Callback callback) {
                callback.invoke(origin, true, false);
            }

            @Override
            public void onPermissionRequest(final PermissionRequest request) {
                runOnUiThread(new Runnable() {
                    @Override
                    public void run() {
                        try {
                            request.grant(request.getResources());
                        } catch (Exception ignored) {
                        }
                    }
                });
            }

            @Override
            public void onShowCustomView(View view, CustomViewCallback callback) {
                if (customView != null) {
                    callback.onCustomViewHidden();
                    return;
                }
                customView = view;
                customViewCallback = callback;
                fullscreenContainer.addView(view, new FrameLayout.LayoutParams(
                        ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
                fullscreenContainer.setVisibility(View.VISIBLE);
                webView.setVisibility(View.GONE);
                setImmersiveMode(true);
            }

            @Override
            public void onHideCustomView() {
                if (customView == null) return;
                fullscreenContainer.setVisibility(View.GONE);
                fullscreenContainer.removeView(customView);
                customView = null;
                webView.setVisibility(View.VISIBLE);
                if (customViewCallback != null) {
                    customViewCallback.onCustomViewHidden();
                    customViewCallback = null;
                }
                setImmersiveMode(false);
            }

            @Override
            public boolean onShowFileChooser(WebView webView, ValueCallback<Uri[]> filePathCallback, FileChooserParams fileChooserParams) {
                if (pendingFileCallback != null) {
                    pendingFileCallback.onReceiveValue(null);
                    pendingFileCallback = null;
                }
                pendingFileCallback = filePathCallback;
                pendingForceCamera = fileChooserParams != null && fileChooserParams.isCaptureEnabled();

                if (checkSelfPermission(Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED) {
                    requestPermissions(new String[]{Manifest.permission.CAMERA}, REQ_CAMERA_CHOOSER);
                    return true;
                }
                return launchFileChooserIntent(pendingForceCamera);
            }
        };
        webView.setWebChromeClient(myChromeClient);

        webView.setDownloadListener(new DownloadListener() {
            @Override
            public void onDownloadStart(String url, String userAgent, String contentDisposition, String mimetype, long contentLength) {
                if (url == null || url.startsWith("blob:") || url.startsWith("data:")) {
                    return;
                }
                try {
                    DownloadManager.Request req = new DownloadManager.Request(Uri.parse(url));
                    req.setMimeType(mimetype);
                    String cookies = CookieManager.getInstance().getCookie(url);
                    if (cookies != null) req.addRequestHeader("Cookie", cookies);
                    req.addRequestHeader("User-Agent", userAgent);
                    req.setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED);
                    String filename = URLUtil.guessFileName(url, contentDisposition, mimetype);
                    req.setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, filename);
                    DownloadManager dm = (DownloadManager) getSystemService(DOWNLOAD_SERVICE);
                    if (dm != null) {
                        dm.enqueue(req);
                        Toast.makeText(MainActivity.this, "Downloading " + filename, Toast.LENGTH_SHORT).show();
                    }
                } catch (Exception ex) {
                    Toast.makeText(MainActivity.this, "Download failed: " + ex.getMessage(), Toast.LENGTH_SHORT).show();
                }
            }
        });
    }

    private void buildSplashOverlay() {
        splashOverlay = new LinearLayout(this);
        splashOverlay.setOrientation(LinearLayout.VERTICAL);
        splashOverlay.setGravity(Gravity.CENTER);
        splashOverlay.setBackgroundColor(Color.parseColor("#090D16"));
        int pad = dp(32);
        splashOverlay.setPadding(pad, pad, pad, pad);

        TextView badge = new TextView(this);
        badge.setText("SR");
        badge.setTextColor(Color.WHITE);
        badge.setTextSize(TypedValue.COMPLEX_UNIT_SP, 26);
        badge.setTypeface(Typeface.DEFAULT_BOLD);
        badge.setGravity(Gravity.CENTER);
        GradientDrawable bg = new GradientDrawable(
                GradientDrawable.Orientation.TL_BR,
                new int[]{Color.parseColor("#0D9488"), Color.parseColor("#0F172A")}
        );
        bg.setCornerRadius(dp(20));
        bg.setStroke(dp(1), Color.parseColor("#14B8A6"));
        badge.setBackground(bg);
        LinearLayout.LayoutParams badgeLp = new LinearLayout.LayoutParams(dp(72), dp(72));
        badgeLp.bottomMargin = dp(18);
        splashOverlay.addView(badge, badgeLp);

        TextView title = new TextView(this);
        title.setText("SmartRiver Command");
        title.setTextColor(Color.parseColor("#F8FAFC"));
        title.setTextSize(TypedValue.COMPLEX_UNIT_SP, 21);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        title.setGravity(Gravity.CENTER);
        splashOverlay.addView(title);

        TextView sub = new TextView(this);
        sub.setText("Sungai Tiram Telemetry · v44.0");
        sub.setTextColor(Color.parseColor("#94A3B8"));
        sub.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
        sub.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams subLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        subLp.topMargin = dp(6);
        subLp.bottomMargin = dp(24);
        splashOverlay.addView(sub, subLp);

        ProgressBar pb = new ProgressBar(this);
        pb.setIndeterminate(true);
        splashOverlay.addView(pb);

        rootLayout.addView(splashOverlay, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
    }

    private void buildErrorOverlay() {
        errorOverlay = new LinearLayout(this);
        errorOverlay.setOrientation(LinearLayout.VERTICAL);
        errorOverlay.setGravity(Gravity.CENTER);
        errorOverlay.setBackgroundColor(Color.parseColor("#090D16"));
        errorOverlay.setVisibility(View.GONE);
        int pad = dp(28);
        errorOverlay.setPadding(pad, pad, pad, pad);

        TextView heading = new TextView(this);
        heading.setText("Connection Interrupted");
        heading.setTextColor(Color.WHITE);
        heading.setTextSize(TypedValue.COMPLEX_UNIT_SP, 20);
        heading.setTypeface(Typeface.DEFAULT_BOLD);
        heading.setGravity(Gravity.CENTER);
        errorOverlay.addView(heading);

        errorSubtext = new TextView(this);
        errorSubtext.setText("Unable to reach telemetry server. Choose a server or retry.");
        errorSubtext.setTextColor(Color.parseColor("#94A3B8"));
        errorSubtext.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
        errorSubtext.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams subLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        subLp.topMargin = dp(10);
        subLp.bottomMargin = dp(22);
        errorOverlay.addView(errorSubtext, subLp);

        Button retryBtn = makeActionButton("Retry Current Server", "#0D9488");
        retryBtn.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                errorOverlay.setVisibility(View.GONE);
                splashOverlay.setAlpha(1f);
                splashOverlay.setVisibility(View.VISIBLE);
                loadConfiguredUrl();
            }
        });
        errorOverlay.addView(retryBtn);

        Button vercelBtn = makeActionButton("Use Vercel Cloud (HTTPS)", "#1E293B");
        vercelBtn.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                switchServerMode("vercel");
            }
        });
        errorOverlay.addView(vercelBtn);

        Button ec2Btn = makeActionButton("Reconnect Protected Gateway (HTTPS)", "#1E293B");
        ec2Btn.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                switchServerMode("ec2");
            }
        });
        errorOverlay.addView(ec2Btn);

        rootLayout.addView(errorOverlay, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
    }

    private Button makeActionButton(String text, String hexColor) {
        Button btn = new Button(this);
        btn.setText(text);
        btn.setAllCaps(false);
        btn.setTextColor(Color.WHITE);
        btn.setTypeface(Typeface.DEFAULT_BOLD);
        GradientDrawable gd = new GradientDrawable();
        gd.setColor(Color.parseColor(hexColor));
        gd.setCornerRadius(dp(14));
        btn.setBackground(gd);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(48));
        lp.bottomMargin = dp(12);
        btn.setLayoutParams(lp);
        return btn;
    }

    private void showConnectionError(String url) {
        splashOverlay.setVisibility(View.GONE);
        errorSubtext.setText("Failed to load:\n" + url + "\n\nCheck mobile data/Wi-Fi or switch endpoint.");
        errorOverlay.setVisibility(View.VISIBLE);
    }

    public String getServerMode() {
        SharedPreferences sp = getSharedPreferences(PREFS_NAME, MODE_PRIVATE);
        return sp.getString(KEY_SERVER_MODE, "vercel");
    }

    private void setServerMode(String mode) {
        getSharedPreferences(PREFS_NAME, MODE_PRIVATE)
                .edit()
                .putString(KEY_SERVER_MODE, mode)
                .apply();
    }

    public void switchServerMode(final String mode) {
        final String normalized = "ec2".equalsIgnoreCase(mode) ? "ec2" : "vercel";
        setServerMode(normalized);
        runOnUiThread(new Runnable() {
            @Override
            public void run() {
                errorOverlay.setVisibility(View.GONE);
                splashOverlay.setAlpha(1f);
                splashOverlay.setVisibility(View.VISIBLE);
                triedAutoFailover = true;
                webView.loadUrl("ec2".equals(normalized) ? URL_EC2 : URL_VERCEL);
            }
        });
    }

    private void loadConfiguredUrl() {
        String mode = getServerMode();
        webView.loadUrl("ec2".equals(mode) ? URL_EC2 : URL_VERCEL);
    }

    private void requestRuntimePermissions() {
        List<String> needed = new ArrayList<>();
        String[] perms = new String[]{
                Manifest.permission.CAMERA,
                Manifest.permission.ACCESS_FINE_LOCATION,
                Manifest.permission.ACCESS_COARSE_LOCATION
        };
        for (String p : perms) {
            if (checkSelfPermission(p) != PackageManager.PERMISSION_GRANTED) {
                needed.add(p);
            }
        }
        if (Build.VERSION.SDK_INT >= 33) {
            if (checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
                needed.add(Manifest.permission.POST_NOTIFICATIONS);
            }
        }
        if (Build.VERSION.SDK_INT <= 28) {
            if (checkSelfPermission(Manifest.permission.WRITE_EXTERNAL_STORAGE) != PackageManager.PERMISSION_GRANTED) {
                needed.add(Manifest.permission.WRITE_EXTERNAL_STORAGE);
            }
        }
        if (!needed.isEmpty()) {
            requestPermissions(needed.toArray(new String[0]), REQ_PERMISSIONS);
        }
    }

    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode == REQ_PERMISSIONS) {
            initLocationUpdates();
        } else if (requestCode == REQ_CAMERA_CHOOSER) {
            launchFileChooserIntent(pendingForceCamera);
        }
    }

    public void saveAuthenticatedUser(String uid, String role) {
        getSharedPreferences(PREFS_NAME, MODE_PRIVATE)
                .edit()
                .putString(KEY_AUTH_UID, uid != null ? uid.trim().toUpperCase() : "")
                .putString(KEY_AUTH_ROLE, role != null ? role.trim().toUpperCase() : "")
                .apply();
    }

    private void pruneOldCaptures() {
        try {
            File capDir = new File(getCacheDir(), "captures");
            if (!capDir.exists() || !capDir.isDirectory()) return;
            File[] files = capDir.listFiles();
            if (files == null) return;
            long cutoff = System.currentTimeMillis() - 86400000L;
            for (File f : files) {
                if (f.isFile() && f.lastModified() < cutoff) {
                    f.delete();
                }
            }
        } catch (Exception ignored) {
        }
    }

    private void restorePendingCameraState() {
        try {
            SharedPreferences sp = getSharedPreferences(PREFS_NAME, MODE_PRIVATE);
            String path = sp.getString(KEY_PENDING_CAMERA_FILE, "");
            String uriStr = sp.getString(KEY_PENDING_CAMERA_URI, "");
            if (path != null && !path.isEmpty()) {
                pendingCameraFile = new File(path);
            }
            if (uriStr != null && !uriStr.isEmpty()) {
                cameraImageUri = Uri.parse(uriStr);
            }
        } catch (Exception ignored) {
        }
    }

    private void clearPendingCameraPrefs() {
        getSharedPreferences(PREFS_NAME, MODE_PRIVATE)
                .edit()
                .remove(KEY_PENDING_CAMERA_FILE)
                .remove(KEY_PENDING_CAMERA_URI)
                .apply();
    }

    private boolean launchFileChooserIntent(boolean forceCamera) {
        if (pendingFileCallback == null) return false;

        Intent takePictureIntent = null;
        cameraImageUri = null;
        pendingCameraFile = null;

        if (checkSelfPermission(Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED) {
            try {
                File capDir = new File(getCacheDir(), "captures");
                if (!capDir.exists()) capDir.mkdirs();
                pendingCameraFile = new File(capDir, "proof_" + System.currentTimeMillis() + ".jpg");
                cameraImageUri = Uri.parse("content://" + SmartRiverFileProvider.AUTHORITY + "/captures/" + pendingCameraFile.getName());

                takePictureIntent = new Intent(MediaStore.ACTION_IMAGE_CAPTURE);
                takePictureIntent.putExtra(MediaStore.EXTRA_OUTPUT, cameraImageUri);
                takePictureIntent.setClipData(ClipData.newRawUri("photo", cameraImageUri));
                takePictureIntent.addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION | Intent.FLAG_GRANT_READ_URI_PERMISSION);

                List<ResolveInfo> resInfos = getPackageManager().queryIntentActivities(takePictureIntent, PackageManager.MATCH_DEFAULT_ONLY);
                for (ResolveInfo ri : resInfos) {
                    grantUriPermission(ri.activityInfo.packageName, cameraImageUri,
                            Intent.FLAG_GRANT_WRITE_URI_PERMISSION | Intent.FLAG_GRANT_READ_URI_PERMISSION);
                }
                if (resInfos.isEmpty()) {
                    takePictureIntent = null;
                } else {
                    getSharedPreferences(PREFS_NAME, MODE_PRIVATE)
                            .edit()
                            .putString(KEY_PENDING_CAMERA_FILE, pendingCameraFile.getAbsolutePath())
                            .putString(KEY_PENDING_CAMERA_URI, cameraImageUri.toString())
                            .apply();
                }
            } catch (Exception ignored) {
                cameraImageUri = null;
                pendingCameraFile = null;
                takePictureIntent = null;
            }
        }

        if (forceCamera && takePictureIntent != null) {
            try {
                startActivityForResult(takePictureIntent, REQ_FILE_CHOOSER);
                return true;
            } catch (Exception ignored) {
                // Fall back to standard chooser if direct camera launch fails
            }
        }

        Intent contentSelectionIntent = new Intent(Intent.ACTION_GET_CONTENT);
        contentSelectionIntent.addCategory(Intent.CATEGORY_OPENABLE);
        contentSelectionIntent.setType("image/*");

        Intent chooserIntent = new Intent(Intent.ACTION_CHOOSER);
        chooserIntent.putExtra(Intent.EXTRA_INTENT, contentSelectionIntent);
        chooserIntent.putExtra(Intent.EXTRA_TITLE, "Capture or Select Proof Photo");
        if (takePictureIntent != null) {
            chooserIntent.putExtra(Intent.EXTRA_INITIAL_INTENTS, new Intent[]{takePictureIntent});
        }

        try {
            startActivityForResult(chooserIntent, REQ_FILE_CHOOSER);
            return true;
        } catch (Exception ex) {
            if (pendingFileCallback != null) {
                pendingFileCallback.onReceiveValue(null);
                pendingFileCallback = null;
            }
            cameraImageUri = null;
            pendingCameraFile = null;
            clearPendingCameraPrefs();
            Toast.makeText(MainActivity.this, "Unable to open camera or gallery", Toast.LENGTH_SHORT).show();
            return false;
        }
    }

    private void initLocationUpdates() {
        try {
            if (checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) != PackageManager.PERMISSION_GRANTED &&
                    checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION) != PackageManager.PERMISSION_GRANTED) {
                return;
            }
            if (locationManager == null) {
                locationManager = (LocationManager) getSystemService(Context.LOCATION_SERVICE);
            }
            if (locationManager == null) return;

            Location lastGps = locationManager.getLastKnownLocation(LocationManager.GPS_PROVIDER);
            Location lastNet = locationManager.getLastKnownLocation(LocationManager.NETWORK_PROVIDER);
            Location best = lastGps != null ? lastGps : lastNet;
            if (best != null) {
                updateLocationSnapshot(best);
            }

            if (locationListener == null) {
                locationListener = new LocationListener() {
                    @Override
                    public void onLocationChanged(Location loc) {
                        if (loc != null) {
                            updateLocationSnapshot(loc);
                        }
                    }

                    @Override
                    public void onStatusChanged(String provider, int status, Bundle extras) {}

                    @Override
                    public void onProviderEnabled(String provider) {}

                    @Override
                    public void onProviderDisabled(String provider) {}
                };
            }

            if (locationManager.isProviderEnabled(LocationManager.GPS_PROVIDER)) {
                locationManager.requestLocationUpdates(LocationManager.GPS_PROVIDER, 4000L, 2f, locationListener);
            }
            if (locationManager.isProviderEnabled(LocationManager.NETWORK_PROVIDER)) {
                locationManager.requestLocationUpdates(LocationManager.NETWORK_PROVIDER, 6000L, 5f, locationListener);
            }
        } catch (SecurityException ignored) {
        } catch (Exception ignored) {
        }
    }

    private void startSentinelService() {
        try {
            Intent svc = new Intent(this, BackgroundService.class);
            if (Build.VERSION.SDK_INT >= 26) {
                startForegroundService(svc);
            } else {
                startService(svc);
            }
        } catch (Exception ignored) {
        }
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode != REQ_FILE_CHOOSER) return;

        if (pendingFileCallback == null) return;
        Uri[] results = null;

        if (resultCode == Activity.RESULT_OK) {
            if (data != null && (data.getDataString() != null || data.getClipData() != null)) {
                if (data.getClipData() != null) {
                    ClipData clip = data.getClipData();
                    results = new Uri[clip.getItemCount()];
                    for (int i = 0; i < clip.getItemCount(); i++) {
                        results[i] = clip.getItemAt(i).getUri();
                    }
                } else if (data.getData() != null) {
                    results = new Uri[]{data.getData()};
                }
            } else if (pendingCameraFile != null && pendingCameraFile.exists() && pendingCameraFile.length() > 0 && cameraImageUri != null) {
                results = new Uri[]{cameraImageUri};
            } else if (data != null && data.getExtras() != null && data.getExtras().get("data") instanceof Bitmap && pendingCameraFile != null && cameraImageUri != null) {
                try {
                    Bitmap bmp = (Bitmap) data.getExtras().get("data");
                    if (bmp != null) {
                        try (FileOutputStream fos = new FileOutputStream(pendingCameraFile)) {
                            bmp.compress(Bitmap.CompressFormat.JPEG, 92, fos);
                        }
                        if (pendingCameraFile.exists() && pendingCameraFile.length() > 0) {
                            results = new Uri[]{cameraImageUri};
                        }
                    }
                } catch (Exception ignored) {
                }
            }
        }

        if (results == null && pendingCameraFile != null && pendingCameraFile.exists() && pendingCameraFile.length() == 0) {
            pendingCameraFile.delete();
        }

        pendingFileCallback.onReceiveValue(results);
        pendingFileCallback = null;
        cameraImageUri = null;
        pendingCameraFile = null;
        clearPendingCameraPrefs();
    }

    @SuppressWarnings("deprecation")
    private void updateLocationSnapshot(Location loc) {
        if (loc == null) return;
        latestLat = loc.getLatitude();
        latestLon = loc.getLongitude();
        latestAcc = loc.getAccuracy();
        gpsReady = true;
        latestFixElapsedRealtimeMs = android.os.SystemClock.elapsedRealtime();
        boolean mock = false;
        try {
            if (Build.VERSION.SDK_INT >= 31) {
                mock = loc.isMock();
            } else {
                mock = loc.isFromMockProvider();
            }
        } catch (Exception ignored) {
        }
        latestMockGps = mock;
    }

    @SuppressWarnings("deprecation")
    private void setImmersiveMode(boolean enable) {
        View decor = getWindow().getDecorView();
        if (enable) {
            decor.setSystemUiVisibility(
                    View.SYSTEM_UI_FLAG_FULLSCREEN
                            | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                            | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY);
        } else {
            decor.setSystemUiVisibility(View.SYSTEM_UI_FLAG_VISIBLE);
        }
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        if (customView != null && myChromeClient != null) {
            myChromeClient.onHideCustomView();
            return;
        }
        if (webView.canGoBack()) {
            webView.goBack();
            return;
        }
        long now = System.currentTimeMillis();
        if (now - lastBackPressMs < 2000L) {
            super.onBackPressed();
        } else {
            lastBackPressMs = now;
            Toast.makeText(this, "Press back again to exit SmartRiver", Toast.LENGTH_SHORT).show();
        }
    }

    @Override
    protected void onDestroy() {
        if (locationManager != null && locationListener != null) {
            try {
                locationManager.removeUpdates(locationListener);
            } catch (Exception ignored) {
            }
        }
        super.onDestroy();
    }

    private int dp(int v) {
        return Math.round(v * getResources().getDisplayMetrics().density);
    }
}
