<script lang="ts">
  import { Button } from '$lib/components/ui/button';
  import { MON_IMG, BLANK_GIF } from '$lib/assets';
  import { staticUnlock } from '$lib/guide/static-unlock';
  import type { MapStatic } from '$lib/map-statics';
  let {
    entries,
    location,
    open,
    staticCaught,
  }: {
    entries: MapStatic[];
    staticCaught: (entry: MapStatic) => boolean;
    location: string;
    open: (entry: MapStatic) => void;
  } = $props();
</script>

{#if entries.length}
  <section class="wm-statics" aria-label="Legendary and static encounters">
    <h4 class="wm-statics-ttl">
      {entries.some((st) => st.legendary) ? 'Legendary & Static' : 'Static Encounters'}
    </h4>
    <div
      class="wm-statics-list grid grid-cols-[repeat(auto-fill,_minmax(150px,_1fr))] gap-0 bg-card border-b border-border rounded-none -mr-px"
    >
      {#each entries as st (`${st.i}-${st.place}-${st.lv}`)}
        {@const caught = staticCaught(st)}
        <Button
          variant="ghost"
          size="auto"
          type="button"
          class={[`wm-static`, { 'is-leg': st.legendary, 'is-caught': caught }]}
          onclick={() => open(st)}
          title="{st.name}{st.lv ? ` · Lv ${st.lv}` : ''}  -  {st.place}{caught
            ? ' (caught)'
            : ''} · Click for encounter moves"
        >
          <img src={MON_IMG[st.sprite] || BLANK_GIF} alt="" width="40" height="40" loading="lazy" />
          <span class="wm-static-txt flex flex-col min-w-0 leading-[1.25]">
            <b>{st.name}</b>
            <small>
              {st.lv ? `Lv ${st.lv}` : 'Static'}{st.source
                ? ' · ' + staticUnlock(st.source)
                : st.place !== location
                  ? ' · ' + st.place
                  : ''}
            </small>
          </span>
          {#if caught}<span
              class="wm-static-ok absolute top-1 right-1.5 text-xs font-black text-success"
              aria-label="Caught"
            >
              ✓
            </span>{/if}
        </Button>
      {/each}
    </div>
  </section>
{/if}
