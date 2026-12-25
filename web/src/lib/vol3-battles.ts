import { actOnePortrait } from './editorial-art';
import { esc } from './assets';
import { renderBossSpreadV2 } from './guide/editorial-bosses';
import type { V2RosterMon } from './guide/editorial-bosses';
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
  trainerStats,
} from './vol3-walkthrough';
import { vol3AdjustedLevel } from './level-caps-data';
import { ACT3_BOSS_BY_TID } from './vol3-sync';
import type { Vol3BossMon, Vol3BossRoster, Vol3ExtraBoss, Vol3GymBoss } from './vol3-walkthrough';
import type { Vol3Act3BossData, Vol3Act3BossMeta } from './vol3-act3';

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

function buildAct3RosterMons(
  mons: ReadonlyArray<Vol3BossMon>,
  diff: Difficulty,
  tid: number,
): ReadonlyArray<V2RosterMon> {
  const total = mons.length;
  return mons.map((mon, idx) => {
    const meta = getVol3SpeciesMeta(mon.species);
    const lv = diff === 'easy' ? Math.max(5, mon.level - 2) : mon.level;
    const types = meta?.t ?? ['Normal'];
    const typeSet = new Set(types.map((tp) => tp.toLowerCase()));
    const stats = meta ? trainerStats(meta.st, lv, mon.training[diff]) : [];
    const moves = mon.moves.map((mvName) => {
      const mMeta = getVol3MoveMeta(mvName);
      const mvType = mMeta?.t ?? 'Normal';
      return {
        id: mMeta?.id ?? '',
        name: mvName,
        type: mvType,
        power: mMeta && mMeta.bp > 0 ? String(mMeta.bp) : '-',
        stab: mMeta?.c !== 'STA' && typeSet.has(mvType.toLowerCase()),
        cat: mMeta?.c ?? '',
        priority: mMeta?.priority ?? 0,
      };
    });
    const abKey = (mon.ability ?? '').toLowerCase().replaceAll(/[^a-z0-9]/g, '');
    return {
      trMonKey: `${tid}:${idx}`,
      slotIdx: idx,
      personalIndex: meta?.i ?? 0,
      nationalDex: meta?.d ?? 0,
      monKey: meta?.s ?? '',
      name: mon.species,
      lv,
      lvBase: mon.level,
      lvTid: '',
      lvDelta: 0,
      types,
      ability: mon.ability ?? '',
      abilityKey: abKey,
      item: mon.item !== 'None' ? mon.item : '',
      itemKey: mon.item !== 'None' ? mon.itemKey : '',
      stats,
      moves,
      isLead: idx === 0,
      isAce: idx === total - 1,
    };
  });
}

export function mountAct3Battle(host: HTMLElement, meta: Vol3Act3BossMeta, data: Vol3Act3BossData, diff: Difficulty) {
  const card = document.createElement('article');
  const label = document.createElement('label');
  label.className = 'trk-pill-lbl';
  const input = document.createElement('input');
  input.className = 'trk-cb';
  input.type = 'checkbox';
  const syncEntry = ACT3_BOSS_BY_TID.get(data.tid);
  const key = 'boss:v3a3_' + data.tid;
  const canonicalKey = syncEntry?.canonicalSlug ? 'boss:' + syncEntry.canonicalSlug : '';
  input.dataset['trk'] = key;
  input.checked = Boolean(TRK[key] || (canonicalKey && TRK[canonicalKey]));
  label.append(input);
  card.append(label);
  const ctx = _editorialScoutingCtx(false, diff);

  const normalMons = buildAct3RosterMons(data.mons, 'normal', data.tid);
  const easyMons = buildAct3RosterMons(data.mons, 'easy', data.tid);
  const chalSource = data.challengeMons ?? data.mons;
  const chalTid = data.chalTid ?? data.tid;
  const challengeMons = buildAct3RosterMons(chalSource, 'challenge', chalTid);

  if (data.kind === 'gym' || data.tid === 1249 || data.tid === 1207) {
    card.className = 'boss-spread milestone-page';
    const rosters = { easy: easyMons, normal: normalMons, challenge: challengeMons };
    renderBossSpreadV2(
      card,
      {
        rosterAdvice: true,
        bossId: meta.anchorId,
        bossSlug: syncEntry?.canonicalSlug ?? meta.anchorId,
        name: meta.displayName,
        subtitle: meta.location,
        location: meta.location,
        kicker: meta.kicker,
        badgeName: meta.badgeName ?? data.badge,
        typeLabel: meta.typeLabel,
        gymAccent: meta.gymAccent,
        trainerSlug: meta.trainerSlug,
        primaryTid: String(data.tid),
        chalTid: data.chalTid ? String(data.chalTid) : '',
        easyTid: '',
        normalCap: data.cap,
        challengeCap: data.cap,
        easyCap: 0,
        rewardHtml: esc(meta.rewardText ?? ''),
        quote: meta.quote ?? '',
        storyDeckHtml: esc(meta.storyDeck),
        storyExtraHtml: esc(meta.tip),
        arenaBriefHtml: esc(meta.arenaBrief ?? ''),
        dossierFullHtml: meta.dossierLore ? `<p>${esc(meta.dossierLore)}</p>` : '',
        plans: [],
        domRosters: rosters,
        hydratedRosters: rosters,
        lastHydratedReady: true,
      },
      ctx,
    );
  } else {
    card.className = 'sd-card';
    const activeMons = { easy: easyMons, normal: normalMons, challenge: challengeMons }[diff];
    const branch = { tid: String(data.tid), mons: activeMons };
    renderRivalSpreadV2(
      card,
      {
        cardId: meta.anchorId,
        rawTitle: meta.displayName,
        displayTitle: meta.displayName,
        bleedWord: meta.displayName.toUpperCase(),
        kickerLead: meta.kicker,
        kickerSub: meta.location,
        subtitle: meta.location,
        storyHtml: esc(meta.storyDeck),
        bulletTexts: meta.quote ? [meta.quote] : [],
        tipText: meta.tip,
        winCondition: '',
        trainerSlugs: [meta.trainerSlug],
        allyTrainerSlug: null,
        isTagBattle: false,
        isDoubleOrMulti: false,
        isPlasmaGruntsOpponent: meta.trainerSlug.includes('plasma'),
        allyTitle: '',
        enemyTitle: meta.displayName,
        fallbackPortraitSrc: '',
        fallbackPortraits: [],
        allyFallbackPortraitSrc: '',
        starterGroup: '',
        hasStarterBranch: false,
        isRivalMilestone: false,
        defaultTid: String(data.tid),
        branches: { snivy: branch, tepig: branch, oshawott: branch },
        staticMons: activeMons,
        staticGroups: [],
        playbookHtml: '',
      },
      ctx,
    );
  }
  host.replaceChildren(card);
  return card;
}
