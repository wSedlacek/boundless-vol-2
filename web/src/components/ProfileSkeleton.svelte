<script lang="ts">
  import { syncShell } from '$lib/sync-shell';
  import { appState } from '$lib/state.svelte';
  import { isProfileTabPage, TOOL_PAGE_BY_ID, TOOLS_INDEX } from '$lib/page-routes';
  import { Card } from '$lib/components/ui/card';
  import { Skeleton } from '$lib/components/ui/skeleton';

  let page = $derived(appState.activeToolPage);
  let title = $derived(TOOL_PAGE_BY_ID[page]?.title ?? TOOLS_INDEX.title);
  let isSync = $derived(page === 'sync');
  let isProfile = $derived(isProfileTabPage(page));
  let isConnectStyle = $derived(page === 'unova');
</script>

{#if isSync}
  {@html syncShell}
{:else}
  <div class="pf-skel" aria-busy="true" aria-label={`Loading ${title}`}>
    <div class="pf-skel-hdr flex-row! justify-between! items-end! gap-3!">
      <div class="flex flex-col gap-1.5 flex-1 min-w-0">
        <Skeleton class="pf-sk pf-sk-kicker" />
        <Skeleton class="pf-sk pf-sk-title" />
        <Skeleton class="pf-sk pf-sk-sub" />
      </div>
      {#if page === 'profile'}
        <Skeleton class="pf-sk pf-sk-chip" />
      {/if}
    </div>

    {#if isConnectStyle}
      <!-- Unova Connect: in-pane hero, subtabs, leaderboard-style panel -->
      <div class="pf-skel-hero">
        <div class="flex items-center justify-between gap-2.5 flex-wrap mb-3">
          <div class="flex items-center gap-3.5 flex-1 min-w-0">
            <Skeleton class="pf-sk pf-sk-av" />
            <div class="pf-skel-hero-txt">
              <div class="flex items-center gap-2 flex-wrap">
                <Skeleton class="pf-sk w-[148px] h-4.5" />
                <Skeleton class="pf-sk w-16 h-5 rounded-[6px]" />
              </div>
              <Skeleton class="pf-sk pf-sk-hs mt-1.5" />
            </div>
          </div>
          <div class="flex items-center gap-1.5 shrink-0">
            <Skeleton class="pf-sk w-[84px] h-8 rounded-[8px]" />
            <Skeleton class="pf-sk w-8 h-8 rounded-[8px]" />
          </div>
        </div>
        <div class="pf-skel-tabs flex! gap-1! flex-nowrap! p-1! rounded-[10px]! mb-0!">
          <Skeleton class="pf-sk pf-sk-tab flex-1 min-w-0" />
          <Skeleton class="pf-sk pf-sk-tab flex-1 min-w-0" />
          <Skeleton class="pf-sk pf-sk-tab flex-1 min-w-0" />
          <Skeleton class="pf-sk pf-sk-tab flex-1 min-w-0" />
        </div>
      </div>
      <Card size="sm" class="pf-skel-card rounded-[14px] py-4 px-4.5 bg-card border border-border flex flex-col gap-3">
        <div class="flex items-center gap-2 flex-wrap">
          <Skeleton class="pf-sk h-8 w-[152px] rounded-[8px]" />
          <Skeleton class="pf-sk h-8 w-[136px] rounded-[8px]" />
          <Skeleton class="pf-sk h-8 w-[148px] rounded-[8px] ml-auto!" />
        </div>
        <Skeleton class="pf-sk min-h-[7.5rem] w-full rounded-[12px]" />
      </Card>
    {:else if isProfile}
      {#if page === 'profile'}
        <Skeleton class="pf-sk mb-3 h-10 w-full rounded-xl" />
        <Card size="sm" class="mb-3 gap-3 rounded-xl p-4">
          <div class="flex items-center justify-between gap-3">
            <Skeleton class="pf-sk h-4 w-2/5" />
            <Skeleton class="pf-sk h-5 w-20" />
          </div>
          <Skeleton class="pf-sk h-2 w-full" />
          <Skeleton class="pf-sk h-5 w-3/5" />
          <Skeleton class="pf-sk h-4 w-full" />
          <Skeleton class="pf-sk h-8 w-24" />
          <Skeleton class="pf-sk mt-2 h-10 w-full" />
        </Card>
        <Skeleton class="pf-sk mb-3 h-24 w-full rounded-xl" />
      {/if}
      {#if page === 'profile' || page === 'completion'}
        <div class="pf-skel-grid grid! grid-cols-2! min-[760px]:grid-cols-3! gap-2.5! mb-3!">
          {#each [0, 1, 2, 3, 4, 5] as i (i)}
            <Card
              size="sm"
              class="pf-skel-card rounded-[14px] py-3.5 px-3.5 bg-card border border-border flex flex-col gap-2"
            >
              <Skeleton class="pf-sk pf-sk-ct" />
              <Skeleton class="pf-sk h-7 w-16" />
            </Card>
          {/each}
        </div>
      {:else}
        <Card
          size="sm"
          class="pf-skel-card rounded-[14px] py-4 px-4.5 bg-card border border-border flex flex-col gap-3"
        >
          <Skeleton class="pf-sk pf-sk-ct" />
          <Skeleton class="pf-sk pf-sk-row" />
          <Skeleton class="pf-sk pf-sk-row" />
          <Skeleton class="pf-sk pf-sk-row" />
        </Card>
      {/if}
    {:else}
      <Card size="sm" class="pf-skel-card rounded-[14px] py-4 px-4.5 bg-card border border-border flex flex-col gap-3">
        <Skeleton class="pf-sk pf-sk-ct" />
        <Skeleton class="pf-sk pf-sk-row" />
        <Skeleton class="pf-sk pf-sk-row" />
        <Skeleton class="pf-sk pf-sk-btn" />
      </Card>
    {/if}
  </div>
{/if}
