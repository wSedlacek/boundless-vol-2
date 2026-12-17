<script lang="ts">
  import { Toggle } from '$lib/components/ui/toggle';
  import { appState } from '$lib/state.svelte';
  import { ButtonGroup } from '$lib/components/ui/button-group';
  import { Button } from '$lib/components/ui/button';

  const w = () => window as any;
</script>

<dialog id="atlas-modal" class="atlas-modal" aria-labelledby="atlas-modal-ttl">
  <div class="atlas-modal-inner">
    <div
      class="atlas-modal-hdr grid grid-cols-[minmax(0,_1fr)_auto_auto] items-center gap-3.5 py-[11px] px-4 bg-slate-50 [border-bottom:1px_solid_#cbd5e1] text-slate-900 shrink-0 touch-none overscroll-none"
    >
      <div class="atlas-modal-top">
        <div class="atlas-modal-ttl-wrap flex flex-col gap-0.5 min-w-0 order-[1]">
          <b id="atlas-modal-ttl">Map Zoom</b>
          <span class="atlas-modal-sub" id="atlas-modal-sub"></span>
        </div>
        <Button
          variant="ghost"
          size="auto"
          type="button"
          class="atlas-modal-close modal-x-btn"
          onclick={() => w().closeAtlasZoom?.()}
          aria-label="Close map viewer"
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
      <div
        class="atlas-zoom-tools inline-flex items-center gap-2 flex-nowrap order-[2]"
        role="toolbar"
        aria-label="Map zoom controls"
      >
        <ButtonGroup
          aria-label="Adjust map zoom"
          class="az-seg inline-flex items-center h-8 bg-slate-100 [border:1px_solid_#cbd5e1] rounded-[9px] p-0.5 gap-px"
        >
          <Button
            variant="ghost"
            size="auto"
            class="az-seg-btn"
            onclick={() => w().stepAtlasZoom?.(-0.25)}
            aria-label="Zoom out"
            title="Zoom Out (−)"
          >
            −
          </Button>
          <span class="az-pct" id="az-pct">100%</span>
          <Button
            variant="ghost"
            size="auto"
            class="az-seg-btn"
            onclick={() => w().stepAtlasZoom?.(0.25)}
            aria-label="Zoom in"
            title="Zoom In (+)"
          >
            +
          </Button>
        </ButtonGroup>
        <ButtonGroup
          aria-label="Map zoom presets"
          class="az-seg inline-flex items-center h-8 bg-slate-100 [border:1px_solid_#cbd5e1] rounded-[9px] p-0.5 gap-px"
        >
          <Button
            variant="ghost"
            size="auto"
            class="az-seg-btn"
            id="az-fit-btn"
            onclick={() => w().fitAtlasZoom?.()}
            title="Fit Entire Map (100%)"
          >
            Fit
          </Button>
          <Button
            variant="ghost"
            size="auto"
            class="az-seg-btn"
            id="az-150-btn"
            onclick={() => w().setAtlasZoomPct?.(1.5)}
            title="150% Zoom"
          >
            1.5×
          </Button>
          <Button
            variant="ghost"
            size="auto"
            class="az-seg-btn"
            id="az-200-btn"
            onclick={() => w().setAtlasZoomPct?.(2.0)}
            title="200% Close-Up"
          >
            2×
          </Button>
        </ButtonGroup>
        <Toggle
          pressed={appState.atlasLabels}
          variant="outline"
          size="auto"
          class={['az-lbl-btn', { active: appState.atlasLabels }]}
          id="az-lbl-btn"
          onPressedChange={() => w().toggleModalAtlasLabels?.()}
          title="Toggle Pin Labels"
        >
          <svg
            width="13"
            height="13"
            viewBox="0 0 16 16"
            fill="none"
            stroke="currentColor"
            stroke-width="1.8"
            stroke-linecap="round"
            stroke-linejoin="round"
          >
            <path d="M2 8.5V3a1 1 0 0 1 1-1h5.5l5.5 5.5-5.5 5.5L2 8.5Z" /><circle
              cx="5.5"
              cy="5.5"
              r="1"
              fill="currentColor"
              stroke="none"
            />
          </svg>
          <span>Labels</span>
        </Toggle>
      </div>
      <div class="atlas-modal-vars" id="atlas-modal-vars" role="group" aria-label="Map variant" hidden></div>
    </div>
    <div class="atlas-modal-split flex-auto min-h-0 flex flex-row overflow-hidden">
      <div class="atlas-modal-body" id="atlas-modal-body"></div>
      <aside class="atlas-modal-key atlas-key" id="atlas-modal-key" aria-label="Interior map legend" hidden></aside>
    </div>
    <footer class="gm-modal-foot shrink-0 border-t border-border" id="atlas-modal-foot"></footer>
  </div>
</dialog>
