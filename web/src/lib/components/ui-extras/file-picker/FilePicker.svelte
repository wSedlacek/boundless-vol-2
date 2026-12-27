<script lang="ts">
  import UiIcon from '$lib/components/layout/UiIcon.svelte';
  import { Button } from '$lib/components/ui/button';
  import CloseButton from '$lib/components/ui/button/close-button.svelte';
  import { Input } from '$lib/components/ui/input';

  let {
    label,
    clearLabel,
    icon,
    accept,
    file = $bindable(),
    disabled = false,
    onchange,
  }: {
    label: string;
    clearLabel: string;
    icon: string;
    accept: string;
    file?: File | undefined;
    disabled?: boolean;
    onchange: () => void;
  } = $props();
  let input: HTMLInputElement | null = $state(null);
</script>

<div class="flex min-w-0 items-center gap-2">
  {#key file}
    <Input
      type="file"
      bind:ref={input}
      hidden
      {accept}
      {disabled}
      aria-label={label}
      onchange={(event) => {
        const selected = event.currentTarget.files?.[0];
        if (selected) {
          file = selected;
          onchange();
        }
      }}
    />
  {/key}
  <Button
    type="button"
    variant="outline"
    size="auto"
    class="min-h-16 min-w-0 flex-1 justify-start gap-3 rounded-lg px-3 py-3 text-left text-sm! font-semibold"
    {disabled}
    onclick={() => input?.click()}
  >
    <span class="grid size-9 shrink-0 place-items-center rounded-lg bg-primary/15 text-amber-800 dark:text-amber-300">
      <UiIcon {icon} class="size-5" />
    </span>
    <span class="grid min-w-0 gap-1 leading-snug">
      {label}
      {#if file}<span class="truncate text-xs font-normal text-muted-foreground" title={file.name}>
          {file.name}
        </span>{/if}
    </span>
    <UiIcon icon={file ? 'icon-[lucide--check]' : 'icon-[lucide--plus]'} class="ml-auto size-4 shrink-0" />
  </Button>
  {#if file}
    <CloseButton
      aria-label={clearLabel + ' ' + file.name}
      {disabled}
      onclick={() => {
        file = undefined;
        onchange();
      }}
    />
  {/if}
</div>
