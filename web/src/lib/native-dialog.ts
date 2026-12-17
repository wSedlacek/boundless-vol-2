// A new open invalidates the previous exit even if its finished promise
// has already queued a microtask. CSS transitions reverse from live values.
const exits = new WeakMap<HTMLElement, () => void>();

const dialogShell = (dialog: HTMLElement) =>
  dialog.querySelector(':scope > :is(.atlas-modal-inner,.gm-shell,.qr-modal-card)');

export const presentDialog = (dialog: HTMLElement): void => {
  exits.delete(dialog);
  if (dialog.hasAttribute?.('data-present')) return;
  // Commit the hidden starting style before switching to the visible state.
  // This also handles browsers without @starting-style support.
  if (typeof getComputedStyle === 'function') {
    const shell = dialogShell(dialog);
    if (shell) void getComputedStyle(shell).opacity;
    void getComputedStyle(dialog, '::backdrop').opacity;
  }
  dialog.setAttribute('data-present', '');
};

export const dismissDialog = (dialog: HTMLElement, finish: () => void, immediate = false): void => {
  if (immediate || !dialog.getAnimations) {
    exits.delete(dialog);
    dialog.removeAttribute('data-present');
    finish();
    return;
  }
  if (exits.has(dialog)) return;
  dialog.removeAttribute('data-present');
  const shell = dialogShell(dialog);
  const motion = [dialog, shell].flatMap(
    (element) =>
      element
        ?.getAnimations()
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
  exits.set(dialog, finish);
  void Promise.allSettled(motion.map((animation) => animation.finished)).then(() => {
    if (exits.get(dialog) !== finish) return;
    exits.delete(dialog);
    finish();
  });
};

const isDialogElement = (el: HTMLElement): el is HTMLDialogElement =>
  typeof (el as HTMLDialogElement).showModal === 'function' &&
  typeof (el as HTMLDialogElement).close === 'function' &&
  'open' in el;

/** Open a native <dialog> in the top layer (with a hidden= fallback). */
export const openNativeDialog = (el: HTMLElement | null | undefined): void => {
  if (!el) {
    return;
  }

  if (isDialogElement(el)) {
    if (!el.open) {
      try {
        el.showModal();
      } catch {
        el.setAttribute('open', '');
      }
    }

    presentDialog(el);
    return;
  }

  el.hidden = false;
};

/** Close a native <dialog> (or legacy hidden backdrop). */
export const closeNativeDialog = (el: HTMLElement | null | undefined): void => {
  if (!el) {
    return;
  }

  if (isDialogElement(el)) {
    if (el.open) {
      dismissDialog(el, () => el.close());
    } else {
      el.removeAttribute('open');
    }

    return;
  }

  el.hidden = true;
};

export const isNativeDialogOpen = (el: HTMLElement | null | undefined): boolean => {
  if (!el) {
    return false;
  }

  if (isDialogElement(el)) {
    return el.open && !exits.has(el);
  }

  return !el.hidden;
};
