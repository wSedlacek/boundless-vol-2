<script lang="ts">
  import { Button } from '$lib/components/ui/button';
  import { findings, laws, regions, schools } from '$lib/methodology';

  const sections = ['Research', 'Balance', 'Laws', 'Review'];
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
  let metric = $state<(typeof metrics)[number]>(metrics[0]);
  const repo = 'https://github.com/wSedlacek/bw2-boundless/blob/main/';
</script>

<article
  id="vol-methodology"
  class="mx-auto flex w-full max-w-[1120px] flex-col gap-6 px-4 py-5 text-[14px] leading-relaxed text-foreground sm:px-6"
>
  <header>
    <div class="cred-kicker">Boundless Black 2 Redux · Design notes</div>
    <h1 class="mt-1 text-[26px] font-black leading-tight tracking-tight">Redux Methodology</h1>
    <p class="mt-2 max-w-3xl text-base">
      If you lose to Cheren, can you walk back to Floccesy Ranch with a better idea? That was our most important test.
      We wanted you to recognize what beat you, find several ways around it and keep a place for a favorite Pokémon.
    </p>
    <nav aria-label="Methodology sections" class="mt-4 flex flex-wrap gap-2">
      {#each sections as section (section)}
        <Button variant="outline" size="sm" href={'/methodology#methodology-' + section.toLowerCase()}>
          {section}
        </Button>
      {/each}
    </nav>
  </header>

  <section id="methodology-research" class="grid scroll-mt-[calc(var(--topbar-h)+16px)] gap-5 lg:grid-cols-2">
    <div class="space-y-3">
      <h2 class="text-xl font-black">01 · What makes a boss feel different?</h2>
      <p>
        We started with a comparison of 21 ROM hacks across eight generations. We read creators’ release notes and
        scripts for intent, then checked the actual teams. We also followed up on player observations. One tip about
        Heartfelt Gold led us to check how long a player might carry a Mega Stone before its partner could evolve. You
        can find Staraptite early, but Staravia evolves at level 34. The cap rises from 29 to 34 only after Whitney.
      </p>
      <div class="grid grid-cols-2 gap-2 rounded-xl bg-muted p-4 tabular-nums">
        {#each [['15,576', 'trainer records'], ['3,213', 'milestone battles'], ['19,439', 'encounter records'], ['301,472', 'movepool entries']] as stat (stat[1])}
          <div><strong class="block text-xl">{stat[0]}</strong>{stat[1]}</div>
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
      <p class="mb-3 text-sm text-muted-foreground">Share of battles in each group · 0 to 100%</p>
      <div class="mb-4 flex flex-wrap gap-1">
        {#each metrics as option (option.key)}
          <Button
            size="sm"
            variant={metric.key === option.key ? 'default' : 'outline'}
            aria-pressed={metric.key === option.key}
            onclick={() => (metric = option)}
          >
            {option.label}
          </Button>
        {/each}
      </div>
      <div aria-live="polite" class="space-y-3">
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
        <p>{metric.note}</p>
      </div>
      <figcaption class="mt-3 border-t border-border pt-3 text-xs leading-relaxed text-muted-foreground">
        This comparison uses a subset of the study. We counted the first slot as the lead and the last as the ace. A
        matching move counted once per Pokémon, even if it carried two. These figures measure team design. They can’t
        tell us which moves the AI used or how often players won.
      </figcaption>
    </figure>
  </section>

  <section id="methodology-balance" class="scroll-mt-[calc(var(--topbar-h)+16px)] space-y-3">
    <h2 class="text-xl font-black">02 · Building backward from Cheren</h2>
    <p class="max-w-3xl">
      We planned 62 major encounters this way. First we wrote down what the boss should teach. Then we walked backward
      through everything a player could catch, learn, buy or earn between the last milestone and this one.
    </p>
    <div class="grid gap-3 md:grid-cols-3">
      {#each [['Teach', 'Work Up raises both attacking stats. Give Cheren a free turn and an ordinary Normal attack suddenly hurts. Earlier trainers introduce the danger while the stakes are lower.'], ['Equip', 'At the Normal cap of 13, Rookidee can already know Taunt from level 11. Mareep can slow an opponent with Thunder Wave or undo a physical Attack boost with Growl. Machop can hit Patrat with Karate Chop.'], ['Test', 'Do you stop Work Up, soften the next hit or attack immediately? Fake Out can cost you the first turn. Riolu can punish a physical hit with Counter, but only if it survives.']] as step (step[0])}
        <div class="rounded-xl border border-border bg-card p-4">
          <h3 class="mb-1 text-base font-black">{step[0]}</h3>
          {step[1]}
        </div>
      {/each}
    </div>
    <p>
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

  <section id="methodology-laws" class="scroll-mt-[calc(var(--topbar-h)+16px)]">
    <h2 class="text-xl font-black">03 · The 13 laws of Redux</h2>
    <p class="my-2 max-w-3xl">
      The comparisons gave us ideas. We chose the limits ourselves. Some laws guide how we write a fight. Others have
      checks that can stop a build. Open any law to see what it changes.
    </p>
    <div class="grid items-start gap-x-5 md:grid-cols-2">
      {#each laws as law, index (law[0])}
        <details class="border-b border-border py-3">
          <summary class="cursor-pointer font-bold">
            <span class="mx-2 text-muted-foreground tabular-nums">{String(index + 1).padStart(2, '0')}</span>{law[0]}
          </summary>
          <p class="mt-2 pl-5">{law[1]}</p>
        </details>
      {/each}
    </div>
  </section>

  <section id="methodology-review" class="grid scroll-mt-[calc(var(--topbar-h)+16px)] gap-5 lg:grid-cols-2">
    <div class="space-y-3">
      <h2 class="text-xl font-black">04 · What changed after review?</h2>
      <p>
        <strong>50+ rounds of AI feedback</strong>
      </p>
      <p>
        We used GPT 6.1 Sol, GPT 6.3 Astra, Claude and Gemini Neon 4 to challenge our balance decisions. The useful
        question was specific. If a player misses a rare encounter, spends a stone or loses a teammate, which answers
        still work?
      </p>
      <ol class="list-decimal space-y-2 pl-5">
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
      <p class="my-2 text-sm text-muted-foreground">Balance audit · counts grouped by topic · scale 0–500</p>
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
  </section>
  <div class="space-y-2 rounded-xl bg-muted p-5">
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
  <nav aria-label="Research sources" class="flex flex-wrap items-center gap-3 border-t border-border pt-4 text-sm">
    <strong>Explore the evidence</strong>
    {#each [['Study and laws', 'docs/REDUX_PHILOSOPHY.md'], ['Data collection', 'research/README.md'], ['Boss analysis', 'research/deep_analysis.py'], ['Trainer records', 'data/redux/trainers_routes.json'], ['Balance audit', 'docs/legacy_research/BALANCE_AUDIT.md'], ['Validation rules', 'tools/validate_redux.py']] as source (source[1])}
      <a
        class="font-semibold underline underline-offset-4"
        href={repo + source[1]}
        target="_blank"
        rel="noopener noreferrer"
      >
        {source[0]}
      </a>
    {/each}
  </nav>
</article>
