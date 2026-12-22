import { getEditorialArtUrl } from '../editorial-art';
import { VOL3_HILBERT_CHAPTERS } from '../vol3-walkthrough';
import { chapterArtSlug } from './editorial-chapters';

// Keeping the element holds the decoded image, so the page can paint it at once.
const warmed = new Map<string, HTMLImageElement>();

/** Starts loading a chapter's opening artwork. Returns the image while it is still pending. */
export function warmChapterArt(id: string): HTMLImageElement | null {
  const slug = VOL3_HILBERT_CHAPTERS.find((chapter) => chapter.id === id)?.editorial.artSlug ?? chapterArtSlug(id);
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
