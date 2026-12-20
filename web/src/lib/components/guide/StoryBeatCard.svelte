<script lang="ts">
  import { Link } from '$lib/components/ui-extras/link/index.js';
  import { getArtWrapPolygon } from '$lib/editorial-art-contours';
  import TrackerCheckbox from './TrackerCheckbox.svelte';
  import type { StoryBeatData } from './types';
  import { cn } from '$lib/utils.js';

  interface TransitStop {
    readonly code: string;
    readonly name: string;
    readonly isBoss?: boolean | undefined;
  }

  interface TelemetryStat {
    readonly value: string;
    readonly accent?: string | undefined;
    readonly label: string;
  }

  interface Props {
    readonly beat: StoryBeatData;
    readonly chapterNumber?: string | undefined;
    readonly transitStops?: ReadonlyArray<TransitStop> | undefined;
    readonly telemetry?: ReadonlyArray<TelemetryStat> | undefined;
    readonly bleedLabel?: string | undefined;
    readonly class?: string | undefined;
    readonly onCheckedChange?: ((id: string, checked: boolean) => void) | undefined;
    readonly onMapJump?: ((beat: StoryBeatData) => void) | undefined;
  }

  let {
    beat,
    chapterNumber,
    transitStops,
    telemetry,
    bleedLabel,
    class: className,
    onCheckedChange,
    onMapJump,
  }: Props = $props();

  const variant = $derived(beat.variant ?? 'milestone');
  const isLegendary = $derived(variant === 'legendary');
  const isChapter = $derived(variant === 'chapter');
  const isChecked = $derived(Boolean(beat.checked));

  const resolvedChapterNum = $derived.by(() => {
    if (chapterNumber) {
      return chapterNumber;
    }
    const match = beat.kicker.match(/(?:chapter|ch\.?)\s*0*(\d+)/i);
    if (match?.[1]) {
      return match[1].padStart(2, '0');
    }
    return '01';
  });

  const resolvedBleed = $derived.by(() => {
    if (bleedLabel) {
      return bleedLabel;
    }
    const words = beat.title
      .replaceAll(/[^a-zA-Z0-9\s-]/g, '')
      .trim()
      .split(/\s+/);
    return (words.at(-1) ?? 'LEGEND').toUpperCase();
  });

  const artWrapPolygon = $derived.by(() => {
    if (!beat.artUrl) {
      return null;
    }
    const normalized = beat.artUrl.startsWith('/') ? beat.artUrl : `/${beat.artUrl}`;
    const idx = normalized.indexOf('/art/');
    const key = idx >= 0 ? normalized.slice(idx) : normalized;
    return getArtWrapPolygon(key, 'right');
  });

  const resolvedStops = $derived<ReadonlyArray<TransitStop>>(
    transitStops ?? [
      { code: '01', name: 'Arrival' },
      { code: '02', name: 'Route Scout' },
      { code: '03', name: 'Pickups' },
      { code: '04', name: 'Prep' },
      { code: 'BOSS', name: '★ Climax', isBoss: true },
    ],
  );

  const resolvedTelemetry = $derived<ReadonlyArray<TelemetryStat>>(
    telemetry ?? [
      { value: beat.badgeLabel ?? 'LEGENDARY', label: 'ENCOUNTER CLASS' },
      { value: beat.rewardLabel?.split('·')[0]?.trim() || 'LV 70', label: 'ENCOUNTER LEVEL' },
      { value: 'RATE 3', label: 'CAPTURE ODDS' },
      { value: beat.mapJumpLabel ?? 'UNOVA', label: 'LOCATION' },
    ],
  );
</script>

{#if isChapter}
  <!-- A. CHAPTER FRONTISPIECE (Unclipped Swiss Numeral Column + Continuous Transit Rail) -->
  <article
    id={beat.id}
    data-slot="story-beat-card"
    data-variant="chapter"
    data-checked={isChecked ? 'true' : undefined}
    class={cn('sb-ch-plate', className)}
  >
    <div class="sb-ch-top-rule" aria-hidden="true"></div>
    <div class="sb-ch-grid">
      <aside class="sb-ch-num-col" aria-hidden="true">
        <span class="sb-big-num">{resolvedChapterNum}</span>
        <span class="sb-num-meta sb-mono">UNOVA · VOL II</span>
      </aside>

      <div class="sb-ch-main">
        <div class="sb-ch-halftone" aria-hidden="true"></div>

        <div class="sb-ch-meta-bar">
          <span class="sb-kicker sb-mono">{beat.kicker}</span>
          <div class="flex items-center gap-2">
            {#if beat.rewardLabel}
              <span class="sb-cap-tag sb-mono">{beat.rewardLabel}</span>
            {/if}
            {#if beat.trackable !== false}
              <TrackerCheckbox
                variant="completion"
                size="sm"
                checked={isChecked}
                ariaLabel={`Mark ${beat.title} complete`}
                onCheckedChange={(next) => onCheckedChange?.(beat.id, next)}
              />
            {/if}
          </div>
        </div>

        <h3 class="sb-ch-title">{beat.title}</h3>

        <div class="sb-ch-wrap">
          {#if beat.artUrl}
            <img
              class="sb-art-right"
              src={beat.artUrl}
              alt={beat.artAlt ?? beat.title}
              width="192"
              height="184"
              loading="lazy"
              decoding="async"
              style:shape-outside={artWrapPolygon ?? undefined}
            />
          {/if}
          <p class="sb-deck">{beat.leadCopy}</p>
          {#if beat.bodyCopy}
            <p class="sb-body">{beat.bodyCopy}</p>
          {/if}
        </div>
      </div>
    </div>

    <!-- Continuous Cartographic Transit Rail -->
    <nav
      class="sb-transit-rail"
      style:grid-template-columns={`repeat(${resolvedStops.length}, minmax(0, 1fr))`}
      aria-label={`${beat.title} progression`}
    >
      {#each resolvedStops as stop (stop.code + stop.name)}
        <div class={cn('sb-stop', stop.isBoss && 'is-boss')}>
          <span class="sb-stop-dot"></span>
          <span class="sb-stop-num sb-mono">{stop.code}</span>
          <span class="sb-stop-name">{stop.name}</span>
        </div>
      {/each}
    </nav>
  </article>
{:else if isLegendary}
  <!-- B. LEGENDARY CLIMAX SPREAD (Violet + Cyan Plasma Diagonal + Halftone + Rim Light + Telemetry Ledger) -->
  <article
    id={beat.id}
    data-slot="story-beat-card"
    data-variant="legendary"
    data-checked={isChecked ? 'true' : undefined}
    class={cn('sb-leg-plate', className)}
  >
    <div class="sb-leg-top-rule" aria-hidden="true"></div>
    <div class="sb-leg-slash" aria-hidden="true"></div>
    <div class="sb-leg-halftone" aria-hidden="true"></div>
    <div class="sb-leg-bleed" aria-hidden="true">{resolvedBleed}</div>

    <div class="sb-leg-inner">
      <div class="sb-leg-hdr">
        <span class="sb-leg-kicker sb-mono">{beat.kicker}</span>
        <div class="flex items-center gap-2">
          <span class="sb-leg-pill sb-mono">{beat.badgeLabel ?? 'LEGENDARY CLIMAX'}</span>
          {#if beat.trackable !== false}
            <TrackerCheckbox
              variant="completion"
              size="sm"
              checked={isChecked}
              ariaLabel={`Mark ${beat.title} complete`}
              onCheckedChange={(next) => onCheckedChange?.(beat.id, next)}
            />
          {/if}
        </div>
      </div>

      <h3 class="sb-leg-title">{beat.title}</h3>
      {#if beat.rewardLabel}
        <p class="sb-leg-sub sb-mono">{beat.rewardLabel}</p>
      {/if}

      <div class="sb-leg-wrap">
        {#if beat.artUrl}
          <img
            class="sb-leg-art"
            src={beat.artUrl}
            alt={beat.artAlt ?? beat.title}
            width="236"
            height="236"
            loading="lazy"
            decoding="async"
            style:shape-outside={artWrapPolygon ?? undefined}
          />
        {/if}
        <p class="sb-leg-story">{beat.leadCopy}</p>
        {#if beat.bodyCopy}
          <p class="sb-body">{beat.bodyCopy}</p>
        {/if}
      </div>
    </div>

    <!-- 4-Column Big-Number Architectural Telemetry Ledger -->
    <div class="sb-tele-ledger">
      {#each resolvedTelemetry.slice(0, 4) as item (item.label)}
        <div class="sb-tele-cell">
          <div class="sb-tele-big">{item.value}</div>
          <div class="sb-tele-k sb-mono">{item.label}</div>
        </div>
      {/each}
    </div>
  </article>
{:else}
  <!-- C. MILESTONE EDITORIAL BEAT -->
  <article
    id={beat.id}
    data-slot="story-beat-card"
    data-variant="milestone"
    data-checked={isChecked ? 'true' : undefined}
    class={cn('sb-ms-plate', isChecked && 'is-checked', className)}
  >
    <div class="sb-ms-hdr">
      <div class="flex items-center gap-2">
        <span class="sb-ms-rule" aria-hidden="true"></span>
        <span class="sb-kicker sb-mono">{beat.badgeLabel ?? 'STORY BEAT'} · {beat.kicker}</span>
      </div>
      {#if beat.trackable !== false}
        <TrackerCheckbox
          variant="completion"
          size="sm"
          checked={isChecked}
          ariaLabel={`Mark ${beat.title} complete`}
          onCheckedChange={(next) => onCheckedChange?.(beat.id, next)}
        />
      {/if}
    </div>

    <div class="sb-ms-body">
      {#if beat.artUrl}
        <img
          class="sb-ms-art"
          src={beat.artUrl}
          alt={beat.artAlt ?? beat.title}
          width="148"
          height="148"
          loading="lazy"
          decoding="async"
          style:shape-outside={artWrapPolygon ?? undefined}
        />
      {/if}
      <h3 class="sb-ms-title">{beat.title}</h3>
      <p class="sb-deck">{beat.leadCopy}</p>
      {#if beat.bodyCopy}
        <p class="sb-body">{beat.bodyCopy}</p>
      {/if}
    </div>

    {#if beat.rewardLabel || beat.mapJumpHref || onMapJump}
      <footer class="sb-ms-foot">
        <span class="sb-ms-reward sb-mono">{beat.rewardLabel ?? ''}</span>
        {#if onMapJump}
          <button type="button" class="sb-jump-btn sb-mono" onclick={() => onMapJump(beat)}>
            <span>{beat.mapJumpLabel ?? 'Jump to Map'}</span>
            <span class="icon-[lucide--chevron-right] size-3 shrink-0 opacity-75" aria-hidden="true"></span>
          </button>
        {:else if beat.mapJumpHref}
          <Link
            href={beat.mapJumpHref}
            tone="primary"
            underline="hover"
            class="sb-mono inline-flex items-center gap-1 text-[10.5px] font-bold"
          >
            <span>{beat.mapJumpLabel ?? 'Jump to Map'}</span>
            <span class="icon-[lucide--chevron-right] size-3 shrink-0 opacity-75" aria-hidden="true"></span>
          </Link>
        {/if}
      </footer>
    {/if}
  </article>
{/if}

<style>
  .sb-mono {
    font-family: var(--font-mono, ui-monospace, monospace);
    font-variant-numeric: tabular-nums slashed-zero;
  }

  /* A. CHAPTER OPENER */
  .sb-ch-plate {
    background: var(--background);
    color: var(--foreground);
    border: 1px solid var(--border);
    border-radius: 10px;
    overflow: hidden;
    position: relative;
    container-type: inline-size;
  }
  .sb-ch-top-rule {
    height: 2px;
    background: linear-gradient(90deg, var(--primary), color-mix(in oklch, var(--primary) 20%, var(--border)));
  }
  .sb-ch-grid {
    display: grid;
    grid-template-columns: 92px minmax(0, 1fr);
    position: relative;
  }
  .sb-ch-num-col {
    border-right: 1px solid var(--border);
    background: var(--card);
    padding: 16px 8px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    align-items: center;
  }
  .sb-big-num {
    font-family: var(--font-display, 'Fraunces', Georgia, serif);
    font-variation-settings:
      'opsz' 144,
      'wght' 300,
      'SOFT' 0,
      'WONK' 0;
    font-size: 62px;
    line-height: 0.85;
    letter-spacing: -0.05em;
    color: transparent;
    -webkit-text-stroke: 1.4px color-mix(in oklch, var(--primary) 65%, var(--foreground));
  }
  .sb-num-meta {
    writing-mode: vertical-rl;
    transform: rotate(180deg);
    font-size: 8.5px;
    font-weight: 700;
    letter-spacing: 0.16em;
    text-transform: uppercase;
    color: var(--muted-foreground);
  }
  .sb-ch-main {
    padding: 16px 18px 14px;
    position: relative;
    overflow: hidden;
  }
  .sb-ch-halftone {
    position: absolute;
    top: 0;
    right: 0;
    width: 240px;
    height: 200px;
    color: var(--primary);
    opacity: 0.16;
    background-image: radial-gradient(circle, currentColor 1.2px, transparent 1.3px);
    background-size: 6px 6px;
    mask-image: linear-gradient(225deg, black 10%, transparent 72%);
    pointer-events: none;
  }
  .sb-ch-meta-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 8px;
    position: relative;
    z-index: 2;
  }
  .sb-kicker {
    font-size: 9px;
    font-weight: 700;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: var(--milestone-fg, #b45309);
  }
  .sb-cap-tag {
    font-size: 9px;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    padding: 2.5px 7px;
    border-radius: 4px;
    border: 1px solid color-mix(in oklch, var(--primary) 42%, var(--border));
    background: color-mix(in oklch, var(--primary) 13%, var(--background));
    color: var(--milestone-fg, #b45309);
  }
  .sb-ch-title {
    margin: 0 0 10px;
    font-family: var(--font-display, 'Fraunces', Georgia, serif);
    font-variation-settings:
      'opsz' 96,
      'wght' 750,
      'SOFT' 0,
      'WONK' 0;
    font-size: clamp(1.75rem, 4.4cqi, 2.5rem);
    line-height: 0.98;
    letter-spacing: -0.03em;
    position: relative;
    z-index: 2;
  }
  .sb-ch-wrap {
    position: relative;
    z-index: 2;
    font-size: 12px;
    line-height: 1.56;
    color: var(--foreground);
    text-wrap: pretty;
  }
  .sb-ch-wrap::after {
    content: '';
    display: table;
    clear: both;
  }
  .sb-art-right {
    float: right;
    width: 184px;
    height: 176px;
    object-fit: contain;
    margin: -26px -8px 0 10px;
    shape-margin: 12px;
    filter: drop-shadow(0 12px 18px rgba(0, 0, 0, 0.48));
  }
  .sb-deck {
    margin: 0 0 7px;
  }
  .sb-deck::first-letter {
    font-family: var(--font-display, 'Fraunces', Georgia, serif);
    font-variation-settings:
      'opsz' 72,
      'wght' 800,
      'SOFT' 0,
      'WONK' 0;
    font-size: 30px;
    line-height: 0.78;
    float: left;
    padding: 3px 4px 0 0;
    color: var(--milestone-fg, #b45309);
  }
  .sb-body {
    margin: 0;
    font-size: 11.5px;
    line-height: 1.52;
    color: var(--muted-foreground);
  }
  .sb-transit-rail {
    border-top: 1px solid var(--border);
    background: var(--card);
    padding: 12px 18px 11px;
    display: grid;
    position: relative;
  }
  .sb-transit-rail::before {
    content: '';
    position: absolute;
    left: 26px;
    right: 26px;
    top: 18px;
    height: 1px;
    background: var(--border);
  }
  .sb-stop {
    position: relative;
    z-index: 1;
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 4px;
  }
  .sb-stop-dot {
    width: 11px;
    height: 11px;
    border-radius: 99px;
    background: var(--background);
    border: 2px solid var(--muted-foreground);
  }
  .sb-stop.is-boss .sb-stop-dot {
    background: var(--primary);
    border-color: var(--primary);
  }
  .sb-stop-num {
    font-size: 8px;
    color: var(--muted-foreground);
    font-weight: 700;
  }
  .sb-stop-name {
    font-size: 10px;
    font-weight: 700;
    color: var(--foreground);
    white-space: nowrap;
  }
  .sb-stop.is-boss .sb-stop-name {
    color: var(--milestone-fg, #b45309);
  }

  /* B. LEGENDARY CLIMAX SPREAD */
  .sb-leg-plate {
    --leg-border: var(--legendary-border, #a855f7);
    --leg-fg: var(--legendary-fg, #5b21b6);
    --leg-ice: #0284c7;
    background: var(--background);
    color: var(--foreground);
    border: 1px solid color-mix(in oklch, var(--leg-border) 50%, var(--border));
    border-radius: 10px;
    overflow: hidden;
    position: relative;
    container-type: inline-size;
  }
  :global(html[data-theme='dark']) .sb-leg-plate {
    --leg-fg: #e9d5ff;
    --leg-ice: #38bdf8;
  }
  .sb-leg-top-rule {
    height: 2px;
    background: linear-gradient(90deg, var(--leg-border), var(--primary), var(--leg-ice));
  }
  .sb-leg-slash {
    position: absolute;
    inset: 0;
    background:
      radial-gradient(circle at 80% 44%, color-mix(in oklch, var(--leg-ice) 30%, transparent), transparent 48%),
      radial-gradient(circle at 64% 72%, color-mix(in oklch, var(--leg-border) 28%, transparent), transparent 52%),
      linear-gradient(135deg, transparent 42%, color-mix(in oklch, var(--leg-border) 20%, var(--background)) 100%);
    clip-path: polygon(52% 0, 100% 0, 100% 100%, 36% 100%);
    pointer-events: none;
  }
  .sb-leg-halftone {
    position: absolute;
    inset: 0;
    color: var(--leg-ice);
    opacity: 0.25;
    background-image: radial-gradient(circle, currentColor 1.25px, transparent 1.35px);
    background-size: 6px 6px;
    clip-path: polygon(52% 0, 100% 0, 100% 100%, 36% 100%);
    mask-image: linear-gradient(210deg, black 18%, transparent 82%);
    pointer-events: none;
  }
  .sb-leg-bleed {
    position: absolute;
    right: -8px;
    top: 16px;
    font-family: var(--font-display, 'Fraunces', Georgia, serif);
    font-variation-settings:
      'opsz' 144,
      'wght' 900,
      'SOFT' 0,
      'WONK' 0;
    font-size: clamp(4rem, 13cqi, 6.8rem);
    line-height: 0.82;
    letter-spacing: -0.05em;
    color: transparent;
    -webkit-text-stroke: 1.2px color-mix(in oklch, var(--leg-ice) 42%, transparent);
    opacity: 0.55;
    pointer-events: none;
    user-select: none;
    z-index: 1;
  }
  .sb-leg-inner {
    position: relative;
    z-index: 2;
    padding: 16px 20px 14px;
  }
  .sb-leg-hdr {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 6px;
  }
  .sb-leg-kicker {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    font-size: 9px;
    font-weight: 700;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: var(--leg-fg);
  }
  .sb-leg-kicker::before {
    content: '';
    width: 16px;
    height: 2px;
    background: var(--leg-border);
  }
  .sb-leg-pill {
    font-size: 8.5px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    padding: 3px 8px;
    border-radius: 4px;
    border: 1px solid color-mix(in oklch, var(--leg-border) 50%, var(--border));
    background: color-mix(in oklch, var(--leg-border) 15%, var(--background));
    color: var(--leg-fg);
  }
  .sb-leg-title {
    margin: 0 0 3px;
    font-family: var(--font-display, 'Fraunces', Georgia, serif);
    font-variation-settings:
      'opsz' 144,
      'wght' 850,
      'SOFT' 0,
      'WONK' 0;
    font-size: clamp(2rem, 5.2cqi, 3.1rem);
    line-height: 0.94;
    letter-spacing: -0.04em;
  }
  .sb-leg-sub {
    margin: 0 0 11px;
    font-size: 9.5px;
    font-weight: 700;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: var(--muted-foreground);
  }
  .sb-leg-wrap {
    font-size: 12px;
    line-height: 1.56;
    color: var(--foreground);
    text-wrap: pretty;
  }
  .sb-leg-wrap::after {
    content: '';
    display: table;
    clear: both;
  }
  .sb-leg-art {
    float: right;
    width: 230px;
    height: 230px;
    object-fit: contain;
    margin: -46px -14px -4px 8px;
    shape-margin: 12px;
    filter: drop-shadow(0 0 1.5px rgba(186, 230, 253, 0.72)) drop-shadow(0 16px 24px rgba(0, 0, 0, 0.78));
  }
  .sb-leg-story {
    margin: 0 0 8px;
  }
  .sb-leg-story::first-letter {
    font-family: var(--font-display, 'Fraunces', Georgia, serif);
    font-variation-settings:
      'opsz' 72,
      'wght' 850,
      'SOFT' 0,
      'WONK' 0;
    font-size: 32px;
    line-height: 0.78;
    float: left;
    padding: 3px 4px 0 0;
    color: var(--leg-ice);
  }
  .sb-tele-ledger {
    position: relative;
    z-index: 2;
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    background: var(--border);
    gap: 1px;
    border-top: 1px solid var(--border);
  }
  .sb-tele-cell {
    background: var(--card);
    padding: 10px 14px;
  }
  .sb-tele-big {
    font-family: var(--font-display, 'Fraunces', Georgia, serif);
    font-variation-settings:
      'opsz' 48,
      'wght' 800,
      'SOFT' 0,
      'WONK' 0;
    font-size: 18px;
    line-height: 1.1;
    color: var(--foreground);
    letter-spacing: -0.02em;
  }
  .sb-tele-k {
    margin-top: 3px;
    font-size: 8.5px;
    font-weight: 700;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: var(--muted-foreground);
  }

  /* C. MILESTONE */
  .sb-ms-plate {
    background: var(--card);
    color: var(--foreground);
    border: 1px solid var(--border);
    border-radius: 10px;
    overflow: hidden;
  }
  .sb-ms-plate.is-checked {
    border-color: color-mix(in oklch, #10b981 50%, var(--border));
  }
  .sb-ms-hdr {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    padding: 9px 14px;
    border-bottom: 1px solid var(--border);
    background: var(--background);
  }
  .sb-ms-rule {
    width: 12px;
    height: 2px;
    background: var(--primary);
  }
  .sb-ms-body {
    padding: 14px 16px;
    font-size: 12px;
    line-height: 1.56;
  }
  .sb-ms-body::after {
    content: '';
    display: table;
    clear: both;
  }
  .sb-ms-art {
    float: right;
    width: 144px;
    height: 144px;
    object-fit: contain;
    margin: -6px -4px 4px 10px;
    shape-margin: 10px;
    filter: drop-shadow(0 10px 16px rgba(0, 0, 0, 0.42));
  }
  .sb-ms-title {
    margin: 0 0 8px;
    font-family: var(--font-display, 'Fraunces', Georgia, serif);
    font-variation-settings:
      'opsz' 48,
      'wght' 750,
      'SOFT' 0,
      'WONK' 0;
    font-size: 20px;
    line-height: 1.1;
    letter-spacing: -0.02em;
  }
  .sb-ms-foot {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    padding: 8px 14px;
    border-top: 1px solid var(--border);
    background: var(--background);
  }
  .sb-ms-reward {
    font-size: 10px;
    font-weight: 700;
    color: #059669;
  }
  :global(html[data-theme='dark']) .sb-ms-reward {
    color: #6ee7b7;
  }
  .sb-jump-btn {
    border: 1px solid var(--border);
    background: var(--card);
    color: var(--milestone-fg, var(--foreground));
    font-size: 10px;
    font-weight: 700;
    padding: 4px 9px;
    border-radius: 4px;
    cursor: pointer;
  }

  @container (max-width: 540px) {
    .sb-ch-grid {
      grid-template-columns: 1fr;
    }
    .sb-ch-num-col {
      display: none;
    }
    .sb-tele-ledger {
      grid-template-columns: repeat(2, 1fr);
    }
    .sb-leg-art,
    .sb-art-right {
      width: 150px;
      height: 150px;
      margin: 0 0 6px 8px;
    }
  }
</style>
