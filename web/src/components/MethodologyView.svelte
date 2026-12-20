<script lang="ts">
  import { Effect } from 'effect';
  import { parallel } from '$lib/tasks';
  import { loadCore, loadDexIndex } from '$lib/data';
  import { loadSpritePack } from '$lib/assets';
  import { methodologyAssets, provideMethodologyAssets } from '$lib/methodology-assets';
  import EffectTask from './EffectTask.svelte';
  import TrainerTeamCards from './TrainerTeamCards.svelte';
  import Asset from './MethodologyAsset.svelte';
  import MethodologyHeader from './MethodologyHeader.svelte';
  import MethodologyIndex from './MethodologyIndex.svelte';
  import MethodologyCompare from './MethodologyCompare.svelte';
  import MethodologyDesign from './MethodologyDesign.svelte';
  import * as Accordion from '$lib/components/ui/accordion';
  import { Button } from '$lib/components/ui/button';
  import {
    findings,
    laws,
    regions,
    schools,
    answerCounts,
    cheren,
    fieldNotes,
    firstEncounterChance,
    forecast,
    guideCopy as copy,
    researchNotes,
    reviewNotes,
    roxieAreas,
    virbankYards,
  } from '$lib/methodology';

  import { audits, doctrine, trials } from '$lib/methodology-testing';

  let assets = $state.raw<ReturnType<typeof methodologyAssets>>();
  provideMethodologyAssets(() => assets);
  const prepareAssets = Effect.gen(function* () {
    yield* Effect.all([Effect.ignore(loadCore), Effect.ignore(loadDexIndex), Effect.ignore(loadSpritePack)], parallel);
    assets = methodologyAssets();
  });

  let lawQuery = $state('');
  const matchingLaws = $derived(
    laws
      .map((law, index) => ({ law, index }))
      .filter(({ law, index }) => {
        const query = lawQuery.trim().toLowerCase();
        if (/^\d+$/.test(query)) {
          return Number(query) === index + 1;
        }
        return [law.title, law.summary, law.example, law.check, ...law.tests].join(' ').toLowerCase().includes(query);
      }),
  );
  const metrics = [
    {
      key: 'utility',
      label: 'Lead utility',
      note: 'In the Tactical / Modern group, just over half of leads carried a move like Taunt, Reflect or U-turn. We liked how early that reveals a plan. Even before the ace appears, you have a decision to make.',
    },
    {
      key: 'item',
      label: 'Ace held item',
      note: 'An ace held an item in roughly half of Legacy fights and more than four in five Buffel Saft fights. A Berry that softens one super-effective hit gives an ace time to act without making every hit weaker.',
    },
    {
      key: 'setup',
      label: 'Ace setup',
      note: 'Even in the group with the most setup, fewer than one in four aces carried a boosting move. We wanted room for other finishes too, like a fast attacker taking advantage of rain set by a teammate.',
    },
  ] as const;
  const metricNotes = metrics.map((option) => option.note);
  const oddsNotes = [copy.none, copy.one, copy.two, copy.all];
  let yardChance = $state<number>(virbankYards[0].chance);
  const areas = $derived([{ ...roxieAreas[0], chance: yardChance }, ...roxieAreas.slice(1)]);
  const fullChance = $derived(firstEncounterChance(areas.map((area) => area.chance)));
  let metric = $state<(typeof metrics)[number]>(metrics[0]);
  let available = $state(roxieAreas.map(() => true));
  const rolls = $derived(areas.flatMap((area, i) => (available[i] ? [area.chance] : [])));
  const chance = $derived(firstEncounterChance(rolls));
  const sources = [
    ['Study and laws', 'docs/redux/REDUX_PHILOSOPHY.md'],
    ['Data collection', 'research/README.md'],
    ['Boss analysis', 'research/scripts/deep_analysis.py'],
    ['ROM hack matrices', 'docs/redux/DIFFICULTY_ANATOMY.md'],
    ['Comparison definitions', 'research/scripts/analyze_difficulty.py'],
    ['Chart calculations', 'tools/guide/methodology_data.py'],
    ['Type and stat changes', 'docs/redux/POKEMON_CHANGES.md'],
    ['Moves and learnsets', 'docs/redux/MOVE_AND_LEARNSET_CHANGES.md'],
    ['Encounter tables', 'data/redux/encounters.json'],
    ['Trainer records', 'data/redux/trainers_routes.json'],
    ['Balance audit', 'docs/redux/BALANCE_AUDIT.md'],
    ['Validation rules', 'tools/redux/validate_redux.py'],
    [copy.links[0], 'data/redux/curriculum.json'],
    [copy.links[1], 'data/redux/trainers_unova.json'],
    [copy.links[2], 'docs/redux/BATTLE_AI_PLAYER_FAQ.md'],
    [copy.links[3], 'data/redux/development_windows.json'],
    [copy.links[4], 'tools/redux/redux_preparation.py'],
    [copy.links[5], 'tools/redux/redux_balance.py'],
    ...doctrine.links,
  ] as const;
  const sourceGroups = [
    { title: 'Research & design', links: sources.slice(0, 6) },
    { title: 'Game data', links: sources.slice(6, 12) },
    { title: 'Battle planning', links: sources.slice(12, 18) },
    { title: 'Verification', links: sources.slice(18) },
  ];
  const repo = 'https://github.com/wSedlacek/bw2-boundless/blob/main/';
</script>

<!-- Stack the alternatives so the longest translation sets the height at any width. -->
{#snippet stableNote(choices: string[], active: number)}
  <span class="grid">
    {#each choices as choice, index (choice)}
      <span class={['col-start-1 row-start-1', { invisible: index !== active }]}>{choice}</span>
    {/each}
  </span>
{/snippet}

{#snippet notes(title: string, entries: [string, string, string][], intro?: string)}
  <footer class="study-notes col-span-full grid min-w-0 gap-3 border-t border-border pt-3">
    <h3>{title}</h3>
    {#if intro}<p>{intro}</p>{/if}
    <div class="grid gap-4 sm:grid-cols-2">
      {#each entries as [question, example, result] (question)}
        <div class="grid content-start gap-2">
          <p><strong class="block pb-1 text-foreground">{question}</strong> {example}</p>
          <p>{result}</p>
        </div>
      {/each}
    </div>
  </footer>
{/snippet}

<EffectTask task={prepareAssets} />
<article
  id="vol-methodology"
  class="mx-auto flex w-full max-w-[1280px] flex-col gap-3 px-3.5 pt-4 pb-10 text-[15px] leading-[1.6] text-foreground sm:gap-5 sm:px-6 sm:pt-6 [&_figure]:m-0 [&_figure]:min-w-0 [&_figure]:self-start [&_figure]:border-solid [&_figure]:p-4 [&_figure]:sm:p-6 [&_p]:my-0 [&_section]:min-w-0"
>
  <MethodologyHeader />
  <div class="book">
    <MethodologyIndex />
    <div class="chapters">
      <section id="methodology-research" class="grid scroll-mt-[calc(var(--topbar-h)+16px)] gap-5 lg:grid-cols-2">
        <h2>What makes a boss feel different?</h2>
        <div class="flex min-w-0 flex-col gap-3">
          <h3>From trainer records to battle plans</h3>
          <p>
            We studied 21 ROM hacks across eight generations. For each major battle, we asked what the lead can do on
            turn one, what the ace can do at the end, and how the rest of the team connects them.
          </p>
          <div
            class="totals grid grid-cols-2 gap-px overflow-hidden rounded-[8px] border border-solid border-border bg-border tabular-nums"
          >
            {#each [['15,576', 'trainer records'], ['3,213', 'milestone battles'], ['19,439', 'encounter records'], ['301,472', 'movepool entries']] as stat (stat[1])}
              <div class="bg-card px-3 py-3 text-xs font-medium text-muted-foreground sm:px-4">
                <strong class="mb-1 block text-2xl font-extrabold tracking-tight text-foreground">
                  {stat[0]}
                </strong>{stat[1]}
              </div>
            {/each}
          </div>
          <p>
            We combined ROM data, trainer tables and damage calculator sets in one database. Each record keeps the
            level, moves and item for a team slot. We also traced how early players can get each move through leveling,
            machines, tutors or breeding.
          </p>
          <div class="field-note">
            <strong>Timing matters</strong>
            In Heartfelt Gold, you can find Staraptite before you can evolve Staravia. Evolution takes level 34. The cap only
            rises from 29 to 34 after Whitney.
          </div>
        </div>
        <figure class="rounded-[8px] border border-border bg-card p-4 shadow-none">
          <h3>Inside 2,140 milestone teams</h3>
          <p class="pt-1 pb-3 text-xs text-muted-foreground">Share of battles in each group · 0 to 100%</p>
          <p class="pb-3 text-sm leading-relaxed">{copy.vocabulary}</p>
          <div
            class="mb-3 grid grid-cols-3 gap-0.5 rounded-[6px] border border-border bg-[var(--surface-elevated)] p-0.5"
          >
            {#each metrics as option (option.key)}
              <Button
                size="sm"
                class="min-h-8 min-w-0 whitespace-normal px-1.5 py-1 text-center leading-tight [overflow-wrap:anywhere]"
                variant={metric.key === option.key ? 'default' : 'ghost'}
                aria-pressed={metric.key === option.key}
                onclick={() => (metric = option)}
              >
                {option.label}
              </Button>
            {/each}
          </div>
          <div aria-live="polite" class="flex min-w-0 flex-col gap-2">
            {#each schools as school (school.name)}
              <div>
                <div class="flex justify-between gap-2">
                  <span>{school.name} <small>({school.battles})</small></span><strong>
                    {school[metric.key].toFixed(1)}%
                  </strong>
                </div>
                <div class="mt-1 h-2.5 overflow-hidden rounded-full bg-muted">
                  <div class="h-full rounded-full bg-sky-500" style:width={school[metric.key] + '%'}></div>
                </div>
              </div>
            {/each}
            <p class="field-note">
              {@render stableNote(metricNotes, metricNotes.indexOf(metric.note))}
            </p>
          </div>
        </figure>
        {@render notes(
          copy.research,
          researchNotes,
          'We treated the first Pokémon as the lead and the last as the ace. Each Pokémon counted once per category, even with several qualifying moves. The chart shows what teams could do. It doesn’t track AI decisions or win rates.',
        )}
      </section>

      <MethodologyCompare />
      <MethodologyDesign />

      <section id="methodology-balance" class="flex scroll-mt-[calc(var(--topbar-h)+16px)] flex-col gap-3">
        <h2>Building backward from Cheren</h2>
        <p class="max-w-3xl">
          We planned 62 major encounters this way. First we wrote down what the boss should teach. Then we walked
          backward through everything a player could catch, learn, buy or earn between the last milestone and this one.
        </p>
        <div
          class="grid gap-px overflow-hidden rounded-[8px] border border-solid border-border bg-border md:grid-cols-3"
        >
          {#each [['Teach', 'Work Up raises both attacking stats. Give Cheren a free turn and an ordinary Normal attack suddenly hurts. Earlier trainers introduce the danger while the stakes are lower.'], ['Equip', 'At the Normal cap of 13, Rookidee can already know Taunt from level 11. Mareep can slow an opponent with Thunder Wave or undo a physical Attack boost with Growl. Machop can hit Patrat with Karate Chop.'], ['Test', 'Do you stop Work Up, soften the next hit or attack immediately? On Challenge, Aipom’s Fake Out can cost you a turn. Riolu can punish a physical hit with Counter, but only if it survives.']] as step, index (step[0])}
            <div class="bg-card p-4 text-sm leading-relaxed">
              <h3 class="flex items-center gap-2 pb-2">
                <span
                  class="grid size-6 place-items-center rounded-[4px] bg-primary font-mono text-xs tabular-nums text-primary-foreground"
                >
                  {String(index + 1).padStart(2, '0')}
                </span>{step[0]}
              </h3>
              {step[1]}
            </div>
          {/each}
        </div>
        <h3 class="pt-3">{copy.roster}</h3>
        <p class="max-w-3xl">{copy.preview}</p>
        <div class="grid gap-3 md:grid-cols-2">
          {#each cheren as fight (fight.mode)}
            <div
              class="min-w-0 self-start overflow-hidden rounded-[8px] border border-solid border-border bg-card shadow-none"
            >
              <h4 class="rounded-t-[inherit] border-b border-border">
                <Button
                  variant="ghost"
                  size="lg"
                  type="button"
                  data-trainer-link={fight.id}
                  data-card-mode={fight.mode.toLowerCase()}
                  aria-haspopup="dialog"
                  aria-label={'Open Cheren’s Redux ' + fight.mode + ' team'}
                  class="h-auto w-full justify-start gap-2 rounded-none bg-[var(--background)]/60 px-3 py-2 text-left font-bold focus-visible:outline-offset-[-3px]!"
                >
                  <span
                    aria-hidden="true"
                    class={[
                      'size-4',
                      fight.mode === 'Normal' ? 'icon-[lucide--shield] text-info' : 'icon-[lucide--flame] text-warning',
                    ]}
                  ></span><Asset kind="trainer" name={String(fight.id)} size={42} />Redux · {fight.mode}
                  <span class="icon-[lucide--arrow-up-right] ml-auto size-4 text-muted-foreground" aria-hidden="true"
                  ></span>
                </Button>
              </h4>
              <div class="p-2">
                <TrainerTeamCards
                  trainerId={fight.id}
                  mode={fight.mode === 'Normal' ? 'normal' : 'challenge'}
                  compact
                />
              </div>
              <p
                class="border-t border-border bg-[var(--surface-elevated)]/65 p-4 text-sm leading-relaxed text-[var(--body-ink)]"
              >
                {fight.takeaway}
              </p>
            </div>
          {/each}
        </div>
        <p class="max-w-3xl">
          We graded the cost of getting ready on a five-step scale. Free gifts and main-path finds are Tier 1. A short
          detour or a shop purchase up to ₽10,000 can qualify for Tier 2. Expensive backtracking, grinding for Battle
          Points and postgame rewards sit higher. We look for three independent answers in those first two tiers. Two
          builds that both need your only evolution item compete for the same resource.
        </p>
        <figure class="rounded-[8px] border border-border bg-card p-4 shadow-none">
          <h3>How often does a regular opponent hold an item?</h3>
          <p class="text-xs text-muted-foreground">Active route trainer records · each bar ends at our 15% limit</p>
          {#each regions as region (region.name)}
            <div class="mt-3">
              <div class="flex justify-between gap-2">
                <span><b>{region.name}</b> · {region.items} / {region.slots.toLocaleString('en-US')}</span><strong>
                  {((100 * region.items) / region.slots).toFixed(1)}%
                </strong>
              </div>
              <div class="my-1 h-3 rounded-full bg-muted">
                <div
                  class="h-full rounded-full bg-teal-500"
                  style:width={(100 * region.items) / region.slots / 0.15 + '%'}
                ></div>
              </div>
              <small>{region.trainers} trainers · {(region.slots / region.trainers).toFixed(2)} Pokémon per team</small>
            </div>
          {/each}
          <figcaption class="mt-3">
            Johto teams are smaller on average, yet a larger share of their Pokémon carry items. Checking both numbers
            by region helps us spot a tiring stretch that a single game-wide average could hide.
          </figcaption>
        </figure>
      </section>

      <section id="methodology-odds" class="grid scroll-mt-[calc(var(--topbar-h)+16px)] gap-5 lg:grid-cols-2">
        <h2>{copy.odds}</h2>
        <div class="flex min-w-0 flex-col gap-3">
          <p>{copy.story}</p>
          <figure class="w-full rounded-[8px] border border-border bg-card shadow-none">
            <h3>{copy.coverage}</h3>
            <p class="pt-1 pb-2 text-xs text-muted-foreground">{copy.distribution}</p>
            {#each answerCounts as row (row.answers)}
              <div class="mt-2 grid grid-cols-[auto_1fr_2ch] items-center gap-3 text-sm tabular-nums">
                <span>{row.answers} {copy.unit}</span>
                <div class="h-2.5 overflow-hidden rounded-full bg-muted">
                  <div class="h-full rounded-full bg-sky-500" style:width={(row.battles / 62) * 100 + '%'}></div>
                </div>
                <b class="text-right">{row.battles}</b>
              </div>
            {/each}
            <figcaption class="pt-4">{copy.meaning}</figcaption>
          </figure>
          <div class="border-l-2 border-teal-600 pl-3 text-sm">
            <strong>What the odds leave out</strong>
            <p class="mt-1 text-muted-foreground">{copy.limit}</p>
            <p class="mt-2 text-muted-foreground">
              Both Virbank yards share one encounter. Only standard Growlithe counts toward this plan.
            </p>
          </div>
        </div>
        <figure class="rounded-[8px] border border-border bg-card shadow-none">
          <h3>Roxie encounter calculator</h3>
          <p class="pt-1 pb-3 text-sm text-muted-foreground">{copy.prompt}</p>
          <fieldset class="m-0 mb-3 min-w-0 border-0 p-0">
            <legend class="pb-2 text-sm font-bold">Virbank Complex · ordinary grass</legend>
            <div class="flex flex-wrap gap-2">
              {#each virbankYards as option (option.name)}
                <label
                  class="flex cursor-pointer items-center gap-2 rounded-[6px] border border-solid border-border bg-[var(--surface-elevated)] px-2.5 py-1.5 text-sm"
                >
                  <input type="radio" bind:group={yardChance} value={option.chance} />
                  {option.name} · {option.chance}%
                </label>
              {/each}
            </div>
          </fieldset>
          <div class="mb-2 grid auto-rows-fr gap-2">
            {#each areas as area, i (area.name)}
              <Button
                variant="outline"
                size="default"
                aria-pressed={available[i]}
                onclick={() => (available[i] = !available[i])}
                class="h-full w-full flex-col items-stretch justify-center gap-0 whitespace-normal px-3 py-2 text-left aria-pressed:border-teal-600 aria-pressed:bg-teal-500/10"
              >
                <span class="flex items-center gap-2">
                  <span
                    aria-hidden="true"
                    class={[
                      'size-5 shrink-0',
                      available[i]
                        ? 'icon-[lucide--square-check] text-teal-700 dark:text-teal-400'
                        : 'icon-[lucide--square]',
                    ]}
                  ></span>
                  <b class="min-w-0 flex-1">{area.name}</b>
                  <strong class="tabular-nums">{area.chance}%</strong>
                </span>
                <span class="flex flex-wrap gap-x-2 text-xs leading-relaxed text-muted-foreground">
                  {#each area.options.split(' · ') as name (name)}
                    <Asset kind="pokemon" {name} link={false} size={24} />
                  {/each}
                </span>
              </Button>
            {/each}
          </div>
          <div aria-live="polite" aria-atomic="true" class="pt-2">
            <div class="flex items-center gap-4">
              <strong class="grid shrink-0 text-3xl font-black tabular-nums text-teal-800 dark:text-teal-300">
                <span class="invisible col-start-1 row-start-1" aria-hidden="true">{fullChance}%</span>
                <span class="col-start-1 row-start-1">{chance}%</span>
              </strong><span class="text-sm font-bold">
                {copy.chance}
              </span>
            </div>
            <div class="my-3 h-3 overflow-hidden rounded-full bg-muted">
              <div
                class="h-full rounded-full bg-teal-500 motion-safe:transition-[width]"
                style:width={chance + '%'}
              ></div>
            </div>
            <p class="text-sm leading-relaxed">{@render stableNote(oddsNotes, rolls.length)}</p>
          </div>
        </figure>
        {@render notes(copy.cases, fieldNotes)}
      </section>

      <section id="methodology-laws" class="scroll-mt-[calc(var(--topbar-h)+16px)]">
        <h2>The {laws.length} laws of Redux</h2>
        <div class="law-search">
          <label>
            <span class="icon-[lucide--search] size-4 shrink-0" aria-hidden="true"></span>
            <input
              type="search"
              placeholder="Number or keyword"
              aria-label="Search design laws"
              bind:value={lawQuery}
            />
          </label>
          <span aria-live="polite">{matchingLaws.length} of {laws.length} laws</span>
        </div>
        {#if !matchingLaws.length}
          <p class="text-sm text-muted-foreground">
            No matching laws.
            <Button
              variant="link"
              size="sm"
              type="button"
              class="h-auto p-0 align-baseline text-sm"
              onclick={() => (lawQuery = '')}
            >
              Clear search
            </Button>
          </p>
        {/if}
        <Accordion.Root
          type="multiple"
          class="overflow-hidden rounded-[8px] border border-solid border-border bg-card shadow-none"
        >
          {#each matchingLaws as { law, index } (law.title)}
            <Accordion.Item
              value={'law-' + (index + 1)}
              class="border-0 border-b last:border-b-0 border-solid border-border data-open:bg-[var(--surface-elevated)]/65"
            >
              <Accordion.Trigger
                class="min-h-12 cursor-pointer text-[15px] items-center gap-3 rounded-none bg-transparent px-3 py-3 font-bold leading-snug text-foreground hover:bg-muted hover:no-underline focus-visible:ring-inset sm:px-5"
              >
                <span
                  class="grid size-7 shrink-0 place-items-center rounded-[4px] border border-border bg-[var(--surface-elevated)] font-mono text-xs font-bold tabular-nums group-aria-expanded/accordion-trigger:border-primary group-aria-expanded/accordion-trigger:bg-primary group-aria-expanded/accordion-trigger:text-primary-foreground"
                >
                  {String(index + 1).padStart(2, '0')}
                </span>
                <span class="flex-1">{law.title}</span>
              </Accordion.Trigger>
              <Accordion.Content class="pr-4 pb-4 pl-4 text-[15px] leading-relaxed sm:pr-12 sm:pl-16">
                <div class="grid gap-3">
                  <p class="font-medium">{law.summary}</p>
                  <div>
                    <b class="block pb-1 text-xs font-extrabold text-amber-800 dark:text-amber-400">{copy.example}</b>
                    <p>{law.example}</p>
                  </div>
                  <div>
                    <b class="block pb-1 text-xs font-extrabold text-amber-800 dark:text-amber-400">{copy.check}</b>
                    <p>{law.check}</p>
                    <ul class="mb-0 mt-3 grid gap-3 pl-5 marker:text-amber-500">
                      {#each law.tests as detail (detail)}
                        <li>{detail}</li>
                      {/each}
                    </ul>
                  </div>
                </div>
              </Accordion.Content>
            </Accordion.Item>
          {/each}
        </Accordion.Root>
      </section>

      <section id="methodology-testing" class="grid scroll-mt-[calc(var(--topbar-h)+16px)] gap-5">
        <h2>{doctrine.heading}</h2>
        <p class="max-w-3xl">{doctrine.intro}</p>
        <div
          class="grid gap-px overflow-hidden rounded-[8px] border border-solid border-border bg-border sm:grid-cols-3"
        >
          {#each doctrine.outcomes as [title, body], i (title)}
            <div class="bg-card p-4">
              <h3 class="flex items-center gap-2 pb-2">
                <span
                  aria-hidden="true"
                  class={[
                    'size-4 shrink-0',
                    [
                      'icon-[lucide--circle-x] text-rose-500',
                      'icon-[lucide--search] text-amber-500',
                      'icon-[lucide--notebook-pen] text-sky-500',
                    ][i],
                  ]}
                ></span>{title}
              </h3>
              <p class="text-sm leading-relaxed text-[var(--body-ink)]">{body}</p>
            </div>
          {/each}
        </div>
        <figure class="grid gap-4 rounded-[8px] border border-border bg-card shadow-none lg:grid-cols-2 lg:gap-8">
          <figcaption class="chart-intro grid content-start gap-2">
            <h3>{doctrine.chart}</h3>
            <p>{doctrine.caption}</p>
            <p class="text-xs text-muted-foreground">{doctrine.takeaway}</p>
          </figcaption>
          <dl class="m-0 grid content-center gap-3">
            {#each doctrine.odds as [label, pct], i (label)}
              <div class="grid grid-cols-[1fr_auto] items-baseline gap-x-2 gap-y-1 text-sm">
                <dt>{label}</dt>
                <dd class="m-0 font-bold tabular-nums">{pct}%</dd>
                <div aria-hidden="true" class="col-span-full h-2.5 overflow-hidden rounded-full bg-muted">
                  <div
                    class={['h-full rounded-full', i === 0 ? 'bg-sky-500' : 'bg-amber-400']}
                    style:width={pct + '%'}
                  ></div>
                </div>
              </div>
            {/each}
          </dl>
        </figure>
        <div>
          <h3>{doctrine.audit}</h3>
          <p class="max-w-3xl pt-2 pb-3">{doctrine.scope}</p>
          <Accordion.Root
            type="multiple"
            class="overflow-hidden rounded-[8px] border border-solid border-border bg-card shadow-none"
          >
            {#each audits as group (group.title)}
              <Accordion.Item
                value={group.title}
                class="border-0 border-b last:border-b-0 border-solid border-border data-open:bg-[var(--surface-elevated)]/65"
              >
                <Accordion.Trigger
                  class="min-h-12 cursor-pointer text-[15px] items-center gap-2 rounded-none bg-transparent px-4 py-3 font-bold leading-snug text-foreground hover:bg-muted hover:no-underline focus-visible:ring-inset"
                >
                  {group.title}
                </Accordion.Trigger>
                <Accordion.Content class="grid gap-4 px-4 pb-5 text-[15px] leading-relaxed">
                  {#each group.rows as [id, name, count, detail] (id)}
                    <div class="grid gap-1">
                      <h4 class="flex items-center gap-2">
                        <span
                          class="rounded-[4px] border border-border bg-[var(--surface-elevated)] px-2 py-0.5 font-mono text-xs"
                        >
                          {id}
                        </span>{name}
                        <span class="ml-auto text-muted-foreground tabular-nums">{count.toLocaleString('en-US')}</span>
                      </h4>
                      <p>{detail}</p>
                    </div>
                  {/each}
                </Accordion.Content>
              </Accordion.Item>
            {/each}
          </Accordion.Root>
        </div>
        {@render notes(doctrine.scenarios, trials)}
      </section>

      <section id="methodology-battle-ai" class="grid scroll-mt-[calc(var(--topbar-h)+16px)] gap-4 lg:grid-cols-2">
        <h2>{copy.mode}</h2>
        <div class="grid content-start gap-3">
          <p>{copy.distinction}</p>
          <dl class="m-0 grid gap-px overflow-hidden rounded-[8px] border border-solid border-border bg-border">
            {#each forecast as [mode, rule] (mode)}
              <div class="bg-card p-4 text-sm leading-relaxed">
                <dt class="font-extrabold">{mode}</dt>
                <dd class="m-0 pt-1">{rule}</dd>
              </div>
            {/each}
          </dl>
          <p>{copy.prediction}</p>
        </div>
        <figure class="rounded-[8px] border border-border bg-card shadow-none">
          <h3>{copy.speed}</h3>
          {#each [[copy.slow, copy.first, 100], [copy.fast, copy.second, 150]] as turn (turn[0])}
            <div class="pt-4">
              <b>{turn[0]}</b>
              <div class="my-2 grid gap-1" aria-hidden="true">
                <div class="h-2.5 rounded-full bg-sky-500" style:width={(Number(turn[2]) / 150) * 100 + '%'}></div>
                <div class="h-2.5 w-4/5 rounded-full bg-amber-500"></div>
              </div>
              <p class="text-sm leading-relaxed">{turn[1]}</p>
            </div>
          {/each}
          <figcaption
            class="mt-4 rounded-[6px] border border-border border-l-[3px] border-l-[var(--milestone-border)] bg-[var(--surface-elevated)] p-3 text-foreground!"
          >
            {copy.priority}
          </figcaption>
        </figure>
      </section>
      <section id="methodology-review" class="grid scroll-mt-[calc(var(--topbar-h)+16px)] gap-5 lg:grid-cols-2">
        <h2>What changed after review?</h2>
        <div class="flex min-w-0 flex-col gap-3">
          <p>
            <strong>50+ rounds of AI feedback</strong>
          </p>
          <p>
            We used GPT 6.1 Sol, GPT 6.3 Astra, Claude and Gemini Neon 4 to challenge our balance decisions. The useful
            question was specific. If a player misses a rare encounter, spends a stone or loses a teammate, which
            answers still work?
          </p>
          <ol
            class="m-0 list-decimal space-y-3 pl-5 marker:font-black marker:text-amber-700 dark:marker:text-amber-400"
          >
            <li>
              <b>Question a claim.</b> Take a suggested counter and try to break it. Does the move arrive one level too late?
              Does the encounter disappear in winter?
            </li>
            <li>
              <b>Reconstruct the player’s options.</b> Apply the edits to the base game tables in memory. Check encounter
              method, season, level cap, evolution, move compatibility and money together.
            </li>
            <li>
              <b>Decide what needs fixing.</b> We changed the game when a tool was missing, corrected estimates when they
              ignored earlier progress and recorded exceptions when the design deserved one.
            </li>
            <li>
              <b>Run the checks again.</b> Revisit other fights that share the same move or item. Test the checker too. Giving
              Roselia a fictional attack should bring the finding back.
            </li>
          </ol>
          <p>
            Model feedback gave us leads. The audit checked whether the pieces fit. Neither measures how easily a
            first-time player will notice the clue.
          </p>
        </div>
        <figure class="rounded-[8px] border border-border bg-card p-4 shadow-none">
          <h3>Where the first 1,040 findings came from</h3>
          <p class="pt-1 pb-2 text-xs text-muted-foreground">Balance audit · counts grouped by topic · scale 0–500</p>
          {#each findings as finding (finding.label)}
            <div class="mt-2">
              <div class="flex justify-between gap-2"><span>{finding.label}</span><strong>{finding.count}</strong></div>
              <div class="mt-1 h-2 rounded-full bg-muted">
                <div class="h-full rounded-full bg-amber-500" style:width={finding.count / 5 + '%'}></div>
              </div>
            </div>
          {/each}
          <figcaption class="mt-4">
            Nearly seven in ten findings concerned finding or training a Pokémon. A single species can appear in several
            seasons or methods, each counted separately. The audit now tracks 216 answers across 62 milestones. Its
            regression test requires zero unresolved findings.
          </figcaption>
        </figure>
        <div class="decisions col-span-full">
          <h3 class="col-span-full">Three decisions behind those numbers</h3>
          <p>
            <strong>Change the game.</strong> We raised 99 catch-rate entries to 60 and redistributed rare encounters. We
            also added Protector and Whipped Dream in Driftveil so the right evolution item could arrive in time.
          </p>
          <p>
            <strong>Change the calculation.</strong> A Gabite you’ve trained for several badges doesn’t start from scratch
            outside the next Gym. For 24 answers we carried earned levels forward, respecting each cap along the way.
          </p>
          <p>
            <strong>Keep the exception.</strong> A cave with only one Pokémon family usually deserves another look. At the
            Ruins of Alph, filling out the encounter table would spoil the Unown puzzle. We kept that pool pure and documented
            why.
          </p>
        </div>
        {@render notes(copy.review, reviewNotes)}
      </section>
      <nav
        id="methodology-sources"
        aria-label="Research sources"
        class="scroll-mt-[calc(var(--topbar-h)+16px)] grid gap-4 text-sm sm:grid-cols-2"
      >
        <h2 class="col-span-full">Explore the evidence</h2>
        {#each sourceGroups as group (group.title)}
          <div class="sources self-start">
            <h3>{group.title}</h3>
            {#each group.links as source (source[1])}
              <Button
                variant="ghost"
                size="default"
                class="h-auto min-h-10 w-full justify-between rounded-none border-0 border-b border-solid border-border px-2 py-2 text-xs no-underline last:border-b-0"
                href={repo + source[1]}
                target="_blank"
                rel="noopener noreferrer"
              >
                <span class="flex items-center gap-2">
                  <span
                    aria-hidden="true"
                    class={[
                      'size-4 shrink-0 text-muted-foreground',
                      source[1].endsWith('.md')
                        ? 'icon-[lucide--file-text]'
                        : source[1].endsWith('.json')
                          ? 'icon-[lucide--database]'
                          : 'icon-[lucide--code-xml]',
                    ]}
                  ></span>
                  {source[0]}
                </span><span
                  aria-hidden="true"
                  class="icon-[lucide--arrow-up-right] size-4 shrink-0 text-muted-foreground"
                ></span>
              </Button>
            {/each}
          </div>
        {/each}
      </nav>
    </div>
  </div>
</article>

<style>
  /* One type scale for the page, including the embedded charts. */
  article {
    --method-label: 0.8125rem;
    --method-control: 0.875rem;
  }
  article :global(h2) {
    margin: 0;
    display: flex;
    align-items: center;
    gap: 12px;
    grid-column: 1/-1;
    text-wrap: balance;
    font-size: 1.25rem;
    line-height: 1.25;
    font-weight: 800;
    letter-spacing: -0.025em;
  }
  article :global(h3),
  article :global(h4) {
    margin: 0;
    font-size: 1rem;
    font-weight: 700;
    line-height: 1.375;
  }
  article :global(h3) {
    font-size: 1.0625rem;
    letter-spacing: -0.015em;
  }
  @media (min-width: 40rem) {
    article :global(h2) {
      font-size: 1.5rem;
    }
    article :global(h3) {
      font-size: 1.125rem;
    }
  }
  article :global(footer),
  article :global(figcaption:not(.chart-intro)),
  article :global(small) {
    color: var(--muted);
    font-size: var(--method-label);
    line-height: 1.55;
  }
  article :global(footer h3) {
    font-size: var(--method-control);
    letter-spacing: normal;
    color: var(--ink);
  }
  article :global(figure) {
    font-variant-numeric: tabular-nums;
  }

  .book {
    display: grid;
    grid-template-columns: 210px minmax(0, 1fr);
    gap: 32px;
    align-items: start;
  }
  .chapters {
    min-width: 0;
    counter-reset: chapter;
  }
  .chapters > :global(section),
  .chapters > nav {
    counter-increment: chapter;
    padding: 28px 0;
    border-top: 1px solid var(--line);
    scroll-margin-top: var(--topbar-h);
  }
  .chapters > :global(section:first-child) {
    padding-top: 8px;
    border-top: 0;
  }
  article :global(h2)::before {
    content: counter(chapter, decimal-leading-zero);
    display: grid;
    place-items: center;
    flex: none;
    width: 2.125rem;
    height: 2.125rem;
    font-size: 0.875rem;
    line-height: 1;
    letter-spacing: 0;
    font-variant-numeric: tabular-nums;
    border-radius: 6px;
    background: var(--primary);
    color: var(--primary-foreground);
  }
  article :global(figure),
  article :global(.bg-card.border) {
    box-shadow: none;
  }
  article :global(footer strong) {
    color: var(--foreground);
  }
  .study-notes {
    padding-top: 16px;
  }
  .field-note {
    padding: 12px 14px;
    border-radius: 0 6px 6px 0;
    background: var(--surface-elevated);
    border: 1px solid var(--border);
    border-left: 3px solid var(--info-fg);
    font-size: 0.875rem;
    line-height: 1.55;
  }
  .field-note strong {
    display: block;
    margin-bottom: 4px;
  }
  .totals strong {
    font-variant-numeric: tabular-nums;
  }
  .law-search,
  .law-search label {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .law-search {
    margin: 16px 0;
    justify-content: space-between;
    font-size: var(--method-label);
    color: var(--muted);
  }
  .law-search label {
    background: var(--card);
    padding: 8px 12px;
    border: 1px solid var(--border);
    border-radius: 6px;
    flex: 1;
    max-width: 440px;
    min-width: 0;
  }
  .law-search label:focus-within {
    outline: 2px solid var(--ring);
  }
  .law-search input {
    width: 100%;
    padding: 0;
    border: 0;
    background: none;
    font: inherit;
    font-size: 0.875rem;
    color: var(--ink);
    outline: none;
  }
  .decisions {
    display: grid;
    gap: 14px;
    grid-template-columns: repeat(3, 1fr);
  }
  .decisions p {
    padding-left: 14px;
    border-left: 2px solid var(--line);
    font-size: 0.875rem;
  }
  .decisions strong {
    display: block;
    margin-bottom: 4px;
  }
  .sources {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 16px;
  }
  .sources h3 {
    padding: 0 8px 8px;
  }
  @media (max-width: 1179px) {
    .book {
      grid-template-columns: minmax(0, 1fr);
      gap: 0;
    }
    .chapters > :global(section),
    .chapters > nav {
      padding: 60px 0 16px;
      margin-top: -16px;
      border-top: 0;
    }
    .chapters > :global(section:first-child) {
      padding-top: 60px;
      margin-top: -46px;
    }
  }
  @media (max-width: 740px) {
    .decisions {
      grid-template-columns: 1fr;
    }
    .law-search {
      flex-wrap: wrap;
    }
    .law-search label {
      flex-basis: 240px;
    }
  }
</style>
