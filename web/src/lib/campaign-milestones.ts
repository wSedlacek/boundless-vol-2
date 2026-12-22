import type { StoryMilestone } from './save-flags';
import { STORY_MILESTONES, hasDefeatedRed } from './save-flags';
import type { GuideEdition } from './state.svelte';
import type { Vol3SaveSummary } from './profile/save-parser';
import { ACT_ONE_STORY_CHAPTERS } from './act-one-index';

export function campaignStory(
  context: Parameters<StoryMilestone['isDone']>[0],
  edition: GuideEdition,
  badges: readonly { earned: boolean }[],
  save: Pick<Vol3SaveSummary, 'era' | 'bw1Completed' | 'irisCleared'> | null | undefined,
  tracker: Readonly<Record<string, number | boolean>>,
) {
  const later = STORY_MILESTONES.map(({ isDone, ...entry }) => ({ ...entry, done: isDone(context) }));
  if (edition === 'vol2') {
    return later;
  }
  const rosaFirst = save?.era === 'bw2' && !save.bw1Completed;
  const iris = Boolean(save?.irisCleared || context.firstLeague || tracker['boss:iris']);
  const finale = Boolean(save?.bw1Completed || tracker['boss:bw1_climax_ghetsis']);
  const earlier = ACT_ONE_STORY_CHAPTERS.map((ch, index) => ({
    id: ch.id,
    anchor: ch.id,
    region: 'Unova',
    arc: ch.code,
    title: ch.title,
    guidance: ch.guidance,
    done: finale || (!rosaFirst && index < 7 && Boolean(badges[index]?.earned)),
  }));
  const rosa = later
    .filter((m) => m.region === 'Unova')
    .map((m) => ({
      ...m,
      done: iris || (save?.era !== 'bw1' && m.done),
      guidance: m.id === 'st-uleague' ? 'Defeat Iris, then choose Continue from the title screen.' : m.guidance,
    }));
  const johto = later.filter((m) => m.region === 'Johto');
  const red = hasDefeatedRed(context.activeFlags);
  const finaleSteps = later
    .filter((m) => m.region === 'Postgame')
    .map((m) =>
      m.id === 'st-ncastle'
        ? {
            ...m,
            title: 'Explore N’s Castle',
            guidance: 'Return to Victory Road and follow N into the ruins.',
            done: red && (context.workVars[16_660] ?? 0) >= 2,
          }
        : {
            ...m,
            title: 'Challenge the Unova League again',
            guidance: 'Return to the League for the rematch with Iris.',
            anchor: 'ch-10',
            done: red && context.rematchComplete,
          },
    );
  return [
    ...(rosaFirst ? [...rosa, ...earlier] : [...earlier, ...rosa]),
    ...johto,
    {
      id: 'st-red',
      arc: 'Mt. Silver',
      region: 'Johto',
      title: 'Defeat Red',
      guidance: 'Climb Mt. Silver and challenge Red. Choose Continue after saving.',
      anchor: 'boss-red',
      done: red,
    },
    ...finaleSteps,
  ];
}

export interface StorySnapshot {
  milestones: ReturnType<typeof campaignStory>;
  schoolDone: boolean;
  shadowWins: number;
  rematchDone: boolean;
  hallCount?: number | null;
}
