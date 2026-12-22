<script lang="ts">
  import DialogShell from './DialogShell.svelte';
  import type { Snippet } from 'svelte';
  import CloseButton from '$lib/components/ui/button/close-button.svelte';
  let {
    id,
    titleId,
    title,
    closeLabel,
    onDismiss,
    cardClass = '',
    children,
  }: {
    id: string;
    titleId: string;
    title: Snippet;
    closeLabel: string;
    onDismiss: () => void;
    cardClass?: string;
    children: Snippet;
  } = $props();
</script>

<DialogShell {id} class="qr-modal" {titleId} panelClass={`qr-modal-card ${cardClass}`} {onDismiss}>
  <div class="qr-modal-hdr">
    <h3 id={titleId}>{@render title()}</h3>
    <CloseButton class="qr-close-btn text-base leading-none" onclick={onDismiss} aria-label={closeLabel} />
  </div>
  {@render children()}
</DialogShell>
