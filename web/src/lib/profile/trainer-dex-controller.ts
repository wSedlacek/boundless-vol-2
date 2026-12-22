import { isElement } from '../dom-guards';
import type { catchDetails } from './catch-details';
import { completionGroups } from './completion';
import { t } from '../i18n';
import { EVO_EDGES } from '../data';
import { formatGenderChar } from './battle-wire';
import { planOwnedEntries } from './dex-planner';
import { dexPlanOptions } from '../profile-controls.svelte';
import type { DexEntry } from '../types';
import type { ZonePlanMode } from './dom-helpers';
import { comparisonState } from '../profile-controls.svelte';
import { getEl } from './dom-helpers';
import type { ComboHandle, ProfileRuntimeCtx, TrainerDexController } from './dom-helpers';

export function createTrainerDexController(ctx: ProfileRuntimeCtx): TrainerDexController {
  const { PF_DATA, DEX, DEX_BY_PERSONAL_INDEX, esc } = ctx.deps;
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
      DEX_BY_PERSONAL_INDEX,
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

  const _cmpPicks: Array<number> = [DEX[0]?.i || 1, DEX[3]?.i || 4, DEX[6]?.i || 7];
  const _cmpCombos: Array<ComboHandle | null> = [null, null, null];

  window.pfSendCompareToCalc = function pfSendCompareToCalc(): void {
    const p0 = _cmpPicks[0] ? DEX_BY_PERSONAL_INDEX[_cmpPicks[0]] : undefined;
    const p1 = _cmpPicks[1] ? DEX_BY_PERSONAL_INDEX[_cmpPicks[1]] : undefined;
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
    comparisonState.picks = _cmpPicks.flatMap((id) => DEX_BY_PERSONAL_INDEX[id] ?? []);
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
          onSelect: (personalIndex) => {
            _cmpPicks[ci] = personalIndex ? Number(personalIndex) : 0;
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
  };
}
