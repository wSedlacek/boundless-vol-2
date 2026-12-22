export const MODAL_SCROLL_SEL =
  '.gm-main, .gm-body, .trm-team-scroll, .dex-col-l, .dex-mv-tabs, .atlas-modal-body, .atlas-modal-vars, .atlas-modal-key, .ls-wrap, .gm-chip-wrap, .gm-loc-list, .dex-loc-list, .gm-tr-list, .tm-bag, .gm-list-scroll, .dex-form-track, .evo-scroll, .tbl-scroll, .wm-dr-scroll, .wm-map-wrap, .wm-canvas-wrap, .us-results, .us-body, .qr-modal-body';

/** Ref-counted body scroll lock shared by World Map, search, guide, and atlas modals. */
let _bodyLockCount = 0;
let _savedScrollY = 0;
let _cleanupViewportSync: (() => void) | null = null;
const needsFixedBody = (): boolean =>
  typeof CSS !== 'undefined' && CSS.supports('-webkit-touch-callout', 'none') && navigator.maxTouchPoints > 0;

// Setting an inherited property on <html> invalidates every mounted guide card.
const setDialogHeight = (value: string): void => {
  for (const dialog of document.querySelectorAll<HTMLDialogElement>(
    'dialog.guide-modal, dialog.atlas-modal, dialog.qr-modal',
  )) {
    dialog.style.setProperty('--modal-vh', value);
  }
};

const syncModalViewportHeight = (): void => {
  if (typeof document === 'undefined' || typeof window === 'undefined') {
    return;
  }
  const vh = Math.round(window.visualViewport?.height || window.innerHeight || 0);
  if (vh > 0) {
    setDialogHeight(`${vh}px`);
  }
};

export const lockBodyScroll = (): void => {
  _bodyLockCount += 1;

  if (_bodyLockCount !== 1 || typeof document === 'undefined') {
    return;
  }

  const root = document.documentElement;
  const { body } = document;

  try {
    // Capture the live visible viewport height BEFORE locking body so iOS Safari's
    // fixed-body ICB shrink never shifts centered modals upward on the next frame.
    syncModalViewportHeight();
    if (typeof window !== 'undefined' && !_cleanupViewportSync) {
      const vv = window.visualViewport;
      const onViewportResize = () => {
        if (_bodyLockCount > 0) {
          syncModalViewportHeight();
        }
      };
      vv?.addEventListener('resize', onViewportResize);
      window.addEventListener('orientationchange', onViewportResize);
      _cleanupViewportSync = () => {
        vv?.removeEventListener('resize', onViewportResize);
        window.removeEventListener('orientationchange', onViewportResize);
      };
    }

    _savedScrollY =
      (typeof window !== 'undefined' ? window.scrollY || window.pageYOffset || 0 : 0) || root.scrollTop || 0;
    root.classList.add('modal-open');

    if (body && needsFixedBody()) {
      body.style.overflow = 'hidden';
      // iOS Safari: fixed body is the only reliable lock against rubber-band chaining.
      body.style.position = 'fixed';
      body.style.top = `-${_savedScrollY}px`;
      body.style.left = '0';
      body.style.right = '0';
      body.style.width = '100%';
    }
  } catch {
    /* headless / incomplete DOM  -  counter still tracks nested opens */
  }
};

export const unlockBodyScroll = (restoreScroll = true): void => {
  if (_bodyLockCount === 0) {
    return;
  }

  _bodyLockCount -= 1;

  if (_bodyLockCount > 0 || typeof document === 'undefined') {
    return;
  }

  const root = document.documentElement;
  const { body } = document;
  const y = _savedScrollY;

  try {
    _cleanupViewportSync?.();
    _cleanupViewportSync = null;
    root.classList.remove('modal-open');
    setDialogHeight('');

    if (body && needsFixedBody()) {
      body.style.overflow = '';
      body.style.position = '';
      body.style.top = '';
      body.style.left = '';
      body.style.right = '';
      body.style.width = '';
    }

    if (
      restoreScroll &&
      typeof window !== 'undefined' &&
      typeof window.scrollTo === 'function' &&
      window.scrollY !== y
    ) {
      window.scrollTo({ top: y, behavior: 'instant' as ScrollBehavior });
    }
  } catch {
    /* headless / incomplete DOM */
  }
};

export const isBodyScrollLocked = (): boolean => _bodyLockCount > 0;

export interface ModalScrollNodeLike {
  parentElement: ModalScrollNodeLike | null;
  scrollTop: number;
  scrollLeft: number;
  scrollHeight: number;
  clientHeight: number;
  scrollWidth: number;
  clientWidth: number;
  matches?: (selector: string) => boolean;
  closest?: (selector: string) => ModalScrollNodeLike | Element | null;
}

export interface ModalScrollStyleLike {
  overflowY: string;
  overflowX: string;
}

export interface TouchDelta {
  dx: number;
  dy: number;
}

const SCROLLABLE_OV = new Set(['auto', 'scroll']);

/**
 * Determines whether a wheel or single-finger touchmove gesture inside an open
 * modal can actually scroll an ancestor scroll container in the requested
 * direction. Returning `false` lets the caller cancel the event so iOS Safari
 * cannot rubber-band past modal headers/footers or chain scroll to the page.
 */
export function canModalScrollInDirection(
  target: ModalScrollNodeLike | null | undefined,
  dlg: ModalScrollNodeLike | null | undefined,
  touchDelta: TouchDelta | null = null,
  getStyle: (node: ModalScrollNodeLike) => ModalScrollStyleLike = (n) => getComputedStyle(n as Element),
): boolean {
  if (!target || !dlg) {
    return false;
  }

  if (target.closest?.('.gm-hdr, .atlas-modal-hdr') && !target.closest('.dex-form-track, .atlas-modal-vars')) {
    return false;
  }

  let node: ModalScrollNodeLike | null = target;

  while (node && node !== dlg) {
    if (node.matches && node.matches(MODAL_SCROLL_SEL)) {
      const canY = node.scrollHeight > node.clientHeight + 1;
      const canX = node.scrollWidth > node.clientWidth + 1;

      if (canY || canX) {
        const cs = getStyle(node);
        const ovY = canY && SCROLLABLE_OV.has(cs.overflowY);
        const ovX = canX && SCROLLABLE_OV.has(cs.overflowX);

        if (ovY || ovX) {
          if (!touchDelta) {
            return true;
          }

          const { dx, dy } = touchDelta;
          const absX = Math.abs(dx);
          const absY = Math.abs(dy);
          const maxY = node.scrollHeight - node.clientHeight;
          const maxX = node.scrollWidth - node.clientWidth;

          if (ovY && !ovX) {
            if (dy < 0) {
              if (node.scrollTop < maxY - 0.5) {
                return true;
              }
            } else if (dy > 0) {
              if (node.scrollTop > 0.5) {
                return true;
              }
            } else if (absX <= 2) {
              return true;
            }
          } else if (ovX && !ovY) {
            if (dx < 0) {
              if (node.scrollLeft < maxX - 0.5) {
                return true;
              }
            } else if (dx > 0) {
              if (node.scrollLeft > 0.5) {
                return true;
              }
            } else if (absY <= 2) {
              return true;
            }
          } else if (absY >= absX) {
            if (dy === 0 || (dy > 0 ? node.scrollTop > 0.5 : node.scrollTop < maxY - 0.5)) {
              return true;
            }
          } else {
            if (dx === 0 || (dx > 0 ? node.scrollLeft > 0.5 : node.scrollLeft < maxX - 0.5)) {
              return true;
            }
          }
        }
      }
    }

    node = node.parentElement;
  }

  return false;
}
