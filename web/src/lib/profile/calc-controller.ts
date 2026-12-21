import setupMoves from './setup-moves.json';
import spreadMoves from './spread-moves.json';
import { profileChecks } from '../profile-controls.svelte';
import {
  CALC_ITEMS,
  normKey,
  MOLD_BREAKER_ABS,
  STAT_LABELS,
  switchEntry,
  NATURE_LIST,
  calculateDamage,
  projectedDamage,
  compareSpeeds,
  computeAllRawStats,
  computeEffectiveSpeed,
  findNatureId,
  getNatureMultipliers,
  mapItemNameToCalcKey,
  rankGen5SwitchIn,
} from '../damage-calc';
import type { CalcDamageResult, CalcFieldState, CalcMonSpec, CalcMoveInfo, CalcSideState } from '../damage-calc';
import type { DexEntry } from '../types';
import type { LiveBattleMon } from './battle-wire';
import { formatGenderSuffix } from './battle-wire';
import type { ParsedMon } from './save-parser';
import { getButtonEl, getEl, getSelectEl, toStatTuple, toggleCalcRollsDrawer } from './dom-helpers';
import type { CalcController, CalcEnemySlot, ManualPartyMon, ProfileRuntimeCtx } from './dom-helpers';

const setupMasks: Readonly<Record<number, number>> = setupMoves;
const living = (m: LiveBattleMon) => m.activeSlot >= 0 && m.hp > 0;

function _calcSpec(p: DexEntry, side?: CalcSideState): CalcMonSpec {
  return {
    id: p.d,
    name: p.n,
    types: side?.liveTypes || p.t || [0],
    baseStats: (p.st || [50, 50, 50, 50, 50, 50]).slice(0, 6),
    abilities: p.ab || [],
  };
}

function entryField(field: CalcFieldState, mask: number): CalcFieldState {
  return {
    ...field,
    stealthRock: Boolean(mask & 8),
    stickyWeb: Boolean(mask & 32),
    spikes: (mask >>> 6) & 3,
    toxicSpikes: (mask >>> 8) & 3,
  };
}

function _calcReadField(): CalcFieldState {
  const wVal = (getSelectEl('calc-weather')?.value || '') as CalcFieldState['weather'];
  const tVal = (getSelectEl('calc-terrain')?.value || '') as CalcFieldState['terrain'];
  return {
    weather: wVal,
    terrain: tVal,
    crit: profileChecks['calc-crit'],
    reflect: profileChecks['calc-reflect'],
    lightScreen: profileChecks['calc-lightscreen'],
    spread: profileChecks['calc-doubles'],
    helpingHand: profileChecks['calc-helpinghand'],
    gravity: profileChecks['calc-gravity'],
    trickRoom: profileChecks['calc-tr'],
    stealthRock: profileChecks['calc-sr'],
    tailwindA: profileChecks['calc-twa'],
    tailwindB: profileChecks['calc-twb'],
  };
}

export function createCalcController(ctx: ProfileRuntimeCtx): CalcController {
  const {
    PF_DATA,
    DEX,
    DEX_BY_I,
    DEX_BY_DEXNUM,
    MON_IMG,
    MOVES,
    TYPES,
    esc,
    tpill,
    getTrainerMons,
    getScaledMon,
    setGuideView,
  } = ctx.deps;
  const PF = ctx.pf;
  const DEX_BASE_BY_ID = ctx.dexBaseById;
  const dexLookup = ctx.dexLookup;
  const pfMountCombo = ctx.pfMountCombo;
  const pfToast = ctx.pfToast;
  const pfActiveParty = (): Array<ParsedMon | ManualPartyMon> => ctx.team.pfActiveParty();

  const CALC_COMMON_ABILITIES = [
    'Adaptability',
    'Aerilate',
    'Analytic',
    'Chlorophyll',
    'Dry Skin',
    'Earth Eater',
    'Filter',
    'Flash Fire',
    'Fur Coat',
    'Galvanize',
    'Gorilla Tactics',
    'Guts',
    'Heatproof',
    'Huge Power',
    'Hustle',
    'Ice Scales',
    'Iron Fist',
    'Levitate',
    'Lightning Rod',
    'Marvel Scale',
    'Mega Launcher',
    'Mold Breaker',
    'Motor Drive',
    'Multiscale',
    'Pixilate',
    'Prism Armor',
    'Pure Power',
    'Quick Feet',
    'Reckless',
    'Refrigerate',
    'Sand Force',
    'Sand Rush',
    'Sap Sipper',
    'Scrappy',
    'Shadow Shield',
    'Sheer Force',
    'Slush Rush',
    'Sniper',
    'Solar Power',
    'Solid Rock',
    'Storm Drain',
    'Strong Jaw',
    'Swift Swim',
    'Technician',
    'Teravolt',
    'Thick Fat',
    'Tinted Lens',
    'Tough Claws',
    'Turboblaze',
    'Volt Absorb',
    'Water Absorb',
    'Wonder Guard',
  ];

  function _defaultMovesFor(p: DexEntry | null | undefined): Array<number> {
    const mvs = (p?.ls || [])
      .map((x) => x[1] ?? 0)
      .filter((mid) => Boolean(MOVES[mid] && MOVES[mid][3] > 0))
      .slice(-4);
    return mvs.length > 0 ? mvs : [33];
  }

  function _makeCalcSide(pidx: number, isOffense: boolean): CalcSideState {
    const p = DEX_BY_I[pidx] || DEX[0];
    const mvs = _defaultMovesFor(p);
    const ab = (p?.ab || []).find((a) => a && a !== '--') || '';
    const isSpec = Boolean(p?.st && (p.st[3] ?? 0) > (p.st[1] ?? 0));
    return {
      pidx: p?.i || 1,
      lv: 50,
      nat: 0,
      item: '',
      ab,
      status: '',
      ivs: [31, 31, 31, 31, 31, 31],
      evs: isOffense ? (isSpec ? [0, 0, 0, 252, 0, 252] : [0, 252, 0, 0, 0, 252]) : [0, 0, 0, 0, 0, 0],
      stages: [0, 0, 0, 0, 0, 0],
      moveId: mvs[0] || 33,
      moves: mvs,
      hpPct: 100,
      sourceLabel: '',
    };
  }

  const _defCalcA = DEX_BASE_BY_ID.get(445)?.i || DEX[0]?.i || 1;
  const _defCalcB = DEX_BASE_BY_ID.get(612)?.i || DEX[3]?.i || 4;
  const CALC: { a: CalcSideState; b: CalcSideState; activeSide: 'a' | 'b' } = {
    a: _makeCalcSide(_defCalcA, true),
    b: _makeCalcSide(_defCalcB, false),
    activeSide: 'a', // 'a' = Attacker -> Defender, 'b' = Defender Counter -> Attacker
  };
  let _calcDefaultApplied = false;
  function pauseLive(): void {
    if (!profileChecks['calc-follow']) {
      return;
    }
    profileChecks['calc-follow'] = false;
    for (const side of [CALC.a, CALC.b]) {
      delete side.liveStats;
      delete side.liveHp;
      delete side.liveTypes;
      side.hpPct = Math.ceil(side.hpPct);
      side.sourceLabel = '';
    }
    getEl('calc-live-advice')?.replaceChildren();
  }

  const targets: Readonly<Record<number, number>> = spreadMoves;
  const position = { a: 0, b: 0 };
  function fieldFor(side: 'a' | 'b', moveId = CALC[side].moveId): CalcFieldState {
    const field = _calcReadField();
    if (!profileChecks['calc-follow']) {
      return field;
    }
    const battle = ctx.getActiveBattle();
    const packed = battle?.fieldState ?? 0;
    const target = targets[moveId];
    const allies = battle?.ally?.filter(living).length ?? 0;
    const foes = battle?.foe?.filter(living).length ?? 0;
    const hits = target === 5 ? (side === 'a' ? foes : allies) : allies + foes - 1;
    const defending = packed >>> (side === 'a' ? 14 : 4);
    return {
      ...field,
      doubles: battle?.style === 'double',
      spread: battle?.style === 'double' && Boolean(target) && hits > 1,
      reflect: Boolean(defending & 1),
      lightScreen: Boolean(defending & 2),
      auroraVeil: Boolean(defending & 16),
      tailwindA: side === 'a' ? field.tailwindA : field.tailwindB,
      tailwindB: side === 'a' ? field.tailwindB : field.tailwindA,
    };
  }

  function liveSide(m: LiveBattleMon, previous?: CalcSideState): CalcSideState | null {
    const p = dexLookup(m.species, m.form);
    if (!p || m.hp <= 0 || m.maxHp <= 0 || m.egg) {
      return null;
    }
    const moves = m.moves.filter((id, i) => MOVES[id] && m.pp[i] !== 0);
    if (!moves.length && m.moves.some((id) => id > 0) && m.moves.every((id, i) => !id || m.pp[i] === 0)) {
      moves.push(165);
    }
    const status: Array<CalcSideState['status']> = ['', 'par', 'slp', 'frz', 'brn', 'psn', 'tox'];
    const side: CalcSideState = {
      pidx: p.i,
      lv: m.level,
      nat: m.nature ?? 0,
      item: ctx.getActiveBattle()?.magicRoom ? '' : mapItemNameToCalcKey(PF_DATA.itemsById?.[m.heldItem]?.[0] ?? ''),
      ab: m.ability === null ? '' : (PF_DATA.abilities?.[m.ability] ?? ''),
      status: status[m.status] ?? '',
      ivs: toStatTuple(m.ivs, 31),
      evs: toStatTuple(m.evs, 0),
      stages: toStatTuple([0, ...m.stages.slice(0, 5)], 0),
      moves,
      moveId:
        previous?.pidx === p.i && moves.includes(previous.moveId)
          ? previous.moveId
          : (moves.find((id) => (MOVES[id]?.[3] ?? 0) > 0) ?? moves[0] ?? 0),
      hpPct: (100 * m.hp) / m.maxHp,
      liveHp: m.hp,
      sourceLabel: 'LiveSync · ' + m.hp + '/' + m.maxHp + ' HP · ' + m.pp.join('/') + ' PP',
    };
    if (m.stats.length === 5 && m.stats.every((n) => n > 0)) {
      side.liveStats = toStatTuple([m.maxHp, ...m.stats], 0);
      if (ctx.getActiveBattle()?.wonderRoom) {
        [side.liveStats[2], side.liveStats[4]] = [side.liveStats[4], side.liveStats[2]];
      }
    }
    if (m.types.length) {
      side.liveTypes = m.types;
    }
    return side;
  }

  window.calcFollow = (on) => {
    if (!on) {
      pauseLive();
      calcRenderBoth();
      return;
    }
    profileChecks['calc-follow'] = true;
    syncBattle();
  };

  function effects(label: string, mask: number) {
    const values = [115, 113, 366, 446, 694, 564, 191, 390].flatMap((id, i) => {
      const layers = i < 6 ? (mask >>> i) & 1 : (mask >>> (i === 6 ? 6 : 8)) & 3;
      return layers ? [(MOVES[id]?.[0] ?? '#' + id) + (layers > 1 ? ' ×' + layers : '')] : [];
    });
    return values.length ? label + ' · ' + values.join(', ') : '';
  }

  function syncBattle(): boolean {
    if (!profileChecks['calc-follow']) {
      return false;
    }
    const battle = ctx.getActiveBattle();
    const advice = getEl('calc-live-advice');
    if (!advice) {
      return false;
    }
    const allies = battle?.ally?.filter((m) => living(m) && !m.isPartner) ?? [];
    const foes = battle?.foe?.filter(living) ?? [];
    const ally = allies.find((m) => m.activeSlot === position.a) ?? allies[0];
    const foe = foes.find((m) => m.activeSlot === position.b) ?? foes[0];
    const a = ally && liveSide(ally, CALC.a);
    const b = foe && liveSide(foe, CALC.b);
    if (!battle || !a || !b || !ally || !foe) {
      if (CALC.a.liveHp !== undefined) {
        pauseLive();
        calcRenderBoth();
        profileChecks['calc-follow'] = true;
      }
      advice.textContent = 'LiveSync · …';
      return false;
    }
    CALC.a = a;
    CALC.b = b;
    const packed = battle.fieldState ?? 0;
    const weather = getSelectEl('calc-weather');
    const terrain = getSelectEl('calc-terrain');
    if (weather) {
      weather.value = ['', 'sun', 'rain', 'hail', 'sand'][battle.weather ?? 0] ?? '';
    }
    if (terrain) {
      terrain.value = ['', 'electric', 'grassy', 'misty', 'psychic'][packed & 15] ?? '';
    }
    Object.assign(profileChecks, {
      'calc-tr': Boolean(battle.trickRoom),
      'calc-gravity': Boolean(battle.gravity),
      'calc-reflect': Boolean(packed & (1 << 14)),
      'calc-lightscreen': Boolean(packed & (2 << 14)),
      'calc-twa': Boolean(packed & (4 << 4)),
      'calc-twb': Boolean(packed & (4 << 14)),
      'calc-sr': false,
      'calc-crit': false,
      'calc-doubles': false,
      'calc-helpinghand': false,
    });
    if (!CALC[CALC.activeSide].moveId) {
      CALC.activeSide = a.moveId ? 'a' : 'b';
    }
    calcRenderBoth();
    advice.textContent = [
      battle.style,
      packed ? effects('A', packed >>> 4) : 'Terrain / Screens / Hazards ?',
      packed ? effects('B', packed >>> 14) : '',
      battle.magicRoom ? 'Magic Room' : '',
      battle.wonderRoom ? 'Wonder Room' : '',
    ]
      .filter(Boolean)
      .join(' · ');
    for (const key of ['a', 'b'] as const) {
      const active = key === 'a' ? allies : foes;
      if (active.length < 2) {
        continue;
      }
      for (const mon of active) {
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'pf-btn pf-btn-sm';
        button.textContent = key.toUpperCase() + ' · ' + (dexLookup(mon.species, mon.form)?.n ?? '#' + mon.species);
        button.disabled = mon === (key === 'a' ? ally : foe);
        button.onclick = () => {
          position[key] = mon.activeSlot;
          syncBattle();
        };
        advice.append(button);
      }
    }
    if (battle.style === 'single') {
      renderBench(advice, battle.ally ?? [], a, b, packed);
      const player = DEX_BY_I[a.pidx];
      if (packed && player) {
        const reserves = (battle.foe ?? []).flatMap((m) => {
          if (m.activeSlot >= 0 || !m.hasFullDetails) {
            return [];
          }
          const side = liveSide(m);
          const p = side && DEX_BY_I[side.pidx];
          if (!side || !p || !side.moves.length) {
            return [];
          }
          const moves = side.moves.flatMap((id) => _calcMoveInfo(id) ?? []);
          return [{ side, mon: _calcSpec(p, side), moves, pidx: p.i }];
        });
        if (reserves.length) {
          const enemyField = fieldFor('b');
          const ranks = rankGen5SwitchIn(
            _calcSpec(player, a),
            a,
            reserves,
            entryField(
              { ...enemyField, tailwindA: enemyField.tailwindB, tailwindB: enemyField.tailwindA },
              packed >>> 14,
            ),
          );
          advice.append(' · B ≈ ' + ranks.map((r) => r.name + ' (' + r.rankScore + ')').join(' · '));
        }
      }
    }
    return true;
  }
  function hits(atk: CalcSideState, def: CalcSideState, key: 'a' | 'b') {
    const attacker = DEX_BY_I[atk.pidx];
    const defender = DEX_BY_I[def.pidx];
    if (!attacker || !defender) {
      return [];
    }
    return atk.moves
      .flatMap((id) => {
        const move = _calcMoveInfo(id);
        if (!move || move.cat === 0) {
          return [];
        }
        const result = calculateDamage(
          _calcSpec(attacker, atk),
          atk,
          _calcSpec(defender, def),
          def,
          move,
          fieldFor(key, id),
        );
        const { lo, hi } = projectedDamage(result);
        const range = lo === hi ? String(lo) : lo + '–' + hi;
        const label = [move.name, range + ' HP', result.survival].filter(Boolean).join(' ');
        return [{ name: move.name, label, priority: Number(MOVES[id]?.[9]) > 0, lo, hi }];
      })
      .sort((x, y) => y.hi - x.hi);
  }

  window.calcBench = (slot) => {
    const m = ctx.getActiveBattle()?.ally?.find((x) => x.slot === slot && x.activeSlot < 0 && !x.isPartner);
    const side = m && liveSide(m);
    if (side) {
      CALC.a = side;
      pauseLive();
      calcRenderBoth();
    }
  };

  function renderBench(
    el: HTMLElement,
    party: Array<LiveBattleMon>,
    a: CalcSideState,
    b: CalcSideState,
    packed: number,
  ) {
    const threats = hits(b, a, 'b');
    const shown = threats.filter((hit, i) => i === 0 || hit.priority || hit.hi >= (a.liveHp ?? 1));
    el.append(
      shown
        .map((h) => [h.label, h.priority ? '↑' : '', h.hi >= (a.liveHp ?? 1) ? 'KO?' : ''].filter(Boolean).join(' '))
        .join(' · '),
    );
    const response = hits(a, b, 'a')[0];
    if (response) {
      el.append(' · A · ' + response.label);
    }
    // The stream lacks the AI's revealed-move memory. Show useful boosts without assigning probabilities.
    const ability = normKey(b.ab);
    const unaware = normKey(a.ab) === 'unaware' && !MOLD_BREAKER_ABS.has(ability);
    if (ability !== 'contrary' && !threats.some((h) => h.lo >= (a.liveHp ?? Infinity))) {
      for (const id of b.moves) {
        const mask = setupMasks[id];
        if (!mask) {
          continue;
        }
        const useful = STAT_LABELS.filter((_, i) => mask & (1 << i) && (b.stages[i] ?? 0) < 6 && (!unaware || i === 5));
        if (useful.length) {
          el.append(' · B · ' + MOVES[id]?.[0] + ' ? · +' + useful.join(' / +'));
        }
      }
    }
    if (!packed || !threats.length) {
      return;
    }
    const mask = packed >>> 4;
    const rows = party.flatMap((m) => {
      if (m.activeSlot >= 0 || m.isPartner) {
        return [];
      }
      const side = liveSide(m);
      if (!side) {
        return [];
      }
      const candidate = DEX_BY_I[side.pidx];
      const enemy = DEX_BY_I[b.pidx];
      if (!candidate || !enemy) {
        return [];
      }
      const spec = _calcSpec(candidate, side);
      const { chip, remaining: afterEntry, next } = switchEntry(spec, side, entryField(fieldFor('a'), mask));
      if (afterEntry <= 0) {
        return [];
      }
      Object.assign(side, next);
      const hit = hits(b, side, 'b')[0];
      if (!hit) {
        return [];
      }
      const remaining = afterEntry - hit.hi;
      const best = hits(side, b, 'a')[0];
      const speeds = compareSpeeds(spec, side, _calcSpec(enemy, b), b, fieldFor('a'));
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'pf-btn pf-btn-sm';
      button.onclick = () => window.calcBench?.(m.slot);
      button.textContent = [
        spec.name,
        m.hp + ' − ' + chip + ' − ' + hit.hi + ' = ' + remaining + ' HP',
        hit.name,
        'Spe ' + speeds.speA + '/' + speeds.speB,
        best?.label ?? '',
      ]
        .filter(Boolean)
        .join(' · ');
      return [{ button, score: remaining / m.maxHp }];
    });
    for (const row of rows.sort((x, y) => y.score - x.score)) {
      el.append(row.button);
    }
  }

  const _calcStatsOpen: { a: boolean | null; b: boolean | null } = { a: null, b: null };

  function _isStatsOpen(sideKey: 'a' | 'b'): boolean {
    const cur = _calcStatsOpen[sideKey];
    if (cur !== null) {
      return cur;
    }
    return typeof window === 'undefined' ? true : window.innerWidth > 720;
  }

  function _applySmartDefaultCalcAttacker(): boolean {
    if (_calcDefaultApplied || CALC.a.sourceLabel) {
      return false;
    }
    const hasPlanner = Boolean(PF.manualParty && PF.manualParty.length > 0);
    const hasSynced = Boolean(PF.party && PF.party.length > 0);
    const leadMon = hasPlanner ? PF.manualParty[0] : hasSynced ? PF.party[0] : undefined;
    if (!leadMon) {
      return false;
    }
    const p = dexLookup(leadMon.species, leadMon.form);
    if (!p) {
      return false;
    }
    const itemsById = PF_DATA.itemsById || {};
    const abilities = PF_DATA.abilities || [];
    const itemInfo = leadMon.heldItem ? itemsById[String(leadMon.heldItem)] : null;
    const abNm =
      (leadMon.ability !== null && leadMon.ability !== undefined && abilities[leadMon.ability]) ||
      (p.ab || []).find((a) => a && a !== '--') ||
      '';
    const mvs = (leadMon.moves || []).filter((mid) => Boolean(MOVES[mid] && MOVES[mid][3] > 0));
    const curHp = leadMon.hp ?? 0;
    const curMaxHp = leadMon.maxHp ?? 0;
    CALC.a = {
      pidx: p.i,
      lv: leadMon.level || 50,
      nat: leadMon.nature === null || leadMon.nature === undefined ? 0 : Number(leadMon.nature),
      item: itemInfo ? mapItemNameToCalcKey(itemInfo[0]) : '',
      ab: abNm,
      status: '',
      ivs: toStatTuple(leadMon.ivs, 31),
      evs: toStatTuple(leadMon.evs, 0),
      stages: [0, 0, 0, 0, 0, 0],
      moves: mvs.length > 0 ? mvs.slice(0, 4) : _defaultMovesFor(p),
      moveId: mvs[0] || _defaultMovesFor(p)[0] || 33,
      hpPct: curMaxHp > 0 && curHp > 0 ? Math.max(1, Math.min(100, Math.round((curHp / curMaxHp) * 100))) : 100,
      sourceLabel: hasPlanner ? 'Planner Slot 1' : 'Party Slot 1',
    };
    _calcDefaultApplied = true;
    return true;
  }
  _applySmartDefaultCalcAttacker();
  let _lastCalcSummary = '';

  function _findMegaAlternates(p: DexEntry | null | undefined): Array<DexEntry> {
    if (!p || !DEX_BY_DEXNUM) {
      return [];
    }
    const list = DEX_BY_DEXNUM[p.d] || [];
    return list.filter((x) =>
      Boolean(x && x.i !== p.i && (x.m || /Mega|Primal|G-Max|Gigantamax/i.test(x.n || '') || (x.f ?? 0) === 0)),
    );
  }

  let _calcEnemyLabel = '';
  let _calcEnemyTeam: Array<CalcEnemySlot> = [];
  let _calcActiveEnemyIdx = 0;

  function calcRenderAiSwitchIn(): void {
    const panel = getEl('calc-ai-panel');
    const toggleBtn = getButtonEl('calc-ai-toggle');
    if (toggleBtn) {
      const alive = _calcEnemyTeam.filter((x) => !x.fainted).length;
      toggleBtn.innerHTML = `<svg class="ui-ic text-muted-foreground" aria-hidden="true"><use href="#ic-target"/></svg> Switch estimate${_calcEnemyTeam.length > 0 ? ` (${alive}/${_calcEnemyTeam.length})` : ''}`;
    }
    if (!panel) {
      return;
    }
    if (_calcEnemyTeam.length === 0) {
      panel.innerHTML = `<div class="calc-ai-empty">Load any Story Boss, Gym Leader, Elite Four, or Battle Facility trainer via <b>Load Boss…</b> (or Reference / Battle Facilities) to rank the <b>Gen 5 B2W2 Post-KO Switch estimate</b> order.</div>`;
      return;
    }
    const field = _calcReadField();
    const pa = DEX_BY_I[CALC.a.pidx] || DEX[0];
    if (!pa) {
      return;
    }
    const ranked = rankGen5SwitchIn(
      _calcSpec(pa),
      CALC.a,
      _calcEnemyTeam.map((s, idx) => {
        const sp = DEX_BY_I[s.pidx] || pa;
        const mvs = (s.moves || []).map(_calcMoveInfo).filter((mv): mv is CalcMoveInfo => mv !== null);
        return {
          mon: _calcSpec(sp),
          side: {
            pidx: s.pidx,
            lv: s.lv || 50,
            nat: s.nat || 0,
            item: mapItemNameToCalcKey(s.item),
            ab: s.ability || '',
            status: '' as const,
            ivs: toStatTuple(s.ivs, 31),
            evs: toStatTuple(s.evs, 0),
            stages: [0, 0, 0, 0, 0, 0] as [number, number, number, number, number, number],
            moveId: s.moves?.[0] || 33,
            moves: s.moves || [33],
            hpPct: 100,
          },
          moves: mvs,
          pidx: s.pidx,
          fainted: Boolean(s.fainted),
          active: idx === _calcActiveEnemyIdx,
        };
      }),
      field,
    );
    const nextPick = ranked.find((r) => !r.fainted && !r.active);
    const rows = ranked
      .map((r, ri) => {
        const p = DEX_BY_I[r.pidx];
        const spr = p ? MON_IMG[p.s] || '' : '';
        const isNext = Boolean(nextPick && nextPick.slotIndex === r.slotIndex);
        const badge = r.fainted
          ? '<span class="calc-ai-badge is-ko">KO</span>'
          : r.active
            ? '<span class="calc-ai-badge is-active">Active</span>'
            : isNext
              ? '<span class="calc-ai-badge is-next">Next In</span>'
              : `<span class="calc-ai-badge">#${ri + 1}</span>`;
        const speTag = r.speedTie ? 'Tie' : r.enemyFaster ? `Faster (${r.enemySpe})` : `Slower (${r.enemySpe})`;
        return (
          `<div class="calc-ai-row${isNext ? ' is-next' : ''}${r.active ? ' is-active' : ''}${r.fainted ? ' is-fainted' : ''}">` +
          `<img src="${spr}" alt="" width="34" height="34">` +
          `<div class="calc-ai-info flex-1 min-w-0">` +
          `<div class="calc-ai-nm"><b>${esc(r.name)}</b> <span class="calc-ai-lv">Lv ${r.level}</span> ${badge}</div>` +
          `<div class="calc-ai-sub">AI <b>${r.rankScore}</b> · <b>${esc(r.bestMoveName)}</b> (${r.bestMoveEff}× · ${r.loPct}–${r.hiPct}% · ${esc(r.koVerdict)}) · ${speTag}</div>` +
          `</div>` +
          `<div class="pf-row shrink-0! gap-1!">` +
          `<button type="button" class="pf-btn pf-btn-sm calc-ai-btn" onclick="calcSelectEnemySlot(${r.slotIndex})">Target</button>` +
          `<button type="button" class="pf-btn pf-btn-sm calc-ai-btn${r.fainted ? '' : ' is-ko-btn'}" onclick="calcToggleEnemyKo(${r.slotIndex})">${r.fainted ? 'Revive' : 'KO'}</button>` +
          `</div>` +
          `</div>`
        );
      })
      .join('');
    panel.innerHTML =
      `<div class="calc-ai-hdr">` +
      `<span><b>${esc(_calcEnemyLabel)}</b> · ${_calcEnemyTeam.filter((x) => !x.fainted).length}/${_calcEnemyTeam.length} alive · Approximate switch ranking by power and typing</span>` +
      `<button type="button" class="pf-btn pf-btn-sm calc-ai-btn" onclick="calcResetEnemyKos()">Reset KOs</button>` +
      `</div>` +
      `<div class="calc-ai-list">${rows}</div>`;
  }

  function calcLoadEnemyTeam(label: string, slots: Array<CalcEnemySlot>, selectIdx?: number): void {
    pauseLive();
    _calcEnemyLabel = label || 'Enemy Roster';
    _calcEnemyTeam = (slots || []).map((s) => Object.assign({ fainted: false }, s));
    _calcActiveEnemyIdx = Math.max(0, Math.min(_calcEnemyTeam.length - 1, selectIdx || 0));
    const s = _calcEnemyTeam[_calcActiveEnemyIdx];
    if (s) {
      const p = DEX_BY_I[s.pidx] || DEX[0];
      if (p) {
        const mvs = (s.moves || []).filter((mid) => Boolean(MOVES[mid] && MOVES[mid][3] > 0));
        CALC.b = {
          pidx: p.i,
          lv: s.lv || 50,
          nat: s.nat || 0,
          item: mapItemNameToCalcKey(s.item),
          ab: s.ability || (p.ab || []).find((a) => a && a !== '--') || '',
          status: '',
          ivs: toStatTuple(s.ivs, 31),
          evs: toStatTuple(s.evs, 0),
          stages: [0, 0, 0, 0, 0, 0],
          moves: mvs.length > 0 ? mvs.slice(0, 4) : _defaultMovesFor(p),
          moveId: mvs[0] || _defaultMovesFor(p)[0] || 33,
          hpPct: 100,
          sourceLabel: _calcEnemyLabel,
        };
      }
    }
    const pt = pfActiveParty();
    if (pt.length > 0 && !CALC.a.sourceLabel) {
      window.calcLoadPartyTo?.('a', 0);
    }
    const drawer = getEl('calc-ai-drawer');
    const toggleBtn = getButtonEl('calc-ai-toggle');
    if (drawer && _calcEnemyTeam.length > 1) {
      drawer.hidden = false;
      if (toggleBtn) {
        toggleBtn.setAttribute('aria-expanded', 'true');
      }
    }
    calcRenderBoth();
  }

  window.calcToggleAiDrawer = function calcToggleAiDrawer(): void {
    const drawer = getEl('calc-ai-drawer');
    const btn = getButtonEl('calc-ai-toggle');
    if (!drawer) {
      return;
    }
    const open = drawer.hidden;
    drawer.hidden = !open;
    if (btn) {
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    }
    if (open) {
      calcRenderAiSwitchIn();
    }
  };
  window.calcSelectEnemySlot = function calcSelectEnemySlot(idx: number): void {
    pauseLive();
    const s = _calcEnemyTeam[idx];
    if (!s) {
      return;
    }
    _calcActiveEnemyIdx = idx;
    const p = DEX_BY_I[s.pidx] || DEX[0];
    if (!p) {
      return;
    }
    const mvs = (s.moves || []).filter((mid) => Boolean(MOVES[mid] && MOVES[mid][3] > 0));
    CALC.b = {
      pidx: p.i,
      lv: s.lv || 50,
      nat: s.nat || 0,
      item: mapItemNameToCalcKey(s.item),
      ab: s.ability || (p.ab || []).find((a) => a && a !== '--') || '',
      status: '',
      ivs: toStatTuple(s.ivs, 31),
      evs: toStatTuple(s.evs, 0),
      stages: [0, 0, 0, 0, 0, 0],
      moves: mvs.length > 0 ? mvs.slice(0, 4) : _defaultMovesFor(p),
      moveId: mvs[0] || _defaultMovesFor(p)[0] || 33,
      hpPct: 100,
      sourceLabel: _calcEnemyLabel,
    };
    calcRenderBoth();
  };
  window.calcToggleEnemyKo = function calcToggleEnemyKo(idx: number): void {
    const slot = _calcEnemyTeam[idx];
    if (!slot) {
      return;
    }
    slot.fainted = !slot.fainted;
    calcRenderAiSwitchIn();
  };

  const _calcLogLines: Array<string> = [];
  let _calcLogLast = '';
  function calcAppendFightLog(pa: DexEntry, pb: DexEntry, mInfo: CalcMoveInfo, res: CalcDamageResult): void {
    const el = getEl('calc-fight-log');
    if (!el) {
      return;
    }
    const mods: Array<string> = [];
    if (!res.isStatus && !res.immune) {
      mods.push(`${res.eff}× type`);
      if (res.stab) {
        mods.push(res.stabMult + '× STAB');
      }
      (res.modifiers || []).forEach((m) => mods.push(m));
    }
    const dmg = res.immune ? 'immune' : res.isStatus ? 'status' : `${res.loPct}–${res.hiPct}% (${res.lo}–${res.hi} HP)`;
    const line = `${pa.n} ${mInfo.name} vs ${pb.n}: ${dmg} · ${res.koVerdict}${mods.length > 0 ? ` · ${mods.join(', ')}` : ''}`;
    if (line === _calcLogLast) {
      return;
    }
    _calcLogLast = line;
    _calcLogLines.push(line);
    while (_calcLogLines.length > 12) {
      _calcLogLines.shift();
    }
    calcRenderFightLog();
  }
  function calcRenderFightLog(): void {
    const el = getEl('calc-fight-log');
    if (!el) {
      return;
    }
    el.innerHTML =
      _calcLogLines.length > 0
        ? [..._calcLogLines]
            .reverse()
            .map((l) => `<div class="calc-log-line">${esc(l)}</div>`)
            .join('')
        : '<div class="calc-log-empty">No calculations logged yet.</div>';
  }
  window.calcClearFightLog = function calcClearFightLog(): void {
    _calcLogLines.length = 0;
    _calcLogLast = '';
    calcRenderFightLog();
  };
  window.calcResetEnemyKos = function calcResetEnemyKos(): void {
    _calcEnemyTeam.forEach((x) => {
      x.fainted = false;
    });
    calcRenderAiSwitchIn();
  };

  function _calcMoveInfo(mid: number): CalcMoveInfo | null {
    const mv = MOVES[mid];
    if (!mv) {
      return null;
    }
    return { id: Number(mid), name: mv[0], type: mv[1], cat: mv[2], bp: mv[3] || 0 };
  }

  function calcRenderSide(sideKey: 'a' | 'b'): void {
    const box = getEl(`calc-side-${sideKey}`);
    if (!box) {
      return;
    }
    const st = CALC[sideKey];
    const otherKey: 'a' | 'b' = sideKey === 'a' ? 'b' : 'a';
    const otherSt = CALC[otherKey];
    const p = DEX_BY_I[st.pidx] || DEX[0];
    const po = DEX_BY_I[otherSt.pidx] || DEX[0];
    if (!p || !po) {
      return;
    }
    if (!st.moves || st.moves.length === 0) {
      st.moves = _defaultMovesFor(p);
    }
    if (!st.moveId || !MOVES[st.moveId]) {
      st.moveId = st.moves[0] || 33;
    }

    const spr = MON_IMG[p.s] || '';
    const isA = sideKey === 'a';
    const field = fieldFor(sideKey);
    const mySpec = _calcSpec(p, st);
    const oppSpec = _calcSpec(po, otherSt);
    const rawStats = computeAllRawStats(mySpec, st);
    const effSpe = computeEffectiveSpeed(
      mySpec,
      st,
      field.weather,
      isA || profileChecks['calc-follow'] ? field.tailwindA : field.tailwindB,
      field.terrain,
    );
    const nm = getNatureMultipliers(st.nat);
    const evSum = st.evs.reduce((a, b) => a + (Number(b) || 0), 0);

    // Quick-load Party options
    const team = pfActiveParty();
    const partyOpts = team
      .map((m, i) => {
        const mp = dexLookup(m.species, m.form);
        const gTxt = m.egg ? '' : formatGenderSuffix(m.gender);
        return `<option value="${i}">${esc(m.nickname || mp?.n || `#${m.species}`)}${esc(gTxt)} (Lv ${m.level || 50})</option>`;
      })
      .join('');

    // Ability options: species abilities first, then common battle abilities
    const spAbs = (p.ab || []).filter((a, i, arr) => a && a !== '--' && arr.indexOf(a) === i);
    const extraAbs = CALC_COMMON_ABILITIES.filter((a) => !spAbs.includes(a));
    if (st.ab && !spAbs.includes(st.ab) && !extraAbs.includes(st.ab)) {
      spAbs.unshift(st.ab);
    }
    const abOpts =
      `<option value=""> -  None  - </option>` +
      `<optgroup label="${esc(p.n)} Abilities">${spAbs.map((a) => `<option value="${esc(a)}"${a === st.ab ? ' selected' : ''}>${esc(a)}</option>`).join('')}</optgroup>` +
      `<optgroup label="Other Battle Abilities">${extraAbs.map((a) => `<option value="${esc(a)}"${a === st.ab ? ' selected' : ''}>${esc(a)}</option>`).join('')}</optgroup>`;

    const natOpts = NATURE_LIST.map((n, ni) => {
      const m = getNatureMultipliers(ni);
      const tag = m.plus >= 0 ? ` (${m.label})` : '';
      return `<option value="${ni}"${ni === st.nat ? ' selected' : ''}>${n}${tag}</option>`;
    }).join('');

    // Live 4-move matrix with 3px vertical type-color bar and tabular damage preview
    const mvBtnsHtml = st.moves
      .slice(0, 4)
      .map((mid) => {
        const mInfo = _calcMoveInfo(mid);
        if (!mInfo) {
          return '';
        }
        const res = calculateDamage(mySpec, st, oppSpec, otherSt, mInfo, fieldFor(sideKey, mid));
        const isSelected = CALC.activeSide === sideKey && Number(st.moveId) === Number(mid);
        const pctTxt = res.immune ? '0%' : res.isStatus ? 'Status' : `${res.loPct}–${res.hiPct}%`;
        const tierCls =
          res.koTier === 'ohko' ? ' is-ohko' : res.koTier === '2hko' ? ' is-2hko' : res.immune ? ' is-imm' : '';
        const mvTypeSlug = (TYPES[mInfo.type] || 'Normal').toLowerCase();
        return (
          `<button type="button" class="calc-mv-btn${isSelected ? ' active' : ''}${tierCls}" data-mv-id="${mid}" onclick="calcSelectMove('${sideKey}',${mid})" title="${esc(res.summary)}">` +
          `<span class="calc-mv-l inline-flex items-center gap-1.5 min-w-0"><span class="v2-mv-bar tp-${esc(mvTypeSlug)}" aria-hidden="true"></span><span class="calc-mv-nm overflow-hidden text-ellipsis whitespace-nowrap">${esc(mInfo.name)}</span></span>` +
          `<span class="calc-mv-r"><span class="calc-mv-pct">${pctTxt}</span></span>` +
          `</button>`
        );
      })
      .join('');

    const stNames = ['HP', 'Atk', 'Def', 'SpA', 'SpD', 'Spe'];
    const statStripHtml = stNames
      .map((sn, si) => {
        const natCls = si === nm.plus ? ' is-plus' : si === nm.minus ? ' is-minus' : '';
        const stg = si > 0 ? st.stages[si] || 0 : 0;
        const stgTxt = stg > 0 ? `+${stg}` : stg < 0 ? String(stg) : '';
        return (
          `<span class="calc-st-mini${natCls}">` +
          `<span class="calc-st-mini-k">${sn}</span>` +
          `<b class="calc-st-mini-v">${rawStats[si] ?? 0}${stgTxt ? `<em>${stgTxt}</em>` : ''}</b>` +
          `</span>`
        );
      })
      .join('');
    const statsOpen = _isStatsOpen(sideKey);
    const statRowsHtml = stNames
      .map((sn, si) => {
        const natCls = si === nm.plus ? ' is-plus' : si === nm.minus ? ' is-minus' : '';
        const natMark =
          si === nm.plus
            ? '<sup class="calc-nat-mod">+</sup>'
            : si === nm.minus
              ? '<sup class="calc-nat-mod">−</sup>'
              : '';
        const stageCell =
          si === 0
            ? `<span class="calc-st-dash">-</span>`
            : `<select class="calc-st-sel" onchange="CALC_SET_ARR('${sideKey}','stages',${si},Number(this.value))" aria-label="${sn} stage">${[-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6].map((v) => `<option value="${v}"${v === (st.stages[si] || 0) ? ' selected' : ''}>${v > 0 ? `+${v}` : v}</option>`).join('')}</select>`;
        return (
          `<div class="calc-st-row${natCls}">` +
          `<span class="calc-st-lbl">${sn}${natMark}</span>` +
          `<span class="calc-st-val">${rawStats[si] ?? 0}</span>` +
          `<input type="number" class="calc-st-inp" min="0" max="252" step="4" value="${st.evs[si] || 0}" onchange="CALC_SET_ARR('${sideKey}','evs',${si},Number(this.value))" aria-label="${sn} EV">` +
          `<input type="number" class="calc-st-inp" min="0" max="31" value="${st.ivs[si] ?? 31}" onchange="CALC_SET_ARR('${sideKey}','ivs',${si},Number(this.value))" aria-label="${sn} IV">${
            stageCell
          }</div>`
        );
      })
      .join('');

    const megas = _findMegaAlternates(p);
    const megaBtnHtml =
      megas.length > 0
        ? megas
            .slice(0, 1)
            .map(
              (m) =>
                `<button type="button" class="calc-mega-pill" onclick="calcSetMon('${sideKey}',${m.i})" title="Switch to ${esc(m.n)}">${m.m ? 'Mega' : 'Base'}</button>`,
            )
            .join('')
        : '';

    box.className = `calc-side${CALC.activeSide === sideKey ? ' is-attacking' : ''}`;
    box.innerHTML =
      `<div class="calc-side-head flex items-center gap-2">` +
      `<img class="calc-side-spr" src="${spr}" alt="${esc(p.n)}">` +
      `<div class="calc-side-id flex-1 min-w-0 flex flex-col gap-1">` +
      `<div class="calc-side-role-row">` +
      `<span class="calc-role-tag ${isA ? 'is-atk' : 'is-def'}">${isA ? 'ATK' : 'DEF'}</span>` +
      `<div class="calc-species-combo flex-1 min-w-0" id="calc-sp-combo-${sideKey}"></div>` +
      `<span class="calc-spe-chip" title="Effective Speed (with Scarf / Weather / Tailwind / Paralysis / Stage)">Spe <b>${effSpe}</b></span>` +
      `</div>` +
      `<div class="calc-side-subrow flex items-center justify-between gap-1.5">` +
      `<div class="calc-side-types">${p.t.map(tpill).join('')}<span class="pf-muted">BST ${p.st?.[6] ?? 0}</span>${megaBtnHtml}</div>` +
      `<div class="calc-quickload flex items-center gap-1 flex-1 min-w-0 justify-end">${
        partyOpts
          ? `<select class="pf-select calc-ql-sel" onchange="if(this.value!=='')calcLoadPartyTo('${sideKey}',Number(this.value));this.value=''" aria-label="Load from Party"><option value="">Party…</option>${partyOpts}</select>`
          : ''
      }<div class="calc-boss-combo flex-[1_1_110px] max-w-[175px]" id="calc-boss-combo-${sideKey}" data-placeholder="Load Boss…"></div>` +
      `</div>` +
      `</div>` +
      `</div>` +
      `</div>` +
      `<div class="calc-mv-sec flex flex-col gap-1.5">` +
      `<div class="calc-mv-hdr">` +
      `<span class="calc-sec-lbl">${isA ? 'Moves' : 'Counter Moves'}</span>` +
      `<div class="calc-mv-add" id="calc-mv-combo-${sideKey}" data-placeholder="Swap or test move…"></div>` +
      `</div>` +
      `<div class="calc-mv-btns">${mvBtnsHtml}</div>` +
      `</div>` +
      `<div class="calc-build-grid">` +
      `<div class="calc-field is-sm"><label>Lv</label><input type="number" class="pf-input" min="1" max="100" value="${st.lv}" onchange="CALC_SET('${sideKey}','lv',Math.max(1,Math.min(100,Number(this.value)||50)))"></div>` +
      `<div class="calc-field is-sm"><label>HP%</label><input type="number" class="pf-input" min="1" max="100" value="${Math.ceil(st.hpPct ?? 100)}" onchange="CALC_SET('${sideKey}','hpPct',Math.max(1,Math.min(100,Number(this.value)||100)))"></div>` +
      `<div class="calc-field is-wide"><label>Nature</label><select class="pf-select" onchange="CALC_SET('${sideKey}','nat',Number(this.value))">${natOpts}</select></div>` +
      `<div class="calc-field is-med"><label>Ability</label><select class="pf-select" onchange="CALC_SET('${sideKey}','ab',this.value)">${abOpts}</select></div>` +
      `<div class="calc-field is-med"><label>Held Item</label><select class="pf-select" onchange="CALC_SET('${sideKey}','item',this.value)">${(() => {
        const hasStd = CALC_ITEMS.some(([k]) => k === st.item);
        let extra = '';
        if (st.item && !hasStd) {
          let lbl = st.item;
          if (st.item.startsWith('typeboost:')) {
            const tn = TYPES[Number(st.item.slice('typeboost:'.length))] || 'Type';
            lbl = `${tn} Boost (1.2×)`;
          } else if (st.item.startsWith('gem:')) {
            const tn = TYPES[Number(st.item.slice('gem:'.length))] || 'Type';
            lbl = `${tn} Gem (1.3×)`;
          } else if (st.item.startsWith('resistberry:')) {
            const tn = TYPES[Number(st.item.slice('resistberry:'.length))] || 'Type';
            lbl = `${tn} Resist Berry (0.5×)`;
          }
          extra = `<option value="${esc(st.item)}" selected>${esc(lbl)}</option>`;
        }
        return (
          extra +
          CALC_ITEMS.map(([k, l]) => `<option value="${k}"${k === st.item ? ' selected' : ''}>${l}</option>`).join('')
        );
      })()}</select></div>` +
      `<div class="calc-field is-st"><label>Status</label><select class="pf-select" onchange="CALC_SET('${sideKey}','status',this.value)"><option value=""${st.status === '' ? ' selected' : ''}>OK</option><option value="brn"${st.status === 'brn' ? ' selected' : ''}>BRN</option><option value="par"${st.status === 'par' ? ' selected' : ''}>PAR</option><option value="psn"${st.status === 'psn' ? ' selected' : ''}>PSN</option>${['slp', 'frz', 'tox'].map((v) => `<option value="${v}"${st.status === v ? ' selected' : ''}>${v.toUpperCase()}</option>`).join('')}</select></div>` +
      `</div>` +
      `<details class="calc-stats-box"${statsOpen ? ' open' : ''}>` +
      `<summary class="calc-stats-summary">` +
      `<span class="calc-stats-sum-top">` +
      `<span class="calc-ev-sum${evSum > 510 ? ' is-over' : ''}">EVs <b>${evSum}</b>/510</span>` +
      `<span class="calc-stats-sum-cta"><span>Edit EVs / IVs / Stages</span><span class="calc-stats-chev icon-[lucide--chevron-down]" aria-hidden="true"></span></span>` +
      `</span>` +
      `<span class="calc-st-strip">${statStripHtml}</span>` +
      `</summary>` +
      `<div class="calc-stats-body">` +
      `<div class="calc-stats-hdr">` +
      `<span class="calc-ev-sum${evSum > 510 ? ' is-over' : ''}">EVs <b>${evSum}</b>/510</span>` +
      `<div class="calc-ev-presets flex gap-1 flex-wrap">` +
      `<button type="button" class="calc-preset-btn" onclick="calcApplyEvPreset('${sideKey}','atk')" title="4 HP / 252 Atk / 252 Spe">Atk</button>` +
      `<button type="button" class="calc-preset-btn" onclick="calcApplyEvPreset('${sideKey}','spa')" title="4 HP / 252 SpA / 252 Spe">SpA</button>` +
      `<button type="button" class="calc-preset-btn" onclick="calcApplyEvPreset('${sideKey}','pbulk')" title="252 HP / 252 Def / 4 SpD">Def</button>` +
      `<button type="button" class="calc-preset-btn" onclick="calcApplyEvPreset('${sideKey}','sbulk')" title="252 HP / 4 Def / 252 SpD">SpD</button>` +
      `<button type="button" class="calc-preset-btn" onclick="calcApplyEvPreset('${sideKey}','zero')" title="Clear all EVs">0</button>` +
      `</div>` +
      `</div>` +
      `<div class="calc-st-cols"><span>Stat</span><span>Val</span><span>EV</span><span>IV</span><span>Stg</span></div>` +
      `<div class="calc-st-grid">${statRowsHtml}</div>` +
      `</div>` +
      `</details>`;

    const statsDetails = box.querySelector<HTMLDetailsElement>('.calc-stats-box');
    statsDetails?.addEventListener('toggle', () => {
      _calcStatsOpen[sideKey] = statsDetails.open;
    });

    // Mount Searchable Comboboxes inside the side
    pfMountCombo(getEl(`calc-sp-combo-${sideKey}`), {
      mode: 'species',
      value: String(p.i),
      placeholder: 'Search species or form…',
      onSelect: (val) => {
        if (val) {
          window.calcSetMon?.(sideKey, val);
        }
      },
    });
    pfMountCombo(getEl(`calc-boss-combo-${sideKey}`), {
      mode: 'boss',
      clearOnSelect: true,
      placeholder: 'Load Boss…',
      onSelect: (trKey) => {
        if (trKey) {
          calcLoadTrainerMonToSide(trKey, sideKey);
        }
      },
    });
    pfMountCombo(getEl(`calc-mv-combo-${sideKey}`), {
      mode: 'move',
      clearOnSelect: true,
      placeholder: 'Swap or test move…',
      onSelect: (mid) => {
        if (!mid) {
          return;
        }
        const mNum = Number(mid);
        const curIdx = st.moves.indexOf(st.moveId);
        if (!st.moves.includes(mNum)) {
          if (st.moves.length < 4) {
            st.moves.push(mNum);
          } else {
            st.moves[curIdx >= 0 ? curIdx : 0] = mNum;
          }
        }
        st.moveId = mNum;
        CALC.activeSide = sideKey;
        calcRenderBoth();
      },
    });
  }

  function calcRenderBoth(): void {
    calcRenderSide('a');
    calcRenderSide('b');
    window.calcRun?.();
  }

  window.calcSelectMove = function calcSelectMove(side: 'a' | 'b', moveId: number): void {
    CALC[side].moveId = Number(moveId);
    CALC.activeSide = side;
    calcRenderBoth();
  };

  window.CALC_SET = function CALC_SET(side: 'a' | 'b', key: string, val: string | number): void {
    pauseLive();
    if (side === 'a') {
      _calcDefaultApplied = true;
    }
    const target = CALC[side];
    switch (key) {
      case 'lv': {
        target.lv = Number(val);
        break;
      }
      case 'hpPct': {
        target.hpPct = Number(val);
        break;
      }
      case 'nat': {
        target.nat = Number(val);
        break;
      }
      case 'ab': {
        target.ab = String(val);
        break;
      }
      case 'item': {
        target.item = String(val);
        break;
      }
      case 'status': {
        const s = String(val);
        target.status = s === 'brn' || s === 'par' || s === 'psn' || s === 'tox' || s === 'frz' || s === 'slp' ? s : '';
        break;
      }
      case 'moveId': {
        target.moveId = Number(val);
        break;
      }
      case 'pidx': {
        target.pidx = Number(val);
        break;
      }
      case 'sourceLabel': {
        target.sourceLabel = String(val);
        break;
      }
    }
    calcRenderBoth();
  };

  const CALC_ARR_CAP: Record<'ivs' | 'evs' | 'stages', number> = { evs: 252, ivs: 31, stages: 6 };
  window.CALC_SET_ARR = function CALC_SET_ARR(
    side: 'a' | 'b',
    arrKey: 'ivs' | 'evs' | 'stages',
    idx: number,
    val: string | number,
  ): void {
    pauseLive();
    const cap = CALC_ARR_CAP[arrKey];
    const min = arrKey === 'stages' ? -6 : 0;
    CALC[side][arrKey][idx] = Math.max(min, Math.min(cap, Number(val) || 0));
    calcRenderBoth();
  };

  window.calcApplyEvPreset = function calcApplyEvPreset(side: 'a' | 'b', preset: string): void {
    pauseLive();
    const map: Record<string, [number, number, number, number, number, number]> = {
      atk: [4, 252, 0, 0, 0, 252],
      spa: [4, 0, 0, 252, 0, 252],
      pbulk: [252, 0, 252, 0, 4, 0],
      sbulk: [252, 0, 4, 0, 252, 0],
      zero: [0, 0, 0, 0, 0, 0],
    };
    const spread = map[preset];
    if (spread) {
      CALC[side].evs = [...spread];
      calcRenderBoth();
    }
  };

  window.calcSetMon = function calcSetMon(side: 'a' | 'b', pidx: string | number): void {
    pauseLive();
    const p = DEX_BY_I[Number(pidx)];
    if (!p) {
      return;
    }
    CALC[side].pidx = p.i;
    CALC[side].moves = _defaultMovesFor(p);
    CALC[side].moveId = CALC[side].moves[0] || 33;
    CALC[side].ab = (p.ab || []).find((a) => a && a !== '--') || '';
    CALC[side].sourceLabel = '';
    calcRenderBoth();
  };

  window.calcSwapSides = function calcSwapSides(): void {
    pauseLive();
    const ta = structuredClone(CALC.a);
    const tb = structuredClone(CALC.b);
    CALC.a = tb;
    CALC.b = ta;
    CALC.activeSide = CALC.activeSide === 'a' ? 'b' : 'a';
    calcRenderBoth();
  };

  function calcLoadMonObjTo(side: 'a' | 'b', m: ParsedMon | ManualPartyMon, srcLabel?: string): void {
    pauseLive();
    if (side === 'a') {
      _calcDefaultApplied = true;
    }
    if (!m) {
      return;
    }
    const p = dexLookup(m.species, m.form);
    if (!p) {
      return;
    }
    const itemsById = PF_DATA.itemsById || {};
    const abilities = PF_DATA.abilities || [];
    const itemInfo = m.heldItem ? itemsById[String(m.heldItem)] : null;
    const abNm =
      (m.ability !== null && m.ability !== undefined && abilities[m.ability]) ||
      (p.ab || []).find((a) => a && a !== '--') ||
      '';
    const mvs = (m.moves || []).filter((mid) => Boolean(MOVES[mid] && MOVES[mid][3] > 0));
    const curHp = m.hp ?? 0;
    const curMaxHp = m.maxHp ?? 0;
    CALC[side] = {
      pidx: p.i,
      lv: m.level || 50,
      nat: m.nature === null || m.nature === undefined ? 0 : Number(m.nature),
      item: itemInfo ? mapItemNameToCalcKey(itemInfo[0]) : '',
      ab: abNm,
      status: '',
      ivs: toStatTuple(m.ivs, 31),
      evs: toStatTuple(m.evs, 0),
      stages: [0, 0, 0, 0, 0, 0],
      moves: mvs.length > 0 ? mvs.slice(0, 4) : _defaultMovesFor(p),
      moveId: mvs[0] || _defaultMovesFor(p)[0] || 33,
      hpPct: curMaxHp > 0 && curHp > 0 ? Math.max(1, Math.min(100, Math.round((curHp / curMaxHp) * 100))) : 100,
      sourceLabel: srcLabel || '',
    };
    calcRenderBoth();
  }

  window.calcLoadPartyTo = function calcLoadPartyTo(side: 'a' | 'b', slotIdx = 0): void {
    const m = pfActiveParty()[slotIdx];
    if (!m) {
      return;
    }
    calcLoadMonObjTo(side, m, `Party Slot ${slotIdx + 1}`);
  };

  window.calcLoadTeamMon = function calcLoadTeamMon(slotIdx: number, side: 'a' | 'b', fromPlanner?: boolean): void {
    const list = fromPlanner ? PF.manualParty || [] : pfActiveParty();
    const m = list[slotIdx];
    if (!m) {
      return;
    }
    setGuideView('profile', 'calc');
    CALC.activeSide = 'a';
    calcLoadMonObjTo(side || 'a', m, fromPlanner ? `Planner Slot ${slotIdx + 1}` : `Party Slot ${slotIdx + 1}`);
  };

  window.calcLoadPartySlot = function calcLoadPartySlot(slotIdx: number): void {
    setGuideView('profile', 'calc');
    CALC.activeSide = 'a';
    window.calcLoadPartyTo?.('a', slotIdx);
  };

  function calcLoadTrainerMonToSide(trMonKey: string, sideKey: 'a' | 'b'): void {
    pauseLive();
    const [key = '', stage] = trMonKey.split('@');
    const raw = getTrainerMons()[key];
    if (!raw) {
      return;
    }
    // When loading into Defender (side b) and trainer has a full roster, also populate Switch estimate!
    if (sideKey === 'b' && raw.tid !== null && raw.tid !== undefined) {
      const allMons = getTrainerMons();
      const roster = Object.values(allMons).filter((m) => m && Number(m.tid) === Number(raw.tid));
      if (roster.length > 1) {
        const fallbackMon = DEX[0];
        if (!fallbackMon) {
          return;
        }
        const slots: Array<CalcEnemySlot> = roster.map((r) => {
          const tm = typeof getScaledMon === 'function' ? getScaledMon(r, undefined, stage) : r;
          const p = DEX_BY_I[tm.i] || fallbackMon;
          return {
            pidx: p.i,
            name: p.n,
            lv: tm.lv || 50,
            nat: findNatureId(tm.nat),
            ability: tm.ab || (p.ab || []).find((a) => a && a !== '--') || '',
            item: tm.it || '',
            ivs: Array.isArray(tm.iv) && tm.iv.length === 6 ? tm.iv.slice(0, 6) : [31, 31, 31, 31, 31, 31],
            evs: Array.isArray(tm.ev) && tm.ev.length === 6 ? tm.ev.slice(0, 6) : [0, 0, 0, 0, 0, 0],
            moves: (tm.mvs || []).filter((mid) => Boolean(MOVES[mid] && MOVES[mid][3] > 0)),
            fainted: false,
          };
        });
        const selIdx = Math.max(
          0,
          roster.findIndex((r) => r.i === raw.i),
        );
        calcLoadEnemyTeam(raw.tr || 'Trainer', slots, selIdx);
        return;
      }
    }
    const tm = typeof getScaledMon === 'function' ? getScaledMon(raw, undefined, stage) : raw;
    const p = DEX_BY_I[tm.i];
    if (!p) {
      return;
    }
    const mvs = (tm.mvs || []).filter((mid) => Boolean(MOVES[mid] && MOVES[mid][3] > 0));
    CALC[sideKey] = {
      pidx: tm.i,
      lv: tm.lv || 50,
      nat: findNatureId(tm.nat),
      item: mapItemNameToCalcKey(tm.it),
      ab: tm.ab || (p.ab || []).find((a) => a && a !== '--') || '',
      status: '',
      ivs: toStatTuple(tm.iv, 31),
      evs: toStatTuple(tm.ev, 0),
      stages: [0, 0, 0, 0, 0, 0],
      moves: mvs.length > 0 ? mvs.slice(0, 4) : _defaultMovesFor(p),
      moveId: mvs[0] || _defaultMovesFor(p)[0] || 33,
      hpPct: 100,
      sourceLabel: tm.tr || 'Trainer',
    };
    calcRenderBoth();
  }

  window.calcLoadTrainerMon = function calcLoadTrainerMon(trMonKey: string, side?: 'a' | 'b'): void {
    const targetSide: 'a' | 'b' = side === 'a' ? 'a' : 'b';
    calcLoadTrainerMonToSide(trMonKey, targetSide);
    const pt = pfActiveParty();
    if (targetSide === 'b' && pt.length > 0) {
      window.calcLoadPartyTo?.('a', 0);
    }
    CALC.activeSide = 'a';
    window.closeGuideModal?.();
    setGuideView('profile', 'calc');
    calcRenderBoth();
  };

  window.calcCopySummary = function calcCopySummary(): void {
    if (!_lastCalcSummary) {
      return;
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard
        .writeText(_lastCalcSummary)
        .then(() => {
          pfToast('Copied damage calculation to clipboard!');
        })
        .catch(() => {
          pfToast('Copy failed.', 'warn');
        });
    } else {
      pfToast(_lastCalcSummary);
    }
  };

  window.calcToggleRolls = toggleCalcRollsDrawer;

  window.calcResetField = function calcResetField(): void {
    pauseLive();
    const w = getSelectEl('calc-weather');
    const tr = getSelectEl('calc-terrain');
    if (w) {
      w.value = '';
    }
    if (tr) {
      tr.value = '';
    }
    const calcKeys = [
      'calc-crit',
      'calc-reflect',
      'calc-lightscreen',
      'calc-doubles',
      'calc-helpinghand',
      'calc-gravity',
      'calc-tr',
      'calc-sr',
      'calc-twa',
      'calc-twb',
    ] as const;
    calcKeys.forEach((id) => {
      profileChecks[id] = false;
    });
    calcRenderBoth();
  };

  window.calcRun = function calcRun(): void {
    const mainEl = getEl('calc-res-main');
    const rollsEl = getEl('calc-res-rolls');
    const dirEl = getEl('calc-res-dir');
    const koEl = getEl('calc-ko-badge');
    const bannerEl = getEl('calc-res-banner');
    const hpRemMax = getEl('calc-hp-rem-max');
    const hpRemMin = getEl('calc-hp-rem-min');
    const hpLbl = getEl('calc-hp-lbl');
    const hpRemTxt = getEl('calc-hp-rem-txt');
    const modRow = getEl('calc-mod-row');
    const spePill = getEl('calc-speed-pill');
    if (!mainEl) {
      return;
    }

    const atkKey: 'a' | 'b' = CALC.activeSide === 'b' ? 'b' : 'a';
    const defKey: 'a' | 'b' = atkKey === 'a' ? 'b' : 'a';
    const atkSt = CALC[atkKey];
    const defSt = CALC[defKey];
    const pa = DEX_BY_I[atkSt.pidx];
    const pb = DEX_BY_I[defSt.pidx];
    const mInfo = _calcMoveInfo(atkSt.moveId);
    if (!pa || !pb || !mInfo) {
      _lastCalcSummary = '';
      for (const node of [mainEl, rollsEl, dirEl, koEl, hpLbl, hpRemTxt, modRow, spePill]) {
        if (node) {
          node.textContent = '';
        }
      }
      for (const node of [hpRemMax, hpRemMin]) {
        if (node) {
          node.style.width = '0%';
        }
      }
      return;
    }

    const field = fieldFor(atkKey);
    if (profileChecks['calc-follow']) {
      profileChecks['calc-doubles'] = field.spread;
      profileChecks['calc-reflect'] = field.reflect;
      profileChecks['calc-lightscreen'] = field.lightScreen;
    }
    const specA = _calcSpec(DEX_BY_I[CALC.a.pidx] || pa);
    const specB = _calcSpec(DEX_BY_I[CALC.b.pidx] || pb);
    const res = calculateDamage(_calcSpec(pa, atkSt), atkSt, _calcSpec(pb, defSt), defSt, mInfo, field);
    const speCmp = compareSpeeds(specA, CALC.a, specB, CALC.b, fieldFor('a'));

    _lastCalcSummary = `${res.summary} | Rolls: (${res.rolls.join(', ')})`;

    if (spePill) {
      const aNm = DEX_BY_I[CALC.a.pidx]?.n || 'Attacker';
      const bNm = DEX_BY_I[CALC.b.pidx]?.n || 'Defender';
      if (speCmp.faster === 'tie') {
        spePill.textContent = `Speed Tie (${speCmp.speA} Spe)`;
        spePill.className = 'pf-pill calc-speed-tag is-warn';
      } else if (speCmp.faster === 'a') {
        spePill.textContent = `${aNm} (${speCmp.speA}) outspeeds ${bNm} (${speCmp.speB})`;
        spePill.className = 'pf-pill calc-speed-tag is-ok';
      } else {
        spePill.textContent = `${bNm} (${speCmp.speB}) outspeeds ${aNm} (${speCmp.speA})`;
        spePill.className = 'pf-pill calc-speed-tag is-err';
      }
    }

    if (dirEl) {
      dirEl.textContent =
        atkKey === 'a'
          ? `Attacker vs Defender · ${mInfo.name} (${TYPES[mInfo.type]} · ${mInfo.cat === 1 ? 'Physical' : 'Special'} · ${mInfo.bp} BP)`
          : `Defender Counter vs Attacker · ${mInfo.name} (${TYPES[mInfo.type]} · ${mInfo.cat === 1 ? 'Physical' : 'Special'} · ${mInfo.bp} BP)`;
    }

    mainEl.textContent =
      res.immune || res.isStatus ? res.summary : `${res.lo}–${res.hi} HP (${res.loPct}%–${res.hiPct}%)`;

    if (koEl) {
      koEl.textContent = res.koVerdict;
      koEl.className = `calc-ko-badge is-${res.koTier}`;
    }
    if (bannerEl) {
      bannerEl.dataset['tier'] = res.koTier;
    }

    if (hpRemMax && hpRemMin) {
      const col =
        res.remMinPct > 50
          ? 'var(--success-border)'
          : res.remMinPct > 20
            ? 'var(--warning-border)'
            : 'var(--destructive)';
      hpRemMax.style.width = `${res.remMaxPct}%`;
      hpRemMin.style.width = `${res.remMinPct}%`;
      hpRemMin.style.background = col;
    }
    if (hpLbl) {
      hpLbl.textContent = `${pb.n} HP: ${res.curHp} / ${res.maxHp}`;
    }
    if (hpRemTxt) {
      hpRemTxt.textContent =
        res.immune || res.isStatus
          ? `Remaining: ${Math.round((res.curHp / res.maxHp) * 100)}%`
          : `Remaining: ${res.remMinPct}% – ${res.remMaxPct}%`;
    }

    if (modRow) {
      const chips: Array<string> = [];
      if (!res.isStatus) {
        chips.push(
          `<span class="calc-mod-chip${res.eff >= 2 ? ' is-se' : res.eff < 1 ? ' is-res' : ''}">${res.eff}× Type</span>`,
        );
        if (res.stab) {
          chips.push(`<span class="calc-mod-chip is-stab">${res.stabMult}× STAB</span>`);
        }
        res.modifiers.forEach((mod) => chips.push(`<span class="calc-mod-chip">${esc(mod)}</span>`));
      }
      modRow.innerHTML = chips.join('');
    }
    if (rollsEl) {
      rollsEl.innerHTML =
        res.rolls.length > 0
          ? res.rolls.map((r) => `<span class="calc-roll-n${r >= res.curHp ? ' is-ko' : ''}">${r}</span>`).join('')
          : '<span class="pf-muted">No damage rolls for this move.</span>';
    }

    // Live-sync all 8 move preview percentages & both speed badges when field toggles change
    const sidePairs: ReadonlyArray<readonly ['a' | 'b', 'a' | 'b']> = [
      ['a', 'b'],
      ['b', 'a'],
    ];
    sidePairs.forEach(([sk, ok]) => {
      const sideEl = getEl(`calc-side-${sk}`);
      if (!sideEl) {
        return;
      }
      const sMon = DEX_BY_I[CALC[sk].pidx];
      const oMon = DEX_BY_I[CALC[ok].pidx];
      if (!sMon || !oMon) {
        return;
      }
      const sSpec = _calcSpec(sMon, CALC[sk]);
      const oSpec = _calcSpec(oMon, CALC[ok]);
      const speEl = sideEl.querySelector('.calc-spe-chip b');
      if (speEl) {
        speEl.textContent = String(
          computeEffectiveSpeed(sSpec, CALC[sk], field.weather, sk === 'a' ? field.tailwindA : field.tailwindB),
        );
      }
      sideEl.querySelectorAll<HTMLElement>('.calc-mv-btn[data-mv-id]').forEach((btn) => {
        const mi = _calcMoveInfo(Number(btn.dataset['mvId']));
        if (!mi) {
          return;
        }
        const r = calculateDamage(sSpec, CALC[sk], oSpec, CALC[ok], mi, fieldFor(sk, mi.id));
        const pEl = btn.querySelector('.calc-mv-pct');
        if (pEl) {
          pEl.textContent = r.immune ? '0%' : r.isStatus ? 'Status' : `${r.loPct}–${r.hiPct}%`;
        }
        btn.classList.toggle('is-ohko', r.koTier === 'ohko');
        btn.classList.toggle('is-2hko', r.koTier === '2hko');
        btn.classList.toggle('is-imm', Boolean(r.immune));
        btn.title = r.summary;
      });
    });
    if (!profileChecks['calc-follow']) {
      calcAppendFightLog(pa, pb, mInfo, res);
    }
    calcRenderAiSwitchIn();
  };

  return {
    syncBattle,
    applySmartDefaultCalcAttacker: _applySmartDefaultCalcAttacker,
    calcLoadEnemyTeam,
    calcRenderBoth,
    calcLoadMonObjTo,
    setActiveSide: (side: 'a' | 'b') => {
      CALC.activeSide = side;
    },
  };
}
