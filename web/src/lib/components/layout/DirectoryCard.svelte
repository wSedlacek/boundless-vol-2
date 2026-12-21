<script lang="ts">
  import type { Snippet } from 'svelte';
  import { cn } from '$lib/utils';
  let {
    title,
    badge,
    children,
    class: className,
  }: { title?: string; badge?: string; children: Snippet; class?: string } = $props();
</script>

<article class={cn('rounded-xl border border-border bg-card p-4 flex flex-col min-w-0 gap-2.5', className)}>
  {#if title}
    <div class="flex flex-wrap items-center justify-between gap-2">
      <h2 class="m-0 text-base font-bold text-foreground">{title}</h2>
      {#if badge}
        <span
          class="rounded bg-[var(--surface-elevated)] border border-border/60 px-2 py-0.5 font-mono text-[10.5px] font-bold text-muted-foreground tabular-nums"
        >
          {badge}
        </span>
      {/if}
    </div>
  {/if}
  {@render children()}
</article>
