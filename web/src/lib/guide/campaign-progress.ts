import type { GuideEdition } from '../state.svelte';
import { ACT_ONE_KEYS, ACT_ONE_MACHINES } from '../act-one-index';
import type { TrackerTotals } from './tracker';
import { trainerProgressEntry } from './battle-records';

export function machineProgressKey(key: string, edition: GuideEdition) {
  const code = key.toLowerCase();
  const tm = /^tm([0-9]{1,3})$/.exec(code);
  if (tm && Number(tm[1]) >= 1 && Number(tm[1]) <= 199) {
    return 'tm:' + Number(tm[1]);
  }
  return edition === 'vol3' ? ACT_ONE_MACHINES[code] : undefined;
}

export function addCampaignTotals(totals: TrackerTotals, edition: GuideEdition) {
  if (edition === 'vol3') {
    for (const category of ACT_ONE_KEYS.values()) {
      totals[category]++;
    }
  }
}

const actOneTrainers = [...ACT_ONE_KEYS.values()].filter((cat) => cat === 'tr' || cat === 'boss').length;
export function trainerProgressSummary(
  edition: GuideEdition,
  base: number,
  wins: readonly number[],
  tracker: Readonly<Record<string, number | boolean>>,
) {
  const keys = new Set<string>();
  function include(key: string) {
    if (edition === 'vol2' && ACT_ONE_KEYS.has(key)) {
      return;
    }
    if (key.startsWith('tr:') || key.startsWith('boss:') || ACT_ONE_KEYS.get(key) === 'tr') {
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
  return { keys, trainersDone: keys.size, trainersTotal: base + (edition === 'vol3' ? actOneTrainers : 0) };
}
