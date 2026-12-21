import type { GuideWindow } from './guide/engine-context';
import { getVol3SpeciesMeta } from './vol3-walkthrough';
import type { Starter } from './types';
import type { Vol3BossRoster, Vol3ExtraBoss, Vol3GymBoss } from './vol3-walkthrough';

export const NUVEMA_STARTER = 'v3-gf-starter';
export const DREAMYARD_GIFT = 'v3-gf-dreamyard-monkey';

type PickedStarter = Exclude<Starter, 'none'>;

const matchups = {
  snivy: {
    bianca: ['Oshawott', 'Dewott', 'Samurott'],
    cheren: ['Tepig', 'Pignite', 'Emboar'],
    gym: 'Pansear',
    gift: 'panpour',
  },
  tepig: {
    bianca: ['Snivy', 'Servine', 'Serperior'],
    cheren: ['Oshawott', 'Dewott', 'Samurott'],
    gym: 'Panpour',
    gift: 'pansage',
  },
  oshawott: {
    bianca: ['Tepig', 'Pignite', 'Emboar'],
    cheren: ['Snivy', 'Servine', 'Serperior'],
    gym: 'Pansage',
    gift: 'pansear',
  },
};

export function nuvemaStarter(choices: Readonly<Record<string, string>>): Starter {
  const value = choices[NUVEMA_STARTER];
  return value === 'snivy' || value === 'tepig' || value === 'oshawott' ? value : 'none';
}

export function dreamyardGift(starter: Starter) {
  return starter === 'none' ? undefined : matchups[starter].gift;
}

export function starterRosterIndex(boss: Vol3GymBoss | Vol3ExtraBoss, starter: Starter): number {
  if (starter === 'none' || boss.id !== 'bw1_gym1_striaton') {
    return 0;
  }
  return Math.max(
    0,
    boss.rosters.findIndex((roster) => roster.mons.at(-1)?.species === matchups[starter].gym),
  );
}

export function rivalBranches(boss: Vol3GymBoss | Vol3ExtraBoss): Record<PickedStarter, Vol3BossRoster> | null {
  if (boss.rosters.length !== 3) {
    return null;
  }
  const rival = boss.id.includes('_bianca') ? 'bianca' : boss.id.includes('_cheren') ? 'cheren' : null;
  if (!rival) {
    return null;
  }
  const find = (starter: PickedStarter) =>
    boss.rosters.find((roster) =>
      matchups[starter][rival].includes(roster.mons.at(roster.aceSlot ?? -1)?.species ?? ''),
    );
  const snivy = find('snivy');
  const tepig = find('tepig');
  const oshawott = find('oshawott');
  return snivy && tepig && oshawott ? { snivy, tepig, oshawott } : null;
}

export function setNuvemaStarter(starter: Starter) {
  (window as GuideWindow).selectGift?.(NUVEMA_STARTER, starter, {
    snivy: String(getVol3SpeciesMeta('Snivy')?.i ?? ''),
    tepig: String(getVol3SpeciesMeta('Tepig')?.i ?? ''),
    oshawott: String(getVol3SpeciesMeta('Oshawott')?.i ?? ''),
  });
}
