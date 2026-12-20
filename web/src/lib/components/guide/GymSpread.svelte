<script lang="ts">
  import { CopyButton } from '$lib/components/ui-extras/copy-button/index.js';
  import { getArtWrapPolygon } from '$lib/editorial-art-contours';
  import MonCardTactical from './MonCardTactical.svelte';
  import MonChip from './MonChip.svelte';
  import TrackerCheckbox from './TrackerCheckbox.svelte';
  import { typeSlug } from './types';
  import type { DifficultyMode, GymSpreadData, MonChipData, MonMove, MonTacticalData } from './types';
  import { cn } from '$lib/utils.js';

  interface Props {
    readonly spread: GymSpreadData;
    readonly trainerArtUrl?: string | undefined;
    readonly aceArtUrl?: string | undefined;
    readonly defaultTab?: 'roster' | 'playbook' | 'speed' | undefined;
    readonly class?: string | undefined;
    readonly onClearedChange?: ((id: string, cleared: boolean) => void) | undefined;
    readonly onDifficultyChange?: ((difficulty: DifficultyMode) => void) | undefined;
    readonly onOpenDossier?: (() => void) | undefined;
    readonly onCalcMon?: ((mon: MonTacticalData) => void) | undefined;
    readonly onSelectMon?: ((mon: MonTacticalData) => void) | undefined;
    readonly onMoveSelect?: ((move: MonMove, mon: MonTacticalData) => void) | undefined;
    readonly onCounterSelect?: ((mon: MonChipData) => void) | undefined;
    readonly onCounterTrack?: ((id: string, checked: boolean) => void) | undefined;
  }

  let {
    spread,
    trainerArtUrl,
    aceArtUrl,
    defaultTab = 'roster',
    class: className,
    onClearedChange,
    onDifficultyChange,
    onOpenDossier,
    onCalcMon,
    onSelectMon,
    onMoveSelect,
    onCounterSelect,
    onCounterTrack,
  }: Props = $props();

  let selectedTab = $state<'roster' | 'playbook' | 'speed' | undefined>(undefined);
  const activeTab = $derived(selectedTab ?? defaultTab);
  let activeDiff = $state<DifficultyMode | undefined>(undefined);
  const currentDiff = $derived<DifficultyMode>(activeDiff ?? spread.scout.difficulty);
  let prepChecked = $state<Record<string, boolean>>({});

  const resolvedTrainerArt = $derived(trainerArtUrl ?? spread.trainerArtUrl);
  const resolvedAceArt = $derived(aceArtUrl ?? spread.aceArtUrl);
  const isCleared = $derived(Boolean(spread.cleared));

  const TYPE_ACCENTS: Readonly<Record<string, string>> = {
    electric: '#fbbf24',
    normal: '#94a3b8',
    poison: '#a855f7',
    bug: '#84cc16',
    ground: '#d97706',
    flying: '#38bdf8',
    dragon: '#818cf8',
    water: '#06b6d4',
    fire: '#f97316',
    grass: '#22c55e',
    ice: '#38bdf8',
    fighting: '#ef4444',
    psychic: '#ec4899',
    rock: '#a8a29e',
    ghost: '#8b5cf6',
    dark: '#71717a',
    steel: '#94a3b8',
    fairy: '#f472b6',
  };

  const primaryTypeSlug = $derived(spread.specialtyTypes?.[0] ? typeSlug(spread.specialtyTypes[0]) : 'electric');
  const gymAccent = $derived(TYPE_ACCENTS[primaryTypeSlug] ?? '#fbbf24');

  const trainerWrapPolygon = $derived.by(() => {
    if (!resolvedTrainerArt) {
      return null;
    }
    const normalized = resolvedTrainerArt.startsWith('/') ? resolvedTrainerArt : `/${resolvedTrainerArt}`;
    const artIdx = normalized.indexOf('/art/');
    const key = artIdx >= 0 ? normalized.slice(artIdx) : normalized;
    return getArtWrapPolygon(key, 'left');
  });

  const levelOffset = $derived(
    currentDiff === spread.scout.difficulty
      ? 0
      : currentDiff === 'challenge'
        ? spread.scout.difficulty === 'easy'
          ? 4
          : 2
        : currentDiff === 'easy'
          ? spread.scout.difficulty === 'challenge'
            ? -4
            : -2
          : spread.scout.difficulty === 'challenge'
            ? -2
            : 2,
  );

  const effectiveCap = $derived(Math.max(1, spread.levelCap + levelOffset));

  const adjustedTeam = $derived(
    spread.team.map((mon) => {
      const baseLv = typeof mon.level === 'number' ? mon.level : Number(mon.level);
      const nextLv = Number.isFinite(baseLv) ? Math.max(1, baseLv + levelOffset) : mon.level;
      return {
        ...mon,
        level: nextLv,
        spriteUrl: mon.isAce && resolvedAceArt ? resolvedAceArt : mon.spriteUrl,
      };
    }),
  );

  const availableDiffs = $derived<ReadonlyArray<DifficultyMode>>(
    spread.scout.availableDifficulties && spread.scout.availableDifficulties.length > 0
      ? spread.scout.availableDifficulties
      : ['normal', 'challenge'],
  );

  // Accurate scaled speed ladder computed directly from spread.team speeds
  const speedTicks = $derived.by(() => {
    const raw = spread.team
      .map((mon) => {
        const parsedNote = mon.speedNote ? Number(mon.speedNote.replaceAll(/\D+/g, '')) : 0;
        const speed = parsedNote > 0 ? parsedNote : (mon.stats?.spe ?? 0);
        return { id: mon.id, name: mon.name, speed, isAce: Boolean(mon.isAce || mon.crest === 'ACE') };
      })
      .filter((t) => t.speed > 0)
      .sort((a, b) => a.speed - b.speed);

    const first = raw[0];
    const last = raw.at(-1);
    if (!first || !last) {
      return [];
    }
    const minSpe = first.speed;
    const maxSpe = last.speed;
    const span = Math.max(1, maxSpe - minSpe);
    return raw.map((t, idx) => {
      const proportional = raw.length === 1 ? 50 : 8 + ((t.speed - minSpe) / span) * 84;
      // Nudge overlapping ticks slightly so labels stay legible
      const prevRow = idx > 0 ? raw[idx - 1] : undefined;
      const prev = prevRow ? 8 + ((prevRow.speed - minSpe) / span) * 84 : -99;
      const pct = Math.min(94, Math.max(8, proportional - prev < 11 ? prev + 11 : proportional));
      return { ...t, pct };
    });
  });

  function switchDifficulty(mode: DifficultyMode): void {
    activeDiff = mode;
    onDifficultyChange?.(mode);
  }
</script>

<article
  id={spread.id}
  data-slot="gym-spread"
  data-cleared={isCleared ? 'true' : undefined}
  style:--gym={gymAccent}
  class={cn('gs-plate', className)}
>
  <!-- Top Publication Masthead Strip -->
  <header class="gs-folio-bar">
    <div class="gs-folio-id gs-mono">
      <span class="gs-folio-rule" aria-hidden="true"></span>
      <strong>{spread.chapterLabel}</strong>
      {#if spread.regionLabel || spread.badgeName}
        <span class="truncate">
          {#if spread.regionLabel}· {spread.regionLabel}{/if}
          {#if spread.badgeName}· {spread.badgeName}{/if}
        </span>
      {/if}
    </div>

    <div class="gs-ctrls">
      <div class="gs-seg" role="group" aria-label="Difficulty mode">
        {#each availableDiffs as mode (mode)}
          <button
            type="button"
            data-diff={mode}
            aria-pressed={currentDiff === mode}
            onclick={() => switchDifficulty(mode)}
          >
            {mode.toUpperCase()}
          </button>
        {/each}
      </div>

      {#if spread.copySummary}
        <CopyButton
          text={spread.copySummary}
          variant="outline"
          size="icon-sm"
          ariaLabel={`Copy ${spread.trainerName} battle summary`}
          copiedLabel="Battle summary copied"
        />
      {/if}

      <TrackerCheckbox
        variant="completion"
        size="sm"
        checked={isCleared}
        label={isCleared ? 'Cleared' : 'Clear'}
        ariaLabel={`Mark ${spread.trainerName} cleared`}
        onCheckedChange={(next) => {
          onClearedChange?.(spread.id, next);
        }}
      />
    </div>
  </header>

  <!-- Mobile 3-Tab Switcher (zero tab clipping!) -->
  <div class="gs-mob-tabs" role="tablist" aria-label={`${spread.trainerName} spread views`}>
    <button type="button" role="tab" aria-selected={activeTab === 'roster'} onclick={() => (selectedTab = 'roster')}>
      TEAM ({spread.team.length})
    </button>
    <button
      type="button"
      role="tab"
      aria-selected={activeTab === 'playbook'}
      onclick={() => (selectedTab = 'playbook')}
    >
      PLAYBOOK
    </button>
    <button type="button" role="tab" aria-selected={activeTab === 'speed'} onclick={() => (selectedTab = 'speed')}>
      SCOUT &amp; SPEED
    </button>
  </div>

  <!-- Master 2-Page Magazine Spread Grid -->
  <div class="gs-spread" data-mob-tab={activeTab}>
    <!-- Rotated Vertical Folio Spine -->
    <aside class="gs-spine gs-mono" aria-hidden="true">
      <span>{spread.chapterLabel}</span>
      <strong>{spread.badgeName ? `${spread.badgeName} · ` : ''}{spread.trainerName}</strong>
      <span>{currentDiff === 'easy' ? 'NO CAP' : `CAP ${effectiveCap}`}</span>
    </aside>

    <!-- LEFT PAGE: 3-Layer Depth Sandwich + Alpha Silhouette Wrap + 2-Col Brief + Scouting -->
    <section class="gs-page-left" data-pane="scout">
      <div class="gs-cover-stage">
        <div class="gs-halftone" aria-hidden="true"></div>
        <div class="gs-bleed-name" aria-hidden="true">{spread.trainerName.toUpperCase()}</div>
        <div class="gs-bleed-echo" aria-hidden="true">
          {(spread.badgeName ?? spread.trainerTitle ?? 'BOSS').toUpperCase()}
        </div>

        <div class="gs-reg-hdr">
          <h2 class="gs-reg-title">{spread.trainerName}</h2>
          <span class="gs-reg-num gs-mono">
            {(spread.specialtyTypes?.join(' / ') || 'BOSS').toUpperCase()} · {spread.team.length} MONS
          </span>
        </div>

        <div class="gs-wrap-stage">
          {#if resolvedTrainerArt}
            <img
              class="gs-trainer-cutout"
              src={resolvedTrainerArt}
              alt={`${spread.trainerTitle ?? 'Leader'} ${spread.trainerName}`}
              loading="lazy"
              decoding="async"
              style:shape-outside={trainerWrapPolygon ?? undefined}
            />
          {/if}

          <p class="gs-deck">
            {spread.playbook.dossierNarrative ??
              spread.playbook.arenaMechanicBody ??
              `${spread.trainerName} leads the ${spread.location ?? 'Gym'} encounter${currentDiff === 'easy' ? ' (Easy · Uncapped)' : ` at Level Cap ${effectiveCap}`}. Prepare type counters and speed control before committing your lead.`}
          </p>

          {#if spread.epithet || spread.location}
            <p class="gs-meta-prose">
              <strong>{spread.epithet ?? spread.trainerTitle}</strong>
              {#if spread.location}
                — {spread.location}.{/if}
            </p>
          {/if}

          {#if spread.quote}
            <blockquote class="gs-pullquote">“{spread.quote}”</blockquote>
          {/if}
        </div>
      </div>

      <!-- 2-Column Editorial Briefing Band -->
      <div class="gs-brief-cols">
        <div>
          <strong>{spread.playbook.arenaMechanicTitle ?? 'Arena · Scouting'}</strong>
          {spread.playbook.arenaMechanicBody ??
            `${spread.scout.battleFormat ?? 'Singles'} · Top Speed ${spread.scout.topSpeed} (${spread.scout.topSpeedMon ?? 'Ace'}).`}
        </div>
        <div>
          <strong>Reward · {spread.badgeName ?? 'Victory'}</strong>
          {spread.rewardLabel ?? `Level Cap ${effectiveCap} progression unlock.`}
        </div>
      </div>

      <!-- Full-Bleed Hairline Scouting Band: Weakness Heat Bar + Accurate Speed Ruler -->
      <div class="gs-scout-band">
        <div class="gs-scout-hdr">
          <span class="gs-scout-kicker gs-mono">WEAKNESS HEAT &amp; SPEED TIERS</span>
          <span class={cn('gs-cap-stamp gs-mono', `is-${currentDiff}`)}>
            {currentDiff === 'easy' ? 'NO CAP · EASY' : `CAP ${effectiveCap} · ${currentDiff.toUpperCase()}`}
          </span>
        </div>

        <div class="gs-heat-rows">
          {#each spread.scout.weaknesses.slice(0, 4) as wk (wk.type)}
            {@const totalSlots = Math.max(spread.team.length, wk.count, 1)}
            <div class="gs-heat-row">
              <i class={`t-img t-bg-${typeSlug(wk.type)}`} role="img" aria-label={wk.type} title={wk.type}></i>
              <div class="gs-heat-segs" style:grid-template-columns={`repeat(${totalSlots}, 1fr)`}>
                {#each Array.from({ length: totalSlots }, (_, idx) => idx) as segIdx (segIdx)}
                  <span
                    class={cn(
                      'gs-heat-seg',
                      segIdx < wk.count && 'is-on',
                      wk.quadCount && segIdx < wk.quadCount && 'is-quad',
                    )}
                  ></span>
                {/each}
              </div>
              <span class="gs-heat-val gs-mono">{wk.count}/{totalSlots}</span>
            </div>
          {/each}
        </div>

        {#if speedTicks.length > 0}
          <div class="gs-ruler-wrap" aria-label="Boss team speed ladder">
            <div class="gs-ruler-line">
              <div class="gs-ruler-fill"></div>
              {#each speedTicks as tk (tk.id)}
                <div class={cn('gs-rtick', tk.isAce && 'is-ace')} style:left={`${tk.pct}%`}>
                  <span class="gs-rtick-v gs-mono">{tk.speed}</span>
                  <div class="gs-rtick-dot"></div>
                  <span class="gs-rtick-n gs-cond">{tk.name}</span>
                </div>
              {/each}
            </div>
          </div>
        {/if}
      </div>
    </section>

    <!-- RIGHT PAGE: 2×2 Swiss Hairline Roster Ledger (CSS Subgrid) + Collapsible Playbook Plans -->
    <section class="gs-page-right">
      <div class="gs-roster-block" data-pane="roster">
        <div class="gs-roster-bar gs-mono">
          <span>TACTICAL ROSTER · {spread.team.length} POKÉMON</span>
          {#if onOpenDossier}
            <button type="button" class="gs-dossier-btn" onclick={onOpenDossier}>
              FULL DOSSIER <span class="ui-ic icon-[lucide--chevron-right]" aria-hidden="true"></span>
            </button>
          {/if}
        </div>

        <div class="gs-ledger-grid ed-ledger-subgrid">
          {#each adjustedTeam as mon (mon.id)}
            <MonCardTactical {mon} onCalc={onCalcMon} onSelect={onSelectMon} {onMoveSelect} />
          {/each}
        </div>
      </div>

      <div class="gs-playbook-block" data-pane="playbook">
        <div class="gs-pb-head gs-mono">
          <span>STRATEGY PLAYBOOK · {spread.playbook.phases.length} PHASES</span>
          <span>
            {spread.playbook.prepLevelTarget ?? (currentDiff === 'easy' ? 'NO CAP · EASY' : `CAP LV ${effectiveCap}`)}
          </span>
        </div>

        {#if spread.playbook.prepItems && spread.playbook.prepItems.length > 0}
          <div class="gs-prep-bar">
            {#each spread.playbook.prepItems as item (item)}
              {@const checked = Boolean(prepChecked[item])}
              <label class={cn('gs-prep-chk', checked && 'is-done')}>
                <input
                  type="checkbox"
                  {checked}
                  onchange={(e) => {
                    prepChecked[item] = e.currentTarget.checked;
                  }}
                />
                <span>{item}</span>
              </label>
            {/each}
          </div>
        {/if}

        {#each spread.playbook.phases as phase (phase.id)}
          <details class="gs-pb-plan">
            <summary>
              <span class="min-w-0">
                <span class="gs-pnum">{phase.stepNumber}</span>
                <span>{phase.title}</span>
              </span>
              <span class="gs-ptag gs-mono">{phase.tag}</span>
            </summary>
            <div class="gs-pb-body">
              <p class="m-0">{phase.guidance}</p>
              {#if phase.callouts && phase.callouts.length > 0}
                <div class="mt-2 flex flex-wrap gap-1">
                  {#each phase.callouts as c (c.label)}
                    <span class="gs-callout gs-mono">{c.label}</span>
                  {/each}
                </div>
              {/if}
            </div>
          </details>
        {/each}

        {#if spread.playbook.counters && spread.playbook.counters.length > 0}
          <div class="gs-counters">
            <div class="gs-pb-head gs-mono">
              <span>RECOMMENDED COUNTERS</span>
              <span>{spread.playbook.counters.length} PICKS</span>
            </div>
            <div class="gs-counter-grid">
              {#each spread.playbook.counters as pick (pick.id)}
                <MonChip
                  mon={{ ...pick.mon, subLabel: pick.role ?? pick.locationTag }}
                  onSelect={onCounterSelect}
                  onCheckedChange={onCounterTrack}
                  class="border-0"
                />
              {/each}
            </div>
          </div>
        {/if}
      </div>
    </section>
  </div>
</article>

<style>
  .gs-plate {
    --gym-ink: color-mix(in oklch, var(--gym, var(--primary)) 82%, var(--foreground));
    background: var(--background);
    color: var(--foreground);
    border: 1px solid var(--border);
    border-radius: 10px;
    overflow: hidden;
    position: relative;
    container-type: inline-size;
  }

  .gs-mono {
    font-family: var(--font-mono, ui-monospace, monospace);
    font-variant-numeric: tabular-nums slashed-zero;
  }

  .gs-cond {
    font-stretch: 86%;
    font-variation-settings: 'wdth' 86;
  }

  .gs-folio-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 8px;
    padding: 8px 14px;
    border-bottom: 1px solid var(--border);
    background: var(--card);
    position: relative;
    z-index: 5;
  }

  .gs-folio-id {
    display: flex;
    align-items: center;
    gap: 8px;
    min-width: 0;
    font-size: 9.5px;
    font-weight: 700;
    letter-spacing: 0.13em;
    text-transform: uppercase;
    color: var(--muted-foreground);
  }
  .gs-folio-id strong {
    color: var(--gym-ink);
    white-space: nowrap;
  }
  .gs-folio-rule {
    width: 14px;
    height: 2px;
    background: var(--gym, var(--primary));
    flex-shrink: 0;
  }

  .gs-ctrls {
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
  }

  .gs-seg {
    display: inline-flex;
    background: var(--secondary);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 2px;
    gap: 2px;
  }
  .gs-seg button {
    appearance: none;
    border: 0;
    background: transparent;
    color: var(--muted-foreground);
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 9px;
    font-weight: 700;
    line-height: 1;
    padding: 5px 7px;
    border-radius: 4px;
    cursor: pointer;
    letter-spacing: 0.04em;
    white-space: nowrap;
  }
  .gs-seg button[data-diff='easy'][aria-pressed='true'] {
    background: rgba(16, 185, 129, 0.16);
    color: #065f46;
    box-shadow: inset 0 0 0 1px rgba(16, 185, 129, 0.5);
  }
  .gs-seg button[data-diff='normal'][aria-pressed='true'] {
    background: rgba(59, 130, 246, 0.15);
    color: #1d4ed8;
    box-shadow: inset 0 0 0 1px rgba(96, 165, 250, 0.45);
  }
  .gs-seg button[data-diff='challenge'][aria-pressed='true'] {
    background: rgba(239, 68, 68, 0.15);
    color: #9f1239;
    box-shadow: inset 0 0 0 1px rgba(248, 113, 113, 0.5);
  }
  :global(html[data-theme='dark']) .gs-seg button[data-diff='easy'][aria-pressed='true'] {
    color: #6ee7b7;
  }
  :global(html[data-theme='dark']) .gs-seg button[data-diff='normal'][aria-pressed='true'] {
    color: #bfdbfe;
  }
  :global(html[data-theme='dark']) .gs-seg button[data-diff='challenge'][aria-pressed='true'] {
    color: #fecaca;
  }

  .gs-mob-tabs {
    display: none;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    background: var(--card);
    border-bottom: 1px solid var(--border);
  }
  .gs-mob-tabs button {
    appearance: none;
    border: 0;
    border-bottom: 2px solid transparent;
    background: transparent;
    color: var(--muted-foreground);
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 9.5px;
    font-weight: 700;
    padding: 9px 4px;
    cursor: pointer;
    white-space: nowrap;
  }
  .gs-mob-tabs button[aria-selected='true'] {
    color: var(--gym-ink);
    border-bottom-color: var(--gym, var(--primary));
  }

  .gs-spread {
    display: grid;
    grid-template-columns: 22px minmax(0, 1.02fr) minmax(0, 1.18fr);
  }

  .gs-spine {
    writing-mode: vertical-rl;
    transform: rotate(180deg);
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 12px 3px;
    background: var(--card);
    border-left: 1px solid var(--border);
    font-size: 8.5px;
    font-weight: 600;
    letter-spacing: 0.16em;
    text-transform: uppercase;
    color: var(--muted-foreground);
    user-select: none;
  }
  .gs-spine strong {
    color: var(--gym-ink);
  }

  .gs-page-left {
    border-right: 1px solid var(--border);
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    background: var(--background);
    position: relative;
    overflow: hidden;
  }

  .gs-cover-stage {
    position: relative;
    padding: 12px 14px 10px;
    overflow: hidden;
  }

  .gs-halftone {
    position: absolute;
    top: 0;
    left: 0;
    width: 210px;
    height: 280px;
    color: var(--gym, var(--primary));
    opacity: 0.22;
    background-image: radial-gradient(circle, currentColor 1.2px, transparent 1.3px);
    background-size: 6px 6px;
    mask-image: linear-gradient(135deg, black 18%, transparent 78%);
    pointer-events: none;
    z-index: 0;
  }

  .gs-bleed-name {
    position: absolute;
    top: 6px;
    left: 10px;
    right: -8px;
    font-family: var(--font-display, 'Fraunces', Georgia, serif);
    font-variation-settings:
      'opsz' 144,
      'wght' 900,
      'SOFT' 0,
      'WONK' 0;
    font-size: clamp(3.4rem, 11.5cqi, 5rem);
    line-height: 0.82;
    letter-spacing: -0.045em;
    color: var(--foreground);
    opacity: 0.11;
    z-index: 1;
    pointer-events: none;
    user-select: none;
    white-space: nowrap;
  }

  .gs-bleed-echo {
    position: absolute;
    top: 60px;
    left: 12px;
    font-family: var(--font-display, 'Fraunces', Georgia, serif);
    font-variation-settings:
      'opsz' 144,
      'wght' 800,
      'SOFT' 0,
      'WONK' 0;
    font-size: 28px;
    line-height: 0.9;
    letter-spacing: -0.02em;
    color: transparent;
    -webkit-text-stroke: 1px color-mix(in oklch, var(--gym, var(--primary)) 24%, transparent);
    z-index: 1;
    pointer-events: none;
    user-select: none;
  }

  .gs-reg-hdr {
    position: relative;
    z-index: 3;
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 8px;
    padding-bottom: 7px;
    border-bottom: 2px solid var(--gym, var(--primary));
    margin-bottom: 8px;
  }

  .gs-reg-title {
    margin: 0;
    font-family: var(--font-display, 'Fraunces', Georgia, serif);
    font-variation-settings:
      'opsz' 72,
      'wght' 800,
      'SOFT' 0,
      'WONK' 0;
    font-size: 30px;
    line-height: 0.94;
    letter-spacing: -0.03em;
    color: var(--foreground);
  }

  .gs-reg-num {
    font-size: 9px;
    font-weight: 700;
    letter-spacing: 0.11em;
    text-transform: uppercase;
    color: var(--gym-ink);
    white-space: nowrap;
  }

  .gs-wrap-stage {
    position: relative;
    z-index: 2;
    font-size: 11.5px;
    line-height: 1.56;
    color: var(--foreground);
    text-wrap: pretty;
  }
  .gs-wrap-stage::after {
    content: '';
    display: table;
    clear: both;
  }

  .gs-trainer-cutout {
    float: left;
    width: auto;
    height: auto;
    max-width: 180px;
    max-height: 248px;
    margin: -2px 14px 4px -6px;
    shape-margin: 14px;
    filter: drop-shadow(0 12px 18px rgba(0, 0, 0, 0.5));
  }

  .gs-deck {
    margin: 0 0 8px;
  }
  .gs-deck::first-letter {
    font-family: var(--font-display, 'Fraunces', Georgia, serif);
    font-variation-settings:
      'opsz' 72,
      'wght' 800,
      'SOFT' 0,
      'WONK' 0;
    font-size: 28px;
    line-height: 0.78;
    float: left;
    padding: 3px 4px 0 0;
    color: var(--gym-ink);
  }

  .gs-meta-prose {
    margin: 0 0 8px;
    color: var(--muted-foreground);
  }

  .gs-pullquote {
    margin: 6px 0 0;
    padding: 7px 10px;
    border-left: 2px solid var(--gym, var(--primary));
    background: color-mix(in oklch, var(--card) 92%, transparent);
    font-family: var(--font-display, 'Fraunces', Georgia, serif);
    font-style: italic;
    font-variation-settings:
      'opsz' 24,
      'wght' 430,
      'SOFT' 0,
      'WONK' 1;
    font-size: 11.5px;
    line-height: 1.44;
    color: var(--foreground);
  }

  .gs-brief-cols {
    padding: 10px 14px;
    border-top: 1px solid var(--border);
    columns: 2;
    column-gap: 14px;
    column-rule: 1px solid var(--border);
    font-size: 10.5px;
    line-height: 1.48;
    color: var(--muted-foreground);
  }
  .gs-brief-cols strong {
    display: block;
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 8.5px;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: var(--gym-ink);
    margin-bottom: 3px;
  }

  .gs-scout-band {
    border-top: 1px solid var(--border);
    background: var(--card);
    padding: 10px 14px 12px;
    display: flex;
    flex-direction: column;
    gap: 9px;
  }

  .gs-scout-hdr {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 6px;
    white-space: nowrap;
  }

  .gs-scout-kicker {
    font-size: 8.5px;
    font-weight: 700;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: var(--muted-foreground);
  }

  .gs-cap-stamp {
    font-size: 8.5px;
    font-weight: 800;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    padding: 3px 7px;
    border-radius: 4px;
    white-space: nowrap;
  }
  .gs-cap-stamp.is-challenge {
    background: rgba(239, 68, 68, 0.15);
    border: 1px solid rgba(248, 113, 113, 0.5);
    color: #9f1239;
  }
  .gs-cap-stamp.is-normal {
    background: rgba(59, 130, 246, 0.14);
    border: 1px solid rgba(96, 165, 250, 0.45);
    color: #1d4ed8;
  }
  .gs-cap-stamp.is-easy {
    background: rgba(16, 185, 129, 0.15);
    border: 1px solid rgba(16, 185, 129, 0.45);
    color: #065f46;
  }
  :global(html[data-theme='dark']) .gs-cap-stamp.is-challenge {
    color: #fecaca;
  }
  :global(html[data-theme='dark']) .gs-cap-stamp.is-normal {
    color: #bfdbfe;
  }
  :global(html[data-theme='dark']) .gs-cap-stamp.is-easy {
    color: #6ee7b7;
  }

  .gs-heat-rows {
    display: flex;
    flex-direction: column;
    gap: 4px;
  }

  .gs-heat-row {
    display: grid;
    grid-template-columns: 52px 1fr 28px;
    align-items: center;
    gap: 7px;
  }

  .gs-heat-segs {
    display: grid;
    gap: 2px;
  }

  .gs-heat-seg {
    height: 6px;
    background: var(--secondary);
  }
  .gs-heat-seg.is-on {
    background: var(--gym, var(--primary));
  }
  .gs-heat-seg.is-quad {
    background: #fb7185;
  }

  .gs-heat-val {
    text-align: right;
    font-size: 10px;
    font-weight: 700;
    color: var(--foreground);
  }

  .gs-ruler-wrap {
    position: relative;
    padding: 16px 6px 18px;
  }

  .gs-ruler-line {
    height: 2px;
    background: var(--border);
    position: relative;
  }

  .gs-ruler-fill {
    position: absolute;
    left: 0;
    top: 0;
    height: 2px;
    width: 94%;
    background: linear-gradient(90deg, var(--muted-foreground), var(--gym, var(--primary)));
  }

  .gs-rtick {
    position: absolute;
    top: -4px;
    transform: translateX(-50%);
  }

  .gs-rtick-dot {
    width: 9px;
    height: 9px;
    border-radius: 99px;
    background: var(--gym, var(--primary));
    border: 2px solid var(--card);
  }

  .gs-rtick.is-ace .gs-rtick-dot {
    background: #fb7185;
  }

  .gs-rtick-v {
    position: absolute;
    bottom: 11px;
    left: 50%;
    transform: translateX(-50%);
    font-size: 9px;
    font-weight: 700;
    color: var(--foreground);
    white-space: nowrap;
  }

  .gs-rtick-n {
    position: absolute;
    top: 11px;
    left: 50%;
    transform: translateX(-50%);
    font-size: 8.5px;
    color: var(--muted-foreground);
    white-space: nowrap;
  }

  .gs-page-right {
    display: flex;
    flex-direction: column;
    background: var(--background);
    min-width: 0;
  }

  .gs-roster-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 8px 12px;
    border-bottom: 1px solid var(--border);
    font-size: 8.5px;
    font-weight: 700;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: var(--muted-foreground);
    white-space: nowrap;
  }

  .gs-dossier-btn {
    border: 0;
    background: transparent;
    color: var(--gym-ink);
    font: inherit;
    cursor: pointer;
    padding: 0;
  }

  .gs-ledger-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    background: var(--border);
    gap: 1px;
    border-bottom: 1px solid var(--border);
  }

  .gs-pb-head {
    padding: 8px 12px;
    border-bottom: 1px solid var(--border);
    background: var(--card);
    display: flex;
    justify-content: space-between;
    gap: 8px;
    font-size: 8.5px;
    font-weight: 700;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: var(--gym-ink);
  }

  .gs-prep-bar {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    padding: 8px 12px;
    border-bottom: 1px solid var(--border);
    background: var(--background);
  }

  .gs-prep-chk {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 3px 8px;
    border: 1px solid var(--border);
    border-radius: 4px;
    background: var(--card);
    font-size: 10px;
    font-weight: 600;
    color: var(--foreground);
    cursor: pointer;
    user-select: none;
  }
  .gs-prep-chk input {
    accent-color: #10b981;
    margin: 0;
  }
  .gs-prep-chk.is-done {
    border-color: #10b981;
    color: #059669;
  }
  :global(html[data-theme='dark']) .gs-prep-chk.is-done {
    color: #6ee7b7;
  }

  .gs-pb-plan {
    border-bottom: 1px solid var(--border);
    background: var(--background);
  }
  .gs-pb-plan:last-child {
    border-bottom: 0;
  }

  .gs-pb-plan summary {
    list-style: none;
    padding: 8px 12px;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    font-size: 11.5px;
    font-weight: 700;
    color: var(--foreground);
  }
  .gs-pb-plan summary::-webkit-details-marker {
    display: none;
  }

  .gs-pnum {
    font-family: var(--font-display, 'Fraunces', Georgia, serif);
    font-variation-settings:
      'opsz' 36,
      'wght' 800,
      'SOFT' 0,
      'WONK' 0;
    font-size: 15px;
    color: var(--gym-ink);
    margin-right: 7px;
  }

  .gs-ptag {
    font-size: 8.5px;
    color: var(--muted-foreground);
    text-transform: uppercase;
    letter-spacing: 0.06em;
    white-space: nowrap;
  }

  .gs-pb-body {
    padding: 0 12px 10px;
    font-size: 11px;
    line-height: 1.5;
    color: var(--muted-foreground);
  }

  .gs-callout {
    font-size: 9px;
    font-weight: 700;
    padding: 2px 6px;
    border-radius: 3px;
    border: 1px solid var(--border);
    background: var(--card);
    color: var(--foreground);
  }

  .gs-counters {
    border-top: 1px solid var(--border);
  }

  .gs-counter-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    background: var(--border);
    gap: 1px;
  }

  @container (max-width: 680px) {
    .gs-mob-tabs {
      display: grid;
    }
    .gs-spread {
      grid-template-columns: 1fr;
    }
    .gs-spine {
      display: none;
    }
    .gs-page-left {
      border-right: 0;
      border-bottom: 1px solid var(--border);
    }
    .gs-ledger-grid,
    .gs-counter-grid {
      grid-template-columns: 1fr;
    }
    .gs-spread[data-mob-tab='roster'] [data-pane='playbook'],
    .gs-spread[data-mob-tab='roster'] [data-pane='scout'] {
      display: none;
    }
    .gs-spread[data-mob-tab='playbook'] [data-pane='roster'],
    .gs-spread[data-mob-tab='playbook'] [data-pane='scout'] {
      display: none;
    }
    .gs-spread[data-mob-tab='speed'] [data-pane='roster'],
    .gs-spread[data-mob-tab='speed'] [data-pane='playbook'] {
      display: none;
    }
  }
</style>
