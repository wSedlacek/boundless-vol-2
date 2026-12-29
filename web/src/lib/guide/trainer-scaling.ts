import type { Difficulty, TrainerMon } from '../types';
import type { ScaledTrainerMon } from './engine-context';
import { calcRawStat } from '../stat-math';
import { actOne } from '../act-one';
import { GUEST_TRAINER_BASE } from '../act-one-index';
import { unwrittenAdjustedLevel } from '../level-caps-data';
import { canonicalTrainerId, trainerLevel } from '../level-caps-data';
export const DIFF_INDEX: Record<Difficulty, number> = { easy: 0, normal: 1, challenge: 2 };
export const trainerProgress = new Map<number, string>();
export function isDifficulty(value: string | undefined): value is Difficulty {
  return value === 'easy' || value === 'normal' || value === 'challenge';
}

export function getScaledMon(
  tm: ScaledTrainerMon | TrainerMon,
  diffOverride?: string,
  stage?: string,
): ScaledTrainerMon;
export function getScaledMon(tm: null | undefined, diffOverride?: string, stage?: string): null | undefined;
export function getScaledMon(
  tm: ScaledTrainerMon | TrainerMon | null | undefined,
  diffOverride?: string,
  stage: string | undefined = trainerProgress.get(canonicalTrainerId(Number(tm?.tid))),
): ScaledTrainerMon | null | undefined {
  if (!tm) {
    return tm;
  }
  const scaledTm = tm as ScaledTrainerMon;
  const rawDiff = isDifficulty(diffOverride) ? diffOverride : document.documentElement.dataset['diff'];
  const d: Difficulty = isDifficulty(rawDiff) ? rawDiff : 'normal';
  const dIdx = DIFF_INDEX[d];
  const dd = scaledTm.dd || 0;
  const effLv =
    scaledTm.tid >= GUEST_TRAINER_BASE
      ? unwrittenAdjustedLevel(scaledTm.lv, d)
      : trainerLevel(Number(scaledTm.tid), scaledTm.lv || 1, dd, d, stage);
  const tr3 = scaledTm.tr3?.[dIdx];
  const reunion =
    document.documentElement.dataset['edition'] === 'unwritten'
      ? actOne()?.reunionTraining(scaledTm.tid, scaledTm.i, d)
      : undefined;
  if (!reunion && !tr3 && effLv === scaledTm.lv && !scaledTm.challenge) {
    return scaledTm;
  }
  const bs = scaledTm.bs || [0, 0, 0, 0, 0, 0];
  const { nat, pi, mi, iv, ev } =
    reunion ?? (tr3 ? { nat: tr3[0], pi: tr3[1], mi: tr3[2], iv: tr3[3], ev: tr3[4] } : scaledTm);
  const st = bs
    .slice(0, 6)
    .map((base, index) =>
      calcRawStat(
        base,
        effLv,
        iv?.[index] ?? 0,
        ev?.[index] ?? 0,
        index === 0,
        index === pi ? 1.1 : index === mi ? 0.9 : 1,
      ),
    );
  const scaledMd = scaledTm.md
    ? String(scaledTm.md).replaceAll(
        /\b(Ace\s+Lv\s+)(\d+)\b/gi,
        (_, pre: string, n: string) => pre + trainerLevel(Number(scaledTm.tid), Number.parseInt(n, 10), dd, d, stage),
      )
    : scaledTm.md;
  return Object.assign({}, scaledTm, dIdx === 2 ? scaledTm.challenge : undefined, {
    lv: effLv,
    baseLv: scaledTm.lv,
    lvDelta: effLv - scaledTm.lv,
    md: scaledMd,
    st,
    nat,
    pi,
    mi,
    iv,
    ev,
  });
}
