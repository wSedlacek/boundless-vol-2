/**
 * Pure-Binary LiveSync v4 (`B2L` / `0xB2 0x4C`) decoder.
 * Mirrors `3ds_port/nitro/src/platform/livesync_proto.c` byte-for-byte.
 */

export const LIVESYNC_BIN_MAGIC_0 = 0xb2;
export const LIVESYNC_BIN_MAGIC_1 = 0x4c; // 'L'
export const LIVESYNC_BIN_VERSION = 4;
export const LIVESYNC_BIN_HDR_SIZE = 12;

export const LS_BIN_TYPE = {
  HELLO: 1,
  SNAPSHOT: 2,
  PLAYER_POS: 3,
  PARTY: 4,
  BOX_DATA: 5,
  BOX_CHANGED: 6,
  BATTLE_START: 7,
  BATTLE_UPDATE: 8,
  EVENT: 9,
} as const;

export interface LiveSyncEnvelopeBase {
  readonly seq: number;
  readonly session: string;
}

export interface LiveSyncWireMon {
  readonly slot: number;
  readonly species: number;
  readonly form: number;
  readonly gender: number;
  readonly level: number;
  readonly ability: number;
  readonly nature: number;
  readonly shiny: boolean;
  readonly egg: boolean;
  readonly fateful: boolean;
  readonly hiddenAbility: boolean;
  readonly ivs: Array<number>;
  readonly evs: Array<number>;
  readonly moves: Array<number>;
  readonly pp: Array<number>;
  readonly nickname: string;
  readonly otName: string;
  readonly exp: number;
  readonly pid: string;
  readonly heldItem: number;
  readonly metLocation: number;
  readonly status: number;
  readonly ball: number;
  readonly friendship: number;
  readonly pokerus: number;
  hp?: number;
  maxHp?: number;
  companionSteps?: number;
  markings?: number;
}

export interface LiveSyncWireBattleMon {
  readonly i: number;
  readonly p: number;
  readonly sp: number;
  readonly fm: number;
  readonly g: number;
  readonly lv: number;
  readonly sh: number;
  readonly fl: number;
  readonly st: number;
  readonly h: [number, number];
  readonly ab: number;
  readonly it: number;
  readonly nt: number;
  readonly tp: Array<number>;
  readonly iv: Array<number>;
  bs?: Array<number>;
  sg?: Array<number>;
  mv?: Array<number>;
  pp?: Array<number>;
  mp?: Array<number>;
  ev?: Array<number>;
  exp?: number;
  pid?: string;
  ml?: number;
  bl?: number;
  fr?: number;
  pk?: number;
  nk?: string;
  ot?: string;
}

export interface LiveSyncWireBattleMonDelta {
  readonly i: number;
  p?: number;
  h?: [number, number];
  st?: number;
  lv?: number;
  sp?: number;
  fm?: number;
  ab?: number;
  it?: number;
  fl?: number;
  tp?: Array<number>;
  bs?: Array<number>;
  sg?: Array<number>;
  mv?: Array<number>;
  pp?: Array<number>;
  mp?: Array<number>;
  exp?: number;
  g?: number;
  sh?: number;
}

export interface LiveSyncWireBattleInfo {
  readonly kind: 'wild' | 'trainer';
  readonly style: 'single' | 'double' | 'triple' | 'rotation';
  readonly zoneId: number;
  readonly turn: number;
  readonly weather: number;
  readonly weatherTurns: number;
  readonly fieldState: number;
  readonly fieldFlags: number;
  readonly waitingForCommand: boolean;
  readonly ally: Array<LiveSyncWireBattleMon>;
  readonly foe: Array<LiveSyncWireBattleMon>;
  trainers?: Array<number>;
}

interface LiveSyncWireTowerRun {
  readonly floor: number;
  readonly room: number;
  readonly flags: Array<number>;
}

interface LiveSyncWireVanillaDex {
  readonly caughtBytes: Uint8Array;
  readonly seenMaleBytes: Uint8Array;
  readonly seenFemaleBytes: Uint8Array;
  readonly seenShinyMaleBytes: Uint8Array;
  readonly seenShinyFemaleBytes: Uint8Array;
  readonly seenFormsBytes: Uint8Array;
  readonly seenFormsShinyBytes: Uint8Array;
}

interface LiveSyncWireExtendedDex {
  readonly caughtBytes: Uint8Array;
  readonly seenMaleBytes: Uint8Array;
  readonly seenFemaleBytes: Uint8Array;
  readonly seenShinyMaleBytes: Uint8Array;
  readonly seenShinyFemaleBytes: Uint8Array;
  readonly forms: Array<{ readonly species: number; readonly normalMask: number; readonly shinyMask: number }>;
}

interface LiveSyncWireUnwritten {
  readonly version: number;
  readonly generation: number;
  readonly era: 'bw1' | 'bw2';
  readonly bw1Started: boolean;
  readonly bw1Completed: boolean;
  readonly irisCleared: boolean;
  readonly campaignStage: number;
  readonly ideologyChoice: number;
  readonly bw1BadgeMask: number;
  readonly bw1Starter: string | null;
  readonly bw1MegaRingClaimed: boolean;
  readonly bw1LibertyPassClaimed: boolean;
  readonly bw1E4Cleared: boolean;
  readonly bw1MegaStoneCount: number;
  readonly bw1MegaStones: Array<number>;
  readonly bw1PlayerName: string;
  readonly memoryLinkActive: boolean;
  readonly vaultUnlocked: boolean;
  readonly vaultMonCount: number;
  readonly vaultClaimedCount: number;
  readonly act2FractureVaultActive: boolean;
  readonly dexSnapshotFlags: number;
  readonly caughtStaticsLo: number;
  readonly caughtStaticsHi: number;
  readonly bw1FlagsBytes: Uint8Array;
  readonly bw1Works: Record<number, number>;
}

export interface LiveSyncWireSnapshot extends LiveSyncEnvelopeBase {
  readonly type: 'snapshot';
  readonly inGame: boolean;
  readonly game: string;
  readonly trainer?: {
    readonly name: string;
    readonly tid: number;
    readonly sid: number;
    readonly gender: number;
    readonly money: number;
    readonly playSeconds: number;
  };
  readonly difficulty?: string;
  readonly starter?: string | null;
  readonly zoneId?: number;
  readonly season?: number;
  readonly seasonName?: string;
  readonly timeOfDay?: number;
  levelCap?: number;
  nuzlocke?: boolean;
  playerPos?: {
    readonly zoneId: number;
    readonly x: number;
    readonly y: number;
    readonly z: number;
    readonly facing: number;
  };
  location?: {
    readonly zoneId: number;
    readonly gridX: number;
    readonly gridY: number;
    readonly gridZ: number;
    readonly facing: number;
    readonly weather: number;
  };
  tower?: { readonly black: number; readonly white: number; readonly run: LiveSyncWireTowerRun | null };
  badges?: {
    readonly unovaMask: number;
    readonly johtoMask: number;
    readonly firstLeague: boolean;
    readonly johtoLeague: boolean;
  };
  party?: Array<LiveSyncWireMon>;
  dex?: { vanilla?: LiveSyncWireVanillaDex; extended?: LiveSyncWireExtendedDex };
  bag?: Record<string, number>;
  extraTmBytes?: Uint8Array;
  flags?: {
    readonly standardBytes: Uint8Array;
    readonly extBytes: Uint8Array;
    readonly regionalBytes: Uint8Array;
    readonly regionalExtraBytes: Uint8Array;
  };
  vars?: Record<number, number>;
  boxesMeta?: {
    readonly total: number;
    readonly unlocked: number;
    readonly counts: Array<number>;
    readonly wallpapers: Array<number>;
    readonly names: Array<string>;
  };
  ownedSummary?: {
    readonly shinies: Array<{
      readonly species: number;
      readonly form: number;
      readonly gender: number;
      readonly box: number;
      readonly slot: number;
    }>;
    readonly forms: Array<{ readonly species: number; readonly form: number; readonly shiny: boolean }>;
    readonly pcHeldItems: Array<number>;
  };
  activeBattle?: LiveSyncWireBattleInfo;
  grottos?: { readonly visitedMask: number; readonly filledMask: number; readonly currentGrottoId: number };
  trades?: {
    readonly xtransceiverCompletedMask: number;
    readonly xtransceiverCounter: number;
    readonly xtransceiverLastSpecies: number;
    readonly xtransceiverBase: number;
    readonly xtransceiverCallCount: number;
    readonly xtransceiverMeeting: number;
    readonly xtransceiverMet: boolean;
    readonly xtransceiverHasSpecies: boolean;
    readonly fieldTradedMask: number;
  };
  unwritten?: LiveSyncWireUnwritten;
}

export interface LiveSyncBattleUpdateMsg extends LiveSyncEnvelopeBase {
  readonly type: 'battle_update';
  turn?: number;
  weather?: number;
  weatherTurns?: number;
  fieldState?: number;
  fieldFlags?: number;
  waitingForCommand?: boolean;
  a?: Array<LiveSyncWireBattleMon | LiveSyncWireBattleMonDelta>;
  f?: Array<LiveSyncWireBattleMon | LiveSyncWireBattleMonDelta>;
}

export type LiveSyncDecodedFrame =
  | (LiveSyncEnvelopeBase & {
      readonly type: 'hello';
      readonly protocol: number;
      readonly boxCount: number;
      readonly capabilities: Array<string>;
      readonly platform: string;
      readonly game: string;
      readonly hostname: string;
    })
  | LiveSyncWireSnapshot
  | (LiveSyncEnvelopeBase & {
      readonly type: 'player_position';
      readonly zoneId: number;
      readonly x: number;
      readonly y: number;
      readonly z: number;
      readonly facing: number;
    })
  | (LiveSyncEnvelopeBase & { readonly type: 'party_changed'; readonly party: Array<LiveSyncWireMon> })
  | (LiveSyncEnvelopeBase & {
      readonly type: 'box_data' | 'box_changed';
      readonly box: number;
      readonly wallpaper: number;
      readonly name: string;
      readonly mons: Array<LiveSyncWireMon>;
    })
  | (LiveSyncEnvelopeBase & LiveSyncWireBattleInfo & { readonly type: 'battle_start' })
  | LiveSyncBattleUpdateMsg
  | (LiveSyncEnvelopeBase & { readonly type: 'save_loaded' | 'new_game' | 'game_saved' })
  | (LiveSyncEnvelopeBase & { readonly type: 'zone_changed'; readonly zoneId: number; readonly prevZoneId: number })
  | (LiveSyncEnvelopeBase & { readonly type: 'difficulty_changed'; readonly difficulty: string })
  | (LiveSyncEnvelopeBase & {
      readonly type: 'starter_chosen';
      readonly starter: string | null;
      readonly species: number;
      readonly gender: number;
    })
  | (LiveSyncEnvelopeBase & {
      readonly type: 'badge_earned';
      readonly region: string;
      readonly badge: number;
      readonly unovaMask: number;
      readonly johtoMask: number;
    })
  | (LiveSyncEnvelopeBase & { readonly type: 'flag_changed'; readonly flagId: number; readonly value: boolean })
  | (LiveSyncEnvelopeBase & {
      readonly type: 'work_changed';
      readonly workId: number;
      readonly varId: number;
      readonly oldValue: number;
      readonly value: number;
    })
  | (LiveSyncEnvelopeBase & { readonly type: 'script_started'; readonly zoneId: number; readonly scriptId: number })
  | (LiveSyncEnvelopeBase & {
      readonly type: 'world_state_changed';
      readonly season: number;
      readonly seasonName: string;
      readonly timeOfDay: number;
    })
  | (LiveSyncEnvelopeBase & {
      readonly type: 'battle_end';
      readonly result: string;
      readonly kind: 'wild' | 'trainer';
      trainers?: Array<number>;
    })
  | (LiveSyncEnvelopeBase & {
      readonly type: 'pokemon_caught' | 'pokemon_received';
      readonly pokemon: LiveSyncWireMon;
      readonly newDex: boolean;
      readonly destination: 'party' | 'box';
      readonly box: number;
      readonly slot: number;
      readonly zoneId: number;
    })
  | (LiveSyncEnvelopeBase & {
      readonly type: 'pokemon_evolved';
      readonly slot: number;
      readonly fromSpecies: number;
      readonly toSpecies: number;
      readonly form: number;
      readonly gender: number;
      readonly shiny: boolean;
    })
  | (LiveSyncEnvelopeBase & {
      readonly type: 'egg_received' | 'egg_hatched';
      readonly slot: number;
      readonly species: number;
      readonly form: number;
      readonly gender: number;
      readonly shiny: boolean;
      readonly zoneId: number;
    })
  | (LiveSyncEnvelopeBase & {
      readonly type: 'dex_seen';
      readonly species: number;
      readonly form: number;
      readonly gender: number;
      readonly shiny: boolean;
    })
  | (LiveSyncEnvelopeBase & {
      readonly type: 'item_obtained' | 'item_used';
      readonly itemId: number;
      readonly delta: number;
      readonly total: number;
      readonly zoneId: number;
    })
  | (LiveSyncEnvelopeBase & {
      readonly type: 'grotto_visited';
      readonly grottoId: number;
      readonly visitedMask: number;
    })
  | (LiveSyncEnvelopeBase & {
      readonly type: 'npc_trade_completed';
      readonly tradeId: number;
      readonly species: number;
      readonly form: number;
      readonly gender: number;
      readonly shiny: boolean;
      readonly zoneId: number;
    });

const CAP_BITS: ReadonlyArray<readonly [number, string]> = [
  [1 << 0, 'snapshot'],
  [1 << 1, 'events'],
  [1 << 2, 'location'],
  [1 << 3, 'battle_live'],
  [1 << 4, 'battle_field'],
  [1 << 5, 'boxes'],
  [1 << 6, 'save_export'],
  [1 << 7, 'otel'],
  [1 << 8, 'linkroom'],
  [1 << 9, 'time_sync'],
  [1 << 10, 'player_position'],
  [1 << 11, 'boundless_ext'],
  [1 << 12, 'lan_tls'],
  [1 << 16, 'rpc'],
  [1 << 17, 'input'],
  [1 << 18, 'frame_control'],
  [1 << 19, 'clock_override'],
  [1 << 20, 'rng_control'],
  [1 << 21, 'state_mutate'],
  [1 << 22, 'world_control'],
  [1 << 23, 'mock_battle'],
  [1 << 24, 'screenshot'],
  [1 << 25, 'anim_capture'],
];

const DIFFICULTY_NAMES = ['easy', 'normal', 'challenge'] as const;
const STARTER_NAMES = ['snivy', 'tepig', 'oshawott'] as const;
const SEASON_NAMES = ['spring', 'summer', 'autumn', 'winter'] as const;
const BATTLE_STYLE_NAMES = ['single', 'double', 'triple', 'rotation'] as const;
const BATTLE_RESULT_NAMES = ['win', 'lose', 'flee', 'capture', 'draw'] as const;
const BADGE_REGION_NAMES = ['unova', 'johto', 'league'] as const;

const utf8Decoder = new TextDecoder('utf-8');

export function isArrayBuffer(value: unknown): value is ArrayBuffer {
  return Object.prototype.toString.call(value) === '[object ArrayBuffer]';
}

function toUint8Array(data: ArrayBuffer | Uint8Array): Uint8Array {
  return ArrayBuffer.isView(data) ? data : new Uint8Array(data);
}

export function isLiveSyncBinary(data: unknown): data is ArrayBuffer | Uint8Array {
  if (!isArrayBuffer(data) && !ArrayBuffer.isView(data)) {
    return false;
  }
  const u8 = ArrayBuffer.isView(data)
    ? new Uint8Array(data.buffer, data.byteOffset, data.byteLength)
    : new Uint8Array(data);
  return u8.byteLength >= LIVESYNC_BIN_HDR_SIZE && u8[0] === LIVESYNC_BIN_MAGIC_0 && u8[1] === LIVESYNC_BIN_MAGIC_1;
}

/** O(1) frame type peek for shared-socket leader caching (zero allocation, zero full decode). */
export function peekLiveSyncBinaryType(
  data: ArrayBuffer | Uint8Array,
): 'hello' | 'snapshot' | 'player_position' | null {
  const u8 = toUint8Array(data);
  if (u8.byteLength < LIVESYNC_BIN_HDR_SIZE || u8[0] !== LIVESYNC_BIN_MAGIC_0 || u8[1] !== LIVESYNC_BIN_MAGIC_1) {
    return null;
  }
  switch (u8[2]) {
    case LS_BIN_TYPE.HELLO:
      return 'hello';
    case LS_BIN_TYPE.SNAPSHOT:
      return 'snapshot';
    case LS_BIN_TYPE.PLAYER_POS:
      return 'player_position';
    default:
      return null;
  }
}

class BinReader {
  readonly u8: Uint8Array;
  readonly dv: DataView;
  pos = 0;

  constructor(data: ArrayBuffer | Uint8Array) {
    this.u8 = toUint8Array(data);
    this.dv = new DataView(this.u8.buffer, this.u8.byteOffset, this.u8.byteLength);
  }

  private ensure(n: number): void {
    if (this.pos + n > this.u8.byteLength) {
      throw new RangeError('Truncated LiveSync binary frame');
    }
  }

  u8Val(): number {
    this.ensure(1);
    const v = this.u8[this.pos] ?? 0;
    this.pos += 1;
    return v;
  }

  i8Val(): number {
    this.ensure(1);
    const v = this.dv.getInt8(this.pos);
    this.pos += 1;
    return v;
  }

  u16(): number {
    this.ensure(2);
    const v = this.dv.getUint16(this.pos, true);
    this.pos += 2;
    return v;
  }

  i16(): number {
    this.ensure(2);
    const v = this.dv.getInt16(this.pos, true);
    this.pos += 2;
    return v;
  }

  u32(): number {
    this.ensure(4);
    const v = this.dv.getUint32(this.pos, true);
    this.pos += 4;
    return v;
  }

  i32(): number {
    this.ensure(4);
    const v = this.dv.getInt32(this.pos, true);
    this.pos += 4;
    return v;
  }

  u64Pair(): readonly [number, number] {
    const lo = this.u32();
    const hi = this.u32();
    return [lo, hi] as const;
  }

  bytes(len: number): Uint8Array {
    this.ensure(len);
    const slice = this.u8.subarray(this.pos, this.pos + len);
    this.pos += len;
    return slice;
  }

  u8Arr(len: number): Array<number> {
    this.ensure(len);
    const out: Array<number> = [];
    for (let i = 0; i < len; i++) {
      out.push(this.u8[this.pos + i] ?? 0);
    }
    this.pos += len;
    return out;
  }

  i8Arr(len: number): Array<number> {
    this.ensure(len);
    const out: Array<number> = [];
    for (let i = 0; i < len; i++) {
      out.push(this.dv.getInt8(this.pos + i));
    }
    this.pos += len;
    return out;
  }

  u16Arr(len: number): Array<number> {
    this.ensure(len * 2);
    const out: Array<number> = [];
    for (let i = 0; i < len; i++) {
      out.push(this.dv.getUint16(this.pos + i * 2, true));
    }
    this.pos += len * 2;
    return out;
  }

  str8(): string {
    const len = this.u8Val();
    if (len === 0) {
      return '';
    }
    return utf8Decoder.decode(this.bytes(len));
  }
}

function difficultyName(d: number): string {
  return DIFFICULTY_NAMES[d] ?? 'normal';
}

function starterName(s: number): string | null {
  return s >= 0 && s < STARTER_NAMES.length ? (STARTER_NAMES[s] ?? null) : null;
}

function decodeCapabilities(mask: number): Array<string> {
  const out: Array<string> = [];
  for (const [bit, name] of CAP_BITS) {
    if ((mask & bit) !== 0) {
      out.push(name);
    }
  }
  return out;
}

function decodeMon(r: BinReader): LiveSyncWireMon {
  const slot = r.u8Val();
  const species = r.u16();
  const form = r.u8Val();
  const gender = r.u8Val();
  const level = r.u8Val();
  const ability = r.u16();
  const nature = r.u8Val();
  const flags = r.u8Val();

  const includeHp = (flags & (1 << 4)) !== 0;
  const hasEvs = (flags & (1 << 5)) !== 0;
  const hasMoves = (flags & (1 << 6)) !== 0;
  const hasMeta = (flags & (1 << 7)) !== 0;

  let hp = 0;
  let maxHp = 0;
  if (includeHp) {
    hp = r.u16();
    maxHp = r.u16();
  }

  let exp = 0;
  let pid = '';
  let heldItem = 0;
  let metLocation = 0;
  let companionSteps = 0;
  let status = 0;
  let ball = 0;
  let friendship = 0;
  let pokerus = 0;
  let markings = 0;
  if (hasMeta) {
    exp = r.u32();
    const pidNum = r.u32();
    pid = pidNum !== 0 ? pidNum.toString(16).padStart(8, '0') : '';
    heldItem = r.u16();
    metLocation = r.u16();
    companionSteps = r.u16();
    status = r.u8Val();
    ball = r.u8Val();
    friendship = r.u8Val();
    pokerus = r.u8Val();
    markings = r.u8Val();
  }

  const ivs = r.u8Arr(6);
  const evs = hasEvs ? r.u8Arr(6) : [0, 0, 0, 0, 0, 0];
  let moves: Array<number> = [];
  let pp: Array<number> = [];
  if (hasMoves) {
    const mvLen = r.u8Val();
    moves = r.u16Arr(mvLen);
    pp = r.u8Arr(mvLen);
  }
  const nickname = r.str8();
  const otName = r.str8();

  const out: LiveSyncWireMon = {
    slot,
    species,
    form,
    gender,
    level,
    ability,
    nature,
    shiny: (flags & (1 << 0)) !== 0,
    egg: (flags & (1 << 1)) !== 0,
    fateful: (flags & (1 << 2)) !== 0,
    hiddenAbility: (flags & (1 << 3)) !== 0,
    ivs,
    evs,
    moves,
    pp,
    nickname,
    otName,
    exp,
    pid,
    heldItem,
    metLocation,
    status,
    ball,
    friendship,
    pokerus,
  };
  if (includeHp) {
    out.hp = hp;
    out.maxHp = maxHp;
  }
  if (companionSteps !== 0) {
    out.companionSteps = companionSteps;
  }
  if (markings !== 0) {
    out.markings = markings;
  }
  return out;
}

function decodeBattleMon(r: BinReader): LiveSyncWireBattleMon {
  const slot = r.u8Val();
  const activeSlot = r.i8Val();
  const species = r.u16();
  const form = r.u8Val();
  const gender = r.u8Val();
  const level = r.u8Val();
  const shiny = r.u8Val();
  const flags = r.u8Val();
  const status = r.u8Val();
  const hp = r.u16();
  const maxHp = r.u16();
  const ability = r.u16();
  const heldItem = r.u16();
  const nature = r.u8Val();
  const t0 = r.u8Val();
  const t1 = r.u8Val();
  const bmFlags = r.u8Val();
  const iv = r.u8Arr(6);

  const out: LiveSyncWireBattleMon = {
    i: slot,
    p: activeSlot,
    sp: species,
    fm: form,
    g: gender,
    lv: level,
    sh: shiny,
    fl: flags,
    st: status,
    h: [hp, maxHp],
    ab: ability,
    it: heldItem,
    nt: nature,
    tp: t0 === t1 ? [t0] : [t0, t1],
    iv,
  };
  if (bmFlags & (1 << 0)) {
    out.bs = r.u16Arr(5);
  }
  if (bmFlags & (1 << 1)) {
    out.sg = r.i8Arr(7);
  }
  if (bmFlags & (1 << 2)) {
    const mvLen = r.u8Val();
    out.mv = r.u16Arr(mvLen);
    out.pp = r.u8Arr(mvLen);
    if (bmFlags & (1 << 3)) {
      out.mp = r.u8Arr(mvLen);
    }
  }
  if (bmFlags & (1 << 4)) {
    out.ev = r.u8Arr(6);
  }
  if (bmFlags & (1 << 5)) {
    const exp = r.u32();
    const pidNum = r.u32();
    const metLocation = r.u16();
    const ball = r.u8Val();
    const friendship = r.u8Val();
    const pokerus = r.u8Val();
    if (exp !== 0) {
      out.exp = exp;
    }
    if (pidNum !== 0) {
      out.pid = pidNum.toString(16).padStart(8, '0');
    }
    if (metLocation !== 0) {
      out.ml = metLocation;
    }
    if (ball !== 0) {
      out.bl = ball;
    }
    if (friendship !== 0) {
      out.fr = friendship;
    }
    if (pokerus !== 0) {
      out.pk = pokerus;
    }
  }
  const nk = r.str8();
  const ot = r.str8();
  if (nk) {
    out.nk = nk;
  }
  if (ot) {
    out.ot = ot;
  }
  return out;
}

function decodeBattleMonDelta(r: BinReader): LiveSyncWireBattleMonDelta {
  const slot = r.u8Val();
  const diff = r.u32();
  const out: LiveSyncWireBattleMonDelta = { i: slot };
  if (diff & (1 << 0)) {
    out.p = r.i8Val();
  }
  if (diff & (1 << 1)) {
    out.h = [r.u16(), r.u16()];
  }
  if (diff & (1 << 2)) {
    out.st = r.u8Val();
  }
  if (diff & (1 << 3)) {
    out.lv = r.u8Val();
  }
  if (diff & (1 << 4)) {
    out.sp = r.u16();
  }
  if (diff & (1 << 5)) {
    out.fm = r.u8Val();
  }
  if (diff & (1 << 6)) {
    out.ab = r.u16();
  }
  if (diff & (1 << 7)) {
    out.it = r.u16();
  }
  if (diff & (1 << 8)) {
    out.fl = r.u8Val();
  }
  if (diff & (1 << 9)) {
    const t0 = r.u8Val();
    const t1 = r.u8Val();
    out.tp = t0 === t1 ? [t0] : [t0, t1];
  }
  if (diff & (1 << 10)) {
    out.bs = r.u16Arr(5);
  }
  if (diff & (1 << 11)) {
    out.sg = r.i8Arr(7);
  }
  if (diff & (1 << 12)) {
    out.mv = r.u16Arr(r.u8Val());
  }
  if (diff & (1 << 13)) {
    out.pp = r.u8Arr(r.u8Val());
  }
  if (diff & (1 << 14)) {
    out.mp = r.u8Arr(r.u8Val());
  }
  if (diff & (1 << 15)) {
    out.exp = r.u32();
  }
  if (diff & (1 << 16)) {
    out.g = r.u8Val();
  }
  if (diff & (1 << 17)) {
    out.sh = r.u8Val();
  }
  return out;
}

function decodeBattleInfo(r: BinReader): LiveSyncWireBattleInfo {
  const kind = r.u8Val();
  const style = r.u8Val();
  const weather = r.u8Val();
  const weatherTurns = r.u8Val();
  const fieldFlags = r.u8Val();
  const allyCount = r.u8Val();
  const foeCount = r.u8Val();
  const zoneId = r.u16();
  const turn = r.u16();
  const tr0 = r.u16();
  const tr1 = r.u16();
  const fieldState = r.u32();

  const ally: Array<LiveSyncWireBattleMon> = [];
  for (let i = 0; i < allyCount; i++) {
    ally.push(decodeBattleMon(r));
  }
  const foe: Array<LiveSyncWireBattleMon> = [];
  for (let i = 0; i < foeCount; i++) {
    foe.push(decodeBattleMon(r));
  }

  const out: LiveSyncWireBattleInfo = {
    kind: kind === 1 ? 'trainer' : 'wild',
    style: BATTLE_STYLE_NAMES[style] ?? 'single',
    zoneId,
    turn,
    weather,
    weatherTurns,
    fieldState,
    fieldFlags,
    waitingForCommand: (fieldFlags & (1 << 4)) !== 0,
    ally,
    foe,
  };
  if (tr0 !== 0) {
    out.trainers = tr1 !== 0 ? [tr0, tr1] : [tr0];
  }
  return out;
}

function decodeEvent(r: BinReader, base: LiveSyncEnvelopeBase): LiveSyncDecodedFrame | null {
  const evType = r.u8Val();
  switch (evType) {
    case 1:
      return { ...base, type: 'save_loaded' };
    case 2:
      return { ...base, type: 'new_game' };
    case 3:
      return { ...base, type: 'game_saved' };
    case 4:
      return { ...base, type: 'zone_changed', zoneId: r.u16(), prevZoneId: r.u16() };
    case 5:
      return { ...base, type: 'difficulty_changed', difficulty: difficultyName(r.u8Val()) };
    case 6: {
      const starter = starterName(r.i8Val());
      const species = r.u16();
      const gender = r.u8Val();
      return { ...base, type: 'starter_chosen', starter, species, gender };
    }
    case 7: {
      const region = BADGE_REGION_NAMES[r.u8Val()] ?? 'unova';
      const badge = r.u8Val();
      const unovaMask = r.u8Val();
      const johtoMask = r.u8Val();
      return { ...base, type: 'badge_earned', region, badge, unovaMask, johtoMask };
    }
    case 8:
      return { ...base, type: 'flag_changed', flagId: r.u16(), value: r.u8Val() !== 0 };
    case 9: {
      const workId = r.u16();
      const oldValue = r.u16();
      const value = r.u16();
      return { ...base, type: 'work_changed', workId, varId: workId, oldValue, value };
    }
    case 10:
      return { ...base, type: 'script_started', zoneId: r.u16(), scriptId: r.u16() };
    case 11: {
      const season = r.u8Val();
      const timeOfDay = r.u8Val();
      return {
        ...base,
        type: 'world_state_changed',
        season,
        seasonName: SEASON_NAMES[season & 3] ?? 'spring',
        timeOfDay,
      };
    }
    case 13: {
      const result = BATTLE_RESULT_NAMES[r.u8Val()] ?? 'draw';
      const kind = r.u8Val() === 1 ? 'trainer' : 'wild';
      const t0 = r.u16();
      const t1 = r.u16();
      const out: LiveSyncEnvelopeBase & {
        readonly type: 'battle_end';
        readonly result: string;
        readonly kind: 'wild' | 'trainer';
        trainers?: Array<number>;
      } = { ...base, type: 'battle_end', result, kind };
      if (t0 !== 0) {
        out.trainers = t1 !== 0 ? [t0, t1] : [t0];
      }
      return out;
    }
    case 14:
    case 15: {
      const pokemon = decodeMon(r);
      const newDex = r.u8Val() !== 0;
      const dest = r.u8Val();
      const box = r.u8Val();
      const slot = r.u8Val();
      const zoneId = r.u16();
      return {
        ...base,
        type: evType === 14 ? 'pokemon_caught' : 'pokemon_received',
        pokemon,
        newDex,
        destination: dest === 1 ? 'box' : 'party',
        box,
        slot,
        zoneId,
      };
    }
    case 16: {
      const slot = r.u8Val();
      const fromSpecies = r.u16();
      const toSpecies = r.u16();
      const form = r.u8Val();
      const gender = r.u8Val();
      const shiny = r.u8Val() !== 0;
      return { ...base, type: 'pokemon_evolved', slot, fromSpecies, toSpecies, form, gender, shiny };
    }
    case 17:
    case 18: {
      const slot = r.u8Val();
      const species = r.u16();
      const form = r.u8Val();
      const gender = r.u8Val();
      const shiny = r.u8Val() !== 0;
      const zoneId = r.u16();
      return {
        ...base,
        type: evType === 17 ? 'egg_received' : 'egg_hatched',
        slot,
        species,
        form,
        gender,
        shiny,
        zoneId,
      };
    }
    case 19: {
      const species = r.u16();
      const form = r.u8Val();
      const gender = r.u8Val();
      const shiny = r.u8Val() !== 0;
      return { ...base, type: 'dex_seen', species, form, gender, shiny };
    }
    case 20:
    case 21: {
      const itemId = r.u16();
      const delta = r.i32();
      const total = r.u16();
      const zoneId = r.u16();
      return {
        ...base,
        type: evType === 20 ? 'item_obtained' : 'item_used',
        itemId,
        delta,
        total,
        zoneId,
      };
    }
    case 22: {
      const grottoId = r.u8Val();
      const visitedMask = r.u32();
      return { ...base, type: 'grotto_visited', grottoId, visitedMask };
    }
    case 23: {
      const tradeId = r.u8Val();
      const species = r.u16();
      const form = r.u8Val();
      const gender = r.u8Val();
      const shiny = r.u8Val() !== 0;
      const zoneId = r.u16();
      return { ...base, type: 'npc_trade_completed', tradeId, species, form, gender, shiny, zoneId };
    }
    default:
      return null;
  }
}

function decodeSnapshot(r: BinReader, base: LiveSyncEnvelopeBase): LiveSyncWireSnapshot {
  const inGame = r.u8Val() !== 0;
  const game = r.str8();
  if (!inGame) {
    return { ...base, type: 'snapshot', inGame: false, game };
  }

  const trainerName = r.str8();
  const tid = r.u16();
  const sid = r.u16();
  const gender = r.u8Val();
  const difficulty = difficultyName(r.u8Val());
  const starter = starterName(r.i8Val());
  const levelCap = r.u8Val();
  const nuzlocke = r.u8Val() !== 0;
  const money = r.u32();
  const playSeconds = r.u32();
  const zoneId = r.u16();
  const season = r.u8Val();
  const timeOfDay = r.u8Val();
  const snapFlags = r.u8Val();

  const out: LiveSyncWireSnapshot = {
    ...base,
    type: 'snapshot',
    inGame: true,
    game,
    trainer: { name: trainerName, tid, sid, gender, money, playSeconds },
    difficulty,
    starter,
    zoneId,
    season,
    seasonName: SEASON_NAMES[season & 3] ?? 'spring',
    timeOfDay,
  };
  if (levelCap > 0) {
    out.levelCap = levelCap;
  }
  if (nuzlocke) {
    out.nuzlocke = true;
  }

  if (snapFlags & (1 << 0)) {
    out.playerPos = {
      zoneId: r.u16(),
      x: r.i32(),
      y: r.i32(),
      z: r.i32(),
      facing: r.u8Val(),
    };
  }
  if (snapFlags & (1 << 1)) {
    out.location = {
      zoneId,
      gridX: r.i16(),
      gridY: r.i16(),
      gridZ: r.i16(),
      facing: r.u8Val(),
      weather: r.u8Val(),
    };
  }
  if (snapFlags & (1 << 2)) {
    const black = r.u8Val();
    const white = r.u8Val();
    let run: LiveSyncWireTowerRun | null = null;
    if (snapFlags & (1 << 3)) {
      const floor = r.u8Val();
      const room = r.u8Val();
      const flags = [r.u32(), r.u32(), r.u32(), r.u32(), r.u32()];
      run = { floor, room, flags };
    }
    out.tower = { black, white, run };
  }

  const unovaMask = r.u8Val();
  const johtoMask = r.u8Val();
  const firstLeague = r.u8Val() !== 0;
  const johtoLeague = r.u8Val() !== 0;
  out.badges = { unovaMask, johtoMask, firstLeague, johtoLeague };

  const partyCount = r.u8Val();
  const party: Array<LiveSyncWireMon> = [];
  for (let i = 0; i < partyCount; i++) {
    party.push(decodeMon(r));
  }
  out.party = party;

  const dex: { vanilla?: LiveSyncWireVanillaDex; extended?: LiveSyncWireExtendedDex } = {};
  if (snapFlags & (1 << 4)) {
    dex.vanilla = {
      caughtBytes: r.bytes(84),
      seenMaleBytes: r.bytes(84),
      seenFemaleBytes: r.bytes(84),
      seenShinyMaleBytes: r.bytes(84),
      seenShinyFemaleBytes: r.bytes(84),
      seenFormsBytes: r.bytes(11),
      seenFormsShinyBytes: r.bytes(11),
    };
  }
  if (snapFlags & (1 << 5)) {
    const extLen = r.u16();
    const caughtBytes = r.bytes(extLen);
    const seenMaleBytes = r.bytes(extLen);
    const seenFemaleBytes = r.bytes(extLen);
    const seenShinyMaleBytes = r.bytes(extLen);
    const seenShinyFemaleBytes = r.bytes(extLen);
    const formCount = r.u16();
    const forms: Array<{ readonly species: number; readonly normalMask: number; readonly shinyMask: number }> = [];
    for (let i = 0; i < formCount; i++) {
      forms.push({ species: r.u16(), normalMask: r.u32(), shinyMask: r.u32() });
    }
    dex.extended = {
      caughtBytes,
      seenMaleBytes,
      seenFemaleBytes,
      seenShinyMaleBytes,
      seenShinyFemaleBytes,
      forms,
    };
  }
  out.dex = dex;

  const bagCount = r.u16();
  const bag: Record<string, number> = {};
  for (let i = 0; i < bagCount; i++) {
    const id = r.u16();
    const qty = r.u16();
    bag[String(id)] = qty;
  }
  out.bag = bag;
  const tmLen = r.u8Val();
  if (tmLen > 0) {
    out.extraTmBytes = r.bytes(tmLen);
  }

  const stdFlagsBytes = r.bytes(r.u16());
  const extFlagsBytes = r.bytes(r.u16());
  const regionalFlagsBytes = r.bytes(r.u16());
  const regionalExtraFlagsBytes = r.bytes(r.u16());
  out.flags = {
    standardBytes: stdFlagsBytes,
    extBytes: extFlagsBytes,
    regionalBytes: regionalFlagsBytes,
    regionalExtraBytes: regionalExtraFlagsBytes,
  };

  const workCount = r.u16();
  const vars: Record<number, number> = {};
  for (let i = 0; i < workCount; i++) {
    const wid = r.u16();
    const val = r.u16();
    vars[wid] = val;
  }
  out.vars = vars;

  const boxesTotal = r.u8Val();
  const boxesUnlocked = r.u8Val();
  const counts = r.u8Arr(boxesTotal);
  const wallpapers = r.u8Arr(boxesTotal);
  const names: Array<string> = [];
  for (let i = 0; i < boxesTotal; i++) {
    names.push(r.str8());
  }
  out.boxesMeta = { total: boxesTotal, unlocked: boxesUnlocked, counts, wallpapers, names };

  const shinyCount = r.u16();
  const shinies: Array<{
    readonly species: number;
    readonly form: number;
    readonly gender: number;
    readonly box: number;
    readonly slot: number;
  }> = [];
  for (let i = 0; i < shinyCount; i++) {
    shinies.push({ species: r.u16(), form: r.u8Val(), gender: r.u8Val(), box: r.u8Val(), slot: r.u8Val() });
  }
  const ownedFormCount = r.u16();
  const ownedForms: Array<{ readonly species: number; readonly form: number; readonly shiny: boolean }> = [];
  for (let i = 0; i < ownedFormCount; i++) {
    ownedForms.push({ species: r.u16(), form: r.u8Val(), shiny: r.u8Val() !== 0 });
  }
  const pcHeldCount = r.u16();
  const pcHeldItems = r.u16Arr(pcHeldCount);
  out.ownedSummary = { shinies, forms: ownedForms, pcHeldItems };

  if (snapFlags & (1 << 6)) {
    out.activeBattle = decodeBattleInfo(r);
  }

  out.grottos = {
    visitedMask: r.u32(),
    filledMask: r.u32(),
    currentGrottoId: r.i8Val(),
  };

  const xMask = r.u32();
  const xCounter = r.u16();
  const xLastSpecies = r.u16();
  const xBase = r.u8Val();
  const xCalls = r.u8Val();
  const xMeeting = r.u8Val();
  const xMet = r.u8Val() !== 0;
  const xHasSp = r.u8Val() !== 0;
  const fieldTradedMask = r.u8Val();
  out.trades = {
    xtransceiverCompletedMask: xMask,
    xtransceiverCounter: xCounter,
    xtransceiverLastSpecies: xLastSpecies,
    xtransceiverBase: xBase,
    xtransceiverCallCount: xCalls,
    xtransceiverMeeting: xMeeting,
    xtransceiverMet: xMet,
    xtransceiverHasSpecies: xHasSp,
    fieldTradedMask,
  };

  if (snapFlags & (1 << 7)) {
    const version = r.u8Val();
    const era = r.u8Val() === 1 ? 'bw1' : 'bw2';
    const v3Bits = r.u16();
    const campaignStage = r.u8Val();
    const ideologyChoice = r.u8Val();
    const bw1BadgeMask = r.u8Val();
    const bw1Starter = starterName(r.i8Val());
    const dexSnapshotFlags = r.u8Val();
    const vaultMonCount = r.u16();
    const vaultClaimedCount = r.u16();
    const [genLo, genHi] = r.u64Pair();
    const [csLo, csHi] = r.u64Pair();
    const msCount = r.u8Val();
    const bw1MegaStones = r.u16Arr(msCount);
    const bw1PlayerName = r.str8();
    const bw1FlagsBytes = r.bytes(r.u16());
    const bw1WorkCount = r.u16();
    const bw1Works: Record<number, number> = {};
    for (let i = 0; i < bw1WorkCount; i++) {
      const idx = r.u16();
      const val = r.u16();
      bw1Works[idx] = val;
    }
    out.unwritten = {
      version,
      generation: genLo + genHi * 4_294_967_296,
      era,
      bw1Started: (v3Bits & (1 << 0)) !== 0,
      bw1Completed: (v3Bits & (1 << 1)) !== 0,
      irisCleared: (v3Bits & (1 << 2)) !== 0,
      campaignStage,
      ideologyChoice,
      bw1BadgeMask,
      bw1Starter,
      bw1MegaRingClaimed: (v3Bits & (1 << 3)) !== 0,
      bw1LibertyPassClaimed: (v3Bits & (1 << 4)) !== 0,
      bw1E4Cleared: (v3Bits & (1 << 5)) !== 0,
      bw1MegaStoneCount: msCount,
      bw1MegaStones,
      bw1PlayerName,
      memoryLinkActive: (v3Bits & (1 << 6)) !== 0,
      vaultUnlocked: (v3Bits & (1 << 7)) !== 0,
      vaultMonCount,
      vaultClaimedCount,
      act2FractureVaultActive: (v3Bits & (1 << 8)) !== 0,
      dexSnapshotFlags,
      caughtStaticsLo: csLo,
      caughtStaticsHi: csHi,
      bw1FlagsBytes,
      bw1Works,
    };
  }

  return out;
}

export function decodeLiveSyncBinary(data: ArrayBuffer | Uint8Array): LiveSyncDecodedFrame | null {
  try {
    const r = new BinReader(data);
    if (r.u8.byteLength < LIVESYNC_BIN_HDR_SIZE) {
      return null;
    }
    const m0 = r.u8Val();
    const m1 = r.u8Val();
    if (m0 !== LIVESYNC_BIN_MAGIC_0 || m1 !== LIVESYNC_BIN_MAGIC_1) {
      return null;
    }
    const msgType = r.u8Val();
    const version = r.u8Val();
    const seq = r.u32();
    const sessionId = r.u32();
    const base: LiveSyncEnvelopeBase = {
      seq,
      session: sessionId.toString(16).padStart(8, '0'),
    };

    switch (msgType) {
      case LS_BIN_TYPE.HELLO: {
        const boxCount = r.u8Val();
        const capsMask = r.u32();
        const platform = r.str8();
        const game = r.str8();
        const hostname = r.str8();
        return {
          ...base,
          type: 'hello',
          protocol: version,
          boxCount,
          capabilities: decodeCapabilities(capsMask),
          platform,
          game,
          hostname,
        };
      }
      case LS_BIN_TYPE.SNAPSHOT:
        return decodeSnapshot(r, base);
      case LS_BIN_TYPE.PLAYER_POS:
        return {
          ...base,
          type: 'player_position',
          zoneId: r.u16(),
          x: r.i32(),
          y: r.i32(),
          z: r.i32(),
          facing: r.u8Val(),
        };
      case LS_BIN_TYPE.PARTY: {
        const count = r.u8Val();
        const party: Array<LiveSyncWireMon> = [];
        for (let i = 0; i < count; i++) {
          party.push(decodeMon(r));
        }
        return { ...base, type: 'party_changed', party };
      }
      case LS_BIN_TYPE.BOX_DATA:
      case LS_BIN_TYPE.BOX_CHANGED: {
        const box = r.u8Val();
        const wallpaper = r.u8Val();
        const count = r.u8Val();
        const name = r.str8();
        const mons: Array<LiveSyncWireMon> = [];
        for (let i = 0; i < count; i++) {
          mons.push(decodeMon(r));
        }
        return {
          ...base,
          type: msgType === LS_BIN_TYPE.BOX_CHANGED ? 'box_changed' : 'box_data',
          box,
          wallpaper,
          name,
          mons,
        };
      }
      case LS_BIN_TYPE.BATTLE_START:
        return { ...base, type: 'battle_start', ...decodeBattleInfo(r) };
      case LS_BIN_TYPE.BATTLE_UPDATE: {
        const hdrMask = r.u8Val();
        const out: LiveSyncBattleUpdateMsg = { ...base, type: 'battle_update' };
        if (hdrMask & (1 << 0)) {
          out.turn = r.u16();
        }
        if (hdrMask & (1 << 1)) {
          out.weather = r.u8Val();
          out.weatherTurns = r.u8Val();
        }
        if (hdrMask & (1 << 2)) {
          out.fieldState = r.u32();
        }
        if (hdrMask & (1 << 3)) {
          const ff = r.u8Val();
          out.fieldFlags = ff;
          out.waitingForCommand = (ff & (1 << 4)) !== 0;
        }
        if (hdrMask & (1 << 4)) {
          const n = r.u8Val();
          const a: Array<LiveSyncWireBattleMon | LiveSyncWireBattleMonDelta> = [];
          for (let i = 0; i < n; i++) {
            const isFull = r.u8Val() !== 0;
            a.push(isFull ? decodeBattleMon(r) : decodeBattleMonDelta(r));
          }
          out.a = a;
        }
        if (hdrMask & (1 << 5)) {
          const n = r.u8Val();
          const f: Array<LiveSyncWireBattleMon | LiveSyncWireBattleMonDelta> = [];
          for (let i = 0; i < n; i++) {
            const isFull = r.u8Val() !== 0;
            f.push(isFull ? decodeBattleMon(r) : decodeBattleMonDelta(r));
          }
          out.f = f;
        }
        return out;
      }
      case LS_BIN_TYPE.EVENT:
        return decodeEvent(r, base);
      default:
        return null;
    }
  } catch {
    return null;
  }
}

/** Decode either a LiveSync v4 binary frame (ArrayBuffer/Uint8Array) or a JSON string frame. */
export function parseLiveSyncFrame(raw: string | ArrayBuffer | Uint8Array): LiveSyncDecodedFrame | null {
  if (typeof raw === 'string') {
    try {
      const parsed: unknown = JSON.parse(raw);
      return parsed && typeof parsed === 'object' ? (parsed as LiveSyncDecodedFrame) : null;
    } catch {
      return null;
    }
  }
  return decodeLiveSyncBinary(raw);
}
