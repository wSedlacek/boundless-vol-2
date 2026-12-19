<script lang="ts">
  import TrainerWorkbench from './TrainerWorkbench.svelte';
  import type { ProfileActions } from '$lib/profile-controls.svelte';
  import ToolRoute from './tool-route.svelte';
  import * as Field from '$lib/components/ui/field';
  import * as InputGroup from '$lib/components/ui/input-group';
  import * as RadioGroup from '$lib/components/ui/radio-group';
  import { Card, CardHeader } from '$lib/components/ui/card';
  import { Badge } from '$lib/components/ui/badge';
  import { Skeleton } from '$lib/components/ui/skeleton';
  import { Switch } from '$lib/components/ui/switch';
  import * as Tabs from '$lib/components/ui/tabs';
  import * as AlertDialog from '$lib/components/ui/alert-dialog';
  import { Button } from '$lib/components/ui/button';
  import { Input } from '$lib/components/ui/input';
  import { Label } from '$lib/components/ui/label';
  import { Checkbox } from '$lib/components/ui/checkbox';
  import * as NativeSelect from '$lib/components/ui/native-select';
  import { profileChecks, profileTabs, confirmation } from '$lib/profile-controls.svelte';

  // The lazy engine installs these handlers after the profile data is ready.
  const api: Window & Partial<ProfileActions> = window;
</script>

<section class="pf-shell w-full max-w-[1200px] min-w-0 box-border [margin:12px_auto_28px] py-0 px-4.5">
  <!-- PAGE: 3DS LIVESYNC & SAVE IMPORT (settings only; profile opens from the card) -->
  <ToolRoute page="sync">
    <div
      class="pf-tc pf-tc-open"
      id="pf-trainer-card"
      role="link"
      tabindex="0"
      title="Open Trainer Profile"
      onclick={() => {
        api.setGuideView?.('profile', 'profile');
      }}
      onkeydown={(event) => {
        if (event.key === 'Enter' || event.key === ' ') {
          event.preventDefault();
          api.setGuideView?.('profile', 'profile');
        }
      }}
    >
      <div class="pf-tc-top flex items-center justify-between gap-2.5 flex-wrap mb-[11px]">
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
        <div
          role="presentation"
          class="pf-row pf-tc-actions"
          onclick={(event) => {
            event.stopPropagation();
          }}
          onkeydown={(event) => {
            event.stopPropagation();
          }}
        >
          <Badge variant="outline" class="pf-pill" id="pf-source-pill" hidden></Badge>
          <Button
            variant="ghost"
            size="auto"
            type="button"
            class="pf-btn pf-danger"
            id="pf-clear-sync-btn"
            hidden
            onclick={() => {
              api.pfClearSyncedData?.();
            }}
          >
            Clear Imported Save
          </Button>
          <span class="pf-tc-go text-[12px] font-extrabold text-emerald-700 whitespace-nowrap" aria-hidden="true">
            Profile →
          </span>
        </div>
      </div>
      <div class="pf-tc-meta grid grid-cols-[repeat(5,_minmax(0,_1fr))] gap-2">
        <div class="pf-tc-kv"><span>Trainer ID</span><b id="pf-kv-tid"> - </b></div>
        <div class="pf-tc-kv"><span>Play Time</span><b id="pf-kv-time"> - </b></div>
        <div class="pf-tc-kv"><span>Money</span><b id="pf-kv-money"> - </b></div>
        <div class="pf-tc-kv"><span>Difficulty / Starter</span><b id="pf-kv-mode">Normal</b></div>
        <div class="pf-tc-kv"><span>Current Location</span><b id="pf-kv-loc"> - </b></div>
      </div>
    </div>

    <div class="pf-grid-2 pf-sync-grid">
      <!-- 3DS C-Gear LiveSync Card -->
      <Card size="sm" class="gap-0 pf-card pf-sync-card" id="pf-ls-card">
        <div class="pf-sc-head flex items-center justify-between gap-2.5">
          <div class="pf-sc-id">
            <span class="pf-sc-orb" aria-hidden="true">
              <svg
                width="19"
                height="19"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2.2"
                stroke-linecap="round"
                stroke-linejoin="round"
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
                class="pf-sc-sub text-[11.5px] [color:var(--muted,_#64748b)] mt-px whitespace-nowrap overflow-hidden text-ellipsis"
              >
                Tap C-Gear → ONLINE on your 3DS
              </div>
            </div>
          </div>
          <Badge variant="outline" class="pf-pill" id="ls-status-pill">Offline</Badge>
        </div>

        <Button
          variant="ghost"
          size="auto"
          type="button"
          class="pf-qr-hero"
          id="ls-qr-btn"
          onclick={() => {
            api.lsOpenQrScanner?.();
          }}
        >
          <span
            class="pf-qr-ico w-9.5 h-9.5 rounded-[10px] shrink-0 [background:rgba(255,255,255,.18)] [border:1px_solid_rgba(255,255,255,.26)] inline-flex items-center justify-center"
            aria-hidden="true"
          >
            <svg
              width="20"
              height="20"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2.2"
              stroke-linecap="round"
              stroke-linejoin="round"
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
          <span class="pf-qr-arr text-[18px] font-extrabold opacity-88 shrink-0" aria-hidden="true">→</span>
        </Button>

        <div
          class="pf-or-div flex items-center gap-2.5 text-[10.5px] font-extrabold uppercase tracking-[.06em] [color:var(--muted,_#94a3b8)] [margin:-2px_0]"
        >
          or connect via pokebw.local / LAN IP / token
        </div>

        <div
          class="pf-conn-bar flex items-center gap-1.5 [padding:4px_4px_4px_13px] rounded-[12px] [border:1px_solid_var(--border,_#cbd5e1)] [background:var(--bg-soft,_#f8fafc)] [transition:border-color_.15s,_box-shadow_.15s]"
        >
          <Input
            type="text"
            class="pf-input"
            id="ls-host-input"
            value="pokebw.local"
            placeholder="pokebw.local, 10.0.0.46, or pokebw-xxxxxxxx"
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
            variant="ghost"
            size="auto"
            type="button"
            class="pf-btn pf-emerald"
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
            variant="ghost"
            size="auto"
            type="button"
            class="pf-btn"
            id="ls-snap-btn"
            disabled
            onclick={() => {
              api.lsRequestSnapshot?.();
            }}
          >
            ↻ Refresh
          </Button>
          <Button
            variant="ghost"
            size="auto"
            type="button"
            class="pf-btn"
            id="ls-boxes-btn"
            disabled
            onclick={() => {
              api.lsFetchBoxes?.();
            }}
          >
            <span aria-hidden="true" class="ui-ic ui-ic-amber icon-[lucide--box]"></span> 40 Boxes
          </Button>
          <Button
            variant="ghost"
            size="auto"
            type="button"
            class="pf-btn"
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
          class="pf-toggle-row flex items-center justify-between gap-2.5 py-2 px-[11px] rounded-[10px] cursor-pointer [background:var(--bg-soft,_#f8fafc)] [border:1px_solid_var(--border,_#e2e8f0)]"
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

        <div class="pf-ls-foot" id="pf-ls-foot">
          <span class="pf-ls-dot w-[7px] h-[7px] rounded-[50%] shrink-0 bg-slate-400" aria-hidden="true"></span>
          <span
            class="pf-ls-msg text-[11px] font-semibold text-slate-600 leading-[1.3] [display:-webkit-box] [-webkit-line-clamp:2] [-webkit-box-orient:vertical] overflow-hidden"
            id="ls-msg"
          >
            {location.protocol === 'https:'
              ? 'Ready · Tap Connect to find pokebw.local on Wi-Fi, scan QR, or enter IP / Cloud Token'
              : 'Ready · Ensure 3DS & browser are on the same Wi-Fi'}
          </span>
        </div>
      </Card>

      <!-- Local .sav / .dsv / .srm Import & Auto-Sync Card -->
      <Card size="sm" class="gap-0 pf-card pf-sav-card">
        <div class="pf-sc-head flex items-center justify-between gap-2.5">
          <div class="pf-sc-id">
            <span class="pf-sc-orb is-sav" aria-hidden="true">
              <svg
                width="19"
                height="19"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2.1"
                stroke-linecap="round"
                stroke-linejoin="round"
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
                class="pf-sc-sub text-[11.5px] [color:var(--muted,_#64748b)] mt-px whitespace-nowrap overflow-hidden text-ellipsis"
              >
                melonDS · DeSmuME · TwilightMenu++ · RetroArch
              </div>
            </div>
          </div>
          <Badge variant="outline" class="pf-pill" id="sav-status-pill">No File</Badge>
        </div>

        <Label
          class="pf-sav-drop flex-1 flex flex-col items-center justify-center gap-2.5 [border:1.5px_dashed_#cbd5e1] rounded-[13px] py-4.5 px-4 cursor-pointer bg-slate-50 text-center [transition:border-color_.16s,_background_.16s,_box-shadow_.16s,_transform_.12s]"
          id="pf-dropzone"
          for="pf-save-file"
        >
          <Input
            type="file"
            id="pf-save-file"
            accept=".sav,.dsv,.srm"
            hidden
            onchange={(event) => {
              api.pfHandleSaveInput?.(event.currentTarget);
            }}
          />
          <span
            class="pf-sav-drop-ico w-10 h-10 rounded-[11px] inline-flex items-center justify-center bg-white [border:1px_solid_#e2e8f0] text-amber-600 [box-shadow:0_2px_6px_rgba(15,23,42,.06)] [transition:transform_.15s,_border-color_.15s,_background_.15s]"
            aria-hidden="true"
          >
            <svg
              width="20"
              height="20"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2.1"
              stroke-linecap="round"
              stroke-linejoin="round"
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
          <span
            class="pf-sav-browse-pill inline-flex items-center justify-center h-7.5 py-0 px-3.5 rounded-[8px] mt-0.5 text-[12px] font-extrabold bg-slate-900 text-white [border:1px_solid_#0f172a] [transition:background_.14s,_border-color_.14s,_color_.14s]"
          >
            Choose File
          </span>
        </Label>

        <div
          class="pf-sav-foot flex items-center justify-between gap-2.5 min-h-11 box-border py-1.5 px-[11px] rounded-[10px] bg-slate-50 [border:1px_solid_#e2e8f0]"
        >
          <div class="pf-sav-privacy flex items-center gap-[9px] min-w-0 flex-1">
            <span aria-hidden="true" class="ui-ic ui-ic-emerald icon-[lucide--shield]"></span>
            <div class="pf-sav-priv-txt min-w-0">
              <b>100% Local in Browser</b>
              <span id="sav-msg">Never uploaded · Imports Party, 40 PC Boxes &amp; Dex</span>
            </div>
          </div>
          <Button
            variant="ghost"
            size="auto"
            type="button"
            class="pf-btn pf-btn-sm pf-sav-watch-btn"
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
          variant="ghost"
          size="auto"
          type="button"
          class="pf-btn pf-emerald"
          onclick={() => {
            api.openTrackerModal?.();
          }}
        >
          <span aria-hidden="true" class="ui-ic icon-[lucide--trophy]"></span> Reopen Completion Dashboard
        </Button>
        <Button
          variant="ghost"
          size="auto"
          type="button"
          class="pf-btn"
          onclick={() => {
            api.setGuideView?.('profile', 'profile');
          }}
        >
          ← Profile Overview
        </Button>
        <Button
          variant="ghost"
          size="auto"
          type="button"
          class="pf-btn"
          onclick={() => {
            api.setGuideView?.('profile', 'team');
          }}
        >
          Team
        </Button>
        <Button
          variant="ghost"
          size="auto"
          type="button"
          class="pf-btn"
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
    <div class="uc-hero" id="uc-hero">
      <div class="uc-hero-top flex items-center justify-between gap-2.5 flex-wrap">
        <div class="pf-sc-id">
          <span
            class="uc-orb w-9.5 h-9.5 rounded-[11px] shrink-0 inline-flex items-center justify-center [background:rgba(99,102,241,.14)] text-[#4f46e5] [border:1px_solid_rgba(99,102,241,.28)]"
            aria-hidden="true"
          >
            <svg
              width="19"
              height="19"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2.2"
              stroke-linecap="round"
              stroke-linejoin="round"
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
              class="pf-sc-sub text-[11.5px] [color:var(--muted,_#64748b)] mt-px whitespace-nowrap overflow-hidden text-ellipsis"
              id="uc-relay-lbl"
            >
              unova-link.arcanus-studio.workers.dev
            </div>
          </div>
        </div>
        <div class="pf-row uc-hero-actions">
          <Button
            variant="ghost"
            size="auto"
            type="button"
            class="pf-btn uc-hdr-btn"
            onclick={() => {
              api.ucToggleSettings?.();
            }}
            title="Configure Sync Key or custom Unova Link server"
          >
            <span aria-hidden="true" class="ui-ic icon-[lucide--settings]"></span> Sync Key
          </Button>
          <Button
            variant="ghost"
            size="auto"
            type="button"
            class="pf-btn uc-hdr-btn uc-hdr-icon-btn"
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

      <Tabs.Root class="contents" value={profileTabs.connect} onValueChange={(v) => api.ucSetSubTab?.(v)}>
        <Tabs.List variant="guide" class="uc-subtabs" aria-label="Unova Connect Sections">
          <Tabs.Trigger class="uc-stab active" data-uctab="lb" value="lb">
            <span aria-hidden="true" class="ui-ic ui-ic-gold icon-[lucide--trophy]"></span> Leaderboards
          </Tabs.Trigger>
          <Tabs.Trigger class="uc-stab" data-uctab="saves" value="saves">
            <span aria-hidden="true" class="ui-ic ui-ic-sky icon-[lucide--cloud]"></span> Cloud Saves
          </Tabs.Trigger>
          <Tabs.Trigger class="uc-stab" data-uctab="gifts" value="gifts">
            <span aria-hidden="true" class="ui-ic ui-ic-amber icon-[lucide--gift]"></span> Mystery Gifts
            <span
              class="uc-cnt py-px px-1.5 rounded-full text-[10px] font-black [background:rgba(16,185,129,.16)] text-emerald-700"
              id="uc-gifts-cnt"
              hidden
            >
              0
            </span>
          </Tabs.Trigger>
          <Tabs.Trigger class="uc-stab" data-uctab="gts" value="gts">
            <span aria-hidden="true" class="ui-ic ui-ic-sky icon-[lucide--globe]"></span> GTS
            <span
              class="uc-cnt py-px px-1.5 rounded-full text-[10px] font-black [background:rgba(16,185,129,.16)] text-emerald-700"
              id="uc-gts-cnt"
              hidden
            >
              0
            </span>
          </Tabs.Trigger>
        </Tabs.List>
      </Tabs.Root>
    </div>

    <!-- SUB-PANE 1: LEADERBOARDS -->
    <div class="uc-pane active" data-ucpane="lb">
      <Card size="sm" class="gap-0 pf-card">
        <div class="uc-toolbar flex items-center gap-2 flex-wrap mb-3">
          <NativeSelect.Root
            inline
            class="pf-select"
            id="uc-lb-sort"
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
            class="pf-select"
            id="uc-lb-game"
            onchange={() => {
              api.ucLoadLeaderboard?.();
            }}
          >
            <NativeSelect.Option value="boundless-b2">Boundless Black 2</NativeSelect.Option>
            <NativeSelect.Option value="bw2">Black 2 / White 2</NativeSelect.Option>
            <NativeSelect.Option value="all">All Games</NativeSelect.Option>
          </NativeSelect.Root>
          <Button
            variant="ghost"
            size="auto"
            type="button"
            class="pf-btn pf-emerald ml-auto!"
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
      </Card>
    </div>

    <!-- SUB-PANE 2: CLOUD SAVES -->
    <div class="uc-pane" data-ucpane="saves">
      <Card size="sm" class="gap-0 pf-card">
        <div class="uc-cs-upload">
          <div class="pf-row justify-between!">
            <b class="text-[13.5px]">
              <span aria-hidden="true" class="ui-ic ui-ic-sky icon-[lucide--cloud]"></span> Upload 1 MiB Cloud Save
            </b>
            <Badge variant="outline" class="pf-pill" id="uc-cs-tok-pill">No Sync Key Yet</Badge>
          </div>
          <div class="pf-row">
            <Input
              type="text"
              class="pf-input flex-1!"
              id="uc-cs-label"
              placeholder="Backup label (e.g. Pre-Elite Four)"
            />
            <Button
              variant="ghost"
              size="auto"
              type="button"
              class="pf-btn pf-emerald"
              id="uc-cs-up-cur-btn"
              onclick={() => {
                api.ucUploadCurrentSave?.();
              }}
            >
              ⬆ Upload Active Save
            </Button>
            <Label class="pf-btn pf-primary cursor-pointer!">
              <span aria-hidden="true" class="ui-ic ui-ic-amber icon-[lucide--box]"></span> Upload .sav File
              <Input
                type="file"
                id="uc-cs-file-in"
                accept=".sav,.dsv,.srm"
                hidden
                onchange={(event) => {
                  api.ucUploadSaveFile?.(event.currentTarget);
                }}
              />
            </Label>
          </div>
          <div class="pf-muted text-[11.5px]!" id="uc-cs-msg">
            Supports full 1 MiB Boundless Black 2 saves. First upload automatically creates your Sync Key.
          </div>
        </div>
        <div id="uc-cs-list" class="uc-cs-list">
          <div class="uc-empty">
            Upload a save or paste a Sync Key in
            <b><span aria-hidden="true" class="ui-ic icon-[lucide--settings]"></span> Sync Key</b>
            to view your Cloud Saves.
          </div>
        </div>
      </Card>
    </div>

    <!-- SUB-PANE 3: MYSTERY GIFTS -->
    <div class="uc-pane" data-ucpane="gifts">
      <Card size="sm" class="gap-0 pf-card">
        <div class="uc-gift-filters flex gap-1.5 flex-wrap items-center mb-3">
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
              <span aria-hidden="true" class="ui-ic ui-ic-sky icon-[lucide--calendar]"></span> Upcoming
            </RadioGroup.Item>
            <RadioGroup.Item class={['uc-gfilt', { active: profileTabs.gifts === 'ended' }]} value="ended">
              Ended
            </RadioGroup.Item>
          </RadioGroup.Root>
          <Input
            type="search"
            class="pf-input flex-1! min-w-[160px]!"
            id="uc-gift-q"
            placeholder="Search gifts, Pokémon, events…"
            oninput={() => {
              api.ucRenderGifts?.();
            }}
          />
        </div>
        <div class="pf-muted text-[11.5px]! mb-2.5!">
          Claim active gifts on 3DS via <b>Main Menu → Mystery Gift → Receive Gift → Get via Nintendo WFC</b>.
        </div>
        <div id="uc-gift-grid" class="uc-gift-grid">
          <div class="loading-preview uc-empty">Loading Mystery Gift calendar…</div>
        </div>
      </Card>
    </div>

    <!-- SUB-PANE 4: GTS BROWSER -->
    <div class="uc-pane" data-ucpane="gts">
      <Card size="sm" class="gap-0 pf-card">
        <div class="uc-toolbar flex items-center gap-2 flex-wrap mb-3">
          <Input
            type="search"
            class="pf-input flex-1! min-w-[150px]!"
            id="uc-gts-offer-q"
            placeholder="Filter offered Pokémon or trainer…"
            oninput={() => {
              api.ucRenderGts?.();
            }}
          />
          <Input
            type="search"
            class="pf-input flex-1! min-w-[140px]!"
            id="uc-gts-want-q"
            placeholder="Filter wanted Pokémon…"
            oninput={() => {
              api.ucRenderGts?.();
            }}
          />
          <Label class="pf-btn cursor-pointer!">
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
            variant="ghost"
            size="auto"
            type="button"
            class="pf-btn"
            onclick={() => {
              api.ucLoadGts?.();
            }}
          >
            ↻ Refresh GTS
          </Button>
        </div>
        <div id="uc-gts-grid" class="uc-gts-grid">
          <div class="loading-preview uc-empty">Loading live GTS listings…</div>
        </div>
      </Card>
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
                  class="pf-seg-cnt py-0 px-[5px] rounded-full text-[9.5px] font-black tabular-nums [background:rgba(148,163,184,.18)] text-slate-600"
                  id="pf-tm-synced-cnt"
                >
                  0
                </span>
              </Tabs.Trigger>
              <Tabs.Trigger class="pf-seg-btn" data-tmode="planner" value="planner">
                Team Planner
                <span
                  class="pf-seg-cnt py-0 px-[5px] rounded-full text-[9.5px] font-black tabular-nums [background:rgba(148,163,184,.18)] text-slate-600"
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
            variant="ghost"
            size="auto"
            type="button"
            class="pf-btn pf-btn-sm"
            id="pf-copy-to-plan-btn"
            hidden
            onclick={() => {
              api.pfCopySyncedToPlanner?.();
            }}
            title="Copy your live synced party into the editable Team Planner"
          >
            <span aria-hidden="true" class="ui-ic ui-ic-sky icon-[lucide--clipboard]"></span> Clone Synced
          </Button>
          <Button
            variant="ghost"
            size="auto"
            type="button"
            class="pf-btn pf-btn-sm"
            onclick={() => {
              api.pfOpenObsOverlay?.();
            }}
          >
            <span aria-hidden="true" class="ui-ic icon-[lucide--camera]"></span> OBS Overlay
          </Button>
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
          class="pf-cov-legend inline-flex items-center gap-[9px] flex-wrap text-[10.5px] font-bold text-slate-500"
          aria-label="Coverage Legend"
        >
          <span class="pf-cov-lg-item"><i class="pf-lg-dot is-off"></i> SE Moves</span>
          <span class="pf-cov-lg-item"><i class="pf-lg-dot is-weak"></i> Weak</span>
          <span class="pf-cov-lg-item"><i class="pf-lg-dot is-res"></i> Resist / Imm</span>
          <Button
            variant="ghost"
            size="auto"
            type="button"
            class="pf-btn pf-btn-sm"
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
      <div class="pf-cov-grid" id="pf-cov-grid"></div>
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
        <div class="pf-box-nav-ctrl inline-flex items-center gap-[5px] flex-wrap">
          <Button
            variant="ghost"
            size="auto"
            type="button"
            class="pf-btn pf-btn-sm pf-icon-btn"
            id="pf-box-prev"
            onclick={() => {
              api.pfStepBox?.(-1);
            }}
            title="Previous Box"
            aria-label="Previous Box"
          >
            ‹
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
            variant="ghost"
            size="auto"
            type="button"
            class="pf-btn pf-btn-sm pf-icon-btn"
            id="pf-box-next"
            onclick={() => {
              api.pfStepBox?.(1);
            }}
            title="Next Box"
            aria-label="Next Box"
          >
            ›
          </Button>
          <Button
            variant="ghost"
            size="auto"
            type="button"
            class="pf-btn pf-btn-sm"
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
        class="pf-box-toolbar flex items-center gap-[5px] flex-wrap py-1.5 px-2 mb-[9px] rounded-[9px] bg-slate-50 [border:1px_solid_#e2e8f0]"
      >
        <InputGroup.Root inset class="pf-search-wrap">
          <span aria-hidden="true" class="ui-ic pf-search-ic icon-[lucide--search]"></span>
          <InputGroup.Input
            type="search"
            class="pf-input"
            id="pf-box-q"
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
        <div class="pf-chip-toggles inline-flex items-center gap-[5px] flex-wrap">
          <Label
            class="pf-chip-toggle inline-flex items-center gap-[5px] box-border h-7 py-0 px-2 rounded-[7px] [border:1px_solid_#cbd5e1] bg-slate-50 text-slate-600 text-[11px] font-bold cursor-pointer select-none whitespace-nowrap [transition:background_.12s,_border-color_.12s,_color_.12s]"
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
            class="pf-chip-toggle inline-flex items-center gap-[5px] box-border h-7 py-0 px-2 rounded-[7px] [border:1px_solid_#cbd5e1] bg-slate-50 text-slate-600 text-[11px] font-bold cursor-pointer select-none whitespace-nowrap [transition:background_.12s,_border-color_.12s,_color_.12s]"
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
            class="pf-chip-toggle inline-flex items-center gap-[5px] box-border h-7 py-0 px-2 rounded-[7px] [border:1px_solid_#cbd5e1] bg-slate-50 text-slate-600 text-[11px] font-bold cursor-pointer select-none whitespace-nowrap [transition:background_.12s,_border-color_.12s,_color_.12s]"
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
          variant="ghost"
          size="auto"
          type="button"
          class="pf-btn pf-btn-sm"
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
        <div class="pf-tool-hdr-l flex items-center gap-2 flex-wrap min-w-0 max-w-full">
          <h3>
            <span aria-hidden="true" class="ui-ic ui-ic-red icon-[lucide--swords]"></span> Gen 5 Damage Calc
          </h3>
          <Badge variant="outline" class="pf-pill" id="calc-speed-pill">-</Badge>
        </div>
        <div class="pf-row">
          <Button
            variant="ghost"
            size="auto"
            type="button"
            class="pf-btn pf-btn-sm"
            id="calc-ai-toggle"
            onclick={() => {
              api.calcToggleAiDrawer?.();
            }}
            aria-expanded="false"
            title="Estimate the next switch from move power and typing"
          >
            <span aria-hidden="true" class="ui-ic ui-ic-sky icon-[lucide--target]"></span> Switch Estimate
          </Button>
          <Button
            variant="ghost"
            size="auto"
            type="button"
            class="pf-btn pf-btn-sm"
            onclick={() => {
              api.calcCopySummary?.();
            }}
            title="Copy matchup readout to clipboard"
          >
            <span aria-hidden="true" class="ui-ic icon-[lucide--clipboard]"></span> Copy
          </Button>
        </div>
      </CardHeader>

      <!-- Compact Single-Glance Verdict Strip -->
      <div class="calc-res-banner" id="calc-res-banner">
        <div class="calc-verdict-row flex items-center justify-between gap-3.5 flex-wrap">
          <div class="calc-verdict-left">
            <span
              class="calc-verdict-dir text-[10.5px] font-extrabold text-slate-500 tracking-[.01em]"
              id="calc-res-dir"
            >
              Attacker → Defender
            </span>
            <div class="calc-verdict-headline flex items-center gap-2 flex-wrap">
              <span class="calc-res-main" id="calc-res-main">Select an Attacker, Move, and Defender</span>
              <span class="calc-ko-badge" id="calc-ko-badge"> - </span>
              <div class="calc-mod-row" id="calc-mod-row"></div>
            </div>
          </div>
          <div class="calc-verdict-right flex items-center gap-2.5 flex-[0_1_380px] min-w-[240px]">
            <div class="calc-hp-vis" id="calc-hp-vis">
              <div
                class="calc-hp-meta flex justify-between gap-2 text-[10px] font-extrabold text-slate-600 tabular-nums"
              >
                <span id="calc-hp-lbl">Defender HP</span>
                <span id="calc-hp-rem-txt"> - </span>
              </div>
              <div
                class="calc-hp-track relative h-2 rounded-full overflow-hidden bg-slate-200 [border:1px_solid_#cbd5e1]"
              >
                <div class="calc-hp-rem-max" id="calc-hp-rem-max"></div>
                <div class="calc-hp-rem-min" id="calc-hp-rem-min"></div>
              </div>
            </div>
            <Button
              variant="ghost"
              size="auto"
              type="button"
              class="pf-btn pf-btn-sm calc-rolls-btn"
              id="calc-rolls-toggle"
              onclick={() => {
                api.calcToggleRolls?.();
              }}
              aria-expanded="false"
            >
              16 Rolls ▾
            </Button>
          </div>
        </div>
        <div class="calc-rolls-drawer" id="calc-rolls-drawer" hidden>
          <div
            class="calc-rolls text-[11px] [font-family:ui-monospace,_SFMono-Regular,_Menlo,_monospace] [color:var(--muted,_#475569)]"
            id="calc-res-rolls"
          ></div>
        </div>
        <div class="calc-rolls-drawer calc-log-drawer">
          <div class="calc-log-hdr flex justify-between items-center font-semibold text-[.8rem] mb-1.5">
            <span>Fight Log</span><Button
              variant="ghost"
              size="auto"
              type="button"
              class="pf-btn pf-btn-sm"
              onclick={() => {
                api.calcClearFightLog?.();
              }}
            >
              Clear
            </Button>
          </div>
          <div class="calc-fight-log" id="calc-fight-log"></div>
        </div>
      </div>

      <!-- 3-Column Pro Workbench: Attacker | Battlefield Rail | Defender -->
      <div class="calc-workbench grid grid-cols-[minmax(0,_1fr)_186px_minmax(0,_1fr)] gap-[9px] items-stretch">
        <div class="calc-side" id="calc-side-a"></div>

        <aside class="calc-field-rail" aria-label="Battlefield Conditions">
          <div
            class="calc-rail-hdr flex items-center justify-between text-[9.5px] font-black uppercase tracking-[.06em] text-slate-500 pb-1 [border-bottom:1px_solid_#e2e8f0]"
          >
            <span>Battlefield</span>
            <Button
              variant="ghost"
              size="auto"
              type="button"
              class="calc-rail-reset"
              onclick={() => {
                api.calcResetField?.();
              }}
              title="Reset battlefield conditions"
            >
              Reset
            </Button>
          </div>
          <div class="calc-rail-selects flex flex-col gap-[5px]">
            <Label class="calc-rail-sel-grp">
              <span>Weather</span>
              <NativeSelect.Root
                inline
                class="pf-select pf-select-sm"
                id="calc-weather"
                onchange={() => {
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
                class="pf-select pf-select-sm"
                id="calc-terrain"
                onchange={() => {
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
          <div class="calc-rail-toggles flex flex-col gap-1">
            <Label
              class="pf-chip-toggle inline-flex items-center gap-[5px] box-border h-7 py-0 px-2 rounded-[7px] [border:1px_solid_#cbd5e1] bg-slate-50 text-slate-600 text-[11px] font-bold cursor-pointer select-none whitespace-nowrap [transition:background_.12s,_border-color_.12s,_color_.12s]"
            >
              <Checkbox
                id="calc-crit"
                checked={profileChecks['calc-crit']}
                onCheckedChange={(checked) => {
                  profileChecks['calc-crit'] = checked;
                  api.calcRun?.();
                }}
              /> Critical Hit
            </Label>
            <Label
              class="pf-chip-toggle inline-flex items-center gap-[5px] box-border h-7 py-0 px-2 rounded-[7px] [border:1px_solid_#cbd5e1] bg-slate-50 text-slate-600 text-[11px] font-bold cursor-pointer select-none whitespace-nowrap [transition:background_.12s,_border-color_.12s,_color_.12s]"
            >
              <Checkbox
                id="calc-reflect"
                checked={profileChecks['calc-reflect']}
                onCheckedChange={(checked) => {
                  profileChecks['calc-reflect'] = checked;
                  api.calcRun?.();
                }}
              /> Reflect
            </Label>
            <Label
              class="pf-chip-toggle inline-flex items-center gap-[5px] box-border h-7 py-0 px-2 rounded-[7px] [border:1px_solid_#cbd5e1] bg-slate-50 text-slate-600 text-[11px] font-bold cursor-pointer select-none whitespace-nowrap [transition:background_.12s,_border-color_.12s,_color_.12s]"
            >
              <Checkbox
                id="calc-lightscreen"
                checked={profileChecks['calc-lightscreen']}
                onCheckedChange={(checked) => {
                  profileChecks['calc-lightscreen'] = checked;
                  api.calcRun?.();
                }}
              /> Light Screen
            </Label>
            <Label
              class="pf-chip-toggle inline-flex items-center gap-[5px] box-border h-7 py-0 px-2 rounded-[7px] [border:1px_solid_#cbd5e1] bg-slate-50 text-slate-600 text-[11px] font-bold cursor-pointer select-none whitespace-nowrap [transition:background_.12s,_border-color_.12s,_color_.12s]"
            >
              <Checkbox
                id="calc-doubles"
                checked={profileChecks['calc-doubles']}
                onCheckedChange={(checked) => {
                  profileChecks['calc-doubles'] = checked;
                  api.calcRun?.();
                }}
              />
              <span class="calc-lbl-wide">Spread / Doubles (0.75×)</span>
              <span class="calc-lbl-narrow">Doubles</span>
            </Label>
            <Label
              class="pf-chip-toggle inline-flex items-center gap-[5px] box-border h-7 py-0 px-2 rounded-[7px] [border:1px_solid_#cbd5e1] bg-slate-50 text-slate-600 text-[11px] font-bold cursor-pointer select-none whitespace-nowrap [transition:background_.12s,_border-color_.12s,_color_.12s]"
            >
              <Checkbox
                id="calc-helpinghand"
                checked={profileChecks['calc-helpinghand']}
                onCheckedChange={(checked) => {
                  profileChecks['calc-helpinghand'] = checked;
                  api.calcRun?.();
                }}
              /> Helping Hand
            </Label>
            <Label
              class="pf-chip-toggle inline-flex items-center gap-[5px] box-border h-7 py-0 px-2 rounded-[7px] [border:1px_solid_#cbd5e1] bg-slate-50 text-slate-600 text-[11px] font-bold cursor-pointer select-none whitespace-nowrap [transition:background_.12s,_border-color_.12s,_color_.12s]"
            >
              <Checkbox
                id="calc-gravity"
                checked={profileChecks['calc-gravity']}
                onCheckedChange={(checked) => {
                  profileChecks['calc-gravity'] = checked;
                  api.calcRun?.();
                }}
              /> Gravity
            </Label>
            <Label
              class="pf-chip-toggle inline-flex items-center gap-[5px] box-border h-7 py-0 px-2 rounded-[7px] [border:1px_solid_#cbd5e1] bg-slate-50 text-slate-600 text-[11px] font-bold cursor-pointer select-none whitespace-nowrap [transition:background_.12s,_border-color_.12s,_color_.12s]"
            >
              <Checkbox
                id="calc-tr"
                checked={profileChecks['calc-tr']}
                onCheckedChange={(checked) => {
                  profileChecks['calc-tr'] = checked;
                  api.calcRun?.();
                }}
              /> Trick Room
            </Label>
            <Label
              class="pf-chip-toggle inline-flex items-center gap-[5px] box-border h-7 py-0 px-2 rounded-[7px] [border:1px_solid_#cbd5e1] bg-slate-50 text-slate-600 text-[11px] font-bold cursor-pointer select-none whitespace-nowrap [transition:background_.12s,_border-color_.12s,_color_.12s]"
            >
              <Checkbox
                id="calc-sr"
                checked={profileChecks['calc-sr']}
                onCheckedChange={(checked) => {
                  profileChecks['calc-sr'] = checked;
                  api.calcRun?.();
                }}
              /> Stealth Rock
            </Label>
            <div class="calc-rail-tw-row grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-1">
              <Label
                class="pf-chip-toggle inline-flex items-center gap-[5px] box-border h-7 py-0 px-2 rounded-[7px] [border:1px_solid_#cbd5e1] bg-slate-50 text-slate-600 text-[11px] font-bold cursor-pointer select-none whitespace-nowrap [transition:background_.12s,_border-color_.12s,_color_.12s]"
              >
                <Checkbox
                  id="calc-twa"
                  checked={profileChecks['calc-twa']}
                  onCheckedChange={(checked) => {
                    profileChecks['calc-twa'] = checked;
                    api.calcRun?.();
                  }}
                /> TW Atk
              </Label>
              <Label
                class="pf-chip-toggle inline-flex items-center gap-[5px] box-border h-7 py-0 px-2 rounded-[7px] [border:1px_solid_#cbd5e1] bg-slate-50 text-slate-600 text-[11px] font-bold cursor-pointer select-none whitespace-nowrap [transition:background_.12s,_border-color_.12s,_color_.12s]"
              >
                <Checkbox
                  id="calc-twb"
                  checked={profileChecks['calc-twb']}
                  onCheckedChange={(checked) => {
                    profileChecks['calc-twb'] = checked;
                    api.calcRun?.();
                  }}
                /> TW Def
              </Label>
            </div>
          </div>
          <Button
            variant="ghost"
            size="auto"
            type="button"
            class="pf-btn pf-btn-sm calc-rail-swap"
            onclick={() => {
              api.calcSwapSides?.();
            }}
          >
            <span aria-hidden="true" class="ui-ic ui-ic-sky icon-[lucide--arrow-right-left]"></span> Swap Sides
          </Button>
        </aside>

        <div class="calc-side" id="calc-side-b"></div>
      </div>

      <!-- Collapsible Gen 5 B2W2 Post-KO Switch Estimate Predictor Drawer -->
      <div class="calc-ai-drawer" id="calc-ai-drawer" hidden>
        <div id="calc-ai-panel"></div>
      </div>
    </Card>
  </ToolRoute>

  <!-- TAB 5: SHINY HUNT TRACKER -->
  <ToolRoute page="shiny">
    <Card size="sm" class="gap-0 pf-card">
      <CardHeader class="flex pf-card-hdr pf-tool-hdr">
        <div class="pf-tool-hdr-l flex items-center gap-2 flex-wrap min-w-0 max-w-full">
          <h3>
            <span aria-hidden="true" class="ui-ic ui-ic-gold icon-[lucide--sparkles]"></span> Shiny Hunt Tracker
          </h3>
          <Badge variant="outline" class="pf-pill" id="sh-luck-pill">Ready</Badge>
        </div>
        <div class="pf-row">
          <Button
            variant="ghost"
            size="auto"
            type="button"
            class="pf-btn pf-btn-sm"
            id="sh-timer-btn"
            onclick={() => {
              api.shToggleTimer?.();
            }}
          >
            <span aria-hidden="true" class="ui-ic ui-ic-sky icon-[lucide--clock]"></span>
            <span id="sh-timer-lbl">Start Timer</span>
          </Button>
          <Button
            variant="ghost"
            size="auto"
            type="button"
            class="pf-btn pf-btn-sm"
            onclick={() => {
              api.shOpenFloating?.();
            }}
          >
            <span aria-hidden="true" class="ui-ic icon-[lucide--camera]"></span> Pop-Out
          </Button>
          <Button variant="ghost" size="auto" class="pf-btn pf-btn-sm" href="#app-shiny-rates">
            <span aria-hidden="true" class="ui-ic ui-ic-sky icon-[lucide--chart-column]"></span> Odds Table
          </Button>
        </div>
      </CardHeader>
      <div
        class="pf-sh-controls grid grid-cols-[minmax(200px,_1.3fr)_minmax(185px,_1fr)_auto_auto] gap-1.5 items-center mb-2.5"
      >
        <div class="pf-combo" id="sh-target-combo" data-placeholder="Search Shiny target Pokémon…"></div>
        <NativeSelect.Root
          inline
          class="pf-select"
          id="sh-method-sel"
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
        <Label
          class="pf-chip-toggle inline-flex items-center gap-[5px] box-border h-7 py-0 px-2 rounded-[7px] [border:1px_solid_#cbd5e1] bg-slate-50 text-slate-600 text-[11px] font-bold cursor-pointer select-none whitespace-nowrap [transition:background_.12s,_border-color_.12s,_color_.12s]"
        >
          <Checkbox
            id="sh-charm-cb"
            checked={profileChecks['sh-charm-cb']}
            onCheckedChange={(checked) => {
              profileChecks['sh-charm-cb'] = checked;
              api.shUpdateOdds?.();
            }}
          />
          <svg class="ui-ic ui-ic-violet" aria-hidden="true"><use href="#ic-orb" /></svg> Shiny Charm
        </Label>
        <Label
          class="pf-chip-toggle inline-flex items-center gap-[5px] box-border h-7 py-0 px-2 rounded-[7px] [border:1px_solid_#cbd5e1] bg-slate-50 text-slate-600 text-[11px] font-bold cursor-pointer select-none whitespace-nowrap [transition:background_.12s,_border-color_.12s,_color_.12s]"
          title="Auto-increment when 3DS LiveSync detects a wild encounter with your target"
        >
          <Checkbox
            id="sh-autols-cb"
            checked={profileChecks['sh-autols-cb']}
            onCheckedChange={(checked) => {
              profileChecks['sh-autols-cb'] = checked;
            }}
          />
          <span aria-hidden="true" class="ui-ic ui-ic-emerald icon-[lucide--radio]"></span> LiveSync Auto +1
        </Label>
      </div>
      <div class="sh-stage flex flex-col overflow-hidden rounded-[12px] [border:1px_solid_#dbe2ec] bg-white mb-3">
        <div class="sh-stage-main flex items-center justify-between gap-4.5 flex-wrap py-4 px-4.5">
          <div class="sh-stage-id">
            <img id="sh-spr" class="sh-spr" alt="Shiny target" />
            <div class="sh-readout min-w-0 flex-1">
              <div class="sh-target-nm" id="sh-name">Select a target Pokémon</div>
              <div class="sh-counter-row flex items-baseline gap-2">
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
                <span class="sh-counter-lbl text-[12px] font-bold text-slate-500">
                  encounters
                  <small class="sh-edit-hint text-[10px] font-semibold opacity-65">(click to edit)</small>
                </span>
              </div>
            </div>
          </div>
          <div
            class="sh-kpis grid grid-cols-[repeat(3,_minmax(112px,_1fr))] gap-2 shrink-0"
            aria-label="Shiny Odds Metrics"
          >
            <div class="sh-kpi py-[7px] px-2.5"><span>Current Odds</span><b id="sh-kpi-odds">1 / 512</b></div>
            <div class="sh-kpi py-[7px] px-2.5"><span>Cumulative Chance</span><b id="sh-kpi-cum">0.0%</b></div>
            <div class="sh-kpi py-[7px] px-2.5"><span>95% Threshold</span><b id="sh-kpi-95">1,532</b></div>
            <div class="sh-kpi py-[7px] px-2.5"><span>Pace / Elapsed</span><b id="sh-kpi-pace"> - </b></div>
          </div>
          <div class="pf-muted sh-odds-line" id="sh-odds-line" hidden></div>
        </div>
        <div class="sh-prog-wrap [padding:0_15px_10px] flex flex-col gap-1">
          <div class="sh-prog-track"><div class="sh-prog-fill w-0!" id="sh-prog-fill"></div></div>
          <div class="sh-prog-labels flex justify-between text-[10px] font-bold text-slate-500 tabular-nums">
            <span id="sh-prog-left">0% of expected odds</span>
            <span id="sh-prog-right">Target 1× odds: 512</span>
          </div>
        </div>
        <div
          class="sh-stage-foot flex items-center justify-between gap-3 flex-wrap py-2.5 px-4.5 bg-slate-50 [border-top:1px_solid_#e2e8f0]"
        >
          <div class="pf-muted sh-kbd-hint">
            Shortcuts: <code>Space</code> / <code>+</code> add · <code>Backspace</code> / <code>−</code> undo
          </div>
          <div class="sh-actions">
            <div
              class="sh-stepper inline-flex items-stretch rounded-[9px] overflow-hidden [border:1px_solid_#cbd5e1] bg-white"
            >
              <Button
                variant="ghost"
                size="auto"
                type="button"
                class="sh-step-minus h-7.5 min-w-8.5 py-0 px-2 text-[11.5px]"
                onclick={() => {
                  api.shStep?.(-1);
                }}
                title="Undo last encounter (Backspace or -)"
                aria-label="Undo 1 encounter"
              >
                −1
              </Button>
              <Button
                variant="ghost"
                size="auto"
                type="button"
                class="sh-big-btn"
                onclick={() => {
                  api.shStep?.(1);
                }}
              >
                +1 Encounter
              </Button>
              <Button
                variant="ghost"
                size="auto"
                type="button"
                class="sh-step-plus5"
                onclick={() => {
                  api.shStep?.(5);
                }}
                title="Add 5 encounters (e.g. horde / batch)"
              >
                +5
              </Button>
            </div>
            <span class="sh-act-sep w-px h-5 bg-slate-300 shrink-0" aria-hidden="true"></span>
            <Button
              variant="ghost"
              size="auto"
              type="button"
              class="sh-caught-btn"
              onclick={() => {
                api.shMarkCaught?.();
              }}
            >
              <span aria-hidden="true" class="ui-ic icon-[lucide--check]"></span> Caught
            </Button>
            <Button
              variant="ghost"
              size="auto"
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
      <h4 class="sh-log-hdr [margin:12px_0_6px] text-[13px] font-extrabold">Completed Hunts Log</h4>
      <div class="pf-journal-list" id="sh-history"></div>
    </Card>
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
        <Tabs.List variant="guide" class="pf-seg-ctrl" aria-label="Zone mode">
          <Tabs.Trigger class="pf-seg-btn pf-zmode active" data-zmode="missing" value="missing">
            Missing Dex
          </Tabs.Trigger>
          <Tabs.Trigger class="pf-seg-btn pf-zmode" data-zmode="all" value="all">All Zones</Tabs.Trigger>
        </Tabs.List>
      </Tabs.Root>
      <div class="pf-zx-stats grid grid-cols-3 gap-2 my-2.5 mx-0" id="pf-zrec-stats"></div>
      <InputGroup.Root inset class="pf-search-wrap pf-tool-subsearch">
        <span aria-hidden="true" class="ui-ic pf-search-ic icon-[lucide--search]"></span>
        <InputGroup.Input
          type="search"
          class="pf-input"
          id="zrec-q"
          placeholder="Filter by zone or missing Pokémon…"
          oninput={() => {
            api.pfRenderZoneRecs?.();
          }}
        />
      </InputGroup.Root>
      <div class="pf-chip-toggles inline-flex items-center gap-[5px] flex-wrap" id="zrec-hide-wrap" hidden>
        <Label
          class="pf-chip-toggle inline-flex items-center gap-[5px] box-border h-7 py-0 px-2 rounded-[7px] [border:1px_solid_#cbd5e1] bg-slate-50 text-slate-600 text-[11px] font-bold cursor-pointer select-none whitespace-nowrap [transition:background_.12s,_border-color_.12s,_color_.12s]"
        >
          <Checkbox
            id="zrec-hide-done"
            checked={profileChecks['zrec-hide-done']}
            onCheckedChange={(checked) => {
              profileChecks['zrec-hide-done'] = checked;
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
    <Card size="sm" class="gap-0 pf-card pf-trdex-card">
      <CardHeader class="flex pf-card-hdr pf-hdr-inline">
        <h3>
          <span aria-hidden="true" class="ui-ic ui-ic-red icon-[lucide--swords]"></span> Trainer Battle Pokédex
        </h3>
      </CardHeader>
      <div class="pf-zx-stats grid grid-cols-3 gap-2 my-2.5 mx-0" id="pf-trdex-kpis"></div>
      <InputGroup.Root inset class="pf-search-wrap pf-tool-subsearch">
        <span aria-hidden="true" class="ui-ic pf-search-ic icon-[lucide--search]"></span>
        <InputGroup.Input
          type="search"
          class="pf-input"
          id="trdex-q"
          placeholder="Search trainers or areas…"
          oninput={() => {
            api.pfRenderTrainerDex?.();
          }}
        />
      </InputGroup.Root>
      <div class="pf-chip-toggles pf-trdex-filters flex w-full items-stretch gap-2 flex-wrap">
        <Label
          class="pf-chip-toggle inline-flex items-center gap-[5px] box-border h-7 py-0 px-2 rounded-[7px] [border:1px_solid_#cbd5e1] bg-slate-50 text-slate-600 text-[11px] font-bold cursor-pointer select-none whitespace-nowrap [transition:background_.12s,_border-color_.12s,_color_.12s] [@media(max-width:720px)]:h-11 [@media(max-width:720px)]:px-3 [@media(max-width:720px)]:text-[13px]"
        >
          <Checkbox
            id="trdex-hide-done"
            checked={profileChecks['trdex-hide-done']}
            onCheckedChange={(checked) => {
              profileChecks['trdex-hide-done'] = checked;
              api.pfRenderTrainerDex?.();
            }}
          /> Hide defeated
        </Label>
        <NativeSelect.Root
          inline
          class="pf-select pf-trdex-tier min-w-0 [@media(max-width:720px)]:h-11 [@media(max-width:720px)]:min-h-11 [@media(max-width:720px)]:flex-1 [@media(max-width:720px)]:w-full"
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
      <div class="pf-zrec-list" id="pf-trdex-list"></div>
    </Card>
    <TrainerWorkbench />
  </ToolRoute>

  <!-- PAGE: SESSION JOURNAL -->
  <ToolRoute page="journal">
    <Card size="sm" class="gap-0 pf-card">
      <CardHeader class="flex pf-card-hdr pf-hdr-inline">
        <h3>
          <span aria-hidden="true" class="ui-ic ui-ic-amber icon-[lucide--clipboard]"></span> Session Journal
        </h3>
        <div class="pf-row">
          <Button
            variant="ghost"
            size="auto"
            type="button"
            class="pf-btn pf-btn-sm"
            onclick={() => {
              api.pfClearJournal?.();
            }}
          >
            Clear
          </Button>
        </div>
      </CardHeader>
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
      <div class="pf-journal-list" id="pf-journal-list"></div>
    </Card>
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
          variant="ghost"
          size="auto"
          type="button"
          class="pf-btn pf-btn-sm"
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
    <div class="pf-grid-2">
      <Card size="sm" class="gap-0 pf-card">
        <CardHeader class="flex pf-card-hdr pf-hdr-inline">
          <h3>
            <span aria-hidden="true" class="ui-ic icon-[lucide--save]"></span> Save Backup Vault
          </h3>
          <Button
            variant="ghost"
            size="auto"
            type="button"
            class="pf-btn pf-btn-sm"
            onclick={() => {
              api.pfBackupCurrentSave?.();
            }}
          >
            + Backup Active
          </Button>
        </CardHeader>
        <p class="pf-muted m-0 mb-2!">
          Validated <code>.sav</code> snapshots stored privately in your browser’s IndexedDB (up to 20). Load any snapshot
          back into the viewer or download it to restore.
        </p>
        <div
          class="pf-journal-list h-32 [scrollbar-gutter:stable] [&>*]:shrink-0"
          id="pf-backups-list"
          aria-live="polite"
        >
          <div class="loading-preview grid gap-2 py-3" aria-busy="true">
            <Skeleton class="h-4 w-3/4" />
            <Skeleton class="h-4 w-1/2" />
          </div>
        </div>
      </Card>
      <Card size="sm" class="gap-0 pf-card">
        <CardHeader class="flex pf-card-hdr pf-hdr-inline">
          <h3>
            <span aria-hidden="true" class="ui-ic ui-ic-sky icon-[lucide--link]"></span> Memory Link
          </h3>
          <Badge variant="outline" class="pf-pill" id="ml-status-pill">Ready</Badge>
        </CardHeader>
        <p class="pf-muted m-0 mb-2.5!">
          Unlocks Unova Memory Link (N’s Pokémon, flashback scenes &amp; Cheren/Bianca extras) immediately - no save
          upload required. Also optionally patches a local <code>.sav</code> / <code>.dsv</code> copy.
        </p>
        <div class="pf-muted m-0 mb-2.5! min-h-4!" id="ml-msg"></div>
        <div class="pf-row pf-card-actions-foot">
          <Button
            variant="ghost"
            size="auto"
            type="button"
            class="pf-btn pf-emerald"
            id="ml-unlock-btn"
            onclick={() => {
              api.pfUnlockMemoryLinkDirect?.();
            }}
          >
            <span aria-hidden="true" class="ui-ic icon-[lucide--link]"></span> Unlock Memory Link
          </Button>
          <Label class="pf-btn cursor-pointer!" title="Optional: select a .sav or .dsv file to generate a patched copy">
            <span aria-hidden="true" class="ui-ic ui-ic-amber icon-[lucide--box]"></span> Patch .sav Copy…
            <Input
              type="file"
              id="ml-file-in"
              accept=".sav,.dsv"
              hidden
              onchange={(event) => {
                api.pfInspectMemoryLink?.(event.currentTarget);
              }}
            />
          </Label>
          <Button
            variant="ghost"
            size="auto"
            type="button"
            class="pf-btn pf-primary"
            id="ml-apply-btn"
            hidden
            onclick={() => {
              api.pfDownloadMemoryLinkCopy?.();
            }}
          >
            ⬇ Download Patched Copy
          </Button>
        </div>
      </Card>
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
        variant="ghost"
        size="auto"
        type="button"
        class="qr-close-btn w-8 h-8 rounded-[8px] [border:1px_solid_var(--border,_#cbd5e1)] [background:var(--bg-soft,_#f8fafc)] [color:var(--ink,_#0f172a)] text-[18px] font-black leading-[1] cursor-pointer inline-flex items-center justify-center"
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
        variant="ghost"
        size="auto"
        type="button"
        class="qr-close-btn w-8 h-8 rounded-[8px] [border:1px_solid_var(--border,_#cbd5e1)] [background:var(--bg-soft,_#f8fafc)] [color:var(--ink,_#0f172a)] text-[18px] font-black leading-[1] cursor-pointer inline-flex items-center justify-center"
        onclick={() => {
          api.ucCloseSettings?.();
        }}
        aria-label="Close Sync Key settings"
      >
        ×
      </Button>
    </div>
    <div class="qr-modal-body uc-cfg-modal-body">
      <Field.Field class="uc-cfg-field flex flex-col gap-[5px]">
        <Field.Label for="uc-synckey-input">Cross-Device Sync Key</Field.Label>
        <div class="pf-row">
          <Input
            type="text"
            class="pf-input flex-1!"
            id="uc-synckey-input"
            placeholder="Paste UC1:… Sync Key from another device"
          />
          <Button
            variant="ghost"
            size="auto"
            type="button"
            class="pf-btn pf-emerald"
            onclick={() => {
              api.ucApplySyncKey?.();
            }}
          >
            Link Key
          </Button>
          <Button
            variant="ghost"
            size="auto"
            type="button"
            class="pf-btn"
            onclick={() => {
              api.ucCopySyncKey?.();
            }}
          >
            <span aria-hidden="true" class="ui-ic icon-[lucide--clipboard]"></span> Copy Key
          </Button>
        </div>
        <Field.Description class="pf-muted text-[11px]! mt-1!">
          Links your private Cloud Saves &amp; Profile token across phone and desktop - zero account or password needed.
        </Field.Description>
      </Field.Field>
      <Field.Field class="uc-cfg-field flex flex-col gap-[5px]">
        <Field.Label for="uc-url-input">Unova Connect Relay Server</Field.Label>
        <div class="pf-row">
          <Input
            type="text"
            class="pf-input flex-1!"
            id="uc-url-input"
            placeholder="https://unova-link.arcanus-studio.workers.dev"
          />
          <Button
            variant="ghost"
            size="auto"
            type="button"
            class="pf-btn pf-primary"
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
        variant="ghost"
        size="auto"
        type="button"
        class="qr-close-btn w-8 h-8 rounded-[8px] [border:1px_solid_var(--border,_#cbd5e1)] [background:var(--bg-soft,_#f8fafc)] [color:var(--ink,_#0f172a)] text-[18px] font-black leading-[1] cursor-pointer inline-flex items-center justify-center"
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
        variant="ghost"
        size="auto"
        type="button"
        class="qr-close-btn w-8 h-8 rounded-[8px] [border:1px_solid_var(--border,_#cbd5e1)] [background:var(--bg-soft,_#f8fafc)] [color:var(--ink,_#0f172a)] text-[18px] font-black leading-[1] cursor-pointer inline-flex items-center justify-center"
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
        class="qr-video-wrap relative w-full [aspect-ratio:4_/_3] rounded-[12px] overflow-hidden bg-slate-950 mb-2.5 [border:1.5px_solid_rgba(16,185,129,.45)]"
        hidden
      >
        <video id="ls-qr-video" playsinline muted autoplay></video>
        <div
          class="qr-reticle absolute [inset:16%] rounded-[12px] pointer-events-none [box-shadow:0_0_0_9999px_rgba(2,6,23,.42)] [border:2px_solid_rgba(52,211,153,.9)]"
        >
          <div
            class="qr-scanline absolute left-[6%] right-[6%] h-0.5 top-[6%] [background:linear-gradient(90deg,_transparent,_#34d399,_transparent)] [box-shadow:0_0_8px_#34d399] [animation:qrBeam_2.1s_ease-in-out_infinite]"
          ></div>
        </div>
      </div>
      <div id="ls-qr-cam-bar" class="qr-cam-bar flex gap-2 mb-2.5" hidden>
        <Button
          variant="ghost"
          size="auto"
          type="button"
          class="pf-btn"
          id="ls-qr-flip-btn"
          onclick={() => {
            api.lsQrSwitchCamera?.();
          }}
        >
          <span aria-hidden="true" class="ui-ic ui-ic-sky icon-[lucide--arrow-right-left]"></span> Switch Camera
        </Button>
        <Button
          variant="ghost"
          size="auto"
          type="button"
          class="pf-btn pf-danger"
          onclick={() => {
            api.lsCloseQrScanner?.();
          }}
        >
          Stop Camera
        </Button>
      </div>
      <div id="ls-qr-status" class="qr-status">Point your camera at the C-Gear ONLINE QR code on your 3DS.</div>
      <div class="qr-photo-actions grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-2">
        <Label class="pf-btn pf-primary cursor-pointer!">
          <span aria-hidden="true" class="ui-ic ui-ic-sky icon-[lucide--camera]"></span> Snap QR Photo
          <Input
            type="file"
            id="ls-qr-cam-input"
            accept="image/*"
            capture="environment"
            hidden
            onchange={(event) => {
              api.lsHandleQrFile?.(event.currentTarget);
            }}
          />
        </Label>
        <Label class="pf-btn cursor-pointer!">
          <span aria-hidden="true" class="ui-ic ui-ic-violet icon-[lucide--camera]"></span> Pick QR Image
          <Input
            type="file"
            id="ls-qr-file-input"
            accept="image/*"
            hidden
            onchange={(event) => {
              api.lsHandleQrFile?.(event.currentTarget);
            }}
          />
        </Label>
      </div>
      <div class="pf-muted mt-2! text-[11px]! leading-[1.4]!">
        100% local in your browser. Works with live camera (HTTPS/localhost) and native phone camera photo capture on
        local Wi-Fi (<code>http://</code>).
      </div>
    </div>
  </div>
</dialog>

<AlertDialog.Root
  open={!!confirmation.current}
  onOpenChange={(open) => {
    if (!open) confirmation.current = null;
  }}
>
  <AlertDialog.Content class="z-[3001] box-border max-w-[min(92vw,26rem)]! bg-card text-foreground">
    <AlertDialog.Header>
      <AlertDialog.Title>{confirmation.current?.title}</AlertDialog.Title>
      <AlertDialog.Description>{confirmation.current?.message}</AlertDialog.Description>
    </AlertDialog.Header>
    <AlertDialog.Footer>
      <AlertDialog.Cancel>Cancel</AlertDialog.Cancel>
      <AlertDialog.Action
        variant="destructive"
        onclick={() => {
          confirmation.current?.accept();
          confirmation.current = null;
        }}
      >
        {confirmation.current?.action}
      </AlertDialog.Action>
    </AlertDialog.Footer>
  </AlertDialog.Content>
</AlertDialog.Root>
