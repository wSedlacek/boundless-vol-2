<script lang="ts">
  import PageHeader from '$lib/components/layout/PageHeader.svelte';
  import RegionDirectory from './RegionDirectory.svelte';
  import { getEditorialArtUrl } from '$lib/editorial-art';
  import type { chapterIntroduction } from '$lib/guide/sections';
  let { intro }: { intro: NonNullable<ReturnType<typeof chapterIntroduction>> } = $props();
</script>

<section
  data-page-owner={intro.owner}
  id={intro.id}
  aria-label={intro.title}
  class="mx-auto mt-6 mb-4 max-w-[1180px] px-3 sm:px-5 scroll-mt-[var(--hdr-offset,112px)]"
>
  <div class="rounded-lg border border-border border-l-[3px] border-l-primary bg-card overflow-hidden">
    <div class="flex items-center gap-4 px-4 py-4 sm:px-5">
      <PageHeader prefix="act" localized class="mb-0 min-w-0 flex-1 border-b-0 pb-0" eyebrow={intro.eyebrow}>
        {#snippet title()}{intro.title}{/snippet}
      </PageHeader>
      <img
        class="hidden sm:block size-24 shrink-0 object-contain"
        width="96"
        height="96"
        loading="lazy"
        decoding="async"
        src={getEditorialArtUrl(intro.art)}
        alt=""
      />
    </div>
    <p class="mx-4 sm:mx-5 mt-0 mb-4 max-w-[88ch] text-sm leading-relaxed text-muted-foreground" data-no-translate>
      {intro.description}
    </p>
    {#if intro.region}
      <div class="border-t border-border p-3 sm:p-4"><RegionDirectory region={intro.region} walkthrough /></div>
    {/if}
  </div>
</section>
