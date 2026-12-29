import { mount, unmount } from 'svelte';
import TrainerFilters from './TrainerFilters.svelte';

export const trainerGridSelector =
  '.rt-details > .rt-grid,.rs-tr-wrap > .rs-tr-grid,.gym-tr-box > .rs-tr-grid,.gym-lead-card > .rs-tr-grid';

const MOSAIC_ROW_UNIT = 4;
const MOSAIC_ROW_GAP = 12;

export function attachTrainerMosaic(grid: HTMLElement): () => void {
  if (typeof window === 'undefined' || typeof ResizeObserver === 'undefined') {
    return () => {};
  }

  let frame = 0;

  const clearMosaic = (cards: HTMLElement[]) => {
    delete grid.dataset['mosaic'];
    for (const card of cards) {
      card.style.gridRowEnd = '';
    }
  };

  const layout = () => {
    frame = 0;
    const cards = Array.from(grid.children).filter((el): el is HTMLElement => el.matches('.rt-card'));
    const visible = cards.filter((card) => !card.hidden && card.offsetParent !== null);
    if (visible.length < 2) {
      clearMosaic(cards);
      return;
    }

    const style = window.getComputedStyle(grid);
    const cols = style.display === 'grid' ? style.gridTemplateColumns.trim().split(/\s+/).filter(Boolean).length : 0;
    if (cols < 2) {
      clearMosaic(cards);
      return;
    }

    grid.dataset['mosaic'] = '1';
    for (const card of cards) {
      if (card.hidden || card.offsetParent === null) {
        card.style.gridRowEnd = '';
        continue;
      }
      const height = Math.max(card.getBoundingClientRect().height, card.scrollHeight);
      if (height > 0) {
        const span = Math.ceil((height + MOSAIC_ROW_GAP) / MOSAIC_ROW_UNIT);
        const next = `span ${span}`;
        if (card.style.gridRowEnd !== next) {
          card.style.gridRowEnd = next;
        }
      }
    }
  };

  const schedule = () => {
    if (!frame) {
      frame = window.requestAnimationFrame(layout);
    }
  };

  const ro = new ResizeObserver(schedule);
  ro.observe(grid);

  const observeCards = () => {
    for (const child of grid.children) {
      if (child.matches('.rt-card')) {
        ro.observe(child);
        const party = child.querySelector(':scope > .rt-party');
        if (party) {
          ro.observe(party);
        }
      }
    }
  };
  observeCards();

  const mo = new MutationObserver(() => {
    observeCards();
    schedule();
  });
  mo.observe(grid, { childList: true, attributes: true, attributeFilter: ['hidden', 'style', 'class'] });

  let disposed = false;
  void document.fonts?.ready.then(() => {
    if (!disposed) {
      schedule();
    }
  });

  layout();

  return () => {
    disposed = true;
    if (frame) {
      window.cancelAnimationFrame(frame);
    }
    ro.disconnect();
    mo.disconnect();
    const cards = Array.from(grid.children).filter((el): el is HTMLElement => el.matches('.rt-card'));
    clearMosaic(cards);
  };
}

export function attachTrainerFilters(grid: HTMLElement) {
  const disposeMosaic = attachTrainerMosaic(grid);
  const panel = grid.matches('.rt-details > .rt-grid');
  if (!panel && grid.querySelectorAll(':scope > .rt-card').length < 4) {
    return disposeMosaic;
  }
  // Older offline chapter snapshots include a static toolbar before the grid.
  if (panel && grid.previousElementSibling?.matches('.rt-controls')) {
    grid.previousElementSibling.remove();
  }
  const host = grid.ownerDocument.createElement('div');
  grid.before(host);
  const component = mount(TrainerFilters, { target: host, props: { grid } });
  return () => {
    disposeMosaic();
    void unmount(component);
    host.remove();
  };
}
