<script lang="ts">
  import { Input } from '$lib/components/ui/input';
  import { Label } from '$lib/components/ui/label';
  import { buttonVariants } from '$lib/components/ui/button';
  import { isNode } from '$lib/dom-guards';
  import UiIcon from './UiIcon.svelte';

  let {
    accept,
    disabled,
    valid,
    mismatch,
    file,
    expected,
    hint,
    choose,
    onPick,
    onDrop,
  }: {
    accept: string;
    disabled: boolean;
    valid: boolean;
    mismatch: boolean;
    file: File | null;
    expected: string;
    hint: string;
    choose: string;
    onPick: (file: File) => void;
    onDrop: (event: DragEvent) => void;
  } = $props();
  let over = $state(false);
  const statusClasses = $derived({ 'is-ok': valid, 'is-warn': mismatch });
  function drag(event: DragEvent) {
    event.preventDefault();
    if (event.dataTransfer) {
      event.dataTransfer.dropEffect = disabled ? 'none' : 'copy';
    }
    over = !disabled;
  }
  function leave(event: DragEvent) {
    if (
      isNode(event.currentTarget) &&
      isNode(event.relatedTarget) &&
      event.currentTarget.contains(event.relatedTarget)
    ) {
      return;
    }
    over = false;
  }
  function drop(event: DragEvent) {
    event.preventDefault();
    event.stopPropagation();
    over = false;
    if (!disabled) {
      onDrop(event);
    }
  }
</script>

<Label
  class={[
    'patch-dropzone relative has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-ring has-[:focus-visible]:ring-offset-1',
    statusClasses,
    { 'drag-over': over },
  ]}
  ondragenter={drag}
  ondragover={drag}
  ondragleave={leave}
  ondrop={drop}
>
  <Input
    type="file"
    {accept}
    class="sr-only"
    {disabled}
    onchange={(event) => {
      const input = event.currentTarget;
      const selected = input.files?.[0];
      input.value = '';
      if (selected) {
        onPick(selected);
      }
    }}
  />
  <span class={['dz-ico-box', statusClasses]} aria-hidden="true">
    <UiIcon
      icon={valid ? 'icon-[lucide--check]' : mismatch ? 'icon-[lucide--triangle-alert]' : 'icon-[lucide--upload]'}
    />
  </span>
  <div class="dz-main">
    <div class="dz-name">
      {#if file}{file.name}{:else}Drop <code>{expected}</code> here{/if}
    </div>
    <div class="dz-hint">{hint}</div>
  </div>
  <span class={[buttonVariants({ variant: 'outline', size: 'sm' }), 'dz-browse-pill']}>
    {file ? 'Replace' : choose}
  </span>
</Label>
