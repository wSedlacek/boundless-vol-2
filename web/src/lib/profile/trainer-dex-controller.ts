import { TYPE_CHART } from '../damage-calc';
import { profileChecks, profileTabs } from '../profile-controls.svelte';
import type { DexEntry, TrainerRec } from '../types';
import { getEl, getInputEl, getSelectEl, trainerTrackKey } from './dom-helpers';
import type { ComboHandle, ProfileRuntimeCtx, TrainerDexController } from './dom-helpers';

export function createTrainerDexController(ctx: ProfileRuntimeCtx): TrainerDexController {
  const { PF_DATA, DEX, DEX_BY_I, MON_IMG, TYPES, TRK, esc, tpill, getTrainers, openTrainerModal, scrollToAnchor } =
    ctx.deps;
  const PF = ctx.pf;
  const DEX_BASE_BY_ID = ctx.dexBaseById;

  let _zrecShowAll = false;
  let _zrecMode = 'missing';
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
    _zrecMode = m === 'all' ? 'all' : 'missing';
    profileTabs.zones = _zrecMode;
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
    const mode = _zrecMode;
    document
      .querySelectorAll<HTMLElement>('.pf-zmode')
      .forEach((b) => b.classList.toggle('active', b.dataset['zmode'] === mode));
    const hideWrap = getEl('zrec-hide-wrap');
    if (hideWrap) {
      hideWrap.hidden = mode !== 'all';
    }
    const caught = ctx.team.pfGetMergedCaughtSet();
    const zoneDex = PF_DATA.zoneDex || [];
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

    const matches = (z: ZoneRow): boolean =>
      !q ||
      z.name.toLowerCase().includes(q) ||
      (mode === 'missing'
        ? z.missing.some((id) => (DEX_BASE_BY_ID.get(id)?.n || '').toLowerCase().includes(q))
        : false);

    if (mode === 'all') {
      let rows = all.filter(matches);
      if (hideDone) {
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

    const ranked = all
      .filter((z) => z.missing.length > 0 && matches(z))
      .sort((a, b) => b.missing.length - a.missing.length);
    if (ranked.length === 0) {
      el.innerHTML = q
        ? `<div class="pf-empty">No zones with missing Pokémon match “${esc(q)}”.</div>`
        : '<div class="pf-empty">🎉 Every wild-catchable Pokémon in all 219 zones is already caught!</div>';
      return;
    }
    const maxCap = Math.min(40, ranked.length);
    const shown = _zrecShowAll ? ranked.slice(0, maxCap) : ranked.slice(0, 6);
    const rowsHtml = shown
      .map((z, idx) => {
        const sample = z.missing
          .slice(0, 4)
          .map((id) => DEX_BASE_BY_ID.get(id)?.n || `#${id}`)
          .join(', ');
        const pct = z.total > 0 ? Math.round((z.caughtCnt / z.total) * 100) : 0;
        return (
          `<div class="pf-zrec-row" role="button" tabindex="0" data-keyboard-action onclick="scrollToAnchor('${esc(z.anc)}')">` +
          `<div class="pf-zrec-main flex items-center gap-[9px] min-w-0 flex-1">` +
          `<span class="pf-zrec-rank">${idx + 1}</span>` +
          `<div class="pf-zrec-info min-w-0 flex-1">` +
          `<div class="pf-zrec-name">${esc(z.name)}</div>` +
          `<div class="pf-zrec-sub text-[11.5px] [color:var(--muted,_#64748b)] whitespace-nowrap overflow-hidden text-ellipsis mt-0.5">${esc(sample)}${z.missing.length > 4 ? '…' : ''}</div>` +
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

  window.pfRenderTrainerDex = function pfRenderTrainerDex(): void {
    const el = getEl('pf-trdex-list');
    if (!el) {
      return;
    }
    const q = (getInputEl('trdex-q')?.value || '').trim().toLowerCase();
    const hideDef = profileChecks['trdex-hide-done'];
    const tier = profileTabs.trainers;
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
