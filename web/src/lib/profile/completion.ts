import johtoPickups from './johto-pickups.json';
import { MAPS_META } from '../data';
import { t } from '../i18n';
import { trainerTrackKey } from './dom-helpers';
import type { ProfileRuntimeCtx } from './dom-helpers';

export function completionGroups(ctx: ProfileRuntimeCtx, caught: Set<number>) {
  const { PF_DATA: data, DEX, TRK, getTrainers } = ctx.deps;
  const { pf } = ctx;
  const sync = data.sync;
  const groups = new Map<string, Map<string, { name: string; action: string }>>();
  function add(area: string, key: string, name: string, action: string, done = false) {
    const group = groups.get(area) ?? new Map<string, { name: string; action: string }>();
    groups.set(area, group);
    if (!done && !TRK[key]) {
      group.set(key, { name, action });
    }
  }
  const forms = new Set(pf.ownedForms);
  const wild = new Set<number>();
  for (const [, name, anchor, seasons] of data.zoneDex ?? []) {
    const area = MAPS_META[anchor.replace(/^zone-/, '')]?.t || name;
    for (const id of new Set(seasons.flat())) {
      const p = ctx.dexBaseById.get(id);
      if (p && !p.m && !p.nt) {
        wild.add(id);
        add(area, 'mon:' + p.i, p.n, 'data-dex="' + p.i + '"', caught.has(id));
      }
    }
  }
  for (const p of DEX) {
    if (p.m || p.nt || (!p.f && wild.has(p.d))) {
      continue;
    }
    const area = p.f ? '◈ ' : p.lg ? '★ ' : '';
    add(
      area + t('search.cat.pokemon'),
      'mon:' + p.i,
      p.n,
      'data-dex="' + p.i + '"',
      p.f ? forms.has(p.d + '-' + p.f) : caught.has(p.d),
    );
  }
  const wins = new Set(pf.trainerWins);
  const leaders = new Set([...(data.unovaBadgeSlugs ?? []), ...(data.johtoBadgeSlugs ?? []), 'iris', 'lance']);
  for (const [id, tr] of Object.entries(getTrainers())) {
    const boss = sync?.tidToBoss?.[id];
    if (boss && leaders.has(boss[0])) {
      continue;
    }
    const key = trainerTrackKey(Number(id));
    const area = MAPS_META[String(tr.z)]?.t || data.zones?.[String(tr.z)]?.[0] || tr.loc || t('search.cat.trainer');
    add(
      area,
      boss ? 'boss:' + boss[0] : key,
      tr.n + ' · #' + id,
      'onclick="pfOpenTrainerDexRow(' + Number(id) + ')"',
      wins.has(Number(id)) || Boolean(TRK[key]),
    );
  }
  for (const slug of leaders) {
    const boss = Object.values(sync?.tidToBoss ?? {}).find(([key]) => key === slug);
    const champion = slug === 'iris' || slug === 'lance';
    const done = (slug === 'iris' && pf.firstLeague) || (slug === 'lance' && pf.johtoLeague);
    add(
      (champion ? '🏆 ' : '') + t('pf.gymBadges'),
      'boss:' + slug,
      boss?.[1].split(' (')[0] || slug,
      'onclick="scrollToAnchor(\'boss-' + slug + '\')"',
      done,
    );
  }
  for (const [pair, entries] of Object.entries(sync?.zoneItemToTrk ?? {})) {
    const zid = pair.split(':')[0] ?? '';
    for (const [key, name] of entries) {
      const match = /^mp:(\d+):(\d+)$/.exec(key);
      if (!match) {
        continue;
      }
      const map = MAPS_META[match[1] ?? ''];
      add(
        map?.t || data.zones?.[zid]?.[0] || '#' + zid,
        key,
        name + ' · #' + match[2],
        'onclick="jumpToAtlasPin(' + match[1] + ',' + match[2] + ',event)"',
      );
    }
  }
  for (const [flag, [zone, item, hidden]] of Object.entries(johtoPickups)) {
    const info = data.itemsById?.[String(item)];
    if (!info) {
      continue;
    }
    const key = 'mp:pickup:' + flag;
    const area = MAPS_META[String(zone)]?.t || data.zones?.[String(zone)]?.[0] || '#' + zone;
    const label = (hidden ? '🔍 ' : '') + info[0] + ' · #' + flag;
    add(area, key, label, 'data-item-link="' + ctx.deps.esc(info[1]) + '"', ctx.indexSets.flags.has(Number(flag)));
  }
  for (const entries of Object.values(sync?.itemToTrk ?? {})) {
    for (const [key, name] of entries) {
      if (key.startsWith('tm:')) {
        add(
          'TM / HM',
          key,
          name,
          'data-item-link="' +
            name
              .split(' ')[0]
              ?.toLowerCase()
              .replaceAll(/[^a-z0-9]/g, '') +
            '"',
        );
      }
    }
  }
  return [...groups]
    .map(([area, entries]) => ({ area, entries: [...entries].map(([key, entry]) => ({ key, ...entry })) }))
    .sort((a, b) => b.entries.length - a.entries.length || a.area.localeCompare(b.area));
}
