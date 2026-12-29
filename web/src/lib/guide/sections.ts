import type { GuideEdition } from '../state.svelte';
import { ACT_ONE_CHAPTERS, actOneTargetForAnchor } from '../act-one-index';
import { ACT_THREE_CHAPTERS, actThreeTargetForAnchor } from '../act-three-index';
import { KANTO_CHAPTER_META, SINNOH_CHAPTER_META, regionalTargetForAnchor } from '../regional-index';
import type { SectionMeta } from '../types';

export interface ChapterIntro {
  id: string;
  objectives: ReadonlyArray<string>;
  highlights: ReadonlyArray<string>;
}

export type GuideSection = SectionMeta & {
  index: number;
  trilogy: boolean;
  act?: 'act1' | 'act3' | 'kanto' | 'sinnoh';
};

export function guideSections(edition: GuideEdition, sections: readonly SectionMeta[]): GuideSection[] {
  const trilogy = edition === 'unwritten';
  const actLists = {
    act1: ACT_ONE_CHAPTERS,
    act3: ACT_THREE_CHAPTERS,
    kanto: KANTO_CHAPTER_META,
    sinnoh: SINNOH_CHAPTER_META,
  } as const;
  function chapters(act: keyof typeof actLists) {
    return actLists[act].map((chapter, index) => ({
      id: chapter.id,
      className: 'chapter',
      style: '--ch-accent:' + chapter.accent,
      headerHtml: '',
      chunkUrl: '',
      index,
      trilogy,
      act,
    }));
  }
  return [
    ...(trilogy ? [...chapters('act1'), ...chapters('act3'), ...chapters('kanto'), ...chapters('sinnoh')] : []),
    ...sections.map((sec, index) => ({ ...sec, index, trilogy })),
  ];
}

export function walkthroughTargetForAnchor(id: string): { chapter: string; block?: number } | undefined {
  return actOneTargetForAnchor(id) ?? actThreeTargetForAnchor(id) ?? regionalTargetForAnchor(id);
}
