import type { GuideEdition } from '../state.svelte';
import { ACT_ONE_CHAPTERS } from '../act-one-index';
import { ACT_THREE_CHAPTERS } from '../act-three-index';
import { VOL3_SINNOH_CHAPTER } from '../vol3-sinnoh';
import type { SectionMeta } from '../types';

export interface ChapterIntro {
  id: string;
  objectives: ReadonlyArray<string>;
  highlights: ReadonlyArray<string>;
}

export type GuideSection = SectionMeta & {
  index: number;
  trilogy: boolean;
  act?: 'act1' | 'act3' | 'sinnoh';
};

export function guideSections(edition: GuideEdition, sections: readonly SectionMeta[]): GuideSection[] {
  const trilogy = edition === 'vol3';
  function chapters(act: 'act1' | 'act3') {
    const list = act === 'act1' ? ACT_ONE_CHAPTERS : ACT_THREE_CHAPTERS;
    return list.map((chapter, index) => ({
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
  const sinnohSection: GuideSection = {
    id: VOL3_SINNOH_CHAPTER.id,
    className: 'chapter',
    style: '--ch-accent:' + VOL3_SINNOH_CHAPTER.accent,
    headerHtml: '',
    chunkUrl: '',
    index: 0,
    trilogy,
    act: 'sinnoh',
  };
  return [
    ...(trilogy ? [...chapters('act1'), ...chapters('act3'), sinnohSection] : []),
    ...sections.map((sec, index) => ({ ...sec, index, trilogy })),
  ];
}
