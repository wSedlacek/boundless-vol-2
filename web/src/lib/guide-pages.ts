import { journeySteps } from './guide/journey-steps';
import type { GuideEdition } from './state.svelte';
import { actOneChapterForAnchor } from './act-one-index';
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

// Two stops begin inside a chapter, at its final group of battle cards.
export function createGuidePages(root: HTMLElement, edition: GuideEdition, requested?: string) {
  const stops = guideStops(edition);
  let index = -1;

  function divide(section: HTMLElement) {
    if (!stops.some((stop) => stop.chapter === section.id && stop.id !== section.id)) {
      return;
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
  }

  function resolve(id: string, target?: Element | null) {
    const owner = !target && actOneChapterForAnchor(id);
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
    activeActChapter.set(page.chapter.startsWith('v3-ch-') ? page.chapter : '');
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
