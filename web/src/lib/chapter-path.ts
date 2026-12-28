import type { GuideEdition } from './state.svelte';

export function isChapter(id: string) {
  return /^(?:toc|ch-(?:[1-9]|1[0-3])|v3-ch-[1-9]|v3-a3-(?:[1-9]|10)|v3-sinnoh|unova-backtracking|boss-shauntal|boss-red)$/u.test(
    id,
  );
}

export function chapterPath(id: string, edition: GuideEdition) {
  if (id === 'view-guide') {
    return '/';
  }
  const page = id
    .replace(/^v3-ch-/u, 'bw1-')
    .replace(/^v3-a3-/u, 'act3-')
    .replace(/^v3-sinnoh$/u, 'sinnoh');
  return '/guide/' + (id.startsWith('v3-') ? 'vol3' : edition) + '/' + page;
}

export function parseChapter(volume?: string, slug?: string): { edition: GuideEdition; anchor: string } | undefined {
  if ((volume !== 'vol2' && volume !== 'vol3') || !slug) {
    return;
  }
  const id =
    volume === 'vol3'
      ? slug
          .replace(/^bw1-/u, 'v3-ch-')
          .replace(/^act3-/u, 'v3-a3-')
          .replace(/^sinnoh$/u, 'v3-sinnoh')
      : slug;
  if (volume === 'vol3' && (id === 'ch-11' || id === 'ch-12')) {
    return undefined;
  }
  if (isChapter(id) && (volume === 'vol3' || !id.startsWith('v3-'))) {
    return { edition: volume, anchor: id };
  }
  return undefined;
}
