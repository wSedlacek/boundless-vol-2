<script lang="ts">
  import UiIcon from '$lib/components/layout/UiIcon.svelte';
  import type { ToolPageId } from '$lib/page-routes';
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
        size="sm"
        type="button"
        class="pf-export-btn disabled:opacity-100 disabled:text-muted-foreground"
        disabled={!appState.profileLoaded}
        onclick={() => actions.pfExportTrainerCardPng?.()}
        aria-label="Export Trainer Card PNG"
        title="Export Trainer Card PNG"
      >
        <UiIcon icon="icon-[lucide--camera]" tone="ui-ic-violet" />
        <span class="pf-export-label">Card PNG</span>
      </Button>
    {/if}
  </div>
  {#if showProfileTabs}
    <nav
      class="pf-profile-tabs flex flex-nowrap items-center gap-1 [margin:0_0_10px] p-1 rounded-[6px] bg-[var(--surface-elevated)] border border-border"
      aria-label="Trainer Profile sections"
    >
      {#each PROFILE_TABS as tab (tab.id)}
        {@const active =
          appState.activeToolPage === tab.id || (tab.id === 'profile' && appState.activeToolPage === 'completion')}
        <Button
          variant="ghost"
          size="auto"
          href={tab.path}
          data-view-transition
          class={['pf-profile-tab no-underline', { active }]}
          aria-current={active ? 'page' : undefined}
          onclick={(e) => {
            e.preventDefault();
            openToolPage(tab.id);
          }}
        >
          {tab.label}
        </Button>
      {/each}
    </nav>
  {/if}
</div>
