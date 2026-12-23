// The build places stylesheets after this script. Requests made here do not wait for them.
declare const __CHAPTER_ASSETS__: Readonly<Record<string, readonly string[]>>;

function preload(href: string, as: 'image' | 'fetch'): void {
  const link = document.createElement('link');
  link.rel = 'preload';
  link.as = as;
  if (as === 'fetch') {
    link.crossOrigin = 'anonymous';
  }
  link.fetchPriority = 'high';
  link.href = href;
  document.head.append(link);
}

const assets: typeof __CHAPTER_ASSETS__ = __CHAPTER_ASSETS__;
const chapter = /^\/guide\/vol[23]\/([^/]+)/.exec(location.pathname)?.[1];
const [art, chunk] = (chapter && assets[chapter]) || [];
if (art) {
  preload(art, 'image');
}
if (chunk) {
  preload(chunk, 'fetch');
}
