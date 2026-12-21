import { pickupDestination, campaignLocations } from '../../guide/item-records';
import { resolveTmAnchor } from '../../specific-anchors';
import type { GuideEdition } from '../../state.svelte';

export function syncMachineDirectory(root: ParentNode, edition: GuideEdition) {
  const sources = campaignLocations(edition);
  for (const row of root.querySelectorAll<HTMLElement>('#tm-tbl tbody tr')) {
    const key = row.querySelector<HTMLElement>('[data-item-link]')?.dataset['itemLink'];
    const cell = row.querySelector('.tm-src');
    if (!key || !cell) {
      continue;
    }
    row.id ||= resolveTmAnchor(key);
    row.dataset['baseQuery'] ??= row.dataset['q'] ?? row.textContent;
    row.dataset['q'] = row.dataset['baseQuery'];
    cell.querySelectorAll('[data-guide-jump]').forEach((el) => el.remove());
    for (const source of sources.get(key) ?? []) {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'block max-w-full text-left text-primary font-semibold hover:underline cursor-pointer';
      button.dataset['guideJump'] = source.anchor;
      button.textContent = pickupDestination(source);
      row.dataset['q'] += ' ' + button.textContent.toLowerCase();
      cell.prepend(button);
    }
  }
}
