import { chapterNames } from './guide/chapter-names';
import type { AtlasFrame } from './components/guide/atlas-frame';
import { calcRawStat, getNatureMultipliers, NATURE_LIST } from './stat-math';
import { STAT_LABELS } from './components/guide/stats';
import { guideData as rawData } from './unwritten-guide-data';
import rawTrainers from './unwritten-trainers.json';
import {
  UNWRITTEN_BOSS_EDITORIAL,
  UNWRITTEN_CHAPTER_EDITORIAL,
  UNWRITTEN_EXTRA_BOSS_META,
} from './unwritten-editorial';
import type { UnwrittenBossEditorial, UnwrittenChapterEditorial } from './unwritten-editorial';
import type { V2MoveCategory, V2RosterMon, V2StatEntry } from './guide/editorial-bosses';
import type { Difficulty } from './types';
import { unwrittenAdjustedLevel } from './level-caps-data';

interface UnwrittenSpeciesMeta {
  readonly d: number;
  readonly abilities: ReadonlyArray<string>;
  readonly i: number;
  /** personalIndex */
  readonly pidx: number;
  readonly s: string;
  readonly t: ReadonlyArray<string>;
  readonly st: ReadonlyArray<number>;
}

interface UnwrittenMoveMeta {
  readonly id: string;
  readonly t: string;
  readonly c: V2MoveCategory;
  readonly bp: number;
  readonly priority?: number;
}

export interface UnwrittenPickupItem {
  readonly npcGift?: boolean;
  readonly name: string;
  readonly label: string;
  readonly qty: number;
  readonly isTm: boolean;
  readonly itemKey: string;
}

export interface UnwrittenHiddenItem {
  readonly name: string;
  readonly qty: number;
  readonly itemKey: string;
}

interface UnwrittenWorldTrainerMon extends UnwrittenBossMon {
  readonly ability: string;
}

export interface UnwrittenWorldTrainer {
  readonly classId: number;
  readonly tid: number;
  readonly className: string;
  readonly name: string;
  readonly minLv: number;
  readonly maxLv: number;
  readonly isDouble: boolean;
  readonly isHealer: boolean;
  readonly party: ReadonlyArray<UnwrittenWorldTrainerMon>;
}

export interface UnwrittenMapPin {
  readonly k: 'item' | 'hidden' | 'trainer' | 'warp' | 'interior' | 'gift' | 'trade' | 'static';
  readonly map?: string;
  readonly targetMap?: string;
  readonly iz?: number;
  readonly c: string;
  readonly x: number;
  readonly y: number;
  readonly ax: number;
  readonly ay: number;
  readonly l: string;
  readonly itemKey?: string;
  readonly tid?: number;
  readonly th?: string;
  readonly w?: number;
  readonly h?: number;
}

export interface UnwrittenAreaMapPins {
  readonly layers?: ReadonlyArray<string>;
  readonly w: number;
  readonly h: number;
  readonly pins: ReadonlyArray<UnwrittenMapPin>;
}

interface UnwrittenLandmarkWorldData {
  readonly layers?: ReadonlyArray<string>;
  readonly items: ReadonlyArray<UnwrittenPickupItem>;
  readonly hidden: ReadonlyArray<UnwrittenHiddenItem>;
  readonly trainers: ReadonlyArray<UnwrittenWorldTrainer>;
  readonly pins?: ReadonlyArray<UnwrittenMapPin>;
  readonly mapW?: number;
  readonly mapH?: number;
}

interface RawUnwrittenTrainersDataset {
  readonly frames: Readonly<Record<string, AtlasFrame & { asset: string }>>;
  readonly roomAssets?: Readonly<Record<string, string>>;
  readonly trainerBase: number;
  readonly guestBase: number;
  readonly areas: Readonly<Record<string, ReadonlyArray<UnwrittenWorldTrainer>>>;
  readonly areaPins?: Readonly<Record<string, UnwrittenAreaMapPins>>;
  readonly landmarks: Readonly<Record<string, UnwrittenLandmarkWorldData>>;
}

const trainersDataset = rawTrainers as RawUnwrittenTrainersDataset;

export function getUnwrittenAreaTrainers(areaName: string): ReadonlyArray<UnwrittenWorldTrainer> {
  return trainersDataset.areas[areaName] ?? [];
}

export function getUnwrittenAreaPins(areaName: string): UnwrittenAreaMapPins | undefined {
  return trainersDataset.areaPins?.[areaName];
}

export function getUnwrittenLandmarkWorld(landmarkId: string): UnwrittenLandmarkWorldData | undefined {
  return trainersDataset.landmarks[landmarkId];
}

export const UNWRITTEN_WORLD_TRAINERS = trainersDataset;

interface UnwrittenRouteTrainer {
  readonly tid: number;
  readonly className: string;
  readonly name: string;
  readonly mons: number;
  readonly minLv: number;
  readonly maxLv: number;
  readonly isDouble: boolean;
  readonly isHealer: boolean;
}

export interface UnwrittenEncounterEntry {
  readonly species: string;
  readonly rate: number;
  readonly minLv: number;
  readonly maxLv: number;
}

export interface UnwrittenBw1Route {
  readonly name: string;
  readonly split: number;
  readonly tableCount: number;
  readonly mapZid: string | null;
  readonly trainerCount: number;
  readonly healers: ReadonlyArray<UnwrittenRouteTrainer>;
  readonly notableTrainers: ReadonlyArray<UnwrittenRouteTrainer>;
  readonly items: ReadonlyArray<UnwrittenPickupItem>;
  readonly hidden: ReadonlyArray<UnwrittenHiddenItem>;
  readonly methods: Readonly<Record<string, ReadonlyArray<UnwrittenEncounterEntry>>>;
}

type TrainingProfiles = Readonly<Record<Difficulty, readonly number[]>>;
export interface UnwrittenBossMon {
  readonly training: TrainingProfiles;
  readonly species: string;
  readonly level: number;
  readonly item: string;
  readonly itemKey: string;
  readonly ability?: string;
  readonly moves: ReadonlyArray<string>;
}

export interface UnwrittenBossRoster {
  readonly challengeAddition?: UnwrittenBossMon;
  /** Slot the Challenge teammate takes on a full team. */
  readonly challengeReplaces?: number;
  readonly aceSlot?: number;
  readonly tid?: number;
  readonly trainerName: string;
  readonly mons: ReadonlyArray<UnwrittenBossMon>;
}

export interface UnwrittenGymBoss {
  readonly id: string;
  readonly name: string;
  readonly split: number;
  readonly cap: number;
  readonly bw1Lesson: string;
  readonly bw2Contrast: string;
  readonly megaAce: string | null;
  readonly megaStone: string | null;
  readonly rosters: ReadonlyArray<UnwrittenBossRoster>;
}

export interface UnwrittenExtraBoss {
  readonly id: string;
  readonly name: string;
  readonly split: number;
  readonly cap: number;
  readonly note: string;
  readonly rosters: ReadonlyArray<UnwrittenBossRoster>;
}

export interface UnwrittenStaticItem {
  readonly species: string;
  readonly primaryEra: string;
  readonly stage: string;
  readonly location: string;
  readonly level: number;
  readonly minBadges: number;
  readonly requiresBw1Clear: boolean;
  readonly note: string;
}

interface UnwrittenSuccessionRoute {
  readonly location: string;
  readonly anchors: ReadonlyArray<string>;
  readonly migratedOut: ReadonlyArray<string>;
  readonly newcomers: ReadonlyArray<string>;
  readonly note: string;
  readonly hasOverlay: boolean;
}

export interface UnwrittenBw2Route {
  readonly name: string;
  readonly encId: number;
  readonly methods: Readonly<Record<string, readonly UnwrittenEncounterEntry[]>>;
}

interface UnwrittenJohtoRoute {
  readonly name: string;
  readonly encId: number;
  readonly methods: Readonly<Record<string, ReadonlyArray<UnwrittenEncounterEntry>>>;
  readonly split: number;
  readonly postgame?: boolean;
}

interface UnwrittenJohtoBoss {
  readonly training: Readonly<Record<string, TrainingProfiles>>;
  readonly tid: number;
  readonly name: string;
  readonly levelDelta: number;
  readonly evTier: string;
}

interface RawUnwrittenDataset {
  readonly summary: {
    readonly bw1Tables: number;
    readonly bw1Areas: number;
    readonly sharedRoutes: number;
    readonly overlayRoutes: number;
    readonly johtoRoutes: number;
    readonly johtoBosses: number;
    readonly bw1BossMilestones: number;
    readonly handcraftedRosters: number;
    readonly tr3dTrainers: number;
    readonly bw1Starters: ReadonlyArray<string>;
    readonly trilogyObtainable: number;
    readonly trilogyTotal: number;
    readonly wildAndEvoObtainable: number;
    readonly legendaryStatics: number;
    readonly bw1Gen6To9Wild: number;
    readonly saveFormat: string;
  };
  readonly speciesMeta: Readonly<Record<string, UnwrittenSpeciesMeta>>;
  readonly moveMeta: Readonly<Record<string, UnwrittenMoveMeta>>;
  readonly megaOrigin: {
    readonly location: string;
    readonly rewards: ReadonlyArray<string>;
    readonly bossStones: ReadonlyArray<{
      readonly boss: string;
      readonly stone: string;
      readonly species: string;
    }>;
  };
  readonly bw1Routes: ReadonlyArray<UnwrittenBw1Route>;
  readonly zoneSeasons: Readonly<Record<number, number[][]>>;
  readonly bw2Routes: ReadonlyArray<UnwrittenBw2Route>;
  readonly johtoRoutes: ReadonlyArray<UnwrittenJohtoRoute>;
  readonly johtoBosses: ReadonlyArray<UnwrittenJohtoBoss>;
  readonly successionRoutes: ReadonlyArray<UnwrittenSuccessionRoute>;
  readonly bosses: ReadonlyArray<UnwrittenGymBoss>;
  readonly extraBosses: ReadonlyArray<UnwrittenExtraBoss>;
  readonly statics: {
    readonly linked: ReadonlyArray<UnwrittenStaticItem>;
    readonly bw1Exclusives: ReadonlyArray<string>;
    readonly bw2Exclusives: ReadonlyArray<string>;
    readonly johtoExclusives: ReadonlyArray<string>;
  };
}

export interface UnwrittenAct1ChapterSpec {
  readonly id: string;
  readonly code: string;
  readonly shortLabel: string;
  readonly numberLabel: string;
  readonly regionKicker: string;
  readonly title: string;
  readonly capLabel: string;
  readonly accent: string;
  readonly badgeBossKey: string;
  /** One line for the objective card. The chapter page shows leadProse. */
  readonly guidance: string;
  readonly leadProse: string;
  readonly objectives: ReadonlyArray<string>;
  readonly highlights: ReadonlyArray<string>;
  readonly routes: ReadonlyArray<UnwrittenBw1Route>;
  readonly extraBosses: ReadonlyArray<UnwrittenExtraBoss>;
  readonly mainBosses: ReadonlyArray<UnwrittenGymBoss>;
  readonly statics: ReadonlyArray<UnwrittenStaticItem>;
  readonly editorial: UnwrittenChapterEditorial;
}

const dataset = rawData as RawUnwrittenDataset;

export const UNWRITTEN_SPECIES_META: Readonly<Record<string, UnwrittenSpeciesMeta>> = dataset.speciesMeta;
export const UNWRITTEN_MOVE_META: Readonly<Record<string, UnwrittenMoveMeta>> = dataset.moveMeta;

const plannerAliases: Readonly<Record<string, string>> = rawData.plannerAliases;
export function displaySpeciesName(name: string) {
  return plannerAliases[name] ?? name;
}

export function getUnwrittenSpeciesMeta(speciesName: string): UnwrittenSpeciesMeta | undefined {
  return UNWRITTEN_SPECIES_META[displaySpeciesName(speciesName)];
}

export function getUnwrittenMoveMeta(moveName: string): UnwrittenMoveMeta | undefined {
  return UNWRITTEN_MOVE_META[moveName];
}

export function getUnwrittenBossEditorial(bossId: string): UnwrittenBossEditorial | undefined {
  return UNWRITTEN_BOSS_EDITORIAL[bossId];
}

export function getUnwrittenExtraBossMeta(bossId: string) {
  return UNWRITTEN_EXTRA_BOSS_META[bossId];
}

export function actOneTrainerSlug(id: string, index: number, name: string) {
  if (id === 'bw1_post_e4_rematch') {
    return cleanUnwrittenDisplayName(name).toLowerCase();
  }
  const main = getUnwrittenBossEditorial(id);
  return main?.variantSlugs?.[index] ?? main?.trainerSlug ?? getUnwrittenExtraBossMeta(id)?.trainerSlug ?? '';
}

export function cleanUnwrittenDisplayName(raw: string): string {
  return raw
    .replaceAll(/\s*\([^)]*\)/g, '')
    .replace(/^BW1\s+/i, '')
    .replace(/^Leader\s+/i, '')
    .replace(/^Elite Four\s+/i, '')
    .replace(/^Champion\s+/i, '')
    .replace(/^Team Plasma Leader\s+/i, '')
    .replace(/^Game Freak\s+/i, '')
    .trim();
}

export function decodeTraining(profile: readonly number[]) {
  const [nature = 0, ...spread] = profile;
  const { plus, minus } = getNatureMultipliers(nature);
  return {
    nat: NATURE_LIST[nature] ?? 'Hardy',
    pi: plus,
    mi: minus,
    iv: spread.slice(0, STAT_LABELS.length),
    ev: spread.slice(STAT_LABELS.length),
  };
}

export function trainerStats(base: readonly number[], level: number, profile: readonly number[]): Array<V2StatEntry> {
  const { pi, mi, iv, ev } = decodeTraining(profile);
  return STAT_LABELS.map((label, index) => ({
    label,
    value: calcRawStat(
      base[index] ?? 0,
      level,
      iv[index] ?? 0,
      ev[index] ?? 0,
      index === 0,
      index === pi ? 1.1 : index === mi ? 0.9 : 1,
    ),
    mod: index === pi ? 'up' : index === mi ? 'dn' : '',
  }));
}

export function act1TrainerId(tid: number) {
  return tid >= trainersDataset.guestBase ? tid : trainersDataset.trainerBase + tid;
}

export function buildUnwrittenRosterMons(roster: UnwrittenBossRoster, diff: Difficulty): ReadonlyArray<V2RosterMon> {
  const mons = [...roster.mons];
  if (diff === 'challenge' && roster.challengeAddition) {
    mons.splice(-1, 0, roster.challengeAddition);
    if (roster.challengeReplaces !== undefined) {
      mons.splice(roster.challengeReplaces, 1);
    }
  }
  const total = mons.length;
  return mons.map((mon, idx) => {
    const keySlot = mon === roster.challengeAddition ? roster.mons.length : roster.mons.indexOf(mon);
    const meta = getUnwrittenSpeciesMeta(mon.species);
    const lv = unwrittenAdjustedLevel(mon.level, diff);
    const types = meta?.t ?? ['Normal'];
    const typeSet = new Set(types.map((tp) => tp.toLowerCase()));
    const stats = meta ? trainerStats(meta.st, lv, mon.training[diff]) : [];
    const moves = mon.moves.map((mvName) => {
      const mMeta = getUnwrittenMoveMeta(mvName);
      const mvType = mMeta?.t ?? 'Normal';
      return {
        id: mMeta?.id ?? '',
        name: mvName,
        type: mvType,
        power: mMeta && mMeta.bp > 0 ? String(mMeta.bp) : '-',
        stab: mMeta?.c !== 'STA' && typeSet.has(mvType.toLowerCase()),
        cat: mMeta?.c ?? '',
        priority: mMeta?.priority ?? 0,
      };
    });
    const abKey = (mon.ability ?? '').toLowerCase().replaceAll(/[^a-z0-9]/g, '');
    return {
      trMonKey: roster.tid === undefined ? '' : `${act1TrainerId(roster.tid)}:${keySlot}`,
      slotIdx: idx,
      personalIndex: meta?.i ?? 0,
      nationalDex: meta?.d ?? 0,
      monKey: meta?.s ?? '',
      name: mon.species,
      lv,
      lvBase: mon.level,
      // Act I levels are already adjusted. The global trainer index belongs to BW2.
      lvTid: '',
      lvDelta: 0,
      types,
      ability: mon.ability ?? '',
      abilityKey: abKey,
      item: mon.item !== 'None' ? mon.item : '',
      itemKey: mon.item !== 'None' ? mon.itemKey : '',
      stats,
      moves,
      isLead: idx === 0,
      isAce: idx === (roster.aceSlot ?? total - 1),
    };
  });
}

const ROUTE_BY_NAME = new Map<string, UnwrittenBw1Route>(dataset.bw1Routes.map((r) => [r.name, r]));
const BOSS_BY_ID = new Map<string, UnwrittenGymBoss>(dataset.bosses.map((b) => [b.id, b]));
const EXTRA_BY_ID = new Map<string, UnwrittenExtraBoss>((dataset.extraBosses ?? []).map((b) => [b.id, b]));

function pickRoutes(names: ReadonlyArray<string>): ReadonlyArray<UnwrittenBw1Route> {
  return names.flatMap((nm) => {
    const item = ROUTE_BY_NAME.get(nm);
    return item ? [item] : [];
  });
}

function pickBosses(ids: ReadonlyArray<string>): ReadonlyArray<UnwrittenGymBoss> {
  return ids.flatMap((id) => {
    const item = BOSS_BY_ID.get(id);
    return item ? [item] : [];
  });
}

function pickExtras(ids: ReadonlyArray<string>): ReadonlyArray<UnwrittenExtraBoss> {
  return ids.flatMap((id) => {
    const item = EXTRA_BY_ID.get(id);
    return item ? [item] : [];
  });
}

function pickStatics(predicate: (st: UnwrittenStaticItem) => boolean): ReadonlyArray<UnwrittenStaticItem> {
  return dataset.statics.linked.filter(predicate);
}

function requireChapterEditorial(chId: string): UnwrittenChapterEditorial {
  const ed = UNWRITTEN_CHAPTER_EDITORIAL[chId];
  if (!ed) {
    throw new Error(`Missing Unwritten editorial metadata for ${chId}`);
  }
  return ed;
}

const DRAGONSPIRAL = ['Dragonspiral Tower Exterior (BW1)', 'Dragonspiral Tower Interior (BW1)'] as const;

const CH8_ROUTE_NAMES = [
  'Route 9 (BW1 Shopping Mall Highway)',
  'Route 10 (BW1 Exclusive Badge Gate Road)',
  'BW1 Victory Road Lower Caverns',
  'BW1 Victory Road Mid Terraces',
  'BW1 Victory Road Upper Cliffs',
  'BW1 Victory Road Summit',
] as const;

const CH9_ROUTE_NAMES = dataset.bw1Routes.flatMap((r) =>
  r.split === 8 && ![...DRAGONSPIRAL, ...CH8_ROUTE_NAMES].some((name) => name === r.name) ? [r.name] : [],
);

export const UNWRITTEN_HILBERT_CHAPTERS: ReadonlyArray<UnwrittenAct1ChapterSpec> = [
  {
    id: 'v3-ch-1',
    code: 'I-1',
    shortLabel: 'B1',
    numberLabel: 'ACT I · CH. 01',
    regionKicker: 'SOUTHEAST UNOVA · PROLOGUE',
    title: chapterNames['v3-ch-1'],
    capLabel: 'Cap Lv 15',
    accent: '#10b981',
    badgeBossKey: 'bw1_gym1_striaton',
    guidance: 'Choose your first partner, battle N in Accumula Town, and earn your first Badge in Striaton City.',
    leadProse:
      'Two years before Aspertia City, you join Hilbert in Nuvema Town. Open Professor Juniper’s gift box with Cheren and Bianca, battle through your wrecked bedroom, and travel north past Route 1 into Accumula Town where Ghetsis makes Team Plasma’s first speech and N tests your partner. Claim your elemental monkey counter in the Dreamyard before challenging Cilan, Chili, or Cress in Striaton Gym.',
    objectives: [
      'Choose Snivy, Tepig, or Oshawott in Nuvema Town and clear both opening bedroom rival battles.',
      'Defeat N (Lv 7 Purrloin) in Accumula Town plaza after Ghetsis’s Team Plasma speech.',
      'Scout Routes 1 and 2 for early coverage and claim the free Lv 10 elemental monkey gift.',
      'Defeat Chili, Cilan, or Cress (Cap Lv 15) in Striaton Gym for the Trio Badge, TM83 Work Up, and HM01 Cut.',
    ],
    highlights: [
      'Look for new partners on the roads out of Nuvema Town (Taillow, Buneary, Maschiff, Diglett, Gossifleur, Hatenna) plus wild starters across the region.',
      'Each Striaton brother holds a type-resist Berry on his Lv 15 ace (Passho, Occa, or Rindo), so switch out after Yawn and save your Dreamyard gift for the ace.',
      'Clear Dreamyard’s Cut tree immediately after Badge 1 to rescue Munna from Team Plasma and unlock the C-Gear.',
    ],
    routes: pickRoutes(['Route 1 (BW1)', 'Route 2 (BW1)', 'Striaton City (Waters)', 'Dreamyard (BW1)']),
    extraBosses: pickExtras([
      'bw1_bianca_nuvema',
      'bw1_cheren_nuvema',
      'bw1_n_accumula',
      'bw1_bianca_r2',
      'bw1_cheren_school',
    ]),
    mainBosses: pickBosses(['bw1_gym1_striaton']),
    statics: pickStatics((s) => s.species === 'Musharna'),
    editorial: requireChapterEditorial('v3-ch-1'),
  },
  {
    id: 'v3-ch-2',
    code: 'I-2',
    shortLabel: 'B2',
    numberLabel: 'ACT I · CH. 02',
    regionKicker: 'WELLSPRING & NACRENE',
    title: chapterNames['v3-ch-2'],
    capLabel: 'Cap Lv 21',
    accent: '#8b5cf6',
    badgeBossKey: 'bw1_gym2_lenora',
    guidance: 'Clear Wellspring Cave with Cheren, battle N in Nacrene City, and earn the Basic Badge.',
    leadProse:
      'Follow Route 3 past the Day Care to drive Team Plasma out of Wellspring Cave alongside Cheren, then detour into Pinwheel Forest Outer for Fighting and Steel recruits before stepping into Nacrene City. N ambushes you outside the Museum with a three-Pokemon team, and Lenora’s basement library hides a tough trio of opponents. Prepare for Intimidate Herdier, Sitrus Berry Audino, and Chople Berry Watchog.',
    objectives: [
      'Team up with Cheren to stop Team Plasma’s theft inside Wellspring Cave 1F.',
      'Recruit Fighting, Rock, or Steel checks in Wellspring Cave and Pinwheel Forest Outer (Mankey, Aron, Onix).',
      'Defeat N (Lv 15-16) in front of Nacrene Museum before entering the library.',
      'Solve the bookshelf puzzle, defeat Leader Lenora (Cap Lv 21) for the Basic Badge and TM67 Retaliate, then pursue Team Plasma for the Dragon Skull.',
    ],
    highlights: [
      'Lenora’s Chople Berry Watchog punishes reckless KOs with doubled Retaliate; pivot into Onix or Aron on the revenge turn.',
      'Pick up TM94 Rock Smash from the girl in Pinwheel Forest Outer and rest at Route 3’s preschool between training sweeps.',
    ],
    routes: pickRoutes([
      'Route 3 (BW1)',
      'Wellspring Cave 1F (BW1)',
      'Wellspring Cave B1F (BW1)',
      'Pinwheel Forest Outer (BW1)',
    ]),
    extraBosses: pickExtras(['bw1_cheren_r3', 'bw1_n_nacrene']),
    mainBosses: pickBosses(['bw1_gym2_lenora']),
    statics: [],
    editorial: requireChapterEditorial('v3-ch-2'),
  },
  {
    id: 'v3-ch-3',
    code: 'I-3',
    shortLabel: 'B3',
    numberLabel: 'ACT I · CH. 03',
    regionKicker: 'SKYARROW & CASTELIA',
    title: chapterNames['v3-ch-3'],
    capLabel: 'Cap Lv 25',
    accent: '#16a34a',
    badgeBossKey: 'bw1_gym3_burgh',
    guidance: 'Recover the Dragon Skull, cross Skyarrow Bridge, and earn the Insect Badge.',
    leadProse:
      'Track Team Plasma through Pinwheel Forest Inner to recover the Dragon Skull, then cross Skyarrow Bridge into Unova’s metropolis. Rescue Bianca’s Munna on Castelia Street, face Burgh’s Mega Beedrill inside the honey-wall Gym to earn Beedrillite, and sail from Castelia Liberty Pier right after Badge 3 to encounter Lv 25 Victini before clearing Bianca and Cheren on Route 4.',
    objectives: [
      'Recover the Dragon Skull in Pinwheel Forest Inner (earning a Moon Stone) and cross Skyarrow Bridge.',
      'Pick up Castelia’s Exp. Share (Battle Company 55F) and Eviolite, then rescue Bianca’s Munna with Burgh and Iris.',
      'Defeat Leader Burgh (Cap Lv 25, Mega Beedrill) to earn the Insect Badge, TM76 Struggle Bug, and Beedrillite.',
      'Claim the Liberty Pass at Castelia Liberty Pier for Lv 25 Victini, then defeat Bianca and Cheren on Route 4.',
    ],
    highlights: [
      'Burgh sends out Lv 26 Mega Beedrill and gives you Beedrillite when you beat him.',
      'After beating Burgh, pick up the Liberty Pass at Liberty Pier. You can catch Victini only once.',
    ],
    routes: pickRoutes(['Pinwheel Forest Inner (BW1)', 'Route 4 (BW1 Construction Site)']),
    extraBosses: pickExtras(['bw1_bianca_r4', 'bw1_cheren_r4']),
    mainBosses: pickBosses(['bw1_gym3_burgh']),
    statics: pickStatics((s) => s.species === 'Victini'),
    editorial: requireChapterEditorial('v3-ch-3'),
  },
  {
    id: 'v3-ch-4',
    code: 'I-4',
    shortLabel: 'B4',
    numberLabel: 'ACT I · CH. 04',
    regionKicker: 'DESERT RESORT & NIMBASA',
    title: chapterNames['v3-ch-4'],
    capLabel: 'Cap Lv 30',
    accent: '#eab308',
    badgeBossKey: 'bw1_gym4_elesa',
    guidance: 'Collect the Key Stone in the Desert Resort, battle N in Nimbasa City, and earn the Bolt Badge.',
    leadProse:
      'Lenora and Professor Juniper have made a discovery near Relic Castle. Meet them in the Desert Resort for the Ancient Key Stone and Beedrillite, then pick a Cover or Plume Fossil. In Nimbasa, ride the Ferris wheel with N before you face Elesa and her Mega Manectric, then detour east through Route 16 and Lostlorn Forest for TM95 Snarl and fresh recruits.',
    objectives: [
      'Bring three badges to the Desert Resort to collect the Ancient Key Stone and Beedrillite for Mega Evolution.',
      'Grab TM39 Rock Tomb in Desert Resort and choose a Cover or Plume Fossil inside Relic Castle Entrance.',
      'Save the Day Care Man for the Bicycle, grab HM04 Strength, and defeat N (Lv 24-25) at the Nimbasa Ferris Wheel.',
      'Defeat Leader Elesa (Cap Lv 30, Mega Manectric) for the Bolt Badge, TM72 Volt Switch, and Manectite, then scout Route 16 and Lostlorn Forest.',
    ],
    highlights: [
      'Your Mega Stones stay safely stored while Rosa travels through Unova, returning once the timelines converge.',
      'Baltoy can hit Emolga with AncientPower. Avoid setting up into Encore.',
    ],
    routes: pickRoutes([
      'Desert Resort Outer (BW1)',
      'Desert Resort Inner (BW1)',
      'Relic Castle Entrance (1F-B1F)',
      'Relic Castle Upper Gallery',
      'Route 16 (BW1 Nimbasa East)',
      'Lostlorn Forest (BW1)',
    ]),
    extraBosses: pickExtras(['bw1_n_nimbasa']),
    mainBosses: pickBosses(['bw1_gym4_elesa']),
    statics: [],
    editorial: requireChapterEditorial('v3-ch-4'),
  },
  {
    id: 'v3-ch-5',
    code: 'I-5',
    shortLabel: 'B5',
    numberLabel: 'ACT I · CH. 05',
    regionKicker: 'DRIFTVEIL & COLD STORAGE',
    title: chapterNames['v3-ch-5'],
    capLabel: 'Cap Lv 35',
    accent: '#b45309',
    badgeBossKey: 'bw1_gym5_clay',
    guidance: 'Defeat Cheren on Route 5, find Team Plasma in Driftveil City, and earn the Quake Badge.',
    leadProse:
      'Beat Cheren on Route 5 so Elesa lowers Driftveil Drawbridge, then investigate the Cold Storage warehouses south of Driftveil. Flush Zinzolin out of the freezer, grab TM55 Scald outside, conquer Clay’s Excadrill and Mega Camerupt (Cameruptite), and meet Bianca at the Route 6 gate for HM02 Fly.',
    objectives: [
      'Defeat Cheren on Route 5 and cross Driftveil Drawbridge into Driftveil City.',
      'Explore Cold Storage, grab TM55 Scald, and clear Zinzolin’s freezer hideout.',
      'Defeat Leader Clay (Cap Lv 35, Mega Camerupt) for the Quake Badge and Cameruptite.',
      'Defeat Bianca at the Route 6 Gate for HM02 Fly and scout the Deerling Research Lab before Chargestone Cave.',
    ],
    highlights: [
      'Clay later builds the Pokémon World Tournament on the site of Cold Storage. Explore the freezer while you can.',
      'Clay pairs Soft Sand Excadrill with 4x-Water-weak Mega Camerupt; Palpitoad and Cold Storage Squirtle tear his mine apart.',
    ],
    routes: pickRoutes([
      'Route 5 (BW1 Nimbasa West)',
      'Driftveil Drawbridge (BW1)',
      'Cold Storage (BW1 Exclusive)',
      'Driftveil City (Harbor Waters)',
      'Route 6 (BW1 Seasonal Corridor)',
    ]),
    extraBosses: pickExtras(['bw1_cheren_r5', 'bw1_bianca_driftveil']),
    mainBosses: pickBosses(['bw1_gym5_clay']),
    statics: [],
    editorial: requireChapterEditorial('v3-ch-5'),
  },
  {
    id: 'v3-ch-6',
    code: 'I-6',
    shortLabel: 'B6',
    numberLabel: 'ACT I · CH. 06',
    regionKicker: 'CHARGESTONE & MISTRALTON',
    title: chapterNames['v3-ch-6'],
    capLabel: 'Cap Lv 40',
    accent: '#0284c7',
    badgeBossKey: 'bw1_gym6_skyla',
    guidance: 'Cross Chargestone Cave, ring the bell in Celestial Tower, and earn the Jet Badge.',
    leadProse:
      'Collect the Lucky Egg from Professor Juniper at Chargestone Cave’s entrance, push magnetic stones past Team Plasma and N (B2F), and emerge into Mistralton City. Scale Celestial Tower on Route 7 to ring the bell for Skyla, then weather Mega Aerodactyl inside Mistralton’s cannon Gym to earn the Jet Badge, TM62 Acrobatics, and Aerodactylite.',
    objectives: [
      'Traverse Chargestone Cave 1F-B2F, grab Juniper’s Lucky Egg, and defeat N (Lv 30-31) before the Mistralton exit.',
      'Climb Celestial Tower on Route 7 (grabbing TM61 Will-O-Wisp and TM65 Shadow Claw) and ring the rooftop bell for Skyla.',
      'Defeat Leader Skyla (Cap Lv 40, Mega Aerodactyl) in the Cannon Gym for the Jet Badge, TM62 Acrobatics, and Aerodactylite.',
      'Visit Mistralton’s Move Reminder and collect TM40 Aerial Ace and TM58 Sky Drop before heading north to Twist Mountain.',
    ],
    highlights: [
      'Catch Nosepass and Klang in Chargestone Cave for Skyla. Save Power Gem for Archeops.',
      'Use Mistralton’s Move Reminder to pick up key level-up coverage before Twist Mountain.',
    ],
    routes: pickRoutes([
      'Chargestone Cave 1F (BW1)',
      'Chargestone Cave B1F (BW1)',
      'Chargestone Cave B2F (BW1)',
      'Route 7 (BW1 Highland)',
      'Celestial Tower 2F-3F (BW1)',
      'Celestial Tower 4F-5F (BW1)',
    ]),
    extraBosses: pickExtras(['bw1_n_chargestone']),
    mainBosses: pickBosses(['bw1_gym6_skyla']),
    statics: [],
    editorial: requireChapterEditorial('v3-ch-6'),
  },
  {
    id: 'v3-ch-7',
    code: 'I-7',
    shortLabel: 'B7',
    numberLabel: 'ACT I · CH. 07',
    regionKicker: 'TWIST MOUNTAIN & ICIRRUS',
    title: chapterNames['v3-ch-7'],
    capLabel: 'Cap Lv 44',
    accent: '#06b6d4',
    badgeBossKey: 'bw1_gym7_brycen',
    guidance: 'Cross Twist Mountain, defeat Brycen in Icirrus City, and climb Dragonspiral Tower.',
    leadProse:
      'Meet Cheren at Twist Mountain’s archway (earning HM03 Surf from Alder right after, which also opens Mistralton Cave for Cobalion), wind through the mine shafts into Icirrus City, and slide across Brycen’s snowy Mega Froslass Gym. Climb Dragonspiral Tower as N awakens the Legendary Dragon, race back to Relic Castle for the counterpart stone, and explore Moor of Icirrus on the road toward Route 8.',
    objectives: [
      'Defeat Cheren (Lv 36-38) at Twist Mountain’s gate, claim HM03 Surf from Alder, and cross into Icirrus City.',
      'Defeat Leader Brycen (Cap Lv 44, Mega Froslass) in Icirrus Gym for the Freeze Badge, TM79 Frost Breath, and Froslassite.',
      'Surf to Mistralton Cave for Cobalion (Lv 42) and scout Moor of Icirrus (Keldeo appears here later once Cobalion, Virizion, and Terrakion are all caught).',
      'Ascend Dragonspiral Tower for N’s dragon awakening, then dive into Relic Castle and Nacrene Museum for the Light/Dark Stone.',
    ],
    highlights: [
      'Brycen closes the Gym when he leaves for Pokéstar Studios.',
      'Mawile can use Iron Defense to wait out Destiny Bond before finishing Froslass with Iron Head.',
    ],
    routes: pickRoutes([
      'Mistralton Cave (BW1 Cobalion Den)',
      'Twist Mountain Lower Mines (BW1)',
      'Twist Mountain Upper (BW1)',
      'Icirrus City (BW1 Wetlands)',
      ...DRAGONSPIRAL,
      'Relic Castle Mid Halls (A)',
      'Relic Castle Mid Halls (B)',
      'Moor of Icirrus (BW1)',
      'Route 8 (BW1 Marshland)',
    ]),
    extraBosses: pickExtras(['bw1_cheren_twist', 'bw1_bianca_r8']),
    mainBosses: pickBosses(['bw1_gym7_brycen']),
    statics: pickStatics((s) => s.species === 'Cobalion'),
    editorial: requireChapterEditorial('v3-ch-7'),
  },
  {
    id: 'v3-ch-8',
    code: 'I-8',
    shortLabel: 'B8',
    numberLabel: 'ACT I · CH. 08',
    regionKicker: 'OPELUCID, VICTORY ROAD & N’S CASTLE',
    title: chapterNames['v3-ch-8'],
    capLabel: 'Cap Lv 48 / 55 / 58',
    accent: '#6366f1',
    badgeBossKey: 'bw1_climax_ghetsis',
    guidance: 'Earn the Legend Badge, defeat the Elite Four, and stop Ghetsis at N’s Castle.',
    leadProse:
      'Defeat Bianca on Route 8 and cross Tubeline Bridge past Shopping Mall Nine into Opelucid City. Topple Drayden (Truth route) or Iris (Ideals route) and Mega Ampharos (Ampharosite), march down Route 10 (home to Cheren’s final main-story duel), climb Victory Road, sweep the Elite Four at Cap 55, awaken Reshiram or Zekrom inside N’s Castle, and defeat King N and Ghetsis (Kingambit, Ursaluna, and Mega Tyranitar, Tyranitarite) at Cap 58.',
    objectives: [
      'Defeat Bianca on Route 8 and clear Opelucid Gym (Drayden on Truth / Iris on Ideals, Cap Lv 48, Mega Ampharos) for the Legend Badge, Ampharosite, and Juniper’s Master Ball.',
      'Pass through the Badge Gates on Route 10 and defeat Cheren (Lv 45 to 47).',
      'Climb Victory Road (grabbing TM02 Dragon Claw, TM93 Wild Charge, and optional Lv 48 Terrakion in Trial Chamber). Once Cobalion, Virizion, and Terrakion are all caught, return to Moor of Icirrus for Lv 46 Keldeo.',
      'Clear the Elite Four at Cap Lv 55 (Golurkite, Sharpedonite, Galladite, Audinite) to unlock Cap 58.',
      'Awaken your route’s Legendary Dragon (Lv 50) in N’s Castle, defeat King N, and defeat Ghetsis (Lv 59 Mega Tyranitar, Tyranitarite) to store Hilbert’s team safely for later and continue two years later.',
    ],
    highlights: [
      'After Ghetsis falls, the game saves and stores Hilbert’s team for later, then the credits roll. Choose Continue at the title screen to join Rosa two years later.',
      'Your Truth or Ideals choice in Accumula Town determines whether Reshiram or Zekrom joins you at N’s Castle, and the counterpart dragon awaits in Rosa’s postgame at Dragonspiral Tower.',
    ],
    routes: pickRoutes(CH8_ROUTE_NAMES),
    extraBosses: pickExtras(['bw1_cheren_r10']),
    mainBosses: pickBosses([
      'bw1_gym8_drayden',
      'bw1_e4_shauntal',
      'bw1_e4_grimsley',
      'bw1_e4_marshal',
      'bw1_e4_caitlin',
      'bw1_climax_n',
      'bw1_climax_ghetsis',
    ]),
    statics: pickStatics(
      (s) =>
        s.species === 'Terrakion' || s.species === 'Virizion' || s.species === 'Keldeo' || s.species === 'Reshiram',
    ),
    editorial: requireChapterEditorial('v3-ch-8'),
  },
  {
    id: 'v3-ch-9',
    code: 'PG',
    shortLabel: 'Past',
    numberLabel: 'POSTGAME',
    regionKicker: 'EASTERN UNOVA, TWO YEARS EARLIER',
    title: chapterNames['v3-ch-9'],
    capLabel: 'Cap Lv 75',
    accent: '#a855f7',
    badgeBossKey: 'bw1_post_alder',
    guidance: 'Continue as Hilbert after the finale, explore eastern Unova, and challenge Champion Alder.',
    leadProse:
      'Continue in Nuvema Town with Hilbert’s collection if you repeated your first answer to N. If you pressed B at all three prompts, you start with only Lv 5 Celebi and can switch Trainers and eras. Return home to receive the Super Rod from Looker, open the eastern gate of Opelucid City through Routes 11 to 15, and challenge Cynthia, Cheren, Bianca, Morimoto, and Champion Alder at Cap 75.',
    objectives: [
      'Reenter Hilbert’s house to claim the Super Rod from Looker.',
      'Leave Opelucid City by the east gate and follow Routes 11 to 15 to Marvelous Bridge.',
      'Explore Challenger’s Cave, Giant Chasm and P2 Laboratory, and find the six sages for their TMs.',
      'Battle Cynthia in Undella Town, Cheren on Victory Road and Morimoto in Castelia City.',
      'Beat the Elite Four rematches and challenge Champion Alder (Cap 75), then visit Bianca in Juniper’s Lab.',
    ],
    highlights: [
      'Wild Pokémon across eastern Unova range from Lv 45 to 66, while Cynthia, Morimoto, the Elite Four rematches, and Champion Alder scale to Cap Lv 75.',
      'Use Celebi Time Travel anytime to jump freely between Hilbert’s eastern Unova (Cap 75), Rosa’s Unova League (Champion Iris Cap 67), and Johto’s Indigo Plateau (Cap 86) and Mt. Silver (Red Cap 95).',
      'The postgame legendary shrines of eastern Unova appear in Rosa’s era rather than here.',
    ],
    routes: pickRoutes(CH9_ROUTE_NAMES),
    extraBosses: pickExtras([
      'bw1_post_bianca',
      'bw1_post_cheren',
      'bw1_post_morimoto',
      'bw1_post_cynthia',
      'bw1_post_e4_rematch',
      'bw1_post_alder',
    ]),
    mainBosses: [],
    statics: [],
    editorial: requireChapterEditorial('v3-ch-9'),
  },
];

// The last chapter opens only after the reunion. Its index still decides what the Super Rod unlocks.
export const UNWRITTEN_ACT1_CHAPTERS = UNWRITTEN_HILBERT_CHAPTERS.slice(0, -1);
export function hilbertStage(chapter: number) {
  return chapter < UNWRITTEN_ACT1_CHAPTERS.length ? 'Act 1' : 'Postgame';
}

export const UNWRITTEN_SUCCESSION_ROUTES: ReadonlyArray<UnwrittenSuccessionRoute> = dataset.successionRoutes;
export const UNWRITTEN_PLANNER_AREAS = rawData.plannerAreas;
export const UNWRITTEN_ZONE_SEASONS = dataset.zoneSeasons;
export const UNWRITTEN_BW2_ROUTES: readonly UnwrittenBw2Route[] = dataset.bw2Routes;
export const UNWRITTEN_JOHTO_ROUTES: ReadonlyArray<UnwrittenJohtoRoute> = dataset.johtoRoutes;
export const UNWRITTEN_JOHTO_BOSSES: ReadonlyArray<UnwrittenJohtoBoss> = dataset.johtoBosses;
const reunionBosses = new Map(UNWRITTEN_JOHTO_BOSSES.map((boss) => [boss.tid, boss]));
export function reunionTraining(tid: number, species: number, difficulty: Difficulty) {
  const profile = reunionBosses.get(tid)?.training[species]?.[difficulty];
  return profile ? decodeTraining(profile) : undefined;
}
export const UNWRITTEN_STARTER_NAMES: ReadonlySet<string> = new Set(dataset.summary.bw1Starters);
export const UNWRITTEN_SUMMARY = dataset.summary;

export function unwrittenChapterForRoute(routeName: string): string | null {
  for (const ch of UNWRITTEN_HILBERT_CHAPTERS) {
    if (ch.routes.some((r) => r.name === routeName)) {
      return ch.id;
    }
  }
  return null;
}

export function unwrittenChapterForBoss(bossName: string): string | null {
  for (const ch of UNWRITTEN_HILBERT_CHAPTERS) {
    if (ch.mainBosses.some((b) => b.name === bossName) || ch.extraBosses.some((b) => b.name === bossName)) {
      return ch.id;
    }
  }
  return null;
}

const UNWRITTEN_SURF_UNLOCK_CHAPTER_IDX = 6; // Ch. 7: Alder gives HM03 Surf at Twist Mountain Gate
export const UNWRITTEN_ROD_UNLOCK_CHAPTER_IDX = 8; // Ch. 9: Looker gives the Super Rod after the reunion

type UnwrittenUnlockPhase = 'now' | 'surf' | 'rod' | 'postgame';

const SURF_METHODS: ReadonlySet<string> = new Set(['Surf', 'Rippling Surf']);
const ROD_METHODS: ReadonlySet<string> = new Set(['Super Rod', 'Rippling Rod']);
const SURF_ONLY_ITEM_AREAS: ReadonlySet<string> = new Set(['Route 1 (BW1)']);

export function unwrittenMethodUnlockPhase(method: string, chapterIdx: number): UnwrittenUnlockPhase {
  if (SURF_METHODS.has(method) && chapterIdx < UNWRITTEN_SURF_UNLOCK_CHAPTER_IDX) {
    return 'surf';
  }
  if (ROD_METHODS.has(method) && chapterIdx < UNWRITTEN_ROD_UNLOCK_CHAPTER_IDX) {
    return 'rod';
  }
  return 'now';
}

function unwrittenTrainerUnlockPhase(
  trainer: UnwrittenWorldTrainer,
  chapterIdx: number,
  chapterCap: number,
): UnwrittenUnlockPhase {
  if (chapterIdx < UNWRITTEN_ROD_UNLOCK_CHAPTER_IDX && trainer.minLv >= 55 && chapterCap < 55) {
    return 'postgame';
  }
  if (chapterIdx < UNWRITTEN_SURF_UNLOCK_CHAPTER_IDX && trainer.minLv >= 32 && trainer.minLv > chapterCap + 6) {
    return 'surf';
  }
  return 'now';
}

function unwrittenAreaItemsNeedSurf(areaName: string, chapterIdx: number): boolean {
  return chapterIdx < UNWRITTEN_SURF_UNLOCK_CHAPTER_IDX && SURF_ONLY_ITEM_AREAS.has(areaName);
}

export function unwrittenChapterCap(ch: UnwrittenAct1ChapterSpec): number {
  let maxCap = 0;
  for (const b of ch.mainBosses) {
    if (b.cap > maxCap) {
      maxCap = b.cap;
    }
  }
  return maxCap > 0 ? maxCap : 75;
}

export type ReturnPhase = 'surf' | 'rod';
export function atlasPickups(area: Pick<UnwrittenBw1Route, 'items' | 'hidden'>) {
  return [
    ...area.items.map((item, i) => ({
      item,
      code: String(i + 1),
      label: item.label,
      hidden: false,
      npcGift: !!item.npcGift,
    })),
    ...area.hidden.map((item, i) => ({
      item,
      code: 'H' + (i + 1),
      label: item.name,
      hidden: true,
      npcGift: false,
    })),
  ];
}

export function routeVisit(route: UnwrittenBw1Route, chapter: number, cap: number, phase: 'now' | ReturnPhase) {
  const trainerPhase = phase === 'rod' ? 'postgame' : phase;
  const trainers = getUnwrittenAreaTrainers(route.name).filter(
    (tr) => unwrittenTrainerUnlockPhase(tr, chapter, cap) === trainerPhase,
  );
  const methods = Object.entries(route.methods).filter(
    ([name, list]) => list.length && unwrittenMethodUnlockPhase(name, chapter) === phase,
  );
  const needsSurf = unwrittenAreaItemsNeedSurf(route.name, chapter);
  const pickups = atlasPickups(route).filter(({ npcGift }) => phase === (needsSurf && !npcGift ? 'surf' : 'now'));
  const total = methods.length + trainers.length + pickups.length;
  const activity =
    phase === 'now' ? 'First visit' : phase === 'surf' ? 'HM03 Surf' : methods.length ? 'Super Rod' : 'Postgame';
  return { route, phase, trainers, methods, pickups, total, activity };
}

function returnVisits(phase: ReturnPhase) {
  return UNWRITTEN_HILBERT_CHAPTERS.flatMap((ch, chapter) =>
    ch.routes.map((route) => routeVisit(route, chapter, unwrittenChapterCap(ch), phase)),
  ).filter((visit) => visit.total > 0);
}

const returnTrips = { surf: returnVisits('surf'), rod: returnVisits('rod') };
export function buildUnwrittenBacktrackingData(phase: ReturnPhase): ReadonlyArray<ReturnType<typeof routeVisit>> {
  return returnTrips[phase];
}

export function unwrittenChapterForStatic(species: string): string | null {
  for (const ch of UNWRITTEN_HILBERT_CHAPTERS) {
    if (ch.statics.some((s) => s.species === species)) {
      return ch.id;
    }
  }
  return null;
}
