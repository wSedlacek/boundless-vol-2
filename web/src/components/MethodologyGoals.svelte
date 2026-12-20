<script lang="ts">
  import { nonGoals, pipelineStages, projectGoals } from '$lib/methodology';
</script>

<section id="methodology-goals" class="grid scroll-mt-[calc(var(--topbar-h)+16px)] gap-5">
  <h2>What Vol. II is built to be</h2>
  <p class="max-w-3xl">
    Boundless Black 2 already puts Gens 1–9, Megas and a second region inside Generation V. Vol. II asks a different
    question: what happens when you min-max that full sandbox around curated progression, satisfying milestone fights
    and an integrated Strategy Guide, then codify every design rule so the game can prove its own fairness?
  </p>

  <div
    class="grid gap-px overflow-hidden rounded-[8px] border border-solid border-border bg-border md:grid-cols-2 lg:grid-cols-3"
  >
    {#each projectGoals as goal, i (goal.title)}
      <div
        class={[
          'flex min-w-0 flex-col gap-2 bg-card p-4 sm:p-5',
          i === projectGoals.length - 1 && 'md:col-span-2 lg:col-span-2',
        ]}
      >
        <div class="flex items-center justify-between gap-2">
          <span class="font-mono text-[10px] font-bold tracking-[0.12em] uppercase text-milestone-fg tabular-nums">
            {String(i + 1).padStart(2, '0')}
          </span>
          <span aria-hidden="true" class={[goal.icon, 'size-4 shrink-0 text-muted-foreground']}></span>
        </div>
        <h3 class="text-foreground">{goal.title}</h3>
        <p class="text-[13.5px] leading-relaxed text-muted-foreground">{goal.body}</p>
      </div>
    {/each}
  </div>

  <figure
    class="grid gap-3 rounded-[8px] border border-border border-l-[3px] border-l-[var(--milestone-border)] bg-card shadow-none"
  >
    <h3>The closed loop: codifying game design at scale</h3>
    <p class="text-[13.5px] leading-relaxed text-muted-foreground">
      Whenever a balance issue or player pain point appears, we do not just patch one Pokémon and move on. We turn the
      principle into an executable law, run it against the unchanged ROM to prove every violation across both regions,
      fix the data and lock the check into every future build.
    </p>

    <div class="hidden sm:block">
      <svg
        viewBox="0 0 880 182"
        class="h-auto w-full"
        role="img"
        aria-label="Closed loop from 21-hack empirical research to 23 Vol. II laws and 14 AI laws, compiled ROM across 29 archives, 30,000-run simulations and 50+ multi-model audits, and the 1:1 Strategy Guide with honesty gates feeding back into the laws."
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
            height="92"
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
          <text
            x={x + 12}
            y="90"
            fill="var(--muted-foreground)"
            font-size="11"
            font-weight="500"
            font-family="var(--font-mono)"
          >
            {stage.detail}
          </text>
          {#if i < pipelineStages.length - 1}
            <line
              x1={x + 154}
              y1="62"
              x2={x + 172}
              y2="62"
              stroke="var(--muted-foreground)"
              stroke-width="1.5"
              marker-end="url(#meth-arrow)"
            />
          {/if}
        {/each}

        <!-- Feedback loop from Audits & Guide back into Codified Laws -->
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
      Unlike a hand-edited wiki or one-off balance pass, the ROM binaries, the automated validators and the Strategy
      Guide are compiled from the same specs, so every new edge case tightens the entire game at once.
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
