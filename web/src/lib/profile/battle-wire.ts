import { G5_NAT_DISP, NATURE_LIST } from '../stat-math';
import type { ScaledTrainerMon } from '../guide/engine-context';
import type { DexEntry, MoveRow } from '../types';
import type { ParsedMon } from './save-parser';

export const BATTLE_MON_FLAGS = {
  EGG: 1 << 0,
  HIDDEN_ABILITY: 1 << 1,
  TRANSFORMED: 1 << 2,
  ILLUSION: 1 << 3,
  APPEARED: 1 << 4,
  SUBSTITUTE: 1 << 5,
  PARTNER: 1 << 6,
  NICKNAMED: 1 << 7,
} as const;

export const BATTLE_FIELD_FLAGS = {
  TRICK_ROOM: 1 << 0,
  GRAVITY: 1 << 1,
  WONDER_ROOM: 1 << 2,
  MAGIC_ROOM: 1 << 3,
  WAITING_CMD: 1 << 4,
} as const;

type WireCapabilitiesInput = ReadonlyArray<WireScalar> | null | undefined;

export function normalizeLiveSyncCapabilities(raw: WireCapabilitiesInput): Set<string> {
  const out = new Set<string>();
  if (Array.isArray(raw)) {
    for (const item of raw) {
      if (typeof item === 'string' && item.length > 0) {
        out.add(item);
      }
    }
  }
  return out;
}

export const BATTLE_STATUS_LABELS: Readonly<Record<number, string>> = {
  1: 'PAR',
  2: 'SLP',
  3: 'FRZ',
  4: 'BRN',
  5: 'PSN',
  6: 'TOX',
};

export type MonGenderCode = 0 | 1 | 2;
export type MonGenderInput = number | string | boolean | null | undefined;

export const GENDER_GLYPHS: Readonly<Record<number, string>> = {
  0: ' ♂',
  1: ' ♀',
};

const GENDER_CHAR_MAP: Readonly<Record<MonGenderCode, string>> = {
  0: '♂',
  1: '♀',
  2: '',
};

const GENDER_SUFFIX_MAP: Readonly<Record<MonGenderCode, string>> = {
  0: ' ♂',
  1: ' ♀',
  2: '',
};

const GENDER_LABEL_MAP: Readonly<Record<MonGenderCode, string>> = {
  0: 'Male',
  1: 'Female',
  2: 'Genderless',
};

export function normalizeMonGender(v: MonGenderInput): MonGenderCode {
  if (v === 0 || v === '0' || v === 'M' || v === 'm') {
    return 0;
  }
  if (v === 1 || v === '1' || v === 'F' || v === 'f') {
    return 1;
  }
  return 2;
}

export function formatGenderChar(v: MonGenderInput): string {
  return GENDER_CHAR_MAP[normalizeMonGender(v)];
}

export function formatGenderSuffix(v: MonGenderInput): string {
  return GENDER_SUFFIX_MAP[normalizeMonGender(v)];
}

export function formatGenderLabel(v: MonGenderInput): string {
  return GENDER_LABEL_MAP[normalizeMonGender(v)];
}

export function formatGenderBadgeHtml(v: MonGenderInput, extraClass = ''): string {
  const code = normalizeMonGender(v);
  if (code === 2) {
    return '';
  }
  const cls = extraClass ? ` ${extraClass}` : '';
  if (code === 0) {
    return `<span class="pf-g-badge text-sky-500 dark:text-sky-400 font-bold text-[0.72em] leading-none${cls}" title="Male" aria-label="Male">♂</span>`;
  }
  return `<span class="pf-g-badge text-pink-500 dark:text-pink-400 font-bold text-[0.72em] leading-none${cls}" title="Female" aria-label="Female">♀</span>`;
}

export interface LiveBattleMon {
  slot: number;
  activeSlot: number; // 0..2 when active on the field, -1 when benched
  species: number;
  form: number;
  level: number;
  gender: number; // 0=male, 1=female, 2=genderless
  shiny: boolean;
  egg: boolean;
  hiddenAbility: boolean;
  transformed: boolean;
  illusion: boolean;
  appeared: boolean;
  substitute: boolean;
  isPartner: boolean;
  isNicknamed: boolean;
  hp: number;
  maxHp: number;
  stats: Array<number>; // [atk, def, spa, spd, spe] (empty if absent in legacy v1)
  types: Array<number>; // [t1] or [t1, t2]
  ability: number | null;
  heldItem: number;
  nature: number | null;
  status: number; // 0=none, 1=PAR, 2=SLP, 3=FRZ, 4=BRN, 5=PSN, 6=TOX
  stages: Array<number>; // [atk, def, spa, spd, spe, acc, eva] deltas -6..+6
  moves: Array<number>;
  pp: Array<number>;
  maxPp: Array<number>;
  ivs: Array<number>;
  evs: Array<number>;
  ball: number;
  pid: string;
  exp: number;
  friendship: number;
  pokerus: number;
  metLocation: number;
  nickname: string;
  otName: string;
  hasFullDetails: boolean;
}

export interface LiveBattleState {
  active?: boolean;
  kind?: string;
  style?: string;
  turn?: number;
  weather?: number;
  weatherTurns?: number;
  fieldState?: number;
  fieldFlags?: number;
  trickRoom?: boolean;
  gravity?: boolean;
  wonderRoom?: boolean;
  magicRoom?: boolean;
  waitingForCommand?: boolean;
  trainerId?: number;
  trainerName?: string;
  trainers?: Array<number>;
  zoneId?: number;
  ally?: Array<LiveBattleMon>;
  foe?: Array<LiveBattleMon>;
  opponents?: Array<LiveBattleMon>;
  enemy?: LiveBattleMon;
  species?: number;
  form?: number;
  level?: number;
  hp?: number;
  maxHp?: number;
  shiny?: boolean;
}

type WireScalar = number | string | boolean | null | undefined;

interface WireBattleDeltaEntry {
  i?: number;
  slot?: number;
  p?: number;
  h?: ReadonlyArray<number>;
  st?: number;
  lv?: number;
  sp?: number;
  fm?: number;
  ab?: number;
  it?: number;
  fl?: number;
  tp?: ReadonlyArray<number>;
  bs?: ReadonlyArray<number>;
  sg?: ReadonlyArray<number>;
  mv?: ReadonlyArray<number>;
  pp?: ReadonlyArray<number>;
  mp?: ReadonlyArray<number>;
  exp?: number;
  g?: number;
  sh?: number | boolean;
}

const ZERO_6 = [0, 0, 0, 0, 0, 0];
const ZERO_7 = [0, 0, 0, 0, 0, 0, 0];

function numArray(val: ReadonlyArray<WireScalar> | null | undefined, len?: number): Array<number> {
  if (!Array.isArray(val)) {
    return len ? new Array<number>(len).fill(0) : [];
  }
  const out = val.map((v) => Number(v) || 0);
  if (len !== undefined && out.length < len) {
    while (out.length < len) {
      out.push(0);
    }
  }
  return len !== undefined ? out.slice(0, len) : out;
}

function clampGender(v: WireScalar): number {
  return normalizeMonGender(v);
}

export function normalizeWireMon(raw: any, toNationalDex: (id: number) => number, fallbackSlot = 0): ParsedMon {
  const sp = toNationalDex(Number(raw?.species ?? raw?.sp ?? 0));
  const moves = numArray(raw?.moves ?? raw?.mv)
    .filter((m) => m > 0)
    .slice(0, 4);
  const pp = numArray(raw?.pp).slice(0, moves.length);
  const ivSrc = raw?.ivs ?? raw?.iv;
  const evSrc = raw?.evs ?? raw?.ev;
  const ivs = Array.isArray(ivSrc) && ivSrc.length === 6 ? numArray(ivSrc, 6) : [0, 0, 0, 0, 0, 0];
  const evs = Array.isArray(evSrc) && evSrc.length === 6 ? numArray(evSrc, 6) : [...ZERO_6];
  const hpArr = Array.isArray(raw?.h) ? raw.h : null;
  const hp = hpArr ? Number(hpArr[0] ?? 0) : Number(raw?.hp ?? 0);
  const maxHp = hpArr ? Number(hpArr[1] ?? 0) : Number(raw?.maxHp ?? 0);
  const nickRaw = raw?.nickname ?? raw?.nk;
  const otRaw = raw?.otName ?? raw?.ot;
  const out: ParsedMon = {
    slot: Number(raw?.slot ?? raw?.i ?? fallbackSlot),
    species: sp,
    form: Number(raw?.form ?? raw?.fm ?? 0),
    level: Number(raw?.level ?? raw?.lv ?? 1),
    exp: Number(raw?.exp ?? 0),
    shiny: Boolean(raw?.shiny ?? raw?.sh),
    egg: Boolean(raw?.egg),
    heldItem: Number(raw?.heldItem ?? raw?.it ?? 0),
    ability:
      raw?.ability !== undefined && raw?.ability !== null
        ? Number(raw.ability)
        : raw?.ab !== undefined && raw?.ab !== null
          ? Number(raw.ab)
          : null,
    hiddenAbility: Boolean(raw?.hiddenAbility),
    nature: Number(raw?.nature ?? raw?.nt ?? 0),
    gender:
      raw?.gender !== undefined && raw?.gender !== null
        ? clampGender(raw.gender)
        : raw?.g !== undefined && raw?.g !== null
          ? clampGender(raw.g)
          : 2,
    friendship: Number(raw?.friendship ?? raw?.fr ?? 0),
    pokerus: Number(raw?.pokerus ?? raw?.pk ?? 0),
    ivs,
    evs,
    moves,
    pp,
    hp,
    maxHp,
    nickname: typeof nickRaw === 'string' ? nickRaw : '',
    otName: typeof otRaw === 'string' ? otRaw : '',
    metLocation: Number(raw?.metLocation ?? raw?.ml ?? 0),
    ball: Number(raw?.ball ?? raw?.bl ?? 0),
    pid: typeof raw?.pid === 'string' ? raw.pid : '',
    status: Number(raw?.status ?? raw?.st ?? 0),
  };
  if (Number.isInteger(raw?.companionSteps) && raw.companionSteps >= 0 && raw.companionSteps <= 65_535) {
    out.companionSteps = Number(raw.companionSteps);
  }
  if (typeof raw?.markings === 'number') {
    out.markings = raw.markings & 63;
  }
  if (typeof raw?.fateful === 'boolean') {
    out.fateful = raw.fateful;
  }
  return out;
}

export function decodeBattleMon(raw: any, toNationalDex: (id: number) => number, fallbackSlot = 0): LiveBattleMon {
  const isCompact = Boolean(
    raw && (raw.sp !== undefined || raw.h !== undefined || raw.iv !== undefined || raw.g !== undefined),
  );
  const sp = toNationalDex(Number(raw?.sp ?? raw?.species ?? 0));
  const flags = Number(raw?.fl ?? 0);
  const hpArr = Array.isArray(raw?.h) ? raw.h : null;
  const hp = hpArr ? Number(hpArr[0] ?? 0) : Number(raw?.hp ?? 0);
  const maxHp = hpArr ? Number(hpArr[1] ?? 0) : Number(raw?.maxHp ?? 0);
  const mvRaw = raw?.mv ?? raw?.moves;
  const moves = Array.isArray(mvRaw)
    ? numArray(mvRaw)
        .filter((m) => m > 0)
        .slice(0, 4)
    : [];
  const pp = Array.isArray(raw?.pp) ? numArray(raw.pp).slice(0, moves.length) : [];
  const mpRaw = raw?.mp ?? raw?.maxPp;
  const maxPp = Array.isArray(mpRaw) ? numArray(mpRaw).slice(0, moves.length) : [];
  const ivRaw = raw?.iv ?? raw?.ivs;
  const evRaw = raw?.ev ?? raw?.evs;
  const bsRaw = raw?.bs ?? raw?.stats;
  const sgRaw = raw?.sg ?? raw?.stages;
  const tpRaw = raw?.tp ?? raw?.types;
  const activeSlotRaw = raw?.p ?? raw?.activeSlot;
  const activeSlot = activeSlotRaw === undefined || activeSlotRaw === null ? -1 : Number(activeSlotRaw);
  const abRaw = raw?.ab ?? raw?.ability;
  const ntRaw = raw?.nt ?? raw?.nature;
  const nickRaw = raw?.nk ?? raw?.nickname;
  const otRaw = raw?.ot ?? raw?.otName;
  const hasFullDetails = Boolean(
    isCompact ||
    (Array.isArray(ivRaw) && ivRaw.length === 6) ||
    (Array.isArray(mvRaw) && mvRaw.length > 0) ||
    abRaw !== undefined ||
    ntRaw !== undefined,
  );
  return {
    slot: Number(raw?.i ?? raw?.slot ?? fallbackSlot),
    activeSlot: Number.isFinite(activeSlot) ? activeSlot : -1,
    species: sp,
    form: Number(raw?.fm ?? raw?.form ?? 0),
    level: Number(raw?.lv ?? raw?.level ?? 0),
    gender: clampGender(raw?.g ?? raw?.gender ?? 2),
    shiny: Boolean(raw?.sh ?? raw?.shiny),
    egg: Boolean(flags & BATTLE_MON_FLAGS.EGG || raw?.egg),
    hiddenAbility: Boolean(flags & BATTLE_MON_FLAGS.HIDDEN_ABILITY || raw?.hiddenAbility),
    transformed: Boolean(flags & BATTLE_MON_FLAGS.TRANSFORMED || raw?.transformed),
    illusion: Boolean(flags & BATTLE_MON_FLAGS.ILLUSION || raw?.illusion),
    appeared: Boolean(flags & BATTLE_MON_FLAGS.APPEARED || raw?.appeared),
    substitute: Boolean(flags & BATTLE_MON_FLAGS.SUBSTITUTE || raw?.substitute),
    isPartner: Boolean(flags & BATTLE_MON_FLAGS.PARTNER || raw?.isPartner),
    isNicknamed: Boolean(flags & BATTLE_MON_FLAGS.NICKNAMED || raw?.isNicknamed),
    hp,
    maxHp,
    stats: Array.isArray(bsRaw) && bsRaw.length >= 5 ? numArray(bsRaw, 5) : [],
    types: Array.isArray(tpRaw) ? numArray(tpRaw).slice(0, 2) : [],
    ability: abRaw === undefined || abRaw === null ? null : Number(abRaw),
    heldItem: Number(raw?.it ?? raw?.heldItem ?? 0),
    nature: ntRaw === undefined || ntRaw === null ? null : Number(ntRaw),
    status: Number(raw?.st ?? raw?.status ?? 0),
    stages: Array.isArray(sgRaw) && sgRaw.length === 7 ? numArray(sgRaw, 7) : [...ZERO_7],
    moves,
    pp,
    maxPp,
    ivs: Array.isArray(ivRaw) && ivRaw.length === 6 ? numArray(ivRaw, 6) : [],
    evs: Array.isArray(evRaw) && evRaw.length === 6 ? numArray(evRaw, 6) : [...ZERO_6],
    ball: Number(raw?.bl ?? raw?.ball ?? 0),
    pid: typeof raw?.pid === 'string' ? raw.pid : '',
    exp: Number(raw?.exp ?? 0),
    friendship: Number(raw?.fr ?? raw?.friendship ?? 0),
    pokerus: Number(raw?.pk ?? raw?.pokerus ?? 0),
    metLocation: Number(raw?.ml ?? raw?.metLocation ?? 0),
    nickname: typeof nickRaw === 'string' ? nickRaw : '',
    otName: typeof otRaw === 'string' ? otRaw : '',
    hasFullDetails,
  };
}

export function normalizeLiveBattle(raw: any, toNationalDex: (id: number) => number): LiveBattleState | null {
  if (!raw || typeof raw !== 'object') {
    return null;
  }
  const allyRaw = Array.isArray(raw.ally) ? raw.ally : [];
  const foeRaw = Array.isArray(raw.foe) ? raw.foe : Array.isArray(raw.opponents) ? raw.opponents : [];
  const ally = allyRaw.map((m: any, idx: number) => decodeBattleMon(m, toNationalDex, idx));
  const foe = foeRaw.map((m: any, idx: number) => decodeBattleMon(m, toNationalDex, idx));
  const trainers = Array.isArray(raw.trainers)
    ? raw.trainers.map((t: WireScalar) => Number(t) || 0).filter((t: number) => t > 0)
    : raw.trainerId
      ? [Number(raw.trainerId)]
      : [];

  const fieldFlags = Number(raw.fieldFlags ?? 0) || 0;
  const out: LiveBattleState = {
    active: true,
    kind: typeof raw.kind === 'string' ? raw.kind : trainers.length > 0 ? 'trainer' : 'wild',
    style: typeof raw.style === 'string' ? raw.style : 'single',
    turn: Number(raw.turn ?? 0),
    weather: Number(raw.weather ?? 0) || 0,
    weatherTurns: Number(raw.weatherTurns ?? 0) || 0,
    fieldState: Number(raw.fieldState) || 0,
    fieldFlags,
    trickRoom: Boolean(fieldFlags & BATTLE_FIELD_FLAGS.TRICK_ROOM || raw.trickRoom),
    gravity: Boolean(fieldFlags & BATTLE_FIELD_FLAGS.GRAVITY || raw.gravity),
    wonderRoom: Boolean(fieldFlags & BATTLE_FIELD_FLAGS.WONDER_ROOM || raw.wonderRoom),
    magicRoom: Boolean(fieldFlags & BATTLE_FIELD_FLAGS.MAGIC_ROOM || raw.magicRoom),
    waitingForCommand: Boolean(fieldFlags & BATTLE_FIELD_FLAGS.WAITING_CMD || raw.waitingForCommand),
    trainers,
    ally,
    foe,
    opponents: foe,
  };
  if (raw.zoneId !== undefined && raw.zoneId !== null) {
    out.zoneId = Number(raw.zoneId);
  }
  return out;
}

function patchBattleMon(
  prev: LiveBattleMon,
  delta: WireBattleDeltaEntry,
  toNationalDex: (id: number) => number,
): LiveBattleMon {
  const next: LiveBattleMon = {
    ...prev,
    stats: [...prev.stats],
    types: [...prev.types],
    stages: [...prev.stages],
    moves: [...prev.moves],
    pp: [...prev.pp],
    maxPp: [...prev.maxPp],
    ivs: [...prev.ivs],
    evs: [...prev.evs],
  };
  if (delta.p !== undefined) {
    next.activeSlot = Number(delta.p);
  }
  if (Array.isArray(delta.h)) {
    next.hp = Number(delta.h[0] ?? next.hp);
    next.maxHp = Number(delta.h[1] ?? next.maxHp);
  }
  if (delta.st !== undefined) {
    next.status = Number(delta.st) || 0;
  }
  if (delta.lv !== undefined) {
    next.level = Number(delta.lv) || next.level;
  }
  if (delta.sp !== undefined) {
    next.species = toNationalDex(Number(delta.sp) || next.species);
  }
  if (delta.fm !== undefined) {
    next.form = Number(delta.fm) || 0;
  }
  if (delta.ab !== undefined) {
    next.ability = Number(delta.ab);
  }
  if (delta.it !== undefined) {
    next.heldItem = Number(delta.it) || 0;
  }
  if (delta.fl !== undefined) {
    const fl = Number(delta.fl) || 0;
    next.egg = Boolean(fl & BATTLE_MON_FLAGS.EGG);
    next.hiddenAbility = Boolean(fl & BATTLE_MON_FLAGS.HIDDEN_ABILITY);
    next.transformed = Boolean(fl & BATTLE_MON_FLAGS.TRANSFORMED);
    next.illusion = Boolean(fl & BATTLE_MON_FLAGS.ILLUSION);
    next.appeared = Boolean(fl & BATTLE_MON_FLAGS.APPEARED);
    next.substitute = Boolean(fl & BATTLE_MON_FLAGS.SUBSTITUTE);
    next.isPartner = Boolean(fl & BATTLE_MON_FLAGS.PARTNER);
    next.isNicknamed = Boolean(fl & BATTLE_MON_FLAGS.NICKNAMED);
  }
  if (Array.isArray(delta.tp)) {
    next.types = numArray(delta.tp).slice(0, 2);
  }
  if (Array.isArray(delta.bs) && delta.bs.length >= 5) {
    next.stats = numArray(delta.bs, 5);
  }
  if (Array.isArray(delta.sg)) {
    next.stages = delta.sg.length === 7 ? numArray(delta.sg, 7) : [...ZERO_7];
  }
  if (Array.isArray(delta.mv)) {
    next.moves = numArray(delta.mv)
      .filter((m) => m > 0)
      .slice(0, 4);
  }
  if (Array.isArray(delta.pp)) {
    next.pp = numArray(delta.pp).slice(0, next.moves.length || 4);
  }
  if (Array.isArray(delta.mp)) {
    next.maxPp = numArray(delta.mp).slice(0, next.moves.length || 4);
  }
  if (delta.exp !== undefined) {
    next.exp = Number(delta.exp) || 0;
  }
  if (delta.g !== undefined) {
    next.gender = clampGender(delta.g);
  }
  if (delta.sh !== undefined) {
    next.shiny = Boolean(delta.sh);
  }
  return next;
}

function applySideDelta(
  prevList: ReadonlyArray<LiveBattleMon>,
  deltas: ReadonlyArray<WireBattleDeltaEntry> | null | undefined,
  toNationalDex: (id: number) => number,
): Array<LiveBattleMon> {
  if (!Array.isArray(deltas) || deltas.length === 0) {
    return [...prevList];
  }
  const out = [...prevList];
  for (const d of deltas) {
    if (!d || typeof d !== 'object') {
      continue;
    }
    const slot = Number(d.i ?? d.slot);
    if (!Number.isInteger(slot) || slot < 0 || slot >= 12) {
      continue;
    }
    const existingIdx = out.findIndex((m) => m.slot === slot);
    if (existingIdx >= 0 && out[existingIdx]) {
      out[existingIdx] = patchBattleMon(out[existingIdx], d, toNationalDex);
    } else {
      out.push(decodeBattleMon(d, toNationalDex, slot));
    }
  }
  out.sort((a, b) => a.slot - b.slot);
  return out;
}

export function applyLiveBattleUpdate(
  current: LiveBattleState | null,
  delta: any,
  toNationalDex: (id: number) => number,
): LiveBattleState | null {
  if (!delta || typeof delta !== 'object') {
    return current;
  }
  if (!current) {
    return delta.ally || delta.foe || delta.opponents ? normalizeLiveBattle(delta, toNationalDex) : null;
  }
  const nextAlly = applySideDelta(current.ally || [], delta.a, toNationalDex);
  const nextFoe = applySideDelta(current.foe || current.opponents || [], delta.f, toNationalDex);
  const next: LiveBattleState = {
    ...current,
    ally: nextAlly,
    foe: nextFoe,
    opponents: nextFoe,
  };
  if (delta.turn !== undefined) {
    next.turn = Number(delta.turn) || 0;
  }
  if (delta.weather !== undefined) {
    next.weather = Number(delta.weather) || 0;
  }
  if (delta.weatherTurns !== undefined) {
    next.weatherTurns = Number(delta.weatherTurns) || 0;
  }
  if (delta.fieldState !== undefined) {
    next.fieldState = Number(delta.fieldState) || 0;
  }
  if (delta.fieldFlags !== undefined) {
    const ff = Number(delta.fieldFlags) || 0;
    next.fieldFlags = ff;
    next.trickRoom = Boolean(ff & BATTLE_FIELD_FLAGS.TRICK_ROOM);
    next.gravity = Boolean(ff & BATTLE_FIELD_FLAGS.GRAVITY);
    next.wonderRoom = Boolean(ff & BATTLE_FIELD_FLAGS.WONDER_ROOM);
    next.magicRoom = Boolean(ff & BATTLE_FIELD_FLAGS.MAGIC_ROOM);
    next.waitingForCommand = Boolean(ff & BATTLE_FIELD_FLAGS.WAITING_CMD);
  }
  if (delta.waitingForCommand !== undefined) {
    next.waitingForCommand = Boolean(delta.waitingForCommand);
  }
  return next;
}

interface BattleMonPayloadDeps {
  itemsById?: Readonly<Record<string, ReadonlyArray<string>>>;
  abilities?: ReadonlyArray<string>;
  moves: Readonly<Record<number, MoveRow | undefined>>;
}

export interface BattleMonPayloadOpts {
  kind?: string | undefined;
  tid?: number | undefined;
  slotKey?: string | undefined;
  partyIdx?: number | undefined;
  md?: string | undefined;
  mg?: number | undefined;
  fallbackAb?: string | undefined;
  fallbackMvs?: ReadonlyArray<number> | undefined;
}

export function buildBattleMonPayload(
  bm: LiveBattleMon,
  p: DexEntry,
  label: string,
  deps: BattleMonPayloadDeps,
  opts?: BattleMonPayloadOpts,
): Partial<ScaledTrainerMon> {
  const itemsById = deps.itemsById || {};
  const abilities = deps.abilities || [];
  const itemInfo = bm.heldItem ? itemsById[String(bm.heldItem)] : null;
  const rawAb = bm.ability !== null && bm.ability !== undefined && bm.ability > 0 ? abilities[bm.ability] || '' : '';
  const abNm = (rawAb && rawAb !== '--' ? rawAb : '') || opts?.fallbackAb || p.ab?.[0] || '';
  const mvIds: number[] = [];
  const livePp: number[] = [];
  const liveMaxPp: number[] = [];
  for (let idx = 0; idx < (bm.moves || []).length && mvIds.length < 4; idx++) {
    const mid = bm.moves[idx] ?? 0;
    if (mid > 0 && Boolean(deps.moves[mid])) {
      mvIds.push(mid);
      const ppVal = bm.pp[idx];
      if (ppVal !== undefined) {
        livePp.push(ppVal);
      }
      const maxPpVal = bm.maxPp[idx];
      if (maxPpVal !== undefined) {
        liveMaxPp.push(maxPpVal);
      }
    }
  }
  if (mvIds.length === 0 && opts?.fallbackMvs?.length) {
    for (const mid of opts.fallbackMvs) {
      if (mid > 0 && Boolean(deps.moves[mid]) && mvIds.length < 4) {
        mvIds.push(mid);
      }
    }
  }
  const lv = bm.level || 50;
  const natId = bm.nature ?? 0;
  const natNm = NATURE_LIST[natId] || 'Hardy';
  const pRaw = Math.floor(natId / 5);
  const mRaw = natId % 5;
  const pi = pRaw === mRaw ? -1 : (G5_NAT_DISP[pRaw] ?? -1);
  const mi = pRaw === mRaw ? -1 : (G5_NAT_DISP[mRaw] ?? -1);
  const ivs = bm.ivs.length === 6 ? bm.ivs : [0, 0, 0, 0, 0, 0];
  const evs = bm.evs.length === 6 ? bm.evs : [0, 0, 0, 0, 0, 0];
  const bs = (p.st || [50, 50, 50, 50, 50, 50]).slice(0, 6);
  const computedStats = bs.map((b, i) => {
    if (i === 0) {
      if (bm.maxHp > 0) {
        return bm.maxHp;
      }
      if (b === 1) {
        return 1;
      }
      return Math.floor(((2 * b + (ivs[0] ?? 0) + Math.floor((evs[0] ?? 0) / 4)) * lv) / 100) + lv + 10;
    }
    const raw = Math.floor(((2 * b + (ivs[i] ?? 0) + Math.floor((evs[i] ?? 0) / 4)) * lv) / 100) + 5;
    if (i === pi) {
      return Math.floor(raw * 1.1);
    }
    if (i === mi) {
      return Math.floor(raw * 0.9);
    }
    return raw;
  });
  const liveStats =
    bm.stats.length >= 5 && bm.stats.some((v) => v > 0)
      ? [bm.maxHp > 0 ? bm.maxHp : (computedStats[0] ?? 1), ...bm.stats.slice(0, 5)]
      : computedStats;
  const slotKey = opts?.slotKey || '';
  const payload: Partial<ScaledTrainerMon> = {
    i: p.i,
    n: p.n,
    tr: label,
    md: opts?.md || 'Live Battle',
    nick: bm.nickname || '',
    lv,
    ab: abNm,
    it: itemInfo?.[0] || '',
    itKey: itemInfo?.[1] || '',
    mvs: mvIds,
    st: liveStats,
    bs,
    nat: natNm,
    pi,
    mi,
    iv: ivs,
    ev: evs,
    sh: bm.shiny ? 1 : 0,
    gender: bm.gender,
    hp: bm.hp,
    maxHp: bm.maxHp,
    battleStatus: bm.status,
    stages: bm.stages,
    livePp,
    liveMaxPp,
    liveBattle: true,
  };
  if (opts?.kind) {
    payload.kind = opts.kind;
  }
  if (opts?.tid !== undefined) {
    payload.tid = opts.tid;
  }
  if (opts?.mg) {
    payload.mg = opts.mg;
  }
  if (slotKey) {
    payload._tmk = slotKey;
    payload._slot = slotKey.split(':')[1] || '';
  }
  if (opts?.partyIdx !== undefined) {
    payload.partyIdx = opts.partyIdx;
  }
  return payload;
}
