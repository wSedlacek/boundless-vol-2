import LocationHeading from '../components/guide/LocationHeading.svelte';
import { atlasStampLabel, resolveFolioIndex, resolveRegionLabel } from '../components/guide/atlas-frame';
import { releaseRosters } from './editorial-bosses';
import { chapterAct, isPostgame } from './chapter-names';
import RouteParty from '../components/guide/RouteParty.svelte';
import {
  coreReady,
  DEX_BY_PERSONAL_INDEX,
  DEX_IDX,
  dexIdxReady,
  ensureCoreLoaded,
  ensureDexIndexLoaded,
  ensureTrMonsLoaded,
  getTrainerMons,
  getTrainers,
  trMonsReady,
} from '../data';
import WalkthroughStage from '../components/guide/WalkthroughStage.svelte';
import ChapterList from '../components/guide/ChapterList.svelte';
import EventCard from '../components/guide/EventCard.svelte';
import GiftCard from '../components/guide/GiftCard.svelte';
import type { GuideWindow } from './engine-context';
import BacktrackingLink from '../components/guide/BacktrackingLink.svelte';
import AtlasKeyRow from '../components/guide/AtlasKeyRow.svelte';
import type { AtlasActions } from './engine-context';
import { attachTrainerFilters, trainerGridSelector } from '../components/guide/trainer-filters';
import AtlasKeySection from '../components/guide/AtlasKeySection.svelte';
import { atlasSections } from './atlas-key';
import type { AtlasKeyEntry } from './atlas-key';
import { mount, unmount } from 'svelte';
import { isHtmlElement, isTextNode } from '../dom-guards';
import EncounterMethod from '../components/guide/EncounterMethod.svelte';
import { originalText } from '../i18n-content';
import { actOne } from '../act-one';
import { _syncTrkRoot } from './engine-tracker';
import { UNWRITTEN_SUPPRESSED_CAMEO_SELECTORS, patchUnwrittenCosplayPikachuGift } from '../unwritten-cameo-guide';

const routeParty = '.rt-card[data-tid] > .rt-party:not([data-guide-party])';

function completeTrainer(tid: number) {
  const trainer = getTrainers()[tid];
  return trainer?.k.length && trainer.k.every((key) => getTrainerMons()[key]) ? trainer : undefined;
}

// The atlas upgrades every legacy party before the live roster replaces it. Keep only genuine fallbacks.
export function prepareRouteParties(fragment: DocumentFragment) {
  if (!coreReady || !dexIdxReady || !trMonsReady) {
    return;
  }
  for (const party of fragment.querySelectorAll(routeParty)) {
    if (completeTrainer(Number(party.parentElement?.dataset['tid']))) {
      party.replaceChildren();
    }
  }
}

// Preserve the exact form, sprite and types supplied by the compiled chapter.
function readEncounterRows(method: HTMLElement) {
  const rows = [];
  const seen = new Set<number>();
  for (const chip of method.querySelectorAll<HTMLElement>('.enc-chip')) {
    const i = Number(chip.dataset['dex']);
    const s = chip.querySelector<HTMLElement>('.enc-spr')?.dataset['mon'];
    const t = [...chip.querySelectorAll('.enc-types [title]')].map((icon) => icon.getAttribute('title') ?? '');
    const species = chip.querySelector('.enc-sp')?.textContent?.trim();
    const rate = Number(chip.querySelector('.enc-rate')?.textContent?.match(/[0-9.]+/u)?.[0]);
    const [minLv, maxLv] = (chip.querySelector('.enc-lv')?.textContent?.match(/[0-9]+/gu) ?? []).map(Number);
    if (!i || !s || !species || !rate || !minLv || !t.length || seen.has(i)) {
      return;
    }
    seen.add(i);
    rows.push({ species, rate, minLv, maxLv: maxLv ?? minLv, form: { i, s, t } });
  }
  return rows;
}

function encounterId(method: Element) {
  const card = method.closest('.area-card');
  if (card?.id) {
    return Number(card.id.replace(/^(?:wm-)?enc-card-/, ''));
  }
  // Route 4's second visit shares table 104. Only the first card owns the jump ID.
  return card?.closest('#zone-326, [data-encounter-zone="326"]') ? 104 : undefined;
}

export function attachGuideSections(section: HTMLElement, trilogy: boolean) {
  if (
    !section.id.startsWith('ch-') &&
    !section.id.startsWith('v3-a3-') &&
    section.id !== 'unova-backtracking' &&
    !section.hasAttribute('data-encounter-zone')
  ) {
    return () => releaseRosters(section);
  }
  const mounted = new Map<Node, () => void>();

  // Keep the compiled source for edition changes. Vblocks can also be evicted entirely.
  function replaceBlock(
    source: HTMLElement,
    render: (target: HTMLElement, anchor: Comment) => ReturnType<typeof mount>,
  ) {
    const parent = source.parentElement;
    if (!parent) {
      return;
    }
    const anchor = document.createComment('guide-block');
    source.replaceWith(anchor);
    const component = render(parent, anchor);
    mounted.set(anchor, () => {
      void unmount(component);
      if (section.contains(anchor)) {
        anchor.replaceWith(source);
        _syncTrkRoot(source);
        if (source.matches('.gift-page')) {
          (window as GuideWindow).mountGuideCard?.(source);
        }
      }
    });
  }

  function replaceMethod(method: HTMLElement) {
    if (method.hasAttribute('data-encounter-method')) {
      return;
    }
    const id = encounterId(method);
    const methods = trilogy && id ? actOne()?.trilogyMethods.get(id) : undefined;
    const text = method.querySelector('.enc-badge')?.firstChild;
    const badge = isTextNode(text) ? originalText(text).trim().toUpperCase() : '';
    if (!badge) {
      return;
    }
    const label = methods && Object.keys(methods).find((key) => key.toUpperCase() === badge);
    const updated = label && methods ? methods[label] : undefined;
    const entries = updated ?? readEncounterRows(method);
    if (!entries?.length) {
      return;
    }
    replaceBlock(method, (target, anchor) =>
      mount(EncounterMethod, {
        target,
        anchor,
        props: { label: badge, entries, encounterId: updated ? id : undefined },
      }),
    );
  }

  let disposed = false;
  const stageSelector = '.wt-stage:not([data-guide-stage])';
  const eventSelector = '.ev-beat-card:not([data-guide-event])';
  const objectives = '.ch-bento .obj-box:not([data-guide-list])';
  const trainerRow = '.ak-row[onclick*="scrollToMapTrainer("]';
  const pickupRow = '.ak-row[data-item-link]:not([onclick]):not(.bt-item-row)';
  const buildingRow = '.ak-row[onclick*="openInteriorMap("]:not(.ak-gate-row)';
  const heading = '.rs-hdr > .rs-hdr-left:not([data-location-heading]),.rs-hdr > .rs-title';
  const atlasSelector = `${buildingRow},${trainerRow},${pickupRow},[data-synced-warps],[data-gym-synced-trainers],${trainerGridSelector}`;
  const gift = 'article.gift-page:not([data-guide-gift])';
  const starter = '#gift-choice-unova-starter[data-choice-group="unova-starter"]';
  // Vol. II cameos, Team Flare/AZ, Alola/Team Skull/Ultra Space, and Galactic/Distortion World beats suppressed in Unwritten.
  const unwrittenHiddenSelector = [
    ...UNWRITTEN_SUPPRESSED_CAMEO_SELECTORS,
    '#sd-tr-1254',
    '#sd-tr-1235',
    '#mb-tr-1225',
    '#sd-tr-837',
    '#mb-tr-844',
    '#mb-tr-845',
    '#mb-tr-846',
    '#sd-tr-848',
    '#sd-tr-849',
    '#gift-1052-0',
    '#gift-1041-0',
    '#mb-tr-829',
    '#sd-tr-854',
    '#ev-1120-e4',
    '#ev-1040-e1',
    '#tr-z533-853',
    '#tr-z516-850',
    '#tr-z516-851',
    '#tr-z152-838',
    '#tr-z152-839',
    '#tr-z152-843',
    '#ev-321-e1',
    '#ev-324-e1',
    '#ev-389-e1',
  ].join(',');
  const selector =
    [heading, atlasSelector, eventSelector, objectives, stageSelector, gift, routeParty].join(',') +
    (trilogy
      ? `,.v2-ch-plate,.ch-bento > .mart-box,.ch-bento > .item-box,.wt-sec-card > div,.area-card[id^="enc-card-"] > .area-hdr > .area-title,.gym-lead-note,[data-item-link="swampertite"],[data-item-link="bellecostume"],${unwrittenHiddenSelector}`
      : '') +
    ',.enc-method,.enc-defer-bar:not([data-return-link])';
  function attachBlock(host: HTMLElement) {
    if (mounted.has(host)) {
      return;
    }
    if (trilogy && host.matches('.area-card[id^="enc-card-"] > .area-hdr > .area-title')) {
      const card = host.closest('.area-card');
      const id = card?.id ? Number(card.id.replace(/^(?:wm-)?enc-card-/, '')) : Number.NaN;
      const renamed = Number.isFinite(id) ? actOne()?.trilogyRouteNames.get(id) : undefined;
      if (renamed && host.textContent !== renamed) {
        const oldTitle = host.textContent ?? '';
        host.textContent = renamed;
        mounted.set(host, () => {
          host.textContent = oldTitle;
        });
      }
      return;
    }
    if (trilogy && host.matches(unwrittenHiddenSelector)) {
      const prevHidden = host.hidden;
      host.hidden = true;
      mounted.set(host, () => {
        host.hidden = prevHidden;
      });
      return;
    }
    if (trilogy && section.id === 'ch-2' && host.matches('.gym-lead-note')) {
      const oldText = host.textContent ?? '';
      if (oldText.includes('Lt. Surge')) {
        host.textContent = oldText.replace(/\s*Save Lt\.\s*Surge’s Pecha Berries for poison\./u, '');
        mounted.set(host, () => {
          host.textContent = oldText;
        });
      }
      return;
    }
    if (trilogy && section.id === 'ch-2' && host.matches('[data-item-link="bellecostume"]')) {
      const prevHtml = host.innerHTML;
      if (prevHtml.includes('Belle Costume')) {
        host.innerHTML = prevHtml.replace(
          /Belle Costume,\s*Rock Star Costume \(NPC\)/u,
          'All 5 Cosplay Costumes (NPC)',
        );
        mounted.set(host, () => {
          host.innerHTML = prevHtml;
        });
      }
      if (!host.matches(pickupRow)) {
        return;
      }
    }
    if (trilogy && section.id === 'ch-7' && host.matches('[data-item-link="swampertite"]')) {
      const prevItemLink = host.dataset['itemLink'];
      const prevHtml = host.innerHTML;
      host.dataset['itemLink'] = 'gardevoirite';
      host.innerHTML = prevHtml
        .replaceAll('data-item="swampertite"', 'data-item="gardevoirite"')
        .replaceAll('Swampertite', 'Gardevoirite');
      if (!host.matches(pickupRow)) {
        mounted.set(host, () => {
          if (prevItemLink !== undefined) {
            host.dataset['itemLink'] = prevItemLink;
          }
          host.innerHTML = prevHtml;
        });
        return;
      }
      // Let pickupRow mount AtlasKeyRow with the updated Gardevoirite content, and restore Swampertite on dispose.
      const restoreSwampertite = () => {
        if (prevItemLink !== undefined) {
          host.dataset['itemLink'] = prevItemLink;
        }
        host.innerHTML = prevHtml;
      };
      host.dataset['unwrittenSwapped'] = '1';
      queueMicrotask(() => {
        const disposeRow = mounted.get(host);
        if (disposeRow) {
          mounted.set(host, () => {
            disposeRow();
            restoreSwampertite();
          });
        }
      });
    }
    if (trilogy && section.id === 'ch-13' && host.matches('.wt-sec-card > div')) {
      const oldText = host.textContent ?? '';
      if (oldText.includes('H for secrets and Ultra Space')) {
        host.textContent = oldText
          .replace('H for secrets and Ultra Space', 'H for secrets')
          .replace('Volume 2 Pokédex', 'Pokédex');
        mounted.set(host, () => {
          host.textContent = oldText;
        });
      }
      return;
    }
    if (host.matches(heading)) {
      const spread = host.closest<HTMLElement>('.route-spread');
      const title = host.matches('.rs-title') ? host : host.querySelector<HTMLElement>('.rs-title');
      if (!spread || !title?.textContent) {
        return;
      }
      const siblings = host === title ? [] : [...host.children];
      const index = siblings.indexOf(title);
      const props = {
        title: title.textContent,
        subtitle: title.title,
        region: resolveRegionLabel(spread),
        folio: resolveFolioIndex(spread),
        before: siblings.slice(0, index).map((node) => node.cloneNode(true) as Element),
        after: siblings.slice(index + 1).map((node) => node.cloneNode(true) as Element),
      };
      const stamp = spread.querySelector('.v2-map-stamp');
      if (stamp) {
        stamp.textContent = atlasStampLabel(props.folio);
      }
      replaceBlock(host, (target, anchor) => mount(LocationHeading, { target, anchor, props }));
      return;
    }
    if (host.matches(routeParty)) {
      const card = host.parentElement;
      const tid = Number(card?.dataset['tid']);
      if (!card || !tid) {
        return;
      }
      const q = card.dataset['q'] ?? '';
      if (mounted.has(card)) {
        return;
      }
      const lvBadge = card.querySelector<HTMLElement>('.rt-id[data-lv-b]');
      const oldLvB = lvBadge?.dataset['lvB'];
      const oldLvText = lvBadge?.textContent ?? null;
      mounted.set(card, () => {
        card.dataset['q'] = q;
        if (lvBadge && oldLvB !== undefined) {
          lvBadge.dataset['lvB'] = oldLvB;
        }
        if (lvBadge && oldLvText !== null) {
          lvBadge.textContent = oldLvText;
        }
      });
      void Promise.all([ensureCoreLoaded(), ensureDexIndexLoaded(), ensureTrMonsLoaded()])
        .then(() => {
          if (disposed || !section.contains(host) || !mounted.has(card)) {
            return;
          }
          const trainer = completeTrainer(tid);
          if (!trainer) {
            return;
          }
          if (trilogy && lvBadge) {
            const trMons = getTrainerMons();
            const maxLv = Math.max(...trainer.k.map((key) => trMons[key]?.lv ?? 0));
            if (maxLv > 0) {
              lvBadge.dataset['lvB'] = String(maxLv);
              lvBadge.textContent = (lvBadge.dataset['lvP'] ?? 'Lv ') + String(maxLv);
            }
          }
          card.dataset['q'] = [q, trainer.n, trainer.f, trainer.r, trainer.loadouts].join(' ').toLowerCase();
          replaceBlock(host, (target, anchor) =>
            mount(RouteParty, {
              target,
              anchor,
              props: {
                tid,
                keys: trainer.k,
                defer: section.id.startsWith('v3-a3-') || (trilogy && section.id === 'ch-9'),
              },
            }),
          );
        })
        .catch(window.reportError.bind(window));
      return;
    }
    if (host.matches('.v2-ch-plate')) {
      const kicker = host.querySelector('.v2-ch-kicker');
      const spine = host.querySelector('.v2-num-meta');
      const titleEl = host.querySelector('.v2-ch-title');
      const lead = host.querySelector('.lead-prose');
      const cap = host.querySelector('.v2-ch-cap-tag');
      const chapter = Number(section.id.slice(3));
      if (!kicker || !spine || !chapter) {
        return;
      }
      const original = kicker.textContent;
      const volume = spine.textContent;
      const oldTitle = titleEl?.innerHTML;
      const oldLead = lead?.innerHTML;
      const oldCap = cap?.textContent;
      const act = isPostgame(section.id) ? 'POST GAME' : 'ACT ' + chapterAct(section.id);
      const region = chapter >= 11 ? 'JOHTO' : 'UNOVA';
      const detail = original
        .replace(/^CHAPTER\s+\d+\s*·?\s*/iu, '')
        .replace(/\s*·\s*JOHTO ACT I{1,3}$/iu, '')
        .replace(/JOHTO · JOHTO APEX$/iu, 'JOHTO · APEX')
        .replace(/GIANT CHASM & LEAGUE/iu, 'GIANT CHASM');
      kicker.textContent = [act, 'CH. ' + String(chapter).padStart(2, '0'), detail].filter(Boolean).join(' · ');
      spine.textContent = region + ' · ' + act;
      const hiddenStops: Array<{ el: HTMLElement; prev: HTMLElement['hidden'] }> = [];
      if (chapter === 9) {
        for (const stop of host.querySelectorAll<HTMLElement>(
          'a[href="#zone-475"],a[href="#zone-573"],a[href="#boss-iris"]',
        )) {
          hiddenStops.push({ el: stop, prev: stop.hidden });
          stop.hidden = true;
        }
      }
      const unwrittenPlateOverrides: Readonly<
        Record<number, { title?: string; cap: string; lead: string; spine?: string }>
      > = {
        9: {
          title: 'Giant Chasm <em>&amp; the Fracture</em>',
          cap: 'CAP 57',
          lead: 'Board the Plasma Frigate, face Black or White Kyurem inside Giant Chasm, and battle Ghetsis at Cap 57. Mid-battle, Ghetsis’s cane triggers the Pokédex Owner-ID Fracture, temporarily locking Rosa’s Act II party and PC boxes away (kept safe until you return here later) and launching Act III in Aspertia City. Victory Road and Champion Iris unlock in Post Game after the Convergence.',
        },
        10: {
          cap: 'POST GAME · CAP 67',
          lead: 'Press B at each of N’s three prompts to start again with only Lv 5 Celebi. With Celebi in your party, use Time Travel to return to Rosa’s Unova. Clear Champion Iris (Cap 67), explore N’s Castle and Dragonspiral Tower, and sweep Unova’s eastern routes, legendaries, and League rematches.',
        },
        13: {
          cap: 'POST GAME · CAP 82 / 86 / 95',
          lead: 'Indigo Plateau and Mt. Silver open as the Act III Post Game summit after the three-act story concludes. Climb Johto Victory Road (Cap 82), defeat the Indigo Elite Four and Champion Lance (Cap 86), then ascend Mt. Silver to challenge Red at Cap 95.',
        },
      };
      const override = unwrittenPlateOverrides[chapter];
      if (override) {
        if (override.spine) {
          spine.textContent = override.spine;
        }
        if (override.title && titleEl) {
          titleEl.innerHTML = override.title;
        }
        if (lead) {
          lead.textContent = override.lead;
        }
        if (cap) {
          cap.textContent = override.cap;
        }
      }
      mounted.set(host, () => {
        kicker.textContent = original;
        spine.textContent = volume;
        if (titleEl && oldTitle !== undefined) {
          titleEl.innerHTML = oldTitle;
        }
        if (lead && oldLead !== undefined) {
          lead.innerHTML = oldLead;
        }
        if (cap && oldCap !== undefined) {
          cap.textContent = oldCap;
        }
        for (const { el, prev } of hiddenStops) {
          el.hidden = prev;
        }
      });
      return;
    }
    if (trilogy && section.id === 'ch-9' && host.matches('.ch-bento > .mart-box')) {
      const prevHidden = host.hidden;
      host.hidden = true;
      mounted.set(host, () => {
        host.hidden = prevHidden;
      });
      return;
    }
    if (trilogy && section.id === 'ch-9' && host.matches('.ch-bento > .item-box')) {
      const hiddenItems: Array<{ el: HTMLElement; prev: HTMLElement['hidden'] }> = [];
      const itemTitle = host.querySelector<HTMLElement>('.sb-title');
      const oldItemTitle = itemTitle?.textContent ?? null;
      let kept = 0;
      for (const li of host.querySelectorAll<HTMLElement>('li')) {
        const txt = li.textContent ?? '';
        if ((txt.includes('Route') && txt.includes('23')) || txt.includes('Victory Road')) {
          hiddenItems.push({ el: li, prev: li.hidden });
          li.hidden = true;
        } else {
          kept += 1;
        }
      }
      if (itemTitle && oldItemTitle) {
        itemTitle.textContent = oldItemTitle.replace(/\(\d+\)/u, `(${kept})`);
      }
      mounted.set(host, () => {
        for (const { el, prev } of hiddenItems) {
          el.hidden = prev;
        }
        if (itemTitle && oldItemTitle !== null) {
          itemTitle.textContent = oldItemTitle;
        }
      });
      return;
    }
    if (host.matches(gift)) {
      let giftSource = host;
      if (trilogy && section.id === 'ch-2' && host.querySelector('.gp-evo-meth')) {
        giftSource = host.cloneNode(true) as HTMLElement;
        patchUnwrittenCosplayPikachuGift(giftSource);
      }
      const props =
        trilogy && host.matches(starter)
          ? { id: 'v3-aspertia', starterSync: true }
          : { id: host.dataset['choiceGroup'] ?? host.id, source: giftSource };
      replaceBlock(host, (target, anchor) => mount(GiftCard, { target, anchor, props }));
      return;
    }
    if (host.matches(stageSelector)) {
      const text = (selector: string) => host.querySelector(selector)?.textContent?.trim() ?? '';
      const stage = {
        code: text('.wt-num'),
        location: text('.wt-loc').replace(/^📍\s*/u, ''),
        tag: text('.wt-tag'),
        title: text('h4'),
        body: '',
      };
      // Hide Vol. II's Team Flare Radio Tower takeover stage in Unwritten (Team Flare is removed in Unwritten).
      if (trilogy && section.id === 'ch-13' && stage.code === 'STAGE 13.1') {
        const prevHidden = host.hidden;
        host.hidden = true;
        mounted.set(host, () => {
          host.hidden = prevHidden;
        });
        return;
      }
      if (!stage.code || !stage.title || host.querySelector(':scope > :not(.wt-stage-hdr,h4,p,.v2-stage-grid)')) {
        return;
      }
      const detail = host.querySelector<HTMLElement>(':scope > p,:scope > .v2-stage-grid')?.cloneNode(true) as
        | HTMLElement
        | undefined;
      if (trilogy && section.id === 'ch-2' && stage.code === 'STAGE 2.4') {
        stage.tag = 'POST-GYM STUDIO';
        stage.title = 'Film Your Debut at Pokéstar Studios';
      } else if (trilogy && section.id === 'ch-10' && stage.code === 'STAGE 10.1') {
        stage.tag = 'POST GAME · EASTERN UNOVA';
        stage.title = 'Explore Eastern Unova & Revisit N’s Castle';
        if (detail) {
          detail.textContent =
            'Sweep eastern Unova in Post Game: challenge Striaton’s trio, find Latias and Latios in the Dreamyard, meet Uxie and Meloetta in Nacrene, explore N’s Castle and awaken Reshiram or Zekrom at Dragonspiral Tower, and confront Genesect inside P2 Laboratory.';
        }
      } else if (trilogy && section.id === 'ch-10' && stage.code === 'STAGE 10.2') {
        stage.location = 'Unova Shrines & Hidden Chambers';
        stage.tag = 'POST GAME · LEGENDARY HUNT';
        stage.title = 'Track Unova’s Legendary Guardians';
        if (detail) {
          detail.textContent =
            'Hunt Unova’s Post Game legends: Regirock, Regice, and Registeel in the Underground Ruins, Regigigas in Twist Mountain, Heatran in Reversal Mountain, Cresselia on Marvelous Bridge, Tornadus, Thundurus, and Landorus, plus Kyurem in Giant Chasm.';
        }
      } else if (trilogy && section.id === 'ch-10' && stage.code === 'STAGE 10.3') {
        if (detail) {
          detail.innerHTML = detail.innerHTML.replace(/Crasher Wake \(Lv(?:&nbsp;|\s)+72\),\s*/u, '');
        }
      } else if (trilogy && section.id === 'ch-13' && stage.code === 'STAGE 13.4') {
        stage.title = 'Cross Route 27, Tohjo Falls & Johto Victory Road';
      }
      replaceBlock(host, (target, anchor) =>
        mount(WalkthroughStage, { target, anchor, props: { id: host.id, stage, detail } }),
      );
      return;
    }
    if (host.matches(eventSelector)) {
      const track = host.querySelector<HTMLInputElement>('.ev-beat-acts [data-trk]')?.dataset['trk'];
      const content = host.querySelector<HTMLElement>('.ev-beat-body');
      const text = (selector: string) => host.querySelector(selector)?.textContent?.trim() ?? '';
      if (!host.id || !track || !content) {
        return;
      }
      const event = {
        id: host.id,
        code: text('.ev-beat-code'),
        title: text('.ev-beat-title'),
        badge: text('.ev-beat-badge').replace(/^⚡\s*/u, ''),
        body: '',
      };
      const copy = (selector: string) =>
        host.querySelector<HTMLElement>(selector)?.cloneNode(true) as HTMLElement | undefined;
      let reward = text('.ev-beat-rew');
      const clonedContent = content.cloneNode(true) as HTMLElement;
      if (trilogy && host.id === 'ev-448-e3') {
        clonedContent.innerHTML = clonedContent.innerHTML.replace(
          /,?\s*and challenge <b>Dawn<\/b> outside the soundstage\./u,
          ' with all 5 Cosplay Costumes included.',
        );
        reward = 'Unlocks: Pokéstar Studios, Gift Partner Pikachu & All 5 Cosplay Costumes';
      }
      replaceBlock(host, (target, anchor) =>
        mount(EventCard, {
          target,
          anchor,
          props: {
            event,
            track,
            content: clonedContent,
            reward,
            mapLink: copy('.ev-map-jump'),
            trainers: copy('.ev-beat-trs'),
          },
        }),
      );
      return;
    }
    if (host.matches(objectives)) {
      const rows = [...host.querySelectorAll('.trk-obj-lbl')];
      const trackPrefix = 'obj:' + section.id;
      if (
        !rows.length ||
        !rows.every((row, i) => row.querySelector('[data-trk]')?.getAttribute('data-trk') === trackPrefix + ':' + i)
      ) {
        return;
      }
      const allEntries = rows.map((row) => row.querySelector('span')?.textContent ?? '');
      if (allEntries.some((entry) => !entry)) {
        return;
      }
      const entries = trilogy && section.id === 'ch-9' ? allEntries.slice(0, 1) : allEntries;
      const title = host.querySelector('.sb-title')?.cloneNode(true) as HTMLElement | undefined;
      title?.querySelectorAll('[data-ed-chk-prog],svg').forEach((el) => el.remove());
      replaceBlock(host, (target, anchor) =>
        mount(ChapterList, {
          target,
          anchor,
          props: {
            title: title?.textContent?.replace('🧭', '').trim() || 'Chapter Objectives',
            entries,
            trackPrefix,
            wide: host.classList.contains('ch-bento-wide'),
            columns: !!host.querySelector('.chk-list-2col'),
          },
        }),
      );
      return;
    }
    if (host.matches('.rt-grid,.rs-tr-grid')) {
      const dispose = attachTrainerFilters(host);
      if (dispose) {
        mounted.set(host, dispose);
      }
      return;
    }
    if (host.matches(buildingRow)) {
      // Gate rows are recognized from the map data. A component mounted first would hide them from that upgrade.
      if (!coreReady) {
        void ensureCoreLoaded().then(
          () => {
            if (!disposed && section.contains(host)) {
              (window as GuideWindow).__bb2UpgradeRouteGates?.(section);
              if (host.matches(buildingRow)) {
                attachBlock(host);
              }
            }
          },
          () => {},
        );
        return;
      }
      const interior = /openInteriorMap\((\d+)\)/u.exec(host.getAttribute('onclick') ?? '')?.[1];
      const [, zone, index] = /hiZonePin\((\d+),\s*(\d+)/u.exec(host.getAttribute('onmouseenter') ?? '') ?? [];
      const code = host.querySelector('.ak-code')?.textContent?.trim();
      const label = host.querySelector('.ak-link b')?.textContent?.trim();
      if (
        !interior ||
        !zone ||
        !index ||
        !label ||
        !code ||
        !/^B\d+$/u.test(code) ||
        host.querySelector('button,input,a,.ak-bundle,.ak-interior-btn')
      ) {
        return;
      }
      const atlas = window as Window & Partial<AtlasActions>;
      const entry: AtlasKeyEntry = {
        key: code,
        code,
        label,
        tone: 'building',
        detail: host.querySelector('.ak-sub')?.textContent?.trim(),
        activate: () => atlas.openInteriorMap?.(Number(interior)),
        highlight: (on) => atlas.hiZonePin?.(zone, index, on),
      };
      replaceBlock(host, (target, anchor) => mount(AtlasKeyRow, { target, anchor, props: { entry } }));
      return;
    }
    if (host.matches(trainerRow) || host.matches(pickupRow)) {
      const input = host.querySelector<HTMLInputElement>('input[data-trk][data-mp]');
      const track = input?.dataset['trk'];
      const mapPin = input?.dataset['mp'];
      const tid = /scrollToMapTrainer\(\d+,\s*(\d+)\)/.exec(host.getAttribute('onclick') ?? '')?.[1];
      const [zone, index] = mapPin?.split(':') ?? [];
      const label = host.querySelector('b')?.textContent?.trim();
      const code = host.querySelector('.ak-code');
      const number = code?.textContent?.trim() ?? '';
      const itemKey = host.dataset['itemLink'];
      if (
        !tid &&
        (!itemKey || !/^H?\d+$/u.test(number) || code?.querySelector('svg') || host.querySelector('.ak-bundle'))
      ) {
        return;
      }
      if (!label || !zone || !index || !mapPin || !track) {
        return;
      }
      let detail = host.querySelector('.ak-sub')?.textContent?.trim();
      if (trilogy && tid) {
        const tidNum = Number(tid);
        if (!coreReady || !dexIdxReady || !trMonsReady) {
          void Promise.all([ensureCoreLoaded(), ensureDexIndexLoaded(), ensureTrMonsLoaded()]).then(() => {
            if (!disposed && section.contains(host)) {
              attachBlock(host);
            }
          });
          return;
        }
        const trainer = getTrainers()[tidNum];
        const trMons = getTrainerMons();
        if (trainer?.k.length) {
          const parts = trainer.k
            .map((key) => {
              const mon = trMons[key];
              if (!mon) {
                return '';
              }
              const name = DEX_BY_PERSONAL_INDEX[mon.i]?.n ?? DEX_IDX.find((d) => d.i === mon.i)?.n ?? '';
              return name ? `${name} Lv${mon.lv}` : `Lv${mon.lv}`;
            })
            .filter(Boolean);
          if (parts.length) {
            detail = `${trainer.f} · ${parts.join(', ')}`;
          }
        }
      }
      const atlas = window as Window & Partial<AtlasActions>;
      const entry: AtlasKeyEntry = {
        key: mapPin,
        label,
        track,
        mapPin,
        itemKey,
        tone: tid ? 'trainer' : number.startsWith('H') ? 'hidden' : 'item',
        code: number,
        detail,
        activate: tid ? () => atlas.scrollToMapTrainer?.(zone, tid) : undefined,
        highlight: (on: boolean) => atlas.hiZonePin?.(zone, index, on),
      };
      const wrapper = document.createElement('div');
      wrapper.style.display = 'contents';
      host.replaceWith(wrapper);
      const row = mount(AtlasKeyRow, { target: wrapper, props: { entry } });
      mounted.set(wrapper, () => {
        void unmount(row);
        if (section.contains(wrapper)) {
          wrapper.replaceWith(host);
          _syncTrkRoot(host);
        }
      });
      return;
    }
    const props = atlasSections.get(host);
    if (props) {
      const component = mount(AtlasKeySection, { target: host, props });
      mounted.set(host, () => {
        void unmount(component);
      });
    } else if (host.matches('.enc-defer-bar')) {
      const destination = host.querySelector('a')?.hash.slice(1);
      const when = host.querySelector('em')?.textContent;
      const activity = host.querySelector('b')?.nextSibling?.textContent?.trim();
      if (!destination || !when || !activity) {
        return;
      }
      replaceBlock(host, (target, anchor) =>
        mount(BacktrackingLink, { target, anchor, props: { activity, when, destination } }),
      );
    } else if (host.matches('.enc-method')) {
      replaceMethod(host);
    }
  }
  function visit(node: HTMLElement) {
    if (node.matches(selector)) {
      attachBlock(node);
    } else {
      node.querySelectorAll<HTMLElement>(selector).forEach(attachBlock);
    }
  }
  // Chapters, seasonal panels and individual route blocks mount and evict independently.
  visit(section);
  const observer = new MutationObserver((records) => {
    let removed = false;
    for (const record of records) {
      // Live parties contain no compiled blocks. Their own component manages the entire subtree.
      if (isHtmlElement(record.target) && record.target.closest('[data-guide-party]')) {
        continue;
      }
      removed ||= record.removedNodes.length > 0;
      for (const node of record.removedNodes) {
        if (isHtmlElement(node) && !section.contains(node)) {
          releaseRosters(node);
        }
      }
      for (const node of record.addedNodes) {
        if (isHtmlElement(node) && section.contains(node)) {
          visit(node);
        }
      }
    }
    if (!removed) {
      return;
    }
    for (const [host, dispose] of mounted) {
      if (!section.contains(host)) {
        dispose();
        mounted.delete(host);
      }
    }
  });
  observer.observe(section, { childList: true, subtree: true });
  return () => {
    disposed = true;
    observer.disconnect();
    releaseRosters(section);
    for (const dispose of mounted.values()) {
      dispose();
    }
    mounted.clear();
  };
}
