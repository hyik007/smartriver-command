# SmartRiver Command — Approach A Design Spec

**Date:** 2026-12-04  
**Status:** Approved (`Approach A — Dual-Sync Cloud Architecture`)

## 1. Intent & Why
SmartRiver Command operates live environmental monitoring at Sungai Tiram (`NODE-01`) with a field technician mobile PWA, an HQ desktop command console, and an EC2 edge server ingesting ESP32 sensor readings and 4G CCTV streams. This effort accomplishes three goals together:
1. Make the **Mobile Worker Today & Tasks screen** fast, uncluttered, accessible (WCAG AA), and scannable above the fold across `320px`–`1440px` while preserving Glisse Liquid Glass and all domain logic.
2. Connect authentication, work orders, daily rondas, inventory, toolboxes, audit ledger, and evidence uploads directly to **Supabase Singapore (`nzeepryndsnmzncjmxfn`)** via Dual-Sync without breaking live EC2 ESP32/CCTV ingestion or existing operator IDs.
3. Eliminate monolithic component bloat (`WorkerPortal.tsx` 2,363 lines) and harden gateway security boundaries (`api/gateway.ts`).

## 2. Goals, Non-Goals & Constraints
- **Goals:**
  - Decompose `WorkerPortal.tsx` into focused modules under `src/components/worker/` (`WorkerHeader`, `ShiftStatusStrip`, `WorkerTaskCard`, `WorkerCompletedCard`, `WorkerReadingsCard`, plus slim container).
  - Compact Shift Status Strip (~96px vs ~220px) so open/completed tasks appear immediately above the fold on 320px–390px viewports.
  - Title-first task cards (default-minimized for open tasks, tappable completed cards without duplicate full-width CTA buttons, WCAG AA contrast + icon+text status).
  - Real Supabase Auth accounts (`hq-admin-01@smartriver.local`, `worker-01@smartriver.local`, `worker-02@smartriver.local`) with `app_metadata.role` (never `user_metadata`), dual-auth session sync on login/logout, Supabase Postgres mirror (`work_orders`, `daily_rondas`, `inventory_items`, `worker_toolbox_items`, `audit_ledger`), and private `evidence` Storage uploads.
  - Hardened `api/gateway.ts`: URL-decoded path normalization blocking `%2e%2e`, backslashes, `//`, and `@`; `redirect: 'manual'`; 12 MB multipart / 1 MB JSON body cap; HSTS + CSP/nosniff/frame-options headers; unit tests proving every defense.
- **Non-Goals:**
  - Retiring EC2 ESP32/CCTV endpoints (`/video_feed`, `/api/sensors`, `/api/rbac`) — EC2 stays live for hardware telemetry and fallback.
  - Changing Glisse Liquid Glass design tokens or breaking existing `data-testid` hooks.

## 3. Approaches Considered
- **Approach A — Dual-Sync Cloud Architecture (Approved):** Keep `OPERATOR-ID + passcode` login backed by Supabase Auth + EC2 Bearer token; sync operational records and evidence photos to Supabase Postgres + Storage with Realtime subscriptions while EC2 continues handling ESP32/CCTV. Zero hardware downtime.
- **Approach B — Direct Supabase Cutover (Rejected):** Retire EC2 `/api/rbac` immediately. Rejected because EC2 CCTV auto-task triggers and existing Android APK sync would break until rewritten.
