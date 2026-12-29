import { normalizeKey } from '../text-utils';
import setupMoves from './setup-moves.json';
import spreadMoves from './spread-moves.json';
import { t } from '../i18n';
import { appState } from '../state.svelte';
import { selectHtml } from '../components/ui/native-select/control';
import { battleMon, battleTrainer } from '../guide/battle-records';
import { profileChecks, switchEstimate } from '../profile-controls.svelte';
import {
  CALC_ITEMS,
  MOLD_BREAKER_ABS,
  switchEntry,
  calculateDamage,
  projectedDamage,
  compareSpeeds,
  computeAllRawStats,
  computeEffectiveSpeed,
  mapItemNameToCalcKey,
  rankGen5SwitchIn,
} from '../damage-calc';
import { STAT_LABELS, NATURE_LIST, findNatureId, getNatureMultipliers } from '../stat-math';
import type { CalcDamageResult, CalcFieldState, CalcMonSpec, CalcMoveInfo, CalcSideState } from '../damage-calc';
import type { DexEntry, TrainerMon } from '../types';
import type { LiveBattleMon } from './battle-wire';
import { formatGenderSuffix } from './battle-wire';
import type { ParsedMon } from './save-parser';
import { getEl, getSelectEl, toStatTuple, toggleCalcRollsDrawer } from './dom-helpers';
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
    amplifiers: appState.edition === 'unwritten' && profileChecks['calc-amps'],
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
    DEX_BY_PERSONAL_INDEX,
    DEX_BY_NATIONAL_DEX,
    MON_IMG,
    MOVES,
    TYPES,
    esc,
    tpill,
    getScaledMon,
    setGuideView,
  } = ctx.deps;
  const PF = ctx.pf;
  const DEX_BASE_BY_NATIONAL_DEX = ctx.dexBaseByNationalDex;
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

  function _makeCalcSide(personalIndex: number, isOffense: boolean): CalcSideState {
    const p = DEX_BY_PERSONAL_INDEX[personalIndex] || DEX[0];
    const mvs = _defaultMovesFor(p);
    const ab = (p?.ab || []).find((a) => a && a !== '--') || '';
    const isSpec = Boolean(p?.st && (p.st[3] ?? 0) > (p.st[1] ?? 0));
    return {
      personalIndex: p?.i || 1,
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

  const _defCalcA = DEX_BASE_BY_NATIONAL_DEX.get(445)?.i || DEX[0]?.i || 1;
  const _defCalcB = DEX_BASE_BY_NATIONAL_DEX.get(612)?.i || DEX[3]?.i || 4;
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
      personalIndex: p.i,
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
        previous?.personalIndex === p.i && moves.includes(previous.moveId)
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
      'calc-amps': false,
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
      const player = DEX_BY_PERSONAL_INDEX[a.personalIndex];
      if (packed && player) {
        const reserves = (battle.foe ?? []).flatMap((m) => {
          if (m.activeSlot >= 0 || !m.hasFullDetails) {
            return [];
          }
          const side = liveSide(m);
          const p = side && DEX_BY_PERSONAL_INDEX[side.personalIndex];
          if (!side || !p || !side.moves.length) {
            return [];
          }
          const moves = side.moves.flatMap((id) => _calcMoveInfo(id) ?? []);
          return [{ side, mon: _calcSpec(p, side), moves, personalIndex: p.i }];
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
    const attacker = DEX_BY_PERSONAL_INDEX[atk.personalIndex];
    const defender = DEX_BY_PERSONAL_INDEX[def.personalIndex];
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
    const ability = normalizeKey(b.ab);
    const unaware = normalizeKey(a.ab) === 'unaware' && !MOLD_BREAKER_ABS.has(ability);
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
      const candidate = DEX_BY_PERSONAL_INDEX[side.personalIndex];
      const enemy = DEX_BY_PERSONAL_INDEX[b.personalIndex];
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
    return typeof window === 'undefined' ? true : window.innerWidth > 760;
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
    const side = partySide(leadMon, hasPlanner ? 'Planner Slot 1' : 'Party Slot 1');
    if (!side) {
      return false;
    }
    CALC.a = side;
    _calcDefaultApplied = true;
    return true;
  }
  _applySmartDefaultCalcAttacker();
  let _lastCalcSummary = '';

  function _findMegaAlternates(p: DexEntry | null | undefined): Array<DexEntry> {
    if (!p || !DEX_BY_NATIONAL_DEX) {
      return [];
    }
    const list = DEX_BY_NATIONAL_DEX[p.d] || [];
    return list.filter((x) =>
      Boolean(x && x.i !== p.i && (x.m || /Mega|Primal|G-Max|Gigantamax/i.test(x.n || '') || (x.f ?? 0) === 0)),
    );
  }

  let _calcEnemyLabel = '';
  let _calcEnemyTeam: Array<CalcEnemySlot> = [];
  let _calcActiveEnemyIdx = 0;

  function loadedSide(
    p: DexEntry,
    slot: Pick<CalcEnemySlot, 'lv' | 'nat' | 'item' | 'ability' | 'ivs' | 'evs' | 'moves'>,
    sourceLabel: string,
    hpPct = 100,
  ): CalcSideState {
    const attacks = slot.moves.filter((mid) => Boolean(MOVES[mid] && MOVES[mid][3] > 0)).slice(0, 4);
    const moves = attacks.length ? attacks : _defaultMovesFor(p);
    return {
      personalIndex: p.i,
      lv: slot.lv || 50,
      nat: slot.nat || 0,
      item: mapItemNameToCalcKey(slot.item),
      ab: slot.ability || (p.ab || []).find((a) => a && a !== '--') || '',
      status: '',
      ivs: toStatTuple(slot.ivs, 31),
      evs: toStatTuple(slot.evs, 0),
      stages: [0, 0, 0, 0, 0, 0],
      moves,
      moveId: moves[0] || 33,
      hpPct,
      sourceLabel,
    };
  }

  function partySide(m: ParsedMon | ManualPartyMon, label: string) {
    const p = dexLookup(m.species, m.form);
    if (!p) {
      return;
    }
    const hp = m.hp ?? 0;
    const max = m.maxHp ?? 0;
    const hpPct = max > 0 && hp > 0 ? Math.max(1, Math.min(100, Math.round((hp / max) * 100))) : 100;
    return loadedSide(
      p,
      {
        lv: m.level,
        nat: Number(m.nature ?? 0),
        item: m.heldItem ? (PF_DATA.itemsById?.[String(m.heldItem)]?.[0] ?? '') : '',
        ability: PF_DATA.abilities?.[m.ability ?? -1] ?? '',
        ivs: toStatTuple(m.ivs, 31),
        evs: toStatTuple(m.evs, 0),
        moves: m.moves || [],
      },
      label,
      hpPct,
    );
  }

  function calcRenderAiSwitchIn(): void {
    switchEstimate.label = _calcEnemyLabel;
    if (!_calcEnemyTeam.length) {
      switchEstimate.rows = [];
      return;
    }
    const field = _calcReadField();
    const pa = DEX_BY_PERSONAL_INDEX[CALC.a.personalIndex] || DEX[0];
    if (!pa) {
      return;
    }
    const ranked = rankGen5SwitchIn(
      _calcSpec(pa),
      CALC.a,
      _calcEnemyTeam.map((s, idx) => {
        const sp = DEX_BY_PERSONAL_INDEX[s.personalIndex] || pa;
        const mvs = (s.moves || []).map(_calcMoveInfo).filter((mv): mv is CalcMoveInfo => mv !== null);
        return {
          mon: _calcSpec(sp),
          side: loadedSide(sp, s, _calcEnemyLabel),
          moves: mvs,
          personalIndex: s.personalIndex,
          fainted: Boolean(s.fainted),
          active: idx === _calcActiveEnemyIdx,
        };
      }),
      field,
    );
    switchEstimate.rows = ranked.map((row) => {
      const species = DEX_BY_PERSONAL_INDEX[row.personalIndex];
      return { ...row, sprite: species ? MON_IMG[species.s] || '' : '' };
    });
  }

  function selectEnemy(idx: number) {
    const slot = _calcEnemyTeam[idx];
    const p = slot && DEX_BY_PERSONAL_INDEX[slot.personalIndex];
    if (!slot || !p) {
      return;
    }
    _calcActiveEnemyIdx = idx;
    CALC.b = loadedSide(p, slot, _calcEnemyLabel);
  }

  function clearEnemyTeam() {
    _calcEnemyLabel = '';
    _calcEnemyTeam = [];
    _calcActiveEnemyIdx = 0;
    switchEstimate.open = false;
  }

  function calcLoadEnemyTeam(label: string, slots: Array<CalcEnemySlot>, selectIdx = 0): void {
    pauseLive();
    _calcEnemyLabel = label || 'Enemy Roster';
    _calcEnemyTeam = slots.map((slot) => ({ ...slot }));
    selectEnemy(Math.max(0, Math.min(slots.length - 1, selectIdx)));
    const pt = pfActiveParty();
    if (pt.length > 0 && !CALC.a.sourceLabel) {
      window.calcLoadPartyTo?.('a', 0);
    }
    switchEstimate.open = slots.length > 1;
    calcRenderBoth();
  }

  switchEstimate.target = function (idx: number): void {
    pauseLive();
    selectEnemy(idx);
    calcRenderBoth();
  };

  switchEstimate.toggleKo = function (idx: number): void {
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
  switchEstimate.reset = function (): void {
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
    const p = DEX_BY_PERSONAL_INDEX[st.personalIndex] || DEX[0];
    const po = DEX_BY_PERSONAL_INDEX[otherSt.personalIndex] || DEX[0];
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
    const partyOpts = team.map((m, i) => {
      const mp = dexLookup(m.species, m.form);
      const gTxt = m.egg ? '' : formatGenderSuffix(m.gender);
      return [i, `${m.nickname || mp?.n || '#' + m.species}${gTxt} (Lv ${m.level || 50})`] as const;
    });
    // Ability options: species abilities first, then common battle abilities
    const spAbs = (p.ab || []).filter((a, i, arr) => a && a !== '--' && arr.indexOf(a) === i);
    const extraAbs = CALC_COMMON_ABILITIES.filter((a) => !spAbs.includes(a));
    if (st.ab && !spAbs.includes(st.ab) && !extraAbs.includes(st.ab)) {
      spAbs.unshift(st.ab);
    }
    const abOpts = [
      ['', ' -  None  - '],
      { group: p.n + ' Abilities', choices: spAbs.map((a) => [a, a] as const) },
      { group: 'Other Battle Abilities', choices: extraAbs.map((a) => [a, a] as const) },
    ] as const;
    const natOpts = NATURE_LIST.map((n, ni) => {
      const m = getNatureMultipliers(ni);
      const tag = m.plus >= 0 ? ` (${m.label})` : '';
      return [ni, n + tag] as const;
    });
    const hasStd = CALC_ITEMS.some(([k]) => k === st.item);
    const itemOpts = [...CALC_ITEMS];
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
      itemOpts.unshift([st.item, lbl]);
    }
    function fieldSelect(
      label: string,
      property: 'nat' | 'ab' | 'item' | 'status',
      width: string,
      options: Parameters<typeof selectHtml>[1],
    ) {
      const id = 'calc-' + sideKey + '-' + property;
      const control = selectHtml(label, options, {
        id,
        selected: st[property],
        classes: 'pf-select w-full',
        onchange: `CALC_SET('${sideKey}','${property}',${property === 'nat' ? 'Number(this.value)' : 'this.value'})`,
      });
      return `<div class="calc-field is-${width}"><label for="${id}">${label}</label>${control}</div>`;
    }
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
            : selectHtml(
                sn + ' stage',
                Array.from({ length: 13 }, (_, i) => [i - 6, i > 6 ? '+' + (i - 6) : String(i - 6)]),
                {
                  selected: st.stages[si] || 0,
                  classes: 'calc-st-sel w-full px-0',
                  onchange: `CALC_SET_ARR('${sideKey}','stages',${si},Number(this.value))`,
                },
              );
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
        partyOpts.length
          ? selectHtml('Load from Party', [['', 'Party…'], ...partyOpts], {
              classes: 'pf-select calc-ql-sel',
              onchange: `if(this.value!=='')calcLoadPartyTo('${sideKey}',Number(this.value));this.value=''`,
            })
          : ''
      }<div class="calc-boss-combo flex-[1_1_110px] max-w-[175px]" id="calc-boss-combo-${sideKey}"></div>` +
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
      fieldSelect('Nature', 'nat', 'wide', natOpts) +
      fieldSelect('Ability', 'ab', 'med', abOpts) +
      fieldSelect('Held Item', 'item', 'med', itemOpts) +
      fieldSelect('Status', 'status', 'st', [
        ['', 'OK'],
        ['brn', 'BRN'],
        ['par', 'PAR'],
        ['psn', 'PSN'],
        ['slp', 'SLP'],
        ['frz', 'FRZ'],
        ['tox', 'TOX'],
      ]) +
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
      placeholder: t('calc.loadBoss'),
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
      case 'personalIndex': {
        target.personalIndex = Number(val);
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

  window.calcSetMon = function calcSetMon(side: 'a' | 'b', personalIndex: string | number): void {
    pauseLive();
    const p = DEX_BY_PERSONAL_INDEX[Number(personalIndex)];
    if (!p) {
      return;
    }
    if (side === 'b') {
      clearEnemyTeam();
    }
    CALC[side].personalIndex = p.i;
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
    clearEnemyTeam();
    CALC.activeSide = CALC.activeSide === 'a' ? 'b' : 'a';
    calcRenderBoth();
  };

  function calcLoadMonObjTo(side: 'a' | 'b', m: ParsedMon | ManualPartyMon, srcLabel?: string): void {
    pauseLive();
    const loaded = partySide(m, srcLabel ?? '');
    if (!loaded) {
      return;
    }
    if (side === 'a') {
      _calcDefaultApplied = true;
    } else {
      clearEnemyTeam();
    }
    CALC[side] = loaded;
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

  function trainerSlot(raw: TrainerMon, stage?: string): CalcEnemySlot | undefined {
    const tm = getScaledMon(raw, undefined, stage);
    const p = DEX_BY_PERSONAL_INDEX[tm.i];
    if (!p) {
      return;
    }
    return {
      personalIndex: p.i,
      name: p.n,
      lv: tm.lv,
      nat: findNatureId(tm.nat),
      ability: tm.ab,
      item: tm.it,
      ivs: tm.iv,
      evs: tm.ev,
      moves: tm.mvs.filter((mid) => Boolean(MOVES[mid] && MOVES[mid][3] > 0)),
      fainted: false,
    };
  }

  function calcLoadTrainerMonToSide(trMonKey: string, sideKey: 'a' | 'b'): boolean {
    pauseLive();
    const [key = '', stage] = trMonKey.split('@');
    const raw = battleMon(key);
    if (!raw) {
      return false;
    }
    const label = raw.tr || 'Trainer';
    if (sideKey === 'a') {
      const slot = trainerSlot(raw, stage);
      const p = slot && DEX_BY_PERSONAL_INDEX[slot.personalIndex];
      if (!slot || !p) {
        return false;
      }
      CALC.a = loadedSide(p, slot, label);
      calcRenderBoth();
      return true;
    }
    const keys = battleTrainer(String(raw.tid))?.k;
    const slots: CalcEnemySlot[] = [];
    let selected = -1;
    for (const rosterKey of keys?.includes(key) ? keys : [key]) {
      const mon = rosterKey === key ? raw : battleMon(rosterKey);
      const slot = mon && trainerSlot(mon, stage);
      if (slot) {
        if (rosterKey === key) {
          selected = slots.length;
        }
        slots.push(slot);
      }
    }
    if (selected < 0) {
      return false;
    }
    calcLoadEnemyTeam(label, slots, selected);
    return true;
  }

  window.calcLoadTrainerMon = function calcLoadTrainerMon(trMonKey: string, side?: 'a' | 'b'): void {
    const targetSide: 'a' | 'b' = side === 'a' ? 'a' : 'b';
    if (!calcLoadTrainerMonToSide(trMonKey, targetSide)) {
      return;
    }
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
      'calc-amps',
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
    const pa = DEX_BY_PERSONAL_INDEX[atkSt.personalIndex];
    const pb = DEX_BY_PERSONAL_INDEX[defSt.personalIndex];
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
    const specA = _calcSpec(DEX_BY_PERSONAL_INDEX[CALC.a.personalIndex] || pa);
    const specB = _calcSpec(DEX_BY_PERSONAL_INDEX[CALC.b.personalIndex] || pb);
    const res = calculateDamage(_calcSpec(pa, atkSt), atkSt, _calcSpec(pb, defSt), defSt, mInfo, field);
    const speCmp = compareSpeeds(specA, CALC.a, specB, CALC.b, fieldFor('a'));

    _lastCalcSummary = `${res.summary} | Rolls: (${res.rolls.join(', ')})`;

    if (spePill) {
      const aNm = DEX_BY_PERSONAL_INDEX[CALC.a.personalIndex]?.n || 'Attacker';
      const bNm = DEX_BY_PERSONAL_INDEX[CALC.b.personalIndex]?.n || 'Defender';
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
      const sMon = DEX_BY_PERSONAL_INDEX[CALC[sk].personalIndex];
      const oMon = DEX_BY_PERSONAL_INDEX[CALC[ok].personalIndex];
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
