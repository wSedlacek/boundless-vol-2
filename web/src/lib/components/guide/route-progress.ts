import { countTrackerCompletion } from '../../guide/tracker';

const routeKeys = new WeakMap<HTMLElement, readonly string[]>();

// Only the selected floor's pickup checkboxes exist in the DOM.
export function routeProgress(keys: readonly string[]) {
  return (spread: HTMLElement) => {
    routeKeys.set(spread, keys);
    syncRouteFolioProgressV2(spread);
    return () => {
      routeKeys.delete(spread);
    };
  };
}

export function syncRouteFolioProgressV2(spread: HTMLElement): void {
  const { done, total } = countTrackerCompletion(spread, {
    syncRowClasses: true,
    additionalKeys: routeKeys.get(spread) ?? [],
  });
  const hdr = spread.querySelector<HTMLElement>(':scope > .rs-main-sec > .rs-hdr, :scope > .rs-hdr');
  if (!hdr) {
    return;
  }
  const doc = hdr.ownerDocument;
  let controls = hdr.querySelector<HTMLElement>('.ed-route-hdr-acts');
  if (!total) {
    controls?.remove();
    hdr.querySelector('[data-v2-rf-prog-line]')?.remove();
    delete hdr.dataset['edRouteHdr'];
    return;
  }
  if (!controls) {
    controls = doc.createElement('div');
    controls.className = 'ed-route-hdr-acts v2-rf-ctrls inline-flex items-center gap-1.5 ml-auto shrink-0';
    hdr.append(controls);
  }
  controls.querySelector('[data-ed-hide-done]')?.remove();
  hdr.dataset['edRouteHdr'] = '1';
  let badge = controls.querySelector<HTMLElement>('[data-ed-route-prog]');
  if (!badge) {
    badge = doc.createElement('span');
    badge.className = 'ed-route-prog v2-rf-prog v2-mono';
    badge.dataset['edRouteProg'] = '1';
    controls.append(badge);
  }
  const label = `${done} / ${total} DONE`;
  if (badge.textContent !== label) {
    badge.textContent = label;
  }
  badge.classList.toggle('is-complete', done === total);
  badge.title = `${done} of ${total} checklist items completed in this route`;
  let line = hdr.querySelector<HTMLElement>('[data-v2-rf-prog-line]');
  if (!line) {
    line = doc.createElement('div');
    line.className = 'v2-rf-prog-line';
    line.dataset['v2RfProgLine'] = '1';
    line.setAttribute('aria-hidden', 'true');
    hdr.append(line);
  }
  line.style.width = `${Math.round((done / total) * 100)}%`;
}
