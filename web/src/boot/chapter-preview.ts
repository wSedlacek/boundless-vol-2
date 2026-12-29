declare const __CHAPTER_PREVIEWS__: Readonly<Record<string, string>>;

const root = document.documentElement.dataset;
const previews: typeof __CHAPTER_PREVIEWS__ = __CHAPTER_PREVIEWS__;

function readsEnglish(): boolean {
  try {
    return (localStorage.getItem('bb2_guide_lang_v1') || 'en') === 'en';
  } catch {
    return true;
  }
}

function showPreview(section: string): void {
  const nested = section !== (location.hash.slice(1) || section);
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
