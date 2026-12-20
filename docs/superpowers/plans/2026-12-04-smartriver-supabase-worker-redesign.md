# SmartRiver Command — Full Upgrade Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Deliver Approach A Dual-Sync Supabase Auth/Postgres/Storage, hardened API gateway with automated tests, and a decomposed, WCAG-AA Glisse Mobile Worker Today & Tasks screen.

**Architecture:** Extract gateway validation into a pure testable module (`api/gatewaySecurity.ts`), build a dedicated Supabase Auth + Postgres + Storage sync layer (`src/lib/supabaseSync.ts`) alongside `src/lib/supabase.ts`, and split `WorkerPortal.tsx` into focused UI modules under `src/components/worker/`.

**Tech Stack:** React 19, TypeScript 5.8, Vite 6, Tailwind CSS 4, Glisse 1.0.2, `@supabase/supabase-js`, Node built-in test runner (`node --test` / `tsx`).

**Spec:** `docs/superpowers/specs/2026-12-04-smartriver-supabase-worker-redesign-design.md`

## Global Constraints
- Never use `user_metadata` in RLS; only `app_metadata.role` and `(select auth.uid())`.
- Never expose `service_role` keys in client code; use publishable key (`sb_publishable_...`).
- Preserve all `data-testid` attributes, default-minimized open task cards, photo-verified refills, color-coded Rondas, and Clean White Glisse theme.
- Every task verifies with fresh command output before completion.

## Review Focus
1. Encoded path traversal (`%2e%2e`, `%2f..`, backslashes, `//host`, `@host`) against `api/gateway.ts` must return `400`.
2. Oversized POST bodies (>1 MB JSON, >12 MB upload) must return `413` before proxying upstream.
3. Supabase Auth login failure or network outage must never lock out an operator whose EC2 login succeeded (graceful dual-sync fallback).
4. Mobile Worker Today screen must have zero horizontal overflow at `320px` and `390px` and render open/completed tasks cleanly above the fold.
5. `tsc -b && vite build` and Supabase Security Advisor must both report `0` errors / `0` security lints.

---

### Task 1: Gateway Security Hardening & Unit Tests
- **Files:** Create `api/gatewaySecurity.ts`, Create `tests/gatewaySecurity.test.mjs`, Modify `api/gateway.ts`
- **Steps:**
  - [ ] Write failing unit tests covering allowed prefixes, encoded `%2e%2e` traversal, backslash, `//` protocol-relative, `@` host injection, and body size caps.
  - [ ] Run test to confirm FAIL.
  - [ ] Implement `validateGatewayPath(rawTarget: string)` and `getMaxBodyBytes(contentType: string | null)` in `api/gatewaySecurity.ts`, wire into `api/gateway.ts` with `redirect: 'manual'` and `Strict-Transport-Security`.
  - [ ] Re-run tests to confirm PASS.

### Task 2: Supabase Auth Provisioning & Dual-Sync Data/Storage Layer
- **Files:** Create `src/lib/supabaseSync.ts`, Modify `src/components/AuthScreen.tsx`, Modify `src/App.tsx`, Modify `src/components/WorkerPortal.tsx`
- **Steps:**
  - [ ] Provision real Supabase Auth users (`hq-admin-01@smartriver.local`, `worker-01@smartriver.local`, `worker-02@smartriver.local`) with `app_metadata.role` and link `public.operators.auth_user_id` via SQL.
  - [ ] Implement `signInSupabaseOperator`, `signOutSupabaseOperator`, `syncStateToSupabase`, `mirrorWorkOrderUpdate`, `mirrorRondaUpdate`, and `uploadProofToSupabase` in `src/lib/supabaseSync.ts`.
  - [ ] Wire login/logout in `AuthScreen.tsx` & `App.tsx`, state snapshot sync on refresh, and evidence upload mirroring on task/ronda/refill photo capture.
  - [ ] Verify Supabase rows & `get_advisors` security check (`0` lints).

### Task 3: Decompose & Redesign Mobile Worker Today & Tasks Screen
- **Files:** Create `src/components/worker/WorkerHeader.tsx`, `ShiftStatusStrip.tsx`, `WorkerCompletedCard.tsx`, `WorkerReadingsCard.tsx`, `workerUtils.ts`; Modify `src/components/WorkerPortal.tsx`
- **Steps:**
  - [ ] Extract `workerUtils.ts` (`resolveStepUnix`, `formatCountdownSec`, `formatHm12`, `loadWorkerDrafts`, `parseProofImages`) and clean subcomponents under `src/components/worker/`.
  - [ ] Redesign `ShiftStatusStrip`: compact 2-row Glisse status card (proximity + next Ronda + compact Trust/Points inline pill) cutting vertical bloat by ~45% so tasks lead above the fold.
  - [ ] Redesign `WorkerCompletedCard` and open task headers in `WorkerPortal.tsx`: title-first hierarchy, clean single status badge (icon + text, WCAG AA contrast), remove stacked `border-l-4` + redundant full-width `Inspect Full Report` button on already-clickable completed cards, keep default-minimized open cards, add inline readings summary on collapsed `WorkerReadingsCard`.
  - [ ] Run `npm run build` (`tsc -b && vite build`) to confirm 0 errors.

### Task 4: Deploy, Multi-Breakpoint Visual Audit & Security Verification
- **Steps:**
  - [ ] Run unit tests + `npm audit` + `npm run build`.
  - [ ] Dual-deploy to Vercel Production and EC2 `/home/ubuntu/static/ui/`.
  - [ ] Verify live site at `320px`, `390px`, `768px`, and `1440px` in Chrome DevTools MCP (`0` horizontal overflow, `0` console errors, `0` Vercel runtime errors) and run Supabase Security Advisor (`0` security lints).
