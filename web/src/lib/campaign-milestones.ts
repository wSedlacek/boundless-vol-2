import type { StoryMilestone } from './save-flags';
import { STORY_MILESTONES, hasDefeatedRed } from './save-flags';
import type { GuideEdition } from './state.svelte';
import type { Vol3SaveSummary } from './profile/save-parser';
import { ACT_ONE_STORY_CHAPTERS } from './act-one-index';
import { ACT_THREE_CHAPTERS } from './act-three-index';
import { ACT3_MAINLAND_BADGE_BITS, VOL3_WORK_CAMPAIGN_STAGE } from './vol3-sync';

export function campaignStory(
  context: Parameters<StoryMilestone['isDone']>[0],
  edition: GuideEdition,
  badges: readonly { earned: boolean }[],
  save: Pick<Vol3SaveSummary, 'era' | 'bw1Completed' | 'irisCleared' | 'campaignStage'> | null | undefined,
  tracker: Readonly<Record<string, number | boolean>>,
) {
  const later = STORY_MILESTONES.map(({ isDone, ...entry }) => ({ ...entry, done: isDone(context) }));
  if (edition === 'vol2') {
    return later;
  }
  const iris = Boolean(save?.irisCleared || context.firstLeague || tracker['boss:iris']);
  const act1Done = Boolean(save?.bw1Completed || tracker['boss:bw1_climax_ghetsis']);
  const stage = Math.max(save?.campaignStage ?? 0, Number(context.workVars[VOL3_WORK_CAMPAIGN_STAGE] ?? 0));
  const act1Story = ACT_ONE_STORY_CHAPTERS.map((ch, index) => ({
    id: ch.id,
    anchor: ch.id,
    region: 'Act I · Unova',
    arc: ch.code,
    title: ch.title,
    guidance: ch.guidance,
    done: act1Done || (save?.era !== 'bw2' && index < 7 && Boolean(badges[index]?.earned)),
  }));
  const act2Story = later
    .filter((m) => m.region === 'Unova' && m.id !== 'st-uleague')
    .map((m) => ({
      ...m,
      region: 'Act II · Unova',
      done: iris || stage >= 3 || (save?.era !== 'bw1' && m.done),
      guidance:
        m.id === 'st-plasma'
          ? 'Board the Plasma Frigate and face Kyurem and Ghetsis in Giant Chasm to trigger the Fracture and launch Act III.'
          : m.guidance,
    }));
  const act3Story = ACT_THREE_CHAPTERS.map((ch, index) => ({
    id: ch.id,
    anchor: ch.id,
    region: 'Act III · Johto',
    arc: ch.code,
    title: ch.title,
    guidance: ch.guidance,
    done:
      index === 0
        ? context.johtoBadgeMask !== 0 ||
          stage >= 4 ||
          context.activeFlags.has(0x3e_47) ||
          context.activeFlags.has(0x3e_21) ||
          context.activeFlags.has(0x3e_2c)
        : index === 8
          ? stage >= 6 || (Boolean(context.johtoBadgeMask & 0x80) && context.activeFlags.has(0x3e_3c))
          : index > 0 && index < 8
            ? Boolean(context.johtoBadgeMask & (1 << (ACT3_MAINLAND_BADGE_BITS[index - 1] ?? 0)))
            : false,
  }));
  const act3League = later
    .filter((m) => m.region === 'Johto' && m.anchor === 'ch-13')
    .map((m) => ({
      ...m,
      region: 'Post-Game · Act III',
    }));
  const red = hasDefeatedRed(context.activeFlags);
  const irisStep = later
    .filter((m) => m.id === 'st-uleague')
    .map((m) => ({
      ...m,
      region: 'Post-Game · Act II',
      anchor: 'boss-shauntal',
      title: 'Unova League & Champion Iris',
      guidance: 'Clear Route 23, Victory Road, the Unova Elite Four, and Champion Iris at Cap 67.',
      done: iris,
    }));
  const act2Postgame = later
    .filter((m) => m.region === 'Postgame')
    .map((m) =>
      m.id === 'st-ncastle'
        ? {
            ...m,
            region: 'Post-Game · Act II',
            title: 'Explore N’s Castle & Dragonspiral',
            guidance: 'Return to Victory Road and follow N into the ruins, then sweep eastern Unova.',
            done: iris && (context.workVars[16_660] ?? 0) >= 2,
          }
        : {
            ...m,
            region: 'Post-Game · Act II',
            title: 'Challenge the Unova League again',
            guidance: 'Return to the League for the rematch with Champion Iris.',
            anchor: 'ch-10',
            done: iris && context.rematchComplete,
          },
    );
  const act1Postgame = [
    {
      id: 'st-bw1-alder',
      arc: 'Past · Cap 75',
      region: 'Post-Game · Act I',
      title: 'Eastern Unova & Champion Alder',
      guidance:
        'Claim Looker’s Super Rod in Nuvema Town, explore Routes 11 to 15, and defeat Champion Alder at Cap 75.',
      anchor: 'v3-ch-9',
      done: Boolean(tracker['boss:bw1_post_alder']),
    },
  ];
  const redStep = {
    id: 'st-red',
    arc: 'Mt. Silver',
    region: 'Post-Game · Act III',
    title: 'Mt. Silver & Red',
    guidance: 'Ascend Mt. Silver after Indigo Plateau and challenge Red at Cap 95.',
    anchor: 'boss-red',
    done: red,
  };
  return [
    ...act1Story,
    ...act2Story,
    ...act3Story,
    ...irisStep,
    ...act2Postgame,
    ...act1Postgame,
    ...act3League,
    redStep,
  ];
}

export interface StorySnapshot {
  milestones: ReturnType<typeof campaignStory>;
  schoolDone: boolean;
  shadowWins: number;
  rematchDone: boolean;
  hallCount?: number | null;
}
