import { isElement } from '../dom-guards';
import type { catchDetails } from './catch-details';
import { completionGroups } from './completion';
import { ensureFacilitiesLoaded, getFacilitiesSync } from '../extras-data';
import { t } from '../i18n';
import { EVO_EDGES } from '../data';
import { formatGenderChar } from './battle-wire';
import { planOwnedEntries } from './dex-planner';
import { dexPlanOptions } from '../profile-controls.svelte';
import type { DexEntry } from '../types';
import { popcount } from './dom-helpers';
import type { ZonePlanMode } from './dom-helpers';
import { comparisonState } from '../profile-controls.svelte';
import { getEl } from './dom-helpers';
import type { ComboHandle, ProfileRuntimeCtx, TrainerDexController } from './dom-helpers';

export function createTrainerDexController(ctx: ProfileRuntimeCtx): TrainerDexController {
  const { PF_DATA, DEX, DEX_BY_I, esc } = ctx.deps;
  const PF = ctx.pf;

  let details: typeof catchDetails | undefined;
  let loading = false;
  let showAll = false;
  let planArgs: [HTMLElement, ZonePlanMode, string, number, boolean] | undefined;

  // Party, breeding and tracker plans need the full profile context, so they render here.
  function renderZonePlan(el: HTMLElement, mode: ZonePlanMode, query: string, sIdx: number, hideDone: boolean): void {
    if (planArgs?.[0] !== el || planArgs[1] !== mode) {
      showAll = false;
    }
    planArgs = [el, mode, query, sIdx, hideDone];
    const q = query.trim().toLowerCase();
    const rerender = () => {
      if (planArgs?.[0].isConnected) {
        renderZonePlan(...planArgs);
      }
    };
    el.onclick = (event) => {
      if (isElement(event.target) && event.target.closest('[data-zone-plan-more]')) {
        showAll = !showAll;
        rerender();
      }
    };
    const caught = ctx.team.pfGetMergedCaughtSet();
    if (mode === 'tracker' || mode === 'last') {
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
      el.innerHTML = rows.join('') || '<div class="pf-empty">0</div>';
      return;
    }
    const zoneDex = PF_DATA.zoneDex || [];
    if (!details && !loading) {
      loading = true;
      void import('./catch-details')
        .then((module) => {
          details = module.catchDetails;
          rerender();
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
      const mate = partner ? parentText(partner) : `<span class="pf-pill is-warn">Ditto · <span>Missing</span></span>`;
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
        .slice(0, showAll ? ranked.length : 40)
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
        ? `<button type="button" class="pf-zrec-more" data-zone-plan-more>${showAll ? '−' : '+'} ${ranked.length - 40}</button>`
        : '');
  }

  let towerLoading = false;
  let towerArgs: [HTMLElement, string, boolean] | undefined;
  function renderTower(root: HTMLElement, q: string, hide: boolean): void {
    towerArgs = [root, q, hide];
    const facilities = getFacilitiesSync();
    if (!facilities && !towerLoading) {
      towerLoading = true;
      void ensureFacilitiesLoaded()
        .then(() => {
          if (towerArgs?.[0].isConnected) {
            renderTower(...towerArgs);
          }
        })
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

  const _cmpPicks: Array<number> = [DEX[0]?.i || 1, DEX[3]?.i || 4, DEX[6]?.i || 7];
  const _cmpCombos: Array<ComboHandle | null> = [null, null, null];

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

  function renderCompare() {
    comparisonState.picks = _cmpPicks.flatMap((id) => DEX_BY_I[id] ?? []);
  }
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
            renderCompare();
          },
        });
      }
    });
  }

  return {
    mountCompareCombos,
    renderCompare,
    renderZonePlan,
    renderTower,
  };
}
