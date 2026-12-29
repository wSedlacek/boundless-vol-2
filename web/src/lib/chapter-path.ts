import type { GuideEdition } from './state.svelte';

export function isChapter(id: string) {
  return /^(?:toc|ch-(?:[1-9]|1[0-3])|v3-ch-[1-9]|v3-a3-(?:[1-9]|10)|v3-kanto-[1-4]|v3-sinnoh-(?:[1-9]|10)|unova-backtracking|boss-shauntal|boss-red)$/u.test(
    id,
  );
}

export function chapterPath(id: string, _edition: GuideEdition = 'unwritten') {
  if (id === 'view-guide') {
    return '/';
  }
  const page = id
    .replace(/^v3-ch-/u, 'bw1-')
    .replace(/^v3-a3-/u, 'act3-')
    .replace(/^v3-kanto-/u, 'kanto-')
    .replace(/^v3-sinnoh-/u, 'sinnoh-');
  return '/guide/unwritten/' + page;
}

export function parseChapter(volume?: string, slug?: string): { edition: GuideEdition; anchor: string } | undefined {
  if (volume !== 'unwritten' || !slug) {
    return;
  }
  const id = slug
    .replace(/^bw1-/u, 'v3-ch-')
    .replace(/^act3-/u, 'v3-a3-')
    .replace(/^kanto$/u, 'v3-kanto-1')
    .replace(/^kanto-/u, 'v3-kanto-')
    .replace(/^sinnoh$/u, 'v3-sinnoh-1')
    .replace(/^sinnoh-/u, 'v3-sinnoh-');
  if (id === 'ch-11' || id === 'ch-12') {
    return undefined;
  }
  if (isChapter(id)) {
    return { edition: 'unwritten', anchor: id };
  }
  return undefined;
}
