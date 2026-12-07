import test from 'node:test';
import assert from 'node:assert/strict';
import { computeMobileTabWidth, isSecondaryHqTab } from '../src/lib/navLayout.ts';

test('computeMobileTabWidth fits 4-tab Worker and 5-tab HQ bars across mobile widths', () => {
  const viewports = [320, 360, 375, 390, 430, 768];
  for (const vw of viewports) {
    for (const tabCount of [4, 5]) {
      const tabWidth = computeMobileTabWidth(vw, tabCount);
      const totalBarWidth = tabWidth * tabCount + 8;
      assert.ok(
        totalBarWidth <= vw - 16,
        `Expected total bar width ${totalBarWidth} <= ${vw - 16} at viewport ${vw}px (${tabCount} tabs)`
      );
      if (vw === 320) {
        assert.ok(
          tabWidth >= 56,
          `Expected minimum touch width >= 56px at 320px, got ${tabWidth}px`
        );
      }
    }
  }
});

test('isSecondaryHqTab distinguishes primary vs More-sheet HQ tabs', () => {
  for (const tab of ['tracking', 'map', 'settings']) {
    assert.equal(isSecondaryHqTab(tab), true, `Expected ${tab} to be secondary`);
  }
  for (const tab of ['home', 'reports', 'workflows', 'stock']) {
    assert.equal(isSecondaryHqTab(tab), false, `Expected ${tab} to be primary`);
  }
});
