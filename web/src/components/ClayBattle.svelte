<script lang="ts">
  import * as Card from '$lib/components/ui/card';
  import { Separator } from '$lib/components/ui/separator';
  import { Link } from '$lib/components/ui-extras/link';
  import { MON_IMG } from '$lib/assets';
  import { story } from '$lib/campaign-story';
  import { getEditorialArtUrl, getTrainerArtUrl } from '$lib/editorial-art';

  const answers = [
    { key: 'rain', species: 536 },
    { key: 'jet', species: 184 },
    { key: 'grass', species: 315 },
  ] as const;
  const turns = [
    { key: 'beforePulse', species: [28, 537] },
    { key: 'showPulse', species: [537] },
    { key: 'yourTurn', species: [315] },
  ] as const;
  const phases = [
    { key: 'hint', team: [343, 529] },
    { key: 'trap', team: [450, 530, 537] },
  ] as const;
</script>

{#snippet sprites(ids: readonly number[])}
  <div class="flex shrink-0 -space-x-2" aria-hidden="true">
    {#each ids as id (id)}
      <img class="size-10 object-contain [image-rendering:pixelated]" src={MON_IMG[id + '_f0']} alt="" />
    {/each}
  </div>
{/snippet}

<Card.Root class="gap-0 overflow-hidden rounded-lg border py-0">
  <div class="battle">
    <Card.Header class="gap-0 rounded-none p-0">
      <div class="mine border-b">
        <div class="grid gap-2">
          <span class="number">{story('gym')} · 05</span>
          <h3>{story('drilbur')}</h3>
          <p class="max-w-[68ch]">{story('scope')}</p>
        </div>
        <div class="art" aria-hidden="true">
          <img src={getEditorialArtUrl('excadrill')} alt="" />
          <img src={getTrainerArtUrl('clay')} alt="" />
        </div>
      </div>
    </Card.Header>
    <Card.Content class="px-0">
      <div class="phases">
        {#each phases as phase, i (phase.key)}
          <section>
            <div class="flex items-center justify-between gap-2">
              <span class="number">0{i + 1}</span>
              {@render sprites(phase.team)}
            </div>
            <h4>{story(phase.key)}</h4>
            <p class="feat-card-lead text-[13px] font-semibold leading-snug">{story(`${phase.key}Lead`)}</p>
            <p>{story(`${phase.key}Body`)}</p>
          </section>
        {/each}
      </div>
      <section class="example">
        <h4>{story('counterTitle')}</h4>
        <p>{story('testNote')}</p>
        <ol>
          {#each turns as turn (turn.key)}
            <li>
              {@render sprites(turn.species)}
              <div class="grid gap-1.5">
                <h5 class="feat-card-lead text-[13px] font-semibold leading-snug">{story(turn.key)}</h5>
                <p>{story(`${turn.key}Body`)}</p>
              </div>
            </li>
          {/each}
        </ol>
      </section>
      <Separator />
      <section class="gap-1">
        <h4>{story('choice')}</h4>
        <dl class="m-0 divide-y divide-border">
          {#each answers as answer (answer.key)}
            <div class="strategy">
              <dt class="flex items-center gap-3">
                <img
                  class="size-14 shrink-0 object-contain [image-rendering:pixelated]"
                  src={MON_IMG[answer.species + '_f0']}
                  alt=""
                />
                <span class="grid gap-1">
                  <strong class="text-sm font-semibold leading-snug text-foreground">{story(answer.key)}</strong>
                  <span class="feat-card-lead text-[13px] font-semibold leading-snug">
                    {story(`${answer.key}Move`)}
                  </span>
                </span>
              </dt>
              <dd class="m-0">{story(`${answer.key}Body`)}</dd>
            </div>
          {/each}
        </dl>
      </section>
    </Card.Content>
    <Card.Footer class="rounded-none bg-transparent p-0">
      <div class="reward">
        <div class="grid gap-2">
          <h4>{story('reward')}</h4>
          <p>{story('rewardBody')}</p>
        </div>
        <Link
          class="inline-flex items-center gap-1.5 font-mono text-[11px] text-muted-foreground"
          href="/methodology#methodology-goals"
        >
          {story('design')}<span class="icon-[lucide--arrow-right] size-4 shrink-0" aria-hidden="true"></span>
        </Link>
      </div>
    </Card.Footer>
  </div>
</Card.Root>

<style>
  .battle {
    container-type: inline-size;
    --pad: clamp(16px, 2.2cqi, 20px);
    color: var(--muted-foreground);
    font-size: 12.5px;
    line-height: 1.625;
  }
  h3,
  h4 {
    font: 700 16px/1.375 var(--font-display);
    color: var(--foreground);
    letter-spacing: -0.025em;
    text-wrap: balance;
  }
  h3 {
    font-size: 20px;
  }
  h3,
  h4,
  h5,
  p,
  ol {
    margin: 0;
  }
  .number {
    font: 700 10px/1.5 var(--font-mono);
    color: var(--feat-accent);
    letter-spacing: 0.12em;
    text-transform: uppercase;
  }
  .mine,
  .reward {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    align-items: center;
    padding: var(--pad);
    gap: 1.5rem;
  }
  .mine {
    position: relative;
    overflow: hidden;
    padding-right: 32%;
  }
  .art {
    position: absolute;
    right: 2%;
    height: 100%;
    width: 27%;
    bottom: 0;
  }
  .art img {
    position: absolute;
    max-width: none;
    object-fit: contain;
  }
  .art img:first-child {
    width: 62%;
    bottom: -7%;
    height: 102%;
    transform: scaleX(-1);
  }
  .art img:last-child {
    width: 54%;
    right: 0;
    top: 6%;
    height: 157%;
    object-position: center top;
  }
  .phases,
  ol {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  section {
    display: grid;
    align-content: start;
    gap: 8px;
    padding: var(--pad);
  }
  .phases section {
    padding-top: 10px;
  }
  .phases section + section,
  li + li {
    border-left: 1px solid var(--border);
  }
  .example {
    border-top: 1px solid var(--border);
  }
  ol {
    grid-template-columns: repeat(3, minmax(0, 1fr));
    padding: 0;
    list-style: none;
    margin-top: 6px;
  }
  li {
    display: grid;
    align-content: start;
    gap: 6px;
    padding-inline: var(--pad);
  }
  li:first-child {
    padding-left: 0;
  }
  li:last-child {
    padding-right: 0;
  }
  .reward {
    grid-template-columns: minmax(0, 1fr) minmax(0, 22%);
  }
  .reward :global(a) {
    justify-self: end;
  }
  .strategy {
    display: grid;
    align-items: center;
    grid-template-columns: minmax(12rem, 26%) 1fr;
    gap: var(--pad);
    padding-block: 10px;
  }
  .strategy:last-child {
    padding-bottom: 0;
  }
  @container (max-width:680px) {
    .reward,
    .phases,
    ol,
    .mine {
      grid-template-columns: 1fr;
      gap: 0;
    }
    .reward {
      gap: 12px;
    }
    .reward :global(a) {
      justify-self: start;
    }
    .phases section + section {
      border-left: 0;
      border-top: 1px solid var(--border);
    }
    li,
    li + li {
      grid-template-columns: 68px 1fr;
      align-items: center;
      gap: 12px;
      padding: 8px 0;
      border: 0;
    }
    .strategy {
      grid-template-columns: 1fr;
      gap: 4px;
      padding-block: 12px;
    }
  }
  @container (max-width:480px) {
    .mine {
      padding-right: var(--pad);
    }
    .mine h3,
    .mine .number {
      margin-right: 32%;
    }
    .art {
      top: 0;
      height: 70px;
      mask-image: linear-gradient(black 70%, transparent);
      width: 31%;
      overflow: hidden;
    }
  }
</style>
