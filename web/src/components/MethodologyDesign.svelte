<script lang="ts">
  import { GYM_BADGES } from '$lib/assets';
  import { Button } from '$lib/components/ui/button';
  import Asset from './MethodologyAsset.svelte';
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
</script>

<section id="methodology-teams">
  <h2>Building a trainer team</h2>
  <div class="layout">
    <div class="grid gap-3">
      <h3>Start with the turn that matters</h3>
      <p>
        For Clay, the question is whether you can keep Excadrill from attacking freely in sand. We work backward from
        that turn. What brings the weather, what stops the obvious counter, and where can the player break the plan?
      </p>
      <ol class="m-0 grid gap-3 pl-5 marker:font-bold">
        <li>
          <b>Open the fight.</b> Challenge <Asset kind="pokemon" name="Hippowdon" size={24} /> brings sand with <Asset
            kind="ability"
            name="Sand Stream"
            size={24}
          />. <Asset kind="item" name="Smooth Rock" size={24} /> extends it. <Asset
            kind="move"
            name="Stealth Rock"
            size={24}
          /> makes repeated switching expensive, but setting it gives you a turn to attack.
        </li>
        <li>
          <b>Cover the weak point.</b>
          <Asset kind="pokemon" name="Seismitoad" size={24} /> can take a Water move with <Asset
            kind="ability"
            name="Water Absorb"
            size={24}
          />. Its <Asset kind="item" name="Rindo Berry" size={24} /> softens one Grass hit. A second Grass attack is still
          dangerous.
        </li>
        <li>
          <b>Give the ace a choice.</b>
          <Asset kind="pokemon" name="Excadrill" size={24} /> has <Asset kind="ability" name="Sand Rush" size={24} /> before
          Mega Evolution. Attacking immediately and spending a turn on <Asset
            kind="move"
            name="Swords Dance"
            size={24}
          /> carry different risks. Changing the weather can change who moves first.
        </li>
      </ol>
    </div>
    <figure class="gyms">
      <h3>Unova Gym party sizes</h3>
      <div class="legend">
        <span>Redux · Normal</span><span>Redux · Challenge</span><span class="base">
          Boundless Black 2 · Both modes
        </span>
      </div>
      {#each leaders as badge, i (badge.slug)}
        <div class="pair">
          <b class="flex items-center gap-1">
            <i class="gb-art gb-art-case gb-bg-{badge.slug}" role="img" aria-label={badge.name} title={badge.name}
            ></i>{badge.leader}
          </b>
          <div class="sizes">
            {#each data.gyms as team, j (team.mode)}
              <div class="line">
                <span class="sr-only">Redux · {team.mode}</span>
                <div class="rail">
                  <div class={[j === 1 && 'gold']} style:width={(100 * team.sizes[i]!) / 6 + '%'}></div>
                </div>
                {team.sizes[i]}
              </div>
            {/each}
            <div class="line">
              <span class="sr-only">Boundless Black 2 · Both modes</span>
              <div class="rail">
                <div class="base" style:width={(100 * data.enhanced.modes.Normal.gyms[i]!) / 6 + '%'}></div>
              </div>
              {data.enhanced.modes.Normal.gyms[i]}
            </div>
          </div>
        </div>
      {/each}
      <figcaption>
        Boundless Black 2 reaches six Pokémon at Burgh in both modes. Redux Challenge gets there at Elesa and Redux
        Normal at Marlon. From there, moves, items, training and matchup choices have to carry the difference.
      </figcaption>
    </figure>
  </div>
  <div class="layout">
    <div>
      <h3>Scale the lesson to the opponent</h3>
      <p>
        A specialist shows one mechanic. A miniboss combines it with a partner or follow-up. On Route 5, Swablu can
        spend its turn on Helping Hand while Skill Link gives Minccino five Tail Slap hits. Protect can waste both
        actions. Look for the <b>!</b> on trainer pins to find tough trainers and minibosses. Open a team to see its tactics
        and rewards.
      </p>
      <p>
        We check the move, item and ability in the intended slot, then compare the two parties on identical catches. In
        Doubles we check every possible partner, including reserves, for damage from a friendly spread attack.
      </p>
    </div>
    <div>
      <h3>Budget the first three Gyms</h3>
      <p>
        Base power limits rise from 65 to 75 to 85 on Normal and from 75 to 80 to 95 on Challenge. Naturally learned
        attacks have five points of leeway. We check how early each move arrives and whether its owner can learn it.
      </p>
      <p>
        Then we price the answers. A counter that needs a one-use item competes with every other plan that needs it. An
        item won from Clay cannot help beat Clay. Check levels, natures, training and speed together before deciding a
        matchup is safe.
      </p>
    </div>
  </div>
</section>

<section id="methodology-habitats">
  <h2>Building an encounter table</h2>
  <div class="layout">
    <figure>
      <h3>Route 20 · Ordinary grass</h3>
      <div class="picker">
        {#each seasons as label, i (label)}
          <Button
            variant={season === i ? 'default' : 'outline'}
            size="sm"
            type="button"
            class="font-bold"
            aria-pressed={season === i}
            onclick={() => (season = i)}
          >
            {label}
          </Button>
        {/each}
      </div>
      <div class="grid" aria-live="polite">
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
                {mon.chance}%
              </div>
            {/each}
          </div>
        {/each}
      </div>
      <figcaption>
        Each bar runs from 0 to 30%. Gold marks a seasonal visitor. The 12 slots add to 100%. Each roll here assumes
        ordinary grass, before any duplicate rules.
      </figcaption>
    </figure>
    <div class="grid gap-3">
      <h3>Choose a place, then a probability</h3>
      <p>
        We start with the habitat and its neighbors. Which families belong here? What can they do before the next
        battle? Across {data.locations} encounter tables, we check the method, season, level and form together. A fishing
        encounter is useful only after the rod becomes available.
      </p>
      <p>
        Slot order changes the result. The first two grass slots are worth 20% each, the next four 10% each, followed by
        two each at 5%, 4% and 1%. In spring, Lechonk occupies a 10% slot and a 4% slot. That gives one 14% chance on
        the first roll.
      </p>
      <p>
        Switch to winter. Snom takes 5%, while Lechonk stays at 14%. Snom evolves at level 24 in Redux, so it has a
        clear payoff by Castelia. We keep common alternatives available when a seasonal catch would otherwise be
        essential.
      </p>
    </div>
  </div>
  <div class="layout">
    <div>
      <h3>Count independent catches</h3>
      <p>
        Grass, a gift and a fishing spot can share a displayed location. Under the guide’s first-encounter rules they
        compete for a single catch. We group them before combining probabilities, then check how many answers remain
        after a loss. A larger species list alone cannot replace a lost teammate.
      </p>
    </div>
    <div>
      <h3>Check the whole supply route</h3>
      <p>
        We review {data.trades} trades and {data.shops} shop records alongside wild catches, Hidden Grottos, gifts and scripted
        encounters. Check the requested trade partner, item stock, badge gates and money earned so far. In Johto, run that
        check on both branches so a reward from the other coast never becomes a hidden prerequisite.
      </p>
    </div>
  </div>
</section>

<section id="methodology-pokemon">
  <h2>Changing a Pokémon</h2>
  <p>
    We review the role of a whole evolution line before editing a stat. Does it survive long enough to use its best
    move? Does its new type have a matching attack when it matters? Would an ability change alone fix the problem?
    Compare four examples from {data.species.toLocaleString('en-US')} species and form records.
  </p>
  <div class="picker">
    {#each data.examples as mon, i (mon.name)}
      <Button
        variant={selected === i ? 'default' : 'outline'}
        size="sm"
        type="button"
        class="h-auto py-1.5 font-bold"
        aria-pressed={selected === i}
        onclick={() => (selected = i)}
      >
        <Asset kind="pokemon" name={mon.name} size={36} link={false} />
      </Button>
    {/each}
  </div>
  <div class="grid" aria-live="polite">
    {#each data.examples as example, index (example.name)}
      <div
        class={['layout col-start-1 row-start-1', index !== selected && 'invisible']}
        aria-hidden={index !== selected}
      >
        <figure>
          <h3>{example.name} · Base stats</h3>
          <div class="legend"><span>Black 2</span><span>Redux</span></div>
          {#each names as title, i (title)}
            <div class="pair">
              <b>{title}</b>
              <div>
                {#each [example.before, example.after] as version, j (j === 0 ? 'before' : 'after')}
                  <div class="line">
                    <span class="sr-only">{j === 0 ? 'Black 2' : 'Redux'}</span>
                    <div class="rail">
                      <div class={[j === 1 && 'gold']} style:width={(100 * version.stats[i]!) / 150 + '%'}></div>
                    </div>
                    {version.stats[i]}
                  </div>
                {/each}
              </div>
            </div>
          {/each}
          <figcaption>
            Base stat total
            <b>
              {total(example.before.stats)}<span class="sr-only"> to </span><span
                aria-hidden="true"
                class="icon-[lucide--arrow-right] inline-block size-3.5 align-[-0.18em] mx-0.5 text-muted-foreground"
              ></span>{total(example.after.stats)}
            </b>. Each axis runs from 0 to 150.
          </figcaption>
        </figure>
        <div class="grid content-start gap-3">
          <h3>What changes in battle?</h3>
          <div class="versions grid grid-cols-2 gap-3" role="group" aria-label="Typing and regular abilities">
            {#each [example.before, example.after] as version, i (i === 0 ? 'before' : 'after')}
              <div class="grid content-start gap-2">
                <b class="text-xs uppercase tracking-wide text-muted-foreground">{i === 0 ? 'Black 2' : 'Redux'}</b>
                <div class="grid gap-1 text-sm">
                  {#each version.types.split('/') as type (type)}
                    <Asset kind="type" name={type} />
                  {/each}
                </div>
              </div>
            {/each}
            <b class="col-span-2 text-sm">Regular abilities</b>
            {#each [example.before, example.after] as version, i (i === 0 ? 'before' : 'after')}
              <div class="grid justify-items-start content-start gap-2 text-sm">
                {#each version.abilities.split(' / ') as ability (ability)}
                  <Asset kind="ability" name={ability} />
                {/each}
              </div>
            {/each}
          </div>
          <p>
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
  <footer class="border-t border-border pt-3">
    <p>
      For a new type we check the species theme, defensive tradeoffs and a matching level-up attack. Then we trace the
      change through evolution, alternate forms and Mega Evolution. A useful base form can still lose its role if its
      next form drops the move or ability that made it work.
    </p>
  </footer>
  <div class="layout">
    <div>
      <h3>Set the move’s power and cost</h3>
      <p>
        Across {data.moves} move edits we look at accuracy, power, PP, type and the Pokémon that learn the move. Cut changes
        from <Asset kind="type" name="Normal" /> to <Asset kind="type" name="Grass" />, rises from 95% to 100% accuracy
        and drops from 30 to 25 PP. Its new type changes which opponents can switch in safely.
      </p>
      <div
        class="my-3 overflow-hidden rounded-[8px] border border-border bg-[var(--surface-elevated)] divide-y divide-border text-sm"
      >
        {#each data.changes as move (move.name)}
          <div class="flex flex-wrap items-center justify-between gap-1 px-3 py-2">
            <span><b><Asset kind="move" name={move.name} /></b> · {move.source}</span><b class="tabular-nums">
              {move.before}<span class="sr-only"> to </span><span
                aria-hidden="true"
                class="icon-[lucide--arrow-right] inline-block size-3.5 align-[-0.18em] mx-0.5 text-muted-foreground"
              ></span>{move.after} power
            </b>
          </div>
        {/each}
      </div>
      <p>
        Technician boosts attacks at 60 power or below. Aerial Ace and Pounce cross that line. On Burgh’s Mega Scizor,
        <Asset kind="move" name="Bullet Punch" /> and each hit of <Asset kind="move" name="Dual Wingbeat" /> still qualify.
        We check the interaction again after changing the number.
      </p>
    </div>
    <figure>
      <h3>Where moves become available</h3>
      {#each ['Level-up', 'TM 01–95', 'TM 96–199', 'Egg moves'] as label, i (label)}
        <div class="bar">
          <b>{label}</b>
          <div class="rail"><div style:width={(100 * data.learn[i]!) / data.learn[0]! + '%'}></div></div>
          {data.learn[i]}
        </div>
      {/each}
      <p>
        We fit level-up attacks within 25 entries and review {data.evolutions} evolution adjustments. A TM needs both compatibility
        and a reachable copy. Breeding opens after the main story, so an egg move cannot be the only answer to an early Gym.
      </p>
      <figcaption>
        Each bar counts edited learnset records, with the longest bar at {data.learn[0]}. A species can appear in
        several groups.
      </figcaption>
    </figure>
  </div>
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
  .versions > div:nth-child(-n + 2) {
    border-top: 3px solid var(--info-fg);
    padding-top: 8px;
  }
  .versions > div:nth-child(2) {
    border-color: var(--primary);
  }
  .versions > b {
    border-top: 1px solid var(--border);
    padding-top: 8px;
  }
  .picker,
  .legend {
    display: flex;
    gap: 6px;
    flex-wrap: wrap;
  }
  figure .picker,
  .legend {
    margin: 12px 0;
  }
  .legend {
    gap: 4px 16px;
    font-size: var(--method-label);
  }
  .legend span::before {
    content: '';
    display: inline-block;
    width: 10px;
    height: 10px;
    border-radius: 3px;
    background: var(--info-fg);
    margin-right: 6px;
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
    height: 7px;
    border-radius: 4px;
    background: var(--surface-elevated);
  }
  .rail div {
    height: 100%;
    background: var(--info-fg);
  }
  .legend span.base::before,
  .rail .base {
    background: var(--teal-fg);
  }
  .rail .gold {
    background: var(--primary);
  }
</style>
