<script lang="ts">
  import { Button } from '$lib/components/ui/button';
  import type { Attachment } from 'svelte/attachments';

  function onBack() {
    const w = window as any;

    if (typeof w.guideModalBack === 'function') {
      w.guideModalBack();
    }
  }

  function onClose() {
    const w = window as any;

    if (typeof w.closeGuideModal === 'function') {
      w.closeGuideModal();
    }
  }

  /** Keep native stacked <dialog>.showModal() from landing a yellow focus ring on Close / Back. */
  const guideModalFocusGuard: Attachment<HTMLDialogElement> = (dialog) => {
    let wasOpen = dialog.open;
    const obs = new MutationObserver(() => {
      const isOpen = dialog.open;
      if (isOpen && !wasOpen) {
        const active = document.activeElement;
        if (active && active.closest('.gm-close, .gm-back')) {
          dialog.querySelector<HTMLElement>('.gm-shell')?.focus({ preventScroll: true });
        }
      }
      wasOpen = isOpen;
    });
    obs.observe(dialog, { attributes: true, attributeFilter: ['open'] });
    return () => {
      obs.disconnect();
    };
  };
</script>

<dialog id="guide-modal" class="guide-modal" aria-labelledby="gm-title" {@attach guideModalFocusGuard}>
  <div class="gm-shell" tabindex="-1">
    <div class="gm-hdr">
      <Button variant="ghost" size="auto" class="gm-back" id="gm-back" onclick={onBack} aria-label="Go back">
        <svg
          width="14"
          height="14"
          viewBox="0 0 16 16"
          fill="none"
          stroke="currentColor"
          stroke-width="2.2"
          stroke-linecap="round"
          stroke-linejoin="round"
          aria-hidden="true"
        >
          <path d="M10 3.5L5.5 8 10 12.5" />
        </svg>
        <span>Back</span>
      </Button>
      <div class="gm-title-wrap flex-[1_1_0] min-w-0 flex flex-col gap-px overflow-hidden">
        <div class="gm-kicker" id="gm-kicker">ENCYCLOPEDIA</div>
        <div class="gm-title" id="gm-title">Details</div>
      </div>
      <div class="gm-nav" id="gm-nav"></div>
      <Button
        variant="ghost"
        size="auto"
        class="gm-close modal-x-btn"
        onclick={onClose}
        aria-label="Close modal"
        title="Close (Esc)"
      >
        <svg
          width="16"
          height="16"
          viewBox="0 0 16 16"
          fill="none"
          stroke="currentColor"
          stroke-width="2.2"
          stroke-linecap="round"
          aria-hidden="true"
        >
          <path d="M3.5 3.5l9 9M12.5 3.5l-9 9" />
        </svg>
      </Button>
    </div>
    <div class="gm-main" id="gm-main">
      <div class="gm-body" id="gm-body"></div>
      <div class="gm-foot" id="gm-foot"></div>
    </div>
  </div>
</dialog>

<style>
  :global(#guide-modal .gm-shell:focus) {
    outline: none !important;
    box-shadow: var(--shadow-modal) !important;
  }

  :global(#guide-modal .gm-close.modal-x-btn:focus:not(:focus-visible)),
  :global(#guide-modal .gm-back:focus:not(:focus-visible)) {
    outline: none !important;
    box-shadow: none !important;
  }

  @media (max-width: 720px) {
    /* Keep mobile Trainer Dossier Calc button readable ("Calc"), never an unlabeled 36x36 icon */
    :global(#guide-modal .trm-calc-btn),
    :global(.trm-calc-btn) {
      width: auto !important;
      min-width: 56px !important;
      min-height: 36px !important;
      padding: 0 9px !important;
      gap: 4px !important;
      font-size: 11px !important;
      font-weight: 700 !important;
    }

    :global(#guide-modal .trm-calc-btn span),
    :global(.trm-calc-btn span) {
      display: inline !important;
    }
  }
</style>
