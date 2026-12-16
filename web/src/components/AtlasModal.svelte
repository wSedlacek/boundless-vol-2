<script lang="ts">
  const w = () => window as any;
</script>

<div id="atlas-modal" class="atlas-modal" role="dialog" aria-modal="true" aria-labelledby="atlas-modal-ttl">
  <div class="atlas-modal-inner">
    <div class="atlas-modal-hdr">
      <div class="atlas-modal-top">
        <div class="atlas-modal-ttl-wrap">
          <b id="atlas-modal-ttl">Map Zoom</b>
          <span class="atlas-modal-sub" id="atlas-modal-sub"></span>
        </div>
        <button
          type="button"
          class="atlas-modal-close modal-x-btn"
          onclick={() => w().closeAtlasZoom?.()}
          aria-label="Close map viewer"
          title="Close (Esc)"
        >
          <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M3.5 3.5l9 9M12.5 3.5l-9 9"/></svg>
        </button>
      </div>
      <div class="atlas-zoom-tools" role="toolbar" aria-label="Map zoom controls">
        <div class="az-seg">
          <button type="button" class="az-seg-btn" onclick={() => w().stepAtlasZoom?.(-0.25)} aria-label="Zoom out" title="Zoom Out (−)">−</button>
          <span class="az-pct" id="az-pct">100%</span>
          <button type="button" class="az-seg-btn" onclick={() => w().stepAtlasZoom?.(0.25)} aria-label="Zoom in" title="Zoom In (+)">+</button>
        </div>
        <div class="az-seg">
          <button type="button" class="az-seg-btn" id="az-fit-btn" onclick={() => w().fitAtlasZoom?.()} title="Fit Entire Map (100%)">Fit</button>
          <button type="button" class="az-seg-btn" id="az-150-btn" onclick={() => w().setAtlasZoomPct?.(1.5)} title="150% Zoom">1.5×</button>
          <button type="button" class="az-seg-btn" id="az-200-btn" onclick={() => w().setAtlasZoomPct?.(2.0)} title="200% Close-Up">2×</button>
        </div>
        <button type="button" class="az-lbl-btn" id="az-lbl-btn" onclick={() => w().toggleModalAtlasLabels?.()} title="Toggle Pin Labels">
          <svg width="13" height="13" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M2 8.5V3a1 1 0 0 1 1-1h5.5l5.5 5.5-5.5 5.5L2 8.5Z"/><circle cx="5.5" cy="5.5" r="1" fill="currentColor" stroke="none"/></svg>
          <span>Labels</span>
        </button>
      </div>
      <div class="atlas-modal-vars" id="atlas-modal-vars" role="group" aria-label="Map variant" hidden></div>
    </div>
    <div class="atlas-modal-split">
      <div class="atlas-modal-body" id="atlas-modal-body"></div>
      <aside class="atlas-modal-key atlas-key" id="atlas-modal-key" aria-label="Interior map legend" hidden></aside>
    </div>
  </div>
</div>
