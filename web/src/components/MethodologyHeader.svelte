<script lang="ts">
  import CoverHeader from '$lib/components/layout/CoverHeader.svelte';
  import CoverStat from '$lib/components/layout/CoverStat.svelte';
  import { story } from '$lib/campaign-story';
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

<CoverHeader
  glow={['color-mix(in oklch, var(--primary) 90%, transparent)', 'color-mix(in oklch, var(--accent) 76%, transparent)']}
  columns="minmax(0, 1fr) auto"
>
  {#snippet kicker()}Pokémon Unwritten{/snippet}
  {#snippet title()}Pokémon Unwritten Methodology{/snippet}
  {#snippet lead()}
    {story('method')}
  {/snippet}
  {#snippet facts()}
    <CoverStat href="/methodology#methodology-teams" value={String(data.unwritten.milestones)}>
      Unwritten milestones
    </CoverStat>
    <CoverStat href="/methodology#methodology-laws" value="23">design rules</CoverStat>
    <CoverStat href="/methodology#methodology-compare" value={data.sample.projects}>ROM hacks studied</CoverStat>
    <CoverStat href="/methodology#methodology-odds" value="30,000">runs simulated</CoverStat>
  {/snippet}
  {#snippet aside()}
    <div class="diagram">
      <svg
        viewBox="0 0 264 220"
        role="img"
        aria-label="Beedrill base stats from Black 2 to Unwritten. {stats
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
        <div><i class="is-unwritten"></i>Unwritten</div>
      </div>
    </div>
  {/snippet}
</CoverHeader>

<style>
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

  .legend i.is-unwritten {
    border-top: 2px solid var(--primary);
  }
  @media (max-width: 900px) {
    .diagram {
      display: none;
    }
  }
</style>
