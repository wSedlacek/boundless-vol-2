import { ACT_ONE_CHAPTERS } from '../act-one-index';
import { getEditorialArtUrl } from '../editorial-art';
import { chapterArtSlug } from './editorial-chapters';

// Keeping the element holds the decoded image, so the page can paint it at once.
const warmed = new Map<string, HTMLImageElement>();

/** Starts loading a chapter's opening artwork. Returns the image while it is still pending. */
export function warmChapterArt(id: string): HTMLImageElement | null {
  const slug = ACT_ONE_CHAPTERS.find((chapter) => chapter.id === id)?.artSlug ?? chapterArtSlug(id);
  if (!slug) {
    return null;
  }
  let img = warmed.get(slug);
  if (!img) {
    img = new Image();
    img.src = getEditorialArtUrl(slug);
    warmed.set(slug, img);
    img.addEventListener('error', () => warmed.delete(slug), { once: true });
  }
  return img.complete ? null : img;
}
