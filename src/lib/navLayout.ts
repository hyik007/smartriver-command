export const SECONDARY_HQ_TABS = new Set(['tracking', 'map', 'settings']);

/**
 * Computes the per-tab width (in px) so a Glisse TabBar of 4 (Worker) or 5 (HQ Mobile)
 * tabs always fits inside the viewport with outer margin and zero horizontal clipping.
 */
export function computeMobileTabWidth(viewportWidth: number, tabCount: number): number {
  const maxWidth = tabCount <= 4 ? 84 : 72;
  return Math.min(maxWidth, Math.floor((viewportWidth - 32) / tabCount));
}

export function isSecondaryHqTab(tab: string): boolean {
  return SECONDARY_HQ_TABS.has(tab);
}
