<script lang="ts">
  import data from '../../../research/snapshots/methodology_snapshot.json';
  import { required } from '../lib/required';
  import Asset from './MethodologyAsset.svelte';

  const sample = required(data.examples.find((example) => example.name === 'Beedrill'));
  const stats = ['HP', 'Atk', 'Def', 'SpA', 'SpD', 'Spe'];
  function vertex(index: number, radius: number) {
    const angle = (index * Math.PI) / 3;
    return { x: 132 + radius * Math.sin(angle), y: 110 - radius * Math.cos(angle) };
  }
  function polygon(values: number[]) {
    return values
      .map((value, i) => {
        const { x, y } = vertex(i, value * 0.79);
        return x + ',' + y;
      })
      .join(' ');
  }
</script>

<header class="meth-cover">
  <div class="meth-cover-inner">
    <div class="meth-cover-main">
      <div class="meth-cover-kicker">
        <span class="meth-cover-kicker-rule" aria-hidden="true"></span>
        <span>Boundless Black 2 Vol. II</span>
      </div>
      <h1>Vol. II Methodology</h1>
      <p class="meth-cover-sub">
        Gen 5’s full sandbox rebuilt for harder, fairer milestones: codified into 23 executable laws, stress-tested with
        30,000 simulated runs, and paired with a Strategy Guide compiled straight from the ROM.
      </p>
      <div class="meth-cover-facts">
        <a class="meth-cstat" href="/methodology#methodology-teams"><b>62</b><span>milestones</span></a>
        <a class="meth-cstat" href="/methodology#methodology-laws"><b>23</b><span>codified laws</span></a>
        <a class="meth-cstat" href="/methodology#methodology-compare"><b>21</b><span>ROM hacks studied</span></a>
        <a class="meth-cstat" href="/methodology#methodology-odds"><b>30,000</b><span>runs simulated</span></a>
      </div>
    </div>

    <div class="diagram">
      <svg
        viewBox="0 0 264 220"
        role="img"
        aria-label="Beedrill base stats from Black 2 to Vol. II. {stats
          .map((stat, i) => stat + ' ' + sample.before.stats[i] + ' to ' + sample.after.stats[i])
          .join(', ')}"
      >
        {#each [25, 50, 75, 100] as level (level)}
          <polygon
            points={polygon(stats.map(() => level))}
            fill="none"
            stroke="color-mix(in oklch, var(--foreground) 18%, transparent)"
          />
        {/each}
        {#each stats as stat, i (stat)}
          {@const end = vertex(i, 79)}
          {@const label = vertex(i, 98)}
          <line
            x1="132"
            y1="110"
            x2={end.x}
            y2={end.y}
            stroke="color-mix(in oklch, var(--foreground) 14%, transparent)"
          />
          <text
            x={label.x}
            y={label.y + 4}
            text-anchor="middle"
            fill="var(--muted-foreground)"
            font-size="11.5"
            font-weight="600"
            font-family="var(--font-mono)"
          >
            {stat}
          </text>
        {/each}
        <polygon
          points={polygon(sample.before.stats)}
          fill="#38bdf822"
          stroke="var(--info-fg)"
          stroke-width="2"
          stroke-dasharray="4 3"
        />
        <polygon points={polygon(sample.after.stats)} fill="#fbbf2428" stroke="var(--primary)" stroke-width="2" />
        {#each sample.after.stats as value, i (stats[i])}
          {@const point = vertex(i, value * 0.79)}
          <circle
            cx={point.x}
            cy={point.y}
            r="3.5"
            fill="var(--primary)"
            stroke="var(--background)"
            stroke-width="1.5"
          />
        {/each}
      </svg>
      <div class="legend">
        <div class="sprite"><Asset kind="pokemon" name={sample.name} size={56} link={false} /></div>
        <span class="legend-sub">Base stats</span>
        <div><i class="is-base"></i>Black 2</div>
        <div><i class="is-redux"></i>Vol. II</div>
      </div>
    </div>
  </div>
</header>

<style>
  .meth-cover {
    position: relative;
    overflow: hidden;
    isolation: isolate;
    width: 100%;
    background: var(--background);
    padding: 28px 24px;
    border-bottom: 1px solid var(--border);
    color: var(--foreground);
  }
  .meth-cover::before {
    content: '';
    position: absolute;
    inset: -12%;
    z-index: 0;
    pointer-events: none;
    opacity: 0.18;
    will-change: transform, opacity;
    background-image:
      radial-gradient(circle at 1px 1px, color-mix(in oklch, var(--foreground) 45%, transparent) 1px, transparent 0),
      radial-gradient(
        ellipse 52% 68% at 20% 28%,
        color-mix(in oklch, var(--primary) 90%, transparent) 0%,
        transparent 68%
      ),
      radial-gradient(
        ellipse 48% 64% at 82% 72%,
        color-mix(in oklch, var(--accent, #38bdf8) 76%, transparent) 0%,
        transparent 70%
      );
    background-size:
      28px 28px,
      100% 100%,
      100% 100%;
    background-repeat: repeat, no-repeat, no-repeat;
  }
  .meth-cover::after {
    content: '';
    position: absolute;
    inset: -15% -50%;
    z-index: 1;
    pointer-events: none;
    opacity: 0.08;
    will-change: transform, opacity;
    background: linear-gradient(
      112deg,
      transparent 38%,
      color-mix(in oklch, var(--primary) 55%, var(--foreground)) 47%,
      color-mix(in oklch, var(--foreground) 72%, transparent) 50%,
      color-mix(in oklch, var(--primary) 38%, transparent) 53%,
      transparent 62%
    );
  }
  @media (prefers-reduced-motion: no-preference) {
    .meth-cover::before {
      animation: cover-drift 22s ease-in-out alternate infinite;
    }
    .meth-cover::after {
      animation: cover-sweep 18s linear infinite;
    }
  }
  .meth-cover-inner {
    position: relative;
    z-index: 2;
    max-width: 1232px;
    width: 100%;
    margin: 0 auto;
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    gap: 24px 40px;
    align-items: center;
  }
  .meth-cover-main {
    min-width: 0;
    display: flex;
    flex-direction: column;
    align-items: flex-start;
  }
  .meth-cover-kicker {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 12px;
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.14em;
    line-height: 1;
    text-transform: uppercase;
    color: var(--muted-foreground);
  }
  .meth-cover-kicker-rule {
    display: inline-block;
    width: 14px;
    height: 2px;
    background: var(--primary);
    flex-shrink: 0;
  }
  h1 {
    margin: 0 0 10px;
    font-family: var(--font-display, 'Fraunces Variable', Georgia, serif);
    font-variation-settings:
      'opsz' 144,
      'wght' 820,
      'SOFT' 0,
      'WONK' 0;
    font-size: clamp(28px, 3.6vw, 44px);
    font-weight: 820;
    line-height: 1.02;
    letter-spacing: -0.032em;
    color: var(--foreground);
    text-wrap: balance;
  }
  .meth-cover-sub {
    margin: 0 0 20px;
    max-width: 58ch;
    font-family: var(--font-sans);
    font-size: clamp(13.5px, 1.35vw, 14.5px);
    line-height: 1.54;
    color: var(--muted-foreground);
    text-wrap: pretty;
  }
  .meth-cover-facts {
    display: flex;
    flex-wrap: wrap;
    align-items: stretch;
    gap: 14px 0;
    padding-top: 14px;
    border-top: 1px solid color-mix(in oklch, var(--border) 80%, transparent);
    width: 100%;
    max-width: 660px;
  }
  .meth-cstat {
    background: transparent;
    padding: 0 22px 0 0;
    margin-right: 22px;
    border-right: 1px solid color-mix(in oklch, var(--border) 70%, transparent);
    display: flex;
    flex-direction: column;
    justify-content: center;
    min-width: 0;
    text-decoration: none !important;
    transition: color 140ms ease;
  }
  .meth-cstat:last-child {
    border-right: 0;
    padding-right: 0;
    margin-right: 0;
  }
  .meth-cstat b {
    display: block;
    font-family: var(--font-display, 'Fraunces Variable', Georgia, serif);
    font-variation-settings:
      'opsz' 48,
      'wght' 760,
      'SOFT' 0,
      'WONK' 0;
    font-size: 18px;
    font-weight: 760;
    line-height: 1.15;
    letter-spacing: -0.022em;
    color: var(--foreground);
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
    transition: color 140ms ease;
  }
  .meth-cstat:hover b {
    color: var(--milestone-fg);
  }
  .meth-cstat span {
    display: block;
    margin-top: 3px;
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 9.5px;
    font-weight: 700;
    line-height: 1.3;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: var(--muted-foreground);
    white-space: nowrap;
  }
  .meth-cstat:hover span {
    color: var(--foreground);
  }
  .diagram {
    display: flex;
    align-items: center;
    gap: 8px;
    padding-right: 8px;
  }
  svg {
    width: clamp(210px, 20vw, 256px);
    height: auto;
    flex-shrink: 0;
  }
  .legend {
    font-size: 0.8125rem;
    white-space: nowrap;
    display: grid;
    gap: 4px;
    color: var(--muted-foreground);
  }
  .legend-sub {
    color: var(--muted-foreground);
    font-size: 0.75rem;
    margin-bottom: 6px;
  }
  .sprite {
    font-size: 1rem;
    font-weight: 700;
    color: var(--foreground);
  }
  .sprite :global(span:first-child) {
    flex-direction: column;
    align-items: start;
  }
  .legend i {
    display: inline-block;
    width: 18px;
    vertical-align: middle;
    margin-right: 8px;
  }
  .legend i.is-base {
    border-top: 2px dashed var(--info-fg);
  }
  .legend i.is-redux {
    border-top: 2px solid var(--primary);
  }
  @media (max-width: 900px) {
    .meth-cover-inner {
      grid-template-columns: minmax(0, 1fr);
      gap: 20px;
    }
    .diagram {
      display: none;
    }
  }
  @media (max-width: 760px) {
    .meth-cover {
      padding: 22px 16px 20px;
    }
    h1 {
      font-size: clamp(24px, 6.4vw, 32px);
    }
  }
  @media (max-width: 560px) {
    .meth-cover-facts {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 12px 16px;
    }
    .meth-cstat {
      padding: 0;
      margin: 0;
      border-right: 0;
    }
    .meth-cstat b {
      font-size: 16px;
    }
  }
</style>
