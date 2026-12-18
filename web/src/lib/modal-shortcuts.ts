/**
 * Keyboard shortcuts for whatever modal is on top:
 *   **J**  -  activate the modal's primary jump button (`.gm-walk-btn`, e.g. "Walkthrough →").
 *   **D**  -  toggle "done" on the modal's subject (its single tracker checkbox: caught / beaten / obtained).
 *
 * Targets are tagged with `data-kbd` (CSS shows a key hint on pointer devices) and re-evaluated
 * whenever modal content changes. D only acts when the modal has exactly one tracker checkbox, so
 * list-style modals (Tracker, map drawer) are never toggled by accident.
 */

const MODAL_ROOTS = [
  '.guide-modal.is-open',
  '.atlas-modal.is-open',
  '.wm-modal:not(.wm-page)[data-state=open]',
  '#view-map:not([hidden]) .wm-page',
];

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

/** Top-most open modal: whichever root contains the element at the viewport centre */
function topModal(): HTMLElement | null {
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

/** The modal's subject checkbox: its one visible tracker checkbox (none / several → no target) */
export function findDoneTarget(): HTMLInputElement | null {
  const modal = topModal();

  if (!modal) {
    return null;
  }

  const cbs = [...modal.querySelectorAll<HTMLInputElement>('input.trk-cb[data-trk]')].filter(isVisible);

  return cbs.length === 1 ? (cbs[0] ?? null) : null;
}

/** The modal's primary jump: first visible non-secondary jump button, else the first jump button */
export function findJumpTarget(): HTMLElement | null {
  const modal = topModal();

  if (!modal) {
    return null;
  }

  const btns = [...modal.querySelectorAll<HTMLElement>('.gm-walk-btn')].filter(isVisible);

  return btns.find((b) => !b.classList.contains('is-sec')) || btns[0] || null;
}

let _marked: HTMLElement | null = null;
let _markedDone: HTMLElement | null = null;
let _raf = 0;

function tagHint(el: HTMLElement, key: string, fallback: string) {
  el.dataset['kbd'] = key;

  if (!el.title.includes(`(${key})`)) {
    el.title = `${el.title || el.textContent?.trim() || fallback} (${key})`;
  }
}

function refreshHint() {
  _raf = 0;
  const target = findJumpTarget();

  if (target !== _marked) {
    if (_marked) {
      delete _marked.dataset['kbd'];
    }
    _marked = target;

    if (target) {
      tagHint(target, KEY.toUpperCase(), 'Jump');
    }
  }

  const done = findDoneTarget();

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

function scheduleRefresh() {
  if (!_raf) {
    _raf = requestAnimationFrame(refreshHint);
  }
}

function isTyping(t: EventTarget | null): boolean {
  const el = t as HTMLElement | null;

  if (!el) {
    return false;
  }

  return el.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName);
}

let _bound = false;

export function initModalShortcuts(): void {
  if (_bound || typeof document === 'undefined') {
    return;
  }

  _bound = true;
  document.addEventListener('keydown', (e) => {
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
  });
  // Modal open/close and content swaps (tabs, back/forward inside the guide modal) move the target
  // Guide hydration, sticky titles and progress updates never change which
  // dialog is on top. Keep portal insertion/removal and map view changes.
  new MutationObserver((records) => {
    for (const record of records) {
      if (record.target instanceof Element && record.target.closest('#view-guide, #site-header')) continue;
      scheduleRefresh();
      break;
    }
  }).observe(document.body, {
    subtree: true,
    childList: true,
    attributes: true,
    attributeFilter: ['class', 'hidden', 'data-state'],
  });
  window.addEventListener('resize', scheduleRefresh, { passive: true });
  scheduleRefresh();
}
