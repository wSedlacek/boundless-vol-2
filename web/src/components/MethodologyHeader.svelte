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

<header>
  <div class="intro">
    <div class="kicker">
      <span class="icon-[lucide--book-open] size-4" aria-hidden="true"></span>Boundless Black 2 Redux
    </div>
    <h1>Redux Methodology</h1>
    <p>
      How we design opponents, place encounters and test whether you can beat a boss with the Pokémon available along
      the way.
    </p>
    <div class="facts">
      <a href="/methodology#methodology-research"><b>21</b> ROM hacks studied</a>
      <a href="/methodology#methodology-balance"><b>62</b> milestones</a>
      <a href="/methodology#methodology-laws"><b>24</b> design laws</a>
    </div>
  </div>
  <div class="diagram">
    <svg
      viewBox="0 0 264 220"
      role="img"
      aria-label="Beedrill base stats from Black 2 to Redux. {stats
        .map((stat, i) => stat + ' ' + sample.before.stats[i] + ' to ' + sample.after.stats[i])
        .join(', ')}"
    >
      {#each [25, 50, 75, 100] as level (level)}
        <polygon points={polygon(stats.map(() => level))} fill="none" stroke="#ffffff33" />
      {/each}
      {#each stats as stat, i (stat)}
        {@const end = vertex(i, 79)}
        {@const label = vertex(i, 98)}
        <line x1="132" y1="110" x2={end.x} y2={end.y} stroke="#ffffff29" />
        <text x={label.x} y={label.y + 4} text-anchor="middle" fill="#cfdbec" font-size="12" font-weight="600">
          {stat}
        </text>
      {/each}
      <polygon
        points={polygon(sample.before.stats)}
        fill="#38bdf822"
        stroke="#7dd3fc"
        stroke-width="2"
        stroke-dasharray="4 3"
      />
      <polygon points={polygon(sample.after.stats)} fill="#fbbf2428" stroke="#fbbf24" stroke-width="2" />
      {#each sample.after.stats as value, i (stats[i])}
        {@const point = vertex(i, value * 0.79)}
        <circle cx={point.x} cy={point.y} r="3.5" fill="#fcd34d" stroke="#17243a" />
      {/each}
    </svg>
    <div class="legend">
      <div class="sprite"><Asset kind="pokemon" name={sample.name} size={56} link={false} /></div>
      <span>Base stats</span>
      <div><i></i>Black 2</div>
      <div><i></i>Redux</div>
    </div>
  </div>
</header>

<style>
  header {
    position: relative;
    isolation: isolate;
    display: flex;
    align-items: center;
    justify-content: space-between;
    overflow: hidden;
    border-radius: 18px;
    background: radial-gradient(ellipse at 87% 28%, #23456899, transparent 55%), #101c30;
    color: #f8fafc;
    border: 1px solid #ffffff18;
  }
  header::before {
    content: '';
    position: absolute;
    inset: 0;
    z-index: -1;
    background-image: radial-gradient(#b0d9ff38 1px, transparent 1px);
    background-size: 16px 16px;
    mask-image: linear-gradient(90deg, transparent 25%, black);
  }
  .intro {
    padding: clamp(22px, 3vw, 40px);
    max-width: 680px;
  }
  .kicker {
    display: flex;
    align-items: center;
    gap: 9px;
    color: #fcd34d;
    text-transform: uppercase;
    letter-spacing: 0.13em;
    font-size: 0.71rem;
    font-weight: 750;
  }
  h1 {
    margin: 10px 0 8px;
    font-size: clamp(1.75rem, 3.5vw, 2.625rem);
    letter-spacing: -0.045em;
    line-height: 1.1;
    font-weight: 850;
    color: white;
  }
  p {
    color: #d6e1f1;
    line-height: 1.55;
    max-width: 57ch;
    font-size: 1rem;
  }
  .facts {
    display: flex;
    flex-wrap: wrap;
    gap: 6px 22px;
    margin-top: 20px;
  }
  .facts a {
    display: flex;
    align-items: baseline;
    gap: 6px;
    color: #d6e1f1 !important;
    text-decoration: none !important;
    font-weight: 500;
    font-size: 0.8125rem;
  }
  .facts b {
    color: white;
    font-size: 1.125rem;
    font-variant-numeric: tabular-nums;
  }
  .facts a:hover,
  .facts a:hover b {
    color: #fcd34d !important;
  }
  .diagram {
    display: flex;
    align-items: center;
    padding-right: 5%;
    gap: 6px;
  }
  svg {
    width: clamp(210px, 20vw, 270px);
  }
  .legend {
    font-size: 0.8125rem;
    white-space: nowrap;
    display: grid;
    gap: 4px;
  }
  .legend > span {
    color: #c2d0e1;
    margin-bottom: 6px;
  }
  .sprite {
    font-size: 1rem;
    font-weight: 750;
  }
  .sprite :global(span:first-child) {
    flex-direction: column;
    align-items: start;
  }
  i {
    display: inline-block;
    width: 18px;
    vertical-align: middle;
    margin-right: 8px;
    border-top: 2px dashed #7dd3fc;
  }
  .legend > div:last-child i {
    border-top: 2px solid #fbbf24;
  }
  @media (max-width: 850px) {
    .diagram {
      display: none;
    }
    .intro {
      max-width: none;
    }
    .facts {
      gap: 4px 16px;
    }
    .intro p {
      font-size: 0.9375rem;
    }
  }
  @media (max-width: 460px) {
    .facts {
      display: grid;
      grid-template-columns: 1.3fr 1fr 1fr;
      gap: 8px;
    }
    .facts a {
      display: grid;
      line-height: 1.25;
      font-size: 0.75rem;
      align-content: start;
    }
    .intro {
      padding: 18px;
    }
    .kicker {
      font-size: 0.625rem;
    }
  }
</style>
