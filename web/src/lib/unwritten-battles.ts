import { actOnePortrait } from './editorial-art';
import { esc } from './assets';
import { renderBossSpreadV2 } from './guide/editorial-bosses';
import type { V2RosterMon } from './guide/editorial-bosses';
import { renderRivalSpreadV2 } from './guide/editorial-rivals';
import { registerBattleEncounter } from './guide/battle-records';
import { buildUnwrittenTrainerMons } from './guide/regional-world';
import { _editorialScoutingCtx } from './guide/engine-renderers';
import { TRK } from './state.svelte';
import type { Difficulty, Starter } from './types';
import type { rivalBranches } from './unwritten-starters';
import { NUVEMA_STARTER, setNuvemaStarter } from './unwritten-starters';
import {
  act1TrainerId,
  actOneTrainerSlug,
  buildUnwrittenRosterMons,
  cleanUnwrittenDisplayName,
  getUnwrittenBossEditorial,
  getUnwrittenExtraBossMeta,
  getUnwrittenMoveMeta,
  getUnwrittenSpeciesMeta,
  trainerStats,
} from './unwritten-walkthrough';
import { unwrittenAdjustedLevel } from './level-caps-data';
import { ACT3_BOSS_BY_TID } from './unwritten-sync';
import type {
  UnwrittenBossMon,
  UnwrittenBossRoster,
  UnwrittenExtraBoss,
  UnwrittenGymBoss,
} from './unwritten-walkthrough';
import type { UnwrittenAct3BossData, UnwrittenAct3BossMeta } from './unwritten-act3';

export function rosterLabel(name: string) {
  const variant = /\(([^)]+)\)/.exec(name)?.[1];
  return variant && variant !== 'Rematch' ? (variant.split(' - ').at(-1) ?? variant) : cleanUnwrittenDisplayName(name);
}

function battleCard(key: string, canonicalKey = '') {
  const card = document.createElement('article');
  const label = document.createElement('label');
  label.className = 'trk-pill-lbl';
  const input = document.createElement('input');
  input.className = 'trk-cb';
  input.type = 'checkbox';
  input.dataset['trk'] = key;
  input.checked = Boolean(TRK[key] || (canonicalKey && TRK[canonicalKey]));
  label.append(input);
  card.append(label);
  return card;
}

export type ChapterBoss =
  | UnwrittenGymBoss
  | UnwrittenExtraBoss
  | { meta: UnwrittenAct3BossMeta; data: UnwrittenAct3BossData };

export function mountBattle(
  host: HTMLElement,
  boss: ChapterBoss,
  index: number,
  diff: Difficulty,
  starter: Starter,
  variants: ReturnType<typeof rivalBranches>,
) {
  const spread =
    'data' in boss ? actThreeSpread(boss.meta, boss.data, diff) : actOneSpread(boss, index, diff, variants);
  if (!spread) {
    return;
  }
  const card = battleCard(spread.key, spread.canonicalKey);
  const ctx = _editorialScoutingCtx(false, diff);
  if (spread.fallback) {
    card.className = 'sd-card';
    const { name, fallback, branches } = spread;
    renderRivalSpreadV2(
      card,
      {
        cardId: spread.id,
        rawTitle: name,
        displayTitle: name,
        bleedWord: name.toUpperCase(),
        kickerLead: spread.kicker,
        kickerSub: spread.location,
        subtitle: spread.location,
        storyHtml: esc(spread.note),
        bulletTexts: spread.quote ? [spread.quote] : [],
        tipText: spread.tip,
        winCondition: spread.winCondition,
        trainerSlugs: [spread.slug],
        allyTrainerSlug: null,
        isTagBattle: false,
        isDoubleOrMulti: false,
        isPlasmaGruntsOpponent: spread.plasma,
        allyTitle: '',
        enemyTitle: name,
        fallbackPortraitSrc: '',
        fallbackPortraits: [],
        allyFallbackPortraitSrc: '',
        starterGroup: 'data' in boss ? '' : NUVEMA_STARTER,
        hasStarterBranch: !!branches,
        isRivalMilestone: false,
        defaultTid: fallback.tid,
        branches: branches ?? { snivy: fallback, tepig: fallback, oshawott: fallback },
        staticMons: fallback.mons,
        staticGroups: [],
        playbookHtml: '',
      },
      'data' in boss ? ctx : { ...ctx, activeStarter: starter, setStarter: setNuvemaStarter },
    );
  } else {
    card.className = 'boss-spread milestone-page';
    renderBossSpreadV2(
      card,
      {
        ...spread.details,
        domRosters: spread.rosters,
        hydratedRosters: spread.rosters,
        lastHydratedReady: true,
      },
      ctx,
    );
  }
  host.replaceChildren(card);
  return card;
}

function actOneSpread(
  boss: UnwrittenGymBoss | UnwrittenExtraBoss,
  index: number,
  diff: Difficulty,
  variants: ReturnType<typeof rivalBranches>,
) {
  const roster = boss.rosters[index];
  const main = getUnwrittenBossEditorial(boss.id);
  const extra = getUnwrittenExtraBossMeta(boss.id);
  const meta = main ?? extra;
  if (!roster || !meta) {
    return;
  }
  const key = 'boss:' + boss.id;
  const note = 'note' in boss ? boss.note : boss.bw1Lesson;
  const name =
    main?.variantSlugs || boss.id === 'bw1_post_e4_rematch'
      ? cleanUnwrittenDisplayName(roster.trainerName)
      : meta.displayName;
  const slug = actOneTrainerSlug(boss.id, index, roster.trainerName);
  if (extra && (!boss.id.startsWith('bw1_post_') || ['bianca', 'cheren'].includes(slug))) {
    const branch = (team: UnwrittenBossRoster) => ({
      tid: team.tid === undefined ? '' : String(act1TrainerId(team.tid)),
      mons: buildUnwrittenRosterMons(team, diff),
    });
    const fallback = branch(roster);
    return {
      key,
      canonicalKey: '',
      id: boss.id,
      name,
      kicker: meta.kicker,
      location: meta.location,
      note,
      quote: meta.quote,
      tip: extra.tip,
      winCondition: extra.winCondition,
      slug: actOnePortrait(slug),
      plasma: false,
      fallback,
      branches: variants
        ? { snivy: branch(variants.snivy), tepig: branch(variants.tepig), oshawott: branch(variants.oshawott) }
        : null,
    };
  } else {
    const rosters = {
      easy: buildUnwrittenRosterMons(roster, 'easy'),
      normal: buildUnwrittenRosterMons(roster, 'normal'),
      challenge: buildUnwrittenRosterMons(roster, 'challenge'),
    };
    return {
      key,
      canonicalKey: '',
      rosters,
      details: {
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
        challengeCap: unwrittenAdjustedLevel(boss.cap, 'challenge'),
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
            const mon = getUnwrittenSpeciesMeta(c.species);
            return {
              personalIndex: String(mon?.i ?? ''),
              monKey: mon?.s ?? '',
              name: c.species,
              ability: c.ability,
              abilityKey: c.ability.toLowerCase().replaceAll(/[^a-z0-9]/g, ''),
              locationHtml: esc(c.location),
              moveChips: c.moves.map((move) => ({
                label: move,
                attrName: 'data-move-link' as const,
                attrVal: getUnwrittenMoveMeta(move)?.id ?? '',
              })),
              movesHtml: '',
              roleHtml: esc(c.role),
            };
          }),
        })),
      },
    };
  }
}

function buildAct3RosterMons(
  mons: ReadonlyArray<UnwrittenBossMon>,
  diff: Difficulty,
  tid: number,
): ReadonlyArray<V2RosterMon> {
  const total = mons.length;
  return mons.map((mon, idx) => {
    const meta = getUnwrittenSpeciesMeta(mon.species);
    const lv = diff === 'easy' ? Math.max(5, mon.level - 2) : mon.level;
    const types = meta?.t ?? ['Normal'];
    const typeSet = new Set(types.map((tp) => tp.toLowerCase()));
    const stats = meta ? trainerStats(meta.st, lv, mon.training[diff]) : [];
    const moves = mon.moves.map((mvName) => {
      const mMeta = getUnwrittenMoveMeta(mvName);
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

function registerActThreeBoss(
  tid: number,
  meta: UnwrittenAct3BossMeta,
  data: UnwrittenAct3BossData,
  mons: ReadonlyArray<UnwrittenBossMon>,
  trackKey: string,
): void {
  const role = data.kind === 'gym' ? 'Gym Leader' : 'Boss';
  const party = buildUnwrittenTrainerMons(tid, meta.displayName, role, 'SINGLE', mons);
  registerBattleEncounter(
    tid,
    {
      portrait: meta.trainerSlug,
      n: meta.displayName,
      loc: meta.location,
      p: 3,
      r: role,
      f: 'SINGLE',
      ch: meta.anchorId.startsWith('v3-sinnoh-') ? 'Sinnoh' : meta.anchorId.startsWith('v3-kanto-') ? 'Kanto' : 'Act 3',
      trackKey,
      a: meta.anchorId,
      loadouts: mons.flatMap((m) => [m.species, m.item, m.ability, ...m.moves]).join(' '),
      k: party.map((_, idx) => `${tid}:${idx}`),
    },
    party,
  );
}

function actThreeSpread(meta: UnwrittenAct3BossMeta, data: UnwrittenAct3BossData, diff: Difficulty) {
  const syncEntry = ACT3_BOSS_BY_TID.get(data.tid);
  const key = 'boss:v3a3_' + data.tid;
  const canonicalKey = syncEntry?.canonicalSlug ? 'boss:' + syncEntry.canonicalSlug : '';
  registerActThreeBoss(data.tid, meta, data, data.mons, key);
  if (data.chalTid && data.chalTid !== data.tid) {
    registerActThreeBoss(data.chalTid, meta, data, data.challengeMons ?? data.mons, key);
  }
  if (data.kind !== 'gym' && data.tid !== 1249 && data.tid !== 1207) {
    const challenge = diff === 'challenge';
    const mons = buildAct3RosterMons(
      challenge ? (data.challengeMons ?? data.mons) : data.mons,
      diff,
      challenge ? (data.chalTid ?? data.tid) : data.tid,
    );
    return {
      key,
      canonicalKey,
      id: meta.anchorId,
      name: meta.displayName,
      kicker: meta.kicker,
      location: meta.location,
      note: meta.storyDeck,
      quote: meta.quote,
      tip: meta.tip,
      winCondition: '',
      slug: meta.trainerSlug,
      plasma: meta.trainerSlug.includes('plasma'),
      fallback: { tid: String(data.tid), mons },
      branches: null,
    };
  }
  const rosters = {
    normal: buildAct3RosterMons(data.mons, 'normal', data.tid),
    easy: buildAct3RosterMons(data.mons, 'easy', data.tid),
    challenge: buildAct3RosterMons(data.challengeMons ?? data.mons, 'challenge', data.chalTid ?? data.tid),
  };
  return {
    key,
    canonicalKey,
    rosters,
    details: {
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
    },
  };
}
