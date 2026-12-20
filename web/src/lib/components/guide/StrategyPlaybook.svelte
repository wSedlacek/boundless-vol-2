<script lang="ts">
  import * as Card from '$lib/components/ui/card/index.js';
  import { Badge } from '$lib/components/ui/badge/index.js';
  import * as Collapsible from '$lib/components/ui/collapsible/index.js';
  import { Separator } from '$lib/components/ui/separator/index.js';
  import MonChip from './MonChip.svelte';
  import type { MonChipData, StrategyPhase, StrategyPlaybookData } from './types';
  import { cn } from '$lib/utils.js';

  interface Props {
    readonly playbook: StrategyPlaybookData;
    readonly defaultDossierOpen?: boolean | undefined;
    readonly class?: string | undefined;
    readonly onCounterSelect?: ((mon: MonChipData) => void) | undefined;
    readonly onCounterTrack?: ((id: string, checked: boolean) => void) | undefined;
  }

  let { playbook, defaultDossierOpen = false, class: className, onCounterSelect, onCounterTrack }: Props = $props();

  let userDossierOpen = $state<boolean | undefined>(undefined);
  const dossierOpen = $derived(userDossierOpen ?? defaultDossierOpen);

  function phaseRailClass(tone: StrategyPhase['tone']): string {
    switch (tone) {
      case 'info':
        return 'border-l-info-border';
      case 'warning':
        return 'border-l-warning-border';
      case 'success':
        return 'border-l-success-border';
      case 'destructive':
        return 'border-l-destructive';
      default:
        return 'border-l-primary';
    }
  }

  function phaseBadgeClass(tone: StrategyPhase['tone']): string {
    switch (tone) {
      case 'info':
        return 'border-info-border bg-info-bg text-info';
      case 'warning':
        return 'border-warning-border bg-warning-bg text-warning';
      case 'success':
        return 'border-success-border bg-success-bg text-success';
      case 'destructive':
        return 'border-destructive/40 bg-destructive/10 text-destructive';
      default:
        return 'border-milestone-border bg-milestone-bg text-milestone-fg';
    }
  }

  function calloutToneClass(kind: 'move' | 'item' | 'ability' | 'mon' | undefined): string {
    switch (kind) {
      case 'item':
        return 'border-warning-border bg-warning-bg text-warning';
      case 'ability':
        return 'border-teal-border bg-teal-bg text-teal-fg';
      case 'mon':
        return 'border-success-border bg-success-bg text-success';
      default:
        return 'border-info-border bg-info-bg text-info';
    }
  }
</script>

<Card.Root
  size="sm"
  data-slot="strategy-playbook"
  class={cn(
    'ed-playbook-card flex flex-col gap-3 rounded-[8px] border border-border bg-card p-4 text-card-foreground shadow-none',
    className,
  )}
>
  <header class="flex flex-wrap items-center justify-between gap-2">
    <div class="flex items-center gap-2">
      <span aria-hidden="true" class="icon-[lucide--compass] size-4 text-primary"></span>
      <h3 class="m-0 text-sm font-black tracking-wider uppercase text-foreground">Tactical Playbook</h3>
    </div>
    <Badge
      variant="outline"
      class="rounded-[4px] border-success-border bg-success-bg px-2 text-2xs font-extrabold uppercase text-success"
    >
      {playbook.phases.length} Phases
    </Badge>
  </header>

  {#if playbook.prepLevelTarget || (playbook.prepItems && playbook.prepItems.length > 0)}
    <div
      data-slot="playbook-prep-bar"
      class="flex flex-wrap items-center gap-1.5 rounded-[6px] border border-border bg-muted px-3 py-2 text-xs"
    >
      <span class="mr-1 text-2xs font-black tracking-wider uppercase text-muted-foreground"> Prep Checklist </span>
      {#if playbook.prepLevelTarget}
        <Badge
          variant="outline"
          class="rounded-[4px] border-milestone-border bg-milestone-bg px-2 text-2xs font-extrabold tabular-nums text-milestone-fg"
        >
          {playbook.prepLevelTarget}
        </Badge>
      {/if}
      {#if playbook.prepItems}
        {#each playbook.prepItems as item (item)}
          <Badge
            variant="outline"
            class="rounded-[4px] border-border bg-card px-2 text-2xs font-semibold text-foreground"
          >
            {item}
          </Badge>
        {/each}
      {/if}
    </div>
  {/if}

  <ol class="m-0 flex list-none flex-col gap-2.5 p-0">
    {#each playbook.phases as phase (phase.id)}
      <li
        data-slot="playbook-phase"
        class={cn(
          'ed-playbook-phase flex flex-col gap-1.5 rounded-r-[6px] rounded-l-[2px] border border-border border-l-4 bg-background/70 px-3 py-2.5',
          phaseRailClass(phase.tone),
        )}
      >
        <div class="flex flex-wrap items-center gap-2">
          <span class="text-xs font-black tabular-nums text-muted-foreground">
            {phase.stepNumber}
          </span>
          <Badge
            variant="outline"
            class={cn(
              'rounded-[4px] px-1.5 py-0 text-2xs font-black tracking-wider uppercase',
              phaseBadgeClass(phase.tone),
            )}
          >
            {phase.tag}
          </Badge>
          <h4 class="m-0 min-w-0 flex-1 text-xs font-extrabold text-foreground">
            {phase.title}
          </h4>
        </div>

        <p class="m-0 text-xs leading-relaxed text-muted-foreground">
          {phase.guidance}
        </p>

        {#if phase.callouts && phase.callouts.length > 0}
          <div class="flex flex-wrap gap-1 pt-0.5">
            {#each phase.callouts as callout (callout.label)}
              <Badge
                variant="outline"
                class={cn('h-5 rounded-[4px] px-1.5 py-0 text-2xs font-bold', calloutToneClass(callout.kind))}
              >
                {callout.label}
              </Badge>
            {/each}
          </div>
        {/if}
      </li>
    {/each}
  </ol>

  {#if playbook.counters && playbook.counters.length > 0}
    <Separator />
    <section aria-label="Recommended counter picks" class="flex flex-col gap-2">
      <div class="flex items-center justify-between gap-2">
        <span class="text-2xs font-black tracking-wider uppercase text-muted-foreground">
          Recommended Counter Picks
        </span>
        <span class="text-2xs font-semibold text-muted-foreground">
          {playbook.counters.length} picks
        </span>
      </div>

      <div class="ed-counter-grid grid gap-2">
        {#each playbook.counters as pick (pick.id)}
          <div class="flex flex-col gap-1.5 rounded-[6px] border border-border bg-muted/40 p-2">
            <MonChip
              mon={pick.mon}
              onSelect={onCounterSelect}
              onCheckedChange={onCounterTrack}
              class="border-0 bg-transparent p-0"
            />
            {#if pick.role}
              <p class="m-0 text-2xs leading-snug text-muted-foreground">{pick.role}</p>
            {/if}
            {#if pick.locationTag || (pick.moveTags && pick.moveTags.length > 0)}
              <div class="flex flex-wrap items-center gap-1">
                {#if pick.locationTag}
                  <Badge
                    variant="outline"
                    class="h-5 rounded-[4px] border-success-border bg-success-bg px-1.5 py-0 text-2xs font-bold text-success"
                  >
                    <span aria-hidden="true" class="icon-[lucide--map-pin] size-3"></span>
                    <span>{pick.locationTag}</span>
                  </Badge>
                {/if}
                {#if pick.moveTags}
                  {#each pick.moveTags as moveTag (moveTag)}
                    <Badge
                      variant="outline"
                      class="h-5 rounded-[4px] border-border bg-card px-1.5 py-0 text-2xs font-semibold text-foreground"
                    >
                      {moveTag}
                    </Badge>
                  {/each}
                {/if}
              </div>
            {/if}
          </div>
        {/each}
      </div>
    </section>
  {/if}

  {#if playbook.arenaMechanicTitle && playbook.arenaMechanicBody}
    <div
      data-slot="arena-blueprint"
      class="flex flex-col gap-1 rounded-[6px] border border-info-border bg-info-bg px-3 py-2.5 text-info"
    >
      <div class="flex items-center gap-1.5 text-2xs font-black tracking-wider uppercase">
        <span aria-hidden="true" class="icon-[lucide--layers] size-3.5"></span>
        <span>{playbook.arenaMechanicTitle}</span>
      </div>
      <p class="m-0 text-xs leading-relaxed text-foreground">
        {playbook.arenaMechanicBody}
      </p>
    </div>
  {/if}

  {#if playbook.dossierNarrative}
    <Collapsible.Root
      open={dossierOpen}
      onOpenChange={(nextOpen) => {
        userDossierOpen = nextOpen;
      }}
      class="rounded-[6px] border border-border bg-muted/50"
    >
      <Collapsible.Trigger
        class="flex w-full cursor-pointer items-center justify-between gap-2 bg-transparent px-3 py-2 text-left text-xs font-extrabold text-foreground"
      >
        <span class="inline-flex items-center gap-1.5">
          <span aria-hidden="true" class="icon-[lucide--scroll-text] size-3.5 text-primary"></span>
          <span>{playbook.dossierTitle ?? 'Trainer Dossier Notes'}</span>
        </span>
        <span
          aria-hidden="true"
          class={cn(
            'icon-[lucide--chevron-down] size-4 text-muted-foreground transition-transform duration-150',
            dossierOpen && 'rotate-180',
          )}
        ></span>
      </Collapsible.Trigger>
      <Collapsible.Content class="border-t border-border px-3 py-2.5">
        <p class="m-0 text-xs leading-relaxed text-muted-foreground">
          {playbook.dossierNarrative}
        </p>
      </Collapsible.Content>
    </Collapsible.Root>
  {/if}
</Card.Root>
