import type { Attachment } from 'svelte/attachments';

export function dialogFocus(shell: string, actions: string): Attachment<HTMLDialogElement> {
  return (dialog) => {
    const panel = dialog.querySelector<HTMLElement>(shell);
    if (panel) {
      panel.tabIndex = -1;
    }
    let wasOpen = dialog.open;
    const observer = new MutationObserver(() => {
      if (dialog.open && !wasOpen) {
        const active = dialog.ownerDocument.activeElement;
        if (active && dialog.contains(active) && active.closest(actions)) {
          panel?.focus({ preventScroll: true });
        }
      }
      wasOpen = dialog.open;
    });
    observer.observe(dialog, { attributes: true, attributeFilter: ['open'] });
    return () => {
      observer.disconnect();
      panel?.removeAttribute('tabindex');
    };
  };
}
