<script lang="ts">
  import WaterStoneExample from './WaterStoneExample.svelte';
  import { MON_IMG } from '$lib/assets';
  import { getEditorialArtUrl } from '$lib/editorial-art';
  import { story } from '$lib/campaign-story';
  import { nonGoals, pipelineStages, projectGoals } from '$lib/methodology';
  const gyms = [
    { leader: 'cheren', partner: 506, tint: '#729fe2' },
    { leader: 'burgh', partner: 529, tint: '#76bb69' },
    { leader: 'elesa', partner: 587, tint: '#efb944' },
  ] as const;
</script>

<section id="methodology-goals" class="grid scroll-mt-[calc(var(--topbar-h)+16px)] gap-5">
  <h2>{story('build')}</h2>
  <p class="max-w-3xl text-[13px] leading-normal">{story('buildBody')}</p>
  <div class="gym-examples">
    {#each gyms as gym (gym.leader)}
      <div class="example" style:--tint={gym.tint}>
        <div class="scene" aria-hidden="true">
          <img class="leader" src={getEditorialArtUrl('trainers/' + gym.leader)} alt="" />
          <img class="partner" src={MON_IMG[gym.partner + '_f0']} alt="" />
        </div>
        <div class="p-4">
          <h3>{story(gym.leader)}</h3>
          <p>{story(`${gym.leader}Body`)}</p>
        </div>
      </div>
    {/each}
  </div>
  <div class="reading">
    <h3>{story('read')}</h3>
    <p>{story('readBody')}</p>
    <a href="/methodology#methodology-battle-ai">
      {story('aiLink')} <span class="icon-[lucide--arrow-down] size-3.5" aria-hidden="true"></span>
    </a>
  </div>
  <div class="principles">
    <h3>{story('goals')}</h3>
    {#each projectGoals as goal (goal.title)}
      <a href={`/methodology#methodology-${goal.section}`} style:--tint={goal.tint}>
        <img
          src={typeof goal.art === 'number' ? MON_IMG[goal.art + '_f0'] : getEditorialArtUrl(goal.art)}
          alt=""
          width="72"
          height="72"
          loading="lazy"
        />
        <div>
          <strong>{story(goal.title)}</strong>
          <p>{story(goal.body)}</p>
        </div>
        <span aria-hidden="true" class="icon-[lucide--arrow-down] size-4"></span>
      </a>
    {/each}
  </div>

  <WaterStoneExample />

  <figure
    class="grid gap-3 rounded-[8px] border border-border border-l-[3px] border-l-[var(--milestone-border)] bg-card shadow-none"
  >
    <h3>How a battle recommendation makes it into the Guide</h3>
    <p class="text-[13.5px] leading-relaxed text-muted-foreground">
      Suppose we recommend a Grass attack against a Gym Leader. We have to establish where you can catch the Pokémon,
      when it learns the attack and whether the Leader has a way to block it. If a later change moves that attack beyond
      the Gym’s level limit, we need to revisit the recommendation.
    </p>

    <div class="hidden sm:block">
      <svg
        viewBox="0 0 880 194"
        class="h-auto w-full"
        role="img"
        aria-label="Closed loop from 21-hack empirical research to 23 Unwritten laws and 14 AI laws, compiled ROM across 29 archives, 30,000-run simulations and 50+ multi-model audits, and the 1:1 Strategy Guide with honesty gates feeding back into the laws."
      >
        <defs>
          <marker id="meth-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
            <path d="M 0 1 L 9 5 L 0 9 z" fill="var(--muted-foreground)" />
          </marker>
          <marker
            id="meth-arrow-accent"
            viewBox="0 0 10 10"
            refX="8"
            refY="5"
            markerWidth="6"
            markerHeight="6"
            orient="auto"
          >
            <path d="M 0 1 L 9 5 L 0 9 z" fill="var(--primary)" />
          </marker>
        </defs>

        {#each pipelineStages as stage, i (stage.step)}
          {@const x = 10 + i * 174}
          <rect
            {x}
            y="16"
            width="154"
            height="104"
            rx="6"
            fill="var(--surface-elevated)"
            stroke={i === 1 ? 'var(--primary)' : 'var(--border)'}
            stroke-width={i === 1 ? '1.5' : '1'}
          />
          <rect
            x={x + 12}
            y="28"
            width="28"
            height="19"
            rx="3"
            fill="var(--card)"
            stroke={i === 1 ? 'var(--primary)' : 'var(--border)'}
            stroke-width="1"
          />
          <text
            x={x + 26}
            y="41"
            text-anchor="middle"
            fill="var(--milestone-fg)"
            font-size="10.5"
            font-weight="700"
            font-family="var(--font-mono)"
          >
            {stage.step}
          </text>
          <text x={x + 12} y="69" fill="var(--foreground)" font-size="13" font-weight="750">
            {stage.title}
          </text>
          <foreignObject x={x + 12} y="76" width="130" height="30">
            <div class="text-balance font-mono text-[11px] leading-[14px] font-medium text-muted-foreground">
              {stage.detail}
            </div>
          </foreignObject>
          {#if i < pipelineStages.length - 1}
            <line
              x1={x + 154}
              y1="68"
              x2={x + 172}
              y2="68"
              stroke="var(--muted-foreground)"
              stroke-width="1.5"
              marker-end="url(#meth-arrow)"
            />
          {/if}
        {/each}

        <g transform="translate(0 12)">
          <path
            d="M 609 108 L 609 144 Q 609 156 597 156 L 273 156 Q 261 156 261 144 L 261 114"
            fill="none"
            stroke="var(--primary)"
            stroke-width="1.5"
            stroke-dasharray="5 4"
            marker-end="url(#meth-arrow-accent)"
          />
          <path
            d="M 783 108 L 783 144 Q 783 156 771 156 L 597 156"
            fill="none"
            stroke="var(--primary)"
            stroke-width="1.5"
            stroke-dasharray="5 4"
          />
          <rect x="336" y="142" width="370" height="26" rx="4" fill="var(--card)" stroke="var(--border)" />
          <text x="521" y="159" text-anchor="middle" fill="var(--foreground)" font-size="11.5" font-weight="650">
            Every new finding becomes a permanent regression law
          </text>
        </g>
      </svg>
    </div>

    <ol class="m-0 grid list-none gap-px overflow-hidden rounded-[6px] border border-border bg-border p-0 sm:hidden">
      {#each pipelineStages as stage (stage.step)}
        <li class="flex items-center gap-3 bg-[var(--surface-elevated)] px-3 py-2.5 text-sm">
          <span
            class="grid size-6 shrink-0 place-items-center rounded-[4px] border border-border bg-card font-mono text-[11px] font-bold text-milestone-fg tabular-nums"
          >
            {stage.step}
          </span>
          <span class="min-w-0 flex-1">
            <strong class="block text-foreground">{stage.title}</strong>
            <small>{stage.detail}</small>
          </span>
        </li>
      {/each}
    </ol>

    <figcaption>
      We check each recommendation against the finished game. This catches cases where a move appears in the design
      notes but the Pokémon you catch still cannot learn it.
    </figcaption>
  </figure>

  <div class="grid gap-px overflow-hidden rounded-[8px] border border-solid border-border bg-border md:grid-cols-3">
    {#each nonGoals as [title, body] (title)}
      <div class="bg-card p-4 sm:p-5">
        <h3 class="pb-1.5 text-foreground">{title}</h3>
        <p class="text-[13.5px] leading-relaxed text-muted-foreground">{body}</p>
      </div>
    {/each}
  </div>
</section>

<style>
  .gym-examples {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 12px;
  }
  .example {
    overflow: hidden;
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 12px;
  }
  .scene {
    position: relative;
    overflow: hidden;
    height: 104px;
    background:
      linear-gradient(115deg, transparent 35%, #ffffff13 35% 61%, transparent 61%),
      radial-gradient(
        ellipse at bottom,
        color-mix(in srgb, var(--tint) 48%, var(--card)),
        color-mix(in srgb, var(--tint) 9%, var(--card))
      );
  }
  .scene img {
    position: absolute;
    filter: drop-shadow(0 4px 4px #0003);
  }
  .leader {
    height: 178px;
    width: auto;
    top: 5px;
    right: 44%;
  }
  .partner {
    height: 94px;
    bottom: 0;
    left: 49%;
    image-rendering: pixelated;
  }
  .example h3,
  .reading h3 {
    font-size: 14px;
    margin: 0 0 6px;
  }
  .example p,
  .reading p {
    font-size: 13px;
    line-height: 1.52;
    margin: 0;
  }
  .reading {
    padding: 2px 16px;
    border-left: 3px solid var(--milestone-fg);
  }
  .reading a {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: 13px;
    font-weight: 600;
    margin-top: 6px;
    color: var(--milestone-fg);
    text-decoration: none;
  }
  .reading a:hover {
    text-decoration: underline;
  }
  @media (max-width: 760px) {
    .gym-examples {
      grid-template-columns: 1fr;
    }
    .example {
      display: grid;
      grid-template-columns: 26% 1fr;
      align-items: stretch;
    }
    .scene {
      height: auto;
      min-height: 134px;
    }
    .leader {
      right: auto;
      left: 50%;
      transform: translateX(-50%);
      height: 148px;
      max-width: none;
    }
    .partner {
      height: 68px;
      left: 50%;
      transform: translateX(-50%);
      bottom: -4px;
    }
  }

  .principles {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 22rem), 1fr));
    gap: 10px;
    container-type: inline-size;
  }
  .principles h3 {
    grid-column: 1/-1;
    font: 750 1.125rem/1.25 var(--font-display);
    margin: 6px 0 3px;
  }
  .principles a {
    display: grid;
    grid-template-columns: clamp(52px, 8cqi, 74px) 1fr auto;
    gap: 12px;
    align-items: center;
    position: relative;
    padding: 14px;
    border-radius: 12px;
    text-decoration: none;
    color: var(--foreground);
    background:
      radial-gradient(circle at 6% 65%, color-mix(in srgb, var(--tint) 18%, transparent), transparent 34%), var(--card);
    box-shadow: inset 0 0 0 1px var(--border);
  }
  .principles a:hover,
  .principles a:focus-visible {
    box-shadow: inset 0 0 0 1px var(--tint);
  }
  .principles img {
    width: 100%;
    aspect-ratio: 1;
    height: auto;
    object-fit: contain;
    filter: drop-shadow(0 3px 3px #0002);
  }
  .principles strong {
    display: block;
    font-size: 0.875rem;
    line-height: 1.3;
    margin-bottom: 4px;
  }
  .principles p {
    color: var(--muted-foreground);
    font-size: 0.8125rem;
    line-height: 1.45;
    margin: 0;
  }
  .principles span {
    align-self: start;
    color: var(--muted-foreground);
  }
  .principles a:hover span {
    color: var(--foreground);
  }
</style>
