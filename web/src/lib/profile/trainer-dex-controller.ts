import type { catchDetails } from './catch-details';
import { completionGroups } from './completion';
import { ensureFacilitiesLoaded, getFacilitiesSync } from '../extras-data';
import { t } from '../i18n';
import { EVO_EDGES } from '../data';
import { formatGenderChar } from './battle-wire';
import { planCatchRoute, planOwnedEntries } from './dex-planner';
import { TYPE_CHART } from '../damage-calc';
import { dexPlanOptions, profileChecks, profileTabs } from '../profile-controls.svelte';
import type { DexEntry, TrainerRec } from '../types';
import { getEl, getInputEl, getSelectEl, popcount, trainerTrackKey } from './dom-helpers';
import type { ComboHandle, ProfileRuntimeCtx, TrainerDexController } from './dom-helpers';

export function createTrainerDexController(ctx: ProfileRuntimeCtx): TrainerDexController {
  const { PF_DATA, DEX, DEX_BY_I, MON_IMG, TYPES, TRK, esc, tpill, getTrainers, openTrainerModal, scrollToAnchor } =
    ctx.deps;
  const PF = ctx.pf;
  const DEX_BASE_BY_ID = ctx.dexBaseById;

  let details: typeof catchDetails | undefined;
  let loading = false;
  let _zrecShowAll = false;
  let _trdexShowAll = false;

  const _cmpPicks: Array<number> = [DEX[0]?.i || 1, DEX[3]?.i || 4, DEX[6]?.i || 7];
  const _cmpCombos: Array<ComboHandle | null> = [null, null, null];

  function pfOpenTrainerDexRow(tid: string | number): void {
    const bi = (PF_DATA.sync?.tidToBoss || {})[String(tid)];
    if (typeof openTrainerModal === 'function' && getTrainers()[String(tid)]) {
      openTrainerModal(tid);
      return;
    }
    const anc = bi?.[2] || getTrainers()[String(tid)]?.a;
    if (anc && typeof scrollToAnchor === 'function') {
      scrollToAnchor(anc);
    }
  }

  window.pfToggleZoneRecsAll = function pfToggleZoneRecsAll(): void {
    _zrecShowAll = !_zrecShowAll;
    window.pfRenderZoneRecs?.();
  };

  window.pfSetZoneMode = function pfSetZoneMode(m: string): void {
    _zrecShowAll = false;
    profileTabs.zones = m === 'all' || m === 'one' || m === 'owned' || m === 'tracker' || m === 'last' ? m : 'missing';
    window.pfRenderZoneRecs?.();
  };

  window.pfRenderZoneRecs = function pfRenderZoneRecs(): void {
    const el = getEl('pf-zrec-list');
    if (!el) {
      return;
    }
    const sIdx = Number(getSelectEl('zrec-season')?.value ?? -1);
    const q = (getInputEl('zrec-q')?.value || '').trim().toLowerCase();
    const hideDone = profileChecks['zrec-hide-done'];
    const mode = profileTabs.zones;
    document
      .querySelectorAll<HTMLElement>('.pf-zmode')
      .forEach((b) => b.classList.toggle('active', b.dataset['zmode'] === mode));
    const hideWrap = getEl('zrec-hide-wrap');
    if (hideWrap) {
      hideWrap.hidden = mode !== 'all' && mode !== 'tracker';
    }
    const caught = ctx.team.pfGetMergedCaughtSet();
    if (mode === 'tracker' || mode === 'last') {
      const stats = getEl('pf-zrec-stats');
      const groups = completionGroups(ctx, caught);
      const rows = groups
        .filter(({ entries }) => (mode === 'last' ? entries.length === 1 : !hideDone || entries.length))
        .map(({ area, entries }) => {
          const match = area.toLowerCase().includes(q);
          const visible = match ? entries : entries.filter((row) => row.name.toLowerCase().includes(q));
          if (!match && !visible.length) {
            return '';
          }
          return `<details class="py-2" ${q ? 'open' : ''}><summary class="cursor-pointer font-semibold">${esc(area)} · ${entries.length || '✓'}</summary><div class="flex flex-wrap gap-2 py-2">${visible
            .map((row) => {
              const link = `<button type="button" class="pf-btn pf-btn-sm" ${row.action}>${esc(row.name)}</button>`;
              return row.key.startsWith('mp:pickup:')
                ? `<span class="inline-flex gap-1 items-center"><input type="checkbox" class="trk-cb" data-trk="${esc(row.key)}" aria-label="${esc(row.name)}">${link}</span>`
                : link;
            })
            .join('')}</div></details>`;
        })
        .filter(Boolean);
      if (stats) {
        stats.textContent = t('nav.tracker') + ' · ' + rows.length + '/' + groups.length;
      }
      el.innerHTML = rows.join('') || '<div class="pf-empty">0</div>';
      return;
    }
    const zoneDex = PF_DATA.zoneDex || [];
    if (!details && !loading && mode !== 'all' && mode !== 'one') {
      loading = true;
      void import('./catch-details')
        .then((module) => {
          details = module.catchDetails;
          window.pfRenderZoneRecs?.();
        })
        .catch(() => {
          el.insertAdjacentText('afterbegin', '⚠ ' + t('search.cat.location'));
        })
        .finally(() => {
          loading = false;
        });
    }
    const visited = new Set(PF.visitedZones?.map((id) => PF_DATA.zones?.[id]?.[1]).filter(Boolean));
    const methodsFor = (p: DexEntry) =>
      zoneDex
        .flatMap(([eid, name, anchor, seasons]) => {
          if (!(sIdx < 0 ? seasons.flat() : (seasons[sIdx] ?? [])).includes(p.d)) {
            return [];
          }
          return [(visited.has(anchor) ? '✓ ' : '') + name + ' · ' + (details?.(eid, sIdx, p) ?? '')];
        })
        .slice(0, 3)
        .join(' / ');
    interface ZoneRow {
      eid: number;
      name: string;
      anc: string;
      total: number;
      caughtCnt: number;
      missing: Array<number>;
    }
    const all: Array<ZoneRow> = [];
    for (const [eid, name, anc, sArr] of zoneDex) {
      if (mode !== 'owned' && dexPlanOptions.visited && !visited.has(anc)) {
        continue;
      }
      const pool = sIdx < 0 ? new Set(sArr.flat()) : new Set(sArr[sIdx] || []);
      if (pool.size <= 0) {
        continue;
      }
      const missing = [...pool].filter((id) => !caught.has(id));
      all.push({ eid, name, anc, total: pool.size, caughtCnt: pool.size - missing.length, missing });
    }

    const doneZones = all.filter((z) => z.missing.length === 0).length;
    const uniq = new Set<number>();
    const uniqCaught = new Set<number>();
    zoneDex.forEach(([, , , sArr]) => {
      (sIdx < 0 ? sArr.flat() : sArr[sIdx] || []).forEach((id) => {
        uniq.add(id);
        if (caught.has(id)) {
          uniqCaught.add(id);
        }
      });
    });
    const statsEl = getEl('pf-zrec-stats');
    if (statsEl) {
      const hasSave = Boolean(PF.caughtIds && PF.caughtIds.length) || caught.size > 0;
      statsEl.innerHTML =
        `<div class="pf-zx-stat"><b>${doneZones}<small>/${all.length}</small></b><span>zones</span></div>` +
        `<div class="pf-zx-stat"><b>${hasSave ? uniqCaught.size : '-'}<small>/${uniq.size}</small></b><span>species</span></div>` +
        `<div class="pf-zx-stat"><b>${uniq.size > 0 ? Math.round((uniqCaught.size / uniq.size) * 100) : 0}%</b><span>complete</span></div>`;
    }

    if (mode === 'owned') {
      const { suggestions, breeding } = planOwnedEntries(
        PF.party,
        PF.boxes,
        caught,
        ctx.dexBySf,
        DEX_BY_I,
        EVO_EDGES,
        PF_DATA.itemsById,
        new Set(PF.bagItems),
        { ...dexPlanOptions, ...(PF.source === 'livesync' ? ctx.liveSync.liveWorld() : undefined) },
        ctx.deps.MOVES,
        new Set(PF.ownedForms),
      );
      const rows = suggestions.filter(
        (row) =>
          !q ||
          [
            row.target.n,
            row.source.n,
            row.location,
            ...row.steps.flatMap((step) => [step.target.n, step.condition, step.itemLocation]),
          ].some((value) => value.toLowerCase().includes(q)),
      );
      const pairs = (dexPlanOptions.breeding ? breeding : []).filter(
        ({ target, parent, partner, item }) =>
          !q ||
          [target.n, parent.entry.n, parent.location, partner?.entry.n, partner?.location, item].some((value) =>
            value?.toLowerCase().includes(q),
          ),
      );
      const wild = new Set<number>();
      for (const [, , , seasons] of zoneDex) {
        for (const season of seasons) {
          for (const id of season) {
            wild.add(id);
          }
        }
      }
      const targets = new Map<number, { target: DexEntry; effort: number; options: string[] }>();
      function offer(target: DexEntry, effort: number, html: string) {
        const group = targets.get(target.i) ?? { target, effort, options: [] };
        if (effort < group.effort) {
          group.effort = effort;
          group.options.unshift(html);
        } else {
          group.options.push(html);
        }
        targets.set(target.i, group);
      }
      for (const row of rows) {
        const arrow = '<span aria-hidden="true" class="icon-[lucide--arrow-right] size-3"></span>';
        const name = row.egg
          ? '🥚 ' + esc(row.target.n)
          : [esc(row.source.n) + ' · Lv ' + row.level, ...row.steps.map((step) => esc(step.target.n))].join(
              ' ' + arrow + ' ',
            );
        const gap = row.gap ? ` (+${row.gap})` : '';
        const methods = row.steps
          .map((step) => esc(step.condition) + (step.itemLocation ? ' · ' + esc(step.itemLocation) : ''))
          .join(' / ');
        const copies = row.copies > 1 ? `<span class="pf-pill">${esc(row.source.n)} ×${row.copies}</span>` : '';
        offer(
          row.target,
          row.effort,
          `<button type="button" class="pf-zrec-row w-full text-left" data-dex="${row.target.i}">` +
            `<span class="pf-zrec-info min-w-0 flex-1"><span class="pf-zrec-name block">${row.shiny ? '✨ ' : ''}${name} ${copies}</span>` +
            `<span class="pf-zrec-sub text-xs text-muted-foreground">${esc(row.location)}${methods ? ' · ' + methods : ''}${gap}</span></span>` +
            '<span class="icon-[lucide--chevron-right] size-4" aria-hidden="true"></span></button>',
        );
      }
      for (const { target, parent, partner, item, itemLocation, removeItem, score, split } of pairs) {
        const parentText = (p: typeof parent) => `${esc(p.entry.n)}${formatGenderChar(p.gender)} · ${esc(p.location)}`;
        const mate = partner
          ? parentText(partner)
          : `<span class="pf-pill is-warn">Ditto · <span>Missing</span></span>`;
        const requirement = item
          ? `<span class="pf-pill ${itemLocation ? 'is-ok' : 'is-warn'}">${removeItem ? '− ' : ''}${esc(item)} ${itemLocation ? esc(itemLocation) : removeItem ? '' : '<span>Missing</span>'}</span>`
          : '';
        const noWild =
          zoneDex.length && !wild.has(target.d)
            ? `<span class="pf-pill">${esc(t('search.cat.location'))} · 0</span>`
            : '';
        offer(
          target,
          score >= 2 ? 102 + score : 6 + score,
          `<button type="button" class="pf-zrec-row w-full text-left" data-dex="${target.i}">
          <span class="pf-zrec-info min-w-0 flex-1">
            <span class="pf-zrec-name flex flex-wrap gap-2 items-center">🥚 <span>Breeding ·</span> ${esc(target.n)} ${split ? '50%' : ''} ${noWild} ${requirement}</span>
            <span class="pf-zrec-sub text-xs text-muted-foreground whitespace-normal">${parentText(parent)} + ${mate}</span>
          </span><span class="icon-[lucide--chevron-right] size-4" aria-hidden="true"></span></button>`,
        );
      }
      const ranked = [...targets.values()].sort((a, b) => a.effort - b.effort || a.target.d - b.target.d);
      const coverage = `<div class="pf-muted">${esc(t('nav.team'))} · ${PF.party.length}/6 · PC · ${Object.values(PF.boxes).reduce((sum, box) => sum + box.mons.length, 0)}</div>`;
      el.innerHTML =
        coverage +
        ranked
          .slice(0, _zrecShowAll ? ranked.length : 40)
          .map(({ target, options }) => {
            const wildText = methodsFor(target);
            const more =
              options.length > 1
                ? `<details><summary class="cursor-pointer">+ ${options.length - 1} · ${esc(target.n)}</summary>${options.slice(1).join('')}</details>`
                : '';
            return `<div class="border-b border-border py-1">${options[0]}${more}${wildText ? `<div class="text-xs text-muted-foreground whitespace-normal">${esc(wildText)}</div>` : ''}</div>`;
          })
          .join('') +
        (!ranked.length && !pairs.length ? `<div class="pf-empty">${esc(t('search.noResults'))}</div>` : '') +
        (ranked.length > 40
          ? `<button type="button" class="pf-zrec-more" onclick="pfToggleZoneRecsAll()">${_zrecShowAll ? '−' : '+'} ${ranked.length - 40}</button>`
          : '');
      return;
    }

    const matches = (z: ZoneRow): boolean =>
      !q ||
      z.name.toLowerCase().includes(q) ||
      z.missing.some((id) => (DEX_BASE_BY_ID.get(id)?.n || '').toLowerCase().includes(q));

    if (mode === 'all' || mode === 'one') {
      let rows = all.filter(matches);
      if (mode === 'one') {
        rows = rows.filter((z) => z.missing.length === 1);
      } else if (hideDone) {
        rows = rows.filter((z) => z.missing.length > 0);
      }
      rows.sort(
        (a, b) =>
          Number(a.missing.length === 0) - Number(b.missing.length === 0) ||
          b.missing.length - a.missing.length ||
          a.name.localeCompare(b.name),
      );
      if (rows.length === 0) {
        el.innerHTML = '<div class="pf-empty">No zones match.</div>';
        return;
      }
      const cap = _zrecShowAll ? rows.length : Math.min(40, rows.length);
      el.innerHTML =
        rows
          .slice(0, cap)
          .map((z) => {
            const pct = Math.round((z.caughtCnt / z.total) * 100);
            const done = z.missing.length === 0;
            return (
              `<div class="pf-zrec-row${done ? ' is-complete' : ''}" role="button" tabindex="0" data-keyboard-action onclick="scrollToAnchor('${esc(z.anc)}')">` +
              `<div class="pf-zrec-main flex items-center gap-[9px] min-w-0 flex-1"><div class="pf-zrec-info min-w-0 flex-1">` +
              `<div class="pf-zrec-name">${esc(z.name)}</div>` +
              `<div class="pf-zrec-sub text-[11.5px] [color:var(--muted,_#64748b)] whitespace-nowrap overflow-hidden text-ellipsis mt-0.5">${z.caughtCnt}/${z.total} caught${
                done
                  ? ''
                  : ` · ${esc(
                      z.missing
                        .slice(0, 3)
                        .map((id) => DEX_BASE_BY_ID.get(id)?.n || '#' + id)
                        .join(', '),
                    )}${z.missing.length > 3 ? '…' : ''}`
              }</div>` +
              `<div class="pf-zrec-bar h-[3px] rounded-full [background:rgba(148,163,184,.22)] mt-1 overflow-hidden"><i style="width:${pct}%"></i></div></div></div>` +
              `<div class="pf-zrec-right"><span class="pf-pill ${done ? 'is-ok' : 'is-warn'}">${done ? 'Done' : `${pct}%`}</span><span class="pf-zrec-chev icon-[lucide--chevron-right] size-3.5 shrink-0" aria-hidden="true"></span></div></div>`
            );
          })
          .join('') +
        (rows.length > 40
          ? `<button type="button" class="pf-zrec-more" onclick="pfToggleZoneRecsAll()">${_zrecShowAll ? 'Show fewer <span class="icon-[lucide--chevron-up] size-3.5 shrink-0" aria-hidden="true"></span>' : `Show all ${rows.length} zones <span class="icon-[lucide--chevron-down] size-3.5 shrink-0" aria-hidden="true"></span>`}</button>`
          : '');
      return;
    }

    const candidates = all.filter((z) => z.missing.length > 0 && matches(z));
    const ranked = q ? candidates.sort((a, b) => b.missing.length - a.missing.length) : planCatchRoute(candidates);
    if (ranked.length === 0) {
      el.innerHTML =
        dexPlanOptions.visited && !q
          ? '<div class="pf-empty">' + esc(t('search.noResults')) + '</div>'
          : q
            ? `<div class="pf-empty">No zones with missing Pokémon match “${esc(q)}”.</div>`
            : '<div class="pf-empty">🎉 Every wild-catchable Pokémon in all 219 zones is already caught!</div>';
      return;
    }
    const maxCap = ranked.length;
    const shown = _zrecShowAll ? ranked.slice(0, maxCap) : ranked.slice(0, 6);
    const rowsHtml = shown
      .map((z, idx) => {
        const possible = new Set<number>();
        for (const species of z.missing) {
          const source = DEX_BASE_BY_ID.get(species);
          if (!source) {
            continue;
          }
          for (const [idx, , , mega] of EVO_EDGES[source.i] ?? []) {
            const target = DEX_BY_I[idx];
            if (target && !mega && !target.m && !caught.has(target.d) && !z.missing.includes(target.d)) {
              possible.add(target.d);
            }
          }
        }
        const sample = z.missing
          .slice(0, _zrecShowAll ? z.missing.length : 4)
          .map((id) => {
            const p = DEX_BASE_BY_ID.get(id);
            return p ? [p.n, details?.(z.eid, sIdx, p)].filter(Boolean).join(' · ') : '#' + id;
          })
          .join(' / ');
        const pct = z.total > 0 ? Math.round((z.caughtCnt / z.total) * 100) : 0;
        return (
          `<div class="pf-zrec-row" role="button" tabindex="0" data-keyboard-action onclick="scrollToAnchor('${esc(z.anc)}')">` +
          `<div class="pf-zrec-main flex items-center gap-[9px] min-w-0 flex-1">` +
          `<span class="pf-zrec-rank">${idx + 1}</span>` +
          `<div class="pf-zrec-info min-w-0 flex-1">` +
          `<div class="pf-zrec-name">${visited.has(z.anc) ? '✓ ' : ''}${esc(z.name)} ${possible.size ? ' · +' + possible.size + ' ?' : ''}</div>` +
          `<div class="pf-zrec-sub text-[11.5px] [color:var(--muted,_#64748b)] whitespace-normal mt-0.5">${esc(sample)}${!_zrecShowAll && z.missing.length > 4 ? '…' : ''}</div>` +
          `<div class="pf-zrec-bar h-[3px] rounded-full [background:rgba(148,163,184,.22)] mt-1 overflow-hidden"><i style="width:${pct}%"></i></div>` +
          `</div>` +
          `</div>` +
          `<div class="pf-zrec-right"><span class="pf-pill is-ok">+${z.missing.length} new</span><span class="pf-zrec-chev icon-[lucide--chevron-right] size-3.5 shrink-0" aria-hidden="true"></span></div>` +
          `</div>`
        );
      })
      .join('');
    const moreBtn =
      maxCap > 6
        ? `<button type="button" class="pf-zrec-more" onclick="pfToggleZoneRecsAll()">${_zrecShowAll ? 'Show top 6 <span class="icon-[lucide--chevron-up] size-3.5 shrink-0" aria-hidden="true"></span>' : `Show top ${maxCap} zones <span class="icon-[lucide--chevron-down] size-3.5 shrink-0" aria-hidden="true"></span>`}</button>`
        : '';
    el.innerHTML = rowsHtml + moreBtn;
  };

  window.pfToggleTrainerDexAll = function pfToggleTrainerDexAll(): void {
    _trdexShowAll = !_trdexShowAll;
    window.pfRenderTrainerDex?.();
  };

  window.pfOpenTrainerDexRow = pfOpenTrainerDexRow;

  let towerLoading = false;
  function renderTower(q: string, hide: boolean) {
    const root = getEl('pf-tower');
    if (!root) {
      return;
    }
    const facilities = getFacilitiesSync();
    if (!facilities && !towerLoading) {
      towerLoading = true;
      void ensureFacilitiesLoaded()
        .then(() => window.pfRenderTrainerDex?.())
        .catch(() => {
          root.textContent = '⚠ Black Tower / White Treehollow';
        })
        .finally(() => {
          towerLoading = false;
        });
    }
    const trainers = facilities?.venues.find((v) => v.id === 'tower')?.trainers ?? [];
    const floors = [1, 1, 1, 1, 1, 2, 3, 2, 3, 4];
    const progress = PF.tower;
    const run = progress?.run;
    const expanded = root.querySelector('details')?.open;
    const venues = [
      { name: 'Black Tower', count: progress?.black, start: 184 },
      { name: 'White Treehollow', count: progress?.white, start: 183 },
    ];
    const body = venues
      .map(({ name, count, start }) => {
        let floor = 0;
        const rows = floors
          .map((size, index) => {
            const first = floor;
            floor += size;
            const done = index < (count ?? 0);
            if (done && hide) {
              return '';
            }
            // Black 2 uses the alternate final trainer for the other city's dungeon.
            const id = index === 9 && start === 183 ? 504 : start + 2 * index;
            const tr = trainers.find((r) => r.id === 'tr-' + id);
            if (!tr) {
              return '';
            }
            const team = tr.mons.map((m) => ({ i: m.i, label: (DEX_BY_I[m.i]?.n ?? '#' + m.i) + ' Lv ' + m.lv }));
            const pool = (facilities?.towerPool ?? []).flatMap(([tid, white, mask, trainer, ids]) => {
              if (white !== Number(start === 183) || !(mask & (1 << index))) {
                return [];
              }
              const label = trainer + ' #' + tid + ' · ' + ids.map((i) => DEX_BY_I[i]?.n ?? '#' + i).join(', ');
              if (q && !name.toLowerCase().includes(q) && !label.toLowerCase().includes(q)) {
                return [];
              }
              return ['<div class="py-1">' + esc(label) + '</div>'];
            });
            const rotation = pool.length
              ? `<details ${q ? 'open' : ''}><summary class="cursor-pointer">${esc(t('search.cat.trainer'))} · ${pool.length}</summary>${pool.join('')}</details>`
              : '';
            if (
              q &&
              !rotation &&
              ![name, tr.name, tr.sub, ...team.map((m) => m.label)].some((v) => v.toLowerCase().includes(q))
            ) {
              return '';
            }
            return `<div class="py-2">${done ? '✓ ' : ''}${index + 1} · F${first + 1}${size > 1 ? '–' + floor : ''} · ${esc(tr.name)}<div class="flex gap-1 flex-wrap">${team.map((m) => `<button type="button" class="pf-btn pf-btn-sm" data-dex="${m.i}">${esc(m.label)}</button>`).join('')}</div>${rotation}</div>`;
          })
          .join('');
        return rows ? '<h4>' + name + ' · ' + (count ?? '?') + '/10</h4>' + rows : '';
      })
      .join('');
    let active = '';
    if (run) {
      let start = 0;
      for (const size of floors) {
        if (run.floor < start + size) {
          active = run.flags
            .slice(0, size)
            .map(
              (bits, i) =>
                'F' + (start + i + 1) + (start + i === run.floor ? ' ●' : '') + ' · ' + popcount(bits) + ' ⚔',
            )
            .join(' / ');
          break;
        }
        start += size;
      }
    }
    // Progress is already in the save. Render the disclosure before its trainer data arrives.
    const pending = !facilities && (!hide || venues.some(({ count }) => (count ?? 0) < floors.length));
    root.innerHTML =
      body || pending
        ? `<details class="py-2" ${expanded || q ? 'open' : ''}><summary class="font-semibold cursor-pointer">Black Tower · ${progress?.black ?? '?'}/10 / White Treehollow · ${progress?.white ?? '?'}/10 ${active}</summary>${body}</details>`
        : '';
  }

  window.pfRenderTrainerDex = function pfRenderTrainerDex(): void {
    const el = getEl('pf-trdex-list');
    if (!el) {
      return;
    }
    const q = (getInputEl('trdex-q')?.value || '').trim().toLowerCase();
    const hideDef = profileChecks['trdex-hide-done'];
    const tier = profileTabs.trainers;
    renderTower(q, hideDef);
    const trainers = getTrainers() || {};
    const tidToBoss = PF_DATA.sync?.tidToBoss || {};
    const wins = new Set((PF.trainerWins || []).map(Number));
    interface TrainerDexRow {
      tid: number;
      name: string;
      boss: boolean;
      done: boolean;
      loc: string;
      loadouts: string | undefined;
      tough: TrainerRec['tough'];
      lesson: string | undefined;
      tier: string;
    }
    const rows: Array<TrainerDexRow> = [];
    let bossDone = 0;
    let bossTotal = 0;
    let defeated = 0;
    for (const [tidStr, tr] of Object.entries(trainers)) {
      const tid = Number(tidStr);
      const bi = tidToBoss[tidStr];
      const key = bi ? `boss:${bi[0]}` : trainerTrackKey(tid);
      const done = wins.has(tid) || Boolean(TRK[key]) || Boolean(TRK[trainerTrackKey(tid)]);
      if (done) {
        defeated++;
      }
      if (bi) {
        bossTotal++;
        if (done) {
          bossDone++;
        }
      }
      rows.push({
        tid,
        name: bi?.[1] || tr?.n || `Trainer #${tid}`,
        boss: Boolean(bi),
        done,
        loc: tr.loc || '',
        loadouts: tr.loadouts,
        tough: tr.tough,
        lesson: tr.lesson,
        tier: tr.tough?.tier || (tr.lesson ? 'specialist' : bi ? 'boss' : 'regular'),
      });
    }
    const total = PF_DATA.totalTrainers || rows.length;
    const pctDone = total ? Math.round((defeated / total) * 100) : 0;
    const kpi = getEl('pf-trdex-kpis');
    if (kpi) {
      kpi.innerHTML =
        `<div class="pf-trdex-kpi-strip grid grid-cols-3 gap-px bg-[var(--border)] border-b border-border">` +
        `<div class="pf-trdex-kpi"><span>Trainers</span><b>${defeated}<small>/${total}</small></b></div>` +
        `<div class="pf-trdex-kpi"><span>Bosses</span><b>${bossDone}<small>/${bossTotal}</small></b></div>` +
        `<div class="pf-trdex-kpi"><span>Complete</span><b>${pctDone}%</b></div>` +
        `</div>` +
        `<div class="h-[3px] w-full bg-[var(--secondary)] overflow-hidden" aria-hidden="true">` +
        `<div class="h-full bg-primary transition-[width] duration-200" style="width:${pctDone}%"></div>` +
        `</div>`;
    }
    let out = rows;
    if (q) {
      out = out.filter((r) =>
        [
          r.name,
          r.loc,
          r.loadouts,
          r.tough?.label,
          r.tough?.title,
          r.tough?.window,
          r.tough?.prize,
          r.tough?.plan,
          r.tough?.tip,
          r.tough?.access,
          r.tough?.rest,
          ...(r.tough?.responses ?? []),
          r.lesson,
        ].some((v) => v?.toLowerCase().includes(q)),
      );
    }
    if (hideDef) {
      out = out.filter((r) => !r.done);
    }
    if (tier !== 'all') {
      out = out.filter((r) => {
        if (tier === 'marked') {
          return Boolean(r.tough);
        }
        if (tier === 'boss') {
          return r.boss;
        }
        return r.tier === tier;
      });
    }
    out.sort((a, b) => ctx.compareTrainerDexRows(a, b));
    if (out.length === 0) {
      el.innerHTML = '<div class="pf-flush-empty">No trainers match.</div>';
      return;
    }
    const cap = _trdexShowAll ? out.length : Math.min(60, out.length);
    el.innerHTML =
      out
        .slice(0, cap)
        .map((r) => {
          const roleBadge = r.tough
            ? `<span class="pf-trdex-role ${r.tough.tier === 'miniboss' ? 'is-miniboss' : 'is-tough'}" title="${esc([r.tough.label, r.tough.title, r.tough.prize, r.tough.access].join(' · '))}">${r.tough.tier === 'miniboss' ? 'Miniboss' : 'Challenge'}</span>`
            : r.lesson
              ? `<span class="pf-trdex-role is-specialist" title="${esc(r.lesson)}">Specialist</span>`
              : r.boss
                ? `<span class="pf-trdex-role is-boss">Boss</span>`
                : '';
          const locText = esc(r.loc || (r.boss ? 'Boss / Rival' : 'Trainer'));
          return (
            `<div class="pf-trdex-row${r.done ? ' is-complete' : ''}" role="button" tabindex="0" data-keyboard-action onclick="pfOpenTrainerDexRow(${r.tid})">` +
            `<div class="pf-trdex-top flex items-center justify-between gap-2 min-w-0 w-full">` +
            `<div class="pf-trdex-id flex items-center gap-1.5 min-w-0 flex-1">` +
            `<span class="pf-trdex-name text-[13px] font-bold text-foreground truncate" title="${esc(r.name)}">${esc(r.name)}</span>` +
            roleBadge +
            `</div>` +
            `<div class="pf-trdex-right flex items-center gap-1.5 shrink-0">` +
            `<span class="pf-trdex-tid hidden sm:inline font-mono text-[10.5px] text-muted-foreground tabular-nums">#${r.tid}</span>` +
            `<span class="pf-trdex-status ${r.done ? 'is-done' : 'is-pending'}">${r.done ? 'Defeated' : 'Pending'}</span>` +
            `<span class="pf-zrec-chev icon-[lucide--chevron-right] size-3.5 shrink-0 text-muted-foreground" aria-hidden="true"></span>` +
            `</div>` +
            `</div>` +
            `<div class="pf-trdex-sub flex items-center justify-between gap-2 min-w-0 w-full text-[11px] text-muted-foreground">` +
            `<span class="truncate" title="${esc(r.loc || '')}">${locText}</span>` +
            `<span class="sm:hidden font-mono text-[10px] text-muted-foreground/80 tabular-nums shrink-0">#${r.tid}</span>` +
            `</div>` +
            `</div>`
          );
        })
        .join('') +
      (out.length > 60
        ? `<button type="button" class="pf-trdex-more" onclick="pfToggleTrainerDexAll()">${_trdexShowAll ? 'Show fewer <span class="icon-[lucide--chevron-up] size-3.5 shrink-0" aria-hidden="true"></span>' : `Show all ${out.length} <span class="icon-[lucide--chevron-down] size-3.5 shrink-0" aria-hidden="true"></span>`}</button>`
        : '');
  };

  window.pfSendCompareToCalc = function pfSendCompareToCalc(): void {
    const p0 = _cmpPicks[0] ? DEX_BY_I[_cmpPicks[0]] : undefined;
    const p1 = _cmpPicks[1] ? DEX_BY_I[_cmpPicks[1]] : undefined;
    if (!p0 || !p1) {
      ctx.pfToast('Select at least 2 Pokémon in the Comparator first.', 'warn');
      return;
    }
    window.calcSetMon?.('a', p0.i);
    window.calcSetMon?.('b', p1.i);
    ctx.calc.setActiveSide('a');
    window.setProfileTab?.('calc');
    ctx.pfToast(`Loaded ${p0.n} vs ${p1.n} into Damage Calculator!`);
  };

  window.pfRenderCompare = function pfRenderCompare(): void {
    const grid = getEl('pf-cmp-grid');
    if (!grid) {
      return;
    }
    const picks: Array<DexEntry> = [];
    for (const id of _cmpPicks) {
      const entry = DEX_BY_I[id];
      if (entry) {
        picks.push(entry);
      }
    }
    const snames = ['HP', 'Atk', 'Def', 'SpA', 'SpD', 'Spe'];
    if (picks.length === 0) {
      grid.innerHTML =
        '<div class="pf-empty col-span-full!">Pick up to 3 Pokémon above to compare base stats, abilities, and type matchups side-by-side.</div>';
      return;
    }
    const maxStats = [0, 1, 2, 3, 4, 5, 6].map((si) => Math.max(...picks.map((p) => p.st?.[si] || 0)));
    grid.innerHTML = picks
      .map((p) => {
        const spr = MON_IMG[p.s] || '';
        const weakIdx: Array<number> = [];
        const resIdx: Array<number> = [];
        for (let ti = 0; ti < TYPES.length; ti++) {
          const row = TYPE_CHART[ti];
          let m = row?.[p.t[0] ?? 0] ?? 1;
          if (p.t.length > 1) {
            m *= row?.[p.t[1] ?? 0] ?? 1;
          }
          if (m >= 2) {
            weakIdx.push(ti);
          } else if (m <= 0.5) {
            resIdx.push(ti);
          }
        }
        const statBars = snames
          .map((sn, si) => {
            const val = p.st?.[si] || 0;
            const isWin = picks.length > 1 && val === maxStats[si];
            const pct = Math.min(100, Math.round((val / 200) * 100));
            return (
              `<div class="pf-cmp-srow${isWin ? ' is-win' : ''}">` +
              `<span class="pf-cmp-slbl font-extrabold text-slate-500">${sn}</span>` +
              `<b class="pf-cmp-sval">${val}</b>` +
              `<span class="pf-cmp-sbar h-[5px] rounded-full [background:rgba(148,163,184,.2)] overflow-hidden"><i style="width:${pct}%"></i></span>` +
              `</div>`
            );
          })
          .join('');
        const bstVal = p.st?.[6] ?? 0;
        const bstWin = picks.length > 1 && bstVal === maxStats[6];
        const abParts: Array<string> = [];
        const rawAbs = p.ab || [];
        let abOutIdx = 0;
        for (let i = 0; i < rawAbs.length; i++) {
          const a = rawAbs[i];
          if (!a || a === '--' || (i === 1 && a === rawAbs[0])) {
            continue;
          }
          const isHa = abOutIdx === 2;
          abParts.push(
            `<b class="clk-inline${isHa ? ' uc-gift-ha' : ''}" data-ab-link="${esc(a.toLowerCase().replaceAll(/[^a-z0-9]/g, ''))}">${isHa ? 'HA: ' : ''}${esc(a)}</b>`,
          );
          abOutIdx++;
        }
        return (
          `<article class="dex-card pf-cmp-card" data-dex="${p.i}" role="button" tabindex="0">` +
          `<div class="dex-card-hdr">` +
          `<div class="dex-nm"><span class="dex-num">#${String(p.d).padStart(3, '0')}</span><span class="uc-gift-sp-nm whitespace-nowrap overflow-hidden text-ellipsis min-w-0">${esc(p.n)}</span></div>` +
          `<div class="dex-card-hdr-r"><div class="dex-card-types">${p.t.map(tpill).join('')}</div></div>` +
          `</div>` +
          `<div class="dex-card-body">` +
          `<img class="dex-spr" src="${spr}" alt="${esc(p.n)}" width="68" height="68" decoding="async">` +
          `<div class="flex-1 min-w-0">` +
          `<div class="dex-cat">${esc(p.ct || 'Pokémon')}</div>` +
          `<div class="dex-abs">${abParts.join(' · ')}</div>` +
          `<div class="pf-cmp-bst${bstWin ? ' is-win' : ''}">BST <b>${bstVal}</b> · ${weakIdx.length} Weak · ${resIdx.length} Res/Imm</div>` +
          `</div>` +
          `</div>` +
          `<div class="pf-cmp-bars flex flex-col gap-1 [padding:7px_11px_4px]">${statBars}</div>` +
          `<div class="pf-cmp-weak-row flex items-center gap-1.5 [padding:4px_11px_7px]"><span class="pf-cmp-wlbl">Weak:</span><div class="pf-cmp-wchips flex flex-wrap gap-[3px]">${weakIdx.length > 0 ? weakIdx.map(tpill).join('') : '<span class="pf-muted">None</span>'}</div></div>` +
          `<div class="dex-card-foot">` +
          `<span class="pf-muted">Click card for full Pokédex sheet</span>` +
          `<span class="dex-card-cta inline-flex items-center gap-0.5">Details <span class="icon-[lucide--chevron-right] size-3.5 shrink-0" aria-hidden="true"></span></span>` +
          `</div>` +
          `</article>`
        );
      })
      .join('');
  };

  function mountCompareCombos(): void {
    [0, 1, 2].forEach((ci, idx) => {
      const host = getEl(`cmp-combo-${ci}`);
      if (host) {
        const defIdx = DEX[idx * 3]?.i || DEX[0]?.i || 1;
        _cmpPicks[ci] = ci === 2 ? 0 : defIdx;
        _cmpCombos[ci] = ctx.pfMountCombo(host, {
          mode: 'species',
          value: _cmpPicks[ci] ? String(_cmpPicks[ci]) : '',
          allowEmpty: ci === 2,
          placeholder: ci === 2 ? 'Slot 3 Pokémon (optional)…' : `Slot ${ci + 1} Pokémon…`,
          onSelect: (pidx) => {
            _cmpPicks[ci] = pidx ? Number(pidx) : 0;
            window.pfRenderCompare?.();
          },
        });
      }
    });
  }

  return {
    mountCompareCombos,
  };
}
