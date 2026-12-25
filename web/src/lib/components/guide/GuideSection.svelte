<script lang="ts">
  import type { ActOneIntro, GuideSection } from '$lib/guide/sections';
  import { attachGuideSections } from '$lib/guide/compiled-sections';
  import ChapterList from './ChapterList.svelte';
  import ViewLoadError from '../../../components/ViewLoadError.svelte';
  import { actOneChapter, actThreeChapter, loadActOne } from '$lib/act-one';

  let { section }: { section: GuideSection } = $props();
  let attempt = $state(0);
  let visits = $state(0);
  const request = $derived({
    attempt,
    chapter: loadActOne().then(() => (section.actThree ? actThreeChapter() : actOneChapter())),
  });
  const Loaded = $derived(section.actOne ? actOneChapter() : section.actThree ? actThreeChapter() : undefined);

  const onLeave = () => visits++;

  function attachSection(node: HTMLElement) {
    node.addEventListener('guideleave', onLeave, { once: true });
    const dispose = attachGuideSections(node, section.trilogy);
    return () => {
      node.removeEventListener('guideleave', onLeave);
      dispose();
    };
  }
</script>

{#snippet intro(ch: ActOneIntro)}
  <ChapterList title="Chapter Objectives" entries={ch.objectives} trackPrefix={`obj:${ch.id}`} />
  <ChapterList title="Field Notes &amp; Milestones" entries={ch.highlights} />
{/snippet}

{#if Loaded}
  <Loaded {section} {intro} />
{:else if section.actOne || section.actThree}
  {#await request.chapter then Chapter}
    {#if Chapter}
      <Chapter {section} {intro} />
    {/if}
  {:catch}
    <section id={section.id} class={section.className} style={section.style || undefined}>
      <ViewLoadError onRetry={() => attempt++} />
    </section>
  {/await}
{:else}
  <!-- The engine fills this element. Leaving the chapter swaps in a fresh, empty one. -->
  {#key visits}
    <section
      id={section.id}
      class={section.className}
      style={section.style || undefined}
      data-chunk={section.chunkUrl || undefined}
      {@attach attachSection}
    >
      {@html section.headerHtml}
      <div class="sec-skel" aria-busy="true" aria-label="Loading section"></div>
    </section>
  {/key}
{/if}

<style>
  section.chapter {
    scroll-margin-top: var(--hdr-offset, 112px);
  }
</style>
