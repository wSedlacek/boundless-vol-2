import { actOnePortrait } from './editorial-art';
import { esc } from './assets';
import { renderBossSpreadV2 } from './guide/editorial-bosses';
import { renderRivalSpreadV2 } from './guide/editorial-rivals';
import { _editorialScoutingCtx } from './guide/engine-renderers';
import { TRK } from './state.svelte';
import type { Difficulty, Starter } from './types';
import type { rivalBranches } from './vol3-starters';
import { NUVEMA_STARTER, setNuvemaStarter } from './vol3-starters';
import {
  act1TrainerId,
  actOneTrainerSlug,
  buildVol3RosterMons,
  cleanVol3DisplayName,
  getVol3BossEditorial,
  getVol3ExtraBossMeta,
  getVol3MoveMeta,
  getVol3SpeciesMeta,
} from './vol3-walkthrough';
import { vol3AdjustedLevel } from './level-caps-data';
import type { Vol3BossRoster, Vol3ExtraBoss, Vol3GymBoss } from './vol3-walkthrough';

export function rosterLabel(name: string) {
  const variant = /\(([^)]+)\)/.exec(name)?.[1];
  return variant && variant !== 'Rematch' ? (variant.split(' - ').at(-1) ?? variant) : cleanVol3DisplayName(name);
}

export function mountBattle(
  host: HTMLElement,
  boss: Vol3GymBoss | Vol3ExtraBoss,
  index: number,
  diff: Difficulty,
  starter: Starter,
  variants: ReturnType<typeof rivalBranches>,
) {
  const roster = boss.rosters[index];
  const main = getVol3BossEditorial(boss.id);
  const extra = getVol3ExtraBossMeta(boss.id);
  const meta = main ?? extra;
  if (!roster || !meta) {
    return;
  }
  const card = document.createElement('article');
  const label = document.createElement('label');
  label.className = 'trk-pill-lbl';
  const input = document.createElement('input');
  input.className = 'trk-cb';
  input.type = 'checkbox';
  const key = 'boss:' + boss.id;
  input.dataset['trk'] = key;
  input.checked = !!TRK[key];
  label.append(input);
  card.append(label);
  const ctx = _editorialScoutingCtx(false, diff);
  const note = 'note' in boss ? boss.note : boss.bw1Lesson;
  const name =
    main?.variantSlugs || boss.id === 'bw1_post_e4_rematch'
      ? cleanVol3DisplayName(roster.trainerName)
      : meta.displayName;
  const slug = actOneTrainerSlug(boss.id, index, roster.trainerName);
  if (extra && (!boss.id.startsWith('bw1_post_') || ['bianca', 'cheren'].includes(slug))) {
    card.className = 'sd-card';
    const branch = (team: Vol3BossRoster) => ({
      tid: team.tid === undefined ? '' : String(act1TrainerId(team.tid)),
      mons: buildVol3RosterMons(team, diff),
    });
    const fallback = branch(roster);
    renderRivalSpreadV2(
      card,
      {
        cardId: boss.id,
        rawTitle: name,
        displayTitle: name,
        bleedWord: name.toUpperCase(),
        kickerLead: meta.kicker,
        kickerSub: meta.location,
        subtitle: meta.location,
        storyHtml: esc(note),
        bulletTexts: meta.quote ? [meta.quote] : [],
        tipText: extra.tip,
        winCondition: extra.winCondition,
        trainerSlugs: [actOnePortrait(slug)],
        allyTrainerSlug: null,
        isTagBattle: false,
        isDoubleOrMulti: false,
        isPlasmaGruntsOpponent: false,
        allyTitle: '',
        enemyTitle: name,
        fallbackPortraitSrc: '',
        fallbackPortraits: [],
        allyFallbackPortraitSrc: '',
        starterGroup: NUVEMA_STARTER,
        hasStarterBranch: !!variants,
        isRivalMilestone: false,
        defaultTid: fallback.tid,
        branches: variants
          ? {
              snivy: branch(variants.snivy),
              tepig: branch(variants.tepig),
              oshawott: branch(variants.oshawott),
            }
          : { snivy: fallback, tepig: fallback, oshawott: fallback },
        staticMons: fallback.mons,
        staticGroups: [],
        playbookHtml: '',
      },
      { ...ctx, activeStarter: starter, setStarter: setNuvemaStarter },
    );
  } else {
    card.className = 'boss-spread milestone-page';
    const rosters = {
      easy: buildVol3RosterMons(roster, 'easy'),
      normal: buildVol3RosterMons(roster, 'normal'),
      challenge: buildVol3RosterMons(roster, 'challenge'),
    };
    renderBossSpreadV2(
      card,
      {
        bossId: boss.id,
        bossSlug: boss.id,
        name,
        subtitle: meta.location,
        location: meta.location,
        kicker: meta.kicker,
        badgeName: main?.badgeName ?? '',
        typeLabel: main?.typeLabel ?? meta.gymAccent,
        gymAccent: meta.gymAccent,
        trainerSlug: actOnePortrait(slug),
        primaryTid: roster.tid === undefined ? '' : String(act1TrainerId(roster.tid)),
        chalTid: '',
        easyTid: '',
        normalCap: boss.cap,
        challengeCap: vol3AdjustedLevel(boss.cap, 'challenge'),
        easyCap: 0,
        rewardHtml: esc(main?.rewardText),
        quote: meta.quote,
        storyDeckHtml: esc(main?.storyDeck ?? note),
        storyExtraHtml: esc(main?.gymPuzzleNote ?? extra?.tip),
        arenaBriefHtml: esc(main?.arenaBrief),
        dossierFullHtml: esc(main?.dossierLore),
        plans: (main?.plans ?? []).map((plan) => ({
          title: plan.title,
          tag: plan.tag,
          sections: [
            { kicker: 'Prep', html: esc(plan.prep) },
            { kicker: 'Gameplan', html: esc(plan.gameplan) },
          ],
          counters: plan.counters.map((c) => {
            const mon = getVol3SpeciesMeta(c.species);
            return {
              personalIndex: String(mon?.i ?? ''),
              monKey: mon?.s ?? '',
              name: c.species,
              ability: c.ability,
              abilityKey: c.ability.toLowerCase().replaceAll(/[^a-z0-9]/g, ''),
              locationHtml: esc(c.location),
              moveChips: c.moves.map((move) => ({
                label: move,
                attrName: 'data-move-link',
                attrVal: getVol3MoveMeta(move)?.id ?? '',
              })),
              movesHtml: '',
              roleHtml: esc(c.role),
            };
          }),
        })),
        domRosters: rosters,
        hydratedRosters: rosters,
        lastHydratedReady: true,
      },
      ctx,
    );
  }
  host.replaceChildren(card);
  return card;
}
