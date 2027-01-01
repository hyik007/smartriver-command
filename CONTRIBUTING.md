# Contributing to SmartRiver Command

Thank you for your interest in SmartRiver Command! Before opening a Pull Request, please review [`LICENSE-RATIONALE.md`](./LICENSE-RATIONALE.md) and [`CODE_OF_CONDUCT.md`](./CODE_OF_CONDUCT.md).

> **Licensing Notice:** Because SmartRiver Command is currently governed by a Proprietary License ([`LICENSE`](./LICENSE)) pending post-FYP co-author licensing decisions, external contributions are welcomed primarily as **bug reports, security reports, documentation improvements, test coverage, and evaluation feedback**. By submitting a Pull Request, you agree that your contribution may be reviewed and incorporated under the repository's license terms.

---

## 1. Local Setup (No Hardware or Cloud Accounts Required)

You can run the full HQ Dashboard, Android Worker PWA, and Pure MAX risk engine locally in **Mock Hardware Mode**:

```bash
# 1. Install dependencies (Node.js 22+ recommended)
npm ci

# 2. Optional: inspect environment variables (not needed for mock mode)
cp .env.example .env.local

# 3. Launch mock ESP32/AI edge server (port 8080) + Vite frontend (port 5173)
npm run dev:mock
```

Or run the entire self-hosted stack in Docker:

```bash
docker compose up --build
```

Cycle simulated river scenarios (Sungai Skudai Elevated → Sungai Johor Safe → Critical Gas/Oil Spike) while running locally:

```bash
curl -X POST http://127.0.0.1:8080/api/mock/next-scenario
```

---

## 2. Running Tests, Coverage & Typecheck

All PRs must pass the exact checks enforced in `.github/workflows/ci.yml`:

```bash
# TypeScript static typecheck
npm run typecheck

# Full unit + integration test suite
npm test

# Native Node.js code coverage report
npm run test:coverage

# Production build (verifies lazy-split gate shell & sourcemap: false)
npm run build

# Dependency security audit
npm audit --omit=dev --audit-level=high
```

---

## 3. Pull Request Guidelines

1. Branch from `main` using a descriptive name (`fix/...`, `feat/...`, `docs/...`, `test/...`).
2. Keep changes focused and add/update unit tests for any logic change in `src/lib/`, `api/`, or `scripts/`.
3. Never commit real secrets, API keys, `.env.local`, or hardcoded private IPs.
4. Preserve Pure MAX single-sensor invariants in `src/lib/riskScore.ts` and `tests/riskScore.test.mjs`.
5. Fill out the PR verification checklist completely and wait for **CI & Security Audit** + **CodeQL SAST** to turn green.

Looking for a place to start? Check issues labeled **`good first issue`** and see [`ROADMAP.md`](./ROADMAP.md).
