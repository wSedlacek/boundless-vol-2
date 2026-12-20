<script lang="ts">
  import type { Snippet } from 'svelte';
  import * as AlertDialog from '$lib/components/ui/alert-dialog/index.js';
  import { Input } from '$lib/components/ui/input/index.js';
  import { cn } from '$lib/utils.js';

  interface Props {
    open?: boolean | undefined;
    readonly title: string;
    readonly description: string;
    readonly confirmText?: string | undefined;
    readonly cancelText?: string | undefined;
    readonly inputConfirmation?: string | undefined;
    readonly inputLabel?: string | undefined;
    readonly loading?: boolean | undefined;
    readonly class?: string | undefined;
    readonly onConfirm: () => void | Promise<void>;
    readonly onCancel?: (() => void) | undefined;
    readonly trigger?: Snippet | undefined;
  }

  let {
    open = $bindable(false),
    title,
    description,
    confirmText = 'Delete',
    cancelText = 'Cancel',
    inputConfirmation,
    inputLabel,
    loading = false,
    class: className,
    onConfirm,
    onCancel,
    trigger,
  }: Props = $props();

  let typedValue = $state('');
  let submitting = $state(false);

  const isBusy = $derived(loading || submitting);
  const confirmationMismatch = $derived(
    inputConfirmation !== undefined && typedValue.trim() !== inputConfirmation.trim(),
  );
  const confirmDisabled = $derived(isBusy || confirmationMismatch);

  function handleOpenChange(nextOpen: boolean): void {
    open = nextOpen;
    if (!nextOpen) {
      typedValue = '';
    }
  }

  function handleCancel(): void {
    typedValue = '';
    open = false;
    onCancel?.();
  }

  async function handleConfirm(): Promise<void> {
    if (confirmDisabled) {
      return;
    }
    submitting = true;
    try {
      await onConfirm();
      typedValue = '';
      open = false;
    } finally {
      submitting = false;
    }
  }
</script>

<AlertDialog.Root {open} onOpenChange={handleOpenChange}>
  {#if trigger}
    <AlertDialog.Trigger class="inline-flex appearance-none border-0 bg-transparent p-0 text-inherit">
      {@render trigger()}
    </AlertDialog.Trigger>
  {/if}
  <AlertDialog.Content data-slot="confirm-delete-dialog" class={cn('border-border bg-card', className)}>
    <AlertDialog.Header>
      <AlertDialog.Title>{title}</AlertDialog.Title>
      <AlertDialog.Description>{description}</AlertDialog.Description>
    </AlertDialog.Header>

    {#if inputConfirmation !== undefined}
      <div class="flex flex-col gap-1.5">
        <label class="text-xs font-medium text-muted-foreground" for="confirm-delete-input">
          {inputLabel ?? `Type "${inputConfirmation}" to confirm`}
        </label>
        <Input
          id="confirm-delete-input"
          type="text"
          bind:value={typedValue}
          placeholder={inputConfirmation}
          disabled={isBusy}
          autocomplete="off"
        />
      </div>
    {/if}

    <AlertDialog.Footer>
      <AlertDialog.Cancel disabled={isBusy} onclick={handleCancel}>
        {cancelText}
      </AlertDialog.Cancel>
      <AlertDialog.Action
        variant="destructive"
        disabled={confirmDisabled}
        onclick={(event) => {
          event.preventDefault();
          void handleConfirm();
        }}
      >
        {#if isBusy}
          <span aria-hidden="true" class="icon-[lucide--loader-circle] size-3.5 animate-spin"></span>
        {/if}
        <span>{confirmText}</span>
      </AlertDialog.Action>
    </AlertDialog.Footer>
  </AlertDialog.Content>
</AlertDialog.Root>
