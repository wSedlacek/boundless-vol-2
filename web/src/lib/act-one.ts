import type * as ActOne from './act-one-full';
import type ActOneChapter from './components/guide/ActOneChapter.svelte';
import type ActThreeChapter from './components/guide/ActThreeChapter.svelte';

let data: typeof ActOne | undefined;
let chapter: typeof ActOneChapter | undefined;
let chapterThree: typeof ActThreeChapter | undefined;
let pending: Promise<void> | undefined;

/** Act 1 & Act 3 rosters, maps and wild tables. Undefined until loadActOne() finishes. */
export function actOne() {
  return data;
}

export function actOneChapter() {
  return chapter;
}

export function actThreeChapter() {
  return chapterThree;
}

export async function loadActOneData(): Promise<void> {
  data ??= await import('./act-one-full');
}

async function readActOne() {
  try {
    const [view, viewThree] = await Promise.all([
      import('./components/guide/ActOneChapter.svelte'),
      import('./components/guide/ActThreeChapter.svelte'),
      loadActOneData(),
    ]);
    chapter = view.default;
    chapterThree = viewThree.default;
  } finally {
    // The next call retries a failed download.
    pending = undefined;
  }
}

export function loadActOne(): Promise<void> {
  if (chapter && chapterThree) {
    return Promise.resolve();
  }
  pending ??= readActOne();
  return pending;
}
