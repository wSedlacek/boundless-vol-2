import { writeStored } from '../storage';
import { campaignBadgeCounts, badgeBreakdown } from './campaign-badges';
import { badgeProgress, campaignBadgeMasks } from '../components/guide/badges';
import { trainerProgressEntry, trainerDetails } from '../guide/battle-records';
import { scrollBehavior } from '../guide-motion';
import { profileChecks } from '../profile-controls.svelte';
import { advanceShadowTracker, evaluateSpecialRules } from '../save-flags';
import { updateLiveZone } from '../live-location';
import { setNuvemaStarter } from '../unwritten-starters';
import { evaluateUnwrittenProgress, resolveUnwrittenTrainerSync } from '../unwritten-sync';
import type { LiveBattleState } from './save-parser';
import { ALL_PANELS, LS_AF_KEY, getEl, popcount, trainerKey, recordJournal } from './dom-helpers';
import type { ProfileRuntimeCtx, SaveSyncController, SyncedProfileInput } from './dom-helpers';

export function createSaveSyncController(ctx: ProfileRuntimeCtx): SaveSyncController {
  const {
    PF_DATA,
    TRK,
    saveTrk,
    updateTrackerBtn,
    syncTrkRoot,
    openTrainerModal,
    scrollToAnchor,
    setDifficulty,
    setStarter,
    getTrainers,
  } = ctx.deps;
  const PF = ctx.pf;
  const DEX_BY_SF = ctx.dexBySf;
  const DEX_BASE_BY_NATIONAL_DEX = ctx.dexBaseByNationalDex;

  function pfCommitTrkUpdates(addedKeys: Array<string>): void {
    if (!addedKeys || addedKeys.length === 0) {
      return;
    }
    ctx.addLsSessionSynced(addedKeys.length);
    if (typeof saveTrk === 'function') {
      saveTrk();
    }
    syncTrkRoot(document);
    if (typeof updateTrackerBtn === 'function') {
      updateTrackerBtn();
    }
    ctx.team.pfUpdateLiveBar();
  }

  function pfMarkTrk(
    key: string,
    label: string | undefined,
    newlyAdded: Array<string>,
    newlyLabels?: Array<string>,
  ): boolean {
    if (!key || TRK[key]) {
      return false;
    }
    TRK[key] = 1;
    newlyAdded.push(key);
    if (label && newlyLabels && !newlyLabels.includes(label)) {
      newlyLabels.push(label);
    }
    return true;
  }

  function pfMarkPairList(
    pairs: ReadonlyArray<readonly [string, string] | string> | undefined,
    newlyAdded: Array<string>,
    newlyLabels?: Array<string>,
  ): number {
    if (!Array.isArray(pairs)) {
      return 0;
    }
    let n = 0;
    for (const pair of pairs) {
      if (Array.isArray(pair) && pair[0] && pfMarkTrk(pair[0], pair[1], newlyAdded, newlyLabels)) {
        n++;
      }
    }
    return n;
  }

  function pfEvalWorkVar(
    varId: string | number,
    val: number,
    newlyAdded: Array<string>,
    newlyLabels?: Array<string>,
  ): number {
    const sync = PF_DATA.sync || {};
    const rules = (sync.varToTrk || {})[String(varId)];
    if (!Array.isArray(rules)) {
      return 0;
    }
    let n = 0;
    const numVal = Number(val || 0);
    for (const rule of rules) {
      if (rule && numVal >= Number(rule[0]) && pfMarkTrk(rule[1], rule[2], newlyAdded, newlyLabels)) {
        n++;
      }
    }
    return n;
  }

  function pfMarkStarterChosen(
    starterVal: string | null | undefined,
    newlyAdded: Array<string>,
    newlyLabels?: Array<string>,
  ): void {
    if (!starterVal || starterVal === 'none') {
      return;
    }
    const sync = PF_DATA.sync || {};
    pfMarkPairList(sync.starterTrk || [], newlyAdded, newlyLabels);
    if (['snivy', 'tepig', 'oshawott'].includes(starterVal)) {
      const card = document.querySelector('.gift-choice-card[data-choice-group="unova-starter"]');
      if (
        card &&
        typeof window.applyGiftChoice === 'function' &&
        (!window.GIFT_CHOICES || window.GIFT_CHOICES['unova-starter'] !== starterVal)
      ) {
        window.applyGiftChoice(card, starterVal, true);
      }
    }
  }

  function hasBossTrk(slug: string): boolean {
    return Boolean(TRK['boss:' + slug]);
  }

  function pfSyncChapterObjectives(newlyAdded: Array<string>, newlyLabels?: Array<string>): void {
    if (PF.unwritten) {
      for (const [tk, lbl] of evaluateUnwrittenProgress({
        unwritten: PF.unwritten,
        activeFlags: ctx.indexSets.flags,
        workVars: PF.workVars || {},
        trainerWins: ctx.indexSets.trainerWins,
        visitedZones: ctx.indexSets.visitedZones,
        zoneId: PF.zoneId,
        johtoBadgeMask: PF.johtoBadgeMask || 0,
        ownedItemIds: ctx.indexSets.ownedItems,
        caughtIds: ctx.indexSets.caught,
      })) {
        pfMarkTrk(tk, lbl, newlyAdded, newlyLabels);
      }
      if (PF.unwritten.era === 'bw1') {
        return;
      }
    }
    const uMask = PF.unovaBadgeMask || 0;
    const uCnt = popcount(uMask);
    const curZone = PF.zoneId === null || PF.zoneId === undefined ? null : Number(PF.zoneId);
    const visitedZones = ctx.indexSets.visitedZones;
    const hasZ = (...zids: Array<number>): boolean => zids.some((z) => z === curZone || visitedZones.has(z));
    const wins = ctx.indexSets.trainerWins;
    const rules: ReadonlyArray<readonly [string, string, boolean]> = [
      ['obj:ch-1:0', 'Ch. 1 Starter & Route 19', Boolean(PF.starter || hasBossTrk('hugh-1') || uMask & 1)],
      ['obj:ch-1:1', 'Ch. 1 Floccesy Ranch & Route 20', Boolean(hasZ(445, 446) || hasBossTrk('hugh-2') || uMask & 1)],
      ['obj:ch-1:2', 'Ch. 1 Basic Badge (Cheren)', Boolean(uMask & 1 || hasBossTrk('cheren'))],
      ['obj:ch-2:0', 'Ch. 2 Virbank City Arrival', Boolean(hasZ(448) || uMask & 2)],
      ['obj:ch-2:1', 'Ch. 2 Virbank Complex', Boolean(hasZ(456, 457) || uMask & 2)],
      ['obj:ch-2:2', 'Ch. 2 Toxic Badge (Roxie)', Boolean(uMask & 2 || hasBossTrk('roxie'))],
      ['obj:ch-3:0', 'Ch. 3 Castelia Sewers', Boolean(hasZ(501) || uMask & 4)],
      ['obj:ch-3:1', 'Ch. 3 Relic Passage', Boolean(hasZ(510, 511, 512) || uMask & 4)],
      ['obj:ch-3:2', 'Ch. 3 Insect Badge (Burgh)', Boolean(uMask & 4 || hasBossTrk('burgh'))],
      ['obj:ch-4:0', 'Ch. 4 Route 4 & Desert Resort', Boolean(wins.has(593) || hasZ(327, 328, 223) || uMask & 8)],
      ['obj:ch-4:1', 'Ch. 4 Nimbasa City', Boolean(hasZ(76, 77) || uMask & 8)],
      ['obj:ch-4:2', 'Ch. 4 Bolt Badge (Elesa)', Boolean(uMask & 8 || hasBossTrk('elesa'))],
      ['obj:ch-5:0', 'Ch. 5 Route 5 & Lostlorn Forest', Boolean(hasZ(329, 385) || uMask & 16)],
      ['obj:ch-5:1', 'Ch. 5 Driftveil & Rival Hugh', Boolean(hasBossTrk('hugh-3') || uMask & 16)],
      ['obj:ch-5:2', 'Ch. 5 Quake Badge (Clay)', Boolean(uMask & 16 || hasBossTrk('clay'))],
      ['obj:ch-6:0', 'Ch. 6 Chargestone Cave', Boolean(hasZ(197, 198, 199) || uMask & 32)],
      ['obj:ch-6:1', 'Ch. 6 Mistralton City', Boolean(hasZ(114) || uMask & 32)],
      ['obj:ch-6:2', 'Ch. 6 Jet Badge (Skyla)', Boolean(uMask & 32 || hasBossTrk('skyla'))],
      ['obj:ch-7:0', 'Ch. 7 Reversal Mountain & Undella', Boolean(hasZ(527, 528, 130, 355, 357) || uMask & 64)],
      ['obj:ch-7:1', 'Ch. 7 Opelucid City', Boolean(hasZ(139) || uMask & 64)],
      ['obj:ch-7:2', 'Ch. 7 Legend Badge (Drayden)', Boolean(uMask & 64 || hasBossTrk('drayden'))],
      ['obj:ch-8:0', 'Ch. 8 Seaside Cave', Boolean(hasZ(541, 542) || uMask & 128)],
      ['obj:ch-8:1', 'Ch. 8 Wave Badge (Marlon)', Boolean(uMask & 128 || hasBossTrk('marlon'))],
      ['obj:ch-8:2', 'Ch. 8 Plasma Frigate', Boolean(hasBossTrk('colress') || PF.firstLeague)],
      ['obj:ch-9:0', 'Ch. 9 Colress & Ghetsis', Boolean(hasBossTrk('ghetsis') || PF.firstLeague)],
      ['obj:ch-9:1', 'Ch. 9 Pokémon League', Boolean(hasZ(147) || PF.firstLeague)],
      [
        'obj:ch-9:2',
        'Ch. 9 Unova Champion Iris',
        Boolean(PF.firstLeague || hasBossTrk('iris') || (uCnt >= 8 && hasBossTrk('iris'))),
      ],
    ];
    for (const [k, lbl, ok] of rules) {
      if (ok) {
        pfMarkTrk(k, lbl, newlyAdded, newlyLabels);
      }
    }
  }

  function pfSyncStoryEventsFromProgress(newlyAdded: Array<string>, newlyLabels?: Array<string>): void {
    const sync = PF_DATA.sync || {};
    const evMeta = sync.evMeta || [];
    if (PF.unwritten?.era === 'bw1') {
      return;
    }
    const uMask = PF.unovaBadgeMask || 0;
    const jMask = PF.johtoBadgeMask || 0;
    for (const row of evMeta) {
      const [trk, , chNum, title] = row;
      if (TRK[trk]) {
        continue;
      }
      // Unova Ch. 1..8 cleared when that chapter's Gym Badge is earned; Ch. 9 cleared when Unova League beaten
      let done = false;
      if (chNum >= 1 && chNum <= 8 && uMask & (1 << (chNum - 1))) {
        done = true;
      } else if (chNum === 9 && PF.firstLeague) {
        done = true;
      } else if (chNum === 11 && (jMask & 0x07) === 0x07) {
        done = true;
      } else if (chNum === 12 && (jMask & 0xff) === 0xff) {
        done = true;
      } else if (chNum === 13 && PF.johtoLeague) {
        done = true;
      }
      if (done) {
        pfMarkTrk(trk, title, newlyAdded, newlyLabels);
      }
    }
    const curZone = PF.zoneId === null || PF.zoneId === undefined ? null : Number(PF.zoneId);
    if (!TRK['ev:490:E1'] && (curZone === 490 || ctx.indexSets.visitedZones.has(490) || Boolean(uMask & 8))) {
      pfMarkTrk('ev:490:E1', 'Join Avenue Grand Opening', newlyAdded, newlyLabels);
    }
  }

  function pfSyncAutoFollowUi(): void {
    const lsAutoFollow = ctx.getLsAutoFollow();
    profileChecks['ls-autofollow-cb'] = Boolean(lsAutoFollow);
    const btn = getEl('ls-af-btn');
    if (btn) {
      btn.classList.toggle('ls-af-on', Boolean(lsAutoFollow));
      btn.setAttribute('aria-pressed', String(lsAutoFollow));
      const lbl = btn.querySelector('.follow-label');
      if (lbl) {
        lbl.textContent = lsAutoFollow ? 'Auto-Follow: ON' : 'Auto-Follow: OFF';
      }
    }
  }

  window.lsSetAutoFollow = function lsSetAutoFollow(on: boolean): void {
    const nextOn = Boolean(on);
    ctx.setLsAutoFollow(nextOn);
    writeStored(LS_AF_KEY, nextOn ? '1' : '0');
    pfSyncAutoFollowUi();
  };

  window.lsToggleAutoFollow = function lsToggleAutoFollow(): void {
    window.lsSetAutoFollow?.(!ctx.getLsAutoFollow());
    ctx.pfToast(
      ctx.getLsAutoFollow() ? 'Auto-Follow ON  -  battles & zones will auto-scroll' : 'Auto-Follow OFF',
      'info',
    );
  };

  function pfScrollToGuideAnchor(anchorId: string, flashClass?: string, extraElId?: string): boolean {
    if (!anchorId) {
      return false;
    }
    const clean = String(anchorId).replace(/^#/, '');
    const curView = document.documentElement.dataset['view'] || 'guide';
    if (curView !== 'guide') {
      scrollToAnchor(clean, { behavior: scrollBehavior(), flashClass: flashClass || 'ls-battle-hi' });
      setTimeout(() => {
        const targetEl = (extraElId ? getEl(extraElId) : null) || getEl(clean);
        if (targetEl && flashClass) {
          targetEl.classList.remove(flashClass);
          void targetEl.offsetWidth;
          targetEl.classList.add(flashClass);
          setTimeout(() => {
            targetEl.classList.remove(flashClass);
          }, 1900);
        }
      }, 260);
      return true;
    }
    const ok = scrollToAnchor(clean, { behavior: scrollBehavior(), flashClass: flashClass || 'ls-battle-hi' });
    if (extraElId && extraElId !== clean) {
      setTimeout(() => {
        const sub = getEl(extraElId);
        if (sub && flashClass) {
          sub.classList.remove(flashClass);
          void sub.offsetWidth;
          sub.classList.add(flashClass);
          setTimeout(() => {
            sub.classList.remove(flashClass);
          }, 1900);
        }
      }, 120);
    }
    return ok;
  }

  function pfScrollToActiveBattle(battleMsg: LiveBattleState | null | undefined, force?: boolean): boolean {
    if (!battleMsg) {
      return false;
    }
    if (!force && !ctx.getLsAutoFollow()) {
      return false;
    }
    const sync = PF_DATA.sync || {};
    const zones = PF_DATA.zones || {};
    if (battleMsg.kind === 'trainer' && Array.isArray(battleMsg.trainers) && battleMsg.trainers[0]) {
      const tid = Number(battleMsg.trainers[0]);
      const v3Tr = PF.unwritten ? resolveUnwrittenTrainerSync(tid) : null;
      const bossInfo = (sync.tidToBoss || {})[String(tid)];
      const tr = trainerDetails(String(tid));
      const name = v3Tr?.label || bossInfo?.[1] || tr?.n || `Trainer #${tid}`;
      const zoneAnchor =
        battleMsg.zoneId === null || battleMsg.zoneId === undefined ? '' : zones[String(battleMsg.zoneId)]?.[1] || '';
      const targetAnchor = v3Tr?.anchorId || bossInfo?.[2] || tr?.a || (tr?.z ? `zone-${tr.z}` : zoneAnchor);
      if (targetAnchor) {
        pfScrollToGuideAnchor(targetAnchor, 'ls-battle-hi', `tr-${tid}`);
        ctx.pfToast(`Battle vs ${name}  -  scrolled to guide!`, 'info');
        return true;
      }
      if (tr) {
        openTrainerModal(tid);
        ctx.pfToast(`Battle vs ${name}  -  opened battle scout!`, 'info');
        return true;
      }
    } else if (battleMsg.kind === 'wild' && Array.isArray(battleMsg.opponents) && battleMsg.opponents[0]) {
      const opp = battleMsg.opponents[0];
      const dexMon = ctx.dexLookup(opp.species, opp.form || 0);
      const zid = battleMsg.zoneId === null || battleMsg.zoneId === undefined ? PF.zoneId : battleMsg.zoneId;
      const zInfo = zid === null || zid === undefined ? null : zones[String(zid)];
      if ((document.documentElement.dataset['view'] || 'guide') === 'guide' && dexMon) {
        const zEl = zInfo?.[1] ? getEl(zInfo[1]) : null;
        const chip = zEl ? zEl.querySelector<HTMLElement>(`[data-dex="${dexMon.i}"]`) : null;
        if (chip) {
          chip.classList.remove('ls-wild-hi');
          void chip.offsetWidth;
          chip.classList.add('ls-wild-hi');
          setTimeout(() => {
            chip.classList.remove('ls-wild-hi');
          }, 2200);
        }
      }
    }
    return false;
  }

  function applySyncedProfile(
    next: SyncedProfileInput,
    label?: string,
    opts?: { silent?: boolean; immediate?: boolean },
  ): number {
    ctx.liveSync.lsFlushBurst();
    const o = opts || {};
    const previous = trainerKey(PF);
    const current = trainerKey({
      trainer: next.trainer ?? PF.trainer,
      tid: next.tid ?? PF.tid,
      sid: next.sid ?? PF.sid,
    });
    const trainerChanged = Boolean(next.source && previous !== current);
    const campaignChanged = next.unwritten !== undefined && Boolean(next.unwritten) !== Boolean(PF.unwritten);
    const switching = trainerChanged || campaignChanged;
    if (trainerChanged) {
      const journals = (PF.journals ??= {});
      if (PF.journal.length) {
        journals[previous] = PF.journal;
      }
      PF.journal = journals[current] ?? [];
      delete journals[current];
    }
    const prevWins = new Set(PF.trainerWins);
    const prevItems = new Set(PF.ownedItemIds);
    const prevCaught = new Set(switching ? [] : PF.caughtIds || []);
    const prevShiny = new Set(switching ? [] : PF.shinySpeciesIds || []);
    const prevBadges = switching ? null : campaignBadgeCounts(PF);
    const visSet = new Set(switching ? [] : PF.visitedZones || []);
    if (next.zoneId !== null && next.zoneId !== undefined) {
      visSet.add(Number(next.zoneId));
    }
    if (!switching && PF.zoneId !== null && PF.zoneId !== undefined) {
      visSet.add(Number(PF.zoneId));
    }
    const flagSet = new Set(next.activeFlags || PF.activeFlags || []);
    const mergedVars: Record<number, number> = next.workVars ?? PF.workVars ?? {};
    const mergedGrottoMask = (next.grottoVisitedMask ?? PF.grottoVisitedMask ?? 0) >>> 0;
    const tradeSet = new Set(next.completedTradeIds ?? PF.completedTradeIds ?? []);

    Object.assign(PF, {
      source: next.source || PF.source,
      tower: next.tower === undefined && !switching ? PF.tower : (next.tower ?? null),
      trainer: next.trainer || PF.trainer,
      tid: next.tid === null || next.tid === undefined ? PF.tid : next.tid,
      sid: next.sid === null || next.sid === undefined ? PF.sid : next.sid,
      gender: next.gender === null || next.gender === undefined ? PF.gender : next.gender,
      playSeconds: next.playSeconds === null || next.playSeconds === undefined ? PF.playSeconds : next.playSeconds,
      money: next.money === null || next.money === undefined ? PF.money : next.money,
      difficulty: next.difficulty || PF.difficulty,
      starter: next.starter || (campaignChanged ? null : PF.starter),
      zoneId: next.zoneId ?? (campaignChanged ? null : PF.zoneId),
      season: next.season === null || next.season === undefined ? PF.season : next.season,
      unovaBadgeMask:
        next.unovaBadgeMask === null || next.unovaBadgeMask === undefined ? PF.unovaBadgeMask : next.unovaBadgeMask,
      johtoBadgeMask:
        next.johtoBadgeMask === null || next.johtoBadgeMask === undefined ? PF.johtoBadgeMask : next.johtoBadgeMask,
      firstLeague:
        next.firstLeague === null || next.firstLeague === undefined ? PF.firstLeague : Boolean(next.firstLeague),
      johtoLeague:
        next.johtoLeague === null || next.johtoLeague === undefined ? PF.johtoLeague : Boolean(next.johtoLeague),
      caughtIds: next.caughtIds || PF.caughtIds,
      seenIds: next.seenIds || PF.seenIds,
      shinySpeciesIds: next.shinySpeciesIds || PF.shinySpeciesIds,
      ownedForms: next.ownedForms || PF.ownedForms,
      ownedItemIds: next.ownedItemIds || PF.ownedItemIds,
      bagItems: next.bagItems ?? PF.bagItems,
      trainerWins: next.trainerWins || PF.trainerWins,
      activeFlags: [...flagSet],
      workVars: mergedVars,
      grottoVisitedMask: mergedGrottoMask,
      completedTradeIds: [...tradeSet],
      visitedZones: [...visSet],
      party: next.party || PF.party,
      boxes: next.boxes ?? PF.boxes,
      boxesTotal: next.boxesTotal || PF.boxesTotal || 40,
      hallCount: next.hallCount === null || next.hallCount === undefined ? PF.hallCount : next.hallCount,
      rematchStatus: next.rematchStatus || PF.rematchStatus || null,
      schoolComplete:
        next.schoolComplete === null || next.schoolComplete === undefined
          ? Boolean(PF.schoolComplete)
          : Boolean(next.schoolComplete),
      memoryLink: next.memoryLink ?? (campaignChanged ? true : PF.memoryLink),
      unwritten: next.unwritten === undefined ? PF.unwritten : next.unwritten,
    });
    ctx.pfRebuildIndexSets();
    if (PF.zoneId !== null && PF.zoneId !== undefined) {
      const zEntry = (PF_DATA.zones || {})[String(PF.zoneId)];
      updateLiveZone({
        zoneId: PF.zoneId,
        zoneName: zEntry?.[0] || `Zone #${PF.zoneId}`,
        zoneAnchor: zEntry?.[1] || '',
        source: next.source === 'livesync' ? 'livesync' : 'save',
        keepPosIfSameZone: true,
      });
    }

    // Advance persistent Icirrus Shadow Triad 3-fight chain tracker
    if (next.shadowSnapshot || next.shadowPpUp) {
      PF.shadowTracker = advanceShadowTracker(
        {
          identity: next.shadowIdentity || null,
          snapshot: next.shadowSnapshot || null,
          sequence: next.sequence ?? null,
          playSeconds: PF.playSeconds ?? null,
          ppUpCollected: Boolean(next.shadowPpUp) || flagSet.has(0x05_2b),
        },
        PF.shadowTracker || null,
      );
    }

    if (!switching && PF.source && next.source) {
      for (const id of PF.trainerWins) {
        if (!prevWins.has(id)) {
          recordJournal(PF, '🏆', getTrainers()[id]?.n ?? '#' + id);
        }
      }
      for (const id of PF.ownedItemIds) {
        if (!prevItems.has(id)) {
          recordJournal(PF, '🎒', PF_DATA.itemsById?.[id]?.[0] ?? '#' + id);
        }
      }
    }
    if (!switching && next.caughtIds) {
      for (const [, name, , seasons] of PF_DATA.zoneDex ?? []) {
        const pool = seasons.flat();
        if (pool.some((id) => !prevCaught.has(id)) && pool.every((id) => ctx.indexSets.caught.has(id))) {
          recordJournal(PF, '🗺', name + ' · 100%');
        }
      }
    }
    // Session Diff Journal
    const newCatches = (PF.caughtIds || []).filter((id) => !prevCaught.has(id));
    const newShinies = (PF.shinySpeciesIds || []).filter((id) => !prevShiny.has(id));
    const curBadges = campaignBadgeCounts(PF);
    if (!switching && newCatches.length > 0) {
      const names = newCatches
        .slice(0, 5)
        .map((id) => DEX_BASE_BY_NATIONAL_DEX.get(id)?.n || `#${id}`)
        .join(', ');
      ctx.addJournal(
        '🎯',
        `+${newCatches.length} new Pokédex catch${newCatches.length > 1 ? 'es' : ''}: ${names}${newCatches.length > 5 ? '…' : ''}`,
      );
    }
    if (label && (next.source || !newCatches.length)) {
      ctx.addJournal(next.source === 'livesync' ? '📡' : '💾', label);
    }
    if (!switching && newShinies.length > 0) {
      const names = newShinies.map((id) => DEX_BASE_BY_NATIONAL_DEX.get(id)?.n || `#${id}`).join(', ');
      ctx.addJournal('✨', `New Shiny registered: ${names}!`);
    }
    if (prevBadges && badgeBreakdown(prevBadges) !== badgeBreakdown(curBadges)) {
      ctx.addJournal('🏅', `Gym Badges updated (${badgeBreakdown(curBadges)})`);
    }

    // Non-destructively sync ALL ROM-exact checklists: Dex, Shinies, Flags, Work Vars, Items/TMs, Grottos, Trades, Gifts, Secrets, Bosses, Events & Objectives!
    const sync = PF_DATA.sync || {};
    const newlyAdded: Array<string> = [];
    const newlyLabels: Array<string> = [];

    // 1. Caught species & trackable forms + Legendary / Static / Gift / Secret checklists
    for (const id of PF.caughtIds || []) {
      const b = DEX_BASE_BY_NATIONAL_DEX.get(id);
      if (b && !b.m && !b.nt) {
        pfMarkTrk('mon:' + b.i, b.n, newlyAdded, newlyLabels);
      }
      pfMarkPairList((sync.spToTrk || {})[String(id)], newlyAdded, newlyLabels);
    }
    for (const fk of PF.ownedForms || []) {
      const p = DEX_BY_SF.get(fk);
      if (p && !p.m && !p.nt) {
        pfMarkTrk('mon:' + p.i, p.n, newlyAdded, newlyLabels);
      }
      pfMarkPairList((sync.spToTrk || {})[fk], newlyAdded, newlyLabels);
    }
    for (const shId of PF.shinySpeciesIds || []) {
      pfMarkPairList((sync.shinyToTrk || {})[String(shId)], newlyAdded, newlyLabels);
    }

    // 2. Badges & League Champion clears -> Gym Leaders & Champions
    const badges = badgeProgress('unwritten', {}, campaignBadgeMasks(PF), PF_DATA);
    for (const league of badges.leagues) {
      for (const badge of league.slots) {
        if (badge.earned) {
          pfMarkTrk('boss:' + badge.boss, badge.leader, newlyAdded, newlyLabels);
        }
      }
    }
    if (PF.unwritten?.era !== 'bw1' && PF.firstLeague) {
      pfMarkTrk('boss:iris', 'Champion Iris', newlyAdded, newlyLabels);
    }
    if (PF.johtoLeague) {
      pfMarkTrk('boss:lance', 'Champion Lance', newlyAdded, newlyLabels);
    }

    // 3. Defeated Trainers -> Milestone Bosses, Rivals, Every Guide Trainer & Trainer-linked Story Events
    for (const tid of PF.trainerWins || []) {
      const v3Tr = resolveUnwrittenTrainerSync(tid);
      if (v3Tr) {
        for (const [tk, lbl] of v3Tr.keys) {
          pfMarkTrk(tk, lbl, newlyAdded, newlyLabels);
        }
      }
      const bInfo = (sync.tidToBoss || {})[String(tid)];
      if (bInfo) {
        pfMarkTrk(`boss:${bInfo[0]}`, bInfo[1], newlyAdded, newlyLabels);
      } else if (!v3Tr) {
        const { key, label } = trainerProgressEntry(tid);
        pfMarkTrk(key, label, newlyAdded, newlyLabels);
      }
      pfMarkPairList((sync.tidToEv || {})[String(tid)], newlyAdded, newlyLabels);
    }

    // 4. ROM Event Flags -> Overworld Item Balls, Hidden Items, Gifts, Trades, Secrets, Static Encounters & Grottos
    for (const fl of flagSet) {
      pfMarkPairList((sync.flagToTrk || {})[String(fl)], newlyAdded, newlyLabels);
    }

    // 5. ROM Work Variables -> Var-backed Gifts (Cosmog, Poipole, Kubfu, Dratini) & Secrets (Tyranitar, Musharna)
    for (const [vid, val] of Object.entries(mergedVars)) {
      pfEvalWorkVar(vid, val, newlyAdded, newlyLabels);
    }

    // 5b. Extended Special Boss, Cameo, Evil-Team, Johto & BB2 Item/TM Flag/WorkVar Rules (~150 rules)
    const specEval = evaluateSpecialRules(flagSet, mergedVars);
    PF.specialMatchedIds = specEval.matchedIds;
    for (const [tk, lbl] of specEval.trkUpdates) {
      pfMarkTrk(tk, lbl, newlyAdded, newlyLabels);
    }

    // 6. Owned Bag / Extended TM / Held Items -> All 125 TMs, 324 Reference Key Items/Mega Stones & Unique Pickups
    for (const iid of PF.ownedItemIds || []) {
      pfMarkPairList((sync.itemToTrk || {})[String(iid)], newlyAdded, newlyLabels);
    }

    // 6b. Mega Stone / form auto-complete: stone owned + base species caught
    {
      const ownedSet = new Set(PF.ownedItemIds || []);
      const caughtNow = ctx.team.pfGetMergedCaughtSet();
      for (const [iidStr, ms] of Object.entries(PF_DATA.megaStones || {})) {
        if (!ms || ms[2]) {
          continue;
        }
        if (!ownedSet.has(Number(iidStr)) || !caughtNow.has(ms[0])) {
          continue;
        }
        const slug = String(ms[3] || '')
          .toLowerCase()
          .replaceAll(/[^a-z0-9]/g, '');
        if (slug) {
          pfMarkTrk('ki_app:megastones:' + slug, ms[3], newlyAdded, newlyLabels);
        }
      }
    }

    // 7. All 20 Hidden Grottos (Appendix B gr:0..19 + Map G1/G2 pins)
    for (let gid = 0; gid < 20; gid++) {
      if (mergedGrottoMask & (1 << gid)) {
        pfMarkPairList((sync.grottoToTrk || {})[String(gid)], newlyAdded, newlyLabels);
      }
    }

    // 8. All 35 In-Game & Xtransceiver (Yancy/Curtis) Trades (trade:0..34)
    for (const trId of tradeSet) {
      pfMarkPairList((sync.tradeIdToTrk || {})[String(trId)], newlyAdded, newlyLabels);
    }

    // 9. Unova Starter Gift Card & Aspertia Map Pin
    if (PF.unwritten?.era !== 'bw1' && PF.starter) {
      pfMarkStarterChosen(PF.starter, newlyAdded, newlyLabels);
    }
    if (PF.unwritten?.bw1Starter) {
      setNuvemaStarter(PF.unwritten.bw1Starter);
    }

    // 10. Chapter Objectives, Story Events & Full Unwritten Act I/III Sync
    pfSyncChapterObjectives(newlyAdded, newlyLabels);
    pfSyncStoryEventsFromProgress(newlyAdded, newlyLabels);
    for (const [tk, lbl] of evaluateUnwrittenProgress({
      unwritten: PF.unwritten,
      activeFlags: flagSet,
      workVars: mergedVars,
      trainerWins: ctx.indexSets.trainerWins,
      visitedZones: ctx.indexSets.visitedZones,
      zoneId: PF.zoneId,
      johtoBadgeMask: PF.johtoBadgeMask || 0,
      ownedItemIds: ctx.indexSets.ownedItems,
      caughtIds: ctx.indexSets.caught,
    })) {
      pfMarkTrk(tk, lbl, newlyAdded, newlyLabels);
    }

    if (newlyAdded.length > 0) {
      pfCommitTrkUpdates(newlyAdded);
      if (!o.silent) {
        const preview = newlyLabels.slice(0, 3).join(', ');
        const more = newlyAdded.length > 3 ? ` (+${newlyAdded.length - 3} more)` : '';
        ctx.pfToast(
          `Synced ${newlyAdded.length} guide item${newlyAdded.length > 1 ? 's' : ''}: ${preview}${more}`,
          'ok',
        );
      }
    }
    if (
      PF.difficulty &&
      typeof setDifficulty === 'function' &&
      document.documentElement.dataset['diff'] !== PF.difficulty
    ) {
      setDifficulty(PF.difficulty);
    }
    if (
      PF.unwritten?.era !== 'bw1' &&
      PF.starter &&
      typeof setStarter === 'function' &&
      document.documentElement.dataset['starter'] !== PF.starter
    ) {
      setStarter(PF.starter);
    }
    if (
      PF.season !== null &&
      PF.season !== undefined &&
      PF.season >= 0 &&
      PF.season <= 3 &&
      typeof window.setGuideSeason === 'function'
    ) {
      window.setGuideSeason(PF.season);
    }

    ctx.savePfState({ immediate: Boolean(o.immediate) });
    ctx.pfMarkDirty(...ALL_PANELS);
    ctx.pfFlushDirtyPanels();
    return newlyAdded.length;
  }

  return {
    pfCommitTrkUpdates,
    pfMarkTrk,
    pfMarkPairList,
    pfEvalWorkVar,
    pfMarkStarterChosen,
    pfSyncChapterObjectives,
    pfSyncStoryEventsFromProgress,
    pfSyncAutoFollowUi,
    pfScrollToGuideAnchor,
    pfScrollToActiveBattle,
    applySyncedProfile,
  };
}
