import { lockBodyScroll, unlockBodyScroll } from './modal-scroll';
import { createFocusTrap } from 'focus-trap';
import { isHtmlElement } from './dom-guards';
import { announceDialog } from './native-dialog';

// Keep the map's document-level Escape handler from cancelling native dialog dismissal.
function containEscape(event: KeyboardEvent) {
  if (event.key === 'Escape') {
    event.stopPropagation();
  }
}

// showModal() invalidates the inert state and computed styles of every mounted
// encounter. Each standalone dialog already covers the viewport. Keep
// keyboard focus local and let the native top layer handle stacked dialogs.
export function showGuideDialog(dialog: HTMLDialogElement): () => void {
  const origin = document.activeElement;
  const underlying = document.querySelector<HTMLDialogElement>('dialog[aria-modal="true"][open]');
  const native = document.querySelector('dialog:modal, [role="dialog"][data-state="open"], .us-backdrop, .wm-backdrop');
  lockBodyScroll();
  if (underlying) {
    dialog.style.zIndex = String(Number(getComputedStyle(underlying).zIndex) + 1);
  }
  let release: (() => void) | undefined;
  if (native) {
    dialog.showModal();
    dialog.addEventListener('keydown', containEscape);
    release = () => dialog.removeEventListener('keydown', containEscape);
  } else {
    release = openStandalone(dialog);
  }
  announceDialog();
  return () => {
    dialog.close();
    release?.();
    dialog.style.removeProperty('z-index');
    unlockBodyScroll();
    if (isHtmlElement(origin) && origin.isConnected) {
      origin.focus({ preventScroll: true });
    }
  };
}

function openStandalone(dialog: HTMLDialogElement) {
  const trap = createFocusTrap(dialog, {
    escapeDeactivates: false,
    preventScroll: true,
    delayInitialFocus: false,
    returnFocusOnDeactivate: false,
    fallbackFocus: () => dialog.querySelector<HTMLElement>('[data-dialog-panel]') ?? dialog,
  });
  dialog.setAttribute('aria-modal', 'true');
  dialog.show();
  trap.activate();
  const escape = (event: KeyboardEvent) => {
    if (event.key !== 'Escape' || event.defaultPrevented || event.isComposing || !dialog.open) {
      return;
    }
    event.preventDefault();
    dialog.dispatchEvent(new Event('cancel', { cancelable: true }));
  };
  dialog.addEventListener('keydown', escape);
  return () => {
    dialog.removeEventListener('keydown', escape);
    trap.deactivate();
    dialog.removeAttribute('aria-modal');
  };
}
