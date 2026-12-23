import { lockBodyScroll, unlockBodyScroll } from './modal-scroll';
import { isHtmlElement } from './dom-guards';

interface DialogAnimationLike {
  readonly transitionProperty?: string;
  readonly finished: Promise<unknown>;
}

interface DialogSurface {
  getAnimations?: () => ReadonlyArray<DialogAnimationLike>;
  querySelector?: (selector: string) => DialogSurface | null;
  removeAttribute: (name: string) => void;
  setAttribute?: (name: string, value: string) => void;
  hasAttribute?: (name: string) => boolean;
}

interface NativeDialogLike extends DialogSurface {
  open?: boolean;
  hidden?: boolean | string;
  showModal?: () => void;
  close?: () => void;
  addEventListener?: (type: string, listener: () => void, options?: { once?: boolean }) => void;
}

interface DialogElementLike extends NativeDialogLike {
  open: boolean;
  showModal: () => void;
  close: () => void;
}

// A new open invalidates the previous exit even if its finished promise
// has already queued a microtask. CSS transitions reverse from live values.
const exits = new WeakMap<DialogSurface, () => void>();
const openers = new WeakMap<DialogElementLike, HTMLElement>();
const lockedDialogs = new WeakSet<NativeDialogLike>();

const releaseDialogLockAndFocus = (el: NativeDialogLike): void => {
  if (lockedDialogs.has(el)) {
    lockedDialogs.delete(el);
    unlockBodyScroll();
  }

  if (isDialogElement(el)) {
    const opener = openers.get(el);
    openers.delete(el);

    if (opener && opener.isConnected && typeof opener.focus === 'function') {
      opener.focus({ preventScroll: true });
    }
  }
};

const dialogShell = (dialog: DialogSurface) =>
  dialog.querySelector?.(':scope > :is(.atlas-modal-inner,.gm-shell,.qr-modal-card)') ?? null;

export const presentDialog = (dialog: DialogSurface): void => {
  exits.delete(dialog);
  if (dialog.hasAttribute?.('data-present')) {
    return;
  }
  dialog.setAttribute?.('data-present', '');
};

export const dismissDialog = (dialog: DialogSurface, finish: () => void, immediate = false): void => {
  if (immediate || !dialog.getAnimations) {
    exits.delete(dialog);
    dialog.removeAttribute('data-present');
    finish();
    return;
  }
  if (exits.has(dialog)) {
    return;
  }
  dialog.removeAttribute('data-present');
  const shell = dialogShell(dialog);
  // Force style flush so Safari registers the exit CSS transition synchronously before getAnimations().
  if (shell && 'offsetWidth' in shell) {
    void (shell as { offsetWidth: number }).offsetWidth;
  }
  const motion = [dialog, shell].flatMap(
    (element) =>
      element
        ?.getAnimations?.()
        .filter(
          (animation) =>
            'transitionProperty' in animation &&
            (animation.transitionProperty === 'opacity' ||
              animation.transitionProperty === 'scale' ||
              animation.transitionProperty === 'transform'),
        ) ?? [],
  );
  if (!motion.length) {
    finish();
    return;
  }
  let done = false;
  const complete = () => {
    if (done || exits.get(dialog) !== finish) {
      return;
    }
    done = true;
    clearTimeout(guardTimer);
    exits.delete(dialog);
    finish();
  };
  const guardTimer = setTimeout(complete, 260);
  exits.set(dialog, finish);
  void Promise.allSettled(motion.map((animation) => animation.finished)).then(complete);
};

const isDialogElement = (el: NativeDialogLike): el is DialogElementLike =>
  typeof el.showModal === 'function' && typeof el.close === 'function' && 'open' in el;

/** Tell the toast host that a dialog opened, so it can move into the top layer with it. */
export function announceDialog(): void {
  if (typeof document !== 'undefined') {
    document.dispatchEvent?.(new Event('guide:dialog-open'));
  }
}

/** Open a native <dialog> in the top layer (with a hidden= fallback). */
export const openNativeDialog = (el: NativeDialogLike | null | undefined): void => {
  if (!el) {
    return;
  }

  if (isDialogElement(el)) {
    if (!el.open) {
      if (typeof document !== 'undefined' && isHtmlElement(document.activeElement)) {
        openers.set(el, document.activeElement);
      }

      if (!lockedDialogs.has(el)) {
        lockedDialogs.add(el);
        lockBodyScroll();
      }

      if (typeof el.addEventListener === 'function') {
        el.addEventListener(
          'close',
          () => {
            releaseDialogLockAndFocus(el);
          },
          { once: true },
        );
      }

      try {
        el.showModal();
      } catch {
        el.setAttribute?.('open', '');
      }
      announceDialog();
    }

    presentDialog(el);
    return;
  }

  if (el.hidden && !lockedDialogs.has(el)) {
    lockedDialogs.add(el);
    lockBodyScroll();
  }

  el.hidden = false;
};

/** Close a native <dialog> (or legacy hidden backdrop). */
export const closeNativeDialog = (el: NativeDialogLike | null | undefined): void => {
  if (!el) {
    return;
  }

  if (isDialogElement(el)) {
    if (el.open) {
      dismissDialog(el, () => {
        el.close();
        releaseDialogLockAndFocus(el);
      });
    } else {
      el.removeAttribute('open');
      releaseDialogLockAndFocus(el);
    }

    return;
  }

  el.hidden = true;
  releaseDialogLockAndFocus(el);
};

export const isNativeDialogOpen = (el: NativeDialogLike | null | undefined): boolean => {
  if (!el) {
    return false;
  }

  if (isDialogElement(el)) {
    return el.open && !exits.has(el);
  }

  return !el.hidden;
};
