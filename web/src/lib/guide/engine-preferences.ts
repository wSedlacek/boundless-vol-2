import { upgradeEncounterMoves } from './engine-encounter-moves';
import { STORAGE_KEYS, readStored, removeStored, writeStored } from '../storage';
import { aspertia, aspertiaSlot } from './aspertia';
import { syncMachineDirectory } from '../components/guide/machine-directory';
import { zoneExplorer } from '../profile-controls.svelte';
import { canonicalTrainerId, trainerLevel } from '../level-caps-data';
import { upgradeWhereMapLinks } from '../where-map';
import { isHtmlElement, isHtmlInputElement } from '../dom-guards';
import type { Difficulty, Starter, ThemeMode } from '../types';
import { META, MON_IMG, getMapImg, replaceUiEmojisInNode, esc } from '../assets';
import { VOL3_RETILED_MAP_KEYS } from '../vol3-retiled-maps';
import { resetEditionRefSection } from '../legendary-encounters';
import { renderBattleStats } from '../components/guide/stats';
import { battleMon } from './battle-records';
import { trMonsReady, ensureTrMonsLoaded, ensureCoreLoaded, ensureDexIndexLoaded } from '../data';
import { TRK, saveTrk, savePref, appState } from '../state.svelte';
import { createDebouncedFilter, matchesCategoryAndQuery, matchesQuery, normalizeSearchQuery } from './index';
import { syncStarterConfrontationBanners } from './editorial';
import { syncMiniBossStarterV2 } from './editorial-extras';
import { writeGuidePrefSync } from './services';
import { GIFT_CHOICE_KEY, isDifficulty, isHtmlImageElement, isStarter, trainerProgress } from './engine-context';
import type { GuideDomRoot, GuideEngineContext, PreferencesController } from './engine-context';
import {
  _bossScoutingCache,
  _ensureDcCta,
  _refreshBossScoutingBars,
  _trkUiIc,
  getDiffMult,
  getScaledMon,
  initTypeChart,
} from './engine-renderers';
import { syncTrkKey } from './engine-tracker';

function _findViewportAnchor(selector: string): Element | null {
  const vh = window.innerHeight || 800;
  const readingLine = 96;
  const groups = selector
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean);
  // Honor selector priority order (e.g. visible .boss-spread before enclosing .chapter)
  // and pick the visible element closest to the reading line.
  for (const sel of groups) {
    const els = document.querySelectorAll(sel);
    let best: Element | null = null;
    let bestScore = Infinity;
    for (const el of els) {
      const r = el.getBoundingClientRect();
      if (r.width === 0 && r.height === 0) {
        continue;
      }
      if (r.bottom > 80 && r.top < vh) {
        const score =
          r.top <= readingLine && r.bottom >= readingLine
            ? Math.abs(r.top - readingLine) * 0.5
            : Math.abs(r.top - readingLine) + 40;
        if (score < bestScore) {
          bestScore = score;
          best = el;
        }
      }
    }
    if (best) {
      return best;
    }
  }
  return null;
}

function _withZeroScrollShift(anchorEl: Element | null, fn: () => void): void {
  const prevTop = anchorEl ? anchorEl.getBoundingClientRect().top : null;
  fn();
  if (anchorEl && prevTop !== null) {
    const nextTop = anchorEl.getBoundingClientRect().top;
    const delta = Math.round(nextTop - prevTop);
    if (Math.abs(delta) > 0) {
      window.scrollBy({ top: delta, left: 0, behavior: 'instant' });
    }
  }
}

export function previewGiftChoice(optEl: Element | null, idx: number): void {
  const card = optEl ? optEl.closest('.gift-choice-card') : null;
  if (!card) {
    return;
  }
  card.querySelectorAll('.gp-choice-opt').forEach((o) => {
    if (isHtmlElement(o)) {
      o.classList.toggle('previewing', Number(o.dataset['choiceIdx']) === idx);
    }
  });
  card.querySelectorAll('.gp-choice-pane').forEach((p) => {
    if (!isHtmlElement(p)) {
      return;
    }
    const on = Number(p.dataset['choicePane']) === idx;
    p.classList.toggle('active', on);
    p.inert = !on;
    p.setAttribute('aria-hidden', on ? 'false' : 'true');
  });
}

export function switchLocalVar(btn: Element, paneId: string): void {
  const box = btn.closest('.var-switcher');
  if (!box) {
    return;
  }
  box.querySelectorAll('.lvar-btn').forEach((b) => b.classList.remove('active'));
  box.querySelectorAll('.lvar-pane').forEach((p) => p.classList.remove('active'));
  btn.classList.add('active');
  const target = document.getElementById(paneId);
  if (target) {
    target.classList.add('active');
  }
}

export function switchGiftEvo(btn: Element, idx: number): void {
  const box = btn.closest('.gp-evo-box');
  if (!box) {
    return;
  }
  box.querySelectorAll('.gp-evo-tab').forEach((b, i) => b.classList.toggle('active', i === idx));
  box.querySelectorAll('.gp-evo-pane').forEach((p) => {
    if (isHtmlElement(p)) {
      p.classList.toggle('active', Number(p.dataset['ep']) === idx);
    }
  });
}

function syncThemeBtn(): void {
  const btn = document.querySelector('#theme-btn');
  if (!isHtmlElement(btn)) {
    return;
  }
  const mode = document.documentElement.dataset['themeMode'] || 'system';
  const isDark = document.documentElement.dataset['theme'] === 'dark';
  const svgAuto =
    '<svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7"><circle cx="8" cy="8" r="5.5"/><path d="M8 2.5v11A5.5 5.5 0 0 1 8 2.5Z" fill="currentColor"/></svg>';
  const svgDark =
    '<svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M13 9.5A5.5 5.5 0 0 1 6.5 3a5.5 5.5 0 1 0 6.5 6.5Z"/></svg>';
  const svgLight =
    '<svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><circle cx="8" cy="8" r="3"/><path d="M8 1.5v1.5M8 13v1.5M1.5 8H3M13 8h1.5M3.4 3.4l1.1 1.1M11.5 11.5l1.1 1.1M12.6 3.4l-1.1 1.1M4.5 11.5l-1.1 1.1"/></svg>';
  if (mode === 'system') {
    btn.innerHTML = `${svgAuto}<span>Auto</span>`;
    btn.title = `Theme: System (${isDark ? 'Dark' : 'Light'})  -  Click to override`;
  } else if (mode === 'dark') {
    btn.innerHTML = `${svgDark}<span>Dark</span>`;
    btn.title = 'Theme: Dark (saved)  -  Click to switch';
  } else {
    btn.innerHTML = `${svgLight}<span>Light</span>`;
    btn.title = 'Theme: Light (saved)  -  Click to switch';
  }
  btn.setAttribute('aria-pressed', isDark ? 'true' : 'false');
}

function renderGiftChoiceState(card: HTMLElement, chosenVal: string): void {
  const opts = [...card.querySelectorAll('.gp-choice-opt')].filter(isHtmlElement);
  const statusEl = card.querySelector('[data-choice-status]');
  let chosenOpt: HTMLElement | null = null;
  opts.forEach((o) => {
    const val = o.dataset['choiceVal'] || '';
    const nm = o.dataset['choiceNm'] || val;
    const isClaimed = Boolean(chosenVal) && val === chosenVal;
    const isSkipped = Boolean(chosenVal) && val !== chosenVal;
    o.classList.toggle('claimed', isClaimed);
    o.classList.toggle('skipped', isSkipped);
    const ico = o.querySelector('.gp-claim-ico');
    const txt = o.querySelector('.gp-claim-txt');
    const btn = o.querySelector('.gp-claim-btn');
    if (isClaimed) {
      chosenOpt = o;
      // Inherit button text colour (white/dark)  -  never force emerald on the green fill
      if (ico) {
        ico.innerHTML = _trkUiIc('check');
      }
      if (txt) {
        txt.innerHTML = 'Claimed<span class="gp-claim-long"> · In Pokédex</span>';
      }
      if (isHtmlElement(btn)) {
        btn.title = `Click to unclaim ${nm}`;
      }
    } else if (isSkipped) {
      if (ico) {
        ico.textContent = ' - ';
      }
      if (txt) {
        txt.innerHTML = 'Switch<span class="gp-claim-long"> Pick</span>';
      }
      if (isHtmlElement(btn)) {
        btn.title = `Switch your choice to ${nm} (unchecks previous pick)`;
      }
    } else {
      if (ico) {
        ico.innerHTML = _trkUiIc('dot');
      }
      if (txt) {
        txt.innerHTML = `Claim<span class="gp-claim-long"> ${esc(nm)}</span>`;
      }
      if (isHtmlElement(btn)) {
        btn.title = `Claim ${nm} (marks others skipped & adds to Pokédex)`;
      }
    }
  });
  if (isHtmlElement(statusEl)) {
    if (chosenOpt) {
      const chosenNm = (chosenOpt as HTMLElement).dataset['choiceNm'] || '';
      statusEl.innerHTML = `${_trkUiIc('check')} ${esc(chosenNm)}<span class="k-extra"> · In Pokédex</span>`;
      statusEl.title = `Claimed: ${chosenNm} · In Pokédex`;
      statusEl.classList.add('claimed');
    } else {
      statusEl.innerHTML = `${_trkUiIc('dot')} Choose 1<span class="k-extra"> of ${opts.length}</span>`;
      statusEl.title = `Choose 1 of ${opts.length}`;
      statusEl.classList.remove('claimed');
    }
  }
  if (chosenOpt) {
    previewGiftChoice(chosenOpt, Number((chosenOpt as HTMLElement).dataset['choiceIdx']));
  } else {
    card.querySelectorAll('.gp-choice-pane').forEach((p) => {
      if (!isHtmlElement(p)) {
        return;
      }
      const on = p.classList.contains('active');
      p.inert = !on;
      p.setAttribute('aria-hidden', on ? 'false' : 'true');
    });
  }
}

function saveGiftChoices(): void {
  if (Object.keys(appState.giftChoices).length) {
    writeStored(GIFT_CHOICE_KEY, JSON.stringify(appState.giftChoices));
  } else {
    removeStored(GIFT_CHOICE_KEY);
  }
}

export function createPreferencesController(ctx: GuideEngineContext): PreferencesController {
  const pstate = ctx.prefsState;
  function switchSeason(btn: HTMLElement | null | undefined, panelId: string): void {
    const card = btn?.closest?.('.area-card');
    if (!card || !btn) {
      return;
    }
    card.querySelectorAll('.st-btn').forEach((b) => b.classList.remove('active'));
    card.querySelectorAll('.st-panel').forEach((p) => p.classList.remove('active'));
    btn.classList.add('active');
    const target = document.getElementById(panelId);
    if (target) {
      const tpl = target.querySelector<HTMLTemplateElement>(':scope > template.st-tpl');
      if (tpl) {
        const frag = tpl.content.cloneNode(true) as DocumentFragment;
        replaceUiEmojisInNode(frag);
        target.append(frag);
        tpl.remove();
        upgradeEncounterMoves(target);
        upgradeWhereMapLinks(target).catch(() => {});
        ctx.virtualizer.hydrateImgsNow(target);
        ctx.tracker.syncTrkRoot(target);
      }
      target.classList.add('active');
    }
  }
  const _SEASON_KEYS = ['spring', 'summer', 'autumn', 'winter'];

  function applyGuideSeason(root?: GuideDomRoot | null): void {
    if (pstate.guideSeason === null || pstate.guideSeason < 0 || pstate.guideSeason > 3) {
      return;
    }
    const scope = root || document;
    const sStr = String(pstate.guideSeason);
    const sKey = _SEASON_KEYS[pstate.guideSeason];
    scope.querySelectorAll<HTMLElement>(`.area-card.area-seasonal .st-btn[data-season="${sStr}"]`).forEach((btn) => {
      const panel = btn.dataset['panel'];
      if (!btn.classList.contains('active') && panel) {
        switchSeason(btn, panel);
      }
    });
    scope.querySelectorAll<HTMLElement>(`.var-switcher .lvar-btn[data-season-key="${sKey}"]`).forEach((btn) => {
      if (!btn.classList.contains('active')) {
        const m = (btn.getAttribute('onclick') || '').match(/switchLocalVar\(this,'([^']+)'\)/);
        if (m?.[1] && typeof switchLocalVar === 'function') {
          switchLocalVar(btn, m[1]);
        }
      }
    });
  }
  ctx.win.setGuideSeason = function setGuideSeason(seasonIdx: number | string): boolean {
    const s = Number(seasonIdx);
    if (!Number.isFinite(s) || s < 0 || s > 3) {
      return false;
    }
    const changed = pstate.guideSeason !== s;
    pstate.guideSeason = s;
    appState.season = s;
    document.documentElement.dataset['season'] = String(s);
    applyGuideSeason(document);
    if (changed) {
      zoneExplorer.season = String(s);
    }
    return changed;
  };

  const _filterScheduler = createDebouncedFilter(120);
  function _scheduleFilter(key: string | Element, fn: () => void, immediate = false): void {
    _filterScheduler.schedule(key, fn, immediate);
  }

  // Generic Table Search Filter
  function filterTable(inp: HTMLInputElement | null | undefined, tblId: string, immediate = false): void {
    _scheduleFilter(
      `tbl:${tblId}`,
      () => {
        const q = normalizeSearchQuery(inp?.value);
        const tbl = document.getElementById(tblId);
        const rows = tbl ? tbl.querySelectorAll<HTMLElement>('tbody tr') : [];
        rows.forEach((r) => {
          r.style.display = matchesQuery(r.dataset['q'] || r.textContent, q) ? '' : 'none';
        });
      },
      immediate === true,
    );
  }

  // Appendix C PokéMarts & Shops Category + Search Filter (with item match highlighting)

  function setMartCat(btn: HTMLElement, cat: string): void {
    pstate.martCat = cat;
    btn.parentElement?.querySelectorAll('[data-mcat]').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    filterMarts(true);
  }
  function filterMarts(immediate = false): void {
    _scheduleFilter(
      'marts',
      () => {
        const qEl = document.getElementById('mart-q');
        const q = normalizeSearchQuery(isHtmlInputElement(qEl) ? qEl.value : '');
        const hiItem = q.length >= 2;
        document.querySelectorAll<HTMLElement>('#mart-grid .mart-dir-card').forEach((r) => {
          const show = matchesCategoryAndQuery(r.dataset['mcat'], pstate.martCat, r.dataset['q'] || r.textContent, q);
          r.style.display = show ? '' : 'none';
          if (show) {
            r.querySelectorAll<HTMLElement>('.mart-dir-item').forEach((it) => {
              const hit = hiItem && matchesQuery(it.dataset['iq'], q);
              it.classList.toggle('is-match', hit);
            });
          }
        });
      },
      immediate === true,
    );
  }

  // Appendix D Complete Moves Directory Category + Search Filter

  function setMoveCat(btn: HTMLElement, cat: string): void {
    pstate.mvCat = cat;
    btn.parentElement?.querySelectorAll('[data-mvcat]').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    filterMoves(true);
  }
  function filterMoves(immediate = false): void {
    _scheduleFilter(
      'moves',
      () => {
        const qEl = document.getElementById('mv-q');
        const q = normalizeSearchQuery(isHtmlInputElement(qEl) ? qEl.value : '');
        document.querySelectorAll<HTMLElement>('#mv-tbl tbody tr').forEach((r) => {
          r.style.display = matchesCategoryAndQuery(r.dataset['mcat'], pstate.mvCat, r.dataset['q'] || r.textContent, q)
            ? ''
            : 'none';
        });
      },
      immediate === true,
    );
  }

  // Appendix E Legendaries & Gifts Category + Search Filter

  function setLegendCat(btn: HTMLElement, cat: string): void {
    pstate.legCat = cat;
    btn.parentElement?.querySelectorAll('[data-lcat]').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    filterLegends(true);
  }
  function filterLegends(immediate = false): void {
    _scheduleFilter(
      'legends',
      () => {
        const qEl = document.getElementById('leg-q');
        const q = normalizeSearchQuery(isHtmlInputElement(qEl) ? qEl.value : '');
        document.querySelectorAll<HTMLElement>('#leg-grid .dex-card, #leg-grid .leg-dex-card').forEach((r) => {
          r.style.display = matchesCategoryAndQuery(r.dataset['cat'], pstate.legCat, r.dataset['q'] || r.textContent, q)
            ? ''
            : 'none';
        });
      },
      immediate === true,
    );
  }

  function setTradeCat(btn: HTMLElement, cat: string): void {
    pstate.trCat = cat;
    btn.parentElement?.querySelectorAll('[data-tcat]').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    filterTrades(true);
  }
  function filterTrades(immediate = false): void {
    _scheduleFilter(
      'trades',
      () => {
        const qEl = document.getElementById('tr-q');
        const q = normalizeSearchQuery(isHtmlInputElement(qEl) ? qEl.value : '');
        document.querySelectorAll<HTMLElement>('#tr-grid .trc-card').forEach((r) => {
          r.style.display = matchesCategoryAndQuery(r.dataset['tcat'], pstate.trCat, r.dataset['q'] || r.textContent, q)
            ? ''
            : 'none';
        });
      },
      immediate === true,
    );
  }

  function setKeyItemCat(btn: HTMLElement, cat: string): void {
    pstate.kiCat = cat;
    btn.parentElement?.querySelectorAll('[data-kcat]').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    filterKeyItems(true);
  }
  function filterKeyItems(immediate = false): void {
    _scheduleFilter(
      'keyitems',
      () => {
        const qEl = document.getElementById('ki-q');
        const q = normalizeSearchQuery(isHtmlInputElement(qEl) ? qEl.value : '');
        document.querySelectorAll<HTMLElement>('#ki-grid .ki-card').forEach((r) => {
          r.style.display = matchesCategoryAndQuery(r.dataset['kcat'], pstate.kiCat, r.dataset['q'] || r.textContent, q)
            ? ''
            : 'none';
        });
      },
      immediate === true,
    );
  }

  // Interactive 18x18 Type Chart Highlighter
  initTypeChart();

  const _STARTER_META: Record<Exclude<Starter, 'none'>, { label: string; spr: string }> = {
    snivy: { label: 'Snivy', spr: '495_f0' },
    tepig: { label: 'Tepig', spr: '498_f0' },
    oshawott: { label: 'Oshawott', spr: '501_f0' },
  };

  function setTrainerStage(tid: string | number, stage: string): void {
    trainerProgress.set(canonicalTrainerId(Number(tid)), stage);
    applyDiffScaling(document);
    const cur = ctx.modalState.gmHistory.at(-1);
    if (cur?.t === 'tr') {
      ctx.modalState.gmHistory.pop();
      ctx.modalCatalog.openTrainerModal(tid, cur.hi || '', 0, true);
    }
  }
  const _DIFF_ST_LBLS = ['HP', 'Atk', 'Def', 'SpA', 'SpD', 'Spe'] as const;
  function applyDiffScaling(root?: GuideDomRoot): void {
    const scope = root || document;
    const mult = getDiffMult();
    const reunion = appState.edition === 'vol3' && !!scope.querySelector('[data-st-tmk], .sd-card[data-ed-v2-rival]');
    // The static snapshot only contains Vol. II normal stats.
    if (
      !reunion &&
      !trainerProgress.size &&
      mult === 0 &&
      scope !== document &&
      isHtmlElement(scope) &&
      scope.dataset['diffScaled'] !== '1'
    ) {
      return;
    }
    if (scope !== document && isHtmlElement(scope)) {
      scope.dataset['diffScaled'] = mult === 0 ? '0' : '1';
    } else if (scope === document) {
      document.querySelectorAll('section.chapter, section.appendix').forEach((s) => {
        if (isHtmlElement(s)) {
          s.dataset['diffScaled'] = mult === 0 ? '0' : '1';
        }
      });
    }
    scope.querySelectorAll('[data-lv-b]').forEach((el) => {
      if (!isHtmlElement(el)) {
        return;
      }
      const b = Number.parseInt(el.dataset['lvB'] || '', 10);
      const dd = Number.parseInt(el.dataset['lvD'] || '0', 10);
      if (!b) {
        return;
      }
      const tid = Number(el.dataset['lvTid']);
      const diffStr = document.documentElement.dataset['diff'];
      const diffMode: Difficulty = isDifficulty(diffStr) ? diffStr : 'normal';
      const eff = trainerLevel(tid, b, dd, diffMode, trainerProgress.get(canonicalTrainerId(tid)));

      const pre = el.dataset['lvP'] === undefined ? 'Lv ' : el.dataset['lvP'];
      el.textContent = pre + eff;
      el.classList.toggle('lv-boost', mult > 0 && eff > b);
      el.classList.toggle('lv-drop', mult < 0 && eff < b);
    });
    if (!reunion && mult === 0 && !trMonsReady) {
      return;
    }
    if (!trMonsReady) {
      ensureTrMonsLoaded()
        .then(() => {
          applyDiffScaling(scope);
        })
        .catch(() => {});
      return;
    }
    scope.querySelectorAll('[data-st-tmk]').forEach((box) => {
      if (!isHtmlElement(box)) {
        return;
      }
      const stTmk = box.dataset['stTmk'];
      if (box.classList.contains('v2-mc-stats') && !box.classList.contains('v2-rt-stats')) {
        return;
      }
      const raw = stTmk ? battleMon(stTmk) : undefined;
      if (!raw) {
        return;
      }
      const sm = getScaledMon(raw);
      if (box.classList.contains('v2-rt-stats')) {
        if (sm.st?.length >= 6) {
          renderBattleStats(box, sm.st, sm.pi, sm.mi);
          box.dataset['v2Computed'] = '1';
        }
        return;
      }
      const vals = box.querySelectorAll('.ms-val, .mcb-bval');
      const lbls = box.querySelectorAll('.ms-lbl, .mcb-blbl');
      const cells = box.querySelectorAll('.ms-cell, .mcb-bar-row');
      const metas = box.querySelectorAll('.mcb-bmeta');
      let tot = 0;
      for (let i = 0; i < 6; i++) {
        const sv = sm.st[i] ?? 0;
        const evv = sm.ev[i] || 0;
        const bvv = sm.bs[i] || 0;
        const statLbl = _DIFF_ST_LBLS[i] || '';
        tot += sv;
        const valEl = vals[i];
        if (valEl) {
          valEl.textContent = String(sv);
        }
        const isP = i === sm.pi;
        const isM = i === sm.mi;
        const lblEl = lbls[i];
        if (lblEl) {
          lblEl.textContent = statLbl + (isP ? '+' : isM ? '−' : '');
        }
        const cellEl = cells[i];
        if (isHtmlElement(cellEl)) {
          cellEl.classList.toggle('ms-plus', isP);
          cellEl.classList.toggle('ms-minus', isM);
          cellEl.title = `${statLbl}: ${sv} (Base ${bvv}, IV ${sm.iv[i] ?? 0}, EV ${evv})`;
          const subEl = cellEl.querySelector('.ms-ev, .ms-bs');
          if (subEl) {
            subEl.className = evv > 0 ? 'ms-ev' : 'ms-bs';
            subEl.textContent = evv > 0 ? String(evv) : `B${bvv}`;
          }
        }
        const metaEl = metas[i];
        if (metaEl) {
          metaEl.innerHTML = evv > 0 ? `B${bvv} <span class="mcb-ev">+${evv}</span>` : `B${bvv}`;
        }
      }
      const ivSet = new Set(sm.iv || []);
      const ivSum = ivSet.size === 1 ? `${sm.iv[0]} IV` : `IV ${(sm.iv || []).join('/')}`;
      const evTot = (sm.ev || []).reduce((a, b) => a + b, 0);
      const evSum = evTot > 0 ? `${evTot} EV` : '0 EV';
      const natShort = !sm.nat || sm.nat === 'Neutral / Rand' ? 'Neutral' : sm.nat;
      const natEff =
        sm.pi >= 0 && sm.mi >= 0 ? `+${_DIFF_ST_LBLS[sm.pi] || ''} / −${_DIFF_ST_LBLS[sm.mi] || ''}` : 'Neutral (±0%)';
      const meta = box.querySelector('.mcb-sf-meta');
      if (isHtmlElement(meta)) {
        meta.dataset['natEff'] = natEff;
        meta.textContent = `${natEff} · ${tot}`;
      }
      const hdrWrap = box.querySelector('.ms-hdr, .mcb-sec-hdr');
      if (isHtmlElement(hdrWrap)) {
        const bst = (sm.bs || []).reduce((a, b) => a + b, 0);
        hdrWrap.title = `${natShort} · ${ivSum} · ${evSum} · BST ${bst}`;
      }
      const hdrL = box.querySelector('.ms-hdr-l, .mcb-sec-ttl');
      if (hdrL) {
        hdrL.innerHTML = `<b>${esc(natShort)}</b> · ${esc(ivSum)} · ${evSum}`;
      }
    });
    _refreshBossScoutingBars(scope);
  }

  const DIFF_ICON: Record<Difficulty, string> = { challenge: 'flame', easy: 'leaf', normal: 'swords' };
  const DIFF_TONE: Record<Difficulty, string> = {
    challenge: 'ui-ic-amber',
    easy: 'ui-ic-emerald',
    normal: 'ui-ic-red',
  };
  const DIFF_LABEL: Record<Difficulty, string> = { challenge: 'Challenge', easy: 'Easy', normal: 'Normal' };

  function syncDiffBtns(): void {
    const raw = document.documentElement.dataset['diff'];
    const d: Difficulty = raw === 'easy' || raw === 'challenge' ? raw : 'normal';
    document.documentElement.dataset['diff'] = d;
    const ico = document.querySelector('#tb-diff-ico');
    const lbl = document.querySelector('#tb-diff-lbl');
    if (ico) {
      ico.innerHTML = _trkUiIc(DIFF_ICON[d], DIFF_TONE[d]);
    }
    if (lbl) {
      lbl.textContent = DIFF_LABEL[d];
    }
    document.querySelectorAll('.tb-opt-diff[data-diff-opt]').forEach((btn) => {
      if (!isHtmlElement(btn)) {
        return;
      }
      const on = btn.dataset['diffOpt'] === d;
      btn.classList.toggle('active', on);
      btn.setAttribute('aria-checked', on ? 'true' : 'false');
    });
    document.querySelectorAll('.ed-scouting-bar [data-ed-diff]').forEach((btn) => {
      if (!isHtmlElement(btn)) {
        return;
      }
      const on = btn.dataset['edDiff'] === d;
      btn.classList.toggle('active', on);
      btn.setAttribute('aria-checked', on ? 'true' : 'false');
    });
    const diffCards = [...document.querySelectorAll('.diff-card[data-diff-card]')].filter(isHtmlElement);
    const isMobDiff = Boolean(window.matchMedia && window.matchMedia('(max-width: 760px)').matches);
    diffCards.forEach((card) => {
      const on = card.dataset['diffCard'] === d;
      const wasOn = card.classList.contains('active');
      card.classList.toggle('active', on);
      card.setAttribute('aria-checked', on ? 'true' : 'false');
      const cta = card.querySelector('.dc-cta');
      const ctaLbl = _ensureDcCta(cta);
      if (ctaLbl) {
        const idleTxt = isHtmlElement(cta) ? cta.dataset['ctaIdle'] || 'Select' : 'Select';
        ctaLbl.textContent = on ? (isMobDiff ? 'Active' : 'Active Difficulty') : isMobDiff ? 'Select' : idleTxt;
      }
      // Pop the newly selected card  -  don't replay on boot / no-op re-syncs.
      if (on && !wasOn) {
        card.classList.remove('is-confirming');
        // Force restart so rapid re-clicks still animate.
        void card.offsetWidth;
        card.classList.add('is-confirming');
        window.setTimeout(() => {
          card.classList.remove('is-confirming');
        }, 280);
      }
    });
    const mobDet = document.querySelector('#diff-mob-detail');
    if (isHtmlElement(mobDet) && diffCards.length > 0) {
      mobDet.dataset['diffCard'] = d;
      const existingPanes = mobDet.querySelectorAll('.diff-mob-pane[data-diff-pane]');
      if (existingPanes.length === diffCards.length) {
        existingPanes.forEach((pane) => {
          if (!isHtmlElement(pane)) {
            return;
          }
          const on = pane.dataset['diffPane'] === d;
          pane.classList.toggle('active', on);
          pane.setAttribute('aria-hidden', on ? 'false' : 'true');
        });
      } else {
        mobDet.innerHTML = diffCards
          .map((card) => {
            const mode = card.dataset['diffCard'] || 'normal';
            const on = mode === d;
            const parts = ['.dc-pitch', '.dc-specs', '.dc-who'].map((sel) => card.querySelector(sel)?.outerHTML || '');
            return `<div class="diff-mob-pane${on ? ' active' : ''}" data-diff-pane="${mode}" aria-hidden="${on ? 'false' : 'true'}">${parts.join('')}</div>`;
          })
          .join('');
      }
    }
  }
  function setDifficulty(mode: string, anchorEl?: Element | null): void {
    const d: Difficulty = mode === 'easy' || mode === 'challenge' ? mode : 'normal';
    if (document.documentElement.dataset['diff'] === d) {
      return;
    }
    const anchor =
      anchorEl && anchorEl.isConnected
        ? anchorEl
        : _findViewportAnchor('.boss-spread, .milestone-page, .route-spread, .sd-card, .diff-sec, .chapter');
    _withZeroScrollShift(anchor, () => {
      document.documentElement.dataset['diff'] = d;
      appState.diff = d;
      savePref(STORAGE_KEYS.difficulty, d);
      writeGuidePrefSync(STORAGE_KEYS.difficulty, d);
      // Paint card active/CTA transitions first  -  defer the page-wide level rewrite
      // so switching modes doesn't flash the whole guide behind the picker.
      syncDiffBtns();
      if (ctx.win._refreshJourneyBar) {
        ctx.win._refreshJourneyBar();
      }
    });
    requestAnimationFrame(() => {
      const rafAnchor = anchor && anchor.isConnected ? anchor : null;
      _withZeroScrollShift(rafAnchor, () => {
        applyDiffScaling(document);
      });
    });
  }

  function syncStarterBtns(): void {
    const raw = document.documentElement.dataset['starter'];
    const s: Starter = isStarter(raw) ? raw : 'none';
    document.documentElement.dataset['starter'] = s;
    appState.starter = s;
    const ico = document.querySelector('#tb-st-ico');
    const spr = document.querySelector('#tb-st-btn-spr');
    const lbl = document.querySelector('#tb-st-lbl');
    const rst = document.querySelector('#tb-st-reset');
    const meta = s === 'none' ? undefined : (appState.edition === 'vol3' ? aspertia : _STARTER_META)[s];
    if (meta && isHtmlImageElement(spr) && isHtmlElement(ico) && lbl) {
      const u = MON_IMG[meta.spr];
      if (u) {
        spr.src = u;
        spr.alt = meta.label;
        spr.style.display = 'inline-block';
        ico.style.display = 'none';
      } else {
        spr.style.display = 'none';
        ico.style.display = 'inline-flex';
      }
      lbl.textContent = meta.label;
    } else if (isHtmlElement(spr) && isHtmlElement(ico) && lbl) {
      spr.style.display = 'none';
      ico.style.display = 'inline-flex';
      if (!ico.querySelector('svg')) {
        ico.innerHTML =
          '<svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M8 14V7"/><path d="M8 7C8 4 5.5 2.5 2.5 3c0 3 2 4.5 5.5 4Z"/><path d="M8 9c0-3 2.5-4.5 5.5-4 0 3-2 4.5-5.5 4Z"/></svg>';
      }
      lbl.textContent = 'Starter';
    }
    if (isHtmlElement(rst)) {
      rst.style.display = meta ? 'block' : 'none';
    }
    document.querySelectorAll('.tb-opt-st[data-st-opt]').forEach((btn) => {
      if (!isHtmlElement(btn)) {
        return;
      }
      const on = btn.dataset['stOpt'] === s;
      btn.classList.toggle('active', on);
      btn.setAttribute('aria-checked', on ? 'true' : 'false');
    });
    document.querySelectorAll('.stvar-wrap').forEach((wrap) => {
      const emp = wrap.querySelector('.stvar-empty');
      if (isHtmlElement(emp)) {
        const hideEmp = s !== 'none';
        emp.setAttribute('aria-hidden', hideEmp ? 'true' : 'false');
        if ('inert' in emp) {
          emp.inert = hideEmp;
        }
      }
      wrap.querySelectorAll('.stvar-pane').forEach((p) => {
        if (!isHtmlElement(p)) {
          return;
        }
        const active = s !== 'none' && p.classList.contains(`stvar-${s}`);
        p.setAttribute('aria-hidden', active ? 'false' : 'true');
        if ('inert' in p) {
          p.inert = !active;
        }
      });
    });
  }
  function setStarter(st: string, anchorEl?: Element | null, _fromGiftChoice?: boolean): void {
    const s: Starter = isStarter(st) ? st : 'none';
    const anchor = anchorEl || _findViewportAnchor('.gift-choice-card, .stvar-wrap, .sd-card, .mb-card, .chapter');
    _withZeroScrollShift(anchor, () => {
      document.documentElement.dataset['starter'] = s;
      if (appState.edition === 'vol2') {
        saveVol2Starter(s);
      }
      syncStarterBtns();
      syncStarterConfrontationBanners(document, s);
      syncMiniBossStarterV2(document, s);
      if (!_fromGiftChoice) {
        if (appState.edition === 'vol3') {
          const opts = Object.fromEntries(Object.values(aspertia).map((m) => [m.slug, m.spr.split('_')[0] ?? '']));
          selectGift('v3-aspertia', s === 'none' ? '' : aspertia[s].slug, opts, undefined, true);
        } else {
          const card = document.querySelector<HTMLElement>('.gift-choice-card[data-choice-group="unova-starter"]');
          applyGiftChoice(card, s === 'none' ? '' : s, true);
        }
      }
      if (ctx.win._refreshJourneyBar) {
        ctx.win._refreshJourneyBar();
      }
    });
  }

  function selectGift(
    group: string,
    value: string,
    options: Readonly<Record<string, string>>,
    card = document.querySelector<HTMLElement>(`.gift-choice-card[data-choice-group="${CSS.escape(group)}"]`),
    fromStarterSync = false,
  ): void {
    const prevVal = appState.giftChoices[group] || '';
    const nextVal = Object.hasOwn(options, value) ? value : '';
    const trkKey = `gift:choice:${group}`;
    const prevPersonalIndex = options[prevVal];
    if (prevPersonalIndex && prevVal !== nextVal && TRK[`mon:${prevPersonalIndex}`]) {
      const claimedElsewhere = Object.entries(appState.giftChoices).some(
        ([key, choice]) => key !== group && choice === prevVal,
      );
      if (!claimedElsewhere) {
        delete TRK[`mon:${prevPersonalIndex}`];
        syncTrkKey(`mon:${prevPersonalIndex}`);
      }
    }
    if (nextVal) {
      appState.giftChoices[group] = nextVal;
      TRK[trkKey] = 1;
      const nextPersonalIndex = options[nextVal];
      if (nextPersonalIndex) {
        TRK[`mon:${nextPersonalIndex}`] = 1;
        syncTrkKey(`mon:${nextPersonalIndex}`);
      }
    } else {
      delete appState.giftChoices[group];
      delete TRK[trkKey];
    }
    saveGiftChoices();
    saveTrk();
    syncTrkKey(trkKey);
    if (card) {
      renderGiftChoiceState(card, nextVal);
    }
    ctx.tracker.updateTrackerBtn(!fromStarterSync && Boolean(nextVal) ? { userCheck: true } : undefined);
    if (!fromStarterSync && card?.dataset['starterSync'] === '1') {
      setStarter(group === 'v3-aspertia' ? aspertiaSlot(nextVal) : nextVal || 'none', card, true);
    }
  }

  function applyGiftChoice(card: HTMLElement | null, nextVal: string, fromStarterSync?: boolean): void {
    const group = card?.dataset['choiceGroup'];
    if (!card || !group) {
      return;
    }
    const options = Object.fromEntries(
      [...card.querySelectorAll<HTMLElement>('.gp-choice-opt')].map((opt) => [
        opt.dataset['choiceVal'] ?? '',
        opt.dataset['choicePidx'] ?? '',
      ]),
    );
    selectGift(group, nextVal, options, card, fromStarterSync);
  }
  function claimGiftChoice(card: HTMLElement | null, val: string): void {
    if (!card) {
      return;
    }
    const grp = card.dataset['choiceGroup'] || '';
    const cur = appState.giftChoices[grp] || '';
    applyGiftChoice(card, cur === val ? '' : val, false);
  }
  function hydrateGiftChoices(): void {
    const partner = appState.giftChoices['v3-aspertia'];
    if (partner && aspertiaSlot(partner) === 'none') {
      // Retired partners stay caught without claiming a different starter.
      delete appState.giftChoices['v3-aspertia'];
      delete TRK['gift:choice:v3-aspertia'];
      saveGiftChoices();
      saveTrk();
      syncTrkKey('gift:choice:v3-aspertia');
      if (appState.edition === 'vol3') {
        restoreStarter();
      }
    }
    const rawStarter = document.documentElement.dataset['starter'];
    const curStarter = isStarter(rawStarter) && rawStarter !== 'none' ? rawStarter : '';
    document.querySelectorAll('.gift-choice-card').forEach((card) => {
      if (!isHtmlElement(card)) {
        return;
      }
      const grp = card.dataset['choiceGroup'] || '';
      if (grp === (appState.edition === 'vol3' ? 'unova-starter' : 'v3-aspertia')) {
        return;
      }
      let val = appState.giftChoices[grp] || '';
      if (card.dataset['starterSync'] === '1' && grp !== 'v3-aspertia') {
        if (curStarter && curStarter !== val) {
          val = curStarter;
          appState.giftChoices[grp] = val;
          saveGiftChoices();
        } else if (!curStarter && val) {
          document.documentElement.dataset['starter'] = val;
          savePref(STORAGE_KEYS.starter, val);
          syncStarterBtns();
          syncStarterConfrontationBanners(document, val);
          syncMiniBossStarterV2(document, val);
        }
      }
      if (val) {
        const opt = card.querySelector(`.gp-choice-opt[data-choice-val="${CSS.escape(val)}"]`);
        const trkKey = `gift:choice:${grp}`;
        let dirty = false;
        if (!TRK[trkKey]) {
          TRK[trkKey] = 1;
          dirty = true;
        }
        if (isHtmlElement(opt) && opt.dataset['choicePidx'] && !TRK[`mon:${opt.dataset['choicePidx']}`]) {
          TRK[`mon:${opt.dataset['choicePidx']}`] = 1;
          syncTrkKey(`mon:${opt.dataset['choicePidx']}`);
          dirty = true;
        }
        if (dirty) {
          saveTrk();
          syncTrkKey(trkKey);
          ctx.tracker.updateTrackerBtn();
        }
      }
      renderGiftChoiceState(card, val);
    });
  }

  const _themeMql = (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)')) || null;
  function _applyThemeMode(mode: ThemeMode): void {
    const osDark = Boolean(_themeMql && _themeMql.matches);
    const eff: 'dark' | 'light' = mode === 'system' ? (osDark ? 'dark' : 'light') : mode;
    document.documentElement.classList.add('no-trans');
    document.documentElement.dataset['themeMode'] = mode;
    document.documentElement.dataset['theme'] = eff;
    appState.themeMode = mode;
    appState.effectiveTheme = eff;
    const mtc = document.querySelector('#meta-theme-color');
    if (mtc) {
      mtc.setAttribute('content', eff === 'dark' ? '#09090b' : '#eae6dc');
    }
    // Hand the initial inline canvas color back to the theme stylesheet.
    document.documentElement.style.removeProperty('background-color');
    syncThemeBtn();
    if (!ctx.scrollState.isBootHydrating) {
      requestAnimationFrame(() =>
        requestAnimationFrame(() => {
          document.documentElement.classList.remove('no-trans');
        }),
      );
    }
  }
  function toggleTheme(): void {
    const mode = document.documentElement.dataset['themeMode'] || 'system';
    const osDark = Boolean(_themeMql && _themeMql.matches);
    let next: ThemeMode;
    if (mode === 'system') {
      next = osDark ? 'light' : 'dark';
    } else if (mode === 'dark') {
      next = osDark ? 'system' : 'light';
    } else {
      next = osDark ? 'dark' : 'system';
    }
    savePref(STORAGE_KEYS.theme, next);
    _applyThemeMode(next);
  }
  function setThemeMode(mode: string): void {
    const next: ThemeMode = mode === 'dark' || mode === 'light' ? mode : 'system';
    savePref(STORAGE_KEYS.theme, next);
    _applyThemeMode(next);
  }

  function restoreStarter() {
    document.documentElement.dataset['starter'] =
      appState.edition === 'vol3'
        ? aspertiaSlot(appState.giftChoices['v3-aspertia'] ?? '')
        : appState.giftChoices['unova-starter'] || vol2Starter;
    syncStarterBtns();
    syncStarterConfrontationBanners(document, appState.starter);
    syncMiniBossStarterV2(document, appState.starter);
  }

  let vol2Starter = 'none';
  function saveVol2Starter(starter: Starter): void {
    vol2Starter = starter;
    const value = starter === 'none' ? '' : starter;
    savePref(STORAGE_KEYS.starter, value);
    writeGuidePrefSync(STORAGE_KEYS.starter, value);
  }

  function resetGiftChoices(): void {
    appState.giftChoices = {};
    saveGiftChoices();
    saveVol2Starter('none');
    restoreStarter();
    document.querySelectorAll<HTMLElement>('.gift-choice-card').forEach((card) => {
      renderGiftChoiceState(card, '');
      const first = card.querySelector<HTMLElement>('.gp-choice-opt');
      if (first) {
        previewGiftChoice(first, Number(first.dataset['choiceIdx']));
      }
    });
    ctx.win._refreshJourneyBar?.();
  }

  function boot(): void {
    vol2Starter = document.documentElement.dataset['starter'] || 'none';
    window.addEventListener('bb2:edition-change', () => {
      restoreStarter();
      for (const block of document.querySelectorAll<HTMLElement>(
        '.vblock[data-encounter-edition][data-vb-mounted="1"]',
      )) {
        if (block.dataset['encounterEdition'] !== appState.edition) {
          ctx.virtualizer.evictVBlock(block);
          void ctx.virtualizer.mountVBlock(block, { force: true });
        }
      }
      for (const img of document.querySelectorAll<HTMLImageElement>('img[data-map]')) {
        const mk = img.dataset['map'];
        if (mk && VOL3_RETILED_MAP_KEYS.has(mk)) {
          const nextSrc = getMapImg(mk, appState.edition);
          if (nextSrc && img.getAttribute('src') !== nextSrc) {
            img.src = nextSrc;
          }
        }
      }
      const directory = document.getElementById('app-tms');
      if (directory) {
        syncMachineDirectory(directory, appState.edition);
        filterTable(directory.querySelector<HTMLInputElement>('.filter-bar input'), 'tm-tbl', true);
      }
      const editionRefIds = ['app-legends', 'app-megastones', 'app-econ', 'app-tms', 'app-secrets'] as const;
      queueMicrotask(() => {
        for (const refId of editionRefIds) {
          const refChunkUrl = META.refSections.find((sec) => sec.id === refId)?.chunkUrl;
          const refSec = document.getElementById(refId);
          if (resetEditionRefSection(refSec, refChunkUrl) && refSec && !refSec.hidden && appState.view === 'ref') {
            void ctx.scroll.hydrateSection(refSec, { skipAnchor: true, force: true }).catch(() => {});
          }
        }
      });
      _bossScoutingCache.clear();
      void Promise.all([ensureCoreLoaded(), ensureDexIndexLoaded(), ensureTrMonsLoaded()])
        .then(() => applyDiffScaling(document))
        .catch(() => {});
    });
    syncDiffBtns();
    applyDiffScaling(document);
    if (window.matchMedia) {
      const _mqDiff = window.matchMedia('(max-width: 760px)');
      if (_mqDiff.addEventListener) {
        _mqDiff.addEventListener('change', () => {
          syncDiffBtns();
          applyDiffScaling(document);
        });
      }
    }

    try {
      appState.giftChoices = (JSON.parse(readStored(GIFT_CHOICE_KEY) || '{}') as Record<string, string>) || {};
    } catch {
      appState.giftChoices = {};
    }

    restoreStarter();
    hydrateGiftChoices();

    if (_themeMql) {
      const _onOsTheme = (): void => {
        if ((document.documentElement.dataset['themeMode'] || 'system') === 'system') {
          _applyThemeMode('system');
        }
      };
      if (_themeMql.addEventListener) {
        _themeMql.addEventListener('change', _onOsTheme);
      } else if (_themeMql.addListener) {
        _themeMql.addListener(_onOsTheme);
      }
    }
    const initialThemeMode = document.documentElement.dataset['themeMode'];
    _applyThemeMode(initialThemeMode === 'dark' || initialThemeMode === 'light' ? initialThemeMode : 'system');
  }

  return {
    switchSeason,
    applyGuideSeason,
    filterTable,
    setMartCat,
    filterMarts,
    setMoveCat,
    filterMoves,
    setLegendCat,
    filterLegends,
    setTradeCat,
    filterTrades,
    setKeyItemCat,
    filterKeyItems,
    setTrainerStage,
    applyDiffScaling,
    syncDiffBtns,
    setDifficulty,
    syncStarterBtns,
    setStarter,
    saveGiftChoices,
    resetGiftChoices,
    selectGift,
    applyGiftChoice,
    claimGiftChoice,
    hydrateGiftChoices,
    applyThemeMode: _applyThemeMode,
    toggleTheme,
    setThemeMode,
    boot,
  };
}
