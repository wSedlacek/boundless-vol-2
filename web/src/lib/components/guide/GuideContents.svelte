<script lang="ts">
  import { isPostgame, chapterAct, chapterName, chapterNumber } from '$lib/guide/chapter-names';
  import ActMap from './ActMap.svelte';
  import UiIcon from '../layout/UiIcon.svelte';
  import { t } from '$lib/i18n';
  import { chapterPath } from '$lib/chapter-path';
  import { journeySteps } from '$lib/guide/journey-steps';
  import { getEditorialArtUrl } from '$lib/editorial-art';
  import { appState } from '$lib/state.svelte';

  let { references = '', basics = '' }: { references?: string; basics?: string } = $props();
  const trilogy = $derived(appState.edition === 'unwritten');
  const stops = $derived(journeySteps(appState.edition).slice(1));
  const sections = $derived(
    [
      {
        name: 'Unova',
        game: 'Black & White',
        actLabel: 'Act I',
        art: 'reshiram',
        region: 'bw1' as const,
        tone: '#e66a54',
        links: stops.filter((s) => chapterAct(s.sec ?? '') === 'I' && !(trilogy && isPostgame(s.sec))),
      },
      {
        name: 'Unova',
        game: trilogy ? 'Black & White 2' : 'Black 2',
        actLabel: 'Act II',
        art: 'kyurem-black',
        region: 'unova' as const,
        tone: '#339aca',
        links: stops.filter((s) => chapterAct(s.sec ?? '') === 'II' && !(trilogy && isPostgame(s.sec))),
      },
      {
        name: 'Johto',
        game: trilogy ? 'HeartGold & SoulSilver' : 'Mt. Silver',
        actLabel: 'Act III',
        art: 'ho-oh',
        region: 'johto' as const,
        tone: '#da981d',
        links: stops.filter((s) => chapterAct(s.sec ?? '') === 'III' && !(trilogy && isPostgame(s.sec))),
      },
    ].filter((s) => s.links.length),
  );
  const postgameRegions = $derived(
    trilogy
      ? [
          {
            name: 'Kanto',
            game: 'Connected Region',
            actLabel: 'Post Game',
            art: 'mewtwo',
            region: 'kanto' as const,
            tone: '#dc2626',
            links: stops.filter((s) => chapterAct(s.sec ?? '') === 'K'),
          },
          {
            name: 'Sinnoh',
            game: 'Platinum',
            actLabel: 'Post Game',
            art: 'giratina-origin',
            region: 'sinnoh' as const,
            tone: '#6366f1',
            links: stops.filter((s) => chapterAct(s.sec ?? '') === 'S'),
          },
        ].filter((s) => s.links.length)
      : [],
  );
  const postgameGroups = $derived(
    trilogy
      ? [
          {
            id: 'pg-act2',
            eyebrow: 'Unova II',
            title: 'League & Rematches',
            tone: '#339aca',
            links: stops.filter((s) => isPostgame(s.sec) && chapterAct(s.sec) === 'II'),
          },
          {
            id: 'pg-act1',
            eyebrow: 'Unova I',
            title: 'Eastern Unova & Alder',
            tone: '#e66a54',
            links: stops.filter((s) => isPostgame(s.sec) && chapterAct(s.sec) === 'I'),
          },
          {
            id: 'pg-act3',
            eyebrow: 'Johto',
            title: 'Indigo & Mt. Silver',
            tone: '#da981d',
            links: stops.filter((s) => isPostgame(s.sec) && chapterAct(s.sec) === 'III'),
          },
        ].filter((g) => g.links.length)
      : [],
  );
</script>

<section id="toc" data-page-owner="view-guide" class="toc-section" aria-labelledby="contents-title">
  <div class="sec-eyebrow">Pokémon Unwritten</div>
  <h2 id="contents-title">Table of Contents</h2>
  <div class="chapters" style:--columns={sections.length}>
    {#each sections as section, index (section.art)}
      <div class="column">
        <nav style:--tone={section.tone} aria-label={section.game}>
          <div class="region">
            <div>
              <small>
                {trilogy ? section.actLabel : '0' + (index + 1)} · {section.game}
              </small>
              <h3>{section.name}</h3>
            </div>
            <img src={getEditorialArtUrl(section.art)} width="104" height="104" loading="lazy" alt="" />
          </div>
          <ActMap region={section.region} game={section.game} links={section.links} />
          {#each section.links as step (step.sec)}
            {@const title = step.title ?? step.tip}
            <a
              aria-label={title}
              {title}
              href={chapterPath(step.sec, appState.edition)}
              data-guide-page={step.sec}
              data-pin={step.sec}
            >
              <span class="number">{chapterNumber(step.sec) ?? '◆'}</span>
              <span class="chapter-title">{chapterName(step.sec, trilogy) ?? title}</span>
              <small>{step.level?.replaceAll(' / ', '/')}</small>
              <UiIcon icon="icon-[lucide--chevron-right]" class="size-3.5 text-muted-foreground" />
            </a>
          {/each}
        </nav>
        {#if section.region === 'bw1'}
          <div class="toc-panel">
            <div class="toc-panel-hdr">Getting Started</div>
            {@html basics}
          </div>
        {/if}
      </div>
    {/each}
  </div>
  {#if trilogy && (postgameRegions.length || postgameGroups.length)}
    <div class="postgame-band" aria-labelledby="toc-postgame-title">
      <div class="postgame-hdr">
        <div>
          <small>{t('unwritten.both')}</small>
          <h3 id="toc-postgame-title">{t('unwritten.postgameBandTitle')}</h3>
        </div>
        <p>{t('unwritten.postgameBandSub')}</p>
      </div>
      {#if postgameRegions.length}
        <div class="chapters postgame-regions" style:--columns={postgameRegions.length}>
          {#each postgameRegions as section (section.region)}
            <div class="column">
              <nav style:--tone={section.tone} aria-label={section.name}>
                <div class="region">
                  <div>
                    <small>{section.actLabel} · {section.game}</small>
                    <h3>{section.name}</h3>
                  </div>
                  <img src={getEditorialArtUrl(section.art)} width="104" height="104" loading="lazy" alt="" />
                </div>
                <ActMap region={section.region} game={section.name} links={section.links} />
                {#each section.links as step (step.sec)}
                  {@const title = step.title ?? step.tip}
                  <a
                    aria-label={title}
                    {title}
                    href={chapterPath(step.sec, appState.edition)}
                    data-guide-page={step.sec}
                    data-pin={step.sec}
                  >
                    <span class="number">{chapterNumber(step.sec) ?? '◆'}</span>
                    <span class="chapter-title">{chapterName(step.sec, trilogy) ?? title}</span>
                    <small>{step.level?.replaceAll(' / ', '/')}</small>
                    <UiIcon icon="icon-[lucide--chevron-right]" class="size-3.5 text-muted-foreground" />
                  </a>
                {/each}
              </nav>
              {#if section.region === 'kanto' && postgameGroups.length}
                {#each postgameGroups as group (group.id)}
                  <nav style:--tone={group.tone} aria-label={group.title} class="postgame-subnav">
                    <div class="toc-panel-hdr">{group.eyebrow} · {group.title}</div>
                    {#each group.links as step (step.sec)}
                      {@const title = step.title ?? step.tip}
                      <a
                        aria-label={title}
                        {title}
                        href={chapterPath(step.sec, appState.edition)}
                        data-guide-page={step.sec}
                        data-pin={step.sec}
                      >
                        <span class="number">{chapterNumber(step.sec) ?? '◆'}</span>
                        <span class="chapter-title">{chapterName(step.sec, trilogy) ?? title}</span>
                        <small>{step.level?.replaceAll(' / ', '/')}</small>
                        <UiIcon icon="icon-[lucide--chevron-right]" class="size-3.5 text-muted-foreground" />
                      </a>
                    {/each}
                  </nav>
                {/each}
              {/if}
            </div>
          {/each}
        </div>
      {/if}
    </div>
  {/if}
  {@html references}
</section>

<style>
  .chapters,
  .column {
    display: grid;
    gap: 1rem;
    min-width: 0;
    align-items: start;
  }
  .chapters {
    margin-block: 1.25rem;
  }
  .postgame-band {
    margin-block: 1.5rem 1.25rem;
    padding-top: 1.25rem;
    border-top: 1px solid var(--border);
  }
  .postgame-hdr {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    justify-content: space-between;
    gap: 0.5rem 1.5rem;
    margin-bottom: 0.75rem;
  }
  .postgame-hdr small {
    text-transform: uppercase;
    letter-spacing: 0.09em;
  }
  .postgame-hdr h3 {
    font: 800 1.4rem/1.15 var(--font-display, serif);
    margin: 2px 0 0;
    letter-spacing: -0.025em;
    color: var(--foreground);
  }
  .postgame-hdr p {
    margin: 0;
    max-width: 44rem;
    font-size: 0.875rem;
    color: var(--muted-foreground);
  }
  .postgame-regions {
    margin-block: 0;
  }
  .postgame-subnav :global(.toc-panel-hdr) {
    white-space: normal;
    line-height: 1.3;
  }
  .column :global(.toc-panel) {
    margin: 0;
    min-width: 0;
  }
  nav {
    container-type: inline-size;
    border: 1px solid var(--border);
    border-radius: 10px;
    overflow: hidden;
    background: var(--card);
  }
  .region {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0 12px 0 20px;
    border-top: 3px solid var(--tone);
    background: linear-gradient(105deg, var(--card), color-mix(in srgb, var(--tone) 17%, var(--card)));
  }
  .region img {
    object-fit: contain;
    height: 96px;
    width: 96px;
    filter: drop-shadow(0 5px 5px #0002);
  }
  .region h3 {
    font: 800 1.85rem/1.1 var(--font-display, serif);
    margin: 4px 0 0;
    letter-spacing: -0.035em;
    color: var(--foreground);
  }
  small,
  .number {
    font: 700 0.7rem/1.3 var(--font-mono);
    color: var(--muted-foreground);
  }
  .region small {
    text-transform: uppercase;
    letter-spacing: 0.09em;
  }
  a {
    display: grid;
    grid-template-columns: 1.65rem minmax(0, 1fr) auto 0.875rem;
    gap: 0.55rem;
    align-items: center;
    padding: 5px 12px;
    line-height: 1.28;
    min-height: 3.5rem;
    white-space: nowrap;
    border-top: 1px solid var(--border);
    font-size: 0.88rem;
    font-weight: 650;
    color: var(--foreground);
    text-decoration: none;
  }
  .chapter-title {
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  @container (width < 345px) {
    a {
      gap: 0.35rem;
      font-size: 0.8rem;
      padding-inline: 8px;
    }
    a small {
      font-size: 0.625rem;
    }
  }
  @container (width < 290px) {
    a small {
      display: none;
    }
    a {
      grid-template-columns: 1.65rem minmax(0, 1fr) 0.875rem;
    }
  }
  .number {
    display: grid;
    place-items: center;
    aspect-ratio: 1;
    border-radius: 6px;
    background: color-mix(in srgb, var(--tone) 13%, transparent);
    color: var(--foreground);
  }
  a:hover,
  a:global(.is-hi),
  a:focus-visible {
    background: color-mix(in srgb, var(--tone) 10%, var(--card));
    box-shadow: inset 3px 0 var(--tone);
  }
  a small {
    max-width: 7em;
    text-align: right;
  }
  @media (min-width: 1081px) {
    .chapters {
      grid-template-columns: repeat(var(--columns), minmax(0, 1fr));
    }
  }
</style>
