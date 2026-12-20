<script lang="ts">
  import { syncBody } from '$lib/sync-shell';
  import { appState } from '$lib/state.svelte';
  import { isProfileTabPage, TOOL_PAGE_BY_ID, TOOLS_INDEX } from '$lib/page-routes';
  import { Skeleton } from '$lib/components/ui/skeleton';

  let page = $derived(appState.activeToolPage);
  let title = $derived(TOOL_PAGE_BY_ID[page]?.title ?? TOOLS_INDEX.title);
  let isSync = $derived(page === 'sync');
  let isProfile = $derived(isProfileTabPage(page));
  let isConnectStyle = $derived(page === 'unova');
</script>

{#if isSync}
  {@html syncBody}
{:else}
  <div class="pf-skel loading-preview" aria-busy="true" aria-label={`Loading ${title}`}>
    {#if isConnectStyle}
      <!-- Unova Connect: single unified Obsidian v2 workbench skeleton (0.0px shift parity) -->
      <div class="uc-workbench rounded-[8px] border border-border bg-card overflow-hidden">
        <div class="flex items-center justify-between gap-3 flex-wrap px-4 py-3 border-b border-border bg-card">
          <div class="flex items-center gap-2.5 flex-1 min-w-0">
            <Skeleton class="pf-sk size-9 rounded-[6px] shrink-0" />
            <div class="flex flex-col gap-1.5 min-w-0">
              <div class="flex items-center gap-2">
                <Skeleton class="pf-sk w-[140px] h-4" />
                <Skeleton class="pf-sk w-32 h-5 rounded-[3px]" />
              </div>
              <Skeleton class="pf-sk w-[210px] h-3" />
            </div>
          </div>
          <div class="flex items-center gap-1.5 shrink-0">
            <Skeleton class="pf-sk w-[84px] h-8 rounded-[6px]" />
            <Skeleton class="pf-sk size-8 rounded-[6px]" />
          </div>
        </div>
        <div class="flex items-center gap-5 px-4 h-[34px] border-b border-border bg-card">
          <Skeleton class="pf-sk w-24 h-3.5" />
          <Skeleton class="pf-sk w-20 h-3.5" />
          <Skeleton class="pf-sk w-24 h-3.5" />
          <Skeleton class="pf-sk w-12 h-3.5" />
        </div>
        <div class="flex items-center gap-2 flex-wrap px-4 py-2.5 border-b border-border bg-card">
          <Skeleton class="pf-sk h-7 w-[152px] rounded-[6px]" />
          <Skeleton class="pf-sk h-7 w-[136px] rounded-[6px]" />
          <Skeleton class="pf-sk h-7 w-[148px] rounded-[6px] ml-auto!" />
        </div>
        <div class="p-4">
          <Skeleton class="pf-sk min-h-[6.5rem] w-full rounded-[6px]" />
        </div>
      </div>
    {:else if isProfile}
      {#if page === 'profile' || page === 'completion'}
        <div class="rounded-[8px] border border-border bg-card overflow-hidden">
          <div class="px-4 py-3.5 border-b border-border flex flex-col gap-2.5">
            <div class="flex items-center justify-between gap-3">
              <Skeleton class="pf-sk h-4 w-44" />
              <div class="flex items-center gap-1.5">
                <Skeleton class="pf-sk h-5 w-18 rounded-[3px]" />
                <Skeleton class="pf-sk h-5 w-24 rounded-[3px]" />
              </div>
            </div>
            <Skeleton class="pf-sk h-4 w-3/5" />
            <Skeleton class="pf-sk h-3.5 w-4/5" />
          </div>
          <div class="px-4 py-3.5 border-b border-border flex flex-col gap-2">
            <div class="flex items-center justify-between gap-3">
              <Skeleton class="pf-sk h-4 w-36" />
              <Skeleton class="pf-sk h-5 w-14" />
            </div>
            <Skeleton class="pf-sk h-1.5 w-full rounded-[2px]" />
            <div class="flex items-center justify-between gap-3">
              <Skeleton class="pf-sk h-3 w-48" />
              <Skeleton class="pf-sk h-3 w-24" />
            </div>
          </div>
          <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-px bg-[var(--border)] border-b border-border">
            {#each [0, 1, 2, 3, 4, 5] as i (i)}
              <div class="bg-card p-4 flex flex-col gap-2.5">
                <Skeleton class="pf-sk h-3.5 w-28" />
                <Skeleton class="pf-sk h-7 w-20" />
                <Skeleton class="pf-sk h-3 w-36" />
              </div>
            {/each}
          </div>
          <div class="px-4 py-3.5 flex flex-col gap-2">
            <div class="flex items-center justify-between gap-3">
              <Skeleton class="pf-sk h-4 w-28" />
              <Skeleton class="pf-sk h-5 w-32 rounded-[3px]" />
            </div>
            <Skeleton class="pf-sk h-3.5 w-2/3" />
          </div>
        </div>
      {:else}
        <div class="rounded-[8px] border border-border bg-card overflow-hidden">
          <div class="px-4 py-3 border-b border-border flex items-center justify-between gap-2">
            <Skeleton class="pf-sk h-4 w-44" />
            <Skeleton class="pf-sk h-7 w-36 rounded-[6px]" />
          </div>
          <div class="p-4 flex flex-col gap-3">
            <Skeleton class="pf-sk h-10 w-full rounded-[6px]" />
            <Skeleton class="pf-sk h-10 w-full rounded-[6px]" />
            <Skeleton class="pf-sk h-10 w-full rounded-[6px]" />
          </div>
        </div>
      {/if}
    {:else}
      <div class="rounded-[8px] border border-border bg-card overflow-hidden">
        <div class="px-4 py-3 border-b border-border flex items-center justify-between gap-2">
          <Skeleton class="pf-sk h-4 w-40" />
          <Skeleton class="pf-sk h-7 w-28 rounded-[6px]" />
        </div>
        <div class="p-4 flex flex-col gap-3">
          <Skeleton class="pf-sk h-9 w-full rounded-[6px]" />
          <Skeleton class="pf-sk h-9 w-full rounded-[6px]" />
          <Skeleton class="pf-sk h-9 w-36 rounded-[6px]" />
        </div>
      </div>
    {/if}
  </div>
{/if}
