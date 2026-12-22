<script lang="ts">
  import type CampaignShowcase from './CampaignShowcase.svelte';
  import type { Component, ComponentProps } from 'svelte';
  import { Button } from '$lib/components/ui/button';
  import SearchField from '$lib/components/layout/SearchField.svelte';
  import { NativeSelect } from '$lib/components/ui/native-select';
  import { REF_PAGES, TOOL_PAGES, pathForRefPage } from '$lib/page-routes';
  type StoryArgs = Partial<ComponentProps<typeof CampaignShowcase>>;
  type Story = { args?: StoryArgs };
  type StoryFile = {
    default: { title: string; component: Component<StoryArgs>; args?: StoryArgs };
  } & Record<string, Story>;
  const stories = import.meta.glob<StoryFile>('./*.stories.ts', { eager: true });
  const examples = Object.entries(stories).flatMap(([source, story]) =>
    Object.entries(story)
      .filter(([key]) => key !== 'default')
      .map(([key, entry]) => ({
        source,
        id: source + '#' + key,
        title: story.default.title + ' · ' + key.replaceAll(/([a-z])([A-Z])/gu, '$1 $2'),
        component: story.default.component,
        args: { ...story.default.args, ...entry.args },
      })),
  );
  const requested = new URLSearchParams(location.search).get('example');
  const standalone = examples.find((entry) => entry.id === requested);
  let example = $state('');
  const preview = $derived(examples.find((entry) => entry.id === example));
  const pages = [
    { path: '/', title: 'Walkthrough' },
    { path: '/vol3', title: 'Vol. III' },
    { path: '/dex', title: 'Pokédex' },
    { path: '/map', title: 'Map' },
    { path: '/ref', title: 'Reference' },
    ...REF_PAGES.map((page) => ({ path: pathForRefPage(page.id), title: page.title })),
    { path: '/tools', title: 'Tools' },
    ...TOOL_PAGES,
    { path: '/patcher', title: 'Patcher' },
    { path: '/methodology', title: 'Methodology' },
    { path: '/features', title: 'Features' },
    { path: '/credits', title: 'Credits' },
  ];
  const sources = import.meta.glob<string>(
    ['../**/*.svelte', '../lib/**/*.ts', '!../lib/generated/**', './*.stories.ts'],
    { query: '?raw', import: 'default' },
  );
  const files = Object.keys(sources).sort();
  let query = $state('');
  let path = $state('/');
  let file = $state('');
  let width = $state('100%');
  const matches = $derived(files.filter((name) => name.toLowerCase().includes(query.trim().toLowerCase())));
  const source = $derived(sources[file]?.());
</script>

{#if standalone}
  <div class="example"><standalone.component {...standalone.args} /></div>
{:else}
  <div class="library">
    <aside>
      <h1>Boundless</h1>
      <h2>Live pages · {pages.length}</h2>
      <NativeSelect
        aria-label="Page"
        value={path}
        onchange={(event) => {
          path = event.currentTarget.value;
          example = '';
          file = '';
        }}
      >
        {#each pages as page (page.path)}<option value={page.path}>{page.title}</option>{/each}
      </NativeSelect>
      <Button
        variant="outline"
        onclick={() => {
          file = '';
          example = '';
        }}
      >
        Show page
      </Button>
      <NativeSelect
        aria-label="Interactive examples"
        value={example}
        onchange={(event) => {
          example = event.currentTarget.value;
          file = '';
        }}
      >
        <option value="">Interactive examples</option>
        {#each examples as item (item.id)}
          <option value={item.id}>{item.title}</option>
        {/each}
      </NativeSelect>
      <h2>Components and renderers · {matches.length}</h2>
      <SearchField class="" label="Find a component" bind:value={query} />
      <nav aria-label="Source files">
        {#each matches as name (name)}
          <Button size="auto" variant={name === file ? 'secondary' : 'ghost'} onclick={() => (file = name)}>
            <span>
              <small>{name.slice(0, name.lastIndexOf('/')).replace('../', '')}</small>{name.split('/').at(-1)}
            </span>
          </Button>
        {/each}
      </nav>
    </aside>
    <section>
      <header>
        <strong>{file || preview?.title || path}</strong>
        {#if !file}
          <NativeSelect aria-label="Viewport" bind:value={width}>
            {#each ['100%', '1440px', '1024px', '768px', '390px', '320px'] as size (size)}<option value={size}>
                {size}
              </option>{/each}
          </NativeSelect>
          {#if preview}<Button variant="outline" onclick={() => (file = preview?.source ?? '')}>
              Source
            </Button>{:else}<Button href={path} target="_blank" rel="noopener" variant="outline">Open page</Button>{/if}
        {:else}
          <Button variant="outline" onclick={() => (file = '')}>Back to preview</Button>
        {/if}
      </header>
      {#if source}
        {#await source}<p>Loading source…</p>{:then code}<pre><code>{code}</code></pre>{:catch}<p>
            Could not load this file.
          </p>{/await}
      {:else}
        <div class="canvas">
          <iframe
            title={preview?.title ?? 'Live page'}
            src={preview ? `/library.html?example=${encodeURIComponent(preview.id)}` : path}
            style:width
          ></iframe>
        </div>
      {/if}
    </section>
  </div>
{/if}

<style>
  .library {
    display: grid;
    grid-template-columns: minmax(230px, 20vw) minmax(0, 1fr);
    height: 100dvh;
    background: var(--background);
    color: var(--foreground);
    font: 14px var(--font-sans);
  }
  aside,
  section {
    display: flex;
    flex-direction: column;
    gap: 12px;
    min-height: 0;
    min-width: 0;
  }
  aside {
    padding: 18px;
    border-right: 1px solid var(--border);
  }
  h1 {
    font: 700 26px var(--font-display);
    margin: 0;
  }
  h2,
  small {
    font: 11px var(--font-mono);
    color: var(--muted-foreground);
    display: block;
    margin: 0;
  }
  h2 {
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin-top: 10px;
  }
  nav,
  pre,
  .canvas {
    overflow: auto;
    flex: 1;
    min-height: 0;
  }
  nav :global(button) {
    display: flex;
    width: 100%;
    text-align: left;
    justify-content: start;
    padding: 8px;
    white-space: normal;
    overflow-wrap: anywhere;
  }
  aside :global([data-slot='native-select-wrapper']) {
    width: 100%;
  }
  header {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 12px;
    border-bottom: 1px solid var(--border);
  }
  strong {
    min-width: 0;
    flex: 1;
    overflow-wrap: anywhere;
  }
  pre {
    margin: 0;
    padding: 20px;
    font: 12px/1.65 var(--font-mono);
  }
  .canvas {
    background: var(--muted);
    display: flex;
  }
  .example {
    background: var(--background);
    box-sizing: border-box;
    padding: clamp(8px, 3vw, 18px);
    min-height: 100dvh;
  }
  iframe {
    border: 0;
    margin: 0 auto;
    flex-shrink: 0;
    height: 100%;
    background: white;
  }
  @media (max-width: 720px) {
    .library {
      grid-template-columns: 1fr;
      grid-template-rows: minmax(180px, 35vh) 1fr;
    }
    aside {
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto;
      grid-template-rows: auto auto auto 1fr;
      padding: 8px;
      gap: 5px;
    }
    h1,
    h2 {
      display: none;
    }
    aside :global([data-slot='native-select-wrapper']:nth-of-type(2)),
    nav,
    aside :global(input) {
      grid-column: 1/-1;
    }
    header {
      flex-wrap: wrap;
      padding: 6px;
    }
  }
</style>
