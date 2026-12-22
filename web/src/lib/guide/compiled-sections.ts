import LocationHeading from '../components/guide/LocationHeading.svelte';
import { atlasStampLabel, resolveFolioIndex, resolveRegionLabel } from '../components/guide/atlas-frame';
import { releaseRosters } from './editorial-bosses';
import { chapterAct, isPostgame } from './chapter-names';
import RouteParty from '../components/guide/RouteParty.svelte';
import {
  coreReady,
  ensureCoreLoaded,
  ensureDexIndexLoaded,
  ensureTrMonsLoaded,
  getTrainerMons,
  getTrainers,
} from '../data';
import WalkthroughStage from '../components/guide/WalkthroughStage.svelte';
import ChapterList from '../components/guide/ChapterList.svelte';
import EventCard from '../components/guide/EventCard.svelte';
import GiftCard from '../components/guide/GiftCard.svelte';
import type { GuideWindow } from './engine-context';
import BacktrackingLink from '../components/guide/BacktrackingLink.svelte';
import AtlasKeyRow from '../components/guide/AtlasKeyRow.svelte';
import type { AtlasController } from './engine-context';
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

  const routeParty = '.rt-card[data-tid] > .rt-party:not([data-guide-party])';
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
  const selector =
    [heading, atlasSelector, eventSelector, objectives, stageSelector, gift, routeParty].join(',') +
    (trilogy ? ',.v2-ch-plate' : '') +
    ',.enc-method,.enc-defer-bar:not([data-return-link])';
  function attachBlock(host: HTMLElement) {
    if (mounted.has(host)) {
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
      mounted.set(card, () => {
        card.dataset['q'] = q;
      });
      void Promise.all([ensureCoreLoaded(), ensureDexIndexLoaded(), ensureTrMonsLoaded()])
        .then(() => {
          if (disposed || !section.contains(host) || !mounted.has(card)) {
            return;
          }
          const trainer = getTrainers()[tid];
          if (!trainer?.k.length || !trainer.k.every((key) => getTrainerMons()[key])) {
            return;
          }
          card.dataset['q'] = [q, trainer.n, trainer.f, trainer.r, trainer.loadouts].join(' ').toLowerCase();
          replaceBlock(host, (target, anchor) =>
            mount(RouteParty, { target, anchor, props: { tid, keys: trainer.k } }),
          );
        })
        .catch(window.reportError.bind(window));
      return;
    }
    if (host.matches('.v2-ch-plate')) {
      const kicker = host.querySelector('.v2-ch-kicker');
      const spine = host.querySelector('.v2-num-meta');
      const chapter = Number(section.id.slice(3));
      if (!kicker || !spine || !chapter) {
        return;
      }
      const original = kicker.textContent;
      const volume = spine.textContent;
      const act = isPostgame(section.id) ? 'POSTGAME' : 'ACT ' + chapterAct(section.id);
      const region = chapter >= 11 ? 'JOHTO' : 'UNOVA';
      const detail = original
        .replace(/^CHAPTER\s+\d+\s*·?\s*/iu, '')
        .replace(/\s*·\s*JOHTO ACT I{1,3}$/iu, '')
        .replace(/JOHTO · JOHTO APEX$/iu, 'JOHTO · APEX');
      kicker.textContent = [act, 'CH. ' + String(chapter).padStart(2, '0'), detail].filter(Boolean).join(' · ');
      spine.textContent = region + ' · ' + act;
      const lead = chapter === 10 ? host.querySelector('.lead-prose') : null;
      const cap = chapter === 10 ? host.querySelector('.v2-ch-cap-tag') : null;
      const oldLead = lead?.innerHTML;
      const oldCap = cap?.textContent;
      if (lead) {
        lead.textContent =
          'After beating Red on Mt. Silver, choose Continue at the title screen. Return to Unova for N’s Castle, the eastern routes, legendary hunts and League rematches.';
      }
      if (cap) {
        cap.textContent = 'POSTGAME';
      }
      mounted.set(host, () => {
        kicker.textContent = original;
        spine.textContent = volume;
        if (lead && oldLead) {
          lead.innerHTML = oldLead;
        }
        if (cap && oldCap) {
          cap.textContent = oldCap;
        }
      });
      return;
    }
    if (host.matches(gift)) {
      const props =
        trilogy && host.matches(starter)
          ? { id: 'v3-aspertia', starterSync: true }
          : { id: host.dataset['choiceGroup'] ?? host.id, source: host };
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
      if (!stage.code || !stage.title || host.querySelector(':scope > :not(.wt-stage-hdr,h4,p,.v2-stage-grid)')) {
        return;
      }
      const detail = host.querySelector<HTMLElement>(':scope > p,:scope > .v2-stage-grid')?.cloneNode(true) as
        | HTMLElement
        | undefined;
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
      replaceBlock(host, (target, anchor) =>
        mount(EventCard, {
          target,
          anchor,
          props: {
            event,
            track,
            content: content.cloneNode(true) as HTMLElement,
            reward: text('.ev-beat-rew'),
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
      const entries = rows.map((row) => row.querySelector('span')?.textContent ?? '');
      if (entries.some((entry) => !entry)) {
        return;
      }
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
      const atlas = window as Window & Partial<AtlasController>;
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
      const atlas = window as Window & Partial<AtlasController>;
      const entry: AtlasKeyEntry = {
        key: mapPin,
        label,
        track,
        mapPin,
        itemKey,
        tone: tid ? 'trainer' : number.startsWith('H') ? 'hidden' : 'item',
        code: number,
        detail: host.querySelector('.ak-sub')?.textContent?.trim(),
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
    for (const record of records) {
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
