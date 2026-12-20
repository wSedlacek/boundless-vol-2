<script lang="ts">
  import { Badge } from '$lib/components/ui/badge/index.js';
  import { Button } from '$lib/components/ui/button/index.js';
  import { Separator } from '$lib/components/ui/separator/index.js';
  import * as ToggleGroup from '$lib/components/ui/toggle-group/index.js';
  import { CopyButton } from '$lib/components/ui-extras/copy-button/index.js';
  import { typeSlug } from './types';
  import type { BossScoutData, DifficultyMode } from './types';
  import { cn } from '$lib/utils.js';

  interface Props {
    readonly scout: BossScoutData;
    readonly copySummary?: string | undefined;
    readonly class?: string | undefined;
    readonly onDifficultyChange?: ((difficulty: DifficultyMode) => void) | undefined;
    readonly onOpenDossier?: (() => void) | undefined;
  }

  let { scout, copySummary, class: className, onDifficultyChange, onOpenDossier }: Props = $props();

  const DIFFICULTY_LABELS: Readonly<Record<DifficultyMode, string>> = {
    easy: 'Easy',
    normal: 'Normal',
    challenge: 'Challenge',
  };

  const difficulties = $derived<ReadonlyArray<DifficultyMode>>(
    scout.availableDifficulties && scout.availableDifficulties.length > 0
      ? scout.availableDifficulties
      : ['easy', 'normal', 'challenge'],
  );

  function isDifficultyMode(value: string): value is DifficultyMode {
    return value === 'easy' || value === 'normal' || value === 'challenge';
  }

  function handleDifficultyValue(nextValue: string): void {
    if (nextValue && isDifficultyMode(nextValue) && nextValue !== scout.difficulty) {
      onDifficultyChange?.(nextValue);
    }
  }
</script>

<section
  aria-label="Boss tactical scouting summary"
  data-slot="boss-scouting-bar"
  class={cn(
    'ed-scout-ribbon flex flex-wrap items-center justify-between gap-3 rounded-[8px] border border-border bg-muted px-3.5 py-2.5 text-xs text-foreground',
    className,
  )}
>
  <div class="flex min-w-0 flex-wrap items-center gap-x-3 gap-y-2">
    <div class="flex flex-wrap items-center gap-1.5">
      <span class="text-2xs font-black tracking-wider uppercase text-muted-foreground"> Shared Weaknesses </span>
      {#if scout.weaknesses.length > 0}
        {#each scout.weaknesses.slice(0, 5) as wk (wk.type)}
          <Badge
            variant="outline"
            class={cn(
              'h-6 gap-1 rounded-[4px] px-1.5 py-0 text-2xs font-extrabold tabular-nums',
              wk.count >= 3 || (wk.quadCount !== undefined && wk.quadCount > 0)
                ? 'border-warning-border bg-warning-bg text-warning'
                : 'border-border bg-card text-foreground',
            )}
          >
            <span aria-hidden="true" class={cn('t-img t-img-xs', `t-bg-${typeSlug(wk.type)}`)}></span>
            <span>{wk.type}</span>
            <span class="opacity-85">x{wk.count}</span>
          </Badge>
        {/each}
      {:else}
        <span class="text-xs font-semibold text-muted-foreground">Balanced coverage</span>
      {/if}
    </div>

    <Separator orientation="vertical" class="hidden h-4 sm:block" />

    <div class="flex flex-wrap items-center gap-2">
      <span class="inline-flex items-center gap-1 text-2xs font-bold uppercase text-muted-foreground">
        <span aria-hidden="true" class="icon-[lucide--gauge] size-3.5 text-primary"></span>
        <span>Top Speed</span>
        <strong class="text-xs font-black tabular-nums text-foreground">{scout.topSpeed}</strong>
        {#if scout.topSpeedMon}
          <span class="normal-case font-medium text-muted-foreground">({scout.topSpeedMon})</span>
        {/if}
      </span>

      {#if scout.aceSpeed !== undefined}
        <span class="inline-flex items-center gap-1 text-2xs font-bold uppercase text-muted-foreground">
          <span>Ace</span>
          <strong class="text-xs font-black tabular-nums text-foreground">{scout.aceSpeed}</strong>
          {#if scout.aceName}
            <span class="normal-case font-medium text-muted-foreground">({scout.aceName})</span>
          {/if}
        </span>
      {/if}

      <Badge
        variant="outline"
        class={cn(
          'h-6 gap-1 rounded-[4px] px-2.5 font-mono text-[9px] font-black tabular-nums uppercase whitespace-nowrap',
          scout.difficulty === 'challenge'
            ? 'border-rose-500/50 bg-rose-500/15 text-rose-800 dark:text-rose-200'
            : scout.difficulty === 'easy'
              ? 'border-emerald-500/50 bg-emerald-500/15 text-emerald-800 dark:text-emerald-200'
              : 'border-blue-500/45 bg-blue-500/15 text-blue-800 dark:text-blue-200',
        )}
      >
        <span aria-hidden="true" class="icon-[lucide--shield-alert] size-3"></span>
        <span>Cap {scout.levelCap} · {DIFFICULTY_LABELS[scout.difficulty]}</span>
      </Badge>

      {#if scout.battleFormat}
        <Badge
          variant="outline"
          class="h-6 rounded-[4px] border-info-border bg-info-bg px-2 text-2xs font-extrabold uppercase text-info"
        >
          {scout.battleFormat}
        </Badge>
      {/if}
    </div>
  </div>

  <div class="ml-auto flex shrink-0 flex-wrap items-center gap-2">
    <ToggleGroup.Root
      type="single"
      variant="outline"
      size="sm"
      value={scout.difficulty}
      onValueChange={handleDifficultyValue}
      aria-label="Battle difficulty"
      class="bg-card"
    >
      {#each difficulties as mode (mode)}
        <ToggleGroup.Item
          value={mode}
          class="px-2.5 text-2xs font-extrabold data-[state=on]:bg-primary data-[state=on]:text-primary-foreground"
        >
          {DIFFICULTY_LABELS[mode]}
        </ToggleGroup.Item>
      {/each}
    </ToggleGroup.Root>

    {#if copySummary}
      <CopyButton
        text={copySummary}
        variant="outline"
        size="icon-sm"
        ariaLabel="Copy scouting notes"
        copiedLabel="Scouting notes copied"
      />
    {/if}

    {#if onOpenDossier}
      <Button type="button" variant="outline" size="xs" onclick={onOpenDossier}>
        <span aria-hidden="true" class="icon-[lucide--book-open] size-3"></span>
        <span>Full Dossier</span>
      </Button>
    {/if}
  </div>
</section>
