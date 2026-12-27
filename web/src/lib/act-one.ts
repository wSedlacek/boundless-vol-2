import type * as ActOne from './act-one-full';
import type WalkthroughChapter from './components/guide/WalkthroughChapter.svelte';

let data: typeof ActOne | undefined;
let chapter: typeof WalkthroughChapter | undefined;
let pending: Promise<void> | undefined;

/** Act 1 & Act 3 rosters, maps and wild tables. Undefined until loadActOne() finishes. */
export function actOne() {
  return data;
}

export function walkthroughChapter() {
  return chapter;
}

export async function loadActOneData(): Promise<void> {
  data ??= await import('./act-one-full');
}

async function readActOne() {
  try {
    const [view] = await Promise.all([import('./components/guide/WalkthroughChapter.svelte'), loadActOneData()]);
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
