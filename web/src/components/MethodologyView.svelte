<script lang="ts">
  import { REPOSITORY_URL } from '$lib/repository';
  import DividedGrid from '$lib/components/layout/DividedGrid.svelte';
  import DirectoryLink from '$lib/components/layout/DirectoryLink.svelte';
  import SearchField from '$lib/components/layout/SearchField.svelte';
  import { Effect } from 'effect';
  import { parallel } from '$lib/tasks';
  import { loadCore, loadDexIndex } from '$lib/data';
  import { loadSpritePack } from '$lib/assets';
  import { methodologyAssets, provideMethodologyAssets } from '$lib/methodology-assets';
  import EffectTask from './EffectTask.svelte';
  import MethodologyHeader from './MethodologyHeader.svelte';
  import MethodologyIndex from './MethodologyIndex.svelte';
  import MethodologyGoals from './MethodologyGoals.svelte';
  import MethodologyCompare from './MethodologyCompare.svelte';
  import MethodologyCampaign from './MethodologyCampaign.svelte';
  import MethodologyDesign from './MethodologyDesign.svelte';
  import MethodologyProof from './MethodologyProof.svelte';
  import * as Accordion from '$lib/components/ui/accordion';
  import { Button } from '$lib/components/ui/button';
  import { findings, guideCopy as copy, guideHonestyChecks, laws, reviewNotes } from '$lib/methodology';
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
        return [law.domain, law.title, law.summary, law.example, law.check, ...law.tests]
          .join(' ')
          .toLowerCase()
          .includes(query);
      }),
  );

  const totalFindings = findings.reduce((sum, item) => sum + item.count, 0);
  const findingColors = [
    'bg-amber-500',
    'bg-sky-500',
    'bg-teal-500',
    'bg-indigo-500',
    'bg-emerald-500',
    'bg-rose-500',
    'bg-slate-500',
  ] as const;

  const sources = [
    ['Study and laws', 'docs/unwritten/reference/DESIGN_PHILOSOPHY.md'],
    ['Data collection', 'research/README.md'],
    ['Boss analysis', 'research/scripts/deep_analysis.py'],
    ['ROM hack matrices', 'docs/unwritten/reference/DIFFICULTY_ANATOMY.md'],
    ['Comparison definitions', 'research/scripts/analyze_difficulty.py'],
    ['Chart calculations', 'tools/guide/methodology_data.py'],
    ['Type and stat changes', 'docs/unwritten/reference/POKEMON_CHANGES.md'],
    ['Moves and learnsets', 'docs/unwritten/reference/MOVE_AND_LEARNSET_CHANGES.md'],
    ['Encounter tables', 'data/unwritten/base/encounters.json'],
    ['Trainer records', 'data/unwritten/base/trainers_routes.json'],
    ['Balance audit', 'docs/unwritten/reference/BALANCE_AUDIT.md'],
    ['Validation rules', 'tools/unwritten/validate_base.py'],
    [copy.links[0], 'data/unwritten/base/curriculum.json'],
    [copy.links[1], 'data/unwritten/base/trainers_unova.json'],
    [copy.links[2], 'docs/unwritten/reference/BATTLE_AI_PLAYER_FAQ.md'],
    [copy.links[3], 'data/unwritten/base/development_windows.json'],
    [copy.links[4], 'tools/unwritten/base_preparation.py'],
    [copy.links[5], 'tools/unwritten/base_balance.py'],
    ...doctrine.links,
  ] as const;
  const sourceGroups = [
    { title: 'Research & design', links: sources.slice(0, 6) },
    { title: 'Game data', links: sources.slice(6, 12) },
    { title: 'Battle planning', links: sources.slice(12, 18) },
    { title: 'Verification', links: sources.slice(18) },
  ];
  const repo = `${REPOSITORY_URL}/blob/main/`;
</script>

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
  class="flex w-full flex-col text-[14px] leading-[1.62] text-muted-foreground [&_figure]:m-0 [&_figure]:min-w-0 [&_figure]:self-start [&_figure]:border-solid [&_figure]:p-4 [&_figure]:sm:p-5 [&_p]:my-0 [&_section]:min-w-0"
>
  <MethodologyHeader />
  <div class="mx-auto w-full max-w-[1280px] px-3.5 pt-5 pb-12 sm:px-6 sm:pt-7">
    <div class="book">
      <MethodologyIndex />
      <div class="chapters">
        <MethodologyGoals />
        <MethodologyCampaign />
        <MethodologyDesign />
        <MethodologyProof />
        <MethodologyCompare />

        <section id="methodology-laws" class="scroll-mt-[calc(var(--topbar-h)+16px)]">
          <h2>The {laws.length} rules behind Unwritten</h2>
          <p class="max-w-3xl pt-2">
            Each rule covers a decision you make as you play. Open one to see an example, how we check it and which
            changes would call for another look.
          </p>
          <div class="law-search">
            <label>
              <span class="icon-[lucide--search] size-4 shrink-0" aria-hidden="true"></span>
              <SearchField
                class="border-0 bg-transparent dark:bg-transparent p-0 shadow-none focus-visible:ring-0"
                placeholder="Number or keyword"
                label="Search design rules"
                bind:value={lawQuery}
              />
            </label>
            <span aria-live="polite">{matchingLaws.length} of {laws.length} rules</span>
          </div>
          {#if !matchingLaws.length}
            <p class="text-sm text-muted-foreground">
              No matching rules.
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
                class="border-0 border-b border-solid border-border last:border-b-0 data-open:bg-[var(--background)]/65 data-open:shadow-[inset_2px_0_0_var(--primary)]"
              >
                <Accordion.Trigger
                  class="min-h-12 cursor-pointer items-center gap-3 rounded-none bg-transparent px-3 py-3 text-[14px] leading-snug font-bold text-foreground hover:bg-[var(--surface-elevated)] hover:no-underline focus-visible:ring-inset sm:px-4"
                >
                  <span
                    class="grid h-6 min-w-7 shrink-0 place-items-center rounded-[4px] border border-border bg-[var(--surface-elevated)] font-mono text-[11px] font-bold text-muted-foreground tabular-nums group-aria-expanded/accordion-trigger:border-[color-mix(in_oklch,var(--primary)_50%,var(--border))] group-aria-expanded/accordion-trigger:bg-[color-mix(in_oklch,var(--primary)_14%,var(--surface-elevated))] group-aria-expanded/accordion-trigger:text-milestone-fg"
                  >
                    {String(index + 1).padStart(2, '0')}
                  </span>
                  <span class="flex-1 font-bold text-foreground">{law.title}</span>
                  <span
                    class="hidden shrink-0 rounded-[4px] border border-border bg-[var(--surface-elevated)] px-2 py-0.5 font-mono text-[10.5px] font-semibold text-muted-foreground sm:inline-block"
                  >
                    {law.domain}
                  </span>
                </Accordion.Trigger>
                <Accordion.Content
                  class="border-t border-border/70 px-4 pt-4 pb-5 text-[13.5px] leading-relaxed text-muted-foreground sm:px-5 sm:pl-14"
                >
                  <div class="grid gap-4">
                    <p
                      class="border-l-2 border-l-[var(--milestone-border)] pl-3.5 text-[13.5px] font-medium leading-[1.58] text-[var(--body-ink)]"
                    >
                      {law.summary}
                    </p>
                    <div class="grid gap-4 sm:grid-cols-2">
                      <div class="grid content-start gap-1.5">
                        <span
                          class="block font-mono text-[10px] font-bold tracking-[0.12em] uppercase text-milestone-fg"
                        >
                          {copy.example}
                        </span>
                        <p class="text-[13px] leading-relaxed text-muted-foreground">{law.example}</p>
                      </div>
                      <div class="grid content-start gap-1.5">
                        <span
                          class="block font-mono text-[10px] font-bold tracking-[0.12em] uppercase text-milestone-fg"
                        >
                          {copy.check}
                        </span>
                        <p class="text-[13px] leading-relaxed text-muted-foreground">{law.check}</p>
                      </div>
                    </div>
                    <ul
                      class="m-0 grid gap-2 rounded-[6px] border border-border bg-card px-4 py-3 pl-8 text-[13px] leading-relaxed text-muted-foreground marker:text-milestone-fg"
                    >
                      {#each law.tests as detail (detail)}
                        <li>{detail}</li>
                      {/each}
                    </ul>
                  </div>
                </Accordion.Content>
              </Accordion.Item>
            {/each}
          </Accordion.Root>
        </section>

        <section id="methodology-testing" class="grid scroll-mt-[calc(var(--topbar-h)+16px)] gap-5">
          <h2>What we check in the finished game</h2>
          <p class="max-w-3xl">{doctrine.intro}</p>
          <DividedGrid class="sm:grid-cols-3">
            {#each doctrine.outcomes as [title, body], i (title)}
              <div class="flex flex-col gap-2 bg-card p-4 sm:p-5">
                <div class="flex items-center justify-between gap-2">
                  <span
                    class="font-mono text-[10px] font-bold tracking-[0.12em] uppercase text-muted-foreground tabular-nums"
                  >
                    {String(i + 1).padStart(2, '0')}
                  </span>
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
                  ></span>
                </div>
                <h3 class="text-foreground">{title}</h3>
                <p class="text-[13.5px] leading-relaxed text-muted-foreground">{body}</p>
              </div>
            {/each}
          </DividedGrid>

          <div class="overflow-hidden rounded-[8px] border border-solid border-border bg-card">
            <div class="border-b border-border bg-[var(--background)]/60 px-4 py-3 sm:px-5">
              <h3 class="text-foreground">Can you follow the Guide with the team you have?</h3>
            </div>
            <DividedGrid framed={false} class="md:grid-cols-3">
              {#each guideHonestyChecks as [title, body] (title)}
                <div class="bg-card p-4 sm:p-5">
                  <h4 class="pb-1.5 text-foreground">{title}</h4>
                  <p class="text-[13.5px] leading-relaxed text-muted-foreground">{body}</p>
                </div>
              {/each}
            </DividedGrid>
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
                  <div
                    aria-hidden="true"
                    class="col-span-full h-1.5 overflow-hidden rounded-[2px] bg-[var(--surface-elevated)]"
                  >
                    <div
                      class={['h-full rounded-[2px]', i === 0 ? 'bg-sky-500' : 'bg-[var(--primary)]']}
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
                  class="border-0 border-b border-solid border-border last:border-b-0 data-open:bg-[var(--background)]/65 data-open:shadow-[inset_2px_0_0_var(--primary)]"
                >
                  <Accordion.Trigger
                    class="min-h-12 cursor-pointer items-center gap-2 rounded-none bg-transparent px-4 py-3 text-[14px] leading-snug font-bold text-foreground hover:bg-[var(--surface-elevated)] hover:no-underline focus-visible:ring-inset"
                  >
                    <span class="font-bold text-foreground">{group.title}</span>
                  </Accordion.Trigger>
                  <Accordion.Content
                    class="grid divide-y divide-border/70 border-t border-border/70 px-4 pt-1 pb-3 text-[13.5px] leading-relaxed"
                  >
                    {#each group.rows as [id, name, count, detail] (id)}
                      <div class="grid gap-1.5 py-3 first:pt-2.5 last:pb-1">
                        <h4 class="flex items-center gap-2">
                          <span
                            class="rounded-[4px] border border-[color-mix(in_oklch,var(--primary)_40%,var(--border))] bg-[color-mix(in_oklch,var(--primary)_10%,var(--surface-elevated))] px-2 py-0.5 font-mono text-[11px] font-bold text-milestone-fg"
                          >
                            {id}
                          </span>{name}
                          <span class="ml-auto font-mono text-xs text-muted-foreground tabular-nums">
                            {count.toLocaleString('en-US')}
                          </span>
                        </h4>
                        <p class="text-[13px] text-muted-foreground">{detail}</p>
                      </div>
                    {/each}
                  </Accordion.Content>
                </Accordion.Item>
              {/each}
            </Accordion.Root>
          </div>
          {@render notes(doctrine.scenarios, trials)}
        </section>

        <section id="methodology-review" class="grid scroll-mt-[calc(var(--topbar-h)+16px)] gap-5 lg:grid-cols-2">
          <h2>How we reviewed the recommendations</h2>
          <div class="flex min-w-0 flex-col gap-3">
            <p><strong>What we learned from more than 50 rounds of review</strong></p>
            <p>
              We asked GPT 6.1 Sol, GPT 6.3 Astra, Claude and Gemini Neon 4 to look independently for mistakes in the
              game data and battle rules. A common problem was that a recommendation worked in isolation but depended on
              an item you might already have used. Here is how we investigated those reports.
            </p>
            <ol
              class="m-0 list-decimal space-y-3 pl-5 marker:font-black marker:text-amber-700 dark:marker:text-amber-400"
            >
              <li>
                <b>Identify the assumption.</b> If a plan requires an evolution stone, find out how many copies you can obtain
                before the fight.
              </li>
              <li>
                <b>Retrace the journey.</b> Check the routes you can reach, the rewards you have earned and the items you
                have already spent.
              </li>
              <li>
                <b>Find the cause.</b> Sometimes the game needs another source for the stone. In other cases, the calculation
                missed a shop that already sells it.
              </li>
              <li>
                <b>Test the correction.</b> Remove the last available stone from a test copy. The check should now flag the
                evolution as impossible before that battle.
              </li>
            </ol>
            <p>
              These checks can establish whether you can obtain an item in time. We still need players to tell us
              whether they noticed the clues that would lead them to it.
            </p>
          </div>

          <figure class="grid gap-0 overflow-hidden rounded-[8px] border border-border bg-card p-0! shadow-none">
            <div class="border-b border-border bg-[var(--surface-elevated)] px-4 py-2.5">
              <h3>Where the first {totalFindings.toLocaleString('en-US')} findings came from</h3>
              <p class="pt-0.5 text-xs text-muted-foreground">
                The chart groups the issues we found in the first review. We resolved or documented each one before
                repeating the checks.
              </p>
            </div>
            <div class="grid gap-3 p-4">
              <div
                class="flex h-3 w-full overflow-hidden rounded-[2px] bg-[var(--surface-elevated)]"
                role="img"
                aria-label="Proportional breakdown of 1,040 initial audit findings led by recruitment at 498 and training at 216."
              >
                {#each findings as finding, i (finding.label)}
                  <div
                    class={[findingColors[i % findingColors.length], 'h-full border-r border-card last:border-r-0']}
                    style:width={(100 * finding.count) / totalFindings + '%'}
                    title="{finding.label}: {finding.count}"
                  ></div>
                {/each}
              </div>
              <ul class="m-0 grid list-none gap-2 p-0 text-sm tabular-nums">
                {#each findings as finding, i (finding.label)}
                  <li class="flex items-center justify-between gap-2">
                    <span class="flex items-center gap-2">
                      <span
                        aria-hidden="true"
                        class={['size-2.5 shrink-0 rounded-[2px]', findingColors[i % findingColors.length]]}
                      ></span>
                      <span>{finding.label}</span>
                    </span>
                    <span class="font-mono text-xs font-bold text-foreground">
                      {finding.count}
                      <small class="font-normal">({((100 * finding.count) / totalFindings).toFixed(1)}%)</small>
                    </span>
                  </li>
                {/each}
              </ul>
            </div>
            <figcaption class="border-t border-border bg-[var(--background)]/55 px-4 py-2.5">
              Nearly seven in ten issues involved catching or training a Pokémon. We now check 216 recommendations
              across 62 major battles and investigate any new problems before accepting a change.
            </figcaption>
          </figure>

          <div class="col-span-full overflow-hidden rounded-[8px] border border-solid border-border bg-card">
            <div class="border-b border-border bg-[var(--background)]/60 px-4 py-3 sm:px-5">
              <h3 class="text-foreground">What changed after the review?</h3>
            </div>
            <DividedGrid framed={false} class="md:grid-cols-3">
              <p class="bg-card p-4 text-[13.5px] leading-relaxed text-muted-foreground sm:p-5">
                <strong class="block pb-1.5 text-foreground">Making a catch easier</strong> We raised 99 catch rates to 60
                and made rare encounters easier to find. We also added the Protector and Whipped Dream to Driftveil so you
                can evolve Rhydon and Swirlix earlier.
              </p>
              <p class="bg-card p-4 text-[13.5px] leading-relaxed text-muted-foreground sm:p-5">
                <strong class="block pb-1.5 text-foreground">Counting experience you already earned</strong> A Gabite you
                trained for several badges arrives at the next Gym with that experience. We corrected 24 recommendations that
                counted some of those levels twice when estimating how much training you would need.
              </p>
              <p class="bg-card p-4 text-[13.5px] leading-relaxed text-muted-foreground sm:p-5">
                <strong class="block pb-1.5 text-foreground">Keeping the Ruins of Alph intact</strong> We usually investigate
                areas where every encounter belongs to one family. At the Ruins of Alph, discovering the different forms of
                Unown is part of the puzzle, so we left those encounters alone.
              </p>
            </DividedGrid>
          </div>

          {@render notes(copy.review, reviewNotes)}

          <nav
            id="methodology-sources"
            aria-label="Research sources"
            class="col-span-full grid scroll-mt-[calc(var(--topbar-h)+16px)] gap-4 border-t border-border pt-6 text-sm sm:grid-cols-2"
          >
            <h3 class="col-span-full">Explore the evidence</h3>
            {#each sourceGroups as group (group.title)}
              <div class="overflow-hidden rounded-[8px] border border-solid border-border bg-card self-start">
                <div class="border-b border-border bg-[var(--background)]/60 px-4 py-2.5">
                  <h4>{group.title}</h4>
                </div>
                {#each group.links as source (source[1])}
                  <DirectoryLink
                    class="h-auto min-h-10 w-full justify-between rounded-none border-0 border-b border-solid border-border px-4 py-2 text-xs text-muted-foreground no-underline last:border-b-0 hover:text-foreground"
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
                    </span>
                  </DirectoryLink>
                {/each}
              </div>
            {/each}
          </nav>
        </section>
      </div>
    </div>
  </div>
</article>

<style>
  /* One type scale for the page, including the embedded charts. */
  article {
    --method-label: 0.78125rem;
    --method-control: 0.875rem;
  }
  article :global(h2) {
    margin: 0;
    display: flex;
    align-items: center;
    gap: 11px;
    grid-column: 1/-1;
    text-wrap: balance;
    font-family: var(--font-display);
    font-variation-settings:
      'opsz' 36,
      'wght' 780,
      'SOFT' 0,
      'WONK' 0;
    font-size: 1.375rem;
    line-height: 1.16;
    font-weight: 780;
    letter-spacing: -0.026em;
    color: var(--foreground);
  }
  article :global(h3),
  article :global(h4) {
    margin: 0;
    font-weight: 700;
    line-height: 1.32;
    color: var(--foreground);
  }
  article :global(h4) {
    font-size: 0.90625rem;
  }
  article :global(h3) {
    font-size: 0.96875rem;
    letter-spacing: -0.014em;
  }
  @media (min-width: 40rem) {
    article :global(h2) {
      font-size: 1.5625rem;
    }
    article :global(h3) {
      font-size: 1rem;
    }
  }
  article :global(:where(b, strong)) {
    color: var(--foreground);
  }
  article :global(footer),
  article :global(figcaption:not(.chart-intro)),
  article :global(small) {
    color: var(--muted-foreground);
    font-size: var(--method-label);
    line-height: 1.55;
  }
  article :global(footer h3) {
    font-size: var(--method-control);
    letter-spacing: normal;
    color: var(--foreground);
  }
  article :global(figure) {
    font-variant-numeric: tabular-nums;
  }

  .book {
    display: grid;
    grid-template-columns: 204px minmax(0, 1fr);
    gap: 32px;
    align-items: start;
  }
  .chapters {
    min-width: 0;
    counter-reset: chapter;
  }
  .chapters > :global(section) {
    counter-increment: chapter;
    padding: 28px 0;
    border-top: 1px solid var(--border);
    scroll-margin-top: var(--topbar-h);
  }
  .chapters > :global(section:first-child) {
    padding-top: 4px;
    border-top: 0;
  }
  article :global(h2)::before {
    content: counter(chapter, decimal-leading-zero);
    display: inline-grid;
    place-items: center;
    flex: none;
    min-width: 1.875rem;
    height: 1.625rem;
    padding: 0 6px;
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 0.71875rem;
    font-weight: 800;
    line-height: 1;
    letter-spacing: 0.04em;
    font-variant-numeric: tabular-nums;
    border-radius: 4px;
    border: 1px solid color-mix(in oklch, var(--primary) 35%, var(--border));
    background: color-mix(in oklch, var(--primary) 10%, var(--surface-elevated));
    color: var(--milestone-fg);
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
  .law-search,
  .law-search label {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .law-search {
    margin: 16px 0;
    justify-content: space-between;
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 0.75rem;
    color: var(--muted-foreground);
    font-variant-numeric: tabular-nums;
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
  .law-search :global(input) {
    width: 100%;
    padding: 0;
    border: 0;
    background: none;
    font-family: var(--font-sans);
    font-size: 0.875rem;
    color: var(--foreground);
    outline: none;
  }
  @media (max-width: 1179px) {
    .book {
      grid-template-columns: minmax(0, 1fr);
      gap: 0;
    }
    .chapters > :global(section) {
      padding: 60px 0 16px;
      margin-top: -16px;
      border-top: 0;
    }
    .chapters > :global(section:first-child) {
      padding-top: 60px;
      margin-top: -46px;
    }
  }
  @media (max-width: 760px) {
    .law-search {
      flex-wrap: wrap;
    }
    .law-search label {
      flex-basis: 240px;
    }
  }
</style>
