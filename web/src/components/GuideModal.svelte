<script lang="ts">
  import { Button } from '$lib/components/ui/button';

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
</script>

<dialog id="guide-modal" class="guide-modal" aria-labelledby="gm-title">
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
