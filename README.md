# SmartRiver Command

**A Smart River Surveillance Dashboard Utilizing AI Image Processing and IoT Gas Sensors for Predictive Action**

> Final Year Project (`CSIS3003` / `CSIS3103` · 2026C) · Department of Computer Science, Southern University College  
> **Authors:** Law Hong Yik (`D250180B`) & Tan Chun Kiat (`D250184B`) · **Supervisor:** Ts. So Yong Quay  
> **Live Production Portal:** https://smartriver-command.vercel.app

---

## Overview

SmartRiver Command is a contactless, solar-powered IoT and computer-vision river surveillance platform designed to replace slow manual water sampling and easily corroded submerged probes.

- **Contactless Edge Box (`NODE-01`):** 18V Solar Panel → PWM Charge Controller → 12V 7.2Ah SLA Battery → ESP32S-CP2102 reading MQ-2 gas, DHT11 temperature/humidity, and RC-filtered Sharp GP2Y1014AU0F optical dust sensors over 4G Wi-Fi, paired with a dedicated 9V 4G RTSP dome camera.
- **AI Vision Pipeline (`ml/`):** River-tuned Ultralytics YOLO11n + CIE-Lab water-colour baseline running on AWS EC2 (`97.43%` mAP@50, `94.50%` precision, `96.92%` recall, `28.28 ms/frame`, `0.0%` false-murky rate).
- **HQ Web Dashboard & Mobile PWA (`src/`):** React 19 + TypeScript + Tailwind CSS + Leaflet/OpenStreetMap + Recharts, backed by Supabase PostgreSQL 17.1 (8-table relational schema with Row Level Security, PBKDF2 + Bearer RBAC, 100 m Haversine GPS geofencing, 60-second auto-masked Padlock PIN Vault, Warehouse-to-Toolbox inventory reconciliation, and a tamper-evident SHA-256 audit chain).
- **Hardened API Gateway (`api/gateway.ts`):** Vercel serverless allowlisted proxy with OWASP security headers, payload caps, and offline fallbacks.

---

## Transparent Risk Index Formula (`0 – 100%`)

```text
Risk (%) = min(100, Trash(max 50) + Gas(max 40) + Dust(max 15) + WaterColor(max 15) + Heat(max 10))
```
- Camera tamper / lens obstruction immediately forces `Risk = 100% (CRITICAL)`.
- `>= 70%` triggers an automatic `CRITICAL` alert with CCTV snapshot capture, SHA-256 audit entry, and nearest field operator dispatch.

---

## Repository Structure

```text
smartriver-command/
├── api/          # Hardened Vercel serverless API & RTSP/MJPEG gateway
├── src/          # React 19 + TypeScript HQ Dashboard & Field Worker PWA
│   ├── components/   # Overview, Tasks, Routine (Ronda), Inventory, Tracking, GIS Map, Admin, Worker Portal
│   ├── lib/          # API client, Haversine geofence, Padlock Vault, Supabase Realtime sync, PDF report
│   └── types/        # TypeScript & Supabase generated schema types
├── public/       # PWA manifest, Service Worker (sw.js), icons
├── tests/        # 5 automated Node.js unit test suites (13/13 passing)
├── ml/           # YOLO11n training, dataset prep & CIE-Lab water-colour scripts
├── android/      # Android WebView wrapper project
├── scripts/      # Operational & Supabase sync scripts
└── docs/         # Architecture & schema notes
```

---

## Local Development & Verification

```bash
npm install
npm run dev                                              # Start local Vite dev server
npm run build                                            # TypeScript check + production bundle
node --experimental-strip-types --test tests/*.test.mjs  # Run all 13 automated unit tests
```
