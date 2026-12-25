import type { GuideEdition } from '../state.svelte';
import { ACT_ONE_KEYS, ACT_ONE_MACHINES } from '../act-one-index';
import { ACT3_ALIAS_BOSS_KEYS, ACT_THREE_EXTRA_KEYS, VOL3_BOSS_KEY_ALIASES } from '../vol3-sync';
import type { TrackerCategoryKey, TrackerTotals } from './tracker';
import { trainerProgressEntry } from './battle-records';

export const VOL3_CAMPAIGN_KEYS: ReadonlyMap<string, TrackerCategoryKey> = new Map([
  ...ACT_ONE_KEYS,
  ...ACT_THREE_EXTRA_KEYS,
]);

export function machineProgressKey(key: string, edition: GuideEdition, scope?: 'act1' | 'act3') {
  const code = key.toLowerCase();
  const tm = /^tm([0-9]{1,3})$/.exec(code);
  if (tm && Number(tm[1]) >= 1 && Number(tm[1]) <= 199) {
    return 'tm:' + Number(tm[1]);
  }
  if (edition === 'vol3' && scope === 'act3' && /^hm0[1-6]$/.test(code)) {
    return 'v3a3hm:' + code;
  }
  return edition === 'vol3' ? ACT_ONE_MACHINES[code] : undefined;
}

export function addCampaignTotals(totals: TrackerTotals, edition: GuideEdition) {
  if (edition === 'vol3') {
    for (const category of VOL3_CAMPAIGN_KEYS.values()) {
      totals[category]++;
    }
  }
}

const vol3ExtraTrainers = [...VOL3_CAMPAIGN_KEYS.values()].filter((cat) => cat === 'tr' || cat === 'boss').length;
export function trainerProgressSummary(
  edition: GuideEdition,
  base: number,
  wins: readonly number[],
  tracker: Readonly<Record<string, number | boolean>>,
) {
  const keys = new Set<string>();
  function include(key: string) {
    if (ACT3_ALIAS_BOSS_KEYS.has(key)) {
      if (edition === 'vol2') {
        return;
      }
      const canonical = VOL3_BOSS_KEY_ALIASES.get(key);
      if (canonical) {
        keys.add(canonical);
        return;
      }
    }
    if (edition === 'vol2' && VOL3_CAMPAIGN_KEYS.has(key)) {
      return;
    }
    if (key.startsWith('tr:') || key.startsWith('boss:') || VOL3_CAMPAIGN_KEYS.get(key) === 'tr') {
      keys.add(key);
    }
  }
  for (const tid of wins) {
    include(trainerProgressEntry(tid).key);
  }
  for (const key of Object.keys(tracker)) {
    if (tracker[key]) {
      include(key);
    }
  }
  return { keys, trainersDone: keys.size, trainersTotal: base + (edition === 'vol3' ? vol3ExtraTrainers : 0) };
}
