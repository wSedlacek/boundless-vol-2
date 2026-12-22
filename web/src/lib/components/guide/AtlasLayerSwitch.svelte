<script lang="ts">
  import { atlasOptionHtml, syncAtlasOptions } from '$lib/guide/atlas-options';

  let {
    label,
    layers,
    active,
    format,
    onSelect,
    onPrefetch,
  }: {
    label: string;
    layers: readonly string[];
    active: string;
    format: (layer: string, index: number) => string;
    onSelect: (layer: string) => void;
    onPrefetch?: (layer: string) => void;
  } = $props();

  function mountOptions(root: HTMLElement) {
    root.innerHTML = layers.map((key, i) => atlasOptionHtml(format(key, i), false, { kind: 'layer', key })).join('');
    for (const button of root.querySelectorAll<HTMLButtonElement>('button[data-layer]')) {
      button.onclick = () => {
        const layer = button.dataset['layer'];
        if (layer) {
          onSelect(layer);
        }
      };
      if (onPrefetch) {
        const warm = () => {
          const layer = button.dataset['layer'];
          if (layer) {
            onPrefetch(layer);
          }
        };
        button.onpointerenter = warm;
        button.onfocus = warm;
      }
    }
    $effect(() => syncAtlasOptions(root, active));
  }
</script>

{#if layers.length > 1}
  <div class="atlas-var-bar min-w-0 max-w-full" role="group" aria-label={label} {@attach mountOptions}></div>
{/if}
