import type * as ActOne from './act-one-full';
import type ActOneChapter from './components/guide/ActOneChapter.svelte';

let data: typeof ActOne | undefined;
let chapter: typeof ActOneChapter | undefined;
let pending: Promise<void> | undefined;

/** Act 1 rosters, maps and wild tables. Undefined until loadActOne() finishes. */
export function actOne() {
  return data;
}

export function actOneChapter() {
  return chapter;
}

export async function loadActOneData(): Promise<void> {
  data ??= await import('./act-one-full');
}

async function readActOne() {
  try {
    const [view] = await Promise.all([import('./components/guide/ActOneChapter.svelte'), loadActOneData()]);
    chapter = view.default;
  } finally {
    // The next call retries a failed download.
    pending = undefined;
  }
}

export function loadActOne(): Promise<void> {
  if (chapter) {
    return Promise.resolve();
  }
  pending ??= readActOne();
  return pending;
}
