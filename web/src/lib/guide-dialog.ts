import { createFocusTrap } from 'focus-trap';
import { isHtmlElement } from './dom-guards';

// showModal() invalidates the inert state and computed styles of every mounted
// encounter. The standalone detail dialog already covers the viewport. Keep
// keyboard focus local and let the native top layer handle stacked dialogs.
export function showGuideDialog(dialog: HTMLDialogElement): () => void {
  const origin = document.activeElement;
  if (document.querySelector('dialog:modal, [role="dialog"][data-state="open"], .us-backdrop, .wm-backdrop')) {
    dialog.showModal();
    return () => {
      if (isHtmlElement(origin) && origin.isConnected) {
        origin.focus({ preventScroll: true });
      }
    };
  }
  const trap = createFocusTrap(dialog, {
    escapeDeactivates: false,
    preventScroll: true,
    delayInitialFocus: false,
    returnFocusOnDeactivate: false,
    fallbackFocus: () => dialog.querySelector<HTMLElement>('.gm-shell') ?? dialog,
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
    if (isHtmlElement(origin) && origin.isConnected) {
      origin.focus({ preventScroll: true });
    }
  };
}
