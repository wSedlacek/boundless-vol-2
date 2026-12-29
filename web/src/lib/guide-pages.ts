import { journeySteps } from './guide/journey-steps';
import type { GuideEdition } from './state.svelte';
import { actOneChapterForAnchor } from './act-one-index';
import { actThreeChapterForAnchor } from './act-three-index';
import { regionalChapterForAnchor } from './regional-index';
import { writable } from 'svelte/store';

export const activeActChapter = writable('');

function guideStops(edition: GuideEdition) {
  return journeySteps(edition).map(({ sec, title, fallbackSec }) => ({
    id: sec,
    title: (title ?? '').replace(/\s*\((?:Cap|Lv)\s+[^()]+\)$/u, ''),
    chapter: fallbackSec ?? sec,
  }));
}

export function guidePager(edition: GuideEdition, page: string) {
  const stops = guideStops(edition);
  const index = stops.findIndex((stop) => stop.id === page);
  const current = stops[index];
  return current ? { current, previous: stops[index - 1], next: stops[index + 1] } : null;
}

function resetDivide(section: HTMLElement) {
  const tailAtlas = section.querySelector<HTMLElement>(':scope > .atlas-box[data-page-tail]');
  const mainStack = section.querySelector<HTMLElement>(':scope > .atlas-box:not([data-page-tail]) > .atlas-stack');
  const tailStack = tailAtlas?.querySelector<HTMLElement>(':scope > .atlas-stack');
  if (tailAtlas && mainStack && tailStack) {
    while (tailStack.firstElementChild) {
      mainStack.append(tailStack.firstElementChild);
    }
    tailAtlas.remove();
  }
  for (const child of section.children) {
    child.removeAttribute('data-page-tail');
    child.removeAttribute('data-page-tail-first');
  }
  delete section.dataset['pageSplitEdition'];
}

// Two stops begin inside a chapter, at its final group of battle cards.
export function createGuidePages(root: HTMLElement, edition: GuideEdition, requested?: string) {
  const stops = guideStops(edition);
  let index = -1;

  function divide(section: HTMLElement) {
    if (!stops.some((stop) => stop.chapter === section.id && stop.id !== section.id)) {
      return;
    }
    if (section.dataset['pageSplitEdition'] === edition && section.querySelector(':scope > [data-page-tail-first]')) {
      return;
    }
    if (section.dataset['pageSplitEdition'] && section.dataset['pageSplitEdition'] !== edition) {
      resetDivide(section);
    }
    if (edition === 'unwritten' && section.id === 'ch-9') {
      const atlas = section.querySelector<HTMLElement>(':scope > .atlas-box');
      const stack = atlas?.querySelector<HTMLElement>(':scope > .atlas-stack');
      const victoryRoadStart = stack?.querySelector<HTMLElement>(':scope > .vblock[data-vb="3"]');
      if (atlas && stack && victoryRoadStart) {
        const tailAtlas = section.ownerDocument.createElement('div');
        tailAtlas.className = 'atlas-box';
        tailAtlas.dataset['ch'] = 'ch-9';
        tailAtlas.setAttribute('data-page-tail', '');
        tailAtlas.setAttribute('data-page-tail-first', '');
        const tailStack = section.ownerDocument.createElement('div');
        tailStack.className = 'atlas-stack';
        let vb: Element | null = victoryRoadStart;
        while (vb) {
          const next: Element | null = vb.nextElementSibling;
          tailStack.append(vb);
          vb = next;
        }
        tailAtlas.append(tailStack);
        // Keep Giant Chasm's extra encounter block (data-vb="18") in Act II before moving Victory Road & League to Post Game.
        const giantChasmEnc = section.querySelector<HTMLElement>(':scope > .vblock[data-vb="18"]');
        (giantChasmEnc ?? atlas).after(tailAtlas);
        let item: Element | null = tailAtlas.nextElementSibling;
        while (item) {
          item.setAttribute('data-page-tail', '');
          item = item.nextElementSibling;
        }
        section.dataset['pageSplitEdition'] = edition;
        return;
      }
    }
    if (section.id === 'ch-13') {
      const atlas = section.querySelector<HTMLElement>(':scope > .atlas-box');
      const stack = atlas?.querySelector<HTMLElement>(':scope > .atlas-stack');
      const mtSilverStart = stack?.querySelector<HTMLElement>(':scope > .vblock[data-vb="17"]');
      if (atlas && stack && mtSilverStart && !section.querySelector(':scope > [data-page-tail-first]')) {
        const tailAtlas = section.ownerDocument.createElement('div');
        tailAtlas.className = 'atlas-box';
        tailAtlas.dataset['ch'] = 'ch-13';
        tailAtlas.setAttribute('data-page-tail', '');
        tailAtlas.setAttribute('data-page-tail-first', '');
        const tailStack = section.ownerDocument.createElement('div');
        tailStack.className = 'atlas-stack';
        let vb: Element | null = mtSilverStart;
        while (vb) {
          const next: Element | null = vb.nextElementSibling;
          tailStack.append(vb);
          vb = next;
        }
        tailAtlas.append(tailStack);
        atlas.after(tailAtlas);
        let item: Element | null = tailAtlas.nextElementSibling;
        while (item) {
          item.setAttribute('data-page-tail', '');
          item = item.nextElementSibling;
        }
        section.dataset['pageSplitEdition'] = edition;
        return;
      }
    }
    const first = section.querySelector(':scope > .vblock[data-vb-cards="milestone"]');
    if (!first) {
      return;
    }
    first.setAttribute('data-page-tail-first', '');
    const heading = first.previousElementSibling;
    let item: Element | null = heading?.matches('.sec-subhdr') ? heading : first;
    while (item) {
      item.setAttribute('data-page-tail', '');
      item = item.nextElementSibling;
    }
    section.dataset['pageSplitEdition'] = edition;
  }

  function resolve(id: string, target?: Element | null) {
    const owner =
      !target && (actOneChapterForAnchor(id) || actThreeChapterForAnchor(id) || regionalChapterForAnchor(id));
    if (owner) {
      return stops.findIndex((stop) => stop.id === owner);
    }
    const chapter = target?.closest('.chapter');
    const parent = target?.closest<HTMLElement>('[data-page-owner]')?.dataset['pageOwner'];
    if (parent) {
      return stops.findIndex((stop) => stop.id === parent);
    }
    let next = stops.findIndex((stop) => stop.id === id);
    if (id === 'guide-end') {
      next = stops.length - 1;
    }
    if (next < 0 && chapter) {
      const tail = Boolean(target?.closest('[data-page-tail]'));
      next = stops.findIndex((stop) => stop.chapter === chapter.id && (stop.id !== stop.chapter) === tail);
    }
    if (next < 0 && (id === 'top' || (target && root.contains(target)))) {
      next = 0;
    }
    return next;
  }

  function select(next: number) {
    const page = stops[next];
    if (!page) {
      return;
    }
    index = next;
    activeActChapter.set(page.chapter);
    root.dataset['milestone'] = page.id;
    for (const section of root.querySelectorAll(':scope > .chapter')) {
      section.toggleAttribute('data-page-active', section.id === page.chapter);
    }
    for (const part of root.querySelectorAll<HTMLElement>(':scope > [data-page-owner]')) {
      part.hidden = part.dataset['pageOwner'] !== page.id;
    }
    root.toggleAttribute('data-page-battles', page.id !== page.chapter);
  }

  for (const section of root.querySelectorAll<HTMLElement>(':scope > .chapter:not(.lazy-sec)')) {
    divide(section);
  }
  const initial = requested ? resolve(requested) : -1;
  select(initial >= 0 ? initial : Math.max(0, resolve(root.dataset['milestone'] || 'view-guide')));
  return {
    divide,
    resolve,
    pageFor(id: string) {
      return stops[resolve(id, document.getElementById(id))]?.id;
    },
    select,
    get index() {
      return index;
    },
  };
}
