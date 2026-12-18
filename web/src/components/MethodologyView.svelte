<script lang="ts">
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
  } from '$lib/methodology';

  import { audits, doctrine, trials } from '$lib/methodology-testing';

  const sections = [
    { label: 'Research', icon: 'icon-[lucide--microscope]' },
    { label: 'Balance', icon: 'icon-[lucide--scale]' },
    { label: 'Odds', icon: 'icon-[lucide--dices]' },
    { label: 'Laws', icon: 'icon-[lucide--book-open]' },
    { label: 'Testing', icon: 'icon-[lucide--shield-check]' },
    { label: 'Battle AI', icon: 'icon-[lucide--brain-circuit]' },
    { label: 'Review', icon: 'icon-[lucide--list-checks]' },
    { label: 'Sources', icon: 'icon-[lucide--library]' },
  ];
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
  const oddsNotes = [copy.neither, copy.one, copy.both];
  const fullChance = firstEncounterChance(roxieAreas.map((area) => area.chance));
  let metric = $state<(typeof metrics)[number]>(metrics[0]);
  let available = $state(roxieAreas.map(() => true));
  const rolls = $derived(roxieAreas.filter((_, i) => available[i]).map((area) => area.chance));
  const chance = $derived(firstEncounterChance(rolls));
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

{#snippet notes(title: string, entries: [string, string, string][])}
  <div class="col-span-full min-w-0">
    <h3 class="pb-3 text-lg font-extrabold">{title}</h3>
    <Accordion.Root type="multiple" class="overflow-hidden rounded-xl border border-solid border-border bg-card">
      {#each entries as [question, example, result] (question)}
        <Accordion.Item value={question} class="border-0 border-solid border-border data-open:bg-sky-500/5">
          <Accordion.Trigger
            class="min-h-13 cursor-pointer items-center gap-2 rounded-none bg-transparent px-4 py-3 font-bold leading-snug text-foreground hover:bg-muted hover:no-underline focus-visible:ring-inset"
          >
            {question}
          </Accordion.Trigger>
          <Accordion.Content class="grid gap-3 px-4 pb-5 text-[15px] leading-relaxed">
            <p>{example}</p>
            <p>{result}</p>
          </Accordion.Content>
        </Accordion.Item>
      {/each}
    </Accordion.Root>
  </div>
{/snippet}

<article
  id="vol-methodology"
  class="mx-auto flex w-full max-w-[1120px] flex-col gap-7 px-3.5 pt-4 pb-10 text-[15px] leading-[1.6] text-foreground sm:gap-9 sm:px-6 sm:pt-6 [&_figure]:m-0 [&_figure]:min-w-0 [&_figure]:self-start [&_figure]:border-solid [&_figure]:p-4 [&_figure]:sm:p-6 [&_h2]:m-0 [&_h2]:leading-tight [&_h2]:tracking-tight [&_h3]:m-0 [&_h3]:leading-snug [&_p]:my-0 [&_section]:min-w-0"
>
  <header class="overflow-hidden rounded-2xl border border-solid border-border bg-card">
    <div class="bg-linear-to-br from-amber-400/15 via-transparent to-transparent p-4 sm:p-6">
      <div class="text-[10px] font-extrabold uppercase tracking-[.13em] text-amber-800 dark:text-amber-400">
        Boundless Black 2 Redux · Design notes
      </div>
      <h1 class="mt-1 mb-0 text-[clamp(23px,6.7vw,32px)] font-black leading-tight tracking-tight">Redux Methodology</h1>
      <p class="max-w-3xl pt-2 text-[15px] leading-relaxed sm:text-base">
        If you lose to Cheren, can you walk back to Floccesy Ranch with a better idea? That was our most important test.
        We wanted you to recognize what beat you, find several ways around it and keep a place for a favorite Pokémon.
      </p>
      <p class="max-w-3xl pt-3 text-sm leading-relaxed text-muted-foreground">{copy.primer}</p>
    </div>
    <nav
      aria-label="Methodology sections"
      class="grid grid-cols-4 lg:grid-cols-8 border-0 border-t border-solid border-border"
    >
      {#each sections as section (section.label)}
        <Button
          variant="ghost"
          size="auto"
          class="min-h-15 min-w-0 flex-col gap-1 rounded-none border-0 px-0.5 py-2 text-center text-[11px] font-bold text-foreground! no-underline! active:bg-muted sm:flex-row sm:gap-2 sm:text-sm [overflow-wrap:anywhere]"
          href={'/methodology#methodology-' + section.label.toLowerCase().replace(' ', '-')}
        >
          <span aria-hidden="true" class={[section.icon, 'size-4.5 text-amber-700 dark:text-amber-400']}></span>
          {section.label}
        </Button>
      {/each}
    </nav>
  </header>

  <section id="methodology-research" class="grid scroll-mt-[calc(var(--topbar-h)+16px)] gap-5 lg:grid-cols-2">
    <div class="flex min-w-0 flex-col gap-3">
      <h2 class="border-0 border-l-4 border-solid border-amber-400 pl-3 text-[20px] font-extrabold sm:text-2xl">
        01 · What makes a boss feel different?
      </h2>
      <p>
        We started with a comparison of 21 ROM hacks across eight generations. We read creators’ release notes and
        scripts for intent, then checked the actual teams. We also followed up on player observations. One tip about
        Heartfelt Gold led us to check how long a player might carry a Mega Stone before its partner could evolve. You
        can find Staraptite early, but Staravia evolves at level 34. The cap rises from 29 to 34 only after Whitney.
      </p>
      <div
        class="grid grid-cols-2 gap-px overflow-hidden rounded-xl border border-solid border-border bg-border tabular-nums"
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
        We put ROM extracts, published trainer tables and damage calculator sets into a shared SQLite database. Each
        team slot kept its level, moves and item. We compared species and moves to the original games and recorded where
        a player could get a move, including machines, tutors and breeding.
      </p>
    </div>
    <figure class="rounded-xl border border-border bg-card p-4 shadow-sm">
      <h3 class="text-base font-extrabold">Inside 2,140 milestone teams</h3>
      <p class="pt-1 pb-3 text-[13px] text-muted-foreground">Share of battles in each group · 0 to 100%</p>
      <p class="pb-4 text-sm leading-relaxed">{copy.vocabulary}</p>
      <div class="mb-4 grid grid-cols-3 gap-0.5 rounded-xl bg-muted p-1">
        {#each metrics as option (option.key)}
          <Button
            size="auto"
            class={[
              'min-h-10 min-w-0 rounded-lg px-1 py-2 text-center text-xs font-bold leading-tight [overflow-wrap:anywhere]',
              metric.key === option.key ? 'shadow-sm' : 'bg-transparent text-foreground',
            ]}
            variant={metric.key === option.key ? 'default' : 'ghost'}
            aria-pressed={metric.key === option.key}
            onclick={() => (metric = option)}
          >
            {option.label}
          </Button>
        {/each}
      </div>
      <div aria-live="polite" class="flex min-w-0 flex-col gap-3">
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
        <p class="rounded-lg bg-sky-500/10 p-3 leading-relaxed">
          {@render stableNote(metricNotes, metricNotes.indexOf(metric.note))}
        </p>
      </div>
      <figcaption class="mt-3 border-t border-border pt-3 text-[13px] leading-relaxed text-muted-foreground">
        This comparison uses a subset of the study. We counted the first slot as the lead and the last as the ace. A
        matching move counted once per Pokémon, even if it carried two. These figures measure team design. They can’t
        tell us which moves the AI used or how often players won.
      </figcaption>
    </figure>
    {@render notes(copy.research, researchNotes)}
  </section>

  <section id="methodology-balance" class="flex scroll-mt-[calc(var(--topbar-h)+16px)] flex-col gap-3">
    <h2 class="border-0 border-l-4 border-solid border-amber-400 pl-3 text-[20px] font-extrabold sm:text-2xl">
      02 · Building backward from Cheren
    </h2>
    <p class="max-w-3xl">
      We planned 62 major encounters this way. First we wrote down what the boss should teach. Then we walked backward
      through everything a player could catch, learn, buy or earn between the last milestone and this one.
    </p>
    <div class="grid gap-px overflow-hidden rounded-xl border border-solid border-border bg-border md:grid-cols-3">
      {#each [['Teach', 'Work Up raises both attacking stats. Give Cheren a free turn and an ordinary Normal attack suddenly hurts. Earlier trainers introduce the danger while the stakes are lower.'], ['Equip', 'At the Normal cap of 13, Rookidee can already know Taunt from level 11. Mareep can slow an opponent with Thunder Wave or undo a physical Attack boost with Growl. Machop can hit Patrat with Karate Chop.'], ['Test', 'Do you stop Work Up, soften the next hit or attack immediately? On Challenge, Aipom’s Fake Out can cost you a turn. Riolu can punish a physical hit with Counter, but only if it survives.']] as step, index (step[0])}
        <div class="bg-card p-4 text-sm leading-relaxed">
          <h3 class="flex items-center gap-2 pb-2 text-base font-extrabold">
            <span class="grid size-6 place-items-center rounded-full bg-primary text-xs text-primary-foreground">
              {index + 1}
            </span>{step[0]}
          </h3>
          {step[1]}
        </div>
      {/each}
    </div>
    <h3 class="pt-3 text-lg font-extrabold">{copy.roster}</h3>
    <p class="max-w-3xl">{copy.preview}</p>
    <div class="grid gap-3 md:grid-cols-2">
      {#each cheren as fight (fight.mode)}
        <div
          class="grid min-w-0 overflow-hidden rounded-xl border border-solid border-border bg-card md:row-span-3 md:grid-rows-subgrid md:gap-y-0"
        >
          <h4 class="m-0 flex items-center gap-2 bg-muted px-4 py-3 text-base font-extrabold">
            <span
              aria-hidden="true"
              class={[
                'size-4',
                fight.mode === 'Normal'
                  ? 'icon-[lucide--shield] text-sky-600 dark:text-sky-400'
                  : 'icon-[lucide--flame] text-orange-600 dark:text-orange-400',
              ]}
            ></span>{fight.mode}
          </h4>
          <ol class="m-0 grid auto-rows-fr list-none p-0">
            {#each fight.team as member, i (member[0])}
              <li class="flex items-start gap-3 border-0 border-b border-solid border-border px-4 py-3">
                <span class="pt-0.5 text-xs font-bold tabular-nums text-muted-foreground">
                  {String(i + 1).padStart(2, '0')}
                </span>
                <div class="min-w-0 flex-1">
                  <div class="flex flex-wrap items-baseline justify-between gap-1">
                    <b>{member[0]}</b>
                    {#if member[2]}<span class="text-xs font-semibold text-amber-800 dark:text-amber-400">
                        {member[2]}
                      </span>{/if}
                  </div>
                  <p class="pt-1 text-[13px] leading-relaxed text-muted-foreground">{member[1]}</p>
                </div>
              </li>
            {/each}
          </ol>
          <p class="bg-amber-500/5 p-4 text-sm leading-relaxed">{fight.takeaway}</p>
        </div>
      {/each}
    </div>
    <p class="max-w-3xl">
      We graded the cost of getting ready on a five-step scale. Free gifts and main-path finds are Tier 1. A short
      detour or a shop purchase up to ₽10,000 can qualify for Tier 2. Expensive backtracking, grinding for Battle Points
      and postgame rewards sit higher. We look for three independent answers in those first two tiers. Two builds that
      both need your only evolution item compete for the same resource.
    </p>
    <figure class="rounded-xl border border-border bg-card p-4">
      <h3 class="text-base font-extrabold">How often does a regular opponent hold an item?</h3>
      <p class="text-sm text-muted-foreground">Active route trainer records · each bar ends at our 15% limit</p>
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
        Johto teams are smaller on average, yet a larger share of their Pokémon carry items. Checking both numbers by
        region helps us spot a tiring stretch that a single game-wide average could hide.
      </figcaption>
    </figure>
  </section>

  <section id="methodology-odds" class="grid scroll-mt-[calc(var(--topbar-h)+16px)] gap-5 lg:grid-cols-2">
    <div class="flex min-w-0 flex-col gap-3">
      <h2 class="border-0 border-l-4 border-solid border-amber-400 pl-3 text-[20px] font-extrabold sm:text-2xl">
        03 · {copy.odds}
      </h2>
      <p>{copy.story}</p>
      <figure class="w-full rounded-xl border border-border bg-card">
        <h3 class="text-base font-extrabold">{copy.coverage}</h3>
        <p class="pt-1 pb-2 text-sm text-muted-foreground">{copy.distribution}</p>
        {#each answerCounts as row (row.answers)}
          <div class="mt-2 grid grid-cols-[auto_1fr_2ch] items-center gap-3 text-sm tabular-nums">
            <span>{row.answers} {copy.unit}</span>
            <div class="h-2.5 overflow-hidden rounded-full bg-muted">
              <div class="h-full rounded-full bg-sky-500" style:width={(row.battles / 62) * 100 + '%'}></div>
            </div>
            <b class="text-right">{row.battles}</b>
          </div>
        {/each}
        <figcaption class="pt-4 text-sm leading-relaxed">{copy.meaning}</figcaption>
      </figure>
    </div>
    <figure class="rounded-xl border border-border bg-card">
      <p class="pb-3 text-sm font-semibold">{copy.prompt}</p>
      {#each roxieAreas as area, i (area.name)}
        <Button
          variant="ghost"
          size="auto"
          aria-pressed={available[i]}
          onclick={() => (available[i] = !available[i])}
          class="mb-2 flex w-full items-center justify-start gap-3 whitespace-normal rounded-xl border border-solid border-border bg-transparent p-3 text-left text-foreground aria-pressed:border-teal-600 aria-pressed:bg-teal-500/10"
        >
          <span
            aria-hidden="true"
            class={[
              'size-5 shrink-0',
              available[i] ? 'icon-[lucide--square-check] text-teal-700 dark:text-teal-400' : 'icon-[lucide--square]',
            ]}
          ></span>
          <span class="min-w-0 flex-1">
            <b class="block">{area.name}</b><span class="block pt-1 text-xs leading-relaxed text-muted-foreground">
              {area.options}
            </span>
          </span>
          <strong>{area.chance}%</strong>
        </Button>
      {/each}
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
          <div class="h-full rounded-full bg-teal-500 motion-safe:transition-[width]" style:width={chance + '%'}></div>
        </div>
        <p class="text-sm leading-relaxed">{@render stableNote(oddsNotes, rolls.length)}</p>
      </div>
      <figcaption
        class="mt-3 border-0 border-t border-solid border-border pt-3 text-[13px] leading-relaxed text-muted-foreground"
      >
        {copy.limit}
      </figcaption>
    </figure>
    {@render notes(copy.cases, fieldNotes)}
  </section>

  <section id="methodology-laws" class="scroll-mt-[calc(var(--topbar-h)+16px)]">
    <h2 class="border-0 border-l-4 border-solid border-amber-400 pl-3 text-[20px] font-extrabold sm:text-2xl">
      04 · The 13 laws of Redux
    </h2>
    <p class="max-w-3xl pt-3 pb-4">
      The comparisons gave us ideas. We chose the limits ourselves. Some laws guide how we write a fight. Others have
      checks that can stop a build. Open any law to see what it changes.
    </p>
    <Accordion.Root type="multiple" class="overflow-hidden rounded-xl border border-solid border-border bg-card">
      {#each laws as law, index (law.title)}
        <Accordion.Item
          value={'law-' + (index + 1)}
          class="border-0 border-solid border-border data-open:bg-amber-500/5"
        >
          <Accordion.Trigger
            class="min-h-14 cursor-pointer items-center gap-3 rounded-none bg-transparent px-3 py-3 font-bold leading-snug text-foreground hover:bg-muted hover:no-underline focus-visible:ring-inset sm:px-5"
          >
            <span
              class="grid size-8 shrink-0 place-items-center rounded-lg bg-muted text-xs font-extrabold tabular-nums group-aria-expanded/accordion-trigger:bg-primary group-aria-expanded/accordion-trigger:text-primary-foreground"
            >
              {String(index + 1).padStart(2, '0')}
            </span>
            <span class="flex-1">{law.title}</span>
          </Accordion.Trigger>
          <Accordion.Content class="pr-4 pb-4 pl-4 text-[14px] leading-relaxed sm:pr-12 sm:pl-16 sm:text-[15px]">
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
    <h2 class="border-0 border-l-4 border-solid border-amber-400 pl-3 text-[20px] font-extrabold sm:text-2xl">
      {doctrine.heading}
    </h2>
    <p class="max-w-3xl">{doctrine.intro}</p>
    <div class="grid gap-2 sm:grid-cols-3">
      {#each doctrine.outcomes as [title, body], i (title)}
        <div class="rounded-xl border border-solid border-border bg-card p-4">
          <h3 class="flex items-center gap-2 pb-2 text-base font-bold">
            <span
              aria-hidden="true"
              class={[
                'size-5 shrink-0',
                [
                  'icon-[lucide--circle-x] text-rose-500',
                  'icon-[lucide--search] text-amber-500',
                  'icon-[lucide--notebook-pen] text-sky-500',
                ][i],
              ]}
            ></span>{title}
          </h3>
          <p class="text-sm leading-relaxed">{body}</p>
        </div>
      {/each}
    </div>
    <figure class="grid gap-4 rounded-xl border border-border bg-card lg:grid-cols-2 lg:gap-8">
      <figcaption class="grid content-start gap-2">
        <h3 class="text-lg font-extrabold">{doctrine.chart}</h3>
        <p>{doctrine.caption}</p>
        <p class="text-sm text-muted-foreground">{doctrine.takeaway}</p>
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
      <h3 class="text-lg font-extrabold">{doctrine.audit}</h3>
      <p class="max-w-3xl pt-2 pb-3">{doctrine.scope}</p>
      <Accordion.Root type="multiple" class="overflow-hidden rounded-xl border border-solid border-border bg-card">
        {#each audits as group (group.title)}
          <Accordion.Item value={group.title} class="border-0 border-solid border-border data-open:bg-amber-500/5">
            <Accordion.Trigger
              class="min-h-14 cursor-pointer items-center gap-2 rounded-none bg-transparent px-4 py-3 font-bold leading-snug text-foreground hover:bg-muted hover:no-underline focus-visible:ring-inset"
            >
              {group.title}
            </Accordion.Trigger>
            <Accordion.Content class="grid gap-4 px-4 pb-5 text-[15px] leading-relaxed">
              {#each group.rows as [id, name, count, detail] (id)}
                <div class="grid gap-1">
                  <h4 class="m-0 flex items-center gap-2 text-sm font-bold">
                    <span class="rounded bg-muted px-2 py-1 font-mono text-xs">{id}</span>{name}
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
    <div class="grid content-start gap-3">
      <h2 class="border-0 border-l-4 border-solid border-amber-400 pl-3 text-[20px] font-extrabold sm:text-2xl">
        05 · {copy.mode}
      </h2>
      <p>{copy.distinction}</p>
      <dl class="m-0 grid gap-px overflow-hidden rounded-xl border border-solid border-border bg-border">
        {#each forecast as [mode, rule] (mode)}
          <div class="bg-card p-4 text-sm leading-relaxed">
            <dt class="font-extrabold">{mode}</dt>
            <dd class="m-0 pt-1">{rule}</dd>
          </div>
        {/each}
      </dl>
      <p>{copy.prediction}</p>
    </div>
    <figure class="rounded-xl border border-border bg-card">
      <h3 class="text-lg font-extrabold">{copy.speed}</h3>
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
      <figcaption class="mt-4 rounded-lg bg-amber-500/10 p-3 text-sm leading-relaxed">{copy.priority}</figcaption>
    </figure>
  </section>
  <section id="methodology-review" class="grid scroll-mt-[calc(var(--topbar-h)+16px)] gap-5 lg:grid-cols-2">
    <div class="flex min-w-0 flex-col gap-3">
      <h2 class="border-0 border-l-4 border-solid border-amber-400 pl-3 text-[20px] font-extrabold sm:text-2xl">
        06 · What changed after review?
      </h2>
      <p>
        <strong>50+ rounds of AI feedback</strong>
      </p>
      <p>
        We used GPT 6.1 Sol, GPT 6.3 Astra, Claude and Gemini Neon 4 to challenge our balance decisions. The useful
        question was specific. If a player misses a rare encounter, spends a stone or loses a teammate, which answers
        still work?
      </p>
      <ol class="m-0 list-decimal space-y-3 pl-5 marker:font-black marker:text-amber-700 dark:marker:text-amber-400">
        <li>
          <b>Question a claim.</b> Take a suggested counter and try to break it. Does the move arrive one level too late?
          Does the encounter disappear in winter?
        </li>
        <li>
          <b>Reconstruct the player’s options.</b> Apply the edits to the base game tables in memory. Check encounter method,
          season, level cap, evolution, move compatibility and money together.
        </li>
        <li>
          <b>Decide what needs fixing.</b> We changed the game when a tool was missing, corrected estimates when they ignored
          earlier progress and recorded exceptions when the design deserved one.
        </li>
        <li>
          <b>Run the checks again.</b> Revisit other fights that share the same move or item. Test the checker too. Giving
          Roselia a fictional attack should bring the finding back.
        </li>
      </ol>
      <p>
        Model feedback gave us leads. The audit checked whether the pieces fit. Neither measures how easily a first-time
        player will notice the clue.
      </p>
    </div>
    <figure class="rounded-xl border border-border bg-card p-4 shadow-sm">
      <h3 class="text-base font-extrabold">Where the first 1,040 findings came from</h3>
      <p class="pt-1 pb-2 text-[13px] text-muted-foreground">Balance audit · counts grouped by topic · scale 0–500</p>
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
        seasons or methods, each counted separately. The audit tracked 214 answers across 62 milestones. Its regression
        test requires zero unresolved findings.
      </figcaption>
    </figure>
    {@render notes(copy.review, reviewNotes)}
  </section>
  <div class="flex flex-col gap-3 rounded-xl bg-muted p-4 sm:p-6">
    <h3 class="text-base font-black">Three decisions behind those numbers</h3>
    <p>
      <strong>Change the game.</strong> We raised 99 catch-rate entries to 60 and redistributed rare encounters. We also added
      Protector and Whipped Dream in Driftveil so the right evolution item could arrive in time.
    </p>
    <p>
      <strong>Change the calculation.</strong> A Gabite you’ve trained for several badges doesn’t start from scratch outside
      the next Gym. For 24 answers we carried earned levels forward, respecting each cap along the way.
    </p>
    <p>
      <strong>Keep the exception.</strong> A cave with only one Pokémon family usually deserves another look. At the Ruins
      of Alph, filling out the encounter table would spoil the Unown puzzle. We kept that pool pure and documented why.
    </p>
  </div>
  <nav
    id="methodology-sources"
    aria-label="Research sources"
    class="scroll-mt-[calc(var(--topbar-h)+16px)] grid grid-cols-2 gap-2 text-sm sm:grid-cols-3"
  >
    <strong class="col-span-full pb-1 text-base">Explore the evidence</strong>
    {#each [['Study and laws', 'docs/REDUX_PHILOSOPHY.md'], ['Data collection', 'research/README.md'], ['Boss analysis', 'research/deep_analysis.py'], ['Trainer records', 'data/redux/trainers_routes.json'], ['Balance audit', 'docs/legacy_research/BALANCE_AUDIT.md'], ['Validation rules', 'tools/validate_redux.py'], [copy.links[0], 'data/redux/curriculum.json'], [copy.links[1], 'data/redux/trainers_unova.json'], [copy.links[2], 'docs/legacy_research/BATTLE_AI_PLAYER_FAQ.md'], [copy.links[3], 'data/redux/development_windows.json'], [copy.links[4], 'tools/redux_preparation.py'], [copy.links[5], 'tools/redux_balance.py'], ...doctrine.links] as source (source[1])}
      <a
        class="flex min-h-12 items-center justify-between gap-2 rounded-lg border border-solid border-border bg-card px-3 py-2 text-[13px] font-semibold text-foreground! no-underline! hover:bg-muted"
        href={repo + source[1]}
        target="_blank"
        rel="noopener noreferrer"
      >
        {source[0]}<span aria-hidden="true" class="icon-[lucide--arrow-up-right] size-4 shrink-0 text-muted-foreground"
        ></span>
      </a>
    {/each}
  </nav>
</article>
