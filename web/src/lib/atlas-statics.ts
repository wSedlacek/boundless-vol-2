import { DEX_BY_PERSONAL_INDEX, MAPS_META, ensureCoreLoaded } from './data';
import { staticLocation } from './static-encounters';

/**
 * Wire Atlas Key rows for static/gift/trade pins to `jumpToAtlasPin` (full-page
 * collector spreads via `ea`). Do not inject battle cards into the route
 * encounter area  -  those specials already have mini-boss-style spreads.
 */

export const encounterHint = (id: number, level: number, zone: string): string => {
  const locations: Array<string> = DEX_BY_PERSONAL_INDEX[id]?.lc ?? [];
  const matches = locations.flatMap((raw) => {
    const entry = staticLocation(raw);
    return entry?.level === level ? [entry] : [];
  });
  const location = matches.find((entry) => entry && zone.includes(entry.zone)) ?? matches.at(0);

  return location?.hint ?? '';
};

const upgradeRow = (
  row: Readonly<Pick<Element, 'querySelector' | 'setAttribute' | 'getAttribute'>>,
  zone: string,
  index: number,
): void => {
  const title = row.querySelector('b');

  if (title && !title.closest('a, button')) {
    const action = document.createElement('button');
    action.type = 'button';
    action.className = 'ak-link appearance-none border-0 bg-transparent p-0 text-left cursor-pointer';
    title.replaceWith(action);
    action.append(title);
    row.setAttribute('class', `${row.getAttribute('class')} ak-jump`);
    row.setAttribute('onclick', `if (!event.target.closest('input,label')) jumpToAtlasPin(${Number(zone)},${index})`);
  }
};

type Route = Readonly<Pick<Element, 'querySelectorAll' | 'querySelector'>>;

const wireRoute = (route: Route, zone: string): void => {
  const map = MAPS_META[zone];

  for (const [index, pin] of (map?.p ?? []).entries()) {
    if (pin.k !== 'static' && pin.k !== 'gift' && pin.k !== 'trade') {
      continue;
    }

    for (const row of route.querySelectorAll(`.ak-row[onmouseenter^="hiZonePin(${zone},${index},"]`)) {
      upgradeRow(row, zone, index);
    }
  }

  // Strip any previously injected static battle cards (stale HMR / older builds).
  for (const card of route.querySelectorAll('.trm-card[data-static-id]')) {
    card.remove();
  }

  for (const team of route.querySelectorAll('.trm-team')) {
    if (!team.querySelector('.trm-card')) {
      team.remove();
    }
  }
};

/** Optional battleCard arg kept for call-site compatibility; cards are no longer injected. */
type RenderCard = (choice: Readonly<{ id: number; level: number }>, zone: string, marker: string) => string;

export const upgradeStaticRoutes = async (
  root: Readonly<Pick<ParentNode, 'querySelectorAll'>>,
  _battleCard?: RenderCard,
): Promise<void> => {
  const routes = root.querySelectorAll<HTMLElement>('.route-spread[data-zid]:has(.ap-special)');

  if (routes.length === 0) {
    return;
  }

  await ensureCoreLoaded();

  const active = [...routes].filter((route: { readonly dataset: Readonly<DOMStringMap> }) =>
    MAPS_META[route.dataset['zid'] ?? '']?.p?.some(
      (pin: { readonly k: string }) => pin.k === 'static' || pin.k === 'gift' || pin.k === 'trade',
    ),
  );

  for (const route of active) {
    if (route.isConnected) {
      wireRoute(route, route.dataset['zid'] ?? '');
    }
  }
};
