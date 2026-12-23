<script lang="ts">
  import type { Snippet } from 'svelte';
  import { upgradeChapterChecklistsAndStoryBeats } from '$lib/guide/editorial-extras';
  import { ensureCoreLoaded } from '$lib/data';
  import { linkifyRewardItemsInDom } from '$lib/guide/editorial';
  import ProgressPill from './ProgressPill.svelte';
  let {
    event,
    completion = 'Mark story beat completed',
    children,
    reward = '',
    track = 'ev:' + event.id,
    mapLink,
    content,
    trainers,
  }: {
    event: { id: string; code: string; badge: string; title: string; body: string };
    completion?: string;
    track?: string;
    reward?: string;
    mapLink?: HTMLElement | undefined;
    content?: HTMLElement;
    trainers?: HTMLElement | undefined;
    children?: Snippet;
  } = $props();
  function linkReward(node: HTMLElement) {
    void ensureCoreLoaded().then(() => linkifyRewardItemsInDom(node));
  }
</script>

<aside class="ev-beat-card my-4" data-guide-event id={event.id} {@attach upgradeChapterChecklistsAndStoryBeats}>
  <div class="ev-beat-top">
    <span class="ev-beat-code">{event.code}</span>
    <span class="ev-beat-badge">{event.badge}</span>
    <div class="ev-beat-acts">
      {#if mapLink}<span
          class="contents"
          {@attach (el) => {
            el.append(mapLink);
          }}
        ></span>{/if}
      <ProgressPill {track} label={completion} />
    </div>
  </div>
  <h5 class="ev-beat-title">{event.title}</h5>
  <p
    class="ev-beat-body"
    {@attach (el) => {
      if (content) {
        el.replaceChildren(...content.childNodes);
      }
    }}
  >
    {event.body}
  </p>
  {#if reward}<div class="ev-beat-rew" {@attach linkReward}>{reward}</div>{/if}
  {#if trainers}<div
      class="ev-beat-trs rs-tr-grid"
      {@attach (el) => {
        el.append(...trainers.childNodes);
      }}
    ></div>{/if}
  {@render children?.()}
</aside>
