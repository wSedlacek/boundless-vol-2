<script lang="ts">
  import CloseButton from '$lib/components/ui/button/close-button.svelte';
  import { Button } from '$lib/components/ui/button';
  import DialogShell from '$lib/components/layout/DialogShell.svelte';

  import type { ModalShellController } from '$lib/guide/engine-context';
  const controls = () => window as Window & Partial<ModalShellController>;
  function dismiss() {
    controls().closeGuideModal?.();
  }
</script>

<DialogShell
  onDismiss={dismiss}
  id="guide-modal"
  titleId="gm-title"
  panelClass="gm-shell"
  focusActions=".gm-close, .gm-back"
>
  <div class="gm-hdr">
    <Button
      variant="ghost"
      size="auto"
      class="gm-back"
      id="gm-back"
      onclick={() => controls().guideModalBack?.()}
      aria-label="Go back"
    >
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
    <CloseButton class="gm-close modal-x-btn" onclick={dismiss} aria-label="Close modal" title="Close (Esc)" />
  </div>
  <div class="gm-main" id="gm-main">
    <div class="gm-body" id="gm-body"></div>
    <div class="gm-foot" id="gm-foot"></div>
  </div>
</DialogShell>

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
