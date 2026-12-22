import type { GuideEdition } from '../state.svelte';
import { ACT_ONE_CHAPTERS } from '../act-one-index';
import type { SectionMeta } from '../types';

export interface ActOneIntro {
  id: string;
  objectives: ReadonlyArray<string>;
  highlights: ReadonlyArray<string>;
}

export type GuideSection = SectionMeta & {
  index: number;
  trilogy: boolean;
  actOne: boolean;
};

export function guideSections(edition: GuideEdition, sections: readonly SectionMeta[]): GuideSection[] {
  const trilogy = edition === 'vol3';
  const chapters = trilogy ? ACT_ONE_CHAPTERS : [];
  return [
    ...chapters.map((chapter, index) => ({
      id: chapter.id,
      className: 'chapter',
      style: '--ch-accent:' + chapter.accent,
      headerHtml: '',
      chunkUrl: '',
      index,
      trilogy,
      actOne: true,
    })),
    ...sections.map((sec, index) => ({
      ...sec,
      index,
      trilogy,
      actOne: false,
    })),
  ];
}
