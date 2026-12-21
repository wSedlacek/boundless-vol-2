<script lang="ts">
  import { VOL3_ACT1_CHAPTERS } from '$lib/vol3-walkthrough';
  import DirectoryCard from '$lib/components/layout/DirectoryCard.svelte';
  import EncounterDirectory from '$lib/components/guide/EncounterDirectory.svelte';
  import SearchResults from '$lib/components/layout/SearchResults.svelte';
  import SpeciesList from '$lib/components/guide/SpeciesList.svelte';
  import PageHeader from '$lib/components/layout/PageHeader.svelte';
  import { Button } from '$lib/components/ui/button';
  import UiIcon from '$lib/components/layout/UiIcon.svelte';
  import BattleSpread from './BattleSpread.svelte';
  import LegendaryCard from '$lib/components/guide/LegendaryCard.svelte';
  import SegmentedControl from '$lib/components/layout/SegmentedControl.svelte';
  import { reunionDirectory } from '$lib/guide/sections';
  import RegionDirectory from './RegionDirectory.svelte';
  import { onMount } from 'svelte';
  import { guideData as data } from '$lib/vol3-guide-data';
  import { getLang, t } from '$lib/i18n';
  import { setGuideEdition } from '$lib/state.svelte';

  type DirectoryTab = 'overview' | 'succession' | 'routes' | 'bosses' | 'johto';

  const routes = VOL3_ACT1_CHAPTERS.flatMap((ch) => ch.routes);
  const bosses = VOL3_ACT1_CHAPTERS.flatMap((ch) => [...ch.mainBosses, ...ch.extraBosses]);
  const statics = new Set(VOL3_ACT1_CHAPTERS.flatMap((ch) => ch.statics.map((s) => s.species)));
  const splits = [...new Set(routes.map((r) => r.split))].sort((a, b) => a - b);

  const lang = $derived(getLang());
  let activeTab = $state<DirectoryTab>('overview');
  let successionQuery = $state('');
  let routeQuery = $state('');
  let johtoQuery = $state('');
  let targetRoute = $state('');
  let targetJohto = $state('');
  let splitFilter = $state<number | 'all'>('all');

  function decodeTarget(value: string) {
    try {
      return decodeURIComponent(value);
    } catch {
      return value;
    }
  }

  function applyTarget(rawTarget: string): void {
    const clean = rawTarget.replace(/^#/, '');
    if (!clean) {
      return;
    }
    if (clean.startsWith('vol3-route-')) {
      activeTab = 'routes';
      splitFilter = 'all';
      targetRoute = decodeTarget(clean.slice('vol3-route-'.length));
      routeQuery = targetRoute;
    } else if (clean.startsWith('vol3-johto-')) {
      activeTab = 'johto';
      targetJohto = decodeTarget(clean.slice('vol3-johto-'.length));
      johtoQuery = targetJohto;
    } else if (clean.startsWith('vol3-boss-') || clean.startsWith('vol3-static-')) {
      activeTab = 'bosses';
      requestAnimationFrame(() => {
        document.getElementById('directory-' + clean)?.scrollIntoView({ behavior: 'smooth', block: 'center' });
      });
    }
  }

  function applyHashTarget(): void {
    if (typeof location === 'undefined') {
      return;
    }
    applyTarget(location.hash || '');
  }

  function onVol3Target(ev: Event): void {
    const target = (ev as CustomEvent<{ target?: string }>).detail?.target || '';
    if (target) {
      applyTarget(target);
    }
  }

  onMount(() => {
    setGuideEdition('vol3');
    applyHashTarget();
    window.addEventListener('hashchange', applyHashTarget);
    window.addEventListener('bb2:vol3-target', onVol3Target);
    return () => {
      window.removeEventListener('hashchange', applyHashTarget);
      window.removeEventListener('bb2:vol3-target', onVol3Target);
    };
  });

  function switchToVol2Guide(): void {
    setGuideEdition('vol2');
    const win = window as Window & { setGuideView?: (v: string) => void };
    win.setGuideView?.('guide');
  }

  const filteredSuccession = $derived.by(() => {
    const q = successionQuery.trim().toLowerCase();
    if (!q) {
      return data.successionRoutes;
    }
    return data.successionRoutes.filter(
      (r) =>
        r.location.toLowerCase().includes(q) ||
        r.note.toLowerCase().includes(q) ||
        r.anchors.some((s) => s.toLowerCase().includes(q)) ||
        r.migratedOut.some((s) => s.toLowerCase().includes(q)) ||
        r.newcomers.some((s) => s.toLowerCase().includes(q)),
    );
  });

  const filteredRoutes = $derived(routes.filter((r) => splitFilter === 'all' || r.split === splitFilter));
  const tabs = $derived<Array<{ id: DirectoryTab; label: string; badge: string }>>([
    { id: 'overview', label: t('vol3.tabOverview', lang), badge: '3' },
    { id: 'succession', label: t('vol3.tabSuccession', lang), badge: String(data.summary.sharedRoutes) },
    { id: 'routes', label: t('vol3.tabRoutes', lang), badge: String(routes.length) },
    { id: 'bosses', label: t('vol3.tabBosses', lang), badge: String(bosses.length) },
    { id: 'johto', label: t('vol3.tabJohto', lang), badge: String(data.summary.johtoRoutes) },
  ]);

  const summaryBadge = `${data.summary.trilogyTotal} Gen 1-9 · ${data.summary.tr3dTrainers} TR3D`;
  const megaSummary = `${data.megaOrigin.location}: ${data.megaOrigin.rewards.join(' + ')} (unique to this journey).`;
  const saveSummary = `${data.summary.saveFormat}. ${data.summary.trilogyTotal} Gen 1-9 (${data.summary.wildAndEvoObtainable} wild/evo + ${data.summary.legendaryStatics} statics, ${data.summary.bw1Gen6To9Wild} Gen 6-9 in Act 1).`;
  const overlayBadge = 'Vol. 3';
  const eraExclusiveGroups = [
    { id: 'bw1', label: 'Act 1', items: data.statics.bw1Exclusives.filter((s) => statics.has(s)) },
    { id: 'bw2', label: 'Act 2', items: data.statics.bw2Exclusives },
    { id: 'johto', label: 'Johto', items: data.statics.johtoExclusives },
  ];
</script>

<section class="mx-auto w-full max-w-[1120px] px-5 pt-4 pb-12" aria-label={t('nav.vol3', lang)}>
  <PageHeader prefix="vol3" level={1} localized eyebrow={t('vol3.kicker', lang)} badge={summaryBadge}>
    {#snippet title()}{t('vol3.title', lang)}{/snippet}
    {#snippet description()}{t('vol3.subtitle', lang)}{/snippet}
    {#snippet actions()}
      <Button variant="outline" size="sm" onclick={switchToVol2Guide}>
        <UiIcon icon="icon-[lucide--compass]" class="size-3.5" />
        {t('vol3.switchToVol2', lang)}
      </Button>
    {/snippet}
  </PageHeader>

  <nav class="flex flex-wrap gap-2 mb-6" aria-label={t('nav.vol3', lang)}>
    <SegmentedControl
      label={t('nav.vol3', lang)}
      options={tabs.map((tab) => tab.label)}
      badges={tabs.map((tab) => tab.badge)}
      bind:selected={
        () => tabs.findIndex((tab) => tab.id === activeTab), (i) => (activeTab = tabs[i]?.id ?? 'overview')
      }
    />
  </nav>

  {#if activeTab === 'overview'}
    <div class="grid gap-4 md:grid-cols-3 mb-6">
      {#each data.acts as act (act.id)}
        <DirectoryCard>
          <div class="flex items-center justify-between gap-2">
            <span class="font-mono text-[11px] font-bold uppercase tracking-wider text-sky-600 dark:text-sky-400">
              {act.protagonist}
            </span>
            <span class="font-mono text-[11px] font-bold text-muted-foreground tabular-nums">{act.levelRange}</span>
          </div>
          <h2 class="m-0 text-base font-bold text-foreground">{act.title}</h2>
          <p class="m-0 text-[13px] text-muted-foreground leading-relaxed">{act.highlight}</p>
          <div class="mt-auto pt-2 border-t border-border/60">
            <div class="font-mono text-[10px] uppercase tracking-wider text-muted-foreground mb-1">
              {t('vol3.levelLadder', lang)}
            </div>
            <div class="flex flex-wrap gap-1">
              {#each act.caps as cap, idx (`${act.id}-${idx}`)}
                <span
                  class="rounded bg-[var(--surface-elevated)] border border-border/60 px-1.5 py-0.5 font-mono text-[11px] font-semibold tabular-nums text-foreground"
                >
                  {cap}
                </span>
              {/each}
            </div>
          </div>
        </DirectoryCard>
      {/each}
    </div>

    <div class="grid gap-4 md:grid-cols-2 mb-6">
      <DirectoryCard title={t('vol3.megaHeading', lang)}>
        <p class="m-0 text-[13px] text-muted-foreground leading-relaxed mb-3">{megaSummary}</p>
        <SpeciesList items={data.megaOrigin.bossStones} tone="amber" />
      </DirectoryCard>

      <DirectoryCard title={t('vol3.saveHeading', lang)}>
        <p class="m-0 text-[13px] text-muted-foreground leading-relaxed mb-3">{saveSummary}</p>
        <div class="font-mono text-[10.5px] uppercase tracking-wider text-muted-foreground mb-1.5">
          {t('vol3.wildStarters', lang)}
        </div>
        <SpeciesList items={data.summary.bw1Starters} tone="green" />
      </DirectoryCard>
    </div>

    <DirectoryCard title={t('vol3.milestonesHeading', lang)}>
      <div class="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {#each data.milestones as ms (ms.id)}
          <div class="rounded-lg border border-border/70 bg-[var(--surface-elevated)] p-3 flex flex-col gap-1">
            <div class="flex items-center justify-between gap-2 font-mono text-[10px] font-bold uppercase">
              <span class="text-sky-700 dark:text-sky-400">{ms.act}</span>
              <span class="text-muted-foreground">{ms.when}</span>
            </div>
            <div class="text-[13.5px] font-bold text-foreground">{ms.title}</div>
            <p class="m-0 text-[12px] text-muted-foreground leading-snug">{ms.detail}</p>
          </div>
        {/each}
      </div>
    </DirectoryCard>
  {:else if activeTab === 'succession'}
    <SearchResults
      bind:query={successionQuery}
      label={t('vol3.filterSuccession', lang)}
      count={filteredSuccession.length}
    >
      {#snippet toolbar()}<p class="m-0 text-[13px] text-muted-foreground max-w-[68ch]">
          {t('vol3.successionDesc', lang)}
        </p>{/snippet}
      <div class="grid gap-3.5 md:grid-cols-2">
        {#each filteredSuccession as row (row.location)}
          <DirectoryCard title={row.location} badge={row.hasOverlay ? overlayBadge : ''}>
            <p class="m-0 text-[12.5px] text-muted-foreground leading-snug">{row.note}</p>
            <SpeciesList label={t('vol3.anchorsLabel', lang)} items={row.anchors} tone="green" />
            <SpeciesList label={t('vol3.migratedLabel', lang)} items={row.migratedOut} tone="amber" />
            <SpeciesList label={t('vol3.newcomersLabel', lang)} items={row.newcomers} tone="blue" />
          </DirectoryCard>
        {/each}
      </div>
    </SearchResults>
  {:else if activeTab === 'routes'}
    <EncounterDirectory
      routes={filteredRoutes}
      exact={routeQuery === targetRoute}
      bind:query={routeQuery}
      label={t('vol3.filterRoutes', lang)}
    >
      {#snippet toolbar()}
        <SegmentedControl
          label={t('vol3.allSplits', lang)}
          options={[t('vol3.allSplits', lang), ...splits.map((sp) => 'S' + sp)]}
          bind:selected={
            () => (splitFilter === 'all' ? 0 : splits.indexOf(splitFilter) + 1),
            (i) => (splitFilter = splits[i - 1] ?? 'all')
          }
        />
      {/snippet}
    </EncounterDirectory>
  {:else if activeTab === 'bosses'}
    <div class="grid gap-4 mb-8">
      {#each bosses as boss (boss.id)}
        <BattleSpread {boss} anchorId={`directory-vol3-boss-${encodeURIComponent(boss.name)}`} />
        {#if 'bw2Contrast' in boss}
          <div class="text-sm text-muted-foreground">{boss.bw1Lesson} {boss.bw2Contrast}</div>
        {/if}
      {/each}
    </div>
    <DirectoryCard title={t('vol3.staticsHeading', lang)}>
      <p class="m-0 text-[13px] text-muted-foreground mb-3">{t('vol3.staticsDesc', lang)}</p>
      {#each data.statics.linked.filter((item) => !item.requiresBw1Clear) as item (item.species)}
        <LegendaryCard st={item} id={`directory-vol3-static-${encodeURIComponent(item.species)}`} />
      {/each}
      <div class="grid gap-2 sm:grid-cols-3 text-[12px]">
        {#each eraExclusiveGroups as group (group.id)}
          <div class="rounded-lg border border-border/60 p-2.5">
            <div class="font-mono text-[10px] font-bold uppercase text-muted-foreground mb-1">{group.label}</div>
            <div class="text-foreground">{group.items.join(', ')}</div>
          </div>
        {/each}
      </div>
    </DirectoryCard>
  {:else}
    <RegionDirectory region={reunionDirectory()} exact={johtoQuery === targetJohto} bind:query={johtoQuery} />
  {/if}
</section>
