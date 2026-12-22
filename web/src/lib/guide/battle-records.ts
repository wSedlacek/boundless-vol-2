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

// Act 1 trainers sit above every Vol. II trainer ID. Their rosters load with the Vol. III chapters.
function guest(tid: number) {
  return tid >= GUEST_TRAINER_BASE ? actOne() : undefined;
}

export function battleTrainer(id: string): BattleRecord | undefined {
  const tid = Number(id);
  return guest(tid)?.encounterRecord(tid) ?? getTrainers()[id];
}

export function trainerDetails(id: string): BattleRecord | undefined {
  const tid = Number(id);
  return guest(tid)?.encounterDetails(tid) ?? getTrainers()[id];
}

export function battleMon(key: string): TrainerMon | undefined {
  const [id, slot] = key.split(':');
  const tid = Number(id);
  return guest(tid)?.encounterMon(tid, Number(slot)) ?? getTrainerMons()[key];
}

export function campaignTrainers(
  base: Record<string, TrainerRec>,
  edition: GuideEdition,
  starter: Starter,
  difficulty: Difficulty = 'normal',
): Record<string, BattleRecord> {
  return (edition === 'vol3' && actOne()?.campaignRecords(base, starter, difficulty)) || base;
}

export function trainerProgressEntry(tid: number | string) {
  const tr = battleTrainer(String(tid));
  return { key: tr?.trackKey ?? trkKeyForTid(tid), label: tr?.n ?? `Trainer #${tid}` };
}
