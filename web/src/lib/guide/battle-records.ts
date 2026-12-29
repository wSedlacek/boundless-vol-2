import type { GuideTrainerRec } from './engine-context';
import { actOne } from '../act-one';
import { GUEST_TRAINER_BASE } from '../act-one-index';
import { trkKeyForTid } from '../assets';
import type { GuideEdition } from '../state.svelte';
import type { Difficulty, Starter, TrainerMon, TrainerRec } from '../types';
import { getTrainerMons, getTrainers } from '../data';

export interface BattleRecord extends GuideTrainerRec {
  trackKey?: string;
  trainerClass?: string;
  portrait?: string;
  mapAnchor?: string;
}

// Dynamic encounters registered on demand when regional worlds (Kanto, Sinnoh, Johto extras)
// or Unwritten Act III/Kanto/Sinnoh boss spreads load.
const dynamicEncounters = new Map<number, { record: BattleRecord; party: ReadonlyArray<TrainerMon | undefined> }>();

export function registerBattleEncounter(
  tid: number,
  record: BattleRecord,
  party: ReadonlyArray<TrainerMon | undefined>,
): void {
  dynamicEncounters.set(tid, { record, party });
}

// Act 1 trainers sit above every Vol. II trainer ID. Their rosters load with the Unwritten chapters.
function guest(tid: number) {
  return tid >= GUEST_TRAINER_BASE ? actOne() : undefined;
}

export function battleTrainer(id: string): BattleRecord | undefined {
  const tid = Number(id);
  return dynamicEncounters.get(tid)?.record ?? guest(tid)?.encounterRecord(tid) ?? getTrainers()[id];
}

export function trainerDetails(id: string): BattleRecord | undefined {
  const tid = Number(id);
  return dynamicEncounters.get(tid)?.record ?? guest(tid)?.encounterDetails(tid) ?? getTrainers()[id];
}

export function battleMon(key: string): TrainerMon | undefined {
  const [id, slot] = key.split(':');
  const tid = Number(id);
  return (
    dynamicEncounters.get(tid)?.party[Number(slot)] ??
    guest(tid)?.encounterMon(tid, Number(slot)) ??
    getTrainerMons()[key]
  );
}

export function campaignTrainers(
  base: Record<string, TrainerRec>,
  edition: GuideEdition,
  starter: Starter,
  difficulty: Difficulty = 'normal',
): Record<string, BattleRecord> {
  return (edition === 'unwritten' && actOne()?.campaignRecords(base, starter, difficulty)) || base;
}

export function trainerProgressEntry(tid: number | string) {
  const tr = battleTrainer(String(tid));
  return { key: tr?.trackKey ?? trkKeyForTid(tid), label: tr?.n ?? `Trainer #${tid}` };
}
