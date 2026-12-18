<script lang="ts">
  import type { ToolPageId } from '$lib/page-routes';
  import * as Tabs from '$lib/components/ui/tabs';
  import { Button } from '$lib/components/ui/button';
  import { PROFILE_TABS, TOOL_PAGE_BY_ID, TOOLS_INDEX, isProfileTabPage } from '$lib/page-routes';
  import { appState } from '$lib/state.svelte';
  const actions = window as Window & {
    setGuideView?: (view: 'profile', page: ToolPageId) => void;
    pfExportTrainerCardPng?: () => void;
  };
  const isIndex = $derived(appState.activeToolPage === 'all');
  function openToolPage(page: ToolPageId) {
    actions.setGuideView?.('profile', page);
  }
  let activeDef = $derived(isIndex ? TOOLS_INDEX : (TOOL_PAGE_BY_ID[appState.activeToolPage] ?? TOOLS_INDEX));
  let showProfileTabs = $derived(isProfileTabPage(appState.activeToolPage));
  let showCardExport = $derived(appState.activeToolPage === 'profile' || appState.activeToolPage === 'sync');
</script>

<div class="pf-page-chrome w-full max-w-[1200px] min-w-0 box-border my-0 mx-auto py-0 px-4.5">
  {#key showProfileTabs ? 'profile' : appState.activeToolPage}
    <div class="pf-page-hdr">
      <div>
        <div class="sec-eyebrow">{showProfileTabs ? 'Trainer Profile' : activeDef.eyebrow}</div>
        <h2>{showProfileTabs ? 'Trainer Profile' : activeDef.title}</h2>
        <p class="pf-top-sub m-0 text-[12px] [color:var(--muted,_#64748b)] leading-[1.35]">
          {showProfileTabs
            ? 'Story progress, dex meters, badges, party, boxes, and completion  -  all linked to LiveSync and the guide tracker.'
            : activeDef.subtitle}
        </p>
      </div>
      {#if showCardExport && !isIndex}
        <Button
          variant="outline"
          size="auto"
          type="button"
          class="pf-btn pf-btn-sm pf-export-btn"
          disabled={!appState.profileLoaded}
          onclick={() => actions.pfExportTrainerCardPng?.()}
          aria-label="Export Trainer Card PNG"
          title="Export Trainer Card PNG"
        >
          <span aria-hidden="true" class="ui-ic ui-ic-violet icon-[lucide--camera]"></span>
          <span class="pf-export-label">Card PNG</span>
        </Button>
      {/if}
    </div>
  {/key}
  {#if showProfileTabs}
    <Tabs.Root class="contents" value={appState.activeToolPage} onValueChange={(v) => openToolPage(v as ToolPageId)}>
      <Tabs.List
        variant="guide"
        class="pf-profile-tabs flex flex-nowrap items-center gap-1 [margin:0_0_10px] p-1 rounded-[12px] bg-slate-100 [border:1px_solid_#e2e8f0]"
        aria-label="Trainer Profile sections"
      >
        {#each PROFILE_TABS as tab (tab.id)}
          <Tabs.Trigger value={tab.id} class={['pf-profile-tab', { active: appState.activeToolPage === tab.id }]}>
            {tab.label}
          </Tabs.Trigger>
        {/each}
      </Tabs.List>
    </Tabs.Root>
  {/if}
</div>
