<script lang="ts">
  import type { Snippet } from 'svelte';
  import { Link } from '$lib/components/ui-extras/link/index.js';
  import MonChip from './MonChip.svelte';
  import StoryBeatCard from './StoryBeatCard.svelte';
  import TrackerCheckbox from './TrackerCheckbox.svelte';
  import { typeSlug } from './types';
  import type { MonCardData, MonChipData, MonMove, RouteEncounterPool, RouteSpreadData, StoryBeatData } from './types';
  import { cn } from '$lib/utils.js';

  interface MapPin {
    readonly code: string;
    readonly kind: 'gate' | 'item' | 'trainer';
    readonly label: string;
    readonly leftPct: number;
    readonly topPct: number;
  }

  interface Props {
    readonly spread: RouteSpreadData;
    readonly mapStage?: Snippet | undefined;
    readonly atlasKey?: Snippet | undefined;
    readonly mapPins?: ReadonlyArray<MapPin> | undefined;
    readonly class?: string | undefined;
    readonly onClearedChange?: ((id: string, cleared: boolean) => void) | undefined;
    readonly onMonTrack?: ((id: string, checked: boolean) => void) | undefined;
    readonly onMonSelect?: ((mon: MonChipData) => void) | undefined;
    readonly onTrainerTrack?: ((id: string, checked: boolean) => void) | undefined;
    readonly onTrainerMonSelect?: ((mon: MonCardData) => void) | undefined;
    readonly onStoryTrack?: ((id: string, checked: boolean) => void) | undefined;
    readonly onStoryMapJump?: ((beat: StoryBeatData) => void) | undefined;
  }

  let {
    spread,
    mapStage,
    atlasKey,
    mapPins,
    class: className,
    onClearedChange,
    onMonTrack,
    onMonSelect,
    onTrainerTrack,
    onTrainerMonSelect,
    onStoryTrack,
    onStoryMapJump,
  }: Props = $props();

  const pools = $derived<ReadonlyArray<RouteEncounterPool>>(spread.encounterPools ?? []);
  const encounterGroups = $derived.by(() => {
    const groups: Array<{ readonly key: string; readonly pools: Array<RouteEncounterPool> }> = [];
    for (const pool of pools) {
      const key = pool.season ?? pool.method;
      const existing = groups.find((entry) => entry.key === key);
      if (existing) {
        existing.pools.push(pool);
      } else {
        groups.push({ key, pools: [pool] });
      }
    }
    return groups;
  });

  let selectedEncounterTab = $state('');
  const activeEncounterTab = $derived(
    encounterGroups.some((group) => group.key === selectedEncounterTab)
      ? selectedEncounterTab
      : (encounterGroups[0]?.key ?? ''),
  );
  const activeGroup = $derived(encounterGroups.find((g) => g.key === activeEncounterTab) ?? encounterGroups[0]);

  let hideDone = $state(false);
  let activePin = $state<string | null>(null);
  let localTrainerDone = $state<Record<string, boolean>>({});
  let localMonDone = $state<Record<string, boolean>>({});

  const isCleared = $derived(Boolean(spread.cleared));

  const resolvedPins = $derived<ReadonlyArray<MapPin>>(
    mapPins ?? [
      ...(spread.gates?.slice(0, 1).map((g, i) => ({
        code: `B${i + 1}`,
        kind: 'gate' as const,
        label: g.destination,
        leftPct: 18,
        topPct: 74,
      })) ?? []),
      ...(spread.itemCount && spread.itemCount > 0
        ? [{ code: 'H1', kind: 'item' as const, label: `${spread.itemCount} Route Pickups`, leftPct: 64, topPct: 70 }]
        : []),
      ...(spread.trainers?.slice(0, 1).map((tr, i) => ({
        code: `T${i + 1}`,
        kind: 'trainer' as const,
        label: tr.trainerName,
        leftPct: 45,
        topPct: 42,
      })) ?? []),
    ],
  );

  const totalChecklist = $derived(
    (spread.progressMax ?? 0) > 0
      ? (spread.progressMax ?? 0)
      : (spread.trainers?.length ?? 0) + (spread.itemCount ?? 0),
  );
  const doneChecklist = $derived(
    (spread.progressValue ?? 0) > 0
      ? (spread.progressValue ?? 0)
      : (spread.trainers?.filter((tr) => localTrainerDone[tr.id] ?? tr.checked).length ?? 0),
  );
  const progPct = $derived(totalChecklist > 0 ? Math.min(100, Math.round((doneChecklist / totalChecklist) * 100)) : 0);

  const TYPE_COLORS: Readonly<Record<string, string>> = {
    normal: '#52525b',
    fire: '#dc2626',
    water: '#2563eb',
    grass: '#16a34a',
    electric: '#ca8a04',
    ice: '#0284c7',
    fighting: '#b91c1c',
    poison: '#9333ea',
    ground: '#b45309',
    flying: '#6366f1',
    psychic: '#db2777',
    bug: '#65a30d',
    rock: '#78716c',
    ghost: '#6d28d9',
    dragon: '#4f46e5',
    dark: '#3f3f46',
    steel: '#64748b',
    fairy: '#ec4899',
  };

  function moveName(mv: string | MonMove): string {
    return typeof mv === 'string' ? mv : mv.name;
  }

  function moveColor(mv: string | MonMove): string {
    return typeof mv === 'string' ? '#52525b' : (TYPE_COLORS[typeSlug(mv.type)] ?? '#52525b');
  }

  function isTrainerChecked(id: string, fallback?: boolean): boolean {
    return localTrainerDone[id] ?? Boolean(fallback);
  }

  function isMonChecked(id: string, fallback?: boolean): boolean {
    return localMonDone[id] ?? Boolean(fallback);
  }
</script>

<article
  id={spread.id}
  data-slot="route-spread"
  data-cleared={isCleared ? 'true' : undefined}
  class={cn('rf-folio', className)}
>
  <!-- Sticky Folio Header with Embedded 2px Emerald Progress Hairline -->
  <header class="rf-hdr">
    <div class="rf-id">
      <span class="rf-num rf-mono">{spread.zoneFolio}</span>
      <h2 class="rf-title">{spread.title}</h2>
    </div>

    <div class="rf-ctrls">
      {#if totalChecklist > 0}
        <span class="rf-prog rf-mono">{doneChecklist} / {totalChecklist} DONE</span>
      {/if}
      <TrackerCheckbox
        variant="completion"
        size="sm"
        checked={isCleared}
        ariaLabel={`Mark ${spread.title} explored`}
        onCheckedChange={(next) => {
          onClearedChange?.(spread.id, next);
        }}
      />
    </div>

    <div class="rf-prog-line" style:width={`${progPct}%`} aria-hidden="true"></div>
  </header>

  <!-- Top Band: Full-Bleed Pixel-Crisp Map + Interactive Pins | Flat Hairline Route Gate & Pickups -->
  {#if mapStage || spread.mapImageUrl || atlasKey || (spread.gates && spread.gates.length > 0)}
    <div class="rf-top">
      {#if mapStage || spread.mapImageUrl}
        <div class="rf-map-stage">
          {#if mapStage}
            {@render mapStage()}
          {:else if spread.mapImageUrl}
            <img
              class="rf-map-img"
              src={spread.mapImageUrl}
              alt={spread.mapAlt ?? `${spread.title} map`}
              width="820"
              height="505"
              loading="lazy"
              decoding="async"
            />
          {/if}
          <span class="rf-map-stamp rf-mono">{spread.chapterLabel} · PIXEL ATLAS</span>
          {#each resolvedPins as pin (pin.code)}
            <button
              type="button"
              class={cn(
                'rf-pin rf-mono',
                pin.kind === 'item' && 'is-item',
                pin.kind === 'trainer' && 'is-trainer',
                activePin === pin.code && 'is-active',
              )}
              style:left={`${pin.leftPct}%`}
              style:top={`${pin.topPct}%`}
              title={`${pin.code} · ${pin.label}`}
              onmouseenter={() => (activePin = pin.code)}
              onmouseleave={() => (activePin = null)}
              onclick={() => (activePin = activePin === pin.code ? null : pin.code)}
            >
              {pin.code}
            </button>
          {/each}
        </div>
      {/if}

      <div class="rf-key-col">
        <div class="rf-band-hdr rf-mono">
          <span>ROUTE GATES &amp; PICKUPS</span>
          <span>
            {#if spread.itemCount !== undefined}{spread.itemCount} ITEMS{/if}
            {#if spread.grottoCount && spread.grottoCount > 0}
              · {spread.grottoCount} GROTTO{/if}
          </span>
        </div>

        {#if spread.subtitle}
          <p class="rf-sub">{spread.subtitle}</p>
        {/if}

        {#if atlasKey}
          <div class="p-3 border-b border-border">{@render atlasKey()}</div>
        {/if}

        {#if spread.gates && spread.gates.length > 0}
          {#each spread.gates as gate, gIdx (gate.id)}
            {@const code = `B${gIdx + 1}`}
            <div
              class={cn('rf-gate-row', activePin === code && 'is-hl')}
              role="presentation"
              onmouseenter={() => (activePin = code)}
              onmouseleave={() => (activePin = null)}
            >
              <div class="rf-gl-top">
                <span>
                  <span class="rf-code-pill rf-mono">{code}</span>
                  <span>{gate.destination}</span>
                </span>
                <Link href={gate.href} tone="primary" underline="hover" class="rf-mono text-[10px] whitespace-nowrap">
                  {gate.label}
                </Link>
              </div>
              {#if gate.gateHref || gate.gateLabel}
                <a href={gate.gateHref ?? gate.href} class="rf-gl-inside">
                  <span>{gate.direction ? `${gate.direction} · ` : ''}{gate.gateLabel ?? 'Inside Gate'}</span>
                  <span class="rf-mono inline-flex items-center gap-1 uppercase">
                    Open <span class="icon-[lucide--chevron-right] size-3 shrink-0" aria-hidden="true"></span>
                  </span>
                </a>
              {/if}
            </div>
          {/each}
        {/if}
      </div>
    </div>
  {/if}

  <!-- Lower Split: 2×2 Hairline Encounter Matrix + Balanced Hairline Route Trainer Strip -->
  <div class="rf-bot">
    {#if encounterGroups.length > 0 && activeGroup}
      <section class="rf-bot-col" aria-label="Wild encounters">
        <div class="rf-band-hdr rf-mono">
          <span>WILD ENCOUNTERS · {activeGroup.key.toUpperCase()}</span>
          <span>
            {activeGroup.pools.reduce((sum, p) => sum + p.mons.length, 0)} SPECIES
          </span>
        </div>

        {#if encounterGroups.length > 1}
          <div class="rf-enc-tabs" role="tablist" aria-label="Encounter tables">
            {#each encounterGroups as grp (grp.key)}
              <button
                type="button"
                role="tab"
                aria-selected={activeEncounterTab === grp.key}
                onclick={() => (selectedEncounterTab = grp.key)}
              >
                {grp.key} ({grp.pools.reduce((s, p) => s + p.mons.length, 0)})
              </button>
            {/each}
          </div>
        {/if}

        {#each activeGroup.pools as pool (pool.id)}
          {@const visibleMons = hideDone ? pool.mons.filter((m) => !isMonChecked(m.id, m.checked)) : pool.mons}
          <div class="rf-enc-meta rf-mono">
            <span>{pool.method}</span>
            <span>{pool.mons.length} species</span>
          </div>
          <div class="rf-enc-ledger">
            {#each visibleMons as mon (mon.id)}
              <MonChip
                mon={{ ...mon, checked: isMonChecked(mon.id, mon.checked) }}
                showCheckbox={true}
                onCheckedChange={(id, next) => {
                  localMonDone[id] = next;
                  onMonTrack?.(id, next);
                }}
                onSelect={onMonSelect}
                class="border-0 rounded-none"
              />
            {/each}
          </div>
        {/each}
      </section>
    {/if}

    {#if spread.trainers && spread.trainers.length > 0}
      <section class="rf-bot-col" aria-label="Route trainers">
        <div class="rf-band-hdr rf-mono">
          <span>ROUTE TRAINERS · {spread.trainers.length} BATTLES</span>
          <span>TYPES + MOVES</span>
        </div>

        <div class="rf-tr-rows">
          {#each spread.trainers as trainer, tIdx (trainer.id)}
            {@const done = isTrainerChecked(trainer.id, trainer.checked)}
            {@const tCode = `T${tIdx + 1}`}
            {#if !hideDone || !done}
              <div
                class={cn('rf-tr-entry', done && 'is-done', activePin === tCode && 'is-hl')}
                role="presentation"
                onmouseenter={() => (activePin = tCode)}
                onmouseleave={() => (activePin = null)}
              >
                <div class="rf-tr-top">
                  <span class="rf-tr-who">
                    <span class="rf-mono text-muted-foreground mr-1">{tCode} ·</span>
                    {trainer.trainerName}
                    {#if trainer.format}
                      <small class="rf-mono">{trainer.format.toUpperCase()}</small>
                    {/if}
                    {#if trainer.isTough}
                      <span class="rf-tough rf-mono">TOUGH</span>
                    {/if}
                  </span>

                  <TrackerCheckbox
                    variant="completion"
                    size="sm"
                    checked={done}
                    ariaLabel={`Mark ${trainer.trainerName} defeated`}
                    onCheckedChange={(next) => {
                      localTrainerDone[trainer.id] = next;
                      onTrainerTrack?.(trainer.id, next);
                    }}
                  />
                </div>

                {#if trainer.warningNote}
                  <p class="rf-tr-warn">{trainer.warningNote}</p>
                {/if}

                {#each trainer.mons as mon (mon.id)}
                  <div class="rf-tr-mon">
                    <div class="rf-tr-mon-line">
                      <span>
                        <button
                          type="button"
                          class="bg-transparent border-0 p-0 font-bold text-foreground cursor-pointer hover:text-primary"
                          onclick={() => onTrainerMonSelect?.(mon)}
                        >
                          {mon.name}
                        </button>
                        {#if mon.level !== undefined}
                          <span class="rf-mono text-[9.5px] text-muted-foreground ml-1">LV {mon.level}</span>
                        {/if}
                        {#each mon.types as tp (tp)}
                          <i class={`t-img t-bg-${typeSlug(tp)} ml-1`} role="img" aria-label={tp} title={tp}></i>
                        {/each}
                      </span>
                      <span class="rf-cond text-[10px] text-muted-foreground">
                        {mon.ability ?? ''}{mon.ability && mon.heldItem ? ' · ' : ''}{mon.heldItem ?? ''}
                      </span>
                    </div>
                    {#if mon.moves && mon.moves.length > 0}
                      <div class="rf-tr-mvs rf-cond">
                        {#each mon.moves as mv (moveName(mv))}
                          <div class="rf-tr-mv">
                            <span class="rf-tr-bar" style:background={moveColor(mv)}></span>
                            <span>{moveName(mv)}</span>
                          </div>
                        {/each}
                      </div>
                    {/if}
                  </div>
                {/each}
              </div>
            {/if}
          {/each}
        </div>
      </section>
    {/if}
  </div>

  {#if spread.storyBeats && spread.storyBeats.length > 0}
    <div class="rf-beats">
      {#each spread.storyBeats as beat (beat.id)}
        <StoryBeatCard {beat} onCheckedChange={onStoryTrack} onMapJump={onStoryMapJump} />
      {/each}
    </div>
  {/if}
</article>

<style>
  .rf-folio {
    background: var(--background);
    color: var(--foreground);
    border: 1px solid var(--border);
    border-radius: 10px;
    overflow: hidden;
    position: relative;
    container-type: inline-size;
  }

  .rf-mono {
    font-family: var(--font-mono, ui-monospace, monospace);
    font-variant-numeric: tabular-nums slashed-zero;
  }

  .rf-cond {
    font-stretch: 86%;
    font-variation-settings: 'wdth' 86;
  }

  .rf-hdr {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 10px;
    padding: 10px 16px;
    background: var(--card);
    border-bottom: 1px solid var(--border);
    position: relative;
  }

  .rf-prog-line {
    position: absolute;
    left: 0;
    bottom: -1px;
    height: 2px;
    background: #10b981;
    transition: width 240ms ease;
  }

  .rf-id {
    display: flex;
    align-items: baseline;
    flex-wrap: wrap;
    gap: 10px;
  }

  .rf-num {
    font-size: 9px;
    font-weight: 700;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: var(--milestone-fg, #b45309);
  }

  .rf-title {
    margin: 0;
    font-family: var(--font-display, 'Fraunces', Georgia, serif);
    font-variation-settings:
      'opsz' 48,
      'wght' 750,
      'SOFT' 0,
      'WONK' 0;
    font-size: 22px;
    line-height: 1.05;
    letter-spacing: -0.025em;
  }

  .rf-ctrls {
    display: flex;
    align-items: center;
    gap: 6px;
  }

  .rf-prog {
    font-size: 9.5px;
    font-weight: 700;
    padding: 3.5px 8px;
    border-radius: 4px;
    background: color-mix(in oklch, #10b981 15%, var(--background));
    color: #065f46;
  }
  :global(html[data-theme='dark']) .rf-prog {
    color: #6ee7b7;
  }

  .rf-btn {
    appearance: none;
    border: 1px solid var(--border);
    background: var(--secondary);
    color: var(--foreground);
    font-size: 9.5px;
    font-weight: 700;
    line-height: 1;
    padding: 5px 8px;
    border-radius: 4px;
    cursor: pointer;
  }

  .rf-top {
    display: grid;
    grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr);
    border-bottom: 1px solid var(--border);
  }

  .rf-map-stage {
    position: relative;
    border-right: 1px solid var(--border);
    background: #050507;
    overflow: hidden;
  }

  .rf-map-img {
    width: 100%;
    height: 100%;
    aspect-ratio: 820 / 505;
    object-fit: cover;
    display: block;
    image-rendering: pixelated;
  }

  .rf-map-stamp {
    position: absolute;
    top: 8px;
    left: 8px;
    background: rgba(9, 9, 11, 0.84);
    border: 1px solid rgba(255, 255, 255, 0.16);
    color: #fafafa;
    padding: 3px 7px;
    font-size: 8.5px;
    font-weight: 700;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    backdrop-filter: blur(6px);
  }

  .rf-pin {
    position: absolute;
    transform: translate(-50%, -50%);
    min-width: 22px;
    height: 22px;
    padding: 0 5px;
    border-radius: 99px;
    background: #09090b;
    border: 2px solid #fbbf24;
    color: #fbbf24;
    font-size: 9px;
    font-weight: 700;
    line-height: 1;
    display: grid;
    place-items: center;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.7);
    cursor: pointer;
    transition: transform 140ms ease;
  }
  .rf-pin.is-item {
    border-color: #38bdf8;
    color: #bae6fd;
  }
  .rf-pin.is-trainer {
    border-color: #fb7185;
    color: #fecaca;
  }
  .rf-pin.is-active,
  .rf-pin:hover {
    transform: translate(-50%, -50%) scale(1.18);
    z-index: 5;
  }

  .rf-key-col {
    display: flex;
    flex-direction: column;
    background: var(--background);
  }

  .rf-band-hdr {
    padding: 7px 12px;
    border-bottom: 1px solid var(--border);
    background: var(--card);
    font-size: 8.5px;
    font-weight: 700;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: var(--muted-foreground);
    display: flex;
    justify-content: space-between;
    gap: 8px;
  }

  .rf-sub {
    margin: 0;
    padding: 8px 12px;
    border-bottom: 1px solid var(--border);
    font-size: 11px;
    line-height: 1.48;
    color: var(--muted-foreground);
  }

  .rf-gate-row {
    padding: 9px 12px;
    border-bottom: 1px solid var(--border);
    background: color-mix(in oklch, var(--primary) 5%, var(--background));
    display: flex;
    flex-direction: column;
    gap: 6px;
    transition: background-color 120ms;
  }
  .rf-gate-row:last-child {
    border-bottom: 0;
  }
  .rf-gate-row.is-hl {
    background: color-mix(in oklch, var(--primary) 12%, var(--background));
  }

  .rf-gl-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 6px;
    font-size: 11.5px;
    font-weight: 700;
  }

  .rf-code-pill {
    font-size: 9px;
    font-weight: 700;
    padding: 2px 5px;
    border-radius: 3px;
    background: color-mix(in oklch, var(--primary) 18%, var(--background));
    color: var(--milestone-fg, #b45309);
    border: 1px solid color-mix(in oklch, var(--primary) 40%, var(--border));
    margin-right: 6px;
  }

  .rf-gl-inside {
    border: 1px solid color-mix(in oklch, var(--primary) 42%, var(--border));
    background: var(--card);
    color: var(--milestone-fg, var(--foreground));
    font-size: 10px;
    font-weight: 700;
    padding: 6px 10px;
    border-radius: 5px;
    text-decoration: none;
    display: flex;
    align-items: center;
    justify-content: space-between;
    min-height: 32px;
  }

  .rf-bot {
    display: grid;
    grid-template-columns: minmax(0, 1.08fr) minmax(0, 1fr);
    background: var(--border);
    gap: 1px;
  }

  .rf-bot-col {
    background: var(--background);
    display: flex;
    flex-direction: column;
    min-width: 0;
  }

  .rf-enc-tabs {
    display: flex;
    border-bottom: 1px solid var(--border);
    background: var(--card);
  }
  .rf-enc-tabs button {
    appearance: none;
    border: 0;
    border-bottom: 2px solid transparent;
    background: transparent;
    color: var(--muted-foreground);
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 9.5px;
    font-weight: 700;
    padding: 7px 10px;
    cursor: pointer;
  }
  .rf-enc-tabs button[aria-selected='true'] {
    color: var(--milestone-fg, var(--foreground));
    border-bottom-color: var(--primary);
  }

  .rf-enc-meta {
    display: flex;
    justify-content: space-between;
    padding: 5px 12px;
    border-bottom: 1px solid var(--border);
    background: var(--secondary);
    font-size: 9px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--muted-foreground);
  }

  .rf-enc-ledger {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    background: var(--border);
    gap: 1px;
  }

  .rf-tr-rows {
    display: flex;
    flex-direction: column;
    flex: 1;
  }

  .rf-tr-entry {
    padding: 9px 12px;
    border-bottom: 1px solid var(--border);
    background: var(--card);
    display: flex;
    flex-direction: column;
    gap: 6px;
  }
  .rf-tr-entry:last-child {
    border-bottom: 0;
  }
  .rf-tr-entry.is-done {
    opacity: 0.58;
  }
  .rf-tr-entry.is-hl {
    background: color-mix(in oklch, #fb7185 8%, var(--card));
  }

  .rf-tr-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 6px;
  }

  .rf-tr-who {
    font-size: 11.5px;
    font-weight: 700;
    color: var(--foreground);
  }
  .rf-tr-who small {
    color: var(--muted-foreground);
    font-size: 9px;
    margin-left: 5px;
    font-weight: 600;
  }

  .rf-tough {
    margin-left: 5px;
    font-size: 8px;
    font-weight: 800;
    padding: 1.5px 5px;
    border-radius: 3px;
    background: rgba(239, 68, 68, 0.15);
    color: #be123c;
  }
  :global(html[data-theme='dark']) .rf-tough {
    color: #fecaca;
  }

  .rf-tr-warn {
    margin: 0;
    padding: 5px 8px;
    border-left: 2px solid #f59e0b;
    background: color-mix(in oklch, #f59e0b 10%, var(--background));
    font-size: 10.5px;
    line-height: 1.4;
    color: var(--foreground);
  }

  .rf-tr-mon {
    display: flex;
    flex-direction: column;
    gap: 4px;
    padding-top: 4px;
    border-top: 1px dashed var(--border);
  }

  .rf-tr-mon-line {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 6px;
    font-size: 10.5px;
  }

  .rf-tr-mvs {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 3px 10px;
  }

  .rf-tr-mv {
    display: flex;
    align-items: center;
    gap: 5px;
    font-size: 10px;
    font-weight: 600;
    color: var(--foreground);
    padding: 2px 0;
    border-bottom: 1px solid color-mix(in oklch, var(--border) 60%, transparent);
  }

  .rf-tr-bar {
    width: 3px;
    height: 10px;
    border-radius: 1px;
    flex-shrink: 0;
  }

  .rf-beats {
    padding: 12px;
    border-top: 1px solid var(--border);
    display: flex;
    flex-direction: column;
    gap: 10px;
  }

  @container (max-width: 600px) {
    .rf-top,
    .rf-bot,
    .rf-enc-ledger {
      grid-template-columns: 1fr;
    }
    .rf-map-stage {
      border-right: 0;
      border-bottom: 1px solid var(--border);
    }
  }
</style>
