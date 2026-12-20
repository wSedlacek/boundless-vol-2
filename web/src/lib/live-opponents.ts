import { writable } from 'svelte/store';

export interface LiveOpponent {
  slot: number;
  name: string;
  sprite: string;
  level: number;
  gender?: number;
  shiny?: boolean;
  active?: boolean;
  activeSlot?: number;
  fainted?: boolean;
  hp?: number;
  maxHp?: number;
  hpPct?: number;
  status?: number;
  statusLabel?: string;
  isPartner?: boolean;
  tooltip?: string;
  open: () => void;
}

export interface LiveBattleHudState {
  active: boolean;
  kind: 'wild' | 'trainer' | '';
  style: string;
  turn: number;
  isWild: boolean;
  isShiny: boolean;
  label: string;
  title: string;
  wildMon: LiveOpponent | null;
  activeAllies: LiveOpponent[];
  allyTeam: LiveOpponent[];
  opponents: LiveOpponent[];
}

export const EMPTY_BATTLE_HUD: LiveBattleHudState = {
  active: false,
  kind: '',
  style: '',
  turn: 0,
  isWild: false,
  isShiny: false,
  label: '',
  title: '',
  wildMon: null,
  activeAllies: [],
  allyTeam: [],
  opponents: [],
};

export const liveOpponents = writable<LiveOpponent[]>([]);
export const liveBattleHud = writable<LiveBattleHudState>(EMPTY_BATTLE_HUD);
