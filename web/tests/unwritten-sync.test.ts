import { describe, expect, test } from 'vitest';
import {
  ACT1_BOSS_BY_RAW_TID,
  ACT3_ALIAS_BOSS_KEYS,
  ACT3_BOSS_BY_TID,
  ACT3_BOSS_ENTRIES,
  ACT_THREE_EXTRA_KEYS,
  UNWRITTEN_BW1_FLAG_BASE,
  UNWRITTEN_BW1_TRAINER_BASE,
  UNWRITTEN_SINNOH_STORY_WORK,
  UNWRITTEN_WORK_CAMPAIGN_STAGE,
  evaluateUnwrittenProgress,
  resolveUnwrittenTrainerSync,
  unwrittenSinnohBadgesFromWork,
} from '../src/lib/unwritten-sync';
import { badgeBreakdown, badgeScore, campaignBadgeCounts } from '../src/lib/profile/campaign-badges';
import unwrittenData from '../src/lib/unwritten-data.json';
import unwrittenAct3Bosses from '../src/lib/unwritten-act3-bosses.json';
import { UNWRITTEN_ACT3_CHAPTERS } from '../src/lib/unwritten-act3';
import { UNWRITTEN_HILBERT_CHAPTERS } from '../src/lib/unwritten-walkthrough';
import { trainerIdFromFlag } from '../src/lib/profile/save-parser';
import { evaluateSpecialRules } from '../src/lib/save-flags';
import { computeTrackerStats } from '../src/lib/guide/tracker';
import {
  UNWRITTEN_CAMPAIGN_KEYS,
  machineProgressKey,
  trainerProgressSummary,
} from '../src/lib/guide/campaign-progress';
import { campaignStory } from '../src/lib/campaign-milestones';
import { badgeProgress } from '../src/lib/components/guide/badges';
import { journeySteps } from '../src/lib/guide/journey-steps';
import { getMapImg, resolveMapAssetKey } from '../src/lib/assets';
import { UNWRITTEN_RETILED_MAP_KEYS } from '../src/lib/unwritten-retiled-maps';

describe('Unwritten 100% LiveSync & Save-Sync Integration', () => {
  test('decodes Act I BW1 trainer defeat flags (0x65F0+) into relocated trainer IDs (1344+)', () => {
    expect(trainerIdFromFlag(UNWRITTEN_BW1_FLAG_BASE + 0x05_f0 + 11)).toBe(UNWRITTEN_BW1_TRAINER_BASE + 11);
    expect(trainerIdFromFlag(UNWRITTEN_BW1_FLAG_BASE + 0x05_f0 + 232)).toBe(UNWRITTEN_BW1_TRAINER_BASE + 232);
    expect(trainerIdFromFlag(UNWRITTEN_BW1_FLAG_BASE + 0x05_f0 + 615)).toBe(UNWRITTEN_BW1_TRAINER_BASE + 615);
    expect(trainerIdFromFlag(UNWRITTEN_BW1_FLAG_BASE + 0x05_f0 + 616)).toBe(0);
  });

  test('resolves every Act I boss and every Act III Normal & Challenge boss TID', () => {
    for (const [rawTid, entry] of ACT1_BOSS_BY_RAW_TID) {
      const resolved = resolveUnwrittenTrainerSync(UNWRITTEN_BW1_TRAINER_BASE + rawTid);
      expect(resolved).not.toBeNull();
      const keys = new Set(resolved?.keys.map(([k]) => k));
      expect(keys.has(entry.trkKey)).toBe(true);
      expect(keys.has(`v3tr:${rawTid}`)).toBe(true);
    }

    expect(ACT3_BOSS_ENTRIES.length).toBe(47);
    for (const entry of ACT3_BOSS_ENTRIES) {
      const normal = resolveUnwrittenTrainerSync(entry.tid);
      expect(normal?.keys.some(([k]) => k === entry.trkKey)).toBe(true);
      if (entry.canonicalSlug) {
        expect(normal?.keys.some(([k]) => k === `boss:${entry.canonicalSlug}`)).toBe(true);
      }
      if (entry.chalTid !== undefined) {
        const chal = resolveUnwrittenTrainerSync(entry.chalTid);
        expect(chal?.keys.some(([k]) => k === entry.trkKey)).toBe(true);
      }
    }
  });

  test('syncs 100% of Act III bosses, 31 story events, 42 objectives, 5 HM restores, and 8 Mega Stones at True Ending', () => {
    const allAct3Flags = new Set<number>([
      0x3e_20, 0x3e_21, 0x3e_22, 0x3e_23, 0x3e_24, 0x3e_2c, 0x3e_2d, 0x3e_2e, 0x3e_30, 0x3e_31, 0x3e_32, 0x3e_33,
      0x3e_35, 0x3e_36, 0x3e_38, 0x3e_3a, 0x3e_3b, 0x3e_3c, 0x3e_43, 0x3e_47, 0x3e_48, 0x3e_4a, 0x3e_4c, 0x3e_4e,
      0x3e_50, 0x3e_52, 0x3e_54, 0x3e_64, 0x3e_65, 0x3e_66, 0x3e_67, 0x3e_68, 0x3e_69, 0x3e_6a, 0x3e_6b, 0x3e_6c,
      0x3e_6d, 0x3e_6e, 0x3e_6f, 0x3e_70, 0x3e_71, 0x3e_72, 0x3e_73, 0x3e_74, 0x3e_75, 0x3e_76, 0x3e_77, 0x3e_78,
      0x3e_79, 0x3e_7a, 0x3e_7b, 0x3e_7c, 0x3e_7d, 0x3e_7e, 0x3f_62, 0x3f_63, 0x3f_64, 0x3f_65, 0x3f_66, 0x3f_67,
      0x3f_68, 0x3f_69,
    ]);
    const updates = evaluateUnwrittenProgress({
      unwritten: {
        version: 3,
        generation: 10,
        era: 'bw2',
        bw1Started: true,
        bw1Completed: true,
        campaignStage: 6,
        bw1BadgeMask: 0xff,
        bw1Starter: 'oshawott',
        bw1MegaRingClaimed: true,
        bw1LibertyPassClaimed: true,
        bw1E4Cleared: true,
        bw1MegaStoneCount: 1,
        bw1MegaStones: [685],
        bw1PlayerName: 'Hilbert',
        memoryLinkActive: true,
        vaultUnlocked: true,
        vaultMonCount: 12,
        vaultClaimedCount: 12,
      },
      activeFlags: allAct3Flags,
      workVars: { [UNWRITTEN_WORK_CAMPAIGN_STAGE]: 6 },
      trainerWins: new Set([UNWRITTEN_BW1_TRAINER_BASE + 407, UNWRITTEN_BW1_TRAINER_BASE + 567]),
      visitedZones: new Set(),
      zoneId: 1120,
      johtoBadgeMask: 0xff,
      ownedItemIds: new Set(),
      caughtIds: new Set([511, 564, 636]),
    });
    const synced = new Set(updates.map(([k]) => k));

    // Every single Act III boss, event, objective, and HM restore in UNWRITTEN_ACT3_CHAPTERS must be checked!
    for (const ch of UNWRITTEN_ACT3_CHAPTERS) {
      ch.objectives.forEach((_, idx) => {
        expect(synced.has(`obj:${ch.id}:${idx}`)).toBe(true);
      });
      for (const item of ch.items) {
        if (item.kind === 'event') {
          expect(synced.has(`ev:${item.ev.id}`)).toBe(true);
        } else if (item.kind === 'boss') {
          expect(synced.has(`boss:v3a3_${item.data.tid}`)).toBe(true);
        } else if (item.kind === 'stage' && item.stage.machine) {
          const mk = machineProgressKey(item.stage.machine.key, 'unwritten', 'act3');
          expect(mk).toBe(`v3a3hm:${item.stage.machine.key}`);
          expect(synced.has(mk!)).toBe(true);
        }
      }
    }

    // All 8 Johto Gym Mega Stones
    for (const stone of [
      'sablenite',
      'heracronite',
      'steelixite',
      'pidgeotite',
      'golisopite',
      'lopunnite',
      'abomasite',
      'gyaradosite',
    ]) {
      expect(synced.has(`ki_app:megastones:${stone}`)).toBe(true);
    }

    // Every single Act I chapter objective (v3-ch-1..9) + HMs + E4/Climax + Mega Stone
    for (const ch of UNWRITTEN_HILBERT_CHAPTERS) {
      ch.objectives.forEach((_, idx) => {
        expect(synced.has(`obj:${ch.id}:${idx}`)).toBe(true);
      });
    }
    for (const hm of ['v3hm:hm01', 'v3hm:hm02', 'v3hm:hm03', 'v3hm:hm04']) {
      expect(synced.has(hm)).toBe(true);
    }
    expect(synced.has('ki_app:megastones:beedrillite')).toBe(true);
    expect(synced.has('boss:bw1_climax_ghetsis')).toBe(true);
    expect(synced.has('boss:bw1_post_alder')).toBe(true);

    // Special rules also catch Act III story boss flags independently
    const spec = evaluateSpecialRules(allAct3Flags, {});
    const specKeys = new Set(spec.trkUpdates.map(([k]) => k));
    expect(specKeys.has('boss:v3a3_1220')).toBe(true);
    expect(specKeys.has('boss:v3a3_1207')).toBe(true);
    expect(specKeys.has('boss:v3a3_1249')).toBe(true);
  });

  test('never double-counts aliased Johto Gym/Silver keys in tracker totals or trainer counts', () => {
    const trk: Record<string, 1> = {
      'boss:morty': 1,
      'boss:v3a3_1070': 1,
      'boss:silver-1': 1,
      'boss:v3a3_1083': 1,
      'boss:v3a3_1249': 1,
    };
    const totals = {
      mp: 0,
      ki: 0,
      tm: 0,
      gr: 0,
      gift: 0,
      trade: 0,
      leg: 0,
      boss: 30,
      obj: 0,
      tr: 0,
      dexSpecies: 0,
      dexForms: 0,
    };
    const statsUnwritten = computeTrackerStats(trk, totals, new Map(), {
      keys: UNWRITTEN_CAMPAIGN_KEYS,
      active: true,
    });
    expect(statsUnwritten.done.boss).toBe(3); // morty (once), silver-1 (once), giovanni (once)

    const statsVol2 = computeTrackerStats(trk, totals, new Map(), {
      keys: UNWRITTEN_CAMPAIGN_KEYS,
      active: false,
    });
    expect(statsVol2.done.boss).toBe(2); // morty + silver-1 only; Act III story-only boss excluded from Vol. II

    const summaryUnwritten = trainerProgressSummary('unwritten', 100, [], trk);
    expect(summaryUnwritten.trainersDone).toBe(3);
    expect(ACT3_ALIAS_BOSS_KEYS.size).toBe(10);
    expect(ACT_THREE_EXTRA_KEYS.size).toBe(37 + 5 + 42);
  });

  test('campaignStory, badgeProgress, and journeySteps stay aligned with Option A Mainland-first Johto order', () => {
    // Only Morty beaten (Fog Badge = bit 3 = 0x08)
    const story = campaignStory(
      {
        unovaBadgeMask: 0xff,
        johtoBadgeMask: 1 << 3,
        firstLeague: false,
        johtoLeague: false,
        activeFlags: new Set([0x3e_47, 0x3f_65]),
        workVars: { [UNWRITTEN_WORK_CAMPAIGN_STAGE]: 3 },
        rematchComplete: false,
      },
      'unwritten',
      Array.from({ length: 8 }, () => ({ earned: true })),
      { era: 'bw2', bw1Completed: true, irisCleared: false, campaignStage: 3 },
      {},
    );
    const byId = new Map(story.map((m) => [m.id, m]));
    expect(byId.get('v3-a3-1')?.done).toBe(true);
    expect(byId.get('v3-a3-2')?.done).toBe(true); // Morty (Ch. 2) done!
    expect(byId.get('v3-a3-3')?.done).toBe(false); // Chuck (Ch. 3) NOT done!

    // Badge progress recognizes boss:v3a3_1070 as Fog Badge earned
    const bp = badgeProgress(
      'unwritten',
      { 'boss:v3a3_1070': 1 },
      { bw1BadgeMask: 0, unovaBadgeMask: 0, johtoBadgeMask: 0 },
    );
    const fog = bp.leagues[2]?.slots.find((s) => s.boss === 'morty');
    expect(fog?.earned).toBe(true);

    // Every Act III journey step has a boss slug for LiveSync
    const steps = journeySteps('unwritten');
    const act3Steps = steps.filter((s) => s.sec.startsWith('v3-a3-'));
    expect(act3Steps.length).toBe(10);
    expect(act3Steps.every((s) => Boolean(s.boss))).toBe(true);
  });

  test('inline unwritten-sync boss tables stay in exact sync with unwritten-data.json and unwritten-act3-bosses.json', () => {
    for (const b of unwrittenData.bosses) {
      for (const roster of b.rosters) {
        const entry = ACT1_BOSS_BY_RAW_TID.get(roster.tid);
        expect(entry?.id).toBe(b.id);
        expect(entry?.trkKey).toBe(`boss:${b.id}`);
      }
    }

    expect(ACT3_BOSS_ENTRIES.length).toBe(unwrittenAct3Bosses.length);
    for (const b of unwrittenAct3Bosses) {
      const normal = ACT3_BOSS_BY_TID.get(b.tid);
      expect(normal?.tid).toBe(b.tid);
      expect(normal?.label).toBe(b.name);
      if ('chalTid' in b && typeof b.chalTid === 'number') {
        expect(normal?.chalTid).toBe(b.chalTid);
        expect(ACT3_BOSS_BY_TID.get(b.chalTid)?.tid).toBe(b.tid);
      }
    }
  });

  test('routes Unwritten Johto maps to upgraded Heartfelt-Gold retiled captures while keeping Vol. II untouched', () => {
    expect(UNWRITTEN_RETILED_MAP_KEYS.size).toBe(65);
    for (const key of ['1024', '1044', '1034', '1038', '1040', '1055', '1079', '1182', '1250', '103202']) {
      expect(UNWRITTEN_RETILED_MAP_KEYS.has(key)).toBe(true);
      expect(resolveMapAssetKey(key, 'unwritten')).toBe(`v3_${key}`);
      expect(getMapImg(key, 'unwritten')).toContain(`maps/v3_${key}.webp`);
      expect(resolveMapAssetKey(key, 'vol2')).toBe(key);
      expect(getMapImg(key, 'vol2')).toContain(`maps/${key}.webp`);
      expect(getMapImg(key, 'vol2')).not.toContain(`v3_${key}`);
    }
    // Unova maps stay unchanged across both editions
    expect(resolveMapAssetKey('427', 'unwritten')).toBe('427');
  });

  test('tracks Sinnoh badges and objectives from RGNV work 0x51DA in Unwritten saves', () => {
    expect(unwrittenSinnohBadgesFromWork(0)).toBe(0);
    expect(unwrittenSinnohBadgesFromWork(29)).toBe(1);
    expect(unwrittenSinnohBadgesFromWork(53)).toBe(3);
    expect(unwrittenSinnohBadgesFromWork(115)).toBe(7);
    expect(unwrittenSinnohBadgesFromWork(122)).toBe(8);

    const counts = campaignBadgeCounts({
      unwritten: { era: 'bw2', bw1BadgeMask: 0xff },
      unovaBadgeMask: 0xff,
      johtoBadgeMask: 0xff,
      workVars: { [UNWRITTEN_SINNOH_STORY_WORK]: 122 },
    });
    expect(counts.sinnohBadges).toBe(8);
    expect(counts.badges).toBe(32);
    expect(counts.badgeTotal).toBe(32);
    expect(badgeScore(counts)).toBe('32/32');
    expect(badgeBreakdown(counts)).toContain('8 Sinnoh');

    const keys = evaluateUnwrittenProgress({
      unwritten: null,
      activeFlags: new Set(),
      workVars: { [UNWRITTEN_SINNOH_STORY_WORK]: 138 },
      trainerWins: new Set(),
      visitedZones: new Set(),
      zoneId: 0,
      johtoBadgeMask: 0,
      ownedItemIds: new Set(),
      caughtIds: new Set(),
    });
    const keySet = new Set(keys.map(([k]) => k));
    expect(keySet.has('obj:v3-sinnoh:0')).toBe(true);
    expect(keySet.has('obj:v3-sinnoh:3')).toBe(true);
    expect(keySet.has('obj:v3-sinnoh:4')).toBe(true);
  });
});
