## Summary

<!-- Describe what this change does and why. -->

## Verification Checklist

- [ ] `node --experimental-strip-types --test tests/*.test.mjs` passes (19/19 tests)
- [ ] `npm run build` succeeds with zero TypeScript errors and `sourcemap: false`
- [ ] No hardcoded IPs, Supabase keys, or activation codes committed
- [ ] Pure MAX single-sensor scoring invariants (`src/lib/riskScore.ts`) remain intact
- [ ] Verified on both desktop HQ view and mobile Worker PWA viewport
