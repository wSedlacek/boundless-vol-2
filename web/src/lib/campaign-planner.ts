import campaign from '../../../research/snapshots/campaign_snapshot.json';
import type { GuideEdition } from './state.svelte';
import type { LevelCapRow, CapDifficulty } from './level-caps-data';
import type { Starter } from './types';
export interface PlannerSnapshot {
  profile: string;
  edition: GuideEdition;
  starter: Starter;
  capIndex: number;
  caps: readonly LevelCapRow[];
  difficulty: CapDifficulty;
  currentCap: number;
  team: ReadonlySet<string>;
  party: string[];
  rewards: ReturnType<typeof remainingPrizes>;
  trainers: Record<string, { loc?: string }>;
  earned: ReadonlySet<string>;
}
export function remainingChance(rolls: Record<string, number>, used: ReadonlySet<string>) {
  return 1 - Object.entries(rolls).reduce((miss, [area, p]) => (used.has(area) ? miss : miss * (1 - p)), 1);
}

export function remainingPrizes(won: (id: number) => boolean) {
  const groups = new Map<string, typeof campaign.prizes>();
  for (const row of campaign.prizes) {
    // Only the three starter branches share a reward. Rematches can share names and items.
    const key = [817, 818, 819].includes(row.id) ? 'school-shauna' : String(row.id);
    const group = groups.get(key) ?? [];
    group.push(row);
    groups.set(key, group);
  }
  return [...groups.values()].flatMap((group) => (group.some((row) => won(row.id)) ? [] : group.slice(0, 1)));
}

export function openingAdvice(team: ReadonlySet<string>, used: ReadonlySet<string>) {
  const tips = [];
  if (team.has('Tepig')) {
    if (team.has('Smoliv')) {
      tips.push('Switch Smoliv into Water attacks aimed at Tepig.');
    } else if (!used.has('Route 19')) {
      tips.push('Smoliv on Route 19 resists Water attacks aimed at Tepig.');
    }
  }
  if (team.has('Snivy') || team.has('Oshawott')) {
    if (team.has('Mareep')) {
      tips.push('Use Mareep against Flying types and slow fast opponents with Thunder Wave.');
    } else if (!used.has('Floccesy Ranch')) {
      tips.push('Look for Mareep at Floccesy Ranch for Flying coverage and speed control.');
    }
  }
  if (team.has('Wooloo')) {
    tips.push('Keep Tackle alongside Double Kick at Lv 13. Avoid contact against Stufful.');
  }
  if (team.has('Purrloin')) {
    tips.push('Snarl at Lv 11 lowers Special Attack. Use Bite at Lv 12 for physical damage.');
  }
  return tips;
}
