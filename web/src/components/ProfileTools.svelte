<script lang="ts">
  import type { Component } from 'svelte';
  import { getLang, t } from '$lib/i18n';
  import { lookupInstantTranslation } from '$lib/i18n-content';
  import { untrack } from 'svelte';
  import type { ProfileActions } from '$lib/profile-controls.svelte';
  import { resilientLazyModule } from '$lib/tasks';
  import ToolRoute from './tool-route.svelte';
  import ViewLoadError from './ViewLoadError.svelte';
  import LiveSyncNetworkDiagram from './LiveSyncNetworkDiagram.svelte';
  import * as Field from '$lib/components/ui/field';
  import * as InputGroup from '$lib/components/ui/input-group';
  import * as RadioGroup from '$lib/components/ui/radio-group';
  import { Card, CardHeader } from '$lib/components/ui/card';
  import { Badge } from '$lib/components/ui/badge';
  import { Skeleton } from '$lib/components/ui/skeleton';
  import { Switch } from '$lib/components/ui/switch';
  import * as Tabs from '$lib/components/ui/tabs';
  import { Separator } from '$lib/components/ui/separator';
  import { ConfirmDeleteDialog } from '$lib/components/ui-extras/confirm-delete-dialog/index.js';
  import { Button, buttonVariants } from '$lib/components/ui/button';
  import { Input } from '$lib/components/ui/input';
  import { Label } from '$lib/components/ui/label';
  import { Checkbox } from '$lib/components/ui/checkbox';
  import * as NativeSelect from '$lib/components/ui/native-select';
  import { BLANK_GIF } from '../lib/assets';
  import { livePeers } from '../lib/live-location';
  import {
    dexPlanOptions,
    profileChecks,
    profileTabs,
    confirmation,
    setCompletionFilter,
  } from '$lib/profile-controls.svelte';

  // The lazy engine installs these handlers after the profile data is ready.
  const liveLabel = 'LiveSync';
  const api: Window &
    Partial<ProfileActions> & {
      pfSetObsLayout?: (key: 'layout' | 'dir', val: string) => void;
      pfCopyObsOverlayUrl?: () => void;
    } = window;

  let obsMenuOpen = $state(false);
  let obsLayout = $state<'both' | 'team' | 'badges'>('both');
  let obsDir = $state<'row' | 'col'>('row');
  let peerHostInput = $state('');
  let peerLabelInput = $state('');

  function plannerLabel(label: 'Breeding ·' | 'Events') {
    const lang = getLang();
    return lang === 'en' ? label : (lookupInstantTranslation(label, lang) ?? label);
  }

  function handleAddPeer() {
    const ok = api.lsAddPeer?.(peerHostInput, peerLabelInput);
    if (ok) {
      peerHostInput = '';
      peerLabelInput = '';
    }
  }

  try {
    const raw = typeof localStorage === 'undefined' ? null : localStorage.getItem('bb2_obs_layout_v1');
    if (raw) {
      const parsed = JSON.parse(raw);
      if (parsed?.layout === 'team' || parsed?.layout === 'badges' || parsed?.layout === 'both') {
        obsLayout = parsed.layout;
      }
      if (parsed?.dir === 'col' || parsed?.dir === 'row') {
        obsDir = parsed.dir;
      }
    }
  } catch {
    /* ignore storage error */
  }

  let WorkbenchComp = $state.raw<Component<{ autoOpen?: boolean }> | null>(null);
  let workbenchError = $state<{ readonly stale: boolean } | null>(null);
  let showWorkbench = $state(
    typeof location !== 'undefined' && new URLSearchParams(location.search).get('workbench') === '1',
  );
  const workbenchModule = resilientLazyModule(
    () => import('./TrainerWorkbench.svelte'),
    (mod) => {
      workbenchError = null;
      WorkbenchComp = mod.default;
    },
    {
      isActive: () => showWorkbench,
      onStart: () => {
        workbenchError = null;
      },
      onError: (stale) => {
        workbenchError = { stale };
      },
    },
  );

  $effect(() => {
    if (showWorkbench && !WorkbenchComp && !workbenchError) {
      untrack(() => void workbenchModule.load());
    }
  });

  const TYPE_ABBR: Readonly<Record<string, string>> = {
    Normal: 'NORM',
    Fire: 'FIRE',
    Water: 'WATR',
    Grass: 'GRAS',
    Electric: 'ELEC',
    Ice: 'ICE',
    Fighting: 'FGHT',
    Poison: 'POIS',
    Ground: 'GRND',
    Flying: 'FLY',
    Psychic: 'PSYC',
    Bug: 'BUG',
    Rock: 'ROCK',
    Ghost: 'GHST',
    Dragon: 'DRAG',
    Dark: 'DARK',
    Steel: 'STEL',
    Fairy: 'FAIR',
  };

  function annotateCovLabels(node: HTMLElement) {
    const apply = () => {
      node.querySelectorAll<HTMLElement>('.pf-cov-top').forEach((top) => {
        if (top.querySelector('.pf-cov-type-lbl')) {
          return;
        }
        const img = top.querySelector<HTMLElement>('.t-img');
        const full = img?.getAttribute('aria-label') || img?.getAttribute('title') || '';
        if (!full) {
          return;
        }
        const lbl = document.createElement('span');
        lbl.className = 'pf-cov-type-lbl';
        lbl.textContent = TYPE_ABBR[full] ?? full.slice(0, 4).toUpperCase();
        img?.insertAdjacentElement('afterend', lbl);
      });
    };
    apply();
    const obs = new MutationObserver(apply);
    obs.observe(node, { childList: true });
    return () => obs.disconnect();
  }
</script>

{#snippet missingDexLabel()}
  <span>Missing Dex</span>
{/snippet}

<section class="pf-shell w-full max-w-[1200px] min-w-0 box-border [margin:12px_auto_28px] py-0 px-4.5">
  <!-- PAGE: 3DS LIVESYNC & SAVE IMPORT (settings only; profile opens from the card) -->
  <ToolRoute page="sync">
    <div class="pf-tc pf-tc-open relative" id="pf-trainer-card">
      <button
        type="button"
        class="absolute inset-0 z-0 cursor-pointer rounded-[inherit] border-0 bg-transparent focus-visible:outline-2! focus-visible:outline-offset-[-2px]! focus-visible:outline-ring! focus-visible:shadow-none!"
        aria-label="Open Trainer Profile"
        onclick={() => {
          api.setGuideView?.('profile', 'profile');
        }}
      ></button>
      <div
        class="pf-tc-top pointer-events-none relative z-[1] flex items-center justify-between gap-2.5 flex-wrap mb-[11px]"
      >
        <div class="pf-tc-id">
          <div class="pf-tc-ava" id="pf-tc-ava">
            <span aria-hidden="true" class="ui-ic ui-ic-red icon-[lucide--user]"></span>
          </div>
          <div>
            <div class="pf-tc-name">
              <span id="pf-tc-name">Trainer Profile</span>
              <span class="pf-tc-stars inline-flex gap-1">
                <span class="pf-star" id="pf-star-u" title="Unova Champion Cleared">U★</span>
                <span class="pf-star" id="pf-star-j" title="Johto Champion Cleared">J★</span>
              </span>
            </div>
            <div class="pf-muted pf-tc-sub" id="pf-tc-sub"></div>
          </div>
        </div>
        <div class="pf-row pf-tc-actions">
          <Badge variant="outline" class="pf-pill" id="pf-source-pill" hidden></Badge>
          <Button
            variant="destructive"
            size="sm"
            type="button"
            class="pointer-events-auto relative z-10"
            id="pf-clear-sync-btn"
            hidden
            onclick={() => {
              api.pfClearSyncedData?.();
            }}
          >
            Clear Imported Save
          </Button>
          <span
            class="pf-tc-go inline-flex items-center gap-0.5 text-xs font-bold text-foreground whitespace-nowrap"
            aria-hidden="true"
          >
            Profile
            <span aria-hidden="true" class="icon-[lucide--chevron-right] size-3.5 shrink-0 text-muted-foreground"
            ></span>
          </span>
        </div>
        <span
          class="pf-tc-empty-chev icon-[lucide--chevron-right] size-4 shrink-0 text-muted-foreground"
          aria-hidden="true"
        ></span>
      </div>
      <div
        class="pf-tc-meta pointer-events-none relative z-[1] grid grid-cols-[repeat(5,_minmax(0,_1fr))] gap-px bg-[var(--border)] border-t border-border"
      >
        <div class="pf-tc-kv"><span>Trainer ID</span><b id="pf-kv-tid"> - </b></div>
        <div class="pf-tc-kv"><span>Play Time</span><b id="pf-kv-time"> - </b></div>
        <div class="pf-tc-kv"><span>Money</span><b id="pf-kv-money"> - </b></div>
        <div class="pf-tc-kv"><span>Difficulty / Starter</span><b id="pf-kv-mode">Normal</b></div>
        <div class="pf-tc-kv"><span>Current Location</span><b id="pf-kv-loc"> - </b></div>
      </div>
    </div>

    <div class="pf-grid-2 pf-sync-grid">
      <!-- 3DS C-Gear LiveSync Column -->
      <Card size="sm" class="gap-0 pf-card pf-sync-card" id="pf-ls-card">
        <div class="pf-sc-head flex items-center justify-between gap-2.5">
          <div class="pf-sc-id">
            <span class="pf-sc-orb" aria-hidden="true">
              <svg
                width="17"
                height="17"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2.1"
                stroke-linecap="round"
                stroke-linejoin="round"
                aria-hidden="true"
              >
                <path d="M5 12.55a11 11 0 0 1 14.08 0" />
                <path d="M1.42 9a16 16 0 0 1 21.16 0" />
                <path d="M8.53 16.11a6 6 0 0 1 6.95 0" />
                <circle cx="12" cy="20" r="1" fill="currentColor" />
              </svg>
            </span>
            <div class="pf-sc-titles min-w-0">
              <h3>3DS LiveSync</h3>
              <div
                class="pf-sc-sub text-xs text-muted-foreground mt-px whitespace-nowrap overflow-hidden text-ellipsis"
              >
                Tap C-Gear, then ONLINE on your 3DS
              </div>
            </div>
          </div>
          <Badge variant="outline" class="pf-pill" id="ls-status-pill">Offline</Badge>
        </div>

        <Button
          variant="outline"
          size="lg"
          type="button"
          class="pf-qr-hero h-auto whitespace-normal"
          id="ls-qr-btn"
          onclick={() => {
            api.lsOpenQrScanner?.();
          }}
        >
          <span
            class="pf-qr-ico w-9 h-9 rounded-[6px] shrink-0 inline-flex items-center justify-center"
            aria-hidden="true"
          >
            <svg
              width="18"
              height="18"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2.1"
              stroke-linecap="round"
              stroke-linejoin="round"
              aria-hidden="true"
            >
              <rect x="3" y="3" width="7" height="7" rx="1.5" />
              <rect x="14" y="3" width="7" height="7" rx="1.5" />
              <rect x="3" y="14" width="7" height="7" rx="1.5" />
              <path d="M14 14h3v3h-3z" />
              <path d="M20 14v3h-3" />
              <path d="M14 20h6" />
            </svg>
          </span>
          <span class="pf-qr-copy">
            <b>Scan 3DS QR Code</b>
            <span>Instant wireless connect via camera</span>
          </span>
          <span class="pf-qr-arr icon-[lucide--chevron-right] size-4 shrink-0" aria-hidden="true"></span>
        </Button>

        <div
          class="pf-or-div flex items-center gap-2.5 font-mono text-[10px] font-bold uppercase tracking-[0.1em] text-muted-foreground -my-0.5"
        >
          or enter your 3DS LAN IP
        </div>

        <div
          class="pf-conn-bar flex items-center gap-1.5 p-1 rounded-[6px] border border-border bg-[var(--background)] transition-colors"
        >
          <Input
            type="text"
            class="flex-1 min-w-0 h-7 min-h-7 border-0 bg-transparent dark:bg-transparent shadow-none ring-0 focus-visible:ring-0 focus-visible:border-transparent rounded-[4px] px-2.5 py-0 font-mono text-[12.5px] font-bold"
            id="ls-host-input"
            aria-label="3DS LAN IP address"
            value=""
            placeholder="10.0.0.46 or 192.168.1.42"
            autocomplete="off"
            autocorrect="off"
            autocapitalize="off"
            spellcheck="false"
            onkeydown={(event) => {
              if (event.key === 'Enter') {
                event.preventDefault();
                api.lsToggleConnect?.();
              }
            }}
          />
          <Button
            variant="default"
            size="sm"
            type="button"
            class="shrink-0"
            id="ls-connect-btn"
            onclick={() => {
              api.lsToggleConnect?.();
            }}
          >
            Connect
          </Button>
        </div>

        <div class="pf-ls-live-tools" id="pf-ls-live-tools" hidden>
          <Button
            variant="outline"
            size="sm"
            type="button"
            class="w-full"
            id="ls-snap-btn"
            disabled
            onclick={() => {
              api.lsRequestSnapshot?.();
            }}
          >
            <span aria-hidden="true" class="ui-ic icon-[lucide--refresh-cw]"></span> Refresh
          </Button>
          <Button
            variant="outline"
            size="sm"
            type="button"
            class="w-full"
            id="ls-boxes-btn"
            disabled
            onclick={() => {
              api.lsFetchBoxes?.();
            }}
          >
            <span aria-hidden="true" class="ui-ic ui-ic-amber icon-[lucide--box]"></span> 40 Boxes
          </Button>
          <Button
            variant="outline"
            size="sm"
            type="button"
            class="w-full"
            id="ls-dl-sav-btn"
            disabled
            onclick={() => {
              api.lsDownload3dsSave?.();
            }}
          >
            <span aria-hidden="true" class="ui-ic ui-ic-sky icon-[lucide--save]"></span> Backup .sav
          </Button>
        </div>

        <Label
          class="pf-toggle-row flex items-center justify-between gap-2.5 py-2 px-3 rounded-[6px] cursor-pointer bg-[var(--surface-elevated)] border border-border"
        >
          <span class="pf-toggle-lbl min-w-0">
            <b>Auto-Follow Battles &amp; Zones</b>
            <span>Auto-scrolls guide &amp; checks off progress live</span>
          </span>
          <Switch
            class="p-0 data-checked:bg-emerald-600"
            aria-label="Auto-Follow Battles &amp; Zones"
            id="ls-autofollow-cb"
            checked={profileChecks['ls-autofollow-cb']}
            onCheckedChange={(checked) => {
              profileChecks['ls-autofollow-cb'] = checked;
              api.lsSetAutoFollow?.(checked);
            }}
          />
        </Label>

        <div class="pf-ls-peers">
          <div class="pf-ls-peers-hdr">
            <span class="pf-ls-peers-title">Watch Other 3DS Sessions (Map)</span>
            {#if $livePeers.length > 0}
              <span class="pf-ls-peers-cnt">{$livePeers.length}/6</span>
            {/if}
          </div>
          <div class="pf-ls-peers-form">
            <Input
              type="text"
              class="flex-1 min-w-0 h-7 min-h-7 border-0 bg-transparent dark:bg-transparent shadow-none ring-0 focus-visible:ring-0 focus-visible:border-transparent rounded-[4px] px-2 py-0 font-mono text-[11.5px]"
              aria-label="Additional 3DS LAN IP address"
              placeholder="10.0.0.48 or 192.168.1.48"
              bind:value={peerHostInput}
              autocomplete="off"
              autocorrect="off"
              autocapitalize="off"
              spellcheck="false"
              onkeydown={(event) => {
                if (event.key === 'Enter') {
                  event.preventDefault();
                  handleAddPeer();
                }
              }}
            />
            <Input
              type="text"
              class="w-24 shrink-0 h-7 min-h-7 border-0 border-l border-border bg-transparent dark:bg-transparent shadow-none ring-0 focus-visible:ring-0 focus-visible:border-transparent rounded-none px-2 py-0 text-[11.5px]"
              aria-label="Optional session name"
              placeholder="Name"
              bind:value={peerLabelInput}
              autocomplete="off"
              spellcheck="false"
              onkeydown={(event) => {
                if (event.key === 'Enter') {
                  event.preventDefault();
                  handleAddPeer();
                }
              }}
            />
            <Button
              variant="outline"
              size="sm"
              type="button"
              class="shrink-0 h-7 px-2.5 text-[11px]"
              onclick={handleAddPeer}
            >
              Add
            </Button>
          </div>
          {#if $livePeers.length > 0}
            <div class="pf-ls-peer-list">
              {#each $livePeers as peer (peer.id)}
                <div class="pf-ls-peer-row">
                  <span
                    class={['pf-ls-peer-dot', { 'is-live': peer.connected }]}
                    style:background={peer.color}
                    aria-hidden="true"
                  ></span>
                  <span class="pf-ls-peer-name" title="{peer.label} ({peer.host})">{peer.label}</span>
                  <span class="pf-ls-peer-loc">
                    {peer.zoneName ||
                      (peer.status === 'live' ? 'Connected' : peer.status === 'connecting' ? 'Connecting…' : 'Offline')}
                  </span>
                  <Button
                    variant="ghost"
                    size="sm"
                    type="button"
                    class="h-6 px-1.5 text-[10.5px] shrink-0"
                    disabled={peer.zoneId === null}
                    onclick={() => api.lsFocusPeerOnMap?.(peer.id)}
                    title="Show {peer.label} on map"
                  >
                    Map
                  </Button>
                  <Button
                    variant="ghost"
                    size="sm"
                    type="button"
                    class="h-6 w-6 p-0 text-[12px] shrink-0 text-muted-foreground hover:text-destructive"
                    aria-label="Remove {peer.label}"
                    title="Stop watching {peer.label}"
                    onclick={() => api.lsRemovePeer?.(peer.id)}
                  >
                    ×
                  </Button>
                </div>
              {/each}
            </div>
          {/if}
        </div>

        <div class="pf-ls-foot" id="pf-ls-foot">
          <span class="pf-ls-dot size-2 rounded-full shrink-0 bg-muted-foreground/60" aria-hidden="true"></span>
          <span
            class="pf-ls-msg text-xs font-medium text-muted-foreground leading-snug line-clamp-2 overflow-hidden"
            id="ls-msg"
          >
            Ready · Scan the 3DS QR code or enter your 3DS LAN IP
          </span>
        </div>
      </Card>

      <!-- Local .sav / .dsv / .srm Import & Auto-Sync Column -->
      <Card size="sm" class="gap-0 pf-card pf-sav-card">
        <div class="pf-sc-head flex items-center justify-between gap-2.5">
          <div class="pf-sc-id">
            <span class="pf-sc-orb is-sav" aria-hidden="true">
              <svg
                width="17"
                height="17"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2.1"
                stroke-linecap="round"
                stroke-linejoin="round"
                aria-hidden="true"
              >
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                <polyline points="14 2 14 8 20 8" />
                <path d="M12 18v-6" />
                <path d="M9 15l3-3 3 3" />
              </svg>
            </span>
            <div class="pf-sc-titles min-w-0">
              <h3>Local Save File</h3>
              <div
                class="pf-sc-sub text-xs text-muted-foreground mt-px whitespace-nowrap overflow-hidden text-ellipsis"
              >
                melonDS · DeSmuME · TwilightMenu++ · RetroArch
              </div>
            </div>
          </div>
          <Badge variant="outline" class="pf-pill" id="sav-status-pill">No File</Badge>
        </div>

        <Label
          class="pf-sav-drop relative flex-1 flex flex-col items-center justify-center gap-2.5 border border-dashed border-border rounded-[6px] py-5 px-4 cursor-pointer bg-background text-center transition-colors has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-ring has-[:focus-visible]:ring-offset-1"
          id="pf-dropzone"
          for="pf-save-file"
        >
          <Input
            type="file"
            id="pf-save-file"
            accept=".sav,.dsv,.srm"
            class="sr-only"
            onchange={(event) => {
              api.pfHandleSaveInput?.(event.currentTarget);
            }}
          />
          <span
            class="pf-sav-drop-ico w-9 h-9 rounded-[6px] inline-flex items-center justify-center bg-[var(--surface-elevated)] border border-border text-milestone-fg transition-colors"
            aria-hidden="true"
          >
            <svg
              width="18"
              height="18"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2.1"
              stroke-linecap="round"
              stroke-linejoin="round"
              aria-hidden="true"
            >
              <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
              <polyline points="17 8 12 3 7 8" />
              <line x1="12" y1="3" x2="12" y2="15" />
            </svg>
          </span>
          <div class="pf-sav-drop-copy flex flex-col gap-1 items-center">
            <b>Drop your save file here</b>
            <span>Supports <code>.sav</code> <code>.dsv</code> <code>.srm</code> · Click to browse</span>
          </div>
          <span class={[buttonVariants({ variant: 'outline', size: 'sm' }), 'pf-sav-browse-pill mt-0.5']}>
            Choose File
          </span>
        </Label>

        <div
          class="pf-sav-foot flex items-center justify-between gap-2.5 min-h-11 box-border py-1.5 px-3 rounded-[6px] bg-[var(--surface-elevated)] border border-border"
        >
          <div class="pf-sav-privacy flex items-center gap-2 min-w-0 flex-1">
            <span aria-hidden="true" class="ui-ic ui-ic-emerald icon-[lucide--shield]"></span>
            <div class="pf-sav-priv-txt min-w-0">
              <b>100% Local in Browser</b>
              <span id="sav-msg">Never uploaded · Imports Party, 40 PC Boxes &amp; Dex</span>
            </div>
          </div>
          <Button
            variant="outline"
            size="sm"
            type="button"
            class="pf-sav-watch-btn"
            id="pf-autosync-btn"
            hidden
            onclick={() => {
              api.pfToggleFileAutoSync?.();
            }}
          >
            <span aria-hidden="true" class="ui-ic ui-ic-sky icon-[lucide--arrow-right-left]"></span>
            <span>Auto-Sync</span>
          </Button>
        </div>
      </Card>
    </div>

    <LiveSyncNetworkDiagram />
  </ToolRoute>

  <!-- PAGE: TRAINER PROFILE OVERVIEW (dashboard) -->
  <ToolRoute page="profile">
    <div id="pf-dashboard-root"></div>
  </ToolRoute>

  <!-- PAGE: COMPLETION TRACKER (opens shared tracker modal; pane is the fallback shell) -->
  <ToolRoute page="completion">
    <Card size="sm" class="gap-0 pf-card pf-completion-card">
      <CardHeader class="flex pf-card-hdr pf-tool-hdr">
        <h3>
          <span aria-hidden="true" class="ui-ic ui-ic-emerald icon-[lucide--trophy]"></span> Completion Tracker
        </h3>
      </CardHeader>
      <p class="pf-muted m-0 mb-3!">
        Same live checklist that powers Walkthrough checkmarks - Gym Badges, bosses, TMs, Hidden Grottos, gifts, and
        chapter objectives. Synced from LiveSync / imported saves.
      </p>
      <div class="pf-row gap-2! flex-wrap!">
        <Button
          variant="default"
          size="sm"
          type="button"
          onclick={() => {
            api.openTrackerModal?.();
          }}
        >
          <span aria-hidden="true" class="ui-ic icon-[lucide--trophy]"></span> Reopen Completion Dashboard
        </Button>
        <Button
          variant="outline"
          size="sm"
          type="button"
          onclick={() => {
            api.setGuideView?.('profile', 'profile');
          }}
        >
          <span aria-hidden="true" class="ui-ic icon-[lucide--chevron-left]"></span> Profile Overview
        </Button>
        <Button
          variant="outline"
          size="sm"
          type="button"
          onclick={() => {
            api.setGuideView?.('profile', 'team');
          }}
        >
          Team
        </Button>
        <Button
          variant="outline"
          size="sm"
          type="button"
          onclick={() => {
            api.setGuideView?.('profile', 'boxes');
          }}
        >
          Boxes
        </Button>
      </div>
    </Card>
  </ToolRoute>

  <!-- TAB 1B: UNOVA CONNECT (LEADERBOARDS, CLOUD SAVES, MYSTERY GIFTS, GTS) -->
  <ToolRoute page="unova">
    <div class="uc-workbench rounded-[8px] border border-border bg-card overflow-hidden">
      <div class="uc-hero" id="uc-hero">
        <div class="uc-hero-top flex items-center justify-between gap-3 flex-wrap">
          <div class="pf-sc-id">
            <span
              class="uc-orb w-9 h-9 rounded-[6px] shrink-0 inline-flex items-center justify-center bg-[var(--surface-elevated)] text-violet-fg border border-border"
              aria-hidden="true"
            >
              <svg
                width="17"
                height="17"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2.1"
                stroke-linecap="round"
                stroke-linejoin="round"
                aria-hidden="true"
              >
                <circle cx="12" cy="12" r="10" />
                <line x1="2" y1="12" x2="22" y2="12" />
                <path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z" />
              </svg>
            </span>
            <div class="pf-sc-titles min-w-0">
              <div class="uc-title-row">
                <h3>Unova Connect</h3>
                <Badge variant="outline" class="pf-pill" id="uc-health-pill">Checking…</Badge>
              </div>
              <div
                class="pf-sc-sub font-mono text-[11px] text-muted-foreground mt-0.5 whitespace-nowrap overflow-hidden text-ellipsis"
                id="uc-relay-lbl"
              >
                unova-link.arcanus-studio.workers.dev
              </div>
            </div>
          </div>
          <div class="pf-row uc-hero-actions">
            <Button
              variant="outline"
              size="sm"
              type="button"
              onclick={() => {
                api.ucToggleSettings?.();
              }}
              title="Configure Sync Key or custom Unova Link server"
            >
              <span aria-hidden="true" class="ui-ic icon-[lucide--settings]"></span> Sync Key
            </Button>
            <Button
              variant="outline"
              size="icon-sm"
              type="button"
              onclick={() => {
                api.ucRefreshActive?.();
              }}
              title="Refresh Unova Connect"
              aria-label="Refresh Unova Connect"
            >
              <span aria-hidden="true" class="ui-ic icon-[lucide--refresh-cw]"></span>
            </Button>
          </div>
        </div>
      </div>

      <Tabs.Root class="contents" value={profileTabs.connect} onValueChange={(v) => api.ucSetSubTab?.(v)}>
        <Tabs.List variant="guide" class="uc-subtabs" aria-label="Unova Connect Sections">
          <Tabs.Trigger class="uc-stab active" data-uctab="lb" value="lb">
            <span aria-hidden="true" class="ui-ic text-muted-foreground icon-[lucide--trophy]"></span> Leaderboards
          </Tabs.Trigger>
          <Tabs.Trigger class="uc-stab" data-uctab="saves" value="saves">
            <span aria-hidden="true" class="ui-ic text-muted-foreground icon-[lucide--cloud]"></span> Cloud Saves
          </Tabs.Trigger>
          <Tabs.Trigger class="uc-stab" data-uctab="gifts" value="gifts">
            <span aria-hidden="true" class="ui-ic text-muted-foreground icon-[lucide--gift]"></span> Mystery Gifts
            <span
              class="uc-cnt inline-flex items-center justify-center whitespace-nowrap h-4 leading-none px-1.5 rounded-[3px] font-mono text-[10px] font-bold bg-[var(--surface-elevated)] text-success border border-border box-border"
              id="uc-gifts-cnt"
              hidden
            >
              0
            </span>
          </Tabs.Trigger>
          <Tabs.Trigger class="uc-stab" data-uctab="gts" value="gts">
            <span aria-hidden="true" class="ui-ic text-muted-foreground icon-[lucide--globe]"></span> GTS
            <span
              class="uc-cnt inline-flex items-center justify-center whitespace-nowrap h-4 leading-none px-1.5 rounded-[3px] font-mono text-[10px] font-bold bg-[var(--surface-elevated)] text-success border border-border box-border"
              id="uc-gts-cnt"
              hidden
            >
              0
            </span>
          </Tabs.Trigger>
        </Tabs.List>
      </Tabs.Root>

      <!-- SUB-PANE 1: LEADERBOARDS -->
      <div class="uc-pane active" data-ucpane="lb">
        <div class="uc-toolbar flex items-center gap-2 flex-wrap px-4 py-2.5 border-b border-border bg-card">
          <NativeSelect.Root
            inline
            class="pf-select pf-select-sm"
            id="uc-lb-sort"
            aria-label="Sort leaderboard by"
            onchange={() => {
              api.ucLoadLeaderboard?.();
            }}
          >
            <NativeSelect.Option value="dexCaught">Sort: Pokédex Caught</NativeSelect.Option>
            <NativeSelect.Option value="shinies">Sort: Shinies</NativeSelect.Option>
            <NativeSelect.Option value="badges">Sort: Gym Badges</NativeSelect.Option>
            <NativeSelect.Option value="altForms">Sort: Alt Forms</NativeSelect.Option>
            <NativeSelect.Option value="legendaries">Sort: Legendaries</NativeSelect.Option>
            <NativeSelect.Option value="trainers">Sort: Trainers Defeated</NativeSelect.Option>
            <NativeSelect.Option value="items">Sort: Items Collected</NativeSelect.Option>
            <NativeSelect.Option value="zones">Sort: Zones Completed</NativeSelect.Option>
            <NativeSelect.Option value="playTime">Sort: Play Time</NativeSelect.Option>
            <NativeSelect.Option value="recent">Sort: Recently Updated</NativeSelect.Option>
          </NativeSelect.Root>
          <NativeSelect.Root
            inline
            class="pf-select pf-select-sm"
            id="uc-lb-game"
            aria-label="Filter leaderboard by game"
            onchange={() => {
              api.ucLoadLeaderboard?.();
            }}
          >
            <NativeSelect.Option value="boundless-b2">Boundless Black 2</NativeSelect.Option>
            <NativeSelect.Option value="bw2">Black 2 / White 2</NativeSelect.Option>
            <NativeSelect.Option value="all">All Games</NativeSelect.Option>
          </NativeSelect.Root>
          <Button
            variant="default"
            size="sm"
            type="button"
            class="ml-auto"
            id="uc-pub-btn"
            onclick={() => {
              api.ucPublishProfile?.();
            }}
          >
            <span aria-hidden="true" class="ui-ic icon-[lucide--cloud]"></span> Publish My Profile
          </Button>
        </div>
        <div id="uc-lb-list" class="uc-lb-list">
          <div class="loading-preview uc-empty">Loading Unova Connect leaderboards…</div>
        </div>
      </div>

      <!-- SUB-PANE 2: CLOUD SAVES -->
      <div class="uc-pane" data-ucpane="saves">
        <div class="uc-cs-upload">
          <div class="pf-row justify-between!">
            <b
              class="text-xs font-mono uppercase tracking-[0.1em] text-muted-foreground inline-flex items-center gap-1.5"
            >
              <span aria-hidden="true" class="ui-ic ui-ic-sky icon-[lucide--cloud]"></span> Upload 1 MiB Cloud Save
            </b>
            <Badge variant="outline" class="pf-pill" id="uc-cs-tok-pill">No Sync Key Yet</Badge>
          </div>
          <div class="pf-row">
            <Input
              type="text"
              class="pf-input flex-1!"
              id="uc-cs-label"
              aria-label="Cloud save backup label"
              placeholder="Backup label (e.g. Pre-Elite Four)"
            />
            <Button
              variant="default"
              size="sm"
              type="button"
              id="uc-cs-up-cur-btn"
              onclick={() => {
                api.ucUploadCurrentSave?.();
              }}
            >
              <span aria-hidden="true" class="ui-ic icon-[lucide--upload]"></span> Upload Active Save
            </Button>
            <Label
              class={[
                buttonVariants({ variant: 'outline', size: 'sm' }),
                'relative has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-ring has-[:focus-visible]:ring-offset-1',
              ]}
            >
              <span aria-hidden="true" class="ui-ic ui-ic-amber icon-[lucide--box]"></span> Upload .sav File
              <Input
                type="file"
                id="uc-cs-file-in"
                accept=".sav,.dsv,.srm"
                class="sr-only"
                onchange={(event) => {
                  api.ucUploadSaveFile?.(event.currentTarget);
                }}
              />
            </Label>
          </div>
          <div class="pf-muted text-xs!" id="uc-cs-msg">
            Supports full 1 MiB Boundless Black 2 saves. First upload automatically creates your Sync Key.
          </div>
        </div>
        <div id="uc-cs-list" class="uc-cs-list">
          <div class="uc-empty">
            <span>
              Upload a save or paste a Sync Key in
              <strong class="font-semibold text-foreground">Sync Key</strong>
              to view your Cloud Saves.
            </span>
          </div>
        </div>
      </div>

      <!-- SUB-PANE 3: MYSTERY GIFTS -->
      <div class="uc-pane" data-ucpane="gifts">
        <div
          class="uc-gift-filters flex flex-col sm:flex-row sm:items-center gap-2 px-3 py-2.5 sm:px-4 border-b border-border bg-card"
        >
          <div class="uc-gift-chips flex items-center gap-1.5 flex-wrap w-full sm:w-auto">
            <RadioGroup.Root
              class="contents"
              aria-label="Gift availability"
              value={profileTabs.gifts}
              onValueChange={(v) => api.ucSetGiftFilter?.(v)}
            >
              <RadioGroup.Item class={['uc-gfilt', { active: profileTabs.gifts === 'all' }]} value="all">
                All
              </RadioGroup.Item>
              <RadioGroup.Item class={['uc-gfilt', { active: profileTabs.gifts === 'active' }]} value="active">
                <svg class="ui-ic ui-ic-emerald" aria-hidden="true"><use href="#ic-dot" /></svg> Active Now
              </RadioGroup.Item>
              <RadioGroup.Item class={['uc-gfilt', { active: profileTabs.gifts === 'upcoming' }]} value="upcoming">
                <span aria-hidden="true" class="ui-ic icon-[lucide--calendar] opacity-75"></span> Upcoming
              </RadioGroup.Item>
              <RadioGroup.Item class={['uc-gfilt', { active: profileTabs.gifts === 'ended' }]} value="ended">
                Ended
              </RadioGroup.Item>
            </RadioGroup.Root>
          </div>
          <Input
            type="search"
            class="pf-input w-full! sm:flex-1! sm:min-w-[180px]!"
            id="uc-gift-q"
            aria-label="Search Mystery Gifts, Pokémon, or events"
            placeholder="Search gifts, Pokémon, events…"
            oninput={() => {
              api.ucRenderGifts?.();
            }}
          />
        </div>
        <div class="pf-muted text-xs! leading-relaxed px-3 py-2 sm:px-4 border-b border-border bg-background/50">
          Claim active gifts on 3DS:
          <b class="text-foreground">Main Menu</b>
          <span
            class="icon-[lucide--chevron-right] size-3 inline-block align-middle mx-0.5 opacity-60"
            aria-hidden="true"
          ></span>
          <b class="text-foreground">Mystery Gift</b>
          <span
            class="icon-[lucide--chevron-right] size-3 inline-block align-middle mx-0.5 opacity-60"
            aria-hidden="true"
          ></span>
          <b class="text-foreground">Receive Gift</b>
          <span
            class="icon-[lucide--chevron-right] size-3 inline-block align-middle mx-0.5 opacity-60"
            aria-hidden="true"
          ></span>
          <b class="text-foreground whitespace-nowrap">Get via Nintendo WFC</b>.
        </div>
        <div id="uc-gift-grid" class="uc-gift-grid p-3 sm:p-4">
          <div class="loading-preview uc-empty col-span-full!">Loading Mystery Gift calendar…</div>
        </div>
      </div>

      <!-- SUB-PANE 4: GTS BROWSER -->
      <div class="uc-pane" data-ucpane="gts">
        <div class="uc-toolbar flex items-center gap-2 flex-wrap px-3 py-2.5 sm:px-4 border-b border-border bg-card">
          <Input
            type="search"
            class="pf-input flex-1! min-w-[160px]!"
            id="uc-gts-offer-q"
            aria-label="Offered Pokémon"
            placeholder="Offered Pokémon..."
            oninput={() => {
              api.ucRenderGts?.();
            }}
          />
          <Input
            type="search"
            class="pf-input flex-1! min-w-[160px]!"
            id="uc-gts-want-q"
            aria-label="Wanted Pokémon"
            placeholder="Wanted Pokémon..."
            oninput={() => {
              api.ucRenderGts?.();
            }}
          />
          <Label
            class="pf-chip-toggle inline-flex items-center gap-1.5 box-border h-8 py-0 px-3 rounded-[6px] border border-border bg-[var(--surface-elevated)] text-muted-foreground text-xs font-semibold cursor-pointer select-none whitespace-nowrap transition-colors"
          >
            <Checkbox
              id="uc-gts-open"
              checked={profileChecks['uc-gts-open']}
              onCheckedChange={(checked) => {
                profileChecks['uc-gts-open'] = checked;
                api.ucLoadGts?.();
              }}
            /> Open Only
          </Label>
          <Button
            variant="outline"
            size="sm"
            type="button"
            onclick={() => {
              api.ucLoadGts?.();
            }}
          >
            <span aria-hidden="true" class="ui-ic icon-[lucide--refresh-cw]"></span> Refresh GTS
          </Button>
        </div>
        <div id="uc-gts-grid" class="uc-gts-grid p-3 sm:p-4">
          <div class="loading-preview uc-empty col-span-full!">Loading live GTS listings…</div>
        </div>
      </div>
    </div>
  </ToolRoute>

  <!-- TAB 2: TEAM & TYPE COVERAGE -->
  <ToolRoute page="team">
    <Card size="sm" class="gap-0 pf-card">
      <CardHeader class="flex pf-card-hdr pf-tool-hdr">
        <div class="pf-tool-hdr-l flex items-center gap-2 flex-wrap min-w-0 max-w-full">
          <h3>
            <span aria-hidden="true" class="ui-ic ui-ic-gold icon-[lucide--zap]"></span> Active Team &amp; Planner
          </h3>
          <Tabs.Root class="contents" value={profileTabs.party} onValueChange={(v) => api.pfSetTeamMode?.(v)}>
            <Tabs.List variant="guide" class="pf-seg-ctrl" id="pf-team-mode-bar" aria-label="Team Source">
              <Tabs.Trigger class="pf-seg-btn active" data-tmode="synced" value="synced">
                Synced Party
                <span
                  class="pf-seg-cnt py-0 px-1.5 rounded-full text-2xs font-black tabular-nums bg-muted text-muted-foreground"
                  id="pf-tm-synced-cnt"
                >
                  0
                </span>
              </Tabs.Trigger>
              <Tabs.Trigger class="pf-seg-btn" data-tmode="planner" value="planner">
                Team Planner
                <span
                  class="pf-seg-cnt py-0 px-1.5 rounded-full text-2xs font-black tabular-nums bg-muted text-muted-foreground"
                  id="pf-tm-plan-cnt"
                >
                  0
                </span>
              </Tabs.Trigger>
            </Tabs.List>
          </Tabs.Root>
        </div>
        <div class="pf-row pf-team-tools">
          <div class="pf-combo" id="pf-manual-add-combo" data-placeholder="Add Pokémon to Planner…"></div>
          <Button
            variant="outline"
            size="sm"
            type="button"
            id="pf-copy-to-plan-btn"
            hidden
            onclick={() => {
              api.pfCopySyncedToPlanner?.();
            }}
            title="Copy your live synced party into the editable Team Planner"
          >
            <span aria-hidden="true" class="ui-ic ui-ic-sky icon-[lucide--clipboard]"></span> Clone Synced
          </Button>
          <div class="relative inline-flex">
            <Button
              variant="outline"
              size="sm"
              type="button"
              aria-expanded={obsMenuOpen}
              aria-haspopup="dialog"
              onclick={() => {
                obsMenuOpen = !obsMenuOpen;
              }}
            >
              <span aria-hidden="true" class="ui-ic icon-[lucide--camera]"></span> OBS Overlay
              <span aria-hidden="true" class="ui-ic icon-[lucide--chevron-down] opacity-70"></span>
            </Button>
            <div
              id="pf-obs-layout-ctl"
              hidden={!obsMenuOpen}
              class="pf-obs-popover absolute right-0 top-[calc(100%+6px)] z-40 w-[230px] rounded-xl border border-border bg-card p-3 shadow-lg flex flex-col gap-2"
              role="dialog"
              aria-label="OBS Overlay settings"
            >
              <label class="flex items-center justify-between gap-2 text-xs font-semibold text-foreground">
                <span>Layout</span>
                <select
                  class="pf-select pf-select-sm"
                  aria-label="OBS overlay layout"
                  value={obsLayout}
                  onchange={(e) => {
                    const v = e.currentTarget.value as 'both' | 'team' | 'badges';
                    obsLayout = v;
                    api.pfSetObsLayout?.('layout', v);
                  }}
                >
                  <option value="both">Team + Badges</option>
                  <option value="team">Team only</option>
                  <option value="badges">Badges only</option>
                </select>
              </label>
              <label class="flex items-center justify-between gap-2 text-xs font-semibold text-foreground">
                <span>Direction</span>
                <select
                  class="pf-select pf-select-sm"
                  aria-label="OBS overlay direction"
                  value={obsDir}
                  onchange={(e) => {
                    const v = e.currentTarget.value as 'row' | 'col';
                    obsDir = v;
                    api.pfSetObsLayout?.('dir', v);
                  }}
                >
                  <option value="row">Row</option>
                  <option value="col">Column</option>
                </select>
              </label>
              <div class="flex items-center gap-1.5 pt-1 border-t border-border">
                <Button
                  variant="default"
                  size="sm"
                  type="button"
                  class="flex-1"
                  onclick={() => {
                    obsMenuOpen = false;
                    api.pfOpenObsOverlay?.();
                  }}
                >
                  Open Overlay
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  type="button"
                  onclick={() => {
                    api.pfCopyObsOverlayUrl?.();
                  }}
                >
                  <span aria-hidden="true" class="ui-ic icon-[lucide--clipboard]"></span> Copy URL
                </Button>
              </div>
            </div>
          </div>
        </div>
      </CardHeader>
      <div class="pf-team-kpis" id="pf-team-kpis" hidden></div>
      <div class="pf-party-grid" id="pf-party-grid"></div>
    </Card>
    <Card size="sm" class="gap-0 pf-card">
      <CardHeader class="flex pf-card-hdr pf-tool-hdr">
        <div class="pf-tool-hdr-l flex items-center gap-2 flex-wrap min-w-0 max-w-full">
          <h3>
            <span aria-hidden="true" class="ui-ic ui-ic-sky icon-[lucide--shield]"></span> Type Coverage Matrix
          </h3>
          <Badge variant="outline" class="pf-pill" id="pf-cov-summary">Add or sync Pokémon to analyze</Badge>
        </div>
        <div
          class="pf-cov-legend inline-flex items-center gap-2 flex-wrap text-xs font-bold text-muted-foreground"
          aria-label="Coverage Legend"
        >
          <span class="pf-cov-lg-item"><i class="pf-lg-dot is-off"></i> SE Moves</span>
          <span class="pf-cov-lg-item"><i class="pf-lg-dot is-weak"></i> Weak</span>
          <span class="pf-cov-lg-item"><i class="pf-lg-dot is-res"></i> Resist / Imm</span>
          <Button
            variant="outline"
            size="sm"
            type="button"
            id="pf-cov-clear-btn"
            hidden
            onclick={() => {
              api.pfSelectCovType?.(-1);
            }}
          >
            Clear Filter
          </Button>
        </div>
      </CardHeader>
      <div class="pf-cov-callout" id="pf-cov-callout" hidden></div>
      <div class="pf-cov-grid" id="pf-cov-grid" {@attach annotateCovLabels}></div>
    </Card>
  </ToolRoute>

  <!-- TAB 3: PC BOXES (40 BOXES) -->
  <ToolRoute page="boxes">
    <Card size="sm" class="gap-0 pf-card pf-box-card">
      <CardHeader class="flex pf-card-hdr pf-tool-hdr">
        <div class="pf-tool-hdr-l flex items-center gap-2 flex-wrap min-w-0 max-w-full">
          <h3>
            <span aria-hidden="true" class="ui-ic ui-ic-amber icon-[lucide--box]"></span> PC Storage Inspector
          </h3>
          <Badge variant="outline" class="pf-pill" id="pf-box-summary">0 Stored Pokémon</Badge>
        </div>
        <div class="pf-box-nav-ctrl inline-flex items-center gap-1.5 flex-wrap">
          <Button
            variant="outline"
            size="icon-sm"
            type="button"
            class="pf-icon-btn"
            id="pf-box-prev"
            onclick={() => {
              api.pfStepBox?.(-1);
            }}
            title="Previous Box"
            aria-label="Previous Box"
          >
            <span aria-hidden="true" class="ui-ic icon-[lucide--chevron-left]"></span>
          </Button>
          <select
            class="pf-select pf-select-sm"
            id="pf-box-sel"
            aria-label="PC box"
            onchange={() => {
              api.pfOnBoxSelectChange?.();
            }}
          >
            <option value="all">All Boxes</option>
          </select>
          <Button
            variant="outline"
            size="icon-sm"
            type="button"
            class="pf-icon-btn"
            id="pf-box-next"
            onclick={() => {
              api.pfStepBox?.(1);
            }}
            title="Next Box"
            aria-label="Next Box"
          >
            <span aria-hidden="true" class="ui-ic icon-[lucide--chevron-right]"></span>
          </Button>
          <Button
            variant="outline"
            size="sm"
            type="button"
            id="pf-box-map-btn"
            onclick={() => {
              api.pfToggleBoxMap?.();
            }}
            aria-expanded="false"
          >
            <span aria-hidden="true" class="ui-ic ui-ic-amber icon-[lucide--box]"></span> 40-Box Map
          </Button>
        </div>
      </CardHeader>

      <div class="pf-box-kpis" id="pf-box-kpis" hidden></div>

      <div class="pf-box-map" id="pf-box-map" hidden aria-label="All 40 PC Boxes Overview"></div>

      <div
        class="pf-box-toolbar flex items-center gap-1.5 flex-wrap py-1.5 px-2 mb-2 rounded-lg bg-muted border border-border"
      >
        <InputGroup.Root inset class="pf-search-wrap">
          <span aria-hidden="true" class="ui-ic pf-search-ic icon-[lucide--search]"></span>
          <InputGroup.Input
            type="search"
            class="pf-input"
            id="pf-box-q"
            aria-label="Search stored Pokémon"
            placeholder="Search stored Pokémon…"
            oninput={() => {
              api.pfRenderBoxes?.(true);
            }}
          />
        </InputGroup.Root>
        <NativeSelect.Root
          inline
          class="pf-select pf-select-sm"
          id="pf-box-type"
          onchange={() => {
            api.pfRenderBoxes?.(true);
          }}
          aria-label="Filter by Type"
        >
          <NativeSelect.Option value="-1">All Types</NativeSelect.Option>
        </NativeSelect.Root>
        <NativeSelect.Root
          inline
          class="pf-select pf-select-sm"
          id="pf-box-iv"
          onchange={() => {
            api.pfRenderBoxes?.(true);
          }}
          aria-label="Filter by Perfect IVs"
        >
          <NativeSelect.Option value="0">Any IVs</NativeSelect.Option>
          <NativeSelect.Option value="3">3+ Perfect IVs</NativeSelect.Option>
          <NativeSelect.Option value="4">4+ Perfect IVs</NativeSelect.Option>
          <NativeSelect.Option value="5">5+ Perfect IVs</NativeSelect.Option>
          <NativeSelect.Option value="6">6×31 Perfect</NativeSelect.Option>
        </NativeSelect.Root>
        <NativeSelect.Root
          inline
          class="pf-select pf-select-sm"
          id="pf-box-sort"
          onchange={() => {
            api.pfRenderBoxes?.(true);
          }}
          aria-label="Sort Stored Pokémon"
        >
          <NativeSelect.Option value="box">Sort: Box Slot</NativeSelect.Option>
          <NativeSelect.Option value="dex">Sort: Pokédex #</NativeSelect.Option>
          <NativeSelect.Option value="level">Sort: Highest Level</NativeSelect.Option>
          <NativeSelect.Option value="ivs">Sort: Highest IVs</NativeSelect.Option>
          <NativeSelect.Option value="shiny">Sort: Shinies First</NativeSelect.Option>
          <NativeSelect.Option value="name">Sort: Name (A–Z)</NativeSelect.Option>
        </NativeSelect.Root>
        <div class="pf-chip-toggles inline-flex items-center gap-1.5 flex-wrap">
          <Label
            class="pf-chip-toggle inline-flex items-center gap-1.5 box-border h-7 py-0 px-2 rounded-md border border-border bg-muted text-muted-foreground text-xs font-bold cursor-pointer select-none whitespace-nowrap transition-colors"
          >
            <Checkbox
              id="pf-box-shiny"
              checked={profileChecks['pf-box-shiny']}
              onCheckedChange={(checked) => {
                profileChecks['pf-box-shiny'] = checked;
                api.pfRenderBoxes?.(true);
              }}
            />
            <span aria-hidden="true" class="ui-ic ui-ic-gold icon-[lucide--sparkles]"></span> Shiny
          </Label>
          <Label
            class="pf-chip-toggle inline-flex items-center gap-1.5 box-border h-7 py-0 px-2 rounded-md border border-border bg-muted text-muted-foreground text-xs font-bold cursor-pointer select-none whitespace-nowrap transition-colors"
          >
            <Checkbox
              id="pf-box-item"
              checked={profileChecks['pf-box-item']}
              onCheckedChange={(checked) => {
                profileChecks['pf-box-item'] = checked;
                api.pfRenderBoxes?.(true);
              }}
            />
            <span aria-hidden="true" class="ui-ic ui-ic-sky icon-[lucide--backpack]"></span> Holding Item
          </Label>
          <Label
            class="pf-chip-toggle inline-flex items-center gap-1.5 box-border h-7 py-0 px-2 rounded-md border border-border bg-muted text-muted-foreground text-xs font-bold cursor-pointer select-none whitespace-nowrap transition-colors"
          >
            <Checkbox
              id="pf-box-hideeggs"
              checked={profileChecks['pf-box-hideeggs']}
              onCheckedChange={(checked) => {
                profileChecks['pf-box-hideeggs'] = checked;
                api.pfRenderBoxes?.(true);
              }}
            /> No Eggs
          </Label>
        </div>
        <Button
          variant="outline"
          size="sm"
          type="button"
          id="pf-box-reset-btn"
          hidden
          onclick={() => {
            api.pfResetBoxFilters?.();
          }}
        >
          Reset
        </Button>
      </div>

      <div class="pf-box-workspace grid grid-cols-[minmax(0,_1fr)_316px] gap-2.5 [align-items:start]">
        <div class="pf-box-stage">
          <div class="pf-box-grid" id="pf-box-grid"></div>
          <div class="pf-box-pager" id="pf-box-pager" hidden></div>
        </div>
        <aside class="pf-box-inspector" id="pf-box-inspector" aria-label="Selected Stored Pokémon Inspector"></aside>
      </div>
    </Card>
    <Card size="sm" class="gap-0 pf-card pf-ld-card" id="pf-livingdex-root"></Card>
  </ToolRoute>

  <!-- TAB 4: GEN 5 DAMAGE CALCULATOR -->
  <ToolRoute page="calc">
    <Card size="sm" class="gap-0 pf-card pf-calc-card">
      <CardHeader class="flex pf-card-hdr pf-tool-hdr pf-calc-hdr">
        <div class="pf-tool-hdr-l flex items-center gap-2.5 flex-wrap min-w-0 max-w-full">
          <h3>
            <span aria-hidden="true" class="ui-ic text-muted-foreground icon-[lucide--swords]"></span> Gen 5 Damage Calc
          </h3>
          <Badge variant="outline" class="pf-pill calc-speed-tag" id="calc-speed-pill">-</Badge>
        </div>
        <div class="pf-row">
          <Label class="pf-chip-toggle">
            <Checkbox
              id="calc-follow"
              checked={profileChecks['calc-follow']}
              onCheckedChange={(on) => api.calcFollow?.(on)}
            />{liveLabel}
          </Label>
          <Button
            variant="outline"
            size="sm"
            type="button"
            id="calc-ai-toggle"
            onclick={() => {
              api.calcToggleAiDrawer?.();
            }}
            aria-expanded="false"
            title="Estimate the next switch from move power and typing"
          >
            <span aria-hidden="true" class="ui-ic text-muted-foreground icon-[lucide--target]"></span> Switch estimate
          </Button>
          <Button
            variant="outline"
            size="sm"
            type="button"
            onclick={() => {
              api.calcCopySummary?.();
            }}
            title="Copy matchup readout to clipboard"
          >
            <span aria-hidden="true" class="ui-ic text-muted-foreground icon-[lucide--clipboard]"></span> Copy
          </Button>
        </div>
      </CardHeader>

      <div id="calc-live-advice" class="pf-row"></div>
      <!-- Flush Damage Result Band -->
      <div class="calc-res-banner" id="calc-res-banner">
        <div class="calc-verdict-row flex items-center justify-between gap-3.5 flex-wrap">
          <div class="calc-verdict-left">
            <span
              class="calc-verdict-dir font-mono text-[9.5px] font-bold uppercase tracking-[0.11em] text-muted-foreground"
              id="calc-res-dir"
            >
              Attacker vs Defender
            </span>
            <div class="calc-verdict-headline flex items-center gap-2 flex-wrap">
              <span class="calc-res-main font-mono tabular-nums" id="calc-res-main">
                Select an Attacker, Move, and Defender
              </span>
              <span class="calc-ko-badge font-mono tabular-nums" id="calc-ko-badge">-</span>
              <div class="calc-mod-row" id="calc-mod-row"></div>
            </div>
          </div>
          <div class="calc-verdict-right flex items-center gap-2.5 flex-[0_1_380px] min-w-[240px]">
            <div class="calc-hp-vis" id="calc-hp-vis">
              <div
                class="calc-hp-meta flex justify-between gap-2 font-mono text-[10px] font-bold text-muted-foreground tabular-nums"
              >
                <span id="calc-hp-lbl">Defender HP</span>
                <span id="calc-hp-rem-txt">-</span>
              </div>
              <div class="calc-hp-track relative h-1 rounded-[2px] overflow-hidden bg-[var(--secondary)]">
                <div class="calc-hp-rem-max" id="calc-hp-rem-max"></div>
                <div class="calc-hp-rem-min" id="calc-hp-rem-min"></div>
              </div>
            </div>
            <Button
              variant="outline"
              size="sm"
              type="button"
              class="calc-rolls-btn"
              id="calc-rolls-toggle"
              onclick={() => {
                api.calcToggleRolls?.();
              }}
              aria-expanded="false"
            >
              16 Rolls
              <span aria-hidden="true" class="ui-ic icon-[lucide--chevron-down] opacity-70"></span>
            </Button>
          </div>
        </div>
        <div class="calc-rolls-drawer" id="calc-rolls-drawer" hidden>
          <div class="calc-rolls text-xs font-mono text-muted-foreground" id="calc-res-rolls"></div>
        </div>
      </div>

      <!-- 3-Column Swiss Hairline Workbench: Attacker | Battlefield | Defender -->
      <div class="calc-workbench">
        <div class="calc-side" id="calc-side-a"></div>

        <aside class="calc-field-rail" aria-label="Battlefield Conditions">
          <div
            class="calc-rail-hdr flex items-center justify-between text-[9.5px] font-bold uppercase tracking-[0.12em] text-muted-foreground pb-1.5 border-b border-border"
          >
            <span>Battlefield</span>
            <Button
              variant="ghost"
              size="xs"
              type="button"
              class="text-muted-foreground hover:text-destructive"
              onclick={() => {
                api.calcResetField?.();
              }}
              title="Reset battlefield conditions"
            >
              Reset
            </Button>
          </div>
          <div class="calc-rail-selects flex flex-col gap-2">
            <Label class="calc-rail-sel-grp">
              <span>Weather</span>
              <NativeSelect.Root
                inline
                class="pf-select pf-select-sm calc-ctrl-sel"
                id="calc-weather"
                onchange={() => {
                  api.calcFollow?.(false);
                  api.calcRun?.();
                }}
              >
                <NativeSelect.Option value="">Clear</NativeSelect.Option>
                <NativeSelect.Option value="sun">Sun</NativeSelect.Option>
                <NativeSelect.Option value="rain">Rain</NativeSelect.Option>
                <NativeSelect.Option value="sand">Sandstorm</NativeSelect.Option>
                <NativeSelect.Option value="hail">Hail / Snow</NativeSelect.Option>
              </NativeSelect.Root>
            </Label>
            <Label class="calc-rail-sel-grp">
              <span>Terrain</span>
              <NativeSelect.Root
                inline
                class="pf-select pf-select-sm calc-ctrl-sel"
                id="calc-terrain"
                onchange={() => {
                  api.calcFollow?.(false);
                  api.calcRun?.();
                }}
              >
                <NativeSelect.Option value="">None</NativeSelect.Option>
                <NativeSelect.Option value="electric">Electric</NativeSelect.Option>
                <NativeSelect.Option value="grassy">Grassy</NativeSelect.Option>
                <NativeSelect.Option value="psychic">Psychic</NativeSelect.Option>
                <NativeSelect.Option value="misty">Misty</NativeSelect.Option>
              </NativeSelect.Root>
            </Label>
          </div>
          <div class="calc-rail-toggles">
            <Label class="pf-chip-toggle calc-toggle-row">
              <Checkbox
                id="calc-crit"
                checked={profileChecks['calc-crit']}
                onCheckedChange={(checked) => {
                  profileChecks['calc-crit'] = checked;
                  api.calcFollow?.(false);
                  api.calcRun?.();
                }}
              /> Critical Hit
            </Label>
            <Label class="pf-chip-toggle calc-toggle-row">
              <Checkbox
                id="calc-reflect"
                checked={profileChecks['calc-reflect']}
                onCheckedChange={(checked) => {
                  profileChecks['calc-reflect'] = checked;
                  api.calcFollow?.(false);
                  api.calcRun?.();
                }}
              /> Reflect
            </Label>
            <Label class="pf-chip-toggle calc-toggle-row">
              <Checkbox
                id="calc-lightscreen"
                checked={profileChecks['calc-lightscreen']}
                onCheckedChange={(checked) => {
                  profileChecks['calc-lightscreen'] = checked;
                  api.calcFollow?.(false);
                  api.calcRun?.();
                }}
              /> Light Screen
            </Label>
            <Label class="pf-chip-toggle calc-toggle-row">
              <Checkbox
                id="calc-doubles"
                checked={profileChecks['calc-doubles']}
                onCheckedChange={(checked) => {
                  profileChecks['calc-doubles'] = checked;
                  api.calcFollow?.(false);
                  api.calcRun?.();
                }}
              />
              <span class="calc-lbl-wide whitespace-nowrap text-[11px]">Spread / Doubles (0.75×)</span>
              <span class="calc-lbl-narrow">Doubles</span>
            </Label>
            <Label class="pf-chip-toggle calc-toggle-row">
              <Checkbox
                id="calc-helpinghand"
                checked={profileChecks['calc-helpinghand']}
                onCheckedChange={(checked) => {
                  profileChecks['calc-helpinghand'] = checked;
                  api.calcFollow?.(false);
                  api.calcRun?.();
                }}
              /> Helping Hand
            </Label>
            <Label class="pf-chip-toggle calc-toggle-row">
              <Checkbox
                id="calc-gravity"
                checked={profileChecks['calc-gravity']}
                onCheckedChange={(checked) => {
                  profileChecks['calc-gravity'] = checked;
                  api.calcFollow?.(false);
                  api.calcRun?.();
                }}
              /> Gravity
            </Label>
            <Label class="pf-chip-toggle calc-toggle-row">
              <Checkbox
                id="calc-tr"
                checked={profileChecks['calc-tr']}
                onCheckedChange={(checked) => {
                  profileChecks['calc-tr'] = checked;
                  api.calcFollow?.(false);
                  api.calcRun?.();
                }}
              /> Trick Room
            </Label>
            <Label class="pf-chip-toggle calc-toggle-row">
              <Checkbox
                id="calc-sr"
                checked={profileChecks['calc-sr']}
                onCheckedChange={(checked) => {
                  profileChecks['calc-sr'] = checked;
                  api.calcFollow?.(false);
                  api.calcRun?.();
                }}
              /> Stealth Rock
            </Label>
            <div class="calc-rail-tw-row">
              <Label class="pf-chip-toggle calc-toggle-row">
                <Checkbox
                  id="calc-twa"
                  checked={profileChecks['calc-twa']}
                  onCheckedChange={(checked) => {
                    profileChecks['calc-twa'] = checked;
                    api.calcFollow?.(false);
                    api.calcRun?.();
                  }}
                /> Tailwind (Atk)
              </Label>
              <Label class="pf-chip-toggle calc-toggle-row">
                <Checkbox
                  id="calc-twb"
                  checked={profileChecks['calc-twb']}
                  onCheckedChange={(checked) => {
                    profileChecks['calc-twb'] = checked;
                    api.calcFollow?.(false);
                    api.calcRun?.();
                  }}
                /> Tailwind (Def)
              </Label>
            </div>
          </div>
          <Button
            variant="outline"
            size="sm"
            type="button"
            class="calc-rail-swap"
            onclick={() => {
              api.calcSwapSides?.();
            }}
          >
            <span aria-hidden="true" class="ui-ic text-muted-foreground icon-[lucide--arrow-right-left]"></span> Swap Sides
          </Button>
        </aside>

        <div class="calc-side" id="calc-side-b"></div>
      </div>

      <!-- Flush Collapsible Gen 5 B2W2 Post-KO Switch Estimate Drawer -->
      <div class="calc-ai-drawer" id="calc-ai-drawer" hidden>
        <div id="calc-ai-panel"></div>
      </div>

      <!-- Flush Fight Log Band -->
      <div class="calc-log-band">
        <div class="calc-log-hdr flex justify-between items-center gap-2 mb-1">
          <span
            class="calc-log-title font-mono text-[9.5px] font-bold uppercase tracking-[0.12em] text-muted-foreground"
          >
            Fight Log
          </span>
          <Button
            variant="outline"
            size="xs"
            type="button"
            onclick={() => {
              api.calcClearFightLog?.();
            }}
          >
            Clear
          </Button>
        </div>
        <div class="calc-fight-log" id="calc-fight-log"></div>
      </div>
    </Card>
  </ToolRoute>

  <!-- TAB 5: SHINY HUNT TRACKER -->
  <ToolRoute page="shiny">
    <div class="pf-sh-workbench rounded-[8px] border border-border bg-card">
      <!-- Band 1: Selectors & Utility Controls -->
      <div
        class="pf-sh-band-top grid grid-cols-1 md:grid-cols-[minmax(0,_1fr)_minmax(0,_1fr)_auto] items-center gap-2 px-3 py-2.5 sm:px-4 rounded-t-[7px] bg-card"
      >
        <div class="pf-combo w-full min-w-0" id="sh-target-combo" data-placeholder="Search Shiny target Pokémon…"></div>
        <NativeSelect.Root
          inline
          class="pf-select pf-select-sm pf-sh-method-sel w-full min-w-0 max-w-none!"
          id="sh-method-sel"
          aria-label="Shiny hunting method"
          onchange={() => {
            api.shUpdateOdds?.();
          }}
        >
          <NativeSelect.Option value="0">Wild / Grass (Base 1/512)</NativeSelect.Option>
          <NativeSelect.Option value="1">DexNav Search 0–4 (1/512)</NativeSelect.Option>
          <NativeSelect.Option value="2">DexNav Search 5–9 (1/455)</NativeSelect.Option>
          <NativeSelect.Option value="3">DexNav Search 10–24 (1/410)</NativeSelect.Option>
          <NativeSelect.Option value="4">DexNav Search 25–49 (1/373)</NativeSelect.Option>
          <NativeSelect.Option value="5">DexNav Search 50–99 (1/342)</NativeSelect.Option>
          <NativeSelect.Option value="6">DexNav 50–99 + Chain 50+ (1/256)</NativeSelect.Option>
          <NativeSelect.Option value="7">DexNav Search 100+ (1/293)</NativeSelect.Option>
          <NativeSelect.Option value="8">DexNav 100+ + Chain 50+ (1/228)</NativeSelect.Option>
          <NativeSelect.Option value="9">DexNav 100+ + Chain 100+ (1/158)</NativeSelect.Option>
        </NativeSelect.Root>
        <div class="pf-sh-util-btns grid grid-cols-3 md:inline-flex items-center gap-1.5 w-full md:w-auto shrink-0">
          <Button
            variant="outline"
            size="sm"
            type="button"
            class="min-w-0"
            id="sh-timer-btn"
            onclick={() => {
              api.shToggleTimer?.();
            }}
          >
            <span aria-hidden="true" class="ui-ic text-muted-foreground icon-[lucide--clock] shrink-0"></span>
            <span id="sh-timer-lbl" class="truncate">Start Timer</span>
          </Button>
          <Button
            variant="outline"
            size="sm"
            type="button"
            class="min-w-0"
            onclick={() => {
              api.shOpenFloating?.();
            }}
          >
            <span aria-hidden="true" class="ui-ic text-muted-foreground icon-[lucide--camera] shrink-0"></span>
            <span class="truncate">Pop-Out</span>
          </Button>
          <Button variant="outline" size="sm" class="min-w-0 no-underline" href="#app-shiny-rates">
            <span aria-hidden="true" class="ui-ic text-muted-foreground icon-[lucide--chart-column] shrink-0"></span>
            <span class="truncate">Odds Table</span>
          </Button>
        </div>
      </div>

      <!-- Band 2: Toggles & Live Status -->
      <div
        class="pf-sh-band-bar flex flex-wrap items-center gap-2 px-3 py-2 sm:px-4 border-t border-b border-border bg-[var(--background)]/40"
      >
        <Label
          class="pf-chip-toggle inline-flex items-center gap-1.5 box-border h-8 py-0 px-2.5 rounded-[6px] border border-border bg-[var(--surface-elevated)] text-muted-foreground text-xs font-semibold cursor-pointer select-none whitespace-nowrap transition-colors"
        >
          <Checkbox
            id="sh-charm-cb"
            checked={profileChecks['sh-charm-cb']}
            onCheckedChange={(checked) => {
              profileChecks['sh-charm-cb'] = checked;
              api.shUpdateOdds?.();
            }}
          />
          <svg class="ui-ic text-muted-foreground" aria-hidden="true"><use href="#ic-orb" /></svg> Shiny Charm
        </Label>
        <Label
          class="pf-chip-toggle inline-flex items-center gap-1.5 box-border h-8 py-0 px-2.5 rounded-[6px] border border-border bg-[var(--surface-elevated)] text-muted-foreground text-xs font-semibold cursor-pointer select-none whitespace-nowrap transition-colors"
          title="Auto-increment when 3DS LiveSync detects a wild encounter with your target"
        >
          <Checkbox
            id="sh-autols-cb"
            checked={profileChecks['sh-autols-cb']}
            onCheckedChange={(checked) => {
              profileChecks['sh-autols-cb'] = checked;
            }}
          />
          <span aria-hidden="true" class="ui-ic text-emerald-600 dark:text-emerald-400 icon-[lucide--radio]"></span> LiveSync
          Auto +1
        </Label>
        <span class="sh-luck-badge is-ready ml-auto" id="sh-luck-pill">
          <span class="sh-luck-dot" aria-hidden="true"></span><span>Ready</span>
        </span>
      </div>

      <!-- Active Hunt Showcase Split -->
      <div class="sh-stage">
        <div
          class="sh-stage-main grid grid-cols-1 lg:grid-cols-[minmax(0,_1fr)_minmax(340px,_440px)] gap-px bg-[var(--border)] border-b border-border"
        >
          <div class="sh-stage-id bg-card px-4 py-4 sm:px-5 flex items-center gap-3.5 min-w-0">
            <img id="sh-spr" class="sh-spr" src={BLANK_GIF} alt="" width="56" height="56" />
            <div class="sh-readout min-w-0 flex-1">
              <div class="sh-target-nm truncate" id="sh-name">Select a target Pokémon</div>
              <div class="sh-counter-row flex items-baseline gap-2 flex-wrap">
                <Button
                  variant="ghost"
                  size="auto"
                  type="button"
                  class="sh-counter"
                  id="sh-count"
                  onclick={() => {
                    api.shPromptEditCount?.();
                  }}
                  title="Click to set encounter count directly"
                >
                  0
                </Button>
                <span class="sh-counter-lbl text-xs font-semibold text-muted-foreground">
                  encounters
                  <small class="sh-edit-hint text-[11px] font-medium text-muted-foreground">(click to edit)</small>
                </span>
              </div>
            </div>
          </div>
          <div class="sh-kpis grid grid-cols-2 gap-px bg-[var(--border)]" aria-label="Shiny Odds Metrics">
            <div class="sh-kpi"><span>Current Odds</span><b id="sh-kpi-odds">1 / 512</b></div>
            <div class="sh-kpi"><span>Cumulative</span><b id="sh-kpi-cum">0.0%</b></div>
            <div class="sh-kpi"><span>95% Threshold</span><b id="sh-kpi-95">1,532</b></div>
            <div class="sh-kpi"><span>Pace / Elapsed</span><b id="sh-kpi-pace"> - </b></div>
          </div>
          <div class="pf-muted sh-odds-line" id="sh-odds-line" hidden></div>
        </div>
        <div class="sh-prog-wrap px-3 py-2.5 sm:px-4 border-b border-border bg-card flex flex-col gap-1.5">
          <div class="sh-prog-track"><div class="sh-prog-fill w-0!" id="sh-prog-fill"></div></div>
          <div
            class="sh-prog-labels flex justify-between font-mono text-[10.5px] font-semibold text-muted-foreground tabular-nums"
          >
            <span id="sh-prog-left">0% of expected odds</span>
            <span id="sh-prog-right">Target 1× odds: 512</span>
          </div>
        </div>
        <div
          class="sh-stage-foot flex items-center justify-between gap-3 flex-wrap py-3 px-3 sm:px-4 bg-[var(--surface-elevated)] border-b border-border"
        >
          <div class="pf-muted sh-kbd-hint">
            Shortcuts: <code>Space</code> / <code>+</code> add · <code>Backspace</code> / <code>−</code> undo
          </div>
          <div class="sh-actions">
            <div class="sh-stepper flex items-center gap-1.5">
              <Button
                variant="outline"
                size="default"
                type="button"
                class="font-mono min-w-11 px-2.5"
                onclick={() => {
                  api.shStep?.(-1);
                }}
                title="Undo last encounter (Backspace or -)"
                aria-label="Undo 1 encounter"
              >
                −1
              </Button>
              <Button
                variant="default"
                size="default"
                type="button"
                class="sh-big-btn"
                onclick={() => {
                  api.shStep?.(1);
                }}
              >
                +1 Encounter
              </Button>
              <Button
                variant="outline"
                size="default"
                type="button"
                class="font-mono min-w-11 px-2.5"
                onclick={() => {
                  api.shStep?.(5);
                }}
                title="Add 5 encounters (e.g. horde / batch)"
              >
                +5
              </Button>
            </div>
            <Separator orientation="vertical" class="sh-act-sep h-5 shrink-0" />
            <Button
              variant="outline"
              size="sm"
              type="button"
              class="sh-caught-btn"
              onclick={() => {
                api.shMarkCaught?.();
              }}
            >
              <span aria-hidden="true" class="ui-ic text-emerald-600 dark:text-emerald-400 icon-[lucide--check]"></span> Caught
            </Button>
            <Button
              variant="outline"
              size="sm"
              type="button"
              class="sh-reset-btn"
              onclick={() => {
                api.shReset?.();
              }}
            >
              Reset
            </Button>
          </div>
        </div>
      </div>

      <div id="sh-pro-root"></div>

      <div class="sh-history-sec border-t border-border rounded-b-[7px] overflow-hidden">
        <div class="px-4 py-2 border-b border-border bg-[var(--surface-elevated)] flex items-center justify-between">
          <h4 class="sh-log-hdr m-0 font-mono text-[10px] font-bold uppercase tracking-[0.12em] text-muted-foreground">
            Completed Hunts Log
          </h4>
        </div>
        <div class="pf-journal-list pf-flush-list" id="sh-history"></div>
      </div>
    </div>
  </ToolRoute>

  <!-- PAGE: ZONE EXPLORER -->
  <ToolRoute page="zones">
    <Card size="sm" class="gap-0 pf-card">
      <CardHeader class="flex pf-card-hdr pf-hdr-inline">
        <h3>
          <span aria-hidden="true" class="ui-ic ui-ic-sky icon-[lucide--map]"></span> Zone Explorer
        </h3>
        <NativeSelect.Root
          inline
          class="pf-select pf-select-sm"
          id="zrec-season"
          aria-label="Filter zones by season"
          onchange={() => {
            api.pfRenderZoneRecs?.();
          }}
        >
          <NativeSelect.Option value="-1">All Seasons</NativeSelect.Option>
          <NativeSelect.Option value="0">Spring</NativeSelect.Option>
          <NativeSelect.Option value="1">Summer</NativeSelect.Option>
          <NativeSelect.Option value="2">Autumn</NativeSelect.Option>
          <NativeSelect.Option value="3">Winter</NativeSelect.Option>
        </NativeSelect.Root>
      </CardHeader>
      <Tabs.Root class="contents" value={profileTabs.zones} onValueChange={(v) => api.pfSetZoneMode?.(v)}>
        <Tabs.List variant="guide" class="pf-seg-ctrl flex flex-wrap" aria-label="Zone mode">
          <Tabs.Trigger class="pf-seg-btn pf-zmode active" data-zmode="missing" value="missing">
            {@render missingDexLabel()}
          </Tabs.Trigger>
          <Tabs.Trigger class="pf-seg-btn pf-zmode" data-zmode="one" value="one">
            {@render missingDexLabel()} <span>= 1</span>
          </Tabs.Trigger>
          <Tabs.Trigger class="pf-seg-btn pf-zmode" data-zmode="owned" value="owned">
            <span aria-hidden="true" class="icon-[lucide--egg] size-4"></span>
            <span data-i18n="pf.partyAndPC">{t('pf.partyAndPC')}</span>
          </Tabs.Trigger>
          {#each ['tracker', 'last'] as mode (mode)}
            <Tabs.Trigger class="pf-seg-btn pf-zmode" data-zmode={mode} value={mode}>
              <span data-i18n="nav.tracker">{t('nav.tracker')}</span>
              {#if mode === 'last'}<span>= 1</span>{/if}
            </Tabs.Trigger>
          {/each}
          <Tabs.Trigger class="pf-seg-btn pf-zmode" data-zmode="all" value="all">All Zones</Tabs.Trigger>
        </Tabs.List>
      </Tabs.Root>
      {#if profileTabs.zones === 'owned'}
        <div class="flex flex-wrap items-center gap-2 py-2">
          <Label class="pf-chip-toggle">
            <Checkbox
              checked={dexPlanOptions.breeding}
              onCheckedChange={(on) => {
                dexPlanOptions.breeding = on;
                api.pfRenderZoneRecs?.();
              }}
            /><span>{plannerLabel('Breeding ·')}</span> 🥚
          </Label>
          {#each ['protectMarked', 'protectEvent'] as const as option (option)}
            <Label class="pf-chip-toggle">
              <Checkbox
                checked={dexPlanOptions[option]}
                onCheckedChange={(on) => {
                  dexPlanOptions[option] = on;
                  api.pfRenderZoneRecs?.();
                }}
              /><span class="icon-[lucide--shield-check] size-4" aria-hidden="true"></span>{option === 'protectMarked'
                ? '● ▲ ■ ♥ ★ ◆'
                : '🎁'}{#if option === 'protectEvent'}<span>{plannerLabel('Events')}</span>{/if}
            </Label>
          {/each}
          {#each ['living', 'pcOnly', 'fiveLevels', 'itemsOnHand', 'noItems'] as const as option (option)}
            <Label
              class="inline-flex cursor-pointer items-center gap-1.5 rounded-md border border-border bg-muted px-2 py-1 text-xs"
            >
              <Checkbox
                checked={dexPlanOptions[option]}
                onCheckedChange={(checked) => {
                  dexPlanOptions[option] = checked;
                  if (checked && option === 'itemsOnHand') {
                    dexPlanOptions.noItems = false;
                  }
                  if (checked && option === 'noItems') {
                    dexPlanOptions.itemsOnHand = false;
                  }
                  api.pfRenderZoneRecs?.();
                }}
              />
              {#if option === 'living'}
                <span aria-hidden="true" class="icon-[lucide--shield-check] size-4"></span>
                <span data-i18n="pf.livingDex">{t('pf.livingDex')}</span>
              {:else if option === 'pcOnly'}
                <span aria-hidden="true" class="icon-[lucide--shield-check] size-4"></span>
                <span data-i18n="nav.team">{t('nav.team')}</span>
              {:else if option === 'fiveLevels'}
                <span class="icon-[lucide--trending-up] size-4" aria-hidden="true"></span>
                (+1–5)
              {:else}
                <span data-i18n="map.itemsShort">{t('map.itemsShort')}</span>
                {#if option === 'noItems'}= 0{:else}🎒 ✓{/if}
              {/if}
            </Label>
          {/each}
        </div>
      {/if}
      {#if ['missing', 'one', 'all'].includes(profileTabs.zones)}
        <Label class="pf-chip-toggle">
          <Checkbox
            checked={dexPlanOptions.visited}
            onCheckedChange={(on) => {
              dexPlanOptions.visited = on;
              api.pfRenderZoneRecs?.();
            }}
          /><span data-i18n="search.cat.location">{t('search.cat.location')}</span> ✓
        </Label>
      {/if}
      <div class="pf-zx-stats grid grid-cols-3 gap-2 my-2.5 mx-0" id="pf-zrec-stats"></div>
      <InputGroup.Root inset class="pf-search-wrap pf-tool-subsearch">
        <span aria-hidden="true" class="ui-ic pf-search-ic icon-[lucide--search]"></span>
        <InputGroup.Input
          type="search"
          class="pf-input"
          id="zrec-q"
          aria-label="Filter by zone or missing Pokémon"
          placeholder="Filter by zone or missing Pokémon…"
          oninput={() => {
            api.pfRenderZoneRecs?.();
          }}
        />
      </InputGroup.Root>
      <div class="pf-chip-toggles inline-flex items-center gap-1.5 flex-wrap" id="zrec-hide-wrap" hidden>
        <Label
          class="pf-chip-toggle inline-flex items-center gap-1.5 box-border h-7 py-0 px-2 rounded-md border border-border bg-muted text-muted-foreground text-xs font-bold cursor-pointer select-none whitespace-nowrap transition-colors"
        >
          <Checkbox
            id="zrec-hide-done"
            checked={profileChecks['zrec-hide-done']}
            onCheckedChange={(checked) => {
              setCompletionFilter('zrec-hide-done', checked);
              api.pfRenderZoneRecs?.();
            }}
          /> Hide completed
        </Label>
      </div>
      <div class="pf-zrec-list" id="pf-zrec-list"></div>
    </Card>
  </ToolRoute>

  <!-- PAGE: TRAINER BATTLE POKEDEX -->
  <ToolRoute page="trainers">
    <div class="pf-trdex-card pf-trdex-workbench rounded-[8px] border border-border bg-card overflow-hidden">
      <div id="pf-trdex-kpis"></div>
      <div
        class="pf-trdex-toolbar flex flex-col sm:flex-row sm:items-center gap-2 px-3 py-2.5 sm:px-4 border-b border-border bg-card"
      >
        <InputGroup.Root inset class="pf-search-wrap w-full sm:flex-[1_1_220px]">
          <span aria-hidden="true" class="ui-ic pf-search-ic left-3! icon-[lucide--search]"></span>
          <InputGroup.Input
            type="search"
            class="pf-input pl-9!"
            id="trdex-q"
            aria-label="Search trainers or areas"
            placeholder="Search trainers or areas…"
            oninput={() => {
              api.pfRenderTrainerDex?.();
            }}
          />
        </InputGroup.Root>
        <div class="pf-chip-toggles pf-trdex-filters flex items-center gap-2 w-full sm:w-auto">
          <Label
            class="pf-chip-toggle inline-flex items-center gap-1.5 box-border h-8 py-0 px-2.5 rounded-[6px] border border-border bg-[var(--surface-elevated)] text-muted-foreground text-xs font-semibold cursor-pointer select-none whitespace-nowrap transition-colors shrink-0"
          >
            <Checkbox
              id="trdex-hide-done"
              checked={profileChecks['trdex-hide-done']}
              onCheckedChange={(checked) => {
                setCompletionFilter('trdex-hide-done', checked);
                api.pfRenderTrainerDex?.();
              }}
            /> Hide defeated
          </Label>
          <NativeSelect.Root
            inline
            class="pf-select pf-select-sm pf-trdex-tier min-w-0 flex-1 sm:flex-none max-w-none!"
            aria-label="Trainer tier"
            value={profileTabs.trainers}
            onchange={(event) => {
              profileTabs.trainers = event.currentTarget.value;
              api.pfRenderTrainerDex?.();
            }}
          >
            <NativeSelect.Option value="all">All trainers</NativeSelect.Option>
            <NativeSelect.Option value="boss">Bosses only</NativeSelect.Option>
            <NativeSelect.Option value="marked">Tough trainers and minibosses</NativeSelect.Option>
            <NativeSelect.Option value="miniboss">Minibosses only</NativeSelect.Option>
            <NativeSelect.Option value="tough">Tough trainers only</NativeSelect.Option>
            <NativeSelect.Option value="specialist">Specialists only</NativeSelect.Option>
            <NativeSelect.Option value="regular">Regular trainers only</NativeSelect.Option>
          </NativeSelect.Root>
        </div>
      </div>
      <div id="pf-tower"></div>
      <div class="pf-trdex-ledger" id="pf-trdex-list"></div>
    </div>
    <div class="mt-3 flex justify-end px-1">
      <Button
        variant="link"
        size="xs"
        type="button"
        class="font-mono text-muted-foreground hover:text-foreground"
        onclick={() => {
          showWorkbench = !showWorkbench;
        }}
      >
        <span>{showWorkbench ? 'Hide contributor trainer workbench' : 'Contributor route proposal workbench'}</span>
        {#if !showWorkbench}
          <span aria-hidden="true" class="icon-[lucide--chevron-right] size-3.5 shrink-0 opacity-65"></span>
        {/if}
      </Button>
    </div>
    {#if showWorkbench}
      {#if WorkbenchComp}
        <WorkbenchComp autoOpen />
      {:else if workbenchError}
        <div class="mt-2">
          <ViewLoadError
            stale={workbenchError.stale}
            onRetry={() => {
              workbenchError = null;
              void workbenchModule.load();
            }}
          />
        </div>
      {:else}
        <p class="mt-2 text-xs text-muted-foreground">Loading contributor workbench…</p>
      {/if}
    {/if}
  </ToolRoute>

  <!-- PAGE: SESSION JOURNAL -->
  <ToolRoute page="journal">
    <div class="pf-journal-workbench rounded-[8px] border border-border bg-card overflow-hidden">
      <div class="pf-journal-bar flex items-center justify-between gap-2 border-b border-border bg-card px-3">
        <div class="pf-jfilt-bar" id="pf-jfilt-bar">
          <RadioGroup.Root
            class="contents"
            aria-label="Journal entries"
            value={profileTabs.journal}
            onValueChange={(v) => api.pfSetJournalFilter?.(v)}
          >
            <RadioGroup.Item class={['pf-jfilt', { active: profileTabs.journal === 'all' }]} value="all">
              All
            </RadioGroup.Item>
            <RadioGroup.Item class={['pf-jfilt', { active: profileTabs.journal === 'catch' }]} value="catch">
              Catches
            </RadioGroup.Item>
            <RadioGroup.Item class={['pf-jfilt', { active: profileTabs.journal === 'badge' }]} value="badge">
              Badges
            </RadioGroup.Item>
            <RadioGroup.Item class={['pf-jfilt', { active: profileTabs.journal === 'sync' }]} value="sync">
              Sync &amp; Saves
            </RadioGroup.Item>
          </RadioGroup.Root>
        </div>
        <Button
          variant="outline"
          size="sm"
          type="button"
          class="shrink-0"
          onclick={() => {
            api.pfClearJournal?.();
          }}
        >
          Clear
        </Button>
      </div>
      <div class="pf-journal-list pf-flush-list" id="pf-journal-list"></div>
    </div>
  </ToolRoute>

  <!-- PAGE: POKÉMON COMPARATOR -->
  <ToolRoute page="compare">
    <Card size="sm" class="gap-0 pf-card">
      <CardHeader class="flex pf-card-hdr pf-tool-hdr">
        <div class="pf-tool-hdr-l flex items-center gap-2 flex-wrap min-w-0 max-w-full">
          <h3>
            <span aria-hidden="true" class="ui-ic icon-[lucide--shield]"></span> Pokémon Comparator
          </h3>
          <Badge variant="outline" class="pf-pill">Stat Winners Highlighted</Badge>
        </div>
        <Button
          variant="outline"
          size="sm"
          type="button"
          onclick={() => {
            api.pfSendCompareToCalc?.();
          }}
          title="Load Slot 1 vs Slot 2 directly into the Damage Calculator"
        >
          <span aria-hidden="true" class="ui-ic ui-ic-red icon-[lucide--swords]"></span> Calc 1 vs 2
        </Button>
      </CardHeader>
      <div class="pf-cmp-sels grid grid-cols-[repeat(3,_minmax(0,_1fr))] gap-2 mb-2.5">
        <div class="pf-combo" id="cmp-combo-0" data-placeholder="Slot 1 Pokémon…"></div>
        <div class="pf-combo" id="cmp-combo-1" data-placeholder="Slot 2 Pokémon…"></div>
        <div class="pf-combo" id="cmp-combo-2" data-placeholder="Slot 3 Pokémon (optional)…"></div>
      </div>
      <div class="pf-cmp-grid" id="pf-cmp-grid"></div>
    </Card>
  </ToolRoute>

  <!-- PAGE: SAVE BACKUP VAULT & MEMORY LINK -->
  <ToolRoute page="vault">
    <div
      class="pf-vault-workbench grid grid-cols-1 lg:grid-cols-2 gap-px bg-[var(--border)] border border-border rounded-[8px] overflow-hidden"
    >
      <section class="bg-card flex flex-col min-w-0">
        <div class="flex items-center justify-between gap-2 px-4 py-2.5 border-b border-border bg-card">
          <h3
            class="m-0 inline-flex items-center gap-1.5 font-mono text-[10.5px] font-bold uppercase tracking-[0.12em] text-foreground"
          >
            <span aria-hidden="true" class="ui-ic text-muted-foreground icon-[lucide--save]"></span> Save Backup Vault
          </h3>
          <Button
            variant="outline"
            size="sm"
            type="button"
            onclick={() => {
              api.pfBackupCurrentSave?.();
            }}
          >
            + Backup Active
          </Button>
        </div>
        <p class="pf-muted m-0 px-4 py-3 border-b border-border leading-relaxed">
          Validated <code>.sav</code> snapshots stored privately in your browser’s IndexedDB (up to 20). Load any snapshot
          back into the viewer or download it to restore.
        </p>
        <div
          class="pf-journal-list pf-flush-list flex-1 min-h-[168px] [scrollbar-gutter:stable] [&>*]:shrink-0"
          id="pf-backups-list"
          aria-live="polite"
        >
          <div class="loading-preview grid gap-2 p-4" aria-busy="true">
            <Skeleton class="h-4 w-3/4" />
            <Skeleton class="h-4 w-1/2" />
          </div>
        </div>
      </section>

      <section class="bg-card flex flex-col min-w-0">
        <div class="flex items-center justify-between gap-2 px-4 py-2.5 border-b border-border bg-card">
          <h3
            class="m-0 inline-flex items-center gap-1.5 font-mono text-[10.5px] font-bold uppercase tracking-[0.12em] text-foreground"
          >
            <span aria-hidden="true" class="ui-ic ui-ic-sky icon-[lucide--link]"></span> Memory Link
          </h3>
          <Badge variant="outline" class="pf-pill" id="ml-status-pill">Ready</Badge>
        </div>
        <p class="pf-muted m-0 px-4 py-3 leading-relaxed">
          Unlocks Unova Memory Link immediately with no save upload required, or optionally patches a local
          <code>.sav</code> / <code>.dsv</code> copy.
        </p>
        <ul class="m-0 p-0 list-none border-y border-border divide-y divide-border bg-background/40">
          <li class="px-4 py-2.5 flex items-baseline justify-between gap-3">
            <span class="text-xs font-semibold text-foreground">N’s Pokémon Encounters</span>
            <span class="font-mono text-[10.5px] text-muted-foreground text-right">Fixed 30 IV wild spawns</span>
          </li>
          <li class="px-4 py-2.5 flex items-baseline justify-between gap-3">
            <span class="text-xs font-semibold text-foreground">Past Flashback Scenes</span>
            <span class="font-mono text-[10.5px] text-muted-foreground text-right">Unova story cutscenes</span>
          </li>
          <li class="px-4 py-2.5 flex items-baseline justify-between gap-3">
            <span class="text-xs font-semibold text-foreground">Cheren &amp; Bianca Extras</span>
            <span class="font-mono text-[10.5px] text-muted-foreground text-right">Bonus rematches &amp; dialogue</span>
          </li>
        </ul>
        <div class="pf-muted m-0 px-4 py-2 min-h-7 text-xs!" id="ml-msg"></div>
        <div class="pf-row mt-auto px-4 py-2.5 border-t border-border bg-[var(--surface-elevated)]">
          <Button
            variant="default"
            size="sm"
            type="button"
            id="ml-unlock-btn"
            onclick={() => {
              api.pfUnlockMemoryLinkDirect?.();
            }}
          >
            <span aria-hidden="true" class="ui-ic icon-[lucide--link]"></span> Unlock Memory Link
          </Button>
          <Label
            class={[
              buttonVariants({ variant: 'outline', size: 'sm' }),
              'relative has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-ring has-[:focus-visible]:ring-offset-1',
            ]}
            title="Optional: select a .sav or .dsv file to generate a patched copy"
          >
            <span aria-hidden="true" class="ui-ic ui-ic-amber icon-[lucide--box]"></span> Patch .sav Copy…
            <Input
              type="file"
              id="ml-file-in"
              accept=".sav,.dsv"
              class="sr-only"
              onchange={(event) => {
                api.pfInspectMemoryLink?.(event.currentTarget);
              }}
            />
          </Label>
          <Button
            variant="default"
            size="sm"
            type="button"
            id="ml-apply-btn"
            hidden
            onclick={() => {
              api.pfDownloadMemoryLinkCopy?.();
            }}
          >
            <span aria-hidden="true" class="ui-ic icon-[lucide--download]"></span> Download Patched Copy
          </Button>
        </div>
      </section>
    </div>
  </ToolRoute>
</section>

<dialog
  id="pf-share-modal"
  class="qr-modal"
  aria-labelledby="pf-share-title"
  onclick={(event) => {
    if (event.target === event.currentTarget) api.pfCloseShareModal?.();
  }}
  oncancel={(event) => {
    event.preventDefault();
    api.pfCloseShareModal?.();
  }}
>
  <div class="qr-modal-card max-w-[560px]!">
    <div class="qr-modal-hdr">
      <h3 id="pf-share-title">
        <span aria-hidden="true" class="ui-ic ui-ic-violet icon-[lucide--camera]"></span> Export Trainer Card
      </h3>
      <Button
        variant="outline"
        size="icon-sm"
        type="button"
        class="qr-close-btn text-base leading-none"
        onclick={() => {
          api.pfCloseShareModal?.();
        }}
        aria-label="Close Trainer Card export"
      >
        ×
      </Button>
    </div>
    <div class="qr-modal-body" id="pf-share-body"></div>
  </div>
</dialog>

<dialog
  id="uc-cfg-modal"
  class="qr-modal"
  aria-labelledby="uc-cfg-title"
  onclick={(event) => {
    if (event.target === event.currentTarget) api.ucCloseSettings?.();
  }}
  oncancel={(event) => {
    event.preventDefault();
    api.ucCloseSettings?.();
  }}
>
  <div class="qr-modal-card max-w-[520px]!">
    <div class="qr-modal-hdr">
      <h3 id="uc-cfg-title">
        <span aria-hidden="true" class="ui-ic icon-[lucide--settings]"></span> Sync Key &amp; Server Settings
      </h3>
      <Button
        variant="outline"
        size="icon-sm"
        type="button"
        class="qr-close-btn text-base leading-none"
        onclick={() => {
          api.ucCloseSettings?.();
        }}
        aria-label="Close Sync Key settings"
      >
        ×
      </Button>
    </div>
    <div class="qr-modal-body uc-cfg-modal-body">
      <Field.Field class="uc-cfg-field flex flex-col gap-1.5">
        <Field.Label for="uc-synckey-input">Cross-Device Sync Key</Field.Label>
        <div class="pf-row">
          <Input
            type="text"
            class="pf-input flex-1!"
            id="uc-synckey-input"
            placeholder="Paste UC1:… Sync Key from another device"
          />
          <Button
            variant="default"
            size="sm"
            type="button"
            onclick={() => {
              api.ucApplySyncKey?.();
            }}
          >
            Link Key
          </Button>
          <Button
            variant="outline"
            size="sm"
            type="button"
            onclick={() => {
              api.ucCopySyncKey?.();
            }}
          >
            <span aria-hidden="true" class="ui-ic icon-[lucide--clipboard]"></span> Copy Key
          </Button>
        </div>
        <Field.Description class="pf-muted text-xs! mt-1!">
          Links your private Cloud Saves &amp; Profile token across phone and desktop - zero account or password needed.
        </Field.Description>
      </Field.Field>
      <Field.Field class="uc-cfg-field flex flex-col gap-1.5">
        <Field.Label for="uc-url-input">Unova Connect Relay Server</Field.Label>
        <div class="pf-row">
          <Input
            type="text"
            class="pf-input flex-1!"
            id="uc-url-input"
            placeholder="https://unova-link.arcanus-studio.workers.dev"
          />
          <Button
            variant="default"
            size="sm"
            type="button"
            onclick={() => {
              api.ucSaveUrl?.();
            }}
          >
            Save Server
          </Button>
        </div>
      </Field.Field>
    </div>
  </div>
</dialog>

<dialog
  id="uc-profile-modal"
  class="qr-modal"
  aria-labelledby="uc-pm-title"
  onclick={(event) => {
    if (event.target === event.currentTarget) api.ucCloseProfileModal?.();
  }}
  oncancel={(event) => {
    event.preventDefault();
    api.ucCloseProfileModal?.();
  }}
>
  <div class="qr-modal-card max-w-[520px]!">
    <div class="qr-modal-hdr">
      <h3 id="uc-pm-title">
        <span aria-hidden="true" class="ui-ic ui-ic-sky icon-[lucide--user]"></span> Unova Connect Profile
      </h3>
      <Button
        variant="outline"
        size="icon-sm"
        type="button"
        class="qr-close-btn text-base leading-none"
        onclick={() => {
          api.ucCloseProfileModal?.();
        }}
        aria-label="Close profile"
      >
        ×
      </Button>
    </div>
    <div class="qr-modal-body">
      <div id="uc-pm-body"></div>
    </div>
  </div>
</dialog>

<dialog
  id="ls-qr-modal"
  class="qr-modal"
  aria-labelledby="ls-qr-title"
  onclick={(event) => {
    if (event.target === event.currentTarget) api.lsCloseQrScanner?.();
  }}
  oncancel={(event) => {
    event.preventDefault();
    api.lsCloseQrScanner?.();
  }}
>
  <div class="qr-modal-card">
    <div class="qr-modal-hdr">
      <h3 id="ls-qr-title">
        <span aria-hidden="true" class="ui-ic ui-ic-sky icon-[lucide--camera]"></span> Scan 3DS LiveSync QR
      </h3>
      <Button
        variant="outline"
        size="icon-sm"
        type="button"
        class="qr-close-btn text-base leading-none"
        onclick={() => {
          api.lsCloseQrScanner?.();
        }}
        aria-label="Close QR scanner"
      >
        ×
      </Button>
    </div>
    <div class="qr-modal-body">
      <div
        id="ls-qr-video-wrap"
        class="qr-video-wrap relative w-full aspect-[4/3] rounded-xl overflow-hidden bg-background mb-2.5 border border-emerald-500/45"
        hidden
      >
        <video id="ls-qr-video" playsinline muted autoplay></video>
        <div
          class="qr-reticle absolute inset-[16%] rounded-xl pointer-events-none shadow-[0_0_0_9999px_rgba(2,6,23,.42)] border-2 border-emerald-400/90"
        >
          <div
            class="qr-scanline absolute left-[6%] right-[6%] h-0.5 top-[6%] [background:linear-gradient(90deg,_transparent,_#34d399,_transparent)] [box-shadow:0_0_8px_#34d399] [animation:qrBeam_2.1s_ease-in-out_infinite]"
          ></div>
        </div>
      </div>
      <div id="ls-qr-cam-bar" class="qr-cam-bar flex gap-2 mb-2.5" hidden>
        <Button
          variant="outline"
          size="sm"
          type="button"
          class="flex-1"
          id="ls-qr-flip-btn"
          onclick={() => {
            api.lsQrSwitchCamera?.();
          }}
        >
          <span aria-hidden="true" class="ui-ic ui-ic-sky icon-[lucide--arrow-right-left]"></span> Switch Camera
        </Button>
        <Button
          variant="destructive"
          size="sm"
          type="button"
          class="flex-1"
          onclick={() => {
            api.lsCloseQrScanner?.();
          }}
        >
          Stop Camera
        </Button>
      </div>
      <div id="ls-qr-status" class="qr-status">Point your camera at the C-Gear ONLINE QR code on your 3DS.</div>
      <div class="qr-photo-actions grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-2">
        <Label
          class={[
            buttonVariants({ variant: 'default', size: 'default' }),
            'relative w-full has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-ring has-[:focus-visible]:ring-offset-1',
          ]}
        >
          <span aria-hidden="true" class="ui-ic icon-[lucide--camera]"></span> Snap QR Photo
          <Input
            type="file"
            id="ls-qr-cam-input"
            accept="image/*"
            capture="environment"
            class="sr-only"
            onchange={(event) => {
              api.lsHandleQrFile?.(event.currentTarget);
            }}
          />
        </Label>
        <Label
          class={[
            buttonVariants({ variant: 'outline', size: 'default' }),
            'relative w-full has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-ring has-[:focus-visible]:ring-offset-1',
          ]}
        >
          <span aria-hidden="true" class="ui-ic ui-ic-violet icon-[lucide--camera]"></span> Pick QR Image
          <Input
            type="file"
            id="ls-qr-file-input"
            accept="image/*"
            class="sr-only"
            onchange={(event) => {
              api.lsHandleQrFile?.(event.currentTarget);
            }}
          />
        </Label>
      </div>
      <div class="pf-muted mt-2! text-xs! leading-snug!">
        100% local in your browser. Works with live camera (HTTPS/localhost) and native phone camera photo capture on
        local Wi-Fi (<code>http://</code>).
      </div>
    </div>
  </div>
</dialog>

<ConfirmDeleteDialog
  bind:open={
    () => !!confirmation.current,
    (next) => {
      if (!next) confirmation.current = null;
    }
  }
  title={confirmation.current?.title ?? ''}
  description={confirmation.current?.message ?? ''}
  confirmText={confirmation.current?.action ?? 'Confirm'}
  cancelText="Cancel"
  class="z-[3001] box-border max-w-[min(92vw,26rem)]! bg-card text-foreground"
  onConfirm={() => {
    confirmation.current?.accept();
    confirmation.current = null;
  }}
  onCancel={() => {
    confirmation.current = null;
  }}
/>

<style>
  :global(.pf-shell .pf-party-grid img),
  :global(.pf-shell .pf-box-grid img),
  :global(.pf-shell .calc-side img),
  :global(.pf-shell .sh-spr) {
    image-rendering: pixelated;
  }

  :global(.pf-cov-top .pf-cov-type-lbl) {
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 9px;
    font-weight: 800;
    letter-spacing: 0.06em;
    color: var(--foreground);
    margin-right: auto;
    line-height: 1;
  }

  :global(.calc-side .calc-st-inp) {
    width: 100%;
    min-width: 0;
    height: 28px;
    padding-inline: 4px;
    text-align: center;
    font-family: var(--font-mono);
    font-variant-numeric: tabular-nums;
    border: 1px solid var(--border);
    border-radius: 4px;
    background: var(--surface-elevated);
    color: var(--foreground);
  }

  :global(.calc-side .calc-st-inp:focus) {
    outline: none;
    border-color: var(--primary);
  }

  .pf-ls-peers {
    display: flex;
    flex-direction: column;
    gap: 6px;
    padding: 8px 10px;
    border-radius: 6px;
    border: 1px solid var(--border);
    background: var(--surface-elevated);
  }

  .pf-ls-peers-hdr {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }

  .pf-ls-peers-title {
    font-family: var(--font-mono);
    font-size: 10px;
    font-weight: 800;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--muted-foreground);
  }

  .pf-ls-peers-cnt {
    font-family: var(--font-mono);
    font-size: 10px;
    font-weight: 700;
    color: var(--muted-foreground);
    font-variant-numeric: tabular-nums;
  }

  .pf-ls-peers-form {
    display: flex;
    align-items: center;
    gap: 4px;
    padding: 3px;
    border-radius: 6px;
    border: 1px solid var(--border);
    background: var(--background);
  }

  .pf-ls-peer-list {
    display: flex;
    flex-direction: column;
    gap: 4px;
  }

  .pf-ls-peer-row {
    display: flex;
    align-items: center;
    gap: 6px;
    padding: 4px 6px;
    border-radius: 5px;
    background: var(--background);
    border: 1px solid var(--border);
    min-width: 0;
  }

  .pf-ls-peer-dot {
    width: 8px;
    height: 8px;
    border-radius: 999px;
    flex-shrink: 0;
    opacity: 0.55;
  }

  .pf-ls-peer-dot.is-live {
    opacity: 1;
    box-shadow: 0 0 0 2px color-mix(in srgb, currentColor 25%, transparent);
  }

  .pf-ls-peer-name {
    font-size: 11.5px;
    font-weight: 700;
    color: var(--foreground);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    max-width: 110px;
  }

  .pf-ls-peer-loc {
    flex: 1 1 auto;
    min-width: 0;
    font-size: 11px;
    color: var(--muted-foreground);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
</style>
