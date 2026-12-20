import { writable } from 'svelte/store';

type Stop = { id: string; title: string; chapter: string };
export const guidePager = writable<{ previous: Stop | undefined; next: Stop | undefined } | null>(null);

// The ribbon is the source of truth for both the order and the labels.
// Two stops begin inside a chapter, at its final group of battle cards.
export function createGuidePages(root: HTMLElement, steps: HTMLElement[]) {
  const stops = steps.map(({ dataset }) => ({
    id: dataset['sec'] ?? '',
    title: dataset['title'] ?? '',
    chapter: dataset['fallbackSec'] ?? dataset['sec'] ?? '',
  }));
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
    const chapter = target?.closest('.chapter');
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
    root.dataset['milestone'] = page.id;
    for (const section of root.querySelectorAll(':scope > .chapter')) {
      section.toggleAttribute('data-page-active', section.id === page.chapter);
    }
    root.toggleAttribute('data-page-battles', page.id !== page.chapter);
    guidePager.set({ previous: stops[index - 1], next: stops[index + 1] });
  }

  for (const section of root.querySelectorAll<HTMLElement>(':scope > .chapter:not(.lazy-sec)')) {
    divide(section);
  }
  select(Math.max(0, resolve(root.dataset['milestone'] || 'view-guide')));
  return {
    divide,
    resolve,
    select,
    get index() {
      return index;
    },
  };
}
