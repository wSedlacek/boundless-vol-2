import { writable } from 'svelte/store';

export interface LiveOpponent {
  slot: number;
  name: string;
  sprite: string;
  level: number;
  open: () => void;
}

export const liveOpponents = writable<LiveOpponent[]>([]);
