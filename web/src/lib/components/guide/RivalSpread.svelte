<script lang="ts">
  import type { RivalSpreadData, StarterChoice } from './index';
  import { cn } from '$lib/utils.js';

  interface Props {
    readonly spread: RivalSpreadData;
    readonly starter?: StarterChoice | undefined;
    readonly class?: string | undefined;
    readonly onStarterChange?: ((starter: StarterChoice) => void) | undefined;
  }

  let { spread, starter, class: className, onStarterChange }: Props = $props();

  let localStarter = $state<StarterChoice | undefined>(undefined);
  const activeStarter = $derived<StarterChoice>(starter ?? localStarter ?? spread.defaultStarter ?? 'tepig');
  const branch = $derived(spread.branches[activeStarter]);
  const bleedText = $derived((spread.rivalBleed ?? spread.rivalName.split(/\s+/)[0] ?? 'RIVAL').toUpperCase());

  const STARTER_KEYS: ReadonlyArray<StarterChoice> = ['snivy', 'tepig', 'oshawott'];

  function pickStarter(next: StarterChoice): void {
    localStarter = next;
    onStarterChange?.(next);
  }
</script>

<article
  id={spread.id}
  data-slot="rival-spread"
  style:--rv-starter={branch.starterColor}
  style:--rv-counter={branch.counterColor}
  class={cn('rv-plate', className)}
>
  <!-- Authoritative Obsidian Masthead with 3px Crimson Left Indicator -->
  <header class="rv-hdr">
    <div class="rv-kicker rv-mono">
      <strong>{spread.showdownCode}</strong>
      <span>· {spread.locationLabel}</span>
    </div>

    <div class="rv-st-seg" role="group" aria-label="Your starter branch">
      {#each STARTER_KEYS as key (key)}
        <button type="button" data-st={key} aria-pressed={activeStarter === key} onclick={() => pickStarter(key)}>
          {key.toUpperCase()}
        </button>
      {/each}
    </div>
  </header>

  <!-- HIGH-VOLTAGE DIAGONAL CONFRONTATION ARENA -->
  <section class="rv-arena" aria-label={`${branch.starterName} versus ${spread.rivalName}`}>
    <div class="rv-left-bg" aria-hidden="true"></div>
    <div class="rv-right-slash" aria-hidden="true"></div>
    <div class="rv-speedlines" aria-hidden="true"></div>
    <div class="rv-seam" aria-hidden="true"></div>
    <div class="rv-bleed" aria-hidden="true">{bleedText}</div>
    <div class="rv-vs-mark" aria-hidden="true">VS</div>

    <!-- YOUR CORNER (Left) -->
    <div class="rv-corner-you">
      <div>
        <span class="rv-corner-tag rv-mono">YOUR PICK · {branch.starterType.toUpperCase()}</span>
        <h2 class="rv-you-title">{branch.starterName}</h2>
        <p class="rv-you-copy">{spread.narrative}</p>
      </div>
      <div class="rv-you-mon-row">
        <img
          class="rv-mon-cut"
          src={branch.starterArtUrl}
          alt={branch.starterName}
          width="96"
          height="96"
          loading="lazy"
          decoding="async"
        />
        <div class="rv-match-pill rv-mono">
          COUNTER: <strong>{branch.counterLabel}</strong>
        </div>
      </div>
    </div>

    <!-- RIVAL CORNER (Right): Full-Height Rival + Counter Starter Foreground -->
    <div class="rv-corner-rival">
      <div class="rv-rival-head">
        <span class="rv-rival-kicker rv-mono">
          RIVAL CORNER · {spread.teamSizeLabel ?? '1 POKÉMON'}
        </span>
        <h2 class="rv-rival-title">{spread.rivalName}</h2>
        <div class="rv-rival-sub rv-mono">{branch.opponentSubtitle}</div>
      </div>
      <div class="rv-duo">
        <img
          class="rv-counter-art"
          src={branch.opponentArtUrl}
          alt={`${spread.rivalName}'s ${branch.opponentName}`}
          width="106"
          height="106"
          loading="lazy"
          decoding="async"
        />
        <img
          class="rv-trainer-art"
          src={spread.rivalArtUrl}
          alt={spread.rivalName}
          width="168"
          height="235"
          loading="lazy"
          decoding="async"
        />
      </div>
    </div>
  </section>

  <!-- Bottom 3-Column Swiss Hairline Duel Ledger (0.0px shift across starters!) -->
  <footer class="rv-duel-ledger">
    <div class="rv-dl-cell">
      <div class="rv-dl-k rv-mono">OPPONENT LEAD</div>
      <div class="rv-dl-v">{branch.leadTitle}</div>
      <div class="rv-dl-sub rv-mono">{branch.leadSub}</div>
    </div>
    <div class="rv-dl-cell">
      <div class="rv-dl-k rv-mono">MOVESET</div>
      <div class="rv-dl-v">{branch.movesetTitle}</div>
      <div class="rv-dl-sub">{branch.movesetSub}</div>
    </div>
    <div class="rv-dl-cell">
      <div class="rv-dl-k rv-mono">WIN CONDITION</div>
      <div class="rv-dl-v">{branch.winConditionTitle}</div>
      <div class="rv-dl-sub">{branch.winConditionSub}</div>
    </div>
  </footer>
</article>

<style>
  .rv-plate {
    --rv-crimson: #be123c;
    background: var(--background);
    color: var(--foreground);
    border: 1px solid var(--border);
    border-radius: 10px;
    overflow: hidden;
    position: relative;
    container-type: inline-size;
  }
  :global(html[data-theme='dark']) .rv-plate {
    --rv-crimson: #fb7185;
  }

  .rv-mono {
    font-family: var(--font-mono, ui-monospace, monospace);
    font-variant-numeric: tabular-nums slashed-zero;
  }

  .rv-hdr {
    position: relative;
    z-index: 20;
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 8px;
    padding: 9px 14px;
    background: var(--card);
    border-bottom: 1px solid var(--border);
    box-shadow: inset 3px 0 0 var(--rv-crimson);
  }

  .rv-kicker {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 9px;
    font-weight: 700;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: var(--muted-foreground);
  }
  .rv-kicker strong {
    color: var(--rv-crimson);
  }

  .rv-st-seg {
    display: inline-flex;
    background: var(--secondary);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 2px;
    gap: 2px;
  }
  .rv-st-seg button {
    appearance: none;
    border: 0;
    background: transparent;
    color: var(--muted-foreground);
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 9.5px;
    font-weight: 700;
    line-height: 1;
    padding: 5px 8px;
    border-radius: 4px;
    cursor: pointer;
  }
  .rv-st-seg button[data-st='snivy'][aria-pressed='true'] {
    background: rgba(34, 197, 94, 0.2);
    color: #15803d;
    box-shadow: inset 0 0 0 1px rgba(34, 197, 94, 0.5);
  }
  .rv-st-seg button[data-st='tepig'][aria-pressed='true'] {
    background: rgba(249, 115, 22, 0.2);
    color: #c2410c;
    box-shadow: inset 0 0 0 1px rgba(249, 115, 22, 0.5);
  }
  .rv-st-seg button[data-st='oshawott'][aria-pressed='true'] {
    background: rgba(59, 130, 246, 0.22);
    color: #1d4ed8;
    box-shadow: inset 0 0 0 1px rgba(59, 130, 246, 0.5);
  }
  :global(html[data-theme='dark']) .rv-st-seg button[data-st='snivy'][aria-pressed='true'] {
    color: #4ade80;
  }
  :global(html[data-theme='dark']) .rv-st-seg button[data-st='tepig'][aria-pressed='true'] {
    color: #fb923c;
  }
  :global(html[data-theme='dark']) .rv-st-seg button[data-st='oshawott'][aria-pressed='true'] {
    color: #60a5fa;
  }

  .rv-arena {
    position: relative;
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1.15fr);
    min-height: 292px;
    overflow: hidden;
  }

  .rv-left-bg {
    position: absolute;
    inset: 0;
    background: linear-gradient(
      125deg,
      color-mix(in oklch, var(--rv-starter) 18%, var(--background)) 0%,
      var(--background) 56%
    );
    pointer-events: none;
  }

  .rv-right-slash {
    position: absolute;
    inset: 0;
    background: linear-gradient(
      135deg,
      color-mix(in oklch, var(--rv-crimson) 18%, var(--background)) 0%,
      color-mix(in oklch, var(--rv-counter) 16%, var(--background)) 100%
    );
    clip-path: polygon(54% 0, 100% 0, 100% 100%, 42% 100%);
    pointer-events: none;
  }

  .rv-speedlines {
    position: absolute;
    inset: 0;
    clip-path: polygon(54% 0, 100% 0, 100% 100%, 42% 100%);
    background-image: repeating-linear-gradient(
      -18deg,
      color-mix(in oklch, var(--rv-crimson) 18%, transparent) 0px,
      color-mix(in oklch, var(--rv-crimson) 18%, transparent) 1px,
      transparent 1px,
      transparent 9px
    );
    mask-image: linear-gradient(245deg, black 10%, transparent 72%);
    pointer-events: none;
  }

  .rv-seam {
    position: absolute;
    inset: 0;
    background: color-mix(in oklch, var(--rv-crimson) 75%, var(--foreground));
    clip-path: polygon(54% 0, calc(54% + 2px) 0, calc(42% + 2px) 100%, 42% 100%);
    pointer-events: none;
    z-index: 2;
  }

  .rv-bleed {
    position: absolute;
    right: 6px;
    top: 10px;
    font-family: var(--font-display, 'Fraunces', Georgia, serif);
    font-variation-settings:
      'opsz' 144,
      'wght' 900,
      'SOFT' 0,
      'WONK' 0;
    font-size: clamp(4.2rem, 12cqi, 6.2rem);
    line-height: 0.82;
    letter-spacing: -0.05em;
    color: transparent;
    -webkit-text-stroke: 1.2px color-mix(in oklch, var(--rv-crimson) 38%, transparent);
    opacity: 0.42;
    pointer-events: none;
    user-select: none;
    z-index: 1;
  }

  .rv-vs-mark {
    position: absolute;
    left: 48%;
    top: 50%;
    transform: translate(-50%, -50%);
    z-index: 6;
    font-family: var(--font-display, 'Fraunces', Georgia, serif);
    font-style: italic;
    font-variation-settings:
      'opsz' 144,
      'wght' 900,
      'SOFT' 0,
      'WONK' 1;
    font-size: 52px;
    line-height: 1;
    color: var(--foreground);
    text-shadow: 0 6px 24px rgba(0, 0, 0, 0.72);
    pointer-events: none;
    user-select: none;
  }

  .rv-corner-you {
    position: relative;
    z-index: 3;
    padding: 16px 24px 14px 18px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }

  .rv-corner-tag {
    font-size: 8.5px;
    font-weight: 700;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: var(--rv-starter);
  }

  .rv-you-title {
    margin: 4px 0 6px;
    font-family: var(--font-display, 'Fraunces', Georgia, serif);
    font-variation-settings:
      'opsz' 72,
      'wght' 800,
      'SOFT' 0,
      'WONK' 0;
    font-size: 26px;
    line-height: 0.96;
    letter-spacing: -0.03em;
  }

  .rv-you-copy {
    margin: 0;
    font-size: 11.5px;
    line-height: 1.5;
    color: var(--muted-foreground);
    max-width: 28ch;
  }

  .rv-you-mon-row {
    display: flex;
    align-items: flex-end;
    gap: 10px;
    margin-top: 10px;
  }

  .rv-mon-cut {
    width: 96px;
    height: 96px;
    object-fit: contain;
    filter: drop-shadow(0 12px 18px rgba(0, 0, 0, 0.52));
  }

  .rv-match-pill {
    font-size: 9px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    padding: 4px 8px;
    border-radius: 4px;
    background: var(--card);
    border: 1px solid var(--border);
    color: var(--foreground);
  }
  .rv-match-pill strong {
    color: var(--rv-crimson);
  }

  .rv-corner-rival {
    position: relative;
    z-index: 3;
    padding: 16px 16px 0 28px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    align-items: flex-end;
    text-align: right;
  }

  .rv-rival-head {
    position: relative;
    z-index: 4;
  }

  .rv-rival-kicker {
    font-size: 8.5px;
    font-weight: 700;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: var(--rv-crimson);
  }

  .rv-rival-title {
    margin: 4px 0 2px;
    font-family: var(--font-display, 'Fraunces', Georgia, serif);
    font-variation-settings:
      'opsz' 72,
      'wght' 850,
      'SOFT' 0,
      'WONK' 0;
    font-size: 28px;
    line-height: 0.92;
    letter-spacing: -0.03em;
  }

  .rv-rival-sub {
    font-size: 10px;
    color: var(--muted-foreground);
  }

  .rv-duo {
    position: relative;
    width: 100%;
    height: 215px;
    display: flex;
    align-items: flex-end;
    justify-content: flex-end;
  }

  .rv-trainer-art {
    height: 235px;
    width: auto;
    object-fit: contain;
    object-position: top center;
    position: relative;
    z-index: 2;
    margin-right: -4px;
    filter: drop-shadow(0 14px 22px rgba(0, 0, 0, 0.62));
  }

  .rv-counter-art {
    width: 106px;
    height: 106px;
    object-fit: contain;
    position: absolute;
    left: 20px;
    bottom: 8px;
    z-index: 4;
    filter: drop-shadow(0 12px 18px rgba(0, 0, 0, 0.62));
  }

  .rv-duel-ledger {
    position: relative;
    z-index: 5;
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    background: var(--border);
    gap: 1px;
    border-top: 1px solid var(--border);
  }

  .rv-dl-cell {
    background: var(--card);
    padding: 10px 14px;
    min-height: 68px;
  }

  .rv-dl-k {
    font-size: 8.5px;
    font-weight: 700;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: var(--muted-foreground);
    margin-bottom: 3px;
  }

  .rv-dl-v {
    font-size: 11.5px;
    font-weight: 700;
    color: var(--foreground);
    line-height: 1.35;
  }

  .rv-dl-sub {
    font-size: 10px;
    color: var(--muted-foreground);
    margin-top: 2px;
  }

  @container (max-width: 560px) {
    .rv-arena {
      grid-template-columns: 1fr;
      min-height: auto;
    }
    .rv-vs-mark {
      display: none;
    }
    .rv-duel-ledger {
      grid-template-columns: 1fr;
    }
  }
</style>
