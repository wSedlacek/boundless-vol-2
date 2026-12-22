<script lang="ts">
  import type { Snippet } from 'svelte';
  import { cn } from '$lib/utils';

  let {
    eyebrow,
    title,
    badge,
    actions,
    description,
    children,
    prefix,
    level = 2,
    class: className,
    compact = false,
    localized = false,
  }: {
    eyebrow: string;
    title: Snippet;
    badge?: string;
    actions?: Snippet;
    description?: Snippet;
    children?: Snippet;
    prefix: string;
    level?: 1 | 2 | 3;
    class?: string;
    compact?: boolean;
    localized?: boolean;
  } = $props();
</script>

<header class={cn('page-header block! border-b border-border pb-3.5 mb-4', className)}>
  <div class="flex flex-wrap items-center justify-between gap-2 mb-1.5">
    <div
      class={[
        `${prefix}-kicker`,
        'sec-eyebrow font-mono text-[10.5px] font-bold tracking-[0.14em] uppercase text-milestone-fg m-0',
      ]}
      data-no-translate={localized || undefined}
    >
      {eyebrow}
    </div>
    {#if badge || actions}
      <div class="flex flex-wrap items-center gap-2 min-w-0">
        {#if badge}
          <span
            class={[
              `${prefix}-badge`,
              'inline-flex items-center rounded-[4px] border border-border bg-[var(--surface-elevated)] px-2 py-0.5 font-mono text-[10.5px] font-bold uppercase tracking-[0.1em] text-muted-foreground tabular-nums',
            ]}
          >
            {badge}
          </span>
        {/if}
        {@render actions?.()}
      </div>
    {/if}
  </div>
  <svelte:element
    this={`h${level}`}
    class={[`${prefix}-title`, 'ed-dir-title m-0 text-foreground']}
    data-no-translate={localized || undefined}
  >
    {@render title()}
  </svelte:element>
  {#if description}
    <p
      class={[
        `${prefix}-sub`,
        'ed-dir-sub m-0 mt-1.5 max-w-[74ch] text-[13.5px] font-normal text-muted-foreground leading-[1.55]',
        { 'max-[721px]:hidden': compact },
      ]}
    >
      {@render description()}
    </p>
  {/if}
  {@render children?.()}
</header>

<style>
  .page-header :global(.ed-dir-title) {
    font-family: var(--font-display);
    font-variation-settings:
      'opsz' 72,
      'wght' 750,
      'SOFT' 0,
      'WONK' 0;
    font-size: clamp(1.5rem, 2.5vw, 1.98rem);
    font-weight: 750;
    line-height: 1.08;
    letter-spacing: -0.028em;
  }
  .ed-dir-sub {
    color: var(--muted-foreground) !important;
  }
</style>
