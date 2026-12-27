const pending = new WeakMap<Element, () => void>();
const near = new Set<Element>();
const ahead = new Set<Element>();
let observer: IntersectionObserver | undefined;
let lookahead: IntersectionObserver | undefined;
let frame = 0;
let timer = 0;
let resumeAt = 0;

export function showNearby(node: Element) {
  pending.get(node)?.();
}

// Intersection delivery runs before paint. Give the browser a chance to paint
// between cards even when a fling brings a whole row into range at once.
function schedule() {
  if (frame) {
    return;
  }
  clearTimeout(timer);
  if (near.size) {
    frame = requestAnimationFrame(() => {
      frame = 0;
      timer = window.setTimeout(prepareNext, 0);
    });
  } else if (ahead.size) {
    timer = window.setTimeout(prepareNext, Math.max(55, resumeAt - performance.now()));
  }
}

function prepareNext() {
  if (!near.size && performance.now() < resumeAt) {
    schedule();
    return;
  }
  const queue = near.size ? near : ahead;
  const node = queue.values().next().value;
  if (node) {
    queue.delete(node);
    if (node.isConnected) {
      showNearby(node);
    }
    schedule();
  }
}

function onScroll() {
  resumeAt = performance.now() + 180;
  if (!near.size && ahead.size) {
    schedule();
  }
}

function observe(queue: Set<Element>, rootMargin: string) {
  return new IntersectionObserver(
    (entries) => {
      for (const entry of entries) {
        const node = entry.target;
        if (!entry.isIntersecting || !pending.has(node)) {
          queue.delete(node);
        } else if (
          queue === near &&
          entry.boundingClientRect.top < innerHeight &&
          entry.boundingClientRect.bottom > 0
        ) {
          showNearby(node);
        } else {
          queue.add(node);
        }
      }
      schedule();
    },
    { rootMargin },
  );
}

export function whenNearby(node: HTMLElement, height: number, mount: () => void) {
  if (typeof IntersectionObserver === 'undefined') {
    mount();
    return;
  }
  if (!observer) {
    observer = observe(near, '1500px 0px');
    lookahead = observe(ahead, '0px 0px 4800px');
    window.addEventListener('scroll', onScroll, { passive: true });
  }
  node.style.minHeight = height + 'px';
  function cancel() {
    observer?.unobserve(node);
    lookahead?.unobserve(node);
    near.delete(node);
    ahead.delete(node);
    pending.delete(node);
    node.style.removeProperty('min-height');
  }
  pending.set(node, () => {
    const previous = node.getBoundingClientRect().bottom;
    cancel();
    mount();
    // Preserve reading position on reverse scroll in WebKit.
    if (previous < 0 && window.scrollY > 0) {
      const shift = node.getBoundingClientRect().bottom - previous;
      if (Math.abs(shift) >= 1) {
        window.scrollBy({ top: shift, behavior: 'instant' });
      }
    }
  });
  observer.observe(node);
  lookahead?.observe(node);
  return cancel;
}
