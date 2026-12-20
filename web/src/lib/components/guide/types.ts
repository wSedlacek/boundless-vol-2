export type PokemonType =
  | 'Normal'
  | 'Fire'
  | 'Water'
  | 'Grass'
  | 'Electric'
  | 'Ice'
  | 'Fighting'
  | 'Poison'
  | 'Ground'
  | 'Flying'
  | 'Psychic'
  | 'Bug'
  | 'Rock'
  | 'Ghost'
  | 'Dragon'
  | 'Dark'
  | 'Steel'
  | 'Fairy';

export type MoveCategory = 'Physical' | 'Special' | 'Status';

export type DifficultyMode = 'easy' | 'normal' | 'challenge';

export type SemanticTone = 'default' | 'primary' | 'success' | 'warning' | 'info' | 'legendary' | 'destructive';

export interface MonMove {
  readonly name: string;
  readonly type: PokemonType;
  readonly category: MoveCategory;
  readonly power?: number | null | undefined;
  readonly accuracy?: number | null | undefined;
  readonly pp?: number | undefined;
  readonly stab?: boolean | undefined;
  readonly note?: string | undefined;
}

export interface MonStats {
  readonly hp: number;
  readonly atk: number;
  readonly def: number;
  readonly spa: number;
  readonly spd: number;
  readonly spe: number;
}

export type StatKey = keyof MonStats;

export interface MonChipData {
  readonly id: string;
  readonly dexId?: number | undefined;
  readonly name: string;
  readonly spriteUrl?: string | undefined;
  readonly types: ReadonlyArray<PokemonType>;
  readonly contextLabel?: string | undefined;
  readonly contextTone?: Exclude<SemanticTone, 'primary' | 'destructive'> | undefined;
  readonly subLabel?: string | undefined;
  readonly checked?: boolean | undefined;
  readonly trackable?: boolean | undefined;
  readonly href?: string | undefined;
}

export interface MonCardData {
  readonly id: string;
  readonly dexId?: number | undefined;
  readonly dexNumber?: string | undefined;
  readonly name: string;
  readonly spriteUrl?: string | undefined;
  readonly types: ReadonlyArray<PokemonType>;
  readonly level?: number | string | undefined;
  readonly ability?: string | undefined;
  readonly heldItem?: string | undefined;
  readonly location?: string | undefined;
  readonly roleNote?: string | undefined;
  readonly stats?: MonStats | undefined;
  readonly moves?: ReadonlyArray<string | MonMove> | undefined;
  readonly isLegendary?: boolean | undefined;
  readonly legendaryTitle?: string | undefined;
  readonly checked?: boolean | undefined;
  readonly trackable?: boolean | undefined;
  readonly href?: string | undefined;
}

export interface MonWeaknessEntry {
  readonly type: PokemonType;
  readonly multiplier: 2 | 4;
}

export interface MonTacticalData {
  readonly id: string;
  readonly dexId?: number | undefined;
  readonly name: string;
  readonly spriteUrl?: string | undefined;
  readonly types: ReadonlyArray<PokemonType>;
  readonly level: number | string;
  readonly crest?: 'LEAD' | 'ACE' | 'MEGA' | 'BOSS' | undefined;
  readonly nature?: string | undefined;
  readonly ability?: string | undefined;
  readonly heldItem?: string | undefined;
  readonly stats?: MonStats | undefined;
  readonly moves: ReadonlyArray<MonMove>;
  readonly weaknesses?: ReadonlyArray<MonWeaknessEntry> | undefined;
  readonly speedNote?: string | undefined;
  readonly isAce?: boolean | undefined;
}

export interface BossWeakness {
  readonly type: PokemonType;
  readonly count: number;
  readonly quadCount?: number | undefined;
}

export interface BossScoutData {
  readonly weaknesses: ReadonlyArray<BossWeakness>;
  readonly topSpeed: number;
  readonly topSpeedMon?: string | undefined;
  readonly aceSpeed?: number | undefined;
  readonly aceName?: string | undefined;
  readonly levelCap: number;
  readonly difficulty: DifficultyMode;
  readonly availableDifficulties?: ReadonlyArray<DifficultyMode> | undefined;
  readonly teamSize?: number | undefined;
  readonly battleFormat?: string | undefined;
}

export interface StrategyCallout {
  readonly label: string;
  readonly kind?: 'move' | 'item' | 'ability' | 'mon' | undefined;
}

export interface StrategyPhase {
  readonly id: string;
  readonly stepNumber: string;
  readonly tag: string;
  readonly tone?: Exclude<SemanticTone, 'default' | 'legendary'> | undefined;
  readonly title: string;
  readonly guidance: string;
  readonly callouts?: ReadonlyArray<StrategyCallout> | undefined;
}

export interface CounterPick {
  readonly id: string;
  readonly mon: MonChipData;
  readonly moveTags?: ReadonlyArray<string> | undefined;
  readonly locationTag?: string | undefined;
  readonly role?: string | undefined;
}

export interface StrategyPlaybookData {
  readonly prepLevelTarget?: string | undefined;
  readonly prepItems?: ReadonlyArray<string> | undefined;
  readonly phases: ReadonlyArray<StrategyPhase>;
  readonly counters?: ReadonlyArray<CounterPick> | undefined;
  readonly arenaMechanicTitle?: string | undefined;
  readonly arenaMechanicBody?: string | undefined;
  readonly dossierTitle?: string | undefined;
  readonly dossierNarrative?: string | undefined;
}

export interface GymSpreadData {
  readonly id: string;
  readonly chapterLabel: string;
  readonly regionLabel?: string | undefined;
  readonly trainerName: string;
  readonly trainerTitle?: string | undefined;
  readonly epithet?: string | undefined;
  readonly location?: string | undefined;
  readonly quote?: string | undefined;
  readonly badgeName?: string | undefined;
  readonly badgeArtUrl?: string | undefined;
  readonly trainerArtUrl?: string | undefined;
  readonly aceArtUrl?: string | undefined;
  readonly aceName?: string | undefined;
  readonly specialtyTypes?: ReadonlyArray<PokemonType> | undefined;
  readonly levelCap: number;
  readonly rewardLabel?: string | undefined;
  readonly cleared?: boolean | undefined;
  readonly scout: BossScoutData;
  readonly team: ReadonlyArray<MonTacticalData>;
  readonly playbook: StrategyPlaybookData;
  readonly copySummary?: string | undefined;
}

export interface RouteEncounterPool {
  readonly id: string;
  readonly season?: string | undefined;
  readonly method: string;
  readonly methodTone?: Exclude<SemanticTone, 'primary' | 'destructive'> | undefined;
  readonly rateNote?: string | undefined;
  readonly mons: ReadonlyArray<MonChipData>;
}

export interface RouteGateLink {
  readonly id: string;
  readonly label: string;
  readonly destination: string;
  readonly href: string;
  readonly gateLabel?: string | undefined;
  readonly gateHref?: string | undefined;
  readonly direction?: string | undefined;
}

export interface RouteTrainerPreview {
  readonly id: string;
  readonly trainerName: string;
  readonly trainerClass?: string | undefined;
  readonly format?: string | undefined;
  readonly isTough?: boolean | undefined;
  readonly warningNote?: string | undefined;
  readonly checked?: boolean | undefined;
  readonly mons: ReadonlyArray<MonCardData>;
}

export interface StoryBeatData {
  readonly id: string;
  readonly kicker: string;
  readonly title: string;
  readonly leadCopy: string;
  readonly bodyCopy?: string | undefined;
  readonly artUrl?: string | undefined;
  readonly artAlt?: string | undefined;
  readonly variant?: 'chapter' | 'milestone' | 'legendary' | undefined;
  readonly badgeLabel?: string | undefined;
  readonly rewardLabel?: string | undefined;
  readonly mapJumpLabel?: string | undefined;
  readonly mapJumpHref?: string | undefined;
  readonly checked?: boolean | undefined;
  readonly trackable?: boolean | undefined;
}

export interface RouteSpreadData {
  readonly id: string;
  readonly zoneFolio: string;
  readonly chapterLabel: string;
  readonly title: string;
  readonly subtitle?: string | undefined;
  readonly itemCount?: number | undefined;
  readonly trainerCount?: number | undefined;
  readonly grottoCount?: number | undefined;
  readonly cleared?: boolean | undefined;
  readonly mapCaption?: string | undefined;
  readonly mapImageUrl?: string | undefined;
  readonly mapAlt?: string | undefined;
  readonly gates?: ReadonlyArray<RouteGateLink> | undefined;
  readonly encounterPools?: ReadonlyArray<RouteEncounterPool> | undefined;
  readonly trainers?: ReadonlyArray<RouteTrainerPreview> | undefined;
  readonly storyBeats?: ReadonlyArray<StoryBeatData> | undefined;
  readonly progressValue?: number | undefined;
  readonly progressMax?: number | undefined;
}

export const STAT_COLUMNS: ReadonlyArray<{ readonly key: StatKey; readonly label: string }> = [
  { key: 'hp', label: 'HP' },
  { key: 'atk', label: 'Atk' },
  { key: 'def', label: 'Def' },
  { key: 'spa', label: 'SpA' },
  { key: 'spd', label: 'SpD' },
  { key: 'spe', label: 'Spe' },
];

export function typeSlug(type: PokemonType): string {
  return type.toLowerCase();
}

export function categoryIndex(category: MoveCategory): 0 | 1 | 2 {
  if (category === 'Physical') {
    return 1;
  }
  if (category === 'Special') {
    return 2;
  }
  return 0;
}

export function getTopStatKey(stats: MonStats): StatKey {
  let bestKey: StatKey = 'hp';
  let bestVal = stats.hp;
  for (const col of STAT_COLUMNS) {
    const val = stats[col.key];
    if (val > bestVal) {
      bestVal = val;
      bestKey = col.key;
    }
  }
  return bestKey;
}

export function getBaseStatTotal(stats: MonStats): number {
  return stats.hp + stats.atk + stats.def + stats.spa + stats.spd + stats.spe;
}
