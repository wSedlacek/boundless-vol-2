import { required } from './required';
// Pure Gen 5 Battle Damage Calculator & Speed Matchup Engine
// Used by the Boundless Black 2 Redux Companion Suite (web/src/lib/profile-engine.js).

export const NATURE_LIST = [
  'Hardy',
  'Lonely',
  'Brave',
  'Adamant',
  'Naughty',
  'Bold',
  'Docile',
  'Relaxed',
  'Impish',
  'Lax',
  'Timid',
  'Hasty',
  'Serious',
  'Jolly',
  'Naive',
  'Modest',
  'Mild',
  'Quiet',
  'Bashful',
  'Rash',
  'Calm',
  'Gentle',
  'Sassy',
  'Careful',
  'Quirky',
] as const;

// Gen 5 nature_id -> [plusDispIdx, minusDispIdx] in [HP, Atk, Def, SpA, SpD, Spe]
export const G5_NAT_DISP = [1, 2, 5, 3, 4] as const;

// Gen 5 / Boundless Black 2 internal type indices (matches guide TYPES & TYPE_EFF)
export const TYPE_ID = {
  Normal: 0,
  Fighting: 1,
  Flying: 2,
  Poison: 3,
  Ground: 4,
  Rock: 5,
  Bug: 6,
  Ghost: 7,
  Steel: 8,
  Fire: 9,
  Water: 10,
  Grass: 11,
  Electric: 12,
  Psychic: 13,
  Ice: 14,
  Dragon: 15,
  Dark: 16,
  Fairy: 17,
} as const;

export const TYPE_CHART: ReadonlyArray<readonly number[]> = [
  // Nor,Fig,Fly,Poi,Gro,Roc,Bug,Gho,Ste,Fir,Wat,Gra,Ele,Psy,Ice,Dra,Dar,Fai
  [1, 1, 1, 1, 1, 0.5, 1, 0, 0.5, 1, 1, 1, 1, 1, 1, 1, 1, 1], // 0 Normal
  [2, 1, 0.5, 0.5, 1, 2, 0.5, 0, 2, 1, 1, 1, 1, 0.5, 2, 1, 2, 0.5], // 1 Fighting
  [1, 2, 1, 1, 1, 0.5, 2, 1, 0.5, 1, 1, 2, 0.5, 1, 1, 1, 1, 1], // 2 Flying
  [1, 1, 1, 0.5, 0.5, 0.5, 1, 0.5, 0, 1, 1, 2, 1, 1, 1, 1, 1, 2], // 3 Poison
  [1, 1, 0, 2, 1, 2, 0.5, 1, 2, 2, 1, 0.5, 2, 1, 1, 1, 1, 1], // 4 Ground
  [1, 0.5, 2, 1, 0.5, 1, 2, 1, 0.5, 2, 1, 1, 1, 1, 2, 1, 1, 1], // 5 Rock
  [1, 0.5, 0.5, 0.5, 1, 1, 1, 0.5, 0.5, 0.5, 1, 2, 1, 2, 1, 1, 2, 0.5], // 6 Bug
  [0, 1, 1, 1, 1, 1, 1, 2, 1, 1, 1, 1, 1, 2, 1, 1, 0.5, 1], // 7 Ghost
  [1, 1, 1, 1, 1, 2, 1, 1, 0.5, 0.5, 0.5, 1, 0.5, 1, 2, 1, 1, 2], // 8 Steel
  [1, 1, 1, 1, 1, 0.5, 2, 1, 2, 0.5, 0.5, 2, 1, 1, 2, 0.5, 1, 1], // 9 Fire
  [1, 1, 1, 1, 2, 2, 1, 1, 1, 2, 0.5, 0.5, 1, 1, 1, 0.5, 1, 1], // 10 Water
  [1, 1, 0.5, 0.5, 2, 2, 0.5, 1, 0.5, 0.5, 2, 0.5, 1, 1, 1, 0.5, 1, 1], // 11 Grass
  [1, 1, 2, 1, 0, 1, 1, 1, 1, 1, 2, 0.5, 0.5, 1, 1, 0.5, 1, 1], // 12 Electric
  [1, 2, 1, 2, 1, 1, 1, 1, 0.5, 1, 1, 1, 1, 0.5, 1, 1, 0, 1], // 13 Psychic
  [1, 1, 2, 1, 2, 1, 1, 1, 0.5, 0.5, 0.5, 2, 1, 1, 0.5, 2, 1, 1], // 14 Ice
  [1, 1, 1, 1, 1, 1, 1, 1, 0.5, 1, 1, 1, 1, 1, 1, 2, 1, 0], // 15 Dragon
  [1, 0.5, 1, 1, 1, 1, 1, 2, 1, 1, 1, 1, 1, 2, 1, 1, 0.5, 0.5], // 16 Dark
  [1, 2, 1, 0.5, 1, 1, 1, 1, 0.5, 0.5, 1, 1, 1, 1, 1, 2, 2, 1], // 17 Fairy
];

export const CALC_ITEMS: ReadonlyArray<[string, string]> = [
  ['', 'No Item'],
  ['lifeorb', 'Life Orb (1.3×)'],
  ['choiceband', 'Choice Band (1.5× Atk)'],
  ['choicespecs', 'Choice Specs (1.5× SpA)'],
  ['choicescarf', 'Choice Scarf (1.5× Spe)'],
  ['expertbelt', 'Expert Belt (1.2× SE)'],
  ['muscleband', 'Muscle Band (1.1× Phys)'],
  ['wiseglasses', 'Wise Glasses (1.1× Spec)'],
  ['typeboost', 'Type-Boost Item (1.2×)'],
  ['gem', 'Type Gem (1.3×)'],
  ['assaultvest', 'Assault Vest (1.5× SpD)'],
  ['eviolite', 'Eviolite (1.5× Def/SpD)'],
  ['lightball', 'Light Ball (2× Pikachu)'],
  ['thickclub', 'Thick Club (2× Cubone/Marowak)'],
  ['airballoon', 'Air Balloon'],
  ['heavydutyboots', 'Heavy-Duty Boots'],
  ['focussash', 'Focus Sash (Survives OHKO)'],
  ['leftovers', 'Leftovers (1/16 Recov.)'],
];

export interface CalcMonSpec {
  id: number; // National Dex #
  name: string;
  types: Array<number>;
  baseStats: Array<number>; // [HP, Atk, Def, SpA, SpD, Spe]
  abilities?: Array<string>;
}

export interface CalcSideState {
  pidx: number;
  lv: number;
  nat: number;
  item: string;
  ab: string;
  status: '' | 'brn' | 'par' | 'psn';
  ivs: [number, number, number, number, number, number];
  evs: [number, number, number, number, number, number];
  stages: [number, number, number, number, number, number]; // HP unused (0), Atk, Def, SpA, SpD, Spe
  moveId: number;
  moves: Array<number>;
  hpPct: number; // 1..100 current HP % (default 100)
  sourceLabel?: string;
}

export interface CalcFieldState {
  weather: '' | 'sun' | 'rain' | 'sand' | 'hail';
  terrain: '' | 'electric' | 'grassy' | 'psychic' | 'misty';
  crit: boolean;
  reflect: boolean;
  lightScreen: boolean;
  spread: boolean;
  helpingHand: boolean;
  gravity: boolean;
  trickRoom?: boolean;
  stealthRock?: boolean;
  tailwindA: boolean;
  tailwindB: boolean;
}

export interface SwitchInRankEntry {
  slotIndex: number;
  name: string;
  level: number;
  pidx: number;
  fainted: boolean;
  active: boolean;
  aiScore: number;
  bestMoveName: string;
  bestMoveEff: number;
  loPct: number;
  hiPct: number;
  ohkoChance: number;
  enemyFaster: boolean;
  speedTie: boolean;
  enemySpe: number;
  playerSpe: number;
  koVerdict: string;
}

export interface CalcMoveInfo {
  id: number;
  name: string;
  type: number;
  cat: number; // 0 Status, 1 Physical, 2 Special
  bp: number;
}

export interface CalcDamageResult {
  isStatus: boolean;
  immune: boolean;
  immuneReason?: string;
  eff: number;
  stab: boolean;
  stabMult: number;
  rolls: Array<number>;
  lo: number;
  hi: number;
  loPct: number;
  hiPct: number;
  maxHp: number;
  curHp: number;
  remMinPct: number;
  remMaxPct: number;
  koVerdict: string;
  koTier: 'ohko' | '2hko' | '3hko' | 'chip' | 'immune' | 'status';
  ohkoChance: number; // 0..100
  modifiers: Array<string>;
  summary: string;
}

export interface CalcSpeedComparison {
  speA: number;
  speB: number;
  faster: 'a' | 'b' | 'tie';
  diff: number;
}

const STAT_LABELS = ['HP', 'Atk', 'Def', 'SpA', 'SpD', 'Spe'] as const;

export function normKey(s: string | null | undefined): string {
  return String(s || '')
    .toLowerCase()
    .replaceAll(/[^a-z0-9]/g, '');
}

export function getNatureMultipliers(natId: number): { plus: number; minus: number; label: string } {
  const safe = Number.isFinite(natId) ? Math.max(0, Math.min(24, Math.floor(natId))) : 0;
  const p5 = Math.floor(safe / 5);
  const m5 = safe % 5;

  if (p5 === m5) {
    return { plus: -1, minus: -1, label: 'Neutral' };
  }

  const plus = required(G5_NAT_DISP[p5]);
  const minus = required(G5_NAT_DISP[m5]);

  return { plus, minus, label: `+${STAT_LABELS[plus]} / −${STAT_LABELS[minus]}` };
}

const natureIds = new Map<string, number>();
for (const [id, name] of NATURE_LIST.entries()) {
  natureIds.set(name, id);
  natureIds.set(normKey(name), id);
}

export function findNatureId(nameOrId: string | number | null | undefined): number {
  if (typeof nameOrId === 'number' && Number.isFinite(nameOrId)) {
    return Math.max(0, Math.min(24, Math.floor(nameOrId)));
  }

  const name = String(nameOrId || '');
  return natureIds.get(name) ?? natureIds.get(normKey(name)) ?? 0;
}

export function mapItemNameToCalcKey(itemName: string | null | undefined): string {
  const k = normKey(itemName);
  if (!k) return '';
  if (k === 'lifeorb') return 'lifeorb';
  if (k === 'choiceband') return 'choiceband';
  if (k === 'choicespecs') return 'choicespecs';
  if (k === 'choicescarf') return 'choicescarf';
  if (k === 'expertbelt') return 'expertbelt';
  if (k === 'muscleband') return 'muscleband';
  if (k === 'wiseglasses') return 'wiseglasses';
  if (k === 'assaultvest') return 'assaultvest';
  if (k === 'eviolite') return 'eviolite';
  if (k === 'lightball') return 'lightball';
  if (k === 'thickclub') return 'thickclub';
  if (k === 'airballoon' || k === 'heavydutyboots') return k;
  if (k === 'focussash') return 'focussash';
  if (k === 'leftovers' || k === 'blacksludge') return 'leftovers';
  if (k.endsWith('gem')) return 'gem';
  if (
    k.endsWith('plate') ||
    [
      'silkscarf',
      'charcoal',
      'mysticwater',
      'magnet',
      'miracleseed',
      'nevermeltice',
      'blackbelt',
      'poisonbarb',
      'softsand',
      'sharpbeak',
      'twistedspoon',
      'silverpowder',
      'hardstone',
      'spelltag',
      'dragonfang',
      'blackglasses',
      'metalcoat',
      'pixieplate',
      'oddincense',
      'rockincense',
      'roseincense',
      'seaincense',
      'waveincense',
    ].includes(k)
  ) {
    return 'typeboost';
  }

  return '';
}

export function calcRawStat(base: number, lv: number, iv: number, ev: number, isHp: boolean, natMult = 1): number {
  const cLv = Math.max(1, Math.min(100, Math.floor(lv || 50)));
  const cIv = Math.max(0, Math.min(31, Math.floor(iv ?? 31)));
  const cEv = Math.max(0, Math.min(252, Math.floor(ev ?? 0)));

  if (isHp) {
    if (base === 1) {
      return 1;
    }

    return Math.floor(((2 * base + cIv + Math.floor(cEv / 4)) * cLv) / 100) + cLv + 10;
  }

  const raw = Math.floor(((2 * base + cIv + Math.floor(cEv / 4)) * cLv) / 100) + 5;

  return Math.max(1, Math.floor(raw * natMult));
}

export function applyStatStage(stat: number, stage: number): number {
  const s = Math.max(-6, Math.min(6, Math.floor(stage || 0)));

  if (s > 0) {
    return Math.max(1, Math.floor((stat * (2 + s)) / 2));
  }

  if (s < 0) {
    return Math.max(1, Math.floor((stat * 2) / (2 - s)));
  }

  return Math.max(1, stat);
}

export function computeAllRawStats(
  mon: CalcMonSpec,
  side: CalcSideState,
): [number, number, number, number, number, number] {
  const nm = getNatureMultipliers(side.nat);
  const out: Array<number> = [];

  for (let i = 0; i < 6; i++) {
    const mult = i === 0 ? 1 : i === nm.plus ? 1.1 : i === nm.minus ? 0.9 : 1;
    out.push(calcRawStat(mon.baseStats[i] ?? 50, side.lv, side.ivs[i] ?? 31, side.evs[i] ?? 0, i === 0, mult));
  }

  return out as [number, number, number, number, number, number];
}

export function computeEffectiveSpeed(
  mon: CalcMonSpec,
  side: CalcSideState,
  weather: CalcFieldState['weather'],
  tailwind: boolean,
): number {
  const raw = computeAllRawStats(mon, side)[5];
  let spe = applyStatStage(raw, side.stages[5] || 0);
  const ab = normKey(side.ab);

  if (side.item === 'choicescarf') {
    spe = Math.floor(spe * 1.5);
  }

  if (weather === 'rain' && ab === 'swiftswim') {
    spe = Math.floor(spe * 2);
  }

  if (weather === 'sun' && ab === 'chlorophyll') {
    spe = Math.floor(spe * 2);
  }

  if (weather === 'sand' && ab === 'sandrush') {
    spe = Math.floor(spe * 2);
  }

  if (weather === 'hail' && ab === 'slushrush') {
    spe = Math.floor(spe * 2);
  }

  if (tailwind) {
    spe = Math.floor(spe * 2);
  }

  if (side.status === 'par' && ab !== 'quickfeet') {
    spe = Math.floor(spe * 0.5);
  }

  if (side.status && ab === 'quickfeet') {
    spe = Math.floor(spe * 1.5);
  }

  return Math.max(1, spe);
}

export function compareSpeeds(
  monA: CalcMonSpec,
  sideA: CalcSideState,
  monB: CalcMonSpec,
  sideB: CalcSideState,
  field: CalcFieldState,
): CalcSpeedComparison {
  const speA = computeEffectiveSpeed(monA, sideA, field.weather, field.tailwindA);
  const speB = computeEffectiveSpeed(monB, sideB, field.weather, field.tailwindB);

  const faster: 'a' | 'b' | 'tie' =
    speA === speB ? 'tie' : field.trickRoom ? (speA < speB ? 'a' : 'b') : speA > speB ? 'a' : 'b';

  return { speA, speB, faster, diff: Math.abs(speA - speB) };
}

const MOLD_BREAKER_ABS = new Set(['moldbreaker', 'teravolt', 'turboblaze']);

const PUNCH_MOVES = new Set([
  'bulletpunch',
  'cometpunch',
  'dizzypunch',
  'drainpunch',
  'dynamicpunch',
  'firepunch',
  'focuspunch',
  'hammerarm',
  'icepunch',
  'machpunch',
  'megapunch',
  'meteormash',
  'poweruppunch',
  'shadowpunch',
  'skyuppercut',
  'thunderpunch',
  'plasmafists',
  'wickedblow',
]);

const BITE_MOVES = new Set([
  'bite',
  'crunch',
  'firefang',
  'icefang',
  'thunderfang',
  'poisonfang',
  'hyperfang',
  'psychicfangs',
  'jawlock',
  'fishiousrend',
]);

const PULSE_MOVES = new Set(['aurasphere', 'darkpulse', 'dragonpulse', 'waterpulse', 'originpulse', 'terrainpulse']);

const RECOIL_MOVES = new Set([
  'bravebird',
  'doubleedge',
  'flareblitz',
  'headcharge',
  'headsmash',
  'highjumpkick',
  'jumpkick',
  'submission',
  'takedown',
  'volttackle',
  'wildcharge',
  'woodhammer',
  'wavecrash',
]);

export function calculateDamage(
  atkMon: CalcMonSpec,
  atkSide: CalcSideState,
  defMon: CalcMonSpec,
  defSide: CalcSideState,
  move: CalcMoveInfo,
  field: CalcFieldState,
): CalcDamageResult {
  const defStats = computeAllRawStats(defMon, defSide);
  const maxHp = defStats[0];
  let srChip = 0;
  if (field.stealthRock && defSide.item !== 'heavydutyboots' && normKey(defSide.ab) !== 'magicguard') {
    let rockEff = 1;

    for (const dt of defMon.types) {
      rockEff *= TYPE_CHART[TYPE_ID.Rock]?.[dt] ?? 1;
    }

    srChip = Math.max(1, Math.floor((maxHp * rockEff) / 8));
  }

  const baseCurHp = Math.max(1, Math.round((maxHp * Math.max(1, Math.min(100, defSide.hpPct ?? 100))) / 100));
  const curHp = Math.max(1, baseCurHp - srChip);

  if (!move || move.bp <= 0 || move.cat === 0) {
    return {
      isStatus: true,
      immune: false,
      eff: 1,
      stab: false,
      stabMult: 1,
      rolls: [],
      lo: 0,
      hi: 0,
      loPct: 0,
      hiPct: 0,
      maxHp,
      curHp,
      remMinPct: Math.round((curHp / maxHp) * 100),
      remMaxPct: Math.round((curHp / maxHp) * 100),
      koVerdict: 'Status Move',
      koTier: 'status',
      ohkoChance: 0,
      modifiers: [],
      summary: `${atkMon.name}'s ${move?.name || 'Move'} is a Status move (0 base power).`,
    };
  }

  const abA = normKey(atkSide.ab);
  const abB = normKey(defSide.ab);
  const ignoreDefAb = MOLD_BREAKER_ABS.has(abA);
  const activeDefAb = ignoreDefAb ? '' : abB;
  const mvKey = normKey(move.name);
  const modifiers: Array<string> = [];

  // Move type overrides from -ate abilities
  let moveType = move.type;
  let ateBoost = false;

  if (moveType === TYPE_ID.Normal) {
    if (abA === 'pixilate') {
      moveType = TYPE_ID.Fairy;
      ateBoost = true;
      modifiers.push('Pixilate');
    } else if (abA === 'aerilate') {
      moveType = TYPE_ID.Flying;
      ateBoost = true;
      modifiers.push('Aerilate');
    } else if (abA === 'refrigerate') {
      moveType = TYPE_ID.Ice;
      ateBoost = true;
      modifiers.push('Refrigerate');
    } else if (abA === 'galvanize') {
      moveType = TYPE_ID.Electric;
      ateBoost = true;
      modifiers.push('Galvanize');
    }
  }

  // Type effectiveness (with Gravity + Scrappy handling)
  let eff = 1;

  for (const dt of defMon.types) {
    let m = TYPE_CHART[moveType]?.[dt] ?? 1;
    if ((field.gravity || mvKey === 'thousandarrows') && moveType === TYPE_ID.Ground && dt === TYPE_ID.Flying) m = 1; // Ground hits Flying under Gravity
    if (
      (abA === 'scrappy' || abA === 'mindseye') &&
      (moveType === TYPE_ID.Normal || moveType === TYPE_ID.Fighting) &&
      dt === TYPE_ID.Ghost
    )
      m = 1;
    eff *= m;
  }

  // Ability-based immunities
  let immuneReason = '';

  if (eff === 0) {
    immuneReason = 'Type Immunity';
  } else if (
    defSide.item === 'airballoon' &&
    moveType === TYPE_ID.Ground &&
    !field.gravity &&
    mvKey !== 'thousandarrows'
  ) {
    immuneReason = 'Air Balloon';
  } else if (
    (activeDefAb === 'levitate' || activeDefAb === 'eelevate') &&
    mvKey !== 'thousandarrows' &&
    moveType === TYPE_ID.Ground &&
    !field.gravity
  ) {
    immuneReason = defSide.ab;
  } else if (activeDefAb === 'flashfire' && moveType === TYPE_ID.Fire) {
    immuneReason = 'Flash Fire';
  } else if (
    (activeDefAb === 'waterabsorb' || activeDefAb === 'stormdrain' || activeDefAb === 'dryskin') &&
    moveType === TYPE_ID.Water
  ) {
    immuneReason = defSide.ab;
  } else if (
    (activeDefAb === 'voltabsorb' || activeDefAb === 'lightningrod' || activeDefAb === 'motordrive') &&
    moveType === TYPE_ID.Electric
  ) {
    immuneReason = defSide.ab;
  } else if (activeDefAb === 'sapsipper' && moveType === TYPE_ID.Grass) {
    immuneReason = 'Sap Sipper';
  } else if (activeDefAb === 'eartheater' && moveType === TYPE_ID.Ground) {
    immuneReason = 'Earth Eater';
  } else if (activeDefAb === 'wonderguard' && eff < 2) {
    immuneReason = 'Wonder Guard';
  }

  if (immuneReason) {
    return {
      isStatus: false,
      immune: true,
      immuneReason,
      eff: 0,
      stab: false,
      stabMult: 1,
      rolls: Array(16).fill(0),
      lo: 0,
      hi: 0,
      loPct: 0,
      hiPct: 0,
      maxHp,
      curHp,
      remMinPct: Math.round((curHp / maxHp) * 100),
      remMaxPct: Math.round((curHp / maxHp) * 100),
      koVerdict: `Immune (${immuneReason})`,
      koTier: 'immune',
      ohkoChance: 0,
      modifiers: [immuneReason],
      summary: `Lv ${atkSide.lv} ${atkMon.name} ${move.name} vs. Lv ${defSide.lv} ${defMon.name}: 0 HP (0%)  -  Immune (${immuneReason})`,
    };
  }

  const isPhys = move.cat === 1;
  const atkStats = computeAllRawStats(atkMon, atkSide);
  const atkIdx = mvKey === 'bodypress' ? 2 : isPhys ? 1 : 3;
  if (atkIdx === 2) modifiers.push('Body Press (Defense)');
  const defIdx = isPhys ? 2 : 4;

  // Crits ignore negative attacker stages and positive defender stages
  const rawAtkStage = atkSide.stages[atkIdx] || 0;
  const rawDefStage = defSide.stages[defIdx] || 0;
  const effAtkStage = field.crit ? Math.max(0, rawAtkStage) : rawAtkStage;
  const effDefStage = field.crit ? Math.min(0, rawDefStage) : rawDefStage;

  let atk = applyStatStage(atkStats[atkIdx], effAtkStage);
  let def = applyStatStage(defStats[defIdx], effDefStage);

  // Offense stat modifiers (Items & Abilities)
  if (isPhys && atkSide.item === 'choiceband') {
    atk = Math.floor(atk * 1.5);
    modifiers.push('Choice Band');
  }

  if (!isPhys && atkSide.item === 'choicespecs') {
    atk = Math.floor(atk * 1.5);
    modifiers.push('Choice Specs');
  }

  if (atkSide.item === 'lightball' && atkMon.id === 25) {
    atk = Math.floor(atk * 2);
    modifiers.push('Light Ball');
  }

  if (isPhys && atkSide.item === 'thickclub' && (atkMon.id === 104 || atkMon.id === 105)) {
    atk = Math.floor(atk * 2);
    modifiers.push('Thick Club');
  }

  if (isPhys && (abA === 'hugepower' || abA === 'purepower')) {
    atk = Math.floor(atk * 2);
    modifiers.push(atkSide.ab);
  }

  if (isPhys && abA === 'hustle') {
    atk = Math.floor(atk * 1.5);
    modifiers.push('Hustle');
  }

  if (isPhys && abA === 'gorillatactics') {
    atk = Math.floor(atk * 1.5);
    modifiers.push('Gorilla Tactics');
  }

  if (isPhys && abA === 'guts' && atkSide.status) {
    atk = Math.floor(atk * 1.5);
    modifiers.push('Guts');
  }

  if (!isPhys && abA === 'solarpower' && field.weather === 'sun') {
    atk = Math.floor(atk * 1.5);
    modifiers.push('Solar Power');
  }

  if (activeDefAb === 'thickfat' && (moveType === TYPE_ID.Fire || moveType === TYPE_ID.Ice)) {
    atk = Math.floor(atk * 0.5);
    modifiers.push('Thick Fat');
  }

  // Defense stat modifiers (Items, Weather & Abilities)
  if (!isPhys && defSide.item === 'assaultvest') {
    def = Math.floor(def * 1.5);
    modifiers.push('Assault Vest');
  }

  if (defSide.item === 'eviolite') {
    def = Math.floor(def * 1.5);
    modifiers.push('Eviolite');
  }

  if (field.weather === 'sand' && !isPhys && defMon.types.includes(TYPE_ID.Rock)) {
    def = Math.floor(def * 1.5);
    modifiers.push('Sand SpD');
  }

  if (field.weather === 'hail' && isPhys && defMon.types.includes(TYPE_ID.Ice)) {
    def = Math.floor(def * 1.5);
    modifiers.push('Snow Def');
  }

  if (isPhys && activeDefAb === 'furcoat') {
    def = Math.floor(def * 2);
    modifiers.push('Fur Coat');
  }

  if (isPhys && activeDefAb === 'marvelscale' && defSide.status) {
    def = Math.floor(def * 1.5);
    modifiers.push('Marvel Scale');
  }

  // Base Power modifiers
  let power = move.bp;

  if (abA === 'technician' && power <= 60) {
    power = Math.floor(power * 1.5);
    modifiers.push('Technician');
  }

  if (ateBoost) {
    power = Math.floor(power * 1.2);
  }

  if (abA === 'sheerforce') {
    power = Math.floor(power * 1.3);
    modifiers.push('Sheer Force');
  }

  if (abA === 'toughclaws' && isPhys) {
    power = Math.floor(power * 1.3);
    modifiers.push('Tough Claws');
  }

  if (abA === 'ironfist' && PUNCH_MOVES.has(mvKey)) {
    power = Math.floor(power * 1.2);
    modifiers.push('Iron Fist');
  }

  if (abA === 'strongjaw' && BITE_MOVES.has(mvKey)) {
    power = Math.floor(power * 1.5);
    modifiers.push('Strong Jaw');
  }

  if (abA === 'megalauncher' && PULSE_MOVES.has(mvKey)) {
    power = Math.floor(power * 1.5);
    modifiers.push('Mega Launcher');
  }

  if (abA === 'reckless' && RECOIL_MOVES.has(mvKey)) {
    power = Math.floor(power * 1.2);
    modifiers.push('Reckless');
  }

  if (
    abA === 'sandforce' &&
    field.weather === 'sand' &&
    (moveType === TYPE_ID.Ground || moveType === TYPE_ID.Rock || moveType === TYPE_ID.Steel)
  ) {
    power = Math.floor(power * 1.3);
    modifiers.push('Sand Force');
  }

  if (abA === 'analytic') {
    power = Math.floor(power * 1.3);
    modifiers.push('Analytic');
  }

  if (
    (field.terrain === 'electric' && moveType === TYPE_ID.Electric) ||
    (field.terrain === 'grassy' && moveType === TYPE_ID.Grass) ||
    (field.terrain === 'psychic' && moveType === TYPE_ID.Psychic)
  ) {
    power = Math.floor(power * 1.3);
    modifiers.push(`${field.terrain.charAt(0).toUpperCase()}${field.terrain.slice(1)} Terrain`);
  }

  if (field.terrain === 'misty' && moveType === TYPE_ID.Dragon) {
    power = Math.floor(power * 0.5);
    modifiers.push('Misty Terrain');
  }

  if (atkSide.item === 'muscleband' && isPhys) {
    power = Math.floor(power * 1.1);
    modifiers.push('Muscle Band');
  }

  if (atkSide.item === 'wiseglasses' && !isPhys) {
    power = Math.floor(power * 1.1);
    modifiers.push('Wise Glasses');
  }

  if (atkSide.item === 'typeboost') {
    power = Math.floor(power * 1.2);
    modifiers.push('Type Boost');
  }

  if (atkSide.item === 'gem') {
    power = Math.floor(power * 1.3);
    modifiers.push('Type Gem');
  }

  if (field.helpingHand) {
    power = Math.floor(power * 1.5);
    modifiers.push('Helping Hand');
  }

  if (activeDefAb === 'heatproof' && moveType === TYPE_ID.Fire) {
    power = Math.floor(power * 0.5);
    modifiers.push('Heatproof');
  }

  if (activeDefAb === 'dryskin' && moveType === TYPE_ID.Fire) {
    power = Math.floor(power * 1.25);
    modifiers.push('Dry Skin');
  }

  let baseDmg =
    Math.floor(Math.floor((Math.floor((2 * atkSide.lv) / 5 + 2) * power * atk) / Math.max(1, def)) / 50) + 2;

  if (field.spread) {
    baseDmg = Math.floor(baseDmg * 0.75);
    modifiers.push('Spread 0.75×');
  }

  if (
    (field.weather === 'sun' && moveType === TYPE_ID.Fire) ||
    (field.weather === 'rain' && moveType === TYPE_ID.Water)
  ) {
    baseDmg = Math.floor(baseDmg * 1.5);
    modifiers.push(field.weather === 'sun' ? 'Sun 1.5×' : 'Rain 1.5×');
  }

  if (
    (field.weather === 'sun' && moveType === TYPE_ID.Water) ||
    (field.weather === 'rain' && moveType === TYPE_ID.Fire)
  ) {
    baseDmg = Math.floor(baseDmg * 0.5);
    modifiers.push(field.weather === 'sun' ? 'Sun 0.5×' : 'Rain 0.5×');
  }

  if (field.crit) {
    const critMult = abA === 'sniper' ? 2.25 : 1.5;
    baseDmg = Math.floor(baseDmg * critMult);
    modifiers.push(abA === 'sniper' ? 'Sniper Crit' : 'Crit');
  }

  const stab = atkMon.types.includes(moveType);
  const stabMult = stab ? (abA === 'adaptability' ? 2 : 1.5) : 1;

  if (stab && abA === 'adaptability') {
    modifiers.push('Adaptability');
  }

  const burnPen = isPhys && atkSide.status === 'brn' && abA !== 'guts';

  if (burnPen) {
    modifiers.push('Burned');
  }

  const screenPen = !field.crit && ((isPhys && field.reflect) || (!isPhys && field.lightScreen));

  if (screenPen) {
    modifiers.push(isPhys ? 'Reflect' : 'Light Screen');
  }

  const filterPen =
    eff >= 2 && (activeDefAb === 'filter' || activeDefAb === 'solidrock' || activeDefAb === 'prismarmor');

  if (filterPen) {
    modifiers.push(defSide.ab);
  }

  const multiscalePen =
    (defSide.hpPct ?? 100) >= 100 && (activeDefAb === 'multiscale' || activeDefAb === 'shadowshield');

  if (multiscalePen) {
    modifiers.push(defSide.ab);
  }

  const iceScalesPen = !isPhys && activeDefAb === 'icescales';

  if (iceScalesPen) {
    modifiers.push('Ice Scales');
  }

  const tintedLens = eff < 1 && abA === 'tintedlens';

  if (tintedLens) {
    modifiers.push('Tinted Lens');
  }

  if (atkSide.item === 'lifeorb') {
    modifiers.push('Life Orb');
  }

  if (atkSide.item === 'expertbelt' && eff >= 2) {
    modifiers.push('Expert Belt');
  }

  const rolls: Array<number> = [];

  for (let r = 85; r <= 100; r++) {
    let d = Math.floor((baseDmg * r) / 100);

    if (stab) {
      d = Math.floor(d * stabMult);
    }

    d = Math.floor(d * eff);

    if (burnPen) {
      d = Math.floor(d * 0.5);
    }

    if (screenPen) {
      d = Math.floor(d * 0.5);
    }

    if (filterPen) {
      d = Math.floor(d * 0.75);
    }

    if (multiscalePen) {
      d = Math.floor(d * 0.5);
    }

    if (iceScalesPen) {
      d = Math.floor(d * 0.5);
    }

    if (tintedLens) {
      d = Math.floor(d * 2);
    }

    if (atkSide.item === 'lifeorb') {
      d = Math.floor(d * 1.3);
    }

    if (atkSide.item === 'expertbelt' && eff >= 2) {
      d = Math.floor(d * 1.2);
    }

    rolls.push(Math.max(1, d));
  }

  // Keep raw rolls for damage ranges. Survival changes actual KO odds and HP.
  const survival =
    curHp === maxHp && required(rolls[15]) >= curHp
      ? defSide.item === 'focussash'
        ? 'Focus Sash'
        : activeDefAb === 'sturdy'
          ? 'Sturdy'
          : ''
      : '';
  const lo = required(rolls[0]);
  const hi = required(rolls[15]);
  const loPct = Number(((lo / maxHp) * 100).toFixed(1));
  const hiPct = Number(((hi / maxHp) * 100).toFixed(1));
  const floorPct = survival ? Number((100 / maxHp).toFixed(1)) : 0;
  const remMinPct = Math.max(floorPct, Number((((curHp - hi) / maxHp) * 100).toFixed(1)));
  const remMaxPct = Math.max(floorPct, Number((((curHp - lo) / maxHp) * 100).toFixed(1)));

  const ohkoCount = survival ? 0 : rolls.filter((d) => d >= curHp).length;
  const ohkoChance = Number(((ohkoCount / 16) * 100).toFixed(1));

  if (srChip > 0) {
    modifiers.push(`Stealth Rock (-${srChip})`);
  }

  let koVerdict = '';
  let koTier: CalcDamageResult['koTier'] = 'chip';
  if (survival) {
    koVerdict = `${survival} prevents a one-hit KO (1 HP on lethal rolls)`;
    modifiers.push(survival);
    koTier = lo * 2 >= curHp ? '2hko' : 'chip';
  } else if (ohkoCount === 16) {
    koVerdict = 'Guaranteed OHKO';
    koTier = 'ohko';
  } else if (ohkoCount > 0) {
    koVerdict = `${Math.round(ohkoChance)}% chance to OHKO`;
    koTier = 'ohko';
  } else if (lo * 2 >= curHp) {
    koVerdict = 'Guaranteed 2HKO';
    koTier = '2hko';
  } else if (hi * 2 >= curHp) {
    koVerdict = 'Possible 2HKO';
    koTier = '2hko';
  } else if (lo * 3 >= curHp) {
    koVerdict = 'Guaranteed 3HKO';
    koTier = '3hko';
  } else if (hi * 3 >= curHp) {
    koVerdict = 'Possible 3HKO';
    koTier = '3hko';
  } else {
    const minHits = Math.ceil(curHp / Math.max(1, hi));
    const maxHits = Math.ceil(curHp / Math.max(1, lo));
    koVerdict = minHits === maxHits ? `Guaranteed ${minHits}HKO` : `${minHits}–${maxHits}HKO`;
    koTier = 'chip';
  }

  const summary = `Lv ${atkSide.lv} ${atkMon.name} ${move.name} vs. Lv ${defSide.lv} ${defMon.name}: ${lo}–${hi} HP (${loPct}%–${hiPct}%)  -  ${koVerdict}`;

  return {
    isStatus: false,
    immune: false,
    eff,
    stab,
    stabMult,
    rolls,
    lo,
    hi,
    loPct,
    hiPct,
    maxHp,
    curHp,
    remMinPct,
    remMaxPct,
    koVerdict,
    koTier,
    ohkoChance,
    modifiers,
    summary,
  };
}

/**
 * Approximate post-KO switch ranking. The engine also evaluates incoming pressure.
 * Scores each remaining enemy Pokémon by max(move.bp * typeEff) against playerMon
 * (0 if blocked by ability immunity), with live damage %, OHKO %, and speed check.
 */
export function rankGen5SwitchIn(
  playerMon: CalcMonSpec,
  playerSide: CalcSideState,
  enemyTeam: Array<{
    mon: CalcMonSpec;
    side: CalcSideState;
    moves: CalcMoveInfo[];
    pidx: number;
    fainted?: boolean;
    active?: boolean;
  }>,
  field: CalcFieldState,
): Array<SwitchInRankEntry> {
  const enemyField: CalcFieldState = {
    ...field,
    tailwindA: field.tailwindB,
    tailwindB: field.tailwindA,
    stealthRock: false,
  };

  const results: Array<SwitchInRankEntry> = enemyTeam.map((slot, idx) => {
    let bestScore = -1;
    let bestRes: CalcDamageResult | null = null;
    let bestMoveName = ' - ';
    let bestMoveEff = 1;

    for (const mv of slot.moves) {
      if (!mv || mv.cat === 0 || mv.bp <= 0) {
        continue;
      }

      const res = calculateDamage(slot.mon, slot.side, playerMon, playerSide, mv, enemyField);
      const aiScore = Math.round(mv.bp * res.eff);

      if (aiScore > bestScore || (aiScore === bestScore && bestRes && res.hiPct > bestRes.hiPct)) {
        bestScore = aiScore;
        bestRes = res;
        bestMoveName = mv.name;
        bestMoveEff = res.eff;
      }
    }

    const enemySpe = computeEffectiveSpeed(slot.mon, slot.side, field.weather, field.tailwindB);
    const playerSpe = computeEffectiveSpeed(playerMon, playerSide, field.weather, field.tailwindA);
    const speedTie = enemySpe === playerSpe;
    const enemyFaster = field.trickRoom ? enemySpe < playerSpe : enemySpe > playerSpe;

    return {
      slotIndex: idx,
      name: slot.mon.name,
      level: slot.side.lv,
      pidx: slot.pidx,
      fainted: Boolean(slot.fainted),
      active: Boolean(slot.active),
      aiScore: Math.max(0, bestScore),
      bestMoveName,
      bestMoveEff,
      loPct: bestRes ? bestRes.loPct : 0,
      hiPct: bestRes ? bestRes.hiPct : 0,
      ohkoChance: bestRes ? bestRes.ohkoChance : 0,
      enemyFaster,
      speedTie,
      enemySpe,
      playerSpe,
      koVerdict: bestRes ? bestRes.koVerdict : 'No damaging moves',
    };
  });

  return results.sort((a, b) => {
    if (a.fainted !== b.fainted) {
      return a.fainted ? 1 : -1;
    }

    if (a.active !== b.active) {
      return a.active ? 1 : -1;
    }

    if (b.aiScore !== a.aiScore) {
      return b.aiScore - a.aiScore;
    }

    if (b.hiPct !== a.hiPct) {
      return b.hiPct - a.hiPct;
    }

    return a.slotIndex - b.slotIndex;
  });
}
