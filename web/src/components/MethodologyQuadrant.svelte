<script lang="ts">
  import { Button } from '$lib/components/ui/button';
  import { axis, games, labels, measures } from '$lib/methodology-comparison';
  let metric = $state(0);
  let selected = $state(1);
  let plotWidth = $state(500);
  const height = 392;
  const x = $derived(axis('route', metric));
  const y = $derived(axis('boss', metric));
  const dots = $derived(labels(x.positions, y.positions, plotWidth, height));
  const selectedGame = $derived(games[selected]);
  const format = (n: number) => n.toFixed(2);
  const summary = (i: number) => {
    const game = games[i];
    if (!game) {
      return '';
    }
    return (
      game.name + ' · Routes ' + format(game.route[metric] ?? 0) + ' · Milestones ' + format(game.boss[metric] ?? 0)
    );
  };
</script>

<div class="rounded-[8px] border border-solid border-border bg-card shadow-none min-w-0 overflow-hidden">
  <div class="border-b border-border bg-[var(--surface-elevated)] px-4 py-2.5 sm:px-5">
    <h3>Where do you face larger, better equipped teams?</h3>
  </div>
  <div class="p-3 sm:p-5">
    <p class="text-sm text-muted-foreground">
      Moving right means more pressure on routes. Moving up means more at milestones. The dashed lines mark the middle
      of the comparison games on each axis. Pick a number or a name to inspect a game.
    </p>
    <div class="options">
      {#each measures as label, i (label)}
        <button type="button" class="metric-btn" aria-pressed={metric === i} onclick={() => (metric = i)}>
          {label}
        </button>
      {/each}
    </div>
    <div class="chart">
      <div class="min-w-0">
        <div class="axis flex items-center gap-1">
          <span aria-hidden="true" class="icon-[lucide--arrow-up] size-3.5 shrink-0 text-muted-foreground"></span>
          <span>Milestones</span>
        </div>
        <div class="plot" bind:clientWidth={plotWidth} style:height={height + 'px'}>
          <div class="shade" style:width={x.split + '%'} style:height={100 - y.split + '%'}></div>
          <div class="shade opposite" style:width={100 - x.split + '%'} style:height={y.split + '%'}></div>
          <div class="cross vertical" style:left={x.split + '%'}></div>
          <div class="cross horizontal" style:bottom={y.split + '%'}></div>
          {#each x.ticks as tick, i (`${i}-${tick}`)}
            <span class="tick bottom" style:left={6 + 22 * i + '%'}>{format(tick)}</span>
            <span class="tick left" style:bottom={6 + 22 * i + '%'}>{format(y.ticks[i]!)}</span>
          {/each}
          <svg width="100%" {height} aria-hidden="true">
            {#each dots as point, i (games[i]!.name)}
              <line
                x1={x.positions[i] + '%'}
                y1={100 - y.positions[i]! + '%'}
                x2={point.x}
                y2={point.y}
                stroke="currentColor"
              />
              <circle cx={x.positions[i] + '%'} cy={100 - y.positions[i]! + '%'} r="3" fill="currentColor" />
            {/each}
          </svg>
          {#each dots as point, i (games[i]!.name)}
            <Button
              variant="ghost"
              size="auto"
              type="button"
              class={['point p-0', games[i]!.ours && 'ours', games[i]!.baseline && 'baseline']}
              aria-pressed={selected === i}
              aria-label={summary(i)}
              title={summary(i)}
              style="left: {point.x}px; top: {point.y}px;"
              onclick={() => (selected = i)}
            >
              {i + 1}
            </Button>
          {/each}
        </div>
        <div class="axis flex items-center justify-end gap-1">
          <span>Routes</span>
          <span aria-hidden="true" class="icon-[lucide--arrow-right] size-3.5 shrink-0 text-muted-foreground"></span>
        </div>
        <div class="text-xs text-muted-foreground text-center tabular-nums mt-2">
          Reference medians · Routes {format(x.median)} · Milestones {format(y.median)}
        </div>
      </div>
      <div class="key">
        {#each games as game, i (game.name)}
          <Button
            variant="ghost"
            size="auto"
            type="button"
            class="key-btn h-auto justify-start rounded-[6px] px-1.5 py-1.5 font-normal text-foreground"
            aria-pressed={selected === i}
            onclick={() => (selected = i)}
          >
            <b class={[game.ours && 'ours', game.baseline && 'baseline']}>{i + 1}</b><span>{game.name}</span>
          </Button>
        {/each}
      </div>
    </div>
    <div class="readout" aria-live="polite">
      <div class="grid">
        {#each games as game, i (game.name)}
          <b class={['row-start-1 col-start-1', selected !== i && 'invisible']}>{game.name}</b>
        {/each}
      </div>
      {#each ['Routes', 'Milestones'] as label, i (label)}
        {@const score = (i === 0 ? selectedGame?.route : selectedGame?.boss)?.[metric] ?? 0}
        {@const median = i === 0 ? x.median : y.median}
        <div class="grid">
          {#each ['Below', 'At or above'] as relation, j (relation)}
            <span class={['row-start-1 col-start-1', score >= median !== (j === 1) && 'invisible']}>
              <span class="block">{label}</span> <b class="block text-xl">{format(score)}</b>
              <span class="text-muted-foreground">{relation} median</span>
            </span>
          {/each}
        </div>
      {/each}
    </div>
    <p class="pt-3 text-sm">
      <b>Reading the two editions.</b> Base has larger teams on routes and in major battles. On Vol. II Challenge, more of
      the Pokémon in major battles carry items or know moves that let them attack and switch out in one turn. The extra team
      members in Base still contribute more points to the score.
    </p>
    <footer class="mt-3 grid gap-2 border-t border-border pt-3">
      <p>
        <strong>How we calculate the score.</strong> Each Pokémon earns one point. It earns another point for each of three
        things it has, a held item, a move that takes priority or a move that switches the user out. We average the points
        per battle using the rounded values below. Protect counts as a priority move, and a Berry counts as much as a Life
        Orb.
      </p>
      <p>
        A higher score does not tell you how likely you are to lose. Levels, move strength, trainer decisions, healing
        and the Pokémon available to you all affect the outcome.
      </p>
      <p>
        Each external mode with both samples counts once toward the medians. We exclude Vol. II, Boundless Black 2 and
        Emerald Kaizo, which has only route data. Axes adjust to the selected measure and may start above zero.
      </p>
    </footer>
  </div>
</div>

<style>
  .chart {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(245px, 33%);
    gap: 24px;
    align-items: center;
  }
  .axis {
    font-size: var(--method-label);
    font-weight: 700;
    margin-left: 40px;
  }
  .plot {
    margin: 7px 5px 26px 40px;
    position: relative;
    border: 1px solid var(--border);
    border-radius: 6px;
    background: var(--background);
  }
  .shade,
  .cross,
  svg,
  .tick,
  .plot :global(.point) {
    position: absolute;
  }
  .shade {
    top: 0;
    left: 0;
    background: color-mix(in oklch, var(--warning-fg) 9%, transparent);
  }
  .opposite {
    inset: auto 0 0 auto;
    background: color-mix(in oklch, var(--teal-fg) 9%, transparent);
  }
  .cross {
    opacity: 0.65;
  }
  .vertical {
    height: 100%;
    border-left: 1px dashed currentColor;
  }
  .horizontal {
    width: 100%;
    border-top: 1px dashed currentColor;
  }
  .tick {
    font-size: 0.75rem;
    font-variant-numeric: tabular-nums;
    color: var(--muted-foreground);
  }
  .bottom {
    top: calc(100% + 4px);
    transform: translateX(-50%);
  }
  .left {
    right: calc(100% + 6px);
    transform: translateY(50%);
  }
  .plot :global(.point),
  .key b {
    display: grid;
    place-items: center;
    border-radius: 50%;
    font-size: 12px;
    font-weight: 800;
    width: 24px;
    height: 24px;
    background: var(--info-fg);
    color: var(--card);
  }
  .plot :global(.point) {
    transform: translate(-50%, -50%);
  }
  .plot :global(.baseline),
  .key b.baseline {
    background: var(--teal-fg);
    color: var(--card);
  }
  .plot :global(.ours),
  .key b.ours {
    background: var(--primary);
    color: var(--primary-foreground);
  }
  .plot :global(.point[aria-pressed='true']) {
    box-shadow:
      0 0 0 2px var(--card),
      0 0 0 4px var(--foreground);
    z-index: 1;
  }
  .key {
    display: grid;
    gap: 2px;
  }
  .key :global(.key-btn) {
    display: grid;
    grid-template-columns: 24px 1fr;
    text-align: left;
    align-items: center;
    gap: 10px;
    font-size: var(--method-label);
  }
  .options {
    display: inline-flex;
    gap: 2px;
    flex-wrap: wrap;
    margin: 14px 0;
    padding: 2px;
    border-radius: 6px;
    border: 1px solid var(--border);
    background: var(--background);
  }
  .metric-btn {
    appearance: none;
    border: 1px solid transparent;
    border-radius: 4px;
    padding: 5px 10px;
    background: transparent;
    color: var(--muted-foreground);
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 0.71875rem;
    font-weight: 700;
    cursor: pointer;
    transition:
      background-color 120ms ease,
      color 120ms ease,
      border-color 120ms ease;
  }
  .metric-btn:hover {
    color: var(--foreground);
  }
  .metric-btn[aria-pressed='true'] {
    background: var(--surface-elevated);
    color: var(--foreground);
    border-color: color-mix(in oklch, var(--primary) 52%, var(--border));
  }
  .key :global(.key-btn[aria-pressed='true']),
  .key :global(.key-btn:hover),
  .readout {
    background: var(--surface-elevated);
  }
  .readout {
    display: grid;
    grid-template-columns: 1.25fr 1fr 1fr;
    align-items: center;
    gap: 12px;
    margin-top: 16px;
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 12px;
    font-size: var(--method-control);
    font-variant-numeric: tabular-nums;
  }
  .readout > div + div {
    font-size: var(--method-label);
    border-left: 1px solid var(--border);
    padding-left: 12px;
  }
  @media (max-width: 640px) {
    .readout {
      grid-template-columns: 1fr 1fr;
      gap: 8px;
      align-items: start;
    }
    .readout > div:first-child {
      grid-column: 1/-1;
    }
    .readout > div:nth-child(2) {
      border: 0;
      padding: 0;
    }
  }
  @media (max-width: 800px) {
    .chart {
      grid-template-columns: minmax(0, 1fr);
      gap: 12px;
    }
    .key {
      grid-template-columns: repeat(auto-fit, minmax(min(100%, 155px), 1fr));
    }
  }
</style>
