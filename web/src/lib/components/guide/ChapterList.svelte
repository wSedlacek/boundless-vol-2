<script lang="ts">
  import UiIcon from '$lib/components/layout/UiIcon.svelte';
  import TrackerCheckbox from './TrackerCheckbox.svelte';
  import { upgradeChapterChecklistsAndStoryBeats } from '$lib/guide/editorial-extras';
  let {
    title,
    entries,
    trackPrefix,
    wide = true,
    columns = true,
  }: { title: string; entries: readonly string[]; trackPrefix?: string; wide?: boolean; columns?: boolean } = $props();
</script>

<div
  data-guide-list
  class={['sidebar-box', wide && 'ch-bento-wide', trackPrefix ? 'obj-box' : 'item-box']}
  {@attach upgradeChapterChecklistsAndStoryBeats}
>
  <div class="sb-title">
    <UiIcon
      icon={trackPrefix ? 'icon-[lucide--compass]' : 'icon-[lucide--sparkles]'}
      tone={trackPrefix ? 'ui-ic-gold' : 'ui-ic-emerald'}
    />
    {title}
  </div>
  <ul class={['chk-list', trackPrefix && columns && 'chk-list-2col']}>
    {#each entries as entry, index (index)}
      <li>
        {#if trackPrefix}
          <label class="trk-obj-lbl">
            <span>{entry}</span>
            <TrackerCheckbox track={`${trackPrefix}:${index}`} label={entry} />
          </label>
        {:else}
          {entry}
        {/if}
      </li>
    {/each}
  </ul>
</div>
