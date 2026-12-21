<script lang="ts">
  import UiIcon from '../layout/UiIcon.svelte';
  import type { AtlasController } from '$lib/guide/engine-context';

  const atlas = window as Window & Partial<AtlasController>;
  function closeOnRemoval(button: HTMLButtonElement) {
    return () => {
      if (button.getAttribute('aria-expanded') === 'true') {
        atlas.closeMapLayerMenu?.();
      }
    };
  }
</script>

<button
  type="button"
  class="atlas-layer-btn"
  aria-label="Map layers"
  aria-haspopup="dialog"
  aria-expanded="false"
  title="Map layers"
  {@attach closeOnRemoval}
  onclickcapture={(event) => {
    event.stopPropagation();
    atlas.openMapLayerMenu?.(event.currentTarget);
  }}
>
  <UiIcon icon="icon-[lucide--layers]" class="size-3.5" />
</button>
