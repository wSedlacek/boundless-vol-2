import { isHtmlElement } from './dom-guards';

/**
 * Topmost-modal shortcuts: J activates `.gm-walk-btn`; D toggles a single tracker checkbox.
 * D is disabled on multi-checkbox modals (Tracker, map drawer) to prevent accidental toggles.
 */

const MODAL_ROOTS = [
  '.guide-modal.is-open',
  '.atlas-modal.is-open',
  '.wm-modal:not(.wm-page)[data-state=open]',
  '#view-map:not([hidden]) .wm-page',
];

const MODAL_ROOT_SELECTOR = MODAL_ROOTS.join(',');
const STATIC_MODAL_IDS = ['guide-modal', 'atlas-modal', 'view-map'] as const;
const PORTAL_MODAL_SELECTOR = '.wm-modal:not(.wm-page)';
const RESIZE_DEBOUNCE_MS = 120;

const KEY = 'j';
const DONE_KEY = 'd';

function isVisible(el: HTMLElement): boolean {
  if (!el.isConnected) {
    return false;
  }

  const r = el.getBoundingClientRect();

  if (r.width === 0 || r.height === 0) {
    return false;
  }

  const cs = getComputedStyle(el);

  return cs.visibility !== 'hidden' && cs.display !== 'none';
}

/** Cheap check before touching layout/computed styles or elementFromPoint. */
function hasOpenModal(): boolean {
  return typeof document !== 'undefined' && document.querySelector(MODAL_ROOT_SELECTOR) !== null;
}

/** Top-most open modal: whichever root contains the element at the viewport centre */
function topModal(): HTMLElement | null {
  if (!hasOpenModal()) {
    return null;
  }

  const open = MODAL_ROOTS.flatMap((s) => [...document.querySelectorAll<HTMLElement>(s)]).filter(isVisible);

  if (open.length === 0) {
    return null;
  }

  if (open.length === 1) {
    return open[0] ?? null;
  }

  const hit = document.elementFromPoint(window.innerWidth / 2, window.innerHeight / 2);

  return open.find((m) => hit && m.contains(hit)) || open.at(-1) || null;
}

function findDoneIn(modal: HTMLElement | null): HTMLInputElement | null {
  if (!modal) {
    return null;
  }

  const cbs = [...modal.querySelectorAll<HTMLInputElement>('input.trk-cb[data-trk]')].filter(isVisible);

  return cbs.length === 1 ? (cbs[0] ?? null) : null;
}

function findJumpIn(modal: HTMLElement | null): HTMLElement | null {
  if (!modal) {
    return null;
  }

  const btns = [...modal.querySelectorAll<HTMLElement>('.gm-walk-btn')].filter(isVisible);

  return btns.find((b) => !b.classList.contains('is-sec')) || btns[0] || null;
}

/** The modal's subject checkbox: its one visible tracker checkbox (none / several → no target) */
export function findDoneTarget(): HTMLInputElement | null {
  return findDoneIn(topModal());
}

/** The modal's primary jump: first visible non-secondary jump button, else the first jump button */
export function findJumpTarget(): HTMLElement | null {
  return findJumpIn(topModal());
}

let _marked: HTMLElement | null = null;
let _markedDone: HTMLElement | null = null;
let _raf = 0;

function clearHints(): void {
  if (_marked) {
    delete _marked.dataset['kbd'];
    _marked = null;
  }

  if (_markedDone) {
    delete _markedDone.dataset['kbd'];
    _markedDone = null;
  }
}

function tagHint(el: HTMLElement, key: string, fallback: string): void {
  el.dataset['kbd'] = key;

  if (!el.title.includes(`(${key})`)) {
    el.title = `${el.title || el.textContent?.trim() || fallback} (${key})`;
  }
}

function refreshHint(): void {
  _raf = 0;

  if (!hasOpenModal()) {
    clearHints();
    return;
  }

  const modal = topModal();
  const target = findJumpIn(modal);

  if (target !== _marked) {
    if (_marked) {
      delete _marked.dataset['kbd'];
    }

    _marked = target;

    if (target) {
      tagHint(target, KEY.toUpperCase(), 'Jump');
    }
  }

  const done = findDoneIn(modal);

  if (done !== _markedDone) {
    if (_markedDone) {
      delete _markedDone.dataset['kbd'];
    }

    _markedDone = done;

    if (done) {
      tagHint(done, DONE_KEY.toUpperCase(), 'Mark as done');
    }
  }
}

function scheduleRefresh(): void {
  if (!_raf) {
    _raf = requestAnimationFrame(refreshHint);
  }
}

function isTyping(t: EventTarget | null): boolean {
  const el = isHtmlElement(t) ? t : null;

  if (!el || el.matches('input.trk-cb[type="checkbox"]')) {
    return false;
  }

  return el.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName);
}

function isStaticContainerOpen(el: HTMLElement): boolean {
  if (el.id === 'view-map') {
    return !el.hidden;
  }

  return el.classList.contains('is-open');
}

function isPortalNode(node: Element): boolean {
  return node.matches(PORTAL_MODAL_SELECTOR) || node.querySelector(PORTAL_MODAL_SELECTOR) !== null;
}

let _dispose: (() => void) | null = null;

export function initModalShortcuts(): () => void {
  if (typeof document === 'undefined') {
    return () => {};
  }

  if (_dispose) {
    return _dispose;
  }

  const controller = new AbortController();
  const { signal } = controller;
  const subtreeObservers = new Map<Element, MutationObserver>();
  const watchedStatic = new Set<HTMLElement>();
  let resizeTimer = 0;

  const watchSubtree = (el: Element): void => {
    if (subtreeObservers.has(el)) {
      return;
    }

    const observer = new MutationObserver(() => {
      scheduleRefresh();
    });
    observer.observe(el, {
      subtree: true,
      childList: true,
      attributes: true,
      attributeFilter: ['class', 'hidden', 'data-state'],
    });
    subtreeObservers.set(el, observer);
  };

  const unwatchSubtree = (el: Element): void => {
    const observer = subtreeObservers.get(el);

    if (observer) {
      observer.disconnect();
      subtreeObservers.delete(el);
    }
  };

  const syncObservedModals = (): void => {
    const activeTargets = new Set<Element>();

    for (const id of STATIC_MODAL_IDS) {
      const el = document.getElementById(id);

      if (!el) {
        continue;
      }

      if (!watchedStatic.has(el)) {
        watchedStatic.add(el);
        staticAttrObserver.observe(el, {
          attributes: true,
          attributeFilter: ['class', 'hidden', 'open'],
        });
      }

      if (isStaticContainerOpen(el)) {
        activeTargets.add(el);
        watchSubtree(el);
      }
    }

    for (const child of document.body.children) {
      if (isPortalNode(child)) {
        activeTargets.add(child);
        watchSubtree(child);
      }
    }

    for (const el of subtreeObservers.keys()) {
      if (!activeTargets.has(el) || !el.isConnected) {
        unwatchSubtree(el);
      }
    }
  };

  const staticAttrObserver = new MutationObserver(() => {
    syncObservedModals();
    scheduleRefresh();
  });

  // Direct children of document.body only (subtree: false) to detect Bits UI portal mount/unmount.
  const bodyPortalObserver = new MutationObserver(() => {
    syncObservedModals();
    scheduleRefresh();
  });
  bodyPortalObserver.observe(document.body, { childList: true, subtree: false });

  document.addEventListener(
    'keydown',
    (e) => {
      const k = e.key.toLowerCase();

      if ((k !== KEY && k !== DONE_KEY) || e.metaKey || e.ctrlKey || e.altKey || e.repeat) {
        return;
      }

      if (isTyping(e.target)) {
        return;
      }

      const target = k === KEY ? findJumpTarget() : findDoneTarget();

      if (!target) {
        return;
      }

      e.preventDefault();
      // A real click toggles the checkbox and fires the tracker's document-level change handler
      target.click();
    },
    { signal },
  );

  window.addEventListener(
    'resize',
    () => {
      if (!hasOpenModal()) {
        return;
      }

      if (resizeTimer) {
        window.clearTimeout(resizeTimer);
      }

      resizeTimer = window.setTimeout(() => {
        resizeTimer = 0;
        scheduleRefresh();
      }, RESIZE_DEBOUNCE_MS);
    },
    { passive: true, signal },
  );

  syncObservedModals();
  scheduleRefresh();

  const dispose = (): void => {
    controller.abort();
    staticAttrObserver.disconnect();
    bodyPortalObserver.disconnect();

    for (const observer of subtreeObservers.values()) {
      observer.disconnect();
    }

    subtreeObservers.clear();
    watchedStatic.clear();

    if (resizeTimer) {
      window.clearTimeout(resizeTimer);
      resizeTimer = 0;
    }

    if (_raf) {
      cancelAnimationFrame(_raf);
      _raf = 0;
    }

    clearHints();
    _dispose = null;
  };

  _dispose = dispose;

  return dispose;
}

import.meta.hot?.dispose(() => {
  _dispose?.();
});
