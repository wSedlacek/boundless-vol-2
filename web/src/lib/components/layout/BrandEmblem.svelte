<script lang="ts">
  import type { ClassValue } from 'svelte/elements';
  let { class: className, size }: { class?: ClassValue; size?: number } = $props();
</script>

<svg class={className} width={size} height={size} viewBox="0 0 24 24" fill="none" aria-hidden="true">
  <path
    d="M12 1.75L22.25 12L12 22.25L1.75 12Z"
    fill="var(--wm-accent)"
    fill-opacity="0.1"
    stroke="currentColor"
    stroke-width="1.6"
    stroke-linejoin="miter"
  />
  <path d="M12 4.6L19.4 12L12 19.4L4.6 12Z" stroke="var(--wm-accent)" stroke-opacity="0.45" stroke-width="0.9" />
  <path d="M2.2 12H5.6M18.4 12H21.8" stroke="currentColor" stroke-width="1.4" stroke-linecap="square" />
  <path
    d="M8.5 8.5H15.5M8.5 15.5H15.5M10.1 8.5V15.5M13.9 8.5V15.5"
    stroke="var(--wm-accent)"
    stroke-width="1.75"
    stroke-linecap="square"
  />
</svg>
