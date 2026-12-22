import { required } from './required';
// Pure Gen 5 Battle Damage Calculator & Speed Matchup Engine
// Used by the Boundless Black 2 Vol. II Companion Suite (web/src/lib/profile-engine.js).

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
  ['oranberry', 'Oran Berry (+10 HP)'],
  ['sitrusberry', 'Sitrus Berry (+¼ HP)'],
  ['loadeddice', 'Loaded Dice (~4-Hit)'],
  ['punchingglove', 'Punching Glove (1.1× Punch)'],
  ['metronome', 'Metronome (Consecutive)'],
  ['souldew', 'Soul Dew (1.2× Lati@s)'],
  ['adamantorb', 'Adamant Orb (1.2× Dialga)'],
  ['lustrousorb', 'Lustrous Orb (1.2× Palkia)'],
  ['griseousorb', 'Griseous Orb (1.2× Giratina)'],
  ['ironball', 'Iron Ball (0.5× Spe / Grounded)'],
  ['boosterenergy', 'Booster Energy (Paradox)'],
  ['widelens', 'Wide Lens (Pop. Bomb)'],
  ['megastone', 'Mega Stone (Unremovable)'],
  ['other', 'Other Held Item'],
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
  status: '' | 'brn' | 'par' | 'psn' | 'tox' | 'frz' | 'slp';
  liveHp?: number;
  liveStats?: CalcSideState['ivs'];
  liveTypes?: Array<number>;
  ivs: [number, number, number, number, number, number];
  evs: [number, number, number, number, number, number];
  stages: [number, number, number, number, number, number]; // HP unused (0), Atk, Def, SpA, SpD, Spe
  moveId: number;
  moves: Array<number>;
  hpPct: number; // 1..100 current HP % (default 100)
  faintedAllies?: number; // 0..5 fainted teammates (for Supreme Overlord)
  charged?: boolean; // Electromorphosis / Charge next-Electric 2×
  switchedIn?: boolean; // Defender switched in this turn (for Stakeout 2×)
  metronomeCount?: number; // 0..5 consecutive uses (for Metronome item)
  sourceLabel?: string;
}

export interface CalcFieldState {
  weather: '' | 'sun' | 'rain' | 'sand' | 'hail';
  terrain: '' | 'electric' | 'grassy' | 'psychic' | 'misty';
  crit: boolean;
  reflect: boolean;
  lightScreen: boolean;
  auroraVeil?: boolean;
  doubles?: boolean;
  spread: boolean;
  helpingHand: boolean;
  amplifiers?: boolean;
  gravity: boolean;
  trickRoom?: boolean;
  stealthRock?: boolean;
  spikes?: number;
  toxicSpikes?: number;
  stickyWeb?: boolean;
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
  rankScore: number;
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
  survival?: string;
  effectiveBp?: number;
  effMoveType?: number;
  modifiers: Array<string>;
  summary: string;
}

export function projectedDamage({ lo, hi, curHp, survival }: CalcDamageResult) {
  if (!survival) {
    return { lo, hi };
  }
  const limit = Math.max(0, curHp - 1);
  return { lo: Math.min(lo, limit), hi: Math.min(hi, limit) };
}

export interface CalcSpeedComparison {
  speA: number;
  speB: number;
  faster: 'a' | 'b' | 'tie';
  diff: number;
}

export const STAT_LABELS = ['HP', 'Atk', 'Def', 'SpA', 'SpD', 'Spe'] as const;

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
  if (!k || k === 'none') {
    return '';
  }
  if (k === 'lifeorb') {
    return 'lifeorb';
  }
  if (k === 'choiceband') {
    return 'choiceband';
  }
  if (k === 'choicespecs') {
    return 'choicespecs';
  }
  if (k === 'choicescarf') {
    return 'choicescarf';
  }
  if (k === 'expertbelt') {
    return 'expertbelt';
  }
  if (k === 'muscleband') {
    return 'muscleband';
  }
  if (k === 'wiseglasses') {
    return 'wiseglasses';
  }
  if (k === 'assaultvest') {
    return 'assaultvest';
  }
  if (k === 'eviolite') {
    return 'eviolite';
  }
  if (k === 'lightball') {
    return 'lightball';
  }
  if (k === 'thickclub') {
    return 'thickclub';
  }
  if (k === 'airballoon' || k === 'heavydutyboots') {
    return k;
  }
  if (k === 'focussash' || k === 'oranberry' || k === 'sitrusberry') {
    return k;
  }
  if (k === 'leftovers' || k === 'blacksludge') {
    return 'leftovers';
  }
  if (k === 'loadeddice') {
    return 'loadeddice';
  }
  if (k === 'punchingglove') {
    return 'punchingglove';
  }
  if (k === 'metronome') {
    return 'metronome';
  }
  if (k === 'boosterenergy') {
    return 'boosterenergy';
  }
  if (k === 'widelens') {
    return 'widelens';
  }
  if (k === 'souldew' || k === 'adamantorb' || k === 'lustrousorb' || k === 'griseousorb') {
    return k;
  }
  if (
    k === 'redorb' ||
    k === 'blueorb' ||
    k === 'megastone' ||
    ((k.endsWith('ite') || k.endsWith('itex') || k.endsWith('itey') || k.endsWith('iteg')) && k !== 'eviolite')
  ) {
    return 'megastone';
  }
  const RESIST_BERRY_MAP: Record<string, number> = {
    chilanberry: TYPE_ID.Normal,
    chopleberry: TYPE_ID.Fighting,
    cobaberry: TYPE_ID.Flying,
    kebiaberry: TYPE_ID.Poison,
    shucaberry: TYPE_ID.Ground,
    chartiberry: TYPE_ID.Rock,
    tangaberry: TYPE_ID.Bug,
    kasibberry: TYPE_ID.Ghost,
    babiriberry: TYPE_ID.Steel,
    occaberry: TYPE_ID.Fire,
    passhoberry: TYPE_ID.Water,
    rindoberry: TYPE_ID.Grass,
    wacanberry: TYPE_ID.Electric,
    payapaberry: TYPE_ID.Psychic,
    yacheberry: TYPE_ID.Ice,
    habanberry: TYPE_ID.Dragon,
    colburberry: TYPE_ID.Dark,
    roseliberry: TYPE_ID.Fairy,
  };
  if (k in RESIST_BERRY_MAP) {
    return `resistberry:${RESIST_BERRY_MAP[k]}`;
  }
  if (
    k === 'ironball' ||
    (k.startsWith('power') &&
      ['powerweight', 'powerbracer', 'powerbelt', 'powerlens', 'powerband', 'poweranklet'].includes(k))
  ) {
    return 'ironball';
  }
  const GEM_TYPE_MAP: Record<string, number> = {
    normalgem: TYPE_ID.Normal,
    fightinggem: TYPE_ID.Fighting,
    flyinggem: TYPE_ID.Flying,
    poisongem: TYPE_ID.Poison,
    groundgem: TYPE_ID.Ground,
    rockgem: TYPE_ID.Rock,
    buggem: TYPE_ID.Bug,
    ghostgem: TYPE_ID.Ghost,
    steelgem: TYPE_ID.Steel,
    firegem: TYPE_ID.Fire,
    watergem: TYPE_ID.Water,
    grassgem: TYPE_ID.Grass,
    electricgem: TYPE_ID.Electric,
    psychicgem: TYPE_ID.Psychic,
    icegem: TYPE_ID.Ice,
    dragongem: TYPE_ID.Dragon,
    darkgem: TYPE_ID.Dark,
    fairygem: TYPE_ID.Fairy,
  };
  if (k in GEM_TYPE_MAP) {
    return `gem:${GEM_TYPE_MAP[k]}`;
  }
  if (k.endsWith('gem')) {
    return 'gem';
  }
  const TYPE_BOOST_MAP: Record<string, number> = {
    silkscarf: TYPE_ID.Normal,
    blackbelt: TYPE_ID.Fighting,
    fistplate: TYPE_ID.Fighting,
    sharpbeak: TYPE_ID.Flying,
    skyplate: TYPE_ID.Flying,
    poisonbarb: TYPE_ID.Poison,
    toxicplate: TYPE_ID.Poison,
    softsand: TYPE_ID.Ground,
    earthplate: TYPE_ID.Ground,
    hardstone: TYPE_ID.Rock,
    rockincense: TYPE_ID.Rock,
    stoneplate: TYPE_ID.Rock,
    silverpowder: TYPE_ID.Bug,
    insectplate: TYPE_ID.Bug,
    spelltag: TYPE_ID.Ghost,
    spookyplate: TYPE_ID.Ghost,
    metalcoat: TYPE_ID.Steel,
    ironplate: TYPE_ID.Steel,
    charcoal: TYPE_ID.Fire,
    flameplate: TYPE_ID.Fire,
    mysticwater: TYPE_ID.Water,
    seaincense: TYPE_ID.Water,
    waveincense: TYPE_ID.Water,
    splashplate: TYPE_ID.Water,
    miracleseed: TYPE_ID.Grass,
    roseincense: TYPE_ID.Grass,
    meadowplate: TYPE_ID.Grass,
    magnet: TYPE_ID.Electric,
    zapplate: TYPE_ID.Electric,
    twistedspoon: TYPE_ID.Psychic,
    oddincense: TYPE_ID.Psychic,
    mindplate: TYPE_ID.Psychic,
    nevermeltice: TYPE_ID.Ice,
    icicleplate: TYPE_ID.Ice,
    dragonfang: TYPE_ID.Dragon,
    dracoplate: TYPE_ID.Dragon,
    blackglasses: TYPE_ID.Dark,
    dreadplate: TYPE_ID.Dark,
    pixieplate: TYPE_ID.Fairy,
    fairyfeather: TYPE_ID.Fairy,
  };
  if (k in TYPE_BOOST_MAP) {
    return `typeboost:${TYPE_BOOST_MAP[k]}`;
  }
  if (k.endsWith('plate')) {
    return 'typeboost';
  }

  return 'other';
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
  if (side.liveStats) {
    return side.liveStats;
  }
  const nm = getNatureMultipliers(side.nat);
  const out: Array<number> = [];

  for (let i = 0; i < 6; i++) {
    const mult = i === 0 ? 1 : i === nm.plus ? 1.1 : i === nm.minus ? 0.9 : 1;
    out.push(calcRawStat(mon.baseStats[i] ?? 50, side.lv, side.ivs[i] ?? 31, side.evs[i] ?? 0, i === 0, mult));
  }

  return out as [number, number, number, number, number, number];
}

function paradoxBoostIdx(
  rawStats: [number, number, number, number, number, number],
  ab: string,
  item: string,
  weather: CalcFieldState['weather'],
  terrain: CalcFieldState['terrain'],
): number {
  const active =
    (ab === 'protosynthesis' && (weather === 'sun' || normKey(item) === 'boosterenergy')) ||
    (ab === 'quarkdrive' && (terrain === 'electric' || normKey(item) === 'boosterenergy'));
  if (!active) {
    return 0;
  }
  let bestIdx = 1;
  let bestVal = rawStats[1];
  for (let i = 2; i <= 5; i++) {
    const val = rawStats[i] ?? 0;
    if (val > bestVal) {
      bestVal = val;
      bestIdx = i;
    }
  }
  return bestIdx;
}

export function computeEffectiveSpeed(
  mon: CalcMonSpec,
  side: CalcSideState,
  weather: CalcFieldState['weather'],
  tailwind: boolean,
  terrain: CalcFieldState['terrain'] = '',
): number {
  const rawAll = computeAllRawStats(mon, side);
  let spe = applyStatStage(rawAll[5], side.stages[5] || 0);
  const ab = normKey(side.ab);

  if (paradoxBoostIdx(rawAll, ab, side.item, weather, terrain) === 5) {
    spe = Math.floor(spe * 1.5);
  }

  if (side.item === 'choicescarf') {
    spe = Math.floor(spe * 1.5);
  } else if (side.item === 'ironball') {
    spe = Math.floor(spe * 0.5);
  }

  if (ab === 'unburden' && !side.item) {
    spe = Math.floor(spe * 2);
  }

  if (terrain === 'electric' && ab === 'surgesurfer') {
    spe = Math.floor(spe * 2);
  }

  if (weather === 'rain' && (ab === 'swiftswim' || ab === 'rapidflow')) {
    spe = Math.floor(spe * 2);
  }

  if (ab === 'slowstart') {
    spe = Math.floor(spe * 0.5);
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

  // Vol. II Heavy Metal (-20% Speed) / Light Metal (+25% Speed) — mirrors src/vol2_abilities.c
  if (ab === 'heavymetal') {
    spe = Math.floor((spe * 3277) / 4096);
  } else if (ab === 'lightmetal') {
    spe = Math.floor((spe * 5120) / 4096);
  }

  return Math.max(1, spe);
}

const WEATHER_SUPPRESS_ABS = new Set(['canopy', 'cloudnine', 'airlock']);

export function compareSpeeds(
  monA: CalcMonSpec,
  sideA: CalcSideState,
  monB: CalcMonSpec,
  sideB: CalcSideState,
  field: CalcFieldState,
): CalcSpeedComparison {
  const weatherSuppressed = WEATHER_SUPPRESS_ABS.has(normKey(sideA.ab)) || WEATHER_SUPPRESS_ABS.has(normKey(sideB.ab));
  const effWeather: CalcFieldState['weather'] = weatherSuppressed ? '' : field.weather;
  const speA = computeEffectiveSpeed(monA, sideA, effWeather, field.tailwindA, field.terrain);
  const speB = computeEffectiveSpeed(monB, sideB, effWeather, field.tailwindB, field.terrain);

  const faster: 'a' | 'b' | 'tie' =
    speA === speB ? 'tie' : field.trickRoom ? (speA < speB ? 'a' : 'b') : speA > speB ? 'a' : 'b';

  return { speA, speB, faster, diff: Math.abs(speA - speB) };
}

export const MOLD_BREAKER_ABS = new Set(['moldbreaker', 'teravolt', 'turboblaze']);

const PUNCH_MOVES = new Set([
  'bulletpunch',
  'cometpunch',
  'dizzypunch',
  'doubleironbash',
  'drainpunch',
  'dynamicpunch',
  'firepunch',
  'focuspunch',
  'hammerarm',
  'headlongrush',
  'icehammer',
  'icepunch',
  'jetpunch',
  'machpunch',
  'megapunch',
  'meteormash',
  'plasmafists',
  'poweruppunch',
  'ragefist',
  'shadowpunch',
  'skyuppercut',
  'surgingstrikes',
  'thunderpunch',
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
  'aquafang',
]);

const PULSE_MOVES = new Set([
  'aurasphere',
  'darkpulse',
  'dragonpulse',
  'healpulse',
  'waterpulse',
  'originpulse',
  'terrainpulse',
]);

const RECOIL_MOVES = new Set([
  'axekick',
  'bravebird',
  'chloroblast',
  'doubleedge',
  'dracobarrage',
  'flareblitz',
  'headcharge',
  'headsmash',
  'hijumpkick',
  'jumpkick',
  'lightofruin',
  'submission',
  'supercellslam',
  'takedown',
  'volttackle',
  'wildcharge',
  'woodhammer',
  'wavecrash',
]);

const SLICE_MOVES = new Set([
  'aerialace',
  'aircutter',
  'airslash',
  'aquacutter',
  'behemothblade',
  'bitterblade',
  'ceaselessedge',
  'crosspoison',
  'cut',
  'furycutter',
  'kowtowcleave',
  'leafblade',
  'mightycleave',
  'nightslash',
  'populationbomb',
  'psychocut',
  'razorshell',
  'razorleaf',
  'sacredsword',
  'secretsword',
  'slash',
  'solarblade',
  'stoneaxe',
  'tachyoncutter',
  'xscissor',
]);

const SOUND_MOVES = new Set([
  'alluringvoice',
  'boomburst',
  'bugbuzz',
  'chatter',
  'clangingscales',
  'clangoroussoul',
  'disarmingvoice',
  'echoedvoice',
  'eeriespell',
  'hypervoice',
  'overdrive',
  'psychicnoise',
  'relicsong',
  'round',
  'snarl',
  'snore',
  'sparklingaria',
  'torchsong',
  'uproar',
]);

const WIND_MOVES = new Set([
  'aeroblast',
  'aircutter',
  'airslash',
  'bleakwindstorm',
  'blizzard',
  'fairywind',
  'gust',
  'heatwave',
  'hurricane',
  'icywind',
  'ominouswind',
  'petalblizzard',
  'razorwind',
  'sandsearstorm',
  'silverwind',
  'springtidestorm',
  'twister',
  'wildboltstorm',
]);

const NON_CONTACT_PHYS_MOVES = new Set([
  'aquacutter',
  'attackorder',
  'aurawheel',
  'barrage',
  'barbbarrage',
  'beakblast',
  'beatup',
  'boneclub',
  'bonemerang',
  'bonerush',
  'bulldoze',
  'bulletseed',
  'diamondstorm',
  'dragondarts',
  'drumbeating',
  'earthquake',
  'eggbomb',
  'explosion',
  'feint',
  'fissure',
  'fling',
  'flowertrick',
  'freezeshock',
  'fusionbolt',
  'gigatonhammer',
  'glaciallance',
  'gravapple',
  'gunkshot',
  'hyperspacefury',
  'iceshard',
  'iciclecrash',
  'iciclespear',
  'ivycudgel',
  'landswrath',
  'lastrespects',
  'leafage',
  'magnitude',
  'magnetbomb',
  'metalburst',
  'meteorassault',
  'mountaingale',
  'naturalgift',
  'payday',
  'petalblizzard',
  'pinmissile',
  'poisonsting',
  'poltergeist',
  'precipiceblades',
  'present',
  'psychocut',
  'pyroball',
  'ragingfury',
  'razorleaf',
  'rockblast',
  'rockslide',
  'rockthrow',
  'rocktomb',
  'rockwrecker',
  'sacredfire',
  'saltcure',
  'sandtomb',
  'sappyseed',
  'scaleshot',
  'secretpower',
  'seedbomb',
  'selfdestruct',
  'shadowbone',
  'skyattack',
  'smackdown',
  'spikecannon',
  'spiritshackle',
  'stoneedge',
  'thousandarrows',
  'thousandwaves',
  'triplearrows',
  'twineedle',
]);

const CONTACT_SPEC_MOVES = new Set([
  'drainingkiss',
  'electrodrift',
  'finalgambit',
  'grassknot',
  'infestation',
  'petaldance',
  'soulrobbery',
  'trumpcard',
  'wringout',
]);

const BULLET_MOVES = new Set([
  'acidspray',
  'aurasphere',
  'barrage',
  'beakblast',
  'bulletseed',
  'eggbomb',
  'electroball',
  'energyball',
  'focusblast',
  'gyroball',
  'iceball',
  'magnetbomb',
  'mistball',
  'mudbomb',
  'octazooka',
  'pollenpuff',
  'pyroball',
  'rockblast',
  'rockwrecker',
  'searingshot',
  'seedbomb',
  'shadowball',
  'sludgebomb',
  'syrupbomb',
  'weatherball',
  'zapcannon',
]);

const PRIORITY_DMG_MOVES = new Set([
  'accelerock',
  'aquajet',
  'bide',
  'bulletpunch',
  'extremespeed',
  'fakeout',
  'feint',
  'firstimpression',
  'iceshard',
  'jetpunch',
  'machpunch',
  'quickattack',
  'shadowsneak',
  'suckerpunch',
  'thunderclap',
  'upperhand',
  'vacuumwave',
  'watershuriken',
  'zippyzap',
]);

const ALWAYS_CRIT_MOVES = new Set([
  'flowertrick',
  'frostbreath',
  'stormthrow',
  'surgingstrikes',
  'wickedblow',
  'zippyzap',
]);

const TWO_HIT_MOVES = new Set([
  'bonemerang',
  'doublehit',
  'doubleironbash',
  'doublekick',
  'dragondarts',
  'dualchop',
  'dualwingbeat',
  'geargrind',
  'tachyoncutter',
  'twinbeam',
  'twineedle',
]);

const MULTI_HIT_MOVES = new Set([
  'armthrust',
  'barrage',
  'bonerush',
  'bulletseed',
  'cometpunch',
  'doubleslap',
  'furyattack',
  'furyswipes',
  'iciclespear',
  'pinmissile',
  'rockblast',
  'scaleshot',
  'spikecannon',
  'tailslap',
  'watershuriken',
]);

const SHEER_FORCE_MOVES = new Set([
  'acid',
  'acidspray',
  'airslash',
  'alluringvoice',
  'ancientpower',
  'appleacid',
  'aquastep',
  'astonish',
  'aurawheel',
  'aurorabeam',
  'axekick',
  'barbbarrage',
  'bite',
  'bittermalice',
  'blazekick',
  'blazingtorque',
  'bleakwindstorm',
  'blizzard',
  'blueflare',
  'bodyslam',
  'boltstrike',
  'boneclub',
  'bounce',
  'breakingswipe',
  'bubble',
  'bubblebeam',
  'bugbuzz',
  'bulldoze',
  'burningjealousy',
  'chargebeam',
  'chatter',
  'chillingwater',
  'confusion',
  'constrict',
  'crosspoison',
  'crunch',
  'crushclaw',
  'darkhole',
  'darkpulse',
  'diamondstorm',
  'direclaw',
  'discharge',
  'dizzypunch',
  'doubleironbash',
  'drumbeating',
  'dragonbreath',
  'dragonrush',
  'dynamicpunch',
  'earthpower',
  'eeriespell',
  'electroweb',
  'ember',
  'energyball',
  'esperwing',
  'extrasensory',
  'fakeout',
  'fierydance',
  'fierywrath',
  'fireblast',
  'firefang',
  'firelash',
  'firepunch',
  'flamecharge',
  'flamethrower',
  'flamewheel',
  'flareblitz',
  'flashcannon',
  'focusblast',
  'forcepalm',
  'freezedry',
  'freezeshock',
  'freezingglare',
  'glaciate',
  'gravapple',
  'gunkshot',
  'headbutt',
  'heartstamp',
  'heatwave',
  'hurricane',
  'hyperfang',
  'icebeam',
  'iceburn',
  'icefang',
  'icepunch',
  'iciclecrash',
  'icywind',
  'inferno',
  'ironhead',
  'irontail',
  'lavaplume',
  'leaftornado',
  'lick',
  'liquidation',
  'lowsweep',
  'luminacrash',
  'lunge',
  'lusterpurge',
  'matchagotcha',
  'meteormash',
  'infernalparade',
  'malignantchain',
  'metalclaw',
  'mirrorshot',
  'mistball',
  'moonblast',
  'mortalspin',
  'mountaingale',
  'mudbomb',
  'mudshot',
  'mudslap',
  'muddywater',
  'mysticalfire',
  'mysticalpower',
  'needlearm',
  'nightdaze',
  'nuzzle',
  'octazooka',
  'ominouswind',
  'playrough',
  'poisonfang',
  'poisonjab',
  'poisonsting',
  'poisontail',
  'pounce',
  'powdersnow',
  'poweruppunch',
  'psybeam',
  'psychic',
  'psychicnoise',
  'psyshieldbash',
  'razorshell',
  'relicsong',
  'rockclimb',
  'rockslide',
  'rocksmash',
  'rocktomb',
  'rollingkick',
  'sacredfire',
  'sandsearstorm',
  'scald',
  'scorchingsands',
  'searingshot',
  'secretpower',
  'seedflare',
  'shadowball',
  'shadowbone',
  'signalbeam',
  'silverwind',
  'skittersmack',
  'skyattack',
  'sludge',
  'sludgebomb',
  'sludgewave',
  'smog',
  'snarl',
  'snore',
  'spark',
  'sparklingaria',
  'spiritbreak',
  'springtidestorm',
  'steameruption',
  'steamroller',
  'steelwing',
  'stomp',
  'strangesteam',
  'strugglebug',
  'pyroball',
  'shellsidearm',
  'thunder',
  'thunderfang',
  'thunderouskick',
  'thunderpunch',
  'thundershock',
  'thunderbolt',
  'torchsong',
  'trailblaze',
  'triattack',
  'triplearrows',
  'tropkick',
  'twineedle',
  'twister',
  'upperhand',
  'volttackle',
  'waterfall',
  'waterpulse',
  'wildboltstorm',
  'zapcannon',
  'zenheadbutt',
  'zingzap',
]);

function berryRecovery(item: string, maxHp: number, attacker: string, defender: string) {
  if (attacker === 'unnerve' || defender === 'klutz') {
    return 0;
  }
  if (item !== 'oranberry' && item !== 'sitrusberry') {
    return 0;
  }
  const amount = item === 'oranberry' ? 10 : Math.floor(maxHp / 4);
  return defender === 'ripen' ? amount * 2 : amount;
}

function projectHits(
  rolls: readonly number[],
  hp: number,
  maxHp: number,
  heal: number,
  survival: boolean,
  knockOff: boolean,
) {
  const lo = required(rolls[0]);
  const hi = required(rolls.at(-1));
  if (!heal) {
    const floor = survival ? 1 : 0;
    return {
      remMinPct: Number(((Math.max(floor, hp - hi) / maxHp) * 100).toFixed(1)),
      remMaxPct: Number(((Math.max(floor, hp - lo) / maxHp) * 100).toFixed(1)),
      minHits: Math.max(1 + floor, Math.ceil(hp / hi)),
      maxHits: Math.max(1 + floor, Math.ceil(hp / lo)),
      recovered: false,
    };
  }
  // A stronger first roll can trigger healing and leave more HP.
  let minRemaining = maxHp;
  let maxRemaining = 0;
  let minHits = Infinity;
  let maxHits = 0;
  let recovered = false;
  for (const damage of rolls) {
    const remaining = Math.max(survival ? 1 : 0, hp - damage);
    const used = heal > 0 && remaining > 0 && remaining * 2 <= maxHp;
    const after = used ? Math.min(maxHp, remaining + heal) : remaining;
    recovered ||= used;
    minRemaining = Math.min(minRemaining, after);
    maxRemaining = Math.max(maxRemaining, after);
    const pending = used || knockOff ? 0 : heal;
    function hitsLeft(hit: number) {
      if (hit >= after || !pending) {
        return Math.ceil(after / hit);
      }
      const untilTrigger = Math.ceil((after - Math.floor(maxHp / 2)) / hit);
      const beforeHeal = after - untilTrigger * hit;
      return untilTrigger + (beforeHeal > 0 ? Math.ceil(Math.min(maxHp, beforeHeal + pending) / hit) : 0);
    }
    minHits = Math.min(minHits, 1 + hitsLeft(hi));
    maxHits = Math.max(maxHits, 1 + hitsLeft(lo));
  }
  return {
    remMinPct: Number(((minRemaining / maxHp) * 100).toFixed(1)),
    remMaxPct: Number(((maxRemaining / maxHp) * 100).toFixed(1)),
    minHits,
    maxHits,
    recovered,
  };
}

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

  const baseCurHp =
    defSide.liveHp ?? Math.max(1, Math.round((maxHp * Math.max(1, Math.min(100, defSide.hpPct ?? 100))) / 100));
  const curHp = Math.max(1, baseCurHp - srChip);

  const abA = normKey(atkSide.ab);
  const abB = normKey(defSide.ab);
  const ignoreDefAb = MOLD_BREAKER_ABS.has(abA);
  const activeDefAb = ignoreDefAb ? '' : abB;
  const mvKey = normKey(move?.name);
  const FIXED_DMG_MOVES = new Set([
    'seismictoss',
    'nightshade',
    'superfang',
    'naturesmadness',
    'ruination',
    'finalgambit',
  ]);
  const isFixedDmg = Boolean(move && move.cat !== 0 && FIXED_DMG_MOVES.has(mvKey));

  if (!move || move.cat === 0 || (move.bp <= 0 && !isFixedDmg)) {
    const gagBlocked = Boolean(move && move.cat === 0 && activeDefAb === 'goodasgold');
    const statusRes: CalcDamageResult = {
      isStatus: true,
      immune: gagBlocked,
      eff: gagBlocked ? 0 : 1,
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
      koVerdict: gagBlocked ? 'Immune (Good as Gold)' : 'Status Move',
      koTier: gagBlocked ? 'immune' : 'status',
      ohkoChance: 0,
      modifiers: gagBlocked ? ['Good as Gold'] : [],
      summary: gagBlocked
        ? `${defMon.name}'s Good as Gold blocks ${move?.name || 'Status Move'}.`
        : `${atkMon.name}'s ${move?.name || 'Move'} is a Status move (0 base power).`,
    };
    if (gagBlocked) {
      statusRes.immuneReason = 'Good as Gold';
    }
    return statusRes;
  }

  const modifiers: Array<string> = [];
  const fieldWeather: CalcFieldState['weather'] =
    WEATHER_SUPPRESS_ABS.has(abA) || WEATHER_SUPPRESS_ABS.has(abB) ? '' : field.weather;
  const atkWeather: CalcFieldState['weather'] = abA === 'megasol' ? 'sun' : fieldWeather;
  const defWeather: CalcFieldState['weather'] = fieldWeather;

  // Move type overrides from Weather Ball, Liquid Voice, Normalize & -ate abilities
  let moveType = move.type;
  let ateBoost = false;

  if (mvKey === 'weatherball' && atkWeather) {
    if (atkWeather === 'sun') {
      moveType = TYPE_ID.Fire;
    } else if (atkWeather === 'rain') {
      moveType = TYPE_ID.Water;
    } else if (atkWeather === 'hail') {
      moveType = TYPE_ID.Ice;
    } else if (atkWeather === 'sand') {
      moveType = TYPE_ID.Rock;
    }
    modifiers.push('Weather Ball');
  }

  if (abA === 'liquidvoice' && SOUND_MOVES.has(mvKey)) {
    moveType = TYPE_ID.Water;
    modifiers.push('Liquid Voice');
  } else if (abA === 'normalize') {
    moveType = TYPE_ID.Normal;
    ateBoost = true;
    modifiers.push('Normalize');
  } else if (moveType === TYPE_ID.Normal) {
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
    } else if (abA === 'dragonize') {
      moveType = TYPE_ID.Dragon;
      ateBoost = true;
      modifiers.push('Dragonize');
    }
  }

  // Type effectiveness (with Gravity, Freeze-Dry, Scrappy, and Corrosion handling)
  let eff = 1;

  for (const dt of defMon.types) {
    let m = TYPE_CHART[moveType]?.[dt] ?? 1;
    if ((field.gravity || mvKey === 'thousandarrows') && moveType === TYPE_ID.Ground && dt === TYPE_ID.Flying) {
      m = 1;
    }
    if (mvKey === 'freezedry' && dt === TYPE_ID.Water) {
      m = 2;
    }
    if (
      (abA === 'scrappy' || abA === 'mindseye') &&
      (moveType === TYPE_ID.Normal || moveType === TYPE_ID.Fighting) &&
      dt === TYPE_ID.Ghost
    ) {
      m = 1;
    }
    if (abA === 'corrosion' && moveType === TYPE_ID.Poison && dt === TYPE_ID.Steel) {
      m = 1;
    }
    if (abA === 'nihilcore' && moveType === TYPE_ID.Dragon && dt === TYPE_ID.Fairy) {
      m = 1;
    }
    eff *= m;
  }

  if (activeDefAb === 'terashell' && eff > 0 && curHp === maxHp) {
    eff = 0.5;
    modifiers.push('Tera Shell');
  }

  const isPriorityMove =
    PRIORITY_DMG_MOVES.has(mvKey) ||
    (abA === 'galewings' && moveType === TYPE_ID.Flying && (atkSide.hpPct ?? 100) >= 100) ||
    (abA === 'triage' &&
      [
        'drainingkiss',
        'drainpunch',
        'gigadrain',
        'hornleech',
        'leechlife',
        'megadrain',
        'oblivionwing',
        'paraboliccharge',
        'matchagotcha',
        'bitterblade',
      ].includes(mvKey));

  const atkGrounded =
    Boolean(field.gravity) ||
    atkSide.item === 'ironball' ||
    (!atkMon.types.includes(TYPE_ID.Flying) &&
      abA !== 'levitate' &&
      abA !== 'eelevate' &&
      atkSide.item !== 'airballoon');
  const defGrounded =
    Boolean(field.gravity) ||
    defSide.item === 'ironball' ||
    (!defMon.types.includes(TYPE_ID.Flying) &&
      activeDefAb !== 'levitate' &&
      activeDefAb !== 'eelevate' &&
      defSide.item !== 'airballoon');

  // Ability-based & Psychic Terrain immunities
  let immuneReason = '';

  if (eff === 0) {
    immuneReason = 'Type Immunity';
  } else if (field.terrain === 'psychic' && defGrounded && isPriorityMove) {
    immuneReason = 'Psychic Terrain';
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
  } else if ((activeDefAb === 'flashfire' || activeDefAb === 'wellbakedbody') && moveType === TYPE_ID.Fire) {
    immuneReason = activeDefAb === 'wellbakedbody' ? 'Well-Baked Body' : 'Flash Fire';
  } else if (activeDefAb === 'windrider' && WIND_MOVES.has(mvKey)) {
    immuneReason = 'Wind Rider';
  } else if (activeDefAb === 'soundproof' && SOUND_MOVES.has(mvKey)) {
    immuneReason = 'Soundproof';
  } else if (activeDefAb === 'bulletproof' && BULLET_MOVES.has(mvKey)) {
    immuneReason = 'Bulletproof';
  } else if (
    (activeDefAb === 'dazzling' || activeDefAb === 'queenlymajesty' || activeDefAb === 'armortail') &&
    isPriorityMove
  ) {
    immuneReason = defSide.ab;
  } else if (
    (activeDefAb === 'waterabsorb' ||
      activeDefAb === 'stormdrain' ||
      activeDefAb === 'dryskin' ||
      activeDefAb === 'stormcommander') &&
    moveType === TYPE_ID.Water
  ) {
    immuneReason = defSide.ab;
  } else if (
    (activeDefAb === 'voltabsorb' ||
      activeDefAb === 'lightningrod' ||
      activeDefAb === 'motordrive' ||
      activeDefAb === 'thunderfist') &&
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
  const hitsPhysDef = isPhys || mvKey === 'psyshock' || mvKey === 'psystrike' || mvKey === 'secretsword';
  const isFoulPlay = mvKey === 'foulplay';
  const atkStats = computeAllRawStats(atkMon, atkSide);

  // Fixed-damage moves (Seismic Toss, Night Shade, Super Fang, Nature's Madness, Ruination, Final Gambit)
  const heal = berryRecovery(defSide.item, maxHp, abA, abB);
  const berryLabel = defSide.item === 'oranberry' ? 'Oran Berry' : 'Sitrus Berry';
  const recoveryNote = `${berryLabel} (+${heal} HP at half HP or less)`;
  if (isFixedDmg) {
    let fixed = atkSide.lv;
    if (mvKey === 'superfang' || mvKey === 'naturesmadness' || mvKey === 'ruination') {
      fixed = Math.max(1, Math.floor(curHp / 2));
    } else if (mvKey === 'finalgambit') {
      fixed =
        atkSide.liveHp ??
        Math.max(1, Math.round((atkStats[0] * Math.max(1, Math.min(100, atkSide.hpPct ?? 100))) / 100));
    }
    const survival =
      curHp === maxHp && fixed >= curHp
        ? defSide.item === 'focussash'
          ? 'Focus Sash'
          : activeDefAb === 'sturdy'
            ? 'Sturdy'
            : ''
        : '';
    const pct = Number(((fixed / maxHp) * 100).toFixed(1));
    const projection = projectHits([fixed], curHp, maxHp, heal, Boolean(survival), false);
    const ohko = !survival && fixed >= curHp;
    return {
      isStatus: false,
      immune: false,
      eff: 1,
      stab: false,
      stabMult: 1,
      rolls: Array(16).fill(fixed),
      lo: fixed,
      hi: fixed,
      loPct: pct,
      hiPct: pct,
      maxHp,
      curHp,
      remMinPct: projection.remMinPct,
      remMaxPct: projection.remMaxPct,
      koVerdict: survival ? `${survival} prevents a one-hit KO` : ohko ? 'Guaranteed OHKO' : `${pct}% fixed damage`,
      koTier: ohko ? 'ohko' : projection.minHits === 2 ? '2hko' : projection.minHits === 3 ? '3hko' : 'chip',
      ohkoChance: ohko ? 100 : 0,
      survival,
      effectiveBp: fixed,
      modifiers: [
        `${move.name} (Fixed)`,
        ...(survival ? [survival] : []),
        ...(projection.recovered ? [recoveryNote] : []),
      ],
      summary: `Lv ${atkSide.lv} ${atkMon.name} ${move.name} vs. Lv ${defSide.lv} ${defMon.name}: ${fixed} HP (${pct}%)`,
    };
  }

  const atkIdx = mvKey === 'bodypress' ? 2 : isPhys ? 1 : 3;
  if (atkIdx === 2) {
    modifiers.push('Body Press (Defense)');
  }
  if (isFoulPlay) {
    modifiers.push('Foul Play (Target Atk)');
  }
  if (!isPhys && hitsPhysDef) {
    modifiers.push('Targets Defense');
  }
  const defIdx = hitsPhysDef ? 2 : 4;

  const isGuaranteedCrit =
    ALWAYS_CRIT_MOVES.has(mvKey) && activeDefAb !== 'battlearmor' && activeDefAb !== 'shellarmor';
  const isCrit = field.crit || isGuaranteedCrit;

  // Crits ignore negative attacker stages and positive defender stages; Unaware / Nihil Core ignore opponent's boosts
  // For Foul Play, the offensive stat is the target's Attack, so the ATTACKER's Unaware ignores target's Atk boosts (not the defender's).
  const checkedAtkStage = isFoulPlay ? defSide.stages[1] || 0 : atkSide.stages[atkIdx] || 0;
  const unawareBlocksAtkStage = (isFoulPlay ? abA : activeDefAb) === 'unaware';
  const rawAtkStage = unawareBlocksAtkStage ? 0 : checkedAtkStage;
  const rawDefStage = abA === 'unaware' ? 0 : defSide.stages[defIdx] || 0;
  if (unawareBlocksAtkStage && checkedAtkStage !== 0) {
    modifiers.push(isFoulPlay ? 'Unaware (Atk)' : 'Unaware (Def)');
  }
  if (abA === 'unaware' && (defSide.stages[defIdx] || 0) !== 0 && !modifiers.includes('Unaware (Atk)')) {
    modifiers.push('Unaware (Atk)');
  }
  const effAtkStage = isCrit ? Math.max(0, rawAtkStage) : rawAtkStage;
  const nihilIgnoreDef = abA === 'nihilcore' && moveType === TYPE_ID.Dragon;
  const effDefStage = isCrit || nihilIgnoreDef ? Math.min(0, rawDefStage) : rawDefStage;
  if (nihilIgnoreDef && rawDefStage > 0) {
    modifiers.push('Nihil Core');
  }

  let atk = applyStatStage(isFoulPlay ? defStats[1] : atkStats[atkIdx], effAtkStage);
  let def = applyStatStage(defStats[defIdx], effDefStage);

  // Offense stat modifiers (Items & Abilities); Foul Play scales off target's Atk modifiers, not attacker's!
  const usesAtkStat = isPhys && atkIdx !== 2 && !isFoulPlay;
  if (isFoulPlay) {
    if (abB === 'hugepower' || abB === 'purepower') {
      atk = Math.floor(atk * 2);
      modifiers.push(`${defSide.ab} (Target)`);
    } else if (abB === 'hustle') {
      atk = Math.floor(atk * 1.5);
      modifiers.push('Hustle (Target)');
    } else if (abB === 'guts' && defSide.status) {
      atk = Math.floor(atk * 1.5);
      modifiers.push('Guts (Target)');
    }
  }
  if (usesAtkStat && atkSide.item === 'choiceband') {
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

  if (usesAtkStat && atkSide.item === 'thickclub' && (atkMon.id === 104 || atkMon.id === 105)) {
    atk = Math.floor(atk * 2);
    modifiers.push('Thick Club');
  }

  if (usesAtkStat && (abA === 'hugepower' || abA === 'purepower')) {
    atk = Math.floor(atk * 2);
    modifiers.push(atkSide.ab);
  }

  if (usesAtkStat && abA === 'hustle') {
    atk = Math.floor(atk * 1.5);
    modifiers.push('Hustle');
  }

  if (usesAtkStat && abA === 'gorillatactics') {
    atk = Math.floor(atk * 1.5);
    modifiers.push('Gorilla Tactics');
  }

  if (usesAtkStat && abA === 'guts' && atkSide.status) {
    atk = Math.floor(atk * 1.5);
    modifiers.push('Guts');
  }

  // Body Press uses the user's Defense stat, so attacker Defense modifiers apply to `atk`
  if (atkIdx === 2) {
    if (atkSide.item === 'eviolite') {
      atk = Math.floor(atk * 1.5);
      modifiers.push('Eviolite');
    }
    if (fieldWeather === 'hail' && atkMon.types.includes(TYPE_ID.Ice)) {
      atk = Math.floor(atk * 1.5);
      modifiers.push('Snow Def');
    }
    if (abA === 'furcoat') {
      atk = Math.floor(atk * 2);
      modifiers.push('Fur Coat');
    }
    if (abA === 'marvelscale' && atkSide.status) {
      atk = Math.floor(atk * 1.5);
      modifiers.push('Marvel Scale');
    }
  }

  if (!isPhys && abA === 'solarpower' && atkWeather === 'sun') {
    atk = Math.floor(atk * 1.5);
    modifiers.push('Solar Power');
  }

  if (usesAtkStat && abA === 'orichalcumpulse' && atkWeather === 'sun') {
    atk = Math.floor((atk * 5461) / 4096);
    modifiers.push('Orichalcum Pulse');
  }

  if (!isPhys && abA === 'hadronengine' && field.terrain === 'electric') {
    atk = Math.floor((atk * 5461) / 4096);
    modifiers.push('Hadron Engine');
  }

  if (usesAtkStat && abA === 'flowergift' && atkWeather === 'sun') {
    atk = Math.floor(atk * 1.5);
    modifiers.push('Flower Gift');
  }

  if (!isFoulPlay && atkIdx !== 2 && abA === 'defeatist' && (atkSide.hpPct ?? 100) <= 50) {
    atk = Math.floor(atk * 0.5);
    modifiers.push('Defeatist');
  }

  if (usesAtkStat && abA === 'slowstart') {
    atk = Math.floor(atk * 0.5);
    modifiers.push('Slow Start');
  }

  if (!isFoulPlay && atkIdx !== 2 && abA === 'firemane' && moveType === TYPE_ID.Fire) {
    atk = Math.floor(atk * 1.3);
    modifiers.push('Fire Mane');
  }

  if (abA === 'underdog') {
    const atkBst = atkMon.baseStats.reduce((s, v) => s + v, 0);
    const defBst = defMon.baseStats.reduce((s, v) => s + v, 0);
    if (defBst > atkBst) {
      atk = Math.floor(atk * 1.3);
      modifiers.push('Underdog');
    }
  }

  if (abA === 'stakeout' && defSide.switchedIn) {
    atk = Math.floor(atk * 2);
    modifiers.push('Stakeout');
  }

  // Protosynthesis / Quark Drive attacking-stat boost (1.3× when highest raw stat matches atkIdx)
  const atkRawAll = computeAllRawStats(atkMon, atkSide);
  const atkParadox = paradoxBoostIdx(atkRawAll, abA, atkSide.item, atkWeather, field.terrain);
  if (atkParadox && atkParadox === atkIdx) {
    atk = Math.floor(atk * 1.3);
    modifiers.push(abA === 'protosynthesis' ? 'Protosynthesis' : 'Quark Drive');
  }

  // Vol. II Pinch abilities (Overgrow/Blaze/Torrent/Swarm: always-on 1.15×; 1.5× at <=1/3 HP) — mirrors src/vol2_abilities.c
  if (
    (abA === 'overgrow' && moveType === TYPE_ID.Grass) ||
    (abA === 'blaze' && moveType === TYPE_ID.Fire) ||
    (abA === 'torrent' && moveType === TYPE_ID.Water) ||
    (abA === 'swarm' && moveType === TYPE_ID.Bug)
  ) {
    const inPinch = (atkSide.hpPct ?? 100) <= 33.34;
    atk = Math.floor((atk * (inPinch ? 6144 : 4710)) / 4096);
    modifiers.push(`${atkSide.ab} ${inPinch ? '1.5×' : '1.15×'}`);
  }

  if (abA === 'waterbubble' && moveType === TYPE_ID.Water) {
    atk = Math.floor(atk * 2);
    modifiers.push('Water Bubble 2×');
  }

  if (abA === 'rockypayload' && moveType === TYPE_ID.Rock) {
    atk = Math.floor(atk * 1.5);
    modifiers.push('Rocky Payload');
  }

  if ((abA === 'steelworker' || abA === 'steelyspirit') && moveType === TYPE_ID.Steel) {
    atk = Math.floor(atk * 1.5);
    modifiers.push(atkSide.ab);
  }

  if (abA === 'transistor' && moveType === TYPE_ID.Electric) {
    atk = Math.floor(atk * 1.3);
    modifiers.push('Transistor');
  }

  if (abA === 'dragonsmaw' && moveType === TYPE_ID.Dragon) {
    atk = Math.floor(atk * 1.5);
    modifiers.push("Dragon's Maw");
  }

  if (activeDefAb === 'thickfat' && (moveType === TYPE_ID.Fire || moveType === TYPE_ID.Ice)) {
    atk = Math.floor(atk * 0.5);
    modifiers.push('Thick Fat');
  }

  if (activeDefAb === 'waterbubble' && moveType === TYPE_ID.Fire) {
    atk = Math.floor(atk * 0.5);
    modifiers.push('Water Bubble 0.5×');
  }

  if (activeDefAb === 'purifyingsalt' && moveType === TYPE_ID.Ghost) {
    atk = Math.floor(atk * 0.5);
    modifiers.push('Purifying Salt');
  }

  if (usesAtkStat && activeDefAb === 'tabletsofruin' && abA !== 'tabletsofruin') {
    atk = Math.floor(atk * 0.75);
    modifiers.push('Tablets of Ruin');
  } else if (!isPhys && activeDefAb === 'vesselofruin' && abA !== 'vesselofruin') {
    atk = Math.floor(atk * 0.75);
    modifiers.push('Vessel of Ruin');
  }

  // Defense stat modifiers (Items, Weather & Abilities — branched on hitsPhysDef for Psyshock/Psystrike/Secret Sword)
  if (!hitsPhysDef && defSide.item === 'assaultvest') {
    def = Math.floor(def * 1.5);
    modifiers.push('Assault Vest');
  }

  if (defSide.item === 'eviolite') {
    def = Math.floor(def * 1.5);
    modifiers.push('Eviolite');
  }

  if (defWeather === 'sand' && !hitsPhysDef && defMon.types.includes(TYPE_ID.Rock)) {
    def = Math.floor(def * 1.5);
    modifiers.push('Sand SpD');
  }

  if (defWeather === 'hail' && hitsPhysDef && defMon.types.includes(TYPE_ID.Ice)) {
    def = Math.floor(def * 1.5);
    modifiers.push('Snow Def');
  }

  if (hitsPhysDef && activeDefAb === 'furcoat') {
    def = Math.floor(def * 2);
    modifiers.push('Fur Coat');
  }

  if (hitsPhysDef && activeDefAb === 'marvelscale' && defSide.status) {
    def = Math.floor(def * 1.5);
    modifiers.push('Marvel Scale');
  }

  // Vol. II Heavy Metal (+25% Def) / Light Metal (-20% Def) — mirrors OV167 CalcDefense (Event 0x3A Psyshock flips category->1 before 0x3C)
  if (hitsPhysDef && activeDefAb === 'heavymetal') {
    def = Math.floor((def * 5120) / 4096);
    modifiers.push('Heavy Metal Def');
  } else if (hitsPhysDef && activeDefAb === 'lightmetal') {
    def = Math.floor((def * 3277) / 4096);
    modifiers.push('Light Metal Def');
  }

  if (hitsPhysDef && abA === 'swordofruin' && activeDefAb !== 'swordofruin') {
    def = Math.floor(def * 0.75);
    modifiers.push('Sword of Ruin');
  } else if (!hitsPhysDef && abA === 'beadsofruin' && activeDefAb !== 'beadsofruin') {
    def = Math.floor(def * 0.75);
    modifiers.push('Beads of Ruin');
  }

  // Protosynthesis / Quark Drive defending-stat boost (1.3× when highest raw stat matches defStatIdx)
  const defParadox = paradoxBoostIdx(defStats, activeDefAb, defSide.item, defWeather, field.terrain);
  const defStatIdx = hitsPhysDef ? 2 : 4;
  if (defParadox && defParadox === defStatIdx) {
    def = Math.floor(def * 1.3);
    modifiers.push(activeDefAb === 'protosynthesis' ? 'Protosynthesis Def' : 'Quark Drive Def');
  }

  if (!hitsPhysDef && activeDefAb === 'flowergift' && defWeather === 'sun') {
    def = Math.floor(def * 1.5);
    modifiers.push('Flower Gift SpD');
  }

  // Base Power modifiers
  let power = move.bp;

  // Variable base-power moves (ROM stores bp=1 for dynamic-power attacks)
  if (mvKey === 'return' || mvKey === 'frustration') {
    power = 102;
  } else if (mvKey === 'hiddenpower' && power <= 1) {
    power = 60;
  } else if (mvKey === 'gyroball') {
    const speA = computeEffectiveSpeed(atkMon, atkSide, fieldWeather, field.tailwindA, field.terrain);
    const speB = computeEffectiveSpeed(defMon, defSide, fieldWeather, field.tailwindB, field.terrain);
    power = Math.min(150, Math.max(1, Math.floor((25 * speB) / Math.max(1, speA)) + 1));
    modifiers.push(`Gyro Ball (${power} BP)`);
  } else if (mvKey === 'electroball') {
    const speA = computeEffectiveSpeed(atkMon, atkSide, fieldWeather, field.tailwindA, field.terrain);
    const speB = computeEffectiveSpeed(defMon, defSide, fieldWeather, field.tailwindB, field.terrain);
    const ratio = speA / Math.max(1, speB);
    power = ratio >= 4 ? 150 : ratio >= 3 ? 120 : ratio >= 2 ? 80 : ratio >= 1 ? 60 : 40;
    modifiers.push(`Electro Ball (${power} BP)`);
  } else if (mvKey === 'flail' || mvKey === 'reversal') {
    const hp = atkSide.hpPct ?? 100;
    power = hp < 4.17 ? 200 : hp < 10.42 ? 150 : hp < 20.83 ? 100 : hp < 35.42 ? 80 : hp < 68.75 ? 40 : 20;
    modifiers.push(`${move.name} (${power} BP)`);
  } else if (mvKey === 'hardpress') {
    power = Math.max(1, Math.floor((100 * (defSide.hpPct ?? 100)) / 100));
    modifiers.push(`Hard Press (${power} BP)`);
  } else if (mvKey === 'sonicslash' && power <= 1) {
    const speA = computeEffectiveSpeed(atkMon, atkSide, fieldWeather, field.tailwindA, field.terrain);
    const speB = computeEffectiveSpeed(defMon, defSide, fieldWeather, field.tailwindB, field.terrain);
    power = speA >= speB * 3 ? 140 : speA >= speB * 2 ? 120 : 80;
    modifiers.push(`Sonic Slash (${power} BP)`);
  } else if (
    (mvKey === 'lowkick' || mvKey === 'grassknot' || mvKey === 'heavyslam' || mvKey === 'heatcrash') &&
    power <= 1
  ) {
    power = 80;
    modifiers.push(`${move.name} (~80 BP)`);
  }

  // Dynamic conditional move power
  const defItemKey = normKey(defSide.item);
  const defItemUnremovable =
    defItemKey === 'megastone' ||
    defItemKey.endsWith('ite') ||
    defItemKey.endsWith('itex') ||
    defItemKey.endsWith('itey') ||
    defItemKey.endsWith('iteg') ||
    defItemKey === 'redorb' ||
    defItemKey === 'blueorb' ||
    defItemKey === 'griseousorb';
  if (mvKey === 'weatherball' && atkWeather) {
    power *= 2;
  } else if (mvKey === 'facade' && atkSide.status) {
    power *= 2;
    modifiers.push('Facade 2×');
  } else if (mvKey === 'acrobatics' && (!atkSide.item || atkSide.item === `gem:${TYPE_ID.Flying}`)) {
    power *= 2;
    modifiers.push('Acrobatics 2×');
  } else if (mvKey === 'knockoff' && defSide.item && !defItemUnremovable) {
    power = Math.floor(power * 1.5);
    modifiers.push('Knock Off 1.5×');
  } else if ((mvKey === 'hex' || mvKey === 'infernalparade') && defSide.status) {
    power *= 2;
    modifiers.push(`${move.name} 2×`);
  } else if ((mvKey === 'venoshock' || mvKey === 'barbbarrage') && defSide.status === 'psn') {
    power *= 2;
    modifiers.push(`${move.name} 2×`);
  } else if (mvKey === 'risingvoltage' && field.terrain === 'electric' && defGrounded) {
    power *= 2;
    modifiers.push('Rising Voltage 2×');
  } else if (mvKey === 'expandingforce' && field.terrain === 'psychic' && atkGrounded) {
    power = Math.floor(power * 1.5);
    modifiers.push('Expanding Force 1.5×');
  } else if (mvKey === 'psyblade' && field.terrain === 'electric') {
    power = Math.floor(power * 1.5);
    modifiers.push('Psyblade 1.5×');
  } else if (mvKey === 'mistyexplosion' && field.terrain === 'misty' && atkGrounded) {
    power = Math.floor(power * 1.5);
    modifiers.push('Misty Explosion 1.5×');
  } else if (mvKey === 'boltbeak' || mvKey === 'fishiousrend') {
    const speA = computeEffectiveSpeed(atkMon, atkSide, fieldWeather, field.tailwindA, field.terrain);
    const speB = computeEffectiveSpeed(defMon, defSide, fieldWeather, field.tailwindB, field.terrain);
    const movesFirst = field.trickRoom ? speA < speB : speA > speB;
    if (movesFirst) {
      power *= 2;
      modifiers.push(`${move.name} 2×`);
    }
  } else if (mvKey === 'storedpower' || mvKey === 'powertrip') {
    let posBoosts = 0;
    for (let s = 1; s <= 5; s++) {
      const st = atkSide.stages[s] ?? 0;
      if (st > 0) {
        posBoosts += st;
      }
    }
    power = 20 + 20 * posBoosts;
    if (posBoosts > 0) {
      modifiers.push(`${move.name} (${power} BP)`);
    }
  } else if (mvKey === 'eruption' || mvKey === 'waterspout' || mvKey === 'dragonenergy') {
    power = Math.max(1, Math.floor((power * (atkSide.hpPct ?? 100)) / 100));
    if ((atkSide.hpPct ?? 100) < 100) {
      modifiers.push(`${move.name} (${power} BP)`);
    }
  } else if (mvKey === 'brine' && (defSide.hpPct ?? 100) <= 50) {
    power *= 2;
    modifiers.push('Brine 2×');
  }

  if (abA === 'electromorphosis' && atkSide.charged && moveType === TYPE_ID.Electric) {
    power *= 2;
    modifiers.push('Electromorphosis');
  }

  if (abA === 'moltencore' && moveType === TYPE_ID.Fire) {
    power = Math.floor(power * 1.3);
    modifiers.push('Molten Core');
  }

  if (
    abA === 'stormcommander' &&
    atkWeather === 'rain' &&
    (moveType === TYPE_ID.Water || moveType === TYPE_ID.Dragon)
  ) {
    power = Math.floor(power * 1.3);
    modifiers.push('Storm Commander');
  }

  if (isPhys && abA === 'toxicboost' && atkSide.status === 'psn') {
    power = Math.floor(power * 1.5);
    modifiers.push('Toxic Boost');
  } else if (!isPhys && abA === 'flareboost' && atkSide.status === 'brn') {
    power = Math.floor(power * 1.5);
    modifiers.push('Flare Boost');
  }

  if (abA === 'supremeoverlord' && (atkSide.faintedAllies ?? 0) > 0) {
    const fallen = Math.min(5, Math.max(0, Math.floor(atkSide.faintedAllies ?? 0)));
    power = Math.floor((power * (4096 + fallen * 410)) / 4096);
    modifiers.push(`Supreme Overlord (${fallen})`);
  }

  const auraBreak = abA === 'aurabreak' || abB === 'aurabreak';
  if ((abA === 'darkaura' || abB === 'darkaura') && moveType === TYPE_ID.Dark) {
    power = Math.floor((power * (auraBreak ? 3072 : 5448)) / 4096);
    modifiers.push(auraBreak ? 'Dark Aura (Broken)' : 'Dark Aura');
  } else if ((abA === 'fairyaura' || abB === 'fairyaura') && moveType === TYPE_ID.Fairy) {
    power = Math.floor((power * (auraBreak ? 3072 : 5448)) / 4096);
    modifiers.push(auraBreak ? 'Fairy Aura (Broken)' : 'Fairy Aura');
  }

  const isPunch = PUNCH_MOVES.has(mvKey);
  const isContact =
    ((isPhys && !NON_CONTACT_PHYS_MOVES.has(mvKey)) || CONTACT_SPEC_MOVES.has(mvKey)) &&
    abA !== 'longreach' &&
    !(atkSide.item === 'punchingglove' && isPunch);

  if (abA === 'technician' && power <= 60) {
    power = Math.floor(power * 1.5);
    modifiers.push('Technician');
  }

  if (ateBoost) {
    power = Math.floor(power * 1.2);
  }

  if (abA === 'sheerforce' && SHEER_FORCE_MOVES.has(mvKey)) {
    power = Math.floor(power * 1.3);
    modifiers.push('Sheer Force');
  }

  if ((abA === 'toughclaws' || abA === 'oneblow') && isContact) {
    power = Math.floor(power * 1.3);
    modifiers.push(abA === 'oneblow' ? 'One Blow' : 'Tough Claws');
  }

  if ((abA === 'ironfist' || abA === 'thunderfist') && isPunch) {
    power = Math.floor((power * 5325) / 4096);
    modifiers.push(abA === 'thunderfist' ? 'Thunder Fist 1.3×' : 'Iron Fist 1.3×');
  }

  if (atkSide.item === 'punchingglove' && isPunch) {
    power = Math.floor(power * 1.1);
    modifiers.push('Punching Glove');
  }

  if (abA === 'sharpness' && SLICE_MOVES.has(mvKey)) {
    power = Math.floor(power * 1.5);
    modifiers.push('Sharpness');
  }

  if (field.amplifiers && SOUND_MOVES.has(mvKey)) {
    power = Math.floor(power * 1.2);
    modifiers.push('Virbank ×1.2');
  }

  if ((abA === 'punkrock' || abA === 'stunshock') && SOUND_MOVES.has(mvKey)) {
    power = Math.floor(power * 1.3);
    modifiers.push(atkSide.ab);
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
    fieldWeather === 'sand' &&
    (moveType === TYPE_ID.Ground || moveType === TYPE_ID.Rock || moveType === TYPE_ID.Steel)
  ) {
    power = Math.floor(power * 1.3);
    modifiers.push('Sand Force');
  }

  if (abA === 'analytic') {
    const speA = computeEffectiveSpeed(atkMon, atkSide, fieldWeather, field.tailwindA, field.terrain);
    const speB = computeEffectiveSpeed(defMon, defSide, fieldWeather, field.tailwindB, field.terrain);
    const movesLast = field.trickRoom ? speA > speB : speA < speB;
    if (movesLast) {
      power = Math.floor(power * 1.3);
      modifiers.push('Analytic');
    }
  }

  // Multi-hit effective power scaling (mirrors src/battle_ai.c)
  let isMultiHit = false;
  if (mvKey === 'tripleaxel' || mvKey === 'triplekick') {
    power *= 6; // 1x + 2x + 3x = 6x base BP
    isMultiHit = true;
    modifiers.push('3-Hit Escalating');
  } else if (mvKey === 'surgingstrikes' || mvKey === 'tripledive') {
    power *= 3;
    isMultiHit = true;
    modifiers.push('3-Hit');
  } else if (mvKey === 'populationbomb') {
    const highAcc = normKey(atkSide.item) === 'widelens' || abA === 'compoundeyes' || abA === 'skilllink';
    power *= highAcc ? 9 : 6;
    isMultiHit = true;
    modifiers.push(highAcc ? 'Population Bomb (~9-Hit)' : 'Population Bomb (~6-Hit)');
  } else if (TWO_HIT_MOVES.has(mvKey)) {
    power *= 2;
    isMultiHit = true;
    modifiers.push('2-Hit');
  } else if (MULTI_HIT_MOVES.has(mvKey)) {
    const hits = abA === 'skilllink' ? 5 : atkSide.item === 'loadeddice' ? 4 : 3;
    power *= hits;
    isMultiHit = true;
    modifiers.push(
      abA === 'skilllink'
        ? 'Skill Link (5-Hit)'
        : atkSide.item === 'loadeddice'
          ? 'Loaded Dice (~4-Hit)'
          : 'Multi-Hit (~3-Hit)',
    );
  }

  // Vol. II Rivalry (+25% power whenever attacker and defender share any type) — mirrors src/vol2_abilities.c
  if (abA === 'rivalry' && atkMon.types.some((t) => t < 18 && defMon.types.includes(t))) {
    power = Math.floor((power * 5120) / 4096);
    modifiers.push('Rivalry 1.25×');
  }

  if (
    atkGrounded &&
    ((field.terrain === 'electric' && moveType === TYPE_ID.Electric) ||
      (field.terrain === 'grassy' && moveType === TYPE_ID.Grass) ||
      (field.terrain === 'psychic' && moveType === TYPE_ID.Psychic))
  ) {
    power = Math.floor(power * 1.3);
    modifiers.push(`${field.terrain.charAt(0).toUpperCase()}${field.terrain.slice(1)} Terrain`);
  }

  if (defGrounded && field.terrain === 'misty' && moveType === TYPE_ID.Dragon) {
    power = Math.floor(power * 0.5);
    modifiers.push('Misty Terrain');
  }

  if (
    defGrounded &&
    field.terrain === 'grassy' &&
    (mvKey === 'earthquake' || mvKey === 'bulldoze' || mvKey === 'magnitude')
  ) {
    power = Math.floor(power * 0.5);
    modifiers.push('Grassy Terrain 0.5×');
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
  } else if (atkSide.item.startsWith('typeboost:')) {
    const boostType = Number(atkSide.item.slice('typeboost:'.length));
    if (boostType === moveType) {
      power = Math.floor(power * 1.2);
      modifiers.push('Type Boost');
    }
  }

  if (atkSide.item === 'gem') {
    power = Math.floor(power * 1.3);
    modifiers.push('Type Gem');
  } else if (atkSide.item.startsWith('gem:')) {
    const gemType = Number(atkSide.item.slice('gem:'.length));
    if (gemType === moveType) {
      power = Math.floor(power * 1.3);
      modifiers.push('Type Gem');
    }
  }

  if (
    atkSide.item === 'souldew' &&
    (atkMon.id === 380 || atkMon.id === 381) &&
    (moveType === TYPE_ID.Psychic || moveType === TYPE_ID.Dragon)
  ) {
    power = Math.floor(power * 1.2);
    modifiers.push('Soul Dew');
  } else if (
    atkSide.item === 'adamantorb' &&
    atkMon.id === 483 &&
    (moveType === TYPE_ID.Steel || moveType === TYPE_ID.Dragon)
  ) {
    power = Math.floor(power * 1.2);
    modifiers.push('Adamant Orb');
  } else if (
    atkSide.item === 'lustrousorb' &&
    atkMon.id === 484 &&
    (moveType === TYPE_ID.Water || moveType === TYPE_ID.Dragon)
  ) {
    power = Math.floor(power * 1.2);
    modifiers.push('Lustrous Orb');
  } else if (
    atkSide.item === 'griseousorb' &&
    atkMon.id === 487 &&
    (moveType === TYPE_ID.Ghost || moveType === TYPE_ID.Dragon)
  ) {
    power = Math.floor(power * 1.2);
    modifiers.push('Griseous Orb');
  }

  if (atkSide.item === 'metronome' && (atkSide.metronomeCount ?? 0) > 0) {
    const cnt = Math.min(5, Math.max(0, Math.floor(atkSide.metronomeCount ?? 0)));
    power = Math.floor(power * (1 + cnt * 0.2));
    modifiers.push(`Metronome (${(1 + cnt * 0.2).toFixed(1)}×)`);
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
    (atkWeather === 'sun' && (moveType === TYPE_ID.Fire || mvKey === 'hydrosteam')) ||
    (atkWeather === 'rain' && moveType === TYPE_ID.Water)
  ) {
    baseDmg = Math.floor(baseDmg * 1.5);
    modifiers.push(atkWeather === 'sun' ? 'Sun 1.5×' : 'Rain 1.5×');
  }

  if (
    (atkWeather === 'sun' && moveType === TYPE_ID.Water && mvKey !== 'hydrosteam') ||
    (atkWeather === 'rain' && moveType === TYPE_ID.Fire)
  ) {
    baseDmg = Math.floor(baseDmg * 0.5);
    modifiers.push(atkWeather === 'sun' ? 'Sun 0.5×' : 'Rain 0.5×');
  }

  if (isCrit) {
    const critMult = abA === 'sniper' || abA === 'deadeye' ? 2.25 : 1.5;
    baseDmg = Math.floor(baseDmg * critMult);
    const critLabels: Readonly<Record<string, string>> = { sniper: 'Sniper Crit', deadeye: 'Deadeye Crit' };
    modifiers.push(critLabels[abA] ?? 'Crit');
  }

  const stab = atkMon.types.includes(moveType);
  const stabMult = stab ? (abA === 'adaptability' ? 2 : 1.5) : 1;

  if (stab && abA === 'adaptability') {
    modifiers.push('Adaptability');
  }

  const burnPen =
    isPhys && atkSide.status === 'brn' && abA !== 'guts' && abA !== 'thermalexchange' && mvKey !== 'facade';

  if (burnPen) {
    modifiers.push('Burned');
  }

  const screenPen =
    !isCrit &&
    abA !== 'infiltrator' &&
    ((isPhys && (field.reflect || Boolean(field.auroraVeil))) ||
      (!isPhys && (field.lightScreen || Boolean(field.auroraVeil))));

  if (screenPen) {
    modifiers.push(field.auroraVeil ? 'Aurora Veil' : isPhys ? 'Reflect' : 'Light Screen');
  }

  // Prism Armor and Shadow Shield cannot be bypassed by Mold Breaker / Teravolt / Turboblaze
  const filterPen = eff >= 2 && (activeDefAb === 'filter' || activeDefAb === 'solidrock' || abB === 'prismarmor');

  if (filterPen) {
    modifiers.push(defSide.ab);
  }

  const multiscalePen = curHp === maxHp && (activeDefAb === 'multiscale' || abB === 'shadowshield');

  if (multiscalePen) {
    modifiers.push(defSide.ab);
  }

  const iceScalesPen = !isPhys && activeDefAb === 'icescales';

  if (iceScalesPen) {
    modifiers.push('Ice Scales');
  }

  // Stun Shock only boosts user's sound moves (a/0/0/2[375][404]); only Punk Rock halves incoming sound damage.
  const punkRockPen = activeDefAb === 'punkrock' && SOUND_MOVES.has(mvKey);
  if (punkRockPen) {
    modifiers.push('Punk Rock 0.5×');
  }

  const auraGuardPen = activeDefAb === 'auraguard' && isContact;
  if (auraGuardPen) {
    modifiers.push('Aura Guard 0.5×');
  }

  const resistBerryPen =
    abA !== 'unnerve' &&
    abA !== 'asone' &&
    defSide.item.startsWith('resistberry:') &&
    Number(defSide.item.slice('resistberry:'.length)) === moveType &&
    (moveType === TYPE_ID.Normal || eff >= 2);
  if (resistBerryPen) {
    modifiers.push('Resist Berry 0.5×');
  }

  const parentalBondBoost = abA === 'parentalbond' && !isMultiHit && !field.spread;
  if (parentalBondBoost) {
    modifiers.push('Parental Bond 1.25×');
  }

  const fluffyContactPen = activeDefAb === 'fluffy' && isContact;
  const fluffyFireBoost = activeDefAb === 'fluffy' && moveType === TYPE_ID.Fire;
  if (fluffyContactPen) {
    modifiers.push('Fluffy Contact 0.5×');
  }
  if (fluffyFireBoost) {
    modifiers.push('Fluffy Fire 2×');
  }

  const tintedLens = eff < 1 && abA === 'tintedlens';

  if (tintedLens) {
    modifiers.push('Tinted Lens');
  }

  const neuroforceBoost = eff >= 2 && abA === 'neuroforce';
  if (neuroforceBoost) {
    modifiers.push('Neuroforce');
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
      d = Math.floor(d * (field.doubles ? 2 / 3 : 0.5));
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

    if (punkRockPen) {
      d = Math.floor(d * 0.5);
    }

    if (auraGuardPen) {
      d = Math.floor(d * 0.5);
    }

    if (resistBerryPen) {
      d = Math.floor(d * 0.5);
    }

    if (fluffyContactPen) {
      d = Math.floor(d * 0.5);
    }

    if (fluffyFireBoost) {
      d = Math.floor(d * 2);
    }

    if (tintedLens) {
      d = Math.floor(d * 2);
    }

    if (neuroforceBoost) {
      d = Math.floor(d * 1.25);
    }

    if (atkSide.item === 'lifeorb') {
      d = Math.floor(d * 1.3);
    }

    if (atkSide.item === 'expertbelt' && eff >= 2) {
      d = Math.floor(d * 1.2);
    }

    if (parentalBondBoost) {
      d = d + Math.max(1, Math.floor(d * 0.25));
    }

    rolls.push(Math.max(1, d));
  }

  // Keep raw rolls for damage ranges. Survival changes actual KO odds and HP (multi-hit breaks Sash/Sturdy).
  const survival =
    !isMultiHit && curHp === maxHp && required(rolls[15]) >= curHp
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
  const { remMinPct, remMaxPct, minHits, maxHits, recovered } = projectHits(
    rolls,
    curHp,
    maxHp,
    heal,
    Boolean(survival),
    mvKey === 'knockoff' && activeDefAb !== 'stickyhold',
  );
  if (recovered) {
    modifiers.push(recoveryNote);
  }

  const ohkoCount = survival ? 0 : rolls.filter((d) => d >= curHp).length;
  const ohkoChance = Number(((ohkoCount / 16) * 100).toFixed(1));

  if (srChip > 0) {
    modifiers.push(`Stealth Rock (-${srChip})`);
  }

  let koVerdict: string;
  let koTier: CalcDamageResult['koTier'];
  if (survival) {
    koVerdict = `${survival} prevents a one-hit KO (1 HP on lethal rolls)`;
    modifiers.push(survival);
    koTier = maxHits <= 2 ? '2hko' : 'chip';
  } else if (ohkoCount === 16) {
    koVerdict = 'Guaranteed OHKO';
    koTier = 'ohko';
  } else if (ohkoCount > 0) {
    koVerdict = `${Math.round(ohkoChance)}% chance to OHKO`;
    koTier = 'ohko';
  } else if (maxHits <= 2) {
    koVerdict = 'Guaranteed 2HKO';
    koTier = '2hko';
  } else if (minHits <= 2) {
    koVerdict = 'Possible 2HKO';
    koTier = '2hko';
  } else if (maxHits <= 3) {
    koVerdict = 'Guaranteed 3HKO';
    koTier = '3hko';
  } else if (minHits <= 3) {
    koVerdict = 'Possible 3HKO';
    koTier = '3hko';
  } else {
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
    survival,
    effectiveBp: power,
    effMoveType: moveType,
    modifiers,
    summary,
  };
}

// Keep integer rounding in sync with bai_hazard_damage in shared/battle_ai_policy.c.
export function switchEntry(mon: CalcMonSpec, side: CalcSideState, field: CalcFieldState) {
  const maxHp = computeAllRawStats(mon, side)[0];
  const hp = side.liveHp ?? Math.max(1, Math.round((maxHp * side.hpPct) / 100));
  const ability = normKey(side.ab);
  const grounded =
    field.gravity ||
    side.item === 'ironball' ||
    (!mon.types.includes(TYPE_ID.Flying) &&
      ability !== 'levitate' &&
      ability !== 'eelevate' &&
      side.item !== 'airballoon');
  const exposed = grounded && side.item !== 'heavydutyboots';
  let chip = 0;
  if (side.item !== 'heavydutyboots' && ability !== 'magicguard') {
    if (field.stealthRock) {
      const rock = mon.types.reduce((v, t) => v * (TYPE_CHART[TYPE_ID.Rock]?.[t] ?? 1), 1);
      if (rock) {
        chip += Math.max(1, Math.floor((maxHp * rock) / 8));
      }
    }
    if (grounded && field.spikes) {
      const scale = field.spikes >= 3 ? 64 : field.spikes === 2 ? 43 : 32;
      chip += Math.max(1, Math.floor((maxHp * scale) / 256));
    }
  }
  const remaining = hp - chip;
  const stages: CalcSideState['stages'] = [...side.stages];
  if (exposed && field.stickyWeb) {
    stages[5] = Math.max(-6, stages[5] - 1);
  }
  const toxic = exposed && field.toxicSpikes;
  const absorbs = Boolean(toxic && mon.types.includes(TYPE_ID.Poison));
  const poisoned = Boolean(
    toxic &&
    !absorbs &&
    !mon.types.includes(TYPE_ID.Steel) &&
    !side.status &&
    !['magicguard', 'immunity', 'poisonheal'].includes(ability),
  );
  const next = { ...side, stages, liveHp: remaining, hpPct: (100 * remaining) / maxHp };
  return { chip, remaining, maxHp, absorbs, poisoned, next };
}

// Use the policy's type fallback because the stream does not expose the AI's revealed-move memory.
function switchScore(
  score: number,
  entry: ReturnType<typeof switchEntry>,
  attacker: CalcMonSpec,
  candidate: CalcMonSpec,
) {
  const { remaining, maxHp, absorbs, poisoned } = entry;
  if (remaining <= 0) {
    return 1;
  }
  const worst = Math.max(
    ...attacker.types.map((type) => candidate.types.reduce((v, t) => v * (TYPE_CHART[type]?.[t] ?? 1), 1)),
  );
  const hpScale = remaining * 4 < maxHp ? 1 : remaining * 2 < maxHp ? 2 : remaining * 4 < maxHp * 3 ? 3 : 4;
  const typeScale = worst < 1 ? 9 : worst >= 4 ? 6 : worst >= 2 ? 7 : 8;
  const rank = score > 0 ? Math.max(3, Math.floor((Math.floor((score * hpScale) / 4) * typeScale) / 8)) : 2;
  return absorbs ? rank + 8 : poisoned && rank > 6 ? rank - 3 : rank;
}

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
    const entry = switchEntry(slot.mon, slot.side, field);
    const candidate = entry.remaining > 0 ? entry.next : slot.side;
    let bestScore = -1;
    let bestRes: CalcDamageResult | null = null;
    let bestMoveName = ' - ';
    let bestMoveEff = 1;

    for (const mv of slot.moves) {
      if (!mv || mv.cat === 0 || mv.bp <= 0 || mv.id === 120 || mv.id === 153) {
        continue;
      }

      const res = calculateDamage(slot.mon, candidate, playerMon, playerSide, mv, enemyField);
      const abSlot = normKey(candidate.ab);
      const effBp = res.effectiveBp ?? mv.bp;
      const effType = res.effMoveType ?? mv.type;
      const lensMult = res.eff < 1 && abSlot === 'tintedlens' ? 2 : 1;
      const armorBlocksCrit =
        !MOLD_BREAKER_ABS.has(abSlot) &&
        (normKey(playerSide.ab) === 'battlearmor' || normKey(playerSide.ab) === 'shellarmor');
      const critMult =
        ALWAYS_CRIT_MOVES.has(normKey(mv.name)) && !armorBlocksCrit
          ? abSlot === 'sniper' || abSlot === 'deadeye'
            ? 2.25
            : 1.5
          : 1;
      const pinchMult =
        (abSlot === 'overgrow' && effType === TYPE_ID.Grass) ||
        (abSlot === 'blaze' && effType === TYPE_ID.Fire) ||
        (abSlot === 'torrent' && effType === TYPE_ID.Water) ||
        (abSlot === 'swarm' && effType === TYPE_ID.Bug)
          ? (candidate.hpPct ?? 100) <= 33.34
            ? 1.5
            : 1.15
          : 1;
      const aiScore = res.immune ? 0 : Math.round(effBp * res.eff * res.stabMult * lensMult * critMult * pinchMult);

      if (aiScore > bestScore || (aiScore === bestScore && bestRes && res.hiPct > bestRes.hiPct)) {
        bestScore = aiScore;
        bestRes = res;
        bestMoveName = mv.name;
        bestMoveEff = res.eff;
      }
    }

    const weatherSuppressed =
      WEATHER_SUPPRESS_ABS.has(normKey(candidate.ab)) || WEATHER_SUPPRESS_ABS.has(normKey(playerSide.ab));
    const effSwitchWeather: CalcFieldState['weather'] = weatherSuppressed ? '' : field.weather;
    const enemySpe = computeEffectiveSpeed(slot.mon, candidate, effSwitchWeather, field.tailwindB, field.terrain);
    const playerSpe = computeEffectiveSpeed(playerMon, playerSide, effSwitchWeather, field.tailwindA, field.terrain);
    const speedTie = enemySpe === playerSpe;
    const enemyFaster = field.trickRoom ? enemySpe < playerSpe : enemySpe > playerSpe;

    return {
      slotIndex: idx,
      name: slot.mon.name,
      level: candidate.lv,
      pidx: slot.pidx,
      fainted: Boolean(slot.fainted),
      active: Boolean(slot.active),
      aiScore: Math.max(0, bestScore),
      rankScore: switchScore(bestScore, entry, playerMon, slot.mon),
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

    if (b.rankScore !== a.rankScore) {
      return b.rankScore - a.rankScore;
    }

    if (b.hiPct !== a.hiPct) {
      return b.hiPct - a.hiPct;
    }

    return a.slotIndex - b.slotIndex;
  });
}
