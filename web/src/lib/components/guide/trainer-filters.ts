import { mount, unmount } from 'svelte';
import TrainerFilters from './TrainerFilters.svelte';

export const trainerGridSelector =
  '.rt-details > .rt-grid,.rs-tr-wrap > .rs-tr-grid,.gym-tr-box > .rs-tr-grid,.gym-lead-card > .rs-tr-grid';

export function attachTrainerFilters(grid: HTMLElement) {
  const panel = grid.matches('.rt-details > .rt-grid');
  if (!panel && grid.querySelectorAll(':scope > .rt-card').length < 4) {
    return;
  }
  // Older offline chapter snapshots include a static toolbar before the grid.
  if (panel && grid.previousElementSibling?.matches('.rt-controls')) {
    grid.previousElementSibling.remove();
  }
  const host = grid.ownerDocument.createElement('div');
  grid.before(host);
  const component = mount(TrainerFilters, { target: host, props: { grid } });
  return () => {
    void unmount(component);
    host.remove();
  };
}
