<script lang="ts">
  import { story } from '$lib/campaign-story';
  import DividedGrid from '$lib/components/layout/DividedGrid.svelte';
  import SegmentedControl from '$lib/components/layout/SegmentedControl.svelte';
  import { badgeArtClass } from '$lib/components/guide/badge-art';
  import { GYM_BADGES } from '$lib/assets';
  import TrainerTeamLink from '$lib/components/guide/TrainerTeamLink.svelte';
  import { cheren, guideCopy as copy, regions, unwrittenRegions } from '$lib/methodology';
  import Asset from './MethodologyAsset.svelte';
  import TrainerTeamCards from './TrainerTeamCards.svelte';
  import data from '../../../research/snapshots/methodology_snapshot.json';

  const leaders = GYM_BADGES.filter((badge) => badge.region === 'Unova');
  const seasons = ['Spring', 'Summer', 'Autumn', 'Winter'];
  const names = ['HP', 'Attack', 'Defense', 'Sp. Atk', 'Sp. Def', 'Speed'];
  let selected = $state(0);
  let season = $state(0);

  // Keep the common species in the same slots as the seasonal visitor changes.
  const seasonal = data.seasons.map((pool) => [
    ...pool.filter((mon) => data.seasons.every((other) => other.some((m) => m.name === mon.name))),
    ...pool.filter((mon) => data.seasons.some((other) => !other.some((m) => m.name === mon.name))),
  ]);

  const total = (values: number[]) => values.reduce((a, b) => a + b, 0);

  // Macro BST distribution chart geometry
  const bstBins = data.bstBins;
  const maxBinCount = Math.max(...bstBins.flatMap((b) => [b.before, b.after]));
  const bstW = 700;
  const bstH = 250;
  const bstPadL = 42;
  const bstPadR = 16;
  const bstPadT = 26;
  const bstPadB = 46;
  const bstPlotW = bstW - bstPadL - bstPadR;
  const bstPlotH = bstH - bstPadT - bstPadB;
  const bstSlotW = bstPlotW / bstBins.length;
  const bstSweetX = bstPadL + 4 * bstSlotW;
  const bstY = (count: number) => bstPadT + bstPlotH - (count / (maxBinCount + 25)) * bstPlotH;

  // Wild BST split ceiling chart geometry
  const wildSplits = data.wildSplits;
  const wildW = 720;
  const wildH = 296;
  const wildPadL = 52;
  const wildPadR = 20;
  const wildPadT = 40;
  const wildPadB = 72;
  const wildPlotW = wildW - wildPadL - wildPadR;
  const wildPlotH = wildH - wildPadT - wildPadB;
  const wildBaseY = wildPadT + wildPlotH;
  const wildSlotW = wildPlotW / wildSplits.length;
  const wildBarW = 42;
  const wildX = (i: number) => wildPadL + (i + 0.5) * wildSlotW;
  const wildY = (bst: number) => wildPadT + wildPlotH - ((bst - 280) / (620 - 280)) * wildPlotH;
  const ceilingStepPath = wildSplits
    .map((s, i) => {
      const x1 = wildPadL + i * wildSlotW;
      const x2 = wildPadL + (i + 1) * wildSlotW;
      const y = wildY(s.ceiling);
      return `${i === 0 ? 'M' : 'L'} ${x1.toFixed(1)} ${y.toFixed(1)} L ${x2.toFixed(1)} ${y.toFixed(1)}`;
    })
    .join(' ');
</script>

<section id="methodology-pokemon">
  <h2>{story('favorite')}</h2>
  <p class="max-w-3xl">{story('arbok')}</p>

  <figure class="overflow-hidden p-0!">
    <div
      class="flex flex-wrap items-center justify-between gap-2 border-b border-border bg-[var(--surface-elevated)] px-4 py-2.5 sm:px-5"
    >
      <h3>How the six base stats changed for {data.editedBaseTotal} species</h3>
      <div class="v2-stat-legend"><span>Before (Vanilla baseline)</span><span>After (Unwritten)</span></div>
    </div>
    <div class="overflow-x-auto p-4 sm:p-5">
      <svg
        viewBox="0 0 {bstW} {bstH}"
        class="h-auto w-full min-w-[520px]"
        role="img"
        aria-label="Before and after base stat total distribution across {data.editedBaseTotal} edited base species. The 440 to 479 dead band drops from 111 to 39 while the 520 to 559 viable band rises from 90 to 216, and 600 plus stays flat at 36."
      >
        {#each [0, 100, 200, 300, 400] as tick (tick)}
          <line
            x1={bstPadL}
            y1={bstY(tick)}
            x2={bstW - bstPadR}
            y2={bstY(tick)}
            stroke="var(--border)"
            stroke-dasharray={tick === 0 ? undefined : '3 3'}
          />
          <text
            x={bstPadL - 8}
            y={bstY(tick) + 4}
            text-anchor="end"
            fill="var(--muted-foreground)"
            font-size="11"
            font-family="var(--font-mono)"
          >
            {tick}
          </text>
        {/each}

        <!-- Highlight the 520-559 target sandbox band -->
        <rect
          x={bstSweetX + 4}
          y={bstPadT - 6}
          width={bstSlotW - 8}
          height={bstPlotH + 6}
          rx="6"
          fill="#f59e0b14"
          stroke="#f59e0b55"
          stroke-dasharray="3 3"
        />

        {#each bstBins as bin, i (bin.label)}
          {@const groupX = bstPadL + i * bstSlotW}
          {@const barW = Math.min(26, bstSlotW * 0.34)}
          {@const bx = groupX + bstSlotW / 2 - barW - 2}
          {@const ax = groupX + bstSlotW / 2 + 2}
          {@const by = bstY(bin.before)}
          {@const ay = bstY(bin.after)}
          <rect
            x={bx}
            y={by}
            width={barW}
            height={bstPadT + bstPlotH - by}
            rx="3"
            fill="var(--info-fg)"
            opacity="0.72"
          />
          <text
            x={bx + barW / 2}
            y={by - 5}
            text-anchor="middle"
            fill="var(--muted-foreground)"
            font-size="10"
            font-family="var(--font-mono)"
          >
            {bin.before}
          </text>
          <rect x={ax} y={ay} width={barW} height={bstPadT + bstPlotH - ay} rx="3" fill="var(--primary)" />
          <text
            x={ax + barW / 2}
            y={ay - 5}
            text-anchor="middle"
            fill="var(--foreground)"
            font-size="10.5"
            font-weight="700"
            font-family="var(--font-mono)"
          >
            {bin.after}
          </text>
          <text
            x={groupX + bstSlotW / 2}
            y={bstPadT + bstPlotH + 18}
            text-anchor="middle"
            fill="var(--foreground)"
            font-size="11"
            font-weight={bin.label === '520–559' ? '750' : '600'}
            font-family="var(--font-mono)"
          >
            {bin.label}
          </text>
        {/each}
      </svg>
    </div>
    <figcaption class="m-0! border-t border-border bg-[var(--background)]/55 px-4 py-2.5 sm:px-5">
      Add a Pokémon’s six base stats to find its total. Before the changes, 111 species in this group scored between 440
      and 479. Now 39 do. The group between 520 and 559 grew from 90 to 216, while the number at 600 or above stayed at
      36. The chart shows how much strength each species has overall. The examples below show where those points went.
    </figcaption>
  </figure>

  <div class="picker mon-picker">
    {#each data.examples as mon, i (mon.name)}
      <button type="button" class="mon-tab" aria-pressed={selected === i} onclick={() => (selected = i)}>
        <Asset kind="pokemon" name={mon.name} size={36} link={false} />
      </button>
    {/each}
  </div>
  <div class="grid" aria-live="polite">
    {#each data.examples as example, index (example.name)}
      <div
        class={['layout col-start-1 row-start-1', index !== selected && 'invisible']}
        aria-hidden={index !== selected}
      >
        <figure class="v2-plate-fig overflow-hidden p-0!">
          <div
            class="flex flex-wrap items-center justify-between gap-2 border-b border-border bg-[var(--surface-elevated)] px-4 py-2.5"
          >
            <h3>{example.name} · Base stats</h3>
            <div class="v2-stat-legend"><span>Black 2</span><span>Unwritten</span></div>
          </div>
          <div class="divide-y divide-border/60 px-4 py-1">
            {#each names as title, i (title)}
              {@const beforeVal = example.before.stats[i]!}
              {@const afterVal = example.after.stats[i]!}
              <div class="v2-stat-pair">
                <b class="v2-stat-lbl">{title}</b>
                <div class="grid gap-1">
                  <div class="line">
                    <span class="sr-only">Black 2</span>
                    <div class="rail">
                      <div class="base-stat" style:width={(100 * beforeVal) / 150 + '%'}></div>
                    </div>
                    <span class="font-mono text-[11px] text-muted-foreground">{beforeVal}</span>
                  </div>
                  <div class="line">
                    <span class="sr-only">Unwritten</span>
                    <div class="rail">
                      <div class="gold" style:width={(100 * afterVal) / 150 + '%'}></div>
                    </div>
                    <span
                      class={[
                        'font-mono text-[11px] font-bold',
                        afterVal > beforeVal ? 'text-milestone-fg' : 'text-foreground',
                      ]}
                    >
                      {afterVal}
                    </span>
                  </div>
                </div>
              </div>
            {/each}
          </div>
          <figcaption class="m-0! border-t border-border bg-[var(--background)]/55 px-4 py-2.5">
            Base stat total
            <b class="font-mono text-foreground">
              {total(example.before.stats)}<span class="sr-only"> to </span><span
                aria-hidden="true"
                class="icon-[lucide--arrow-right] mx-0.5 inline-block size-3.5 align-[-0.18em] text-muted-foreground"
              ></span>{total(example.after.stats)}
            </b>. Each axis runs from 0 to 150.
          </figcaption>
        </figure>
        <div class="overflow-hidden rounded-[8px] border border-solid border-border bg-card">
          <div class="border-b border-border bg-[var(--surface-elevated)] px-4 py-2.5">
            <h3>What changes in battle?</h3>
          </div>
          <div
            class="grid grid-cols-2 gap-px border-b border-border bg-border"
            role="group"
            aria-label="Typing and regular abilities"
          >
            {#each [example.before, example.after] as version, i (i === 0 ? 'before' : 'after')}
              <div
                class={[
                  'grid content-start gap-2 bg-card p-3.5',
                  i === 0 ? 'shadow-[inset_0_2px_0_var(--info-fg)]' : 'shadow-[inset_0_2px_0_var(--primary)]',
                ]}
              >
                <b
                  class={[
                    'font-mono text-[10px] font-bold tracking-[0.12em] uppercase',
                    i === 0 ? 'text-muted-foreground' : 'text-milestone-fg',
                  ]}
                >
                  {i === 0 ? 'Black 2' : 'Unwritten'}
                </b>
                <div class="flex flex-wrap gap-1.5 text-sm">
                  {#each version.types.split('/') as type (type)}
                    <Asset kind="type" name={type} />
                  {/each}
                </div>
              </div>
            {/each}
            <b
              class="col-span-2 bg-[var(--background)]/60 px-3.5 py-1.5 font-mono text-[10px] font-bold tracking-[0.12em] uppercase text-muted-foreground"
            >
              Regular abilities
            </b>
            {#each [example.before, example.after] as version, i (i === 0 ? 'before' : 'after')}
              <div class="grid content-start justify-items-start gap-1.5 bg-card p-3.5 text-sm">
                {#each version.abilities.split(' / ') as ability (ability)}
                  <Asset kind="ability" name={ability} />
                {/each}
              </div>
            {/each}
          </div>
          <p class="p-4 text-[13.5px] leading-relaxed text-muted-foreground">
            {#if example.name === 'Charizard'}Losing Flying cuts Rock damage from four times to twice normal, but Ground
              attacks now connect. <Asset kind="move" name="Dragon Pulse" /> at level 36 gives the new Dragon type an immediate
              special attack. <Asset kind="move" name="Dragon Claw" /> offers a physical route through the move reminder.{:else if example.name === 'Arbok'}Dark
              turns a Psychic weakness into immunity. Speed rises from 80 to 101, enough to pass a base-100 opponent
              under equal conditions at level 100. Strong Jaw strengthens <Asset kind="move" name="Crunch" />, while
              Intimidate gives Arbok a different job on entry.{:else if example.name === 'Beedrill'}The types stay the
              same. More HP and Defense help Beedrill take a hit, and most of its attacking power stays physical. A
              level-34 <Asset kind="move" name="Pin Missile" /> gives Technician a reason to matter on every hit.{:else if example.name === 'Archeops'}Removing
              Defeatist lets Archeops keep its attacking stats below half health. We cut both attacking stats to pay for
              that reliability and kept Speed at 110. Rock Head and Tough Claws reward different move choices.{/if}
          </p>
        </div>
      </div>
    {/each}
  </div>

  <div class="layout">
    <div class="grid content-start gap-3">
      <h3>When is a weaker attack worth keeping?</h3>
      <p>
        An attack with low power may be your best option for several Gyms. Later on, it might still let you move first
        or take advantage of Technician, an ability that boosts weaker attacks. We look for cases where a Pokémon learns
        an attack that offers no advantage over one it already knows. That review covers <span>{data.moves}</span>
        revised moves, <span>{data.learn[0]}</span> custom lists of moves and <span>{data.evolutions}</span> changes to evolution.
      </p>
      <div
        class="overflow-hidden rounded-[8px] border border-border bg-[var(--surface-elevated)] divide-y divide-border text-sm"
      >
        {#each data.changes as move (move.name)}
          <div class="flex flex-wrap items-center justify-between gap-2 px-3.5 py-2.5">
            <span class="inline-flex flex-wrap items-center gap-2">
              <b class="inline-flex items-center"><Asset kind="move" name={move.name} /></b>
              <span aria-hidden="true" class="text-muted-foreground">·</span>
              <span class="text-muted-foreground">{move.source}</span>
            </span>
            <b class="inline-flex items-center gap-1 tabular-nums">
              {move.before}<span class="sr-only"> to </span><span
                aria-hidden="true"
                class="icon-[lucide--arrow-right] size-3.5 text-muted-foreground"
              ></span>{move.after} power
            </b>
          </div>
        {/each}
      </div>
    </div>
    <div class="grid content-start gap-3">
      <h3>How many ways can a fully evolved Pokémon attack?</h3>
      <p>
        For most fully evolved Pokémon, we require at least 435 points in effective base stats and 12 usable moves. We
        look for an attack with at least 75 power that matches the Pokémon’s type, plus attacks with at least 65 power
        in three other types. That gives you options when an opponent resists your strongest move.
      </p>
      <div
        class="grid grid-cols-2 gap-px overflow-hidden rounded-[8px] border border-solid border-border bg-border tabular-nums"
      >
        {#each [[String(data.learn[0]), 'custom learnsets'], [String(data.learn[1]), 'TM 01–95 upgrades'], [String(data.learn[2]), 'TM 96–199 upgrades'], [String(data.learn[3]), 'retyped egg-move lines']] as stat (stat[1])}
          <div class="bg-card px-3 py-2.5 text-xs font-medium text-muted-foreground">
            <strong class="block font-mono text-lg font-extrabold text-foreground">{stat[0]}</strong>{stat[1]}
          </div>
        {/each}
      </div>
    </div>
  </div>
</section>

<section id="methodology-habitats">
  <h2>Which Pokémon can you catch before each Gym?</h2>
  <p class="max-w-3xl">
    A level limit only restricts training. A wild Pokémon with unusually high base stats could still overpower an early
    Gym at the same level as your starter. We limit the strength of wild encounters at each stage and check which
    species you can find as the seasons change.
  </p>

  <figure class="overflow-hidden p-0!">
    <div class="border-b border-border bg-[var(--surface-elevated)] px-4 py-2.5 sm:px-5">
      <h3>The strongest wild Pokémon available before each badge</h3>
    </div>
    <div class="overflow-x-auto p-4 sm:p-5">
      <svg
        viewBox="0 0 {wildW} {wildH}"
        class="h-auto w-full min-w-[560px]"
        role="img"
        aria-label="Stepped wild land base stat total ceiling rising from 410 before Cheren to 555 before Marlon. Every Unwritten split maximum bar stays at or below the ceiling, while four plugged Base Boundless Black 2 leaks (Miltank 490, Excadrill 508, Goodra 600 and Metagross 600) extend above the line."
      >
        <text
          x={wildPadL - 8}
          y={wildPadT - 12}
          text-anchor="end"
          fill="var(--muted-foreground)"
          font-size="10"
          font-weight="700"
          font-family="var(--font-mono)"
        >
          BST
        </text>
        {#each [300, 400, 500, 600] as tick (tick)}
          <line
            x1={wildPadL}
            y1={wildY(tick)}
            x2={wildW - wildPadR}
            y2={wildY(tick)}
            stroke="var(--border)"
            stroke-dasharray="3 3"
          />
          <text
            x={wildPadL - 8}
            y={wildY(tick) + 4}
            text-anchor="end"
            fill="var(--muted-foreground)"
            font-size="11"
            font-family="var(--font-mono)"
          >
            {tick}
          </text>
        {/each}
        <line x1={wildPadL} y1={wildBaseY} x2={wildW - wildPadR} y2={wildBaseY} stroke="var(--border)" />

        {#each wildSplits as s, i (s.label)}
          {@const cx = wildX(i)}
          {@const bx = cx - wildBarW / 2}
          {@const yMax = wildY(s.max)}
          {@const yCap = wildY(s.ceiling)}
          <!-- Plugged base-game leak extending above the Law 9a ceiling -->
          {#if s.leak}
            {@const yLeak = wildY(s.leak.bst)}
            <rect
              x={bx}
              y={yLeak}
              width={wildBarW}
              height={yCap - yLeak}
              rx="3"
              fill="#e11d4822"
              stroke="#e11d48"
              stroke-width="1.5"
              stroke-dasharray="4 3"
            >
              <title>
                Available earlier in Base · {s.leak.species} ({s.leak.bst} BST, +{s.leak.bst - s.ceiling} over cap)
              </title>
            </rect>
            <text x={cx} y={yLeak - 18} text-anchor="middle" fill="#e11d48" font-size="10.5" font-weight="700">
              {s.leak.species}
            </text>
            <text
              x={cx}
              y={yLeak - 6}
              text-anchor="middle"
              fill="#e11d48"
              font-size="9.5"
              font-weight="600"
              font-family="var(--font-mono)"
            >
              {s.leak.bst} (+{s.leak.bst - s.ceiling})
            </text>
          {/if}

          <!-- Strongest legal Unwritten wild encounter bar (strictly <= ceiling) -->
          <rect
            x={bx}
            y={yMax}
            width={wildBarW}
            height={wildBaseY - yMax}
            rx="3"
            fill="#0ea5e929"
            stroke="#0ea5e9"
            stroke-width="1.5"
          >
            <title>
              Before {s.label}: strongest Unwritten wild is {s.maxSpecies} ({s.max} BST; Law 9a cap {s.ceiling})
            </title>
          </rect>
          <text
            x={cx}
            y={yMax + 17}
            text-anchor="middle"
            fill="var(--foreground)"
            font-size="11"
            font-weight="700"
            font-family="var(--font-mono)"
          >
            {s.max}
          </text>

          <text
            x={cx}
            y={wildBaseY + 17}
            text-anchor="middle"
            fill="var(--foreground)"
            font-size="11"
            font-weight="650"
          >
            {s.label}
          </text>
          <text
            x={cx}
            y={wildBaseY + 31}
            text-anchor="middle"
            fill="var(--muted-foreground)"
            font-size="9.5"
            font-family="var(--font-mono)"
          >
            cap {s.ceiling}
          </text>
        {/each}

        <!-- Law 9a stepped ceiling line rendered crisply across the boundary -->
        <path d={ceilingStepPath} fill="none" stroke="var(--primary)" stroke-width="2.5" stroke-dasharray="6 3" />

        <g transform="translate({wildPadL}, {wildH - 12})" font-size="11" font-weight="650">
          <line x1="0" y1="-4" x2="18" y2="-4" stroke="var(--primary)" stroke-width="2.5" stroke-dasharray="5 3" />
          <text x="24" y="0" fill="var(--foreground)">Law 9a BST ceiling</text>
          <rect x="166" y="-10" width="12" height="11" rx="2" fill="#0ea5e929" stroke="#0ea5e9" stroke-width="1.5" />
          <text x="184" y="0" fill="var(--foreground)">Strongest Unwritten wild Pokémon</text>
          <rect
            x="398"
            y="-10"
            width="12"
            height="11"
            rx="2"
            fill="#e11d4822"
            stroke="#e11d48"
            stroke-width="1.5"
            stroke-dasharray="3 2"
          />
          <text x="416" y="0" fill="var(--foreground)">Available earlier in Base</text>
        </g>
      </svg>
    </div>
    <figcaption class="m-0! border-t border-border bg-[var(--background)]/55 px-4 py-2.5 sm:px-5">
      Blue shows the highest base stat total you can find on land before each Gym. The dashed gold line marks the limit
      for that stage. For example, Miltank’s total of 490 exceeds the first limit by 80 points. You can still catch
      Miltank later, when opposing teams are better equipped to face it.
    </figcaption>
  </figure>

  <div
    class="grid grid-cols-2 gap-px overflow-hidden rounded-[8px] border border-solid border-border bg-border tabular-nums md:grid-cols-4"
  >
    <div class="bg-card px-3 py-3 text-xs font-medium text-muted-foreground">
      <strong class="block font-mono text-lg font-extrabold text-foreground">
        {data.ecologyStats.baseAvgSpecies} → {data.ecologyStats.vol2AvgSpecies}
      </strong>avg species per location
    </div>
    <div class="bg-card px-3 py-3 text-xs font-medium text-muted-foreground">
      <strong class="block font-mono text-lg font-extrabold text-foreground">
        {data.ecologyStats.baseMaxAreas} → ≤{data.ecologyStats.vol2MaxAreas}
      </strong>max areas per species
    </div>
    <div class="bg-card px-3 py-3 text-xs font-medium text-muted-foreground">
      <strong class="block font-mono text-lg font-extrabold text-foreground">
        {data.ecologyStats.zeroBreedingBase}/{data.ecologyStats.zeroBreedingBase}
      </strong>zero-breeding base stages
    </div>
    <div class="bg-card px-3 py-3 text-xs font-medium text-muted-foreground">
      <strong class="block font-mono text-lg font-extrabold text-foreground">
        {data.ecologyStats.ultraRareCount}
      </strong>curated 1% ultra-rares (0 ordinary 1% grinds)
    </div>
  </div>

  <div class="layout">
    <figure class="overflow-hidden p-0!">
      <div
        class="flex flex-wrap items-center justify-between gap-2 border-b border-border bg-[var(--surface-elevated)] px-4 py-2.5"
      >
        <h3>Route 20 · Ordinary grass</h3>
        <SegmentedControl label="Season" options={seasons} bind:selected={season} />
      </div>
      <div class="grid p-4" aria-live="polite">
        {#each seasonal as pool, index (seasons[index])}
          <div class={['col-start-1 row-start-1', index !== season && 'invisible']} aria-hidden={index !== season}>
            {#each pool as mon (mon.name)}
              <div class="bar">
                <b><Asset kind="pokemon" name={mon.name} /></b>
                <div class="rail">
                  <div
                    class={[(mon.name === 'Snom' || mon.name === 'Fidough' || mon.name === 'Pidove') && 'gold']}
                    style:width={(100 * mon.chance) / 30 + '%'}
                  ></div>
                </div>
                <span class="font-mono text-xs">{mon.chance}%</span>
              </div>
            {/each}
          </div>
        {/each}
      </div>
      <figcaption class="m-0! border-t border-border bg-[var(--background)]/55 px-4 py-2.5">
        Gold marks Pokémon that visit in this season. Each bar shows the chance of meeting that Pokémon in a single
        encounter. The 12 entries add up to 100%, and each gives you at least a 5% chance.
      </figcaption>
    </figure>
    <div class="grid gap-3">
      <h3>What changes when you revisit a route?</h3>
      <p>
        We choose Pokémon that suit the local climate and keep a group of residents on the route throughout the year. In
        winter, for example, Alolan Sandshrew and Alolan Vulpix appear on Route 6. Each has a 5% chance of appearing
        when you encounter a wild Pokémon.
      </p>
      <p>
        We also check <span>{data.trades}</span> trades and <span>{data.shops}</span> shops. If you need a particular item
        to evolve a new catch, we want to know where you can get it and whether you can afford it before the next battle.
      </p>
    </div>
  </div>
</section>

<section id="methodology-teams">
  <h2>How a Gym builds up to its Leader</h2>
  <p class="max-w-3xl">
    For each of the 62 major battles, we start with a decision you will face. Then we look at the trainers you meet
    along the way. Their Pokémon can show you what makes a strategy dangerous while you still have time to try out a
    response.
  </p>

  <div class="layout">
    <div class="grid gap-3">
      <h3>The sandstorm at Driftveil Gym</h3>
      <p>
        One trainer pairs Sandstorm with a Drilbur that moves faster in sand. Another sends out a Hippopotas that starts
        a sandstorm simply by entering battle. Clay puts those two effects together. Here is how his Challenge team can
        respond when you try to stop it.
      </p>
      <ol class="m-0 grid gap-3 pl-5 marker:font-bold">
        <li>
          <b>How the storm starts.</b> On Challenge, <Asset kind="pokemon" name="Hippowdon" size={24} /> starts a sandstorm
          with <Asset kind="ability" name="Sand Stream" size={24} />. <Asset kind="item" name="Smooth Rock" size={24} /> keeps
          the storm going for eight turns. <Asset kind="move" name="Stealth Rock" size={24} /> damages your Pokémon each time
          they enter the battle. If Hippowdon spends a turn placing the rocks, you can attack it without taking a direct hit
          that turn.
        </li>
        <li>
          <b>Why a Water attack can backfire.</b>
          <Asset kind="pokemon" name="Seismitoad" size={24} /> recovers health when a Water attack triggers <Asset
            kind="ability"
            name="Water Absorb"
            size={24}
          /> and holds a <Asset kind="item" name="Rindo Berry" size={24} />
          {story('rindo')}
        </li>
        <li>
          <b>When rain helps.</b>
          <Asset kind="pokemon" name="Excadrill" size={24} /> doubles its Speed in sand with <Asset
            kind="ability"
            name="Sand Rush"
            size={24}
          />
          {story('mega')}
        </li>
      </ol>
    </div>
    <figure class="gyms overflow-hidden p-0!">
      <div class="border-b border-border bg-[var(--surface-elevated)] px-4 py-2.5">
        <h3>Unova Gym party sizes</h3>
      </div>
      <div class="p-4">
        <div class="legend mt-0!">
          <span>Unwritten Act II · Normal</span><span>Unwritten Act II · Challenge</span><span class="base">
            Boundless Black 2 · Both modes
          </span>
        </div>
        {#each leaders as badge, i (badge.slug)}
          <div class="pair">
            <b class="flex items-center gap-1">
              <i class={badgeArtClass(badge, 'case')} role="img" aria-label={badge.name} title={badge.name}
              ></i>{badge.leader}
            </b>
            <div class="sizes">
              {#each data.gyms as team, j (team.mode)}
                <div class="line">
                  <span class="sr-only">Pokémon Unwritten Act II · {team.mode}</span>
                  <div class="rail">
                    <div class={[j === 1 && 'gold']} style:width={(100 * team.sizes[i]!) / 6 + '%'}></div>
                  </div>
                  {team.sizes[i]}
                </div>
              {/each}
              <div class="line">
                <span class="sr-only">Boundless Black 2 · Both modes</span>
                <div class="rail">
                  <div class="base" style:width={(100 * data.vol1.modes.Normal.gyms[i]!) / 6 + '%'}></div>
                </div>
                {data.vol1.modes.Normal.gyms[i]}
              </div>
            </div>
          </div>
        {/each}
        <div class="mt-4 border-t border-border pt-3">
          <div class="mb-2 flex flex-wrap items-baseline justify-between gap-2 text-xs">
            <strong class="text-foreground">Unwritten · Act I (BW1) Gyms</strong>
            <span class="font-mono text-[11px] text-muted-foreground">Normal / Challenge party sizes</span>
          </div>
          <div class="grid grid-cols-2 gap-x-4 gap-y-1.5 text-xs tabular-nums sm:grid-cols-4">
            {#each data.unwritten.act1Gyms.leaders as leader, i (leader)}
              <div
                class="flex items-center justify-between gap-2 rounded-[4px] border border-border/70 bg-[var(--background)]/60 px-2 py-1"
              >
                <span class="font-semibold text-foreground">{leader}</span>
                <span class="font-mono text-[11px] text-muted-foreground">
                  <b class="text-foreground">{data.unwritten.act1Gyms.normal[i]}</b>/<b class="text-[var(--violet-fg)]">
                    {data.unwritten.act1Gyms.challenge[i]}
                  </b>
                </span>
              </div>
            {/each}
          </div>
        </div>
      </div>
      <figcaption class="m-0! border-t border-border bg-[var(--background)]/55 px-4 py-2.5">
        In Base, Burgh already has six Pokémon on both difficulties shown. In Pokémon Unwritten Act II, the first Leader
        with six is Elesa on Challenge and Marlon on Normal. Unwritten’s Act I (BW1) Gyms follow a parallel ramp from 3
        to 6 on Normal and 4 to 6 on Challenge.
      </figcaption>
    </figure>
  </div>

  <DividedGrid class="md:grid-cols-3">
    {#each [['Teach', 'Preceding Gym and route trainers are locked in code to preview key mechanics. Before Cheren, Litleo demonstrates Work Up and Buneary previews Fake Out while the stakes are low.'], ['Equip', 'At the Normal cap of 13, Rookidee already learns Taunt at level 11, Mareep brings Thunder Wave and Growl, Wooloo learns Double Kick at 13, Purrloin learns Snarl at 11 and Machop brings Karate Chop.'], ['Test', 'Do you stop Work Up, soften the hit or pressure immediately? On Challenge, Aipom’s Fake Out chips your lead and Lillipup’s Retaliate punishes finishing Stufful with the wrong teammate.']] as step, index (step[0])}
      <div class="bg-card p-4 text-[13.5px] leading-relaxed text-muted-foreground sm:p-5">
        <div class="pb-1.5 font-mono text-[10px] font-bold tracking-[0.12em] uppercase text-milestone-fg tabular-nums">
          {String(index + 1).padStart(2, '0')}
        </div>
        <h3 class="pb-2 text-foreground">{step[0]}</h3>
        {step[1]}
      </div>
    {/each}
  </DividedGrid>

  <h3 class="pt-1">{copy.roster}</h3>
  <p class="max-w-3xl">{copy.preview}</p>
  <div id="methodology-cheren" class="grid gap-3 md:grid-cols-2">
    {#each cheren as fight (fight.mode)}
      <div
        class="min-w-0 self-start overflow-hidden rounded-[8px] border border-solid border-border bg-card shadow-none"
      >
        <h4 class="rounded-t-[inherit] border-b border-border">
          <TrainerTeamLink
            trainerId={fight.id}
            mode={fight.mode === 'Normal' ? 'normal' : 'challenge'}
            title={`Unwritten · ${fight.mode}`}
            label={'Open Cheren’s Unwritten ' + fight.mode + ' team'}
          />
        </h4>
        <TrainerTeamCards trainerId={fight.id} mode={fight.mode === 'Normal' ? 'normal' : 'challenge'} />
        <p
          class="border-t border-border bg-[var(--surface-elevated)]/65 p-4 text-[13.5px] leading-relaxed text-muted-foreground"
        >
          {fight.takeaway}
        </p>
      </div>
    {/each}
  </div>

  <DividedGrid class="sm:grid-cols-2">
    {#each regions as region (region.name)}
      <div class="bg-card px-4 py-3 text-sm tabular-nums">
        <div class="flex items-baseline justify-between gap-2">
          <strong class="text-foreground">Unwritten · {region.name} routes</strong>
          <span class="font-bold text-teal-700 dark:text-teal-400">
            {((100 * region.items) / region.slots).toFixed(1)}% held items (limit 15%)
          </span>
        </div>
        <small>
          {region.trainers} regular trainers · {(region.slots / region.trainers).toFixed(2)} Pokémon/team · {region.items}
          / {region.slots.toLocaleString('en-US')} slots with items
        </small>
      </div>
    {/each}
    {#each unwrittenRegions as region (region.name)}
      <div class="bg-card px-4 py-3 text-sm tabular-nums">
        <div class="flex items-baseline justify-between gap-2">
          <strong class="text-foreground">Unwritten · {region.name} routes</strong>
          <span class="font-bold text-[var(--violet-fg)]">
            {((100 * region.items) / region.slots).toFixed(1)}% held items
          </span>
        </div>
        <small>
          {region.trainers} rebuilt trainers · {(region.slots / region.trainers).toFixed(2)} Pokémon/team · {region.items}
          / {region.slots.toLocaleString('en-US')} slots with items
        </small>
      </div>
    {/each}
  </DividedGrid>
</section>

<style>
  section {
    display: grid;
    gap: 1rem;
    scroll-margin-top: calc(var(--topbar-h) + 16px);
  }
  .layout {
    display: grid;
    align-items: start;
    gap: 1.25rem;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 360px), 1fr));
  }
  figure {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 8px;
    width: 100%;
    box-sizing: border-box;
    box-shadow: none;
  }
  figcaption {
    margin-top: 12px;
  }
  .layout > div:not(.grid) > p + p,
  .layout > div:not(.grid) > h3 + p {
    padding-top: 10px;
  }
  .mon-picker {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 1px;
    background: var(--border);
    border: 1px solid var(--border);
    border-radius: 6px;
    overflow: hidden;
  }
  @media (max-width: 560px) {
    .mon-picker {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }
  }
  .mon-tab {
    appearance: none;
    border: 0;
    margin: 0;
    padding: 8px 12px;
    display: flex;
    align-items: center;
    justify-content: center;
    background: var(--background);
    color: var(--muted-foreground);
    font: inherit;
    font-size: 0.84375rem;
    font-weight: 700;
    cursor: pointer;
    transition:
      background-color 140ms ease,
      color 140ms ease;
  }
  .mon-tab:hover {
    background: var(--card);
    color: var(--foreground);
  }
  .mon-tab[aria-pressed='true'] {
    background: linear-gradient(180deg, color-mix(in oklch, var(--primary) 13%, var(--background)), var(--card) 58%);
    color: var(--foreground);
    font-weight: 700;
    box-shadow: inset 0 2px 0 var(--primary);
  }
  .v2-stat-legend {
    display: inline-flex;
    align-items: center;
    gap: 14px;
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 0.65625rem;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: var(--muted-foreground);
  }
  .v2-stat-legend span {
    display: inline-flex;
    align-items: center;
    gap: 6px;
  }
  .v2-stat-legend span::before {
    content: '';
    display: inline-block;
    width: 12px;
    height: 3px;
    border-radius: 1px;
    background: color-mix(in oklch, var(--info-fg) 75%, var(--border));
  }
  .v2-stat-legend span + span::before {
    background: var(--primary);
  }
  .v2-stat-pair {
    display: grid;
    grid-template-columns: 68px minmax(0, 1fr);
    gap: 12px;
    align-items: center;
    padding: 8px 0;
  }
  .v2-stat-lbl {
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 0.6875rem;
    font-weight: 700;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    color: var(--muted-foreground);
    text-align: left;
  }
  .legend {
    display: flex;
    gap: 4px 16px;
    flex-wrap: wrap;
    margin: 12px 0;
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 0.6875rem;
    font-weight: 700;
    color: var(--muted-foreground);
  }
  .legend span::before {
    content: '';
    display: inline-block;
    width: 10px;
    height: 3px;
    border-radius: 1px;
    background: var(--info-fg);
    margin-right: 6px;
    vertical-align: middle;
  }
  .legend span + span::before {
    background: var(--primary);
  }
  .bar,
  .pair,
  .line {
    display: grid;
    gap: 10px;
    align-items: center;
    text-align: right;
    font-size: var(--method-label);
    font-variant-numeric: tabular-nums;
  }
  .pair {
    grid-template-columns: 68px 1fr;
    margin-top: 7px;
  }
  .gyms {
    container-type: inline-size;
  }
  .gyms .pair {
    grid-template-columns: 84px minmax(0, 1fr);
    margin-top: 9px;
  }
  .sizes {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 12px;
  }
  .sizes .line {
    grid-template-columns: 1fr 1ch;
    gap: 5px;
  }
  @container (max-width: 320px) {
    .sizes {
      gap: 6px;
    }
    .sizes .line {
      gap: 3px;
    }
  }
  .bar {
    grid-template-columns: 108px minmax(0, 1fr) 38px;
    margin-top: 8px;
  }
  .line {
    grid-template-columns: 1fr 28px;
    font-size: var(--method-label);
    line-height: 1.3;
  }
  b {
    text-align: left;
  }
  .rail {
    overflow: hidden;
    height: 5px;
    border-radius: 2px;
    background: var(--surface-elevated);
  }
  .rail div {
    height: 100%;
    background: var(--info-fg);
    border-radius: 2px;
  }
  .rail .base-stat {
    background: color-mix(in oklch, var(--info-fg) 75%, var(--border));
  }
  .legend span.base::before,
  .rail .base {
    background: var(--teal-fg);
  }
  .rail .gold {
    background: var(--primary);
  }
</style>
