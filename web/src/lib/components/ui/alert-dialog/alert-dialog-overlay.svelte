<script lang="ts">
  import { AlertDialog as AlertDialogPrimitive } from 'bits-ui';
  import { cn } from '$lib/utils.js';

  let { ref = $bindable(null), class: className, ...restProps }: AlertDialogPrimitive.OverlayProps = $props();
</script>

<AlertDialogPrimitive.Overlay
  bind:ref
  data-slot="alert-dialog-overlay"
  class={cn(
    'dialog-glass bg-slate-950/60 z-(--z-index-alert)! supports-backdrop-filter:[backdrop-filter:blur(12px)_saturate(1.25)] fixed inset-0 z-50',
    className,
  )}
  {...restProps}
/>
