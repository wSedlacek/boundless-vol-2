<script lang="ts">
  import '../styles/views/profile.css';
  import { guideWindow } from '$lib/guide/guide-window';
  import EffectTask from './EffectTask.svelte';
  import { Cause, Effect, Exit } from 'effect';
  import { parallel } from '$lib/tasks';
  import { VIEW_IMPORT_RETRY_DELAY_MS, isLikelyDynamicImportError, triggerStaleAssetReload } from '$lib/lazy-recovery';
  import type { LazyErrorInput } from '$lib/lazy-recovery';
  import { Button } from '$lib/components/ui/button';
  import { tick, untrack } from 'svelte';
  import { observeGuideIcons } from '../lib/assets';
  import { loadCore, loadDex, loadPfData, loadTrMons } from '../lib/data';
  import { TOOL_PAGE_BY_ID } from '../lib/page-routes';
  import type { ToolPageId } from '../lib/page-routes';
  import { initProfileEngine } from '../lib/profile-engine';
  import ProfileTools from './ProfileTools.svelte';
  import { confirmation } from '$lib/profile-controls.svelte';
  import { appState } from '../lib/state.svelte';

  let { onReady, onFailure }: { onReady?: () => void; onFailure?: (stale?: boolean) => void } = $props();

  interface DirectoryCard {
    id: ToolPageId | 'patcher';
    path: string;
    title: string;
    eyebrow: string;
    icon: string;
    iconTone?: string | undefined;
    isLucide?: boolean | undefined;
  }

  function cardFromTool(
    id: ToolPageId,
    titleOverride?: string,
    eyebrowOverride?: string,
    iconOverride?: { icon: string; iconTone?: string; isLucide?: boolean },
  ): DirectoryCard | null {
    const def = TOOL_PAGE_BY_ID[id];
    if (!def) {
      return null;
    }
    return {
      id: def.id,
      path: def.path,
      title: titleOverride ?? def.shortTitle,
      eyebrow: eyebrowOverride ?? def.eyebrow,
      icon: iconOverride?.icon ?? def.icon,
      iconTone: iconOverride?.iconTone ?? def.iconTone,
      isLucide: iconOverride?.isLucide,
    };
  }

  // Deduplicated 3-group IA (Active Play / Utilities / Setup & Extras); no redundant /tools/completion stub
  const toolGroupsWithPages: ReadonlyArray<{ id: string; code: string; title: string; cards: DirectoryCard[] }> = [
    {
      id: 'active',
      code: '01',
      title: 'Active Play',
      cards: [
        cardFromTool('calc', 'Damage Calc', undefined, {
          icon: 'icon-[lucide--swords]',
          iconTone: 'ui-ic-red',
          isLucide: true,
        }),
        cardFromTool('profile', 'Profile, Team & Boxes', 'Trainer Card · Party · Type Coverage · 40 PC Boxes'),
        cardFromTool('sync', 'LiveSync', 'C-Gear Wi-Fi · Local .sav\u00A0·\u00A0.dsv\u00A0·\u00A0.srm'),
      ].filter((x): x is DirectoryCard => Boolean(x)),
    },
    {
      id: 'utilities',
      code: '02',
      title: 'Utilities',
      cards: [
        cardFromTool('shiny', 'Shiny Hunt'),
        cardFromTool('trainers', 'Trainer Dex', undefined, {
          icon: 'icon-[lucide--users]',
          iconTone: 'ui-ic-sky',
          isLucide: true,
        }),
        cardFromTool('compare', 'Comparator'),
      ].filter((x): x is DirectoryCard => Boolean(x)),
    },
    {
      id: 'setup',
      code: '03',
      title: 'Setup & Extras',
      cards: [
        {
          id: 'patcher',
          path: '/patcher',
          title: '3DS Patcher',
          eyebrow: 'Clean Black 2 .nds to New 3DS .cia, in-browser',
          icon: 'icon-[lucide--download]',
          iconTone: 'ui-ic-gold',
          isLucide: true,
        },
        cardFromTool('vault', 'Save Vault & Memory Link'),
        cardFromTool('unova', 'Unova Connect'),
        cardFromTool('journal', 'Session Journal'),
      ].filter((x): x is DirectoryCard => Boolean(x)),
    },
  ];

  let isIndex = $derived(appState.activeToolPage === 'all');

  function openToolPage(pageId: ToolPageId) {
    guideWindow().setGuideView?.('profile', pageId);
  }

  const loadProfileData = Effect.all([loadCore, loadDex, loadTrMons, loadPfData], parallel);

  const initializeProfile = Effect.gen(function* initializeProfileProgram() {
    let first = yield* Effect.exit(loadProfileData);

    if (Exit.isFailure(first)) {
      const firstCause = Cause.squash(first.cause) as LazyErrorInput;

      if (isLikelyDynamicImportError(firstCause) && triggerStaleAssetReload()) {
        return;
      }

      const isOnline = typeof navigator === 'undefined' || navigator.onLine !== false;

      if (isOnline) {
        yield* Effect.sleep(`${VIEW_IMPORT_RETRY_DELAY_MS} millis`);
        first = yield* Effect.exit(loadProfileData);
      }

      if (Exit.isFailure(first)) {
        const finalCause = Cause.squash(first.cause) as LazyErrorInput;
        const stale = isLikelyDynamicImportError(finalCause) || isLikelyDynamicImportError(firstCause);

        if (stale && triggerStaleAssetReload()) {
          return;
        }

        yield* Effect.logError('Failed to load Trainer Profile suite', first.cause);
        onFailure?.(stale);

        return;
      }
    }

    yield* Effect.promise(tick);
    const deps = guideWindow().__bb2GetProfileDeps ? guideWindow().__bb2GetProfileDeps?.() : null;

    if (deps) {
      initProfileEngine(deps);
    }

    appState.profileLoaded = true;
    onReady?.();
  }).pipe(
    Effect.catchCause((cause) =>
      Effect.gen(function* reportProfileFailure() {
        const squashed = Cause.squash(cause) as LazyErrorInput;
        const stale = isLikelyDynamicImportError(squashed);

        if (stale && triggerStaleAssetReload()) {
          return;
        }

        yield* Effect.logError('Failed to load Trainer Profile suite', cause);
        onFailure?.(stale);
      }),
    ),
  );

  // Only the current route can run page-specific effects, even after a slow import.
  $effect(() => {
    if (!appState.profileLoaded || appState.view !== 'profile') {
      return;
    }

    const page = appState.activeToolPage;
    untrack(() => {
      guideWindow().refreshToolPage?.(page);
    });

    return () => {
      confirmation.current = null;
      // Tracker / completion lives in the shared guide modal  -  never leave it open
      // Over Pokédex or other outer pages when leaving a tool route.
      guideWindow().closeGuideModal?.();
      guideWindow().pfCloseShareModal?.();
      guideWindow().ucCloseSettings?.();
      guideWindow().ucCloseProfileModal?.();
      guideWindow().lsCloseQrScanner?.();
    };
  });
</script>

<EffectTask task={initializeProfile} />

{#if appState.profileLoaded}
  {#if isIndex}
    <nav
      class="tools-index flex flex-col gap-6 w-full max-w-[1200px] box-border [margin:6px_auto_28px] max-tablet:mb-4 py-0 px-4.5"
      aria-label="All tools"
      {@attach observeGuideIcons}
    >
      {#each toolGroupsWithPages as grp (grp.id)}
        <section class="tools-index-grp">
          <div class="flex items-center justify-between gap-2 pb-2 mb-2.5 border-b border-border">
            <h3
              class="tools-index-hdr m-0! font-mono text-[10.5px] font-bold tracking-[0.14em] uppercase text-milestone-fg flex items-center gap-2"
            >
              <span class="text-muted-foreground tabular-nums">{grp.code}</span>
              <span>{grp.title}</span>
            </h3>
            <span
              class="font-mono text-[10px] font-bold tracking-[0.08em] uppercase text-muted-foreground tabular-nums"
            >
              {String(grp.cards.length).padStart(2, '0')} Tools
            </span>
          </div>
          <div
            class={[
              'tools-index-grid grid gap-2.5',
              grp.cards.length === 4 ? 'grid-cols-1 sm:grid-cols-2' : 'grid-cols-1 sm:grid-cols-2 lg:grid-cols-3',
            ]}
          >
            {#each grp.cards as card (card.id)}
              <Button
                size="auto"
                variant="ghost"
                class={[
                  'tools-index-item ed-tool-ledger-item text-left rounded-lg border border-border bg-card hover:border-primary hover:bg-[var(--surface-elevated)]',
                  { 'is-profile-home': card.id === 'profile' },
                ]}
                href={card.path}
                data-view-transition
                onclick={(e) => {
                  e.preventDefault();
                  if (card.id === 'patcher') {
                    guideWindow().setGuideView?.('patcher');
                  } else {
                    openToolPage(card.id);
                  }
                }}
              >
                <span
                  class="tools-index-ic flex-[0_0_38px] h-9.5 grid place-items-center rounded-[7px] border border-border bg-[var(--surface-elevated)]"
                >
                  {#if card.isLucide}
                    <span aria-hidden="true" class={['ui-ic', card.iconTone || '', card.icon]}></span>
                  {:else}
                    <svg class="ui-ic {card.iconTone || ''}" aria-hidden="true"><use href="#ic-{card.icon}" /></svg>
                  {/if}
                </span>
                <span class="tools-index-txt flex-auto min-w-0 flex flex-col gap-0.5">
                  <b class="text-foreground tracking-[-0.01em]">{card.title}</b>
                  <span class="text-muted-foreground">{card.eyebrow}</span>
                </span>
                <span
                  class="tools-index-arr icon-[lucide--chevron-right] size-3.5 shrink-0 text-muted-foreground opacity-65"
                  aria-hidden="true"
                ></span>
              </Button>
            {/each}
          </div>
        </section>
      {/each}
    </nav>
  {/if}
{/if}

<div
  class="pf-host contents [&>.pf-shell]:contents"
  hidden={isIndex || !appState.profileLoaded || appState.view !== 'profile'}
  {@attach observeGuideIcons}
>
  <ProfileTools />
</div>

<style>
  :global(.ed-tool-ledger-item) {
    min-height: 64px;
    padding: 12px 14px;
    border-radius: 8px;
    box-shadow: none;
    transition:
      border-color 0.14s ease,
      background-color 0.14s ease;
  }

  :global(.ed-tool-ledger-item:hover .tools-index-arr) {
    color: var(--milestone-fg);
  }
</style>
