<script lang="ts">
  import { Button } from '$lib/components/ui/button';
  let {
    label,
    options,
    badges,
    selected = $bindable(),
    onChange,
  }: {
    label: string;
    options: readonly string[];
    badges?: readonly string[];
    selected: number;
    onChange?: (index: number) => void;
  } = $props();
</script>

<div
  role="group"
  aria-label={label}
  class="inline-flex flex-wrap gap-0.5 rounded-[6px] border border-border bg-background p-0.5"
>
  {#each options as option, i (i)}
    <Button
      type="button"
      variant="ghost"
      size="auto"
      aria-pressed={selected === i}
      class="rounded-[4px] border border-transparent px-2.5 py-1 font-mono text-[11px] font-bold text-muted-foreground hover:text-foreground aria-pressed:border-[color-mix(in_oklch,var(--primary)_52%,var(--border))] aria-pressed:bg-surface-elevated aria-pressed:text-foreground"
      onclick={() => {
        if (selected !== i) {
          selected = i;
          onChange?.(i);
        }
      }}
    >
      {option}{#if badges?.[i]}<span class="rounded bg-muted px-1.5 tabular-nums">{badges[i]}</span>{/if}
    </Button>
  {/each}
</div>
