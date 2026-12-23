declare const __CHAPTER_PREVIEWS__: Readonly<Record<string, string>>;

const root = document.documentElement.dataset;
const previews: typeof __CHAPTER_PREVIEWS__ = __CHAPTER_PREVIEWS__;

// A nested anchor can sit between two dots. Reuse the measured fill
// for this tab while the chapter's blocks are still absent.
function savedFill(section: string): number | undefined {
  try {
    const saved = JSON.parse(sessionStorage.getItem('bb2:journey') ?? 'null');
    const matches = saved?.hash === location.hash && saved.width === innerWidth && saved.section === section;
    return matches && Number.isFinite(saved.fill) && saved.fill >= 0 && saved.fill <= 1 ? saved.fill : undefined;
  } catch {
    return undefined;
  }
}

function readsEnglish(): boolean {
  try {
    return (localStorage.getItem('bb2_guide_lang_v1') || 'en') === 'en';
  } catch {
    return true;
  }
}

function showPreview(section: string): void {
  const nested = section !== (location.hash.slice(1) || section);
  const fill = savedFill(section);
  if (fill !== undefined) {
    root['bootFill'] = String(fill);
  } else if (nested) {
    root['pendingProgress'] = '1';
  }
  const chapter = previews[section];
  const loader = document.getElementById('chapter-loading');
  if (!chapter || nested || !loader?.firstElementChild || !readsEnglish()) {
    return;
  }
  const preview = document.createElement('div');
  preview.className = 'chapter';
  preview.inert = true;
  preview.innerHTML = chapter;
  loader.replaceChildren(loader.firstElementChild, preview);
  loader.classList.add('page-shell');
}

if (root['ssrHash'] && root['bootSection']) {
  showPreview(root['bootSection']);
}
