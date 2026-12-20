export { default as BossScoutingBar } from './BossScoutingBar.svelte';
export { default as GymSpread } from './GymSpread.svelte';
export { default as MonCardCompact } from './MonCardCompact.svelte';
export { default as MonCardTactical } from './MonCardTactical.svelte';
export { default as MonChip } from './MonChip.svelte';
export { default as RivalSpread } from './RivalSpread.svelte';

export type StarterChoice = 'snivy' | 'tepig' | 'oshawott';

export interface RivalBranchData {
  readonly starter: StarterChoice;
  readonly starterName: string;
  readonly starterType: string;
  readonly starterColor: string;
  readonly starterArtUrl: string;
  readonly counterLabel: string;
  readonly counterColor: string;
  readonly opponentName: string;
  readonly opponentSubtitle: string;
  readonly opponentArtUrl: string;
  readonly leadTitle: string;
  readonly leadSub: string;
  readonly movesetTitle: string;
  readonly movesetSub: string;
  readonly winConditionTitle: string;
  readonly winConditionSub: string;
}

export interface RivalSpreadData {
  readonly id: string;
  readonly showdownCode: string;
  readonly locationLabel: string;
  readonly rivalName: string;
  readonly rivalBleed?: string | undefined;
  readonly rivalArtUrl: string;
  readonly teamSizeLabel?: string | undefined;
  readonly narrative: string;
  readonly defaultStarter?: StarterChoice | undefined;
  readonly branches: Readonly<Record<StarterChoice, RivalBranchData>>;
}
export { default as RouteSpread } from './RouteSpread.svelte';
export { default as StoryBeatCard } from './StoryBeatCard.svelte';
export { default as StrategyPlaybook } from './StrategyPlaybook.svelte';
export { default as TrackerCheckbox } from './TrackerCheckbox.svelte';

export { STAT_COLUMNS, categoryIndex, getBaseStatTotal, getTopStatKey, typeSlug } from './types';

export type {
  BossScoutData,
  BossWeakness,
  CounterPick,
  DifficultyMode,
  GymSpreadData,
  MonCardData,
  MonChipData,
  MonMove,
  MonStats,
  MonTacticalData,
  MonWeaknessEntry,
  MoveCategory,
  PokemonType,
  RouteEncounterPool,
  RouteGateLink,
  RouteSpreadData,
  RouteTrainerPreview,
  SemanticTone,
  StatKey,
  StoryBeatData,
  StrategyCallout,
  StrategyPhase,
  StrategyPlaybookData,
} from './types';
