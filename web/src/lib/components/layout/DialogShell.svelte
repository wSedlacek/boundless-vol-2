<script lang="ts">
  import type { Snippet } from 'svelte';
  import type { Attachment } from 'svelte/attachments';
  import { dialogFocus } from './dialog-focus';

  let {
    id,
    class: className,
    titleId,
    panelClass,
    focusActions,
    behavior,
    onDismiss,
    children,
  }: {
    id: string;
    class?: string;
    titleId: string;
    panelClass: string;
    focusActions?: string;
    behavior?: Attachment<HTMLDialogElement>;
    onDismiss: () => void;
    children: Snippet;
  } = $props();

  const focus = $derived(focusActions ? dialogFocus('[data-dialog-panel]', focusActions) : undefined);
</script>

<dialog
  {id}
  class={className ?? id}
  aria-labelledby={titleId}
  {@attach focus}
  {@attach behavior}
  onclick={(event) => {
    if (event.target === event.currentTarget) {
      onDismiss();
    }
  }}
  oncancel={(event) => {
    event.preventDefault();
    onDismiss();
  }}
>
  <div class={panelClass} data-dialog-panel>
    {@render children()}
  </div>
</dialog>
