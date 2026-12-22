<script lang="ts">
  import { guideWindow } from '$lib/guide/guide-window';
  import UiIcon from '$lib/components/layout/UiIcon.svelte';
  import { get } from 'svelte/store';
  import { Button } from '$lib/components/ui/button';
  import { observeGuideIcons } from '../lib/assets';
  import { liveBattleHud, liveOpponents } from '../lib/live-opponents';
  import { isHtmlElement } from '../lib/dom-guards';

  let bar: HTMLDivElement;

  function hpTone(pct: number): string {
    if (pct > 50) {
      return 'is-high';
    }
    if (pct > 20) {
      return 'is-mid';
    }
    return 'is-low';
  }

  function shortcut(event: KeyboardEvent) {
    if (
      !bar ||
      bar.hidden ||
      event.defaultPrevented ||
      event.repeat ||
      event.isComposing ||
      event.altKey ||
      event.ctrlKey ||
      event.metaKey ||
      event.shiftKey
    ) {
      return;
    }
    const target = event.target;
    if (
      isHtmlElement(target) &&
      (target.isContentEditable || target.closest('input, textarea, select, [role="textbox"]'))
    ) {
      return;
    }
    const key = event.key.toUpperCase();
    if (!/^[AZBMP1-6]$/.test(key)) {
      return;
    }
    const dialog = document.querySelector(
      'dialog[open], [role="dialog"][data-state="open"], .guide-modal.is-open, .atlas-modal.is-open',
    );
    if (
      dialog &&
      !(dialog.matches('#guide-modal[data-mtype="tr"], #guide-modal[data-mtype="dex"]') && /^[B1-6]$/.test(key))
    ) {
      return;
    }
    const button = bar.querySelector<HTMLButtonElement>(`button[aria-keyshortcuts="${key}"]`);
    if (!button || button.hidden || button.disabled) {
      return;
    }
    event.preventDefault();
    if (/^[1-6]$/.test(key)) {
      const slotNum = Number(key);
      const opponent = get(liveOpponents).find((o) => o.slot === slotNum);
      if (opponent) {
        opponent.open();
        return;
      }
    }
    if (key === 'B') {
      guideWindow().pfOpenLiveBattleModal?.();
      return;
    }
    if (key === 'A') {
      guideWindow().lsToggleAutoFollow?.();
      return;
    }
    if (key === 'Z') {
      guideWindow().pfJumpLiveZone?.();
      return;
    }
    if (key === 'M') {
      guideWindow().pfOpenLiveMap?.();
      return;
    }
    if (key === 'P') {
      guideWindow().setGuideView?.('profile');
      return;
    }
    button.click();
  }
</script>

<svelte:window onkeydown={shortcut} />

<div
  bind:this={bar}
  id="ls-live-bar"
  class={['ls-live-bar', { 'in-battle': $liveBattleHud.active }]}
  hidden
  {@attach observeGuideIcons}
>
  <div class={['battle-row', { large: $liveOpponents.length > 2, 'has-opponents': $liveOpponents.length > 0 }]}>
    {#if $liveBattleHud.active && $liveBattleHud.activeAllies.length > 0}
      <div class="ls-ally-strip" aria-label="Your active Pokémon">
        {#each $liveBattleHud.activeAllies as ally (ally.slot)}
          <Button
            variant="ghost"
            size="auto"
            type="button"
            class={['ls-live-btn ls-ally', { 'is-shiny': ally.shiny, 'is-partner': ally.isPartner }]}
            title={ally.tooltip || `${ally.name}${ally.level ? ' Lv ' + ally.level : ''}`}
            onclick={ally.open}
          >
            {#if ally.sprite}
              <span class="ls-spr-wrap">
                <img src={ally.sprite} alt="" width="24" height="24" />
                {#if ally.shiny}<span class="ls-shiny-ic" aria-hidden="true"></span>{/if}
                {#if ally.gender === 0}
                  <span class="ls-g-ic is-m ls-g-pin" aria-hidden="true"></span>
                {:else if ally.gender === 1}
                  <span class="ls-g-ic is-f ls-g-pin" aria-hidden="true"></span>
                {/if}
              </span>
            {/if}
            <span class="ls-ally-meta">
              <span class="ls-ally-name">
                {ally.name}{#if !ally.sprite && ally.gender === 0}<span class="ls-g-ic is-m" aria-hidden="true"
                  ></span>{:else if !ally.sprite && ally.gender === 1}<span class="ls-g-ic is-f" aria-hidden="true"
                  ></span>{/if}
              </span>
              {#if ally.hpPct !== undefined && ally.hpPct >= 0}
                <span class="ls-hp-track" aria-hidden="true">
                  <i class={hpTone(ally.hpPct)} style:width={`${ally.hpPct}%`}></i>
                </span>
              {/if}
            </span>
            {#if ally.statusLabel}
              <span
                class={['ls-st-ic', `is-${ally.statusLabel.toLowerCase()}`]}
                data-st={ally.statusLabel}
                aria-hidden="true"
              ></span>
            {/if}
          </Button>
        {/each}
      </div>
      <span class="ls-vs-sep" aria-hidden="true">vs</span>
    {/if}

    <Button
      variant="ghost"
      size="auto"
      type="button"
      class={['ls-live-btn ls-live-battle', { 'is-wild': $liveBattleHud.isWild, 'is-shiny': $liveBattleHud.isShiny }]}
      id="ls-battle-btn"
      aria-keyshortcuts="B"
      hidden={!$liveBattleHud.active}
      title={$liveBattleHud.title || 'Current Battle'}
      onclick={() => guideWindow().pfOpenLiveBattleModal?.()}
    >
      {#if $liveBattleHud.isWild && $liveBattleHud.wildMon && $liveOpponents.length === 0}
        {@const wm = $liveBattleHud.wildMon}
        {#if wm.sprite}
          <span class="ls-spr-wrap">
            <img src={wm.sprite} alt="" width="24" height="24" />
            {#if wm.shiny}<span class="ls-shiny-ic" aria-hidden="true"></span>{/if}
            {#if wm.gender === 0}
              <span class="ls-g-ic is-m ls-g-pin" title="Male" aria-hidden="true"></span>
            {:else if wm.gender === 1}
              <span class="ls-g-ic is-f ls-g-pin" title="Female" aria-hidden="true"></span>
            {/if}
          </span>
        {:else}
          <svg class="ui-ic ui-ic-red" aria-hidden="true"><use href="#ic-swords" /></svg>
        {/if}
        <span class="ls-wild-meta">
          <span class="ls-battle-lbl">
            {wm.name}{#if !wm.sprite && wm.gender === 0}<span class="ls-g-ic is-m" title="Male" aria-hidden="true"
              ></span>{:else if !wm.sprite && wm.gender === 1}<span
                class="ls-g-ic is-f"
                title="Female"
                aria-hidden="true"
              ></span>{/if}{#if wm.level}
              Lv {wm.level}{/if}
          </span>
          {#if wm.hpPct !== undefined && wm.hpPct >= 0}
            <span class="ls-hp-track" aria-hidden="true">
              <i class={hpTone(wm.hpPct)} style:width={`${wm.hpPct}%`}></i>
            </span>
          {/if}
        </span>
        {#if wm.statusLabel}
          <span class={['ls-st-ic', `is-${wm.statusLabel.toLowerCase()}`]} data-st={wm.statusLabel} aria-hidden="true"
          ></span>
        {/if}
      {:else}
        <svg class="ui-ic ui-ic-red" aria-hidden="true"><use href="#ic-swords" /></svg>
        <span class="ls-battle-lbl">{$liveBattleHud.label || 'Battle'}</span>
        {#if $liveBattleHud.turn > 0}
          <span class="ls-turn-tag" aria-hidden="true">T{$liveBattleHud.turn}</span>
        {/if}
      {/if}
    </Button>

    {#each $liveOpponents as opponent (opponent.slot)}
      <Button
        variant="ghost"
        size="auto"
        type="button"
        class={[
          'ls-live-btn ls-opponent',
          {
            'is-active': opponent.active && !opponent.fainted,
            'is-fainted': opponent.fainted,
            'is-shiny': opponent.shiny,
          },
        ]}
        aria-keyshortcuts={String(opponent.slot)}
        title={opponent.tooltip ||
          `Open ${opponent.name}${opponent.level ? ' Lv ' + opponent.level : ''} (${opponent.slot})`}
        onclick={opponent.open}
      >
        {#if opponent.sprite}
          <span class="ls-spr-wrap">
            <img src={opponent.sprite} alt="" width="24" height="24" />
            {#if opponent.shiny}<span class="ls-shiny-ic" aria-hidden="true"></span>{/if}
            {#if opponent.gender === 0}
              <span class="ls-g-ic is-m ls-g-pin" aria-hidden="true"></span>
            {:else if opponent.gender === 1}
              <span class="ls-g-ic is-f ls-g-pin" aria-hidden="true"></span>
            {/if}
          </span>
        {/if}
        <span class="ls-opp-body">
          <span class={['ls-opp-name', { compact: $liveOpponents.length > 2 && Boolean(opponent.sprite) }]}>
            {opponent.name}{#if !opponent.sprite && opponent.gender === 0}<span class="ls-g-ic is-m" aria-hidden="true"
              ></span>{:else if !opponent.sprite && opponent.gender === 1}<span class="ls-g-ic is-f" aria-hidden="true"
              ></span>{/if}
          </span>
          {#if opponent.hpPct !== undefined && opponent.hpPct >= 0}
            <span class="ls-hp-track" aria-hidden="true">
              <i class={hpTone(opponent.hpPct)} style:width={`${opponent.hpPct}%`}></i>
            </span>
          {/if}
        </span>
        {#if opponent.statusLabel && !opponent.fainted}
          <span
            class={['ls-st-ic', `is-${opponent.statusLabel.toLowerCase()}`]}
            data-st={opponent.statusLabel}
            aria-hidden="true"
          ></span>
        {/if}
      </Button>
    {/each}
  </div>

  <div class="ls-meta-group">
    <Button
      variant="ghost"
      size="auto"
      type="button"
      class="ls-live-btn ls-zone-btn"
      id="ls-jump-loc-btn"
      aria-keyshortcuts="Z"
      aria-label="Jump to current zone"
      onclick={() => guideWindow().pfJumpLiveZone?.()}
    >
      <span class="tb-sync-dot is-live" aria-hidden="true"></span>
      <span class="desktop" id="ls-live-loc">Connected</span>
      <span class="mobile" id="ls-zone-name">Connected</span>
    </Button>

    <Button
      variant="ghost"
      size="auto"
      type="button"
      class="ls-live-btn ls-util-btn ls-map-btn"
      id="ls-live-map-btn"
      aria-keyshortcuts="M"
      aria-label="Show your location on map"
      title="Show your exact location on map (M)"
      onclick={() => guideWindow().pfOpenLiveMap?.()}
    >
      <UiIcon icon="icon-[lucide--map-pin]" tone="ui-ic-emerald" />
      <span class="desktop ls-idle-only">Map</span>
    </Button>

    {#if $liveBattleHud.active && $liveBattleHud.activeAllies.length > 0}
      {#each $liveBattleHud.activeAllies.slice(0, 2) as ally (ally.slot)}
        <Button
          variant="ghost"
          size="auto"
          type="button"
          class={['ls-live-btn ls-ally ls-ally-mob', { 'is-shiny': ally.shiny }]}
          title={ally.tooltip || ally.name}
          aria-label={ally.tooltip || ally.name}
          onclick={ally.open}
        >
          {#if ally.sprite}
            <span class="ls-spr-wrap">
              <img src={ally.sprite} alt="" width="24" height="24" />
              {#if ally.shiny}<span class="ls-shiny-ic" aria-hidden="true"></span>{/if}
              {#if ally.gender === 0}
                <span class="ls-g-ic is-m ls-g-pin" aria-hidden="true"></span>
              {:else if ally.gender === 1}
                <span class="ls-g-ic is-f ls-g-pin" aria-hidden="true"></span>
              {/if}
            </span>
          {/if}
          {#if ally.hpPct !== undefined && ally.hpPct >= 0}
            <span class="ls-hp-track" aria-hidden="true">
              <i class={hpTone(ally.hpPct)} style:width={`${ally.hpPct}%`}></i>
            </span>
          {/if}
        </Button>
      {/each}
    {/if}

    <span id="ls-season-pill" class="ls-season-pill ls-idle-only" hidden></span>
    <span
      id="ls-synced-pill"
      class="ls-live-sync-cnt ls-idle-only text-[11px] font-extrabold text-emerald-800 bg-emerald-50 [border:1px_solid_#6ee7b7] rounded-full py-0.5 px-2"
      hidden
    >
      ✓ 0 synced
    </span>

    <Button
      variant="ghost"
      size="auto"
      type="button"
      class="ls-live-btn ls-af-on ls-util-btn"
      id="ls-af-btn"
      aria-keyshortcuts="A"
      onclick={() => guideWindow().lsToggleAutoFollow?.()}
      title="Auto-scroll walkthrough to battles and zones"
    >
      <UiIcon icon="icon-[lucide--compass]" tone="ui-ic-gold" />
      <span class="follow-label">Auto-Follow: ON</span>
      <span class="follow-mobile follow-mobile-on">Follow</span>
      <span class="follow-mobile follow-mobile-off">Follow off</span>
    </Button>

    <Button
      variant="ghost"
      size="auto"
      type="button"
      class="ls-live-btn ls-util-btn"
      aria-keyshortcuts="P"
      aria-label="Profile"
      title="Open Trainer Profile (P)"
      onclick={() => guideWindow().setGuideView?.('profile')}
    >
      <svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-user" /></svg>
      <span class="desktop ls-idle-only">Profile</span>
    </Button>
  </div>
</div>

<style>
  #ls-live-bar {
    gap: 6px;
    padding: 5px 9px;
  }

  #ls-live-bar :global(.ls-live-btn) {
    height: 30px;
    box-sizing: border-box;
    padding-block: 0;
    gap: 5px;
  }

  .ls-live-bar:not(.in-battle) #ls-season-pill:not([hidden]),
  .ls-live-bar:not(.in-battle) #ls-synced-pill:not([hidden]) {
    height: 30px;
    box-sizing: border-box;
    display: inline-flex;
    align-items: center;
    gap: 5px;
  }

  .ls-meta-group {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    min-width: 0;
  }

  .battle-row {
    display: contents;
  }

  .ls-live-bar.in-battle .ls-idle-only {
    display: none;
  }

  .ls-live-bar.in-battle .ls-meta-group {
    margin-inline-start: 2px;
    padding-inline-start: 6px;
    border-inline-start: 1px solid var(--border);
  }

  .ls-live-bar.in-battle #ls-live-loc,
  .ls-live-bar.in-battle .follow-label {
    display: none;
  }

  .ls-live-bar.in-battle :global(#ls-jump-loc-btn),
  .ls-live-bar.in-battle :global(.ls-util-btn) {
    padding-inline: 6px;
  }

  :global(.ls-zone-btn) {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-weight: 800;
  }

  .ls-ally-strip {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    min-width: 0;
  }

  .ls-vs-sep {
    font-size: 10px;
    font-weight: 900;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    opacity: 0.55;
    padding-inline: 1px;
  }

  :global(.ls-ally),
  :global(.ls-opponent) {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    position: relative;
  }

  :global(.ls-ally) {
    background: color-mix(in srgb, #10b981 10%, var(--surface-elevated));
    border-color: color-mix(in srgb, #10b981 42%, var(--border));
  }

  :global(.ls-ally.is-partner) {
    background: color-mix(in srgb, #0ea5e9 10%, var(--surface-elevated));
    border-color: color-mix(in srgb, #0ea5e9 40%, var(--border));
  }

  :global(.ls-opponent.is-active) {
    border-color: #ef4444;
    background: color-mix(in srgb, #ef4444 9%, var(--surface-elevated));
    box-shadow: 0 0 0 1px rgb(239 68 68 / 25%);
  }

  :global(.ls-opponent.is-fainted) {
    opacity: 0.44;
    filter: grayscale(0.75);
  }

  :global(.ls-opponent.is-shiny),
  :global(.ls-ally.is-shiny) {
    border-color: #f59e0b;
    box-shadow: 0 0 0 1px rgb(245 158 11 / 32%);
  }

  .ls-spr-wrap {
    position: relative;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex: none;
  }

  .ls-spr-wrap img {
    object-fit: contain;
    image-rendering: pixelated;
    display: block;
  }

  .ls-ally-meta,
  .ls-wild-meta,
  .ls-opp-body {
    display: inline-flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 2px;
    min-width: 0;
  }

  .ls-ally-name,
  .ls-battle-lbl,
  .ls-opp-name {
    display: inline-flex;
    align-items: center;
    gap: 2px;
    line-height: 1.1;
    max-width: 120px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .ls-turn-tag {
    font-size: 9.5px;
    font-weight: 800;
    opacity: 0.72;
    font-variant-numeric: tabular-nums;
  }

  .ls-hp-track {
    display: block;
    width: 100%;
    min-width: 26px;
    height: 3px;
    border-radius: 999px;
    background: rgb(148 163 184 / 32%);
    overflow: hidden;
  }

  .ls-hp-track i {
    display: block;
    height: 100%;
    border-radius: inherit;
    transition: width 0.2s ease;
  }

  .ls-hp-track i.is-high {
    background: #22c55e;
  }

  .ls-hp-track i.is-mid {
    background: #f59e0b;
  }

  .ls-hp-track i.is-low {
    background: #ef4444;
  }

  .ls-shiny-ic {
    position: absolute;
    top: -2px;
    right: -2px;
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: #f59e0b;
    box-shadow: 0 0 0 1.5px var(--surface-elevated);
  }

  .ls-g-ic::before {
    font-size: 7.5px;
    font-weight: 800;
    line-height: 1;
  }

  .ls-g-ic.is-m::before {
    content: '♂';
    color: #3b82f6;
  }

  .ls-g-ic.is-f::before {
    content: '♀';
    color: #ec4899;
  }

  :global(html[data-theme='dark']) .ls-g-ic.is-m::before {
    color: #60a5fa;
  }

  :global(html[data-theme='dark']) .ls-g-ic.is-f::before {
    color: #f472b6;
  }

  .ls-g-pin {
    position: absolute;
    top: -1px;
    left: -1px;
    line-height: 1;
    text-shadow:
      0 0 2px var(--surface-elevated),
      0 0 2px var(--surface-elevated);
  }

  .ls-st-ic::before {
    content: attr(data-st);
    display: inline-block;
    padding: 0 3px;
    border-radius: 3px;
    font-size: 8.5px;
    font-weight: 900;
    line-height: 1.35;
    letter-spacing: 0.02em;
    color: #fff;
    background: #64748b;
  }

  .ls-st-ic.is-par::before {
    background: #ca8a04;
  }

  .ls-st-ic.is-brn::before {
    background: #dc2626;
  }

  .ls-st-ic.is-psn::before,
  .ls-st-ic.is-tox::before {
    background: #9333ea;
  }

  .ls-st-ic.is-slp::before {
    background: #64748b;
  }

  .ls-st-ic.is-frz::before {
    background: #0284c7;
  }

  :global(#ls-battle-btn) {
    display: inline-flex;
    align-items: center;
    gap: 5px;
  }

  .mobile,
  .follow-mobile,
  :global(.ls-ally-mob) {
    display: none;
  }

  @media (max-width: 760px) {
    #ls-live-bar {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 4px;
      padding: 5px 7px;
      background: #fff;
      border-color: #a7d8c5;
      box-shadow: 0 4px 14px rgb(15 23 42 / 14%);
    }

    :global(html[data-theme='dark']) #ls-live-bar {
      background: #101a2c;
      border-color: #27534c;
    }

    .ls-meta-group {
      display: flex;
      align-items: center;
      gap: 4px;
      flex: 1 0 100%;
      order: -1;
      min-width: 0;
    }

    .ls-live-bar.in-battle .ls-meta-group {
      margin-inline-start: 0;
      padding-inline-start: 0;
      border-inline-start: 0;
    }

    .desktop,
    #ls-season-pill {
      display: none;
    }

    .mobile {
      display: block;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    #ls-live-bar :global(button) {
      min-width: 0;
      height: 36px;
      min-height: 36px;
      padding: 0 6px;
      font-size: 12px;
      border-radius: 8px;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    :global(#ls-jump-loc-btn) {
      display: flex;
      align-items: center;
      gap: 6px;
      flex: 1 1 0;
      color: inherit;
      background: transparent;
      border: 0;
      font-weight: 850;
      justify-content: flex-start;
    }

    #ls-synced-pill {
      border: 0;
      background: transparent;
      padding: 0 3px;
      font-size: 11px;
      gap: 4px;
      flex: none;
    }

    :global(#ls-af-btn) {
      flex: none;
      gap: 5px;
      padding-inline: 8px;
    }

    :global(#ls-af-btn) .follow-label {
      display: none;
    }

    :global(#ls-af-btn.ls-af-on) .follow-mobile-on {
      display: inline;
    }

    :global(#ls-af-btn:not(.ls-af-on)) .follow-mobile-off {
      display: inline;
    }

    #ls-live-bar :global(button[aria-keyshortcuts='P']),
    #ls-live-bar :global(button[aria-keyshortcuts='M']) {
      width: 36px;
      flex: none;
    }

    .ls-ally-strip,
    .ls-vs-sep {
      display: none;
    }

    :global(.ls-ally-mob) {
      display: inline-flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 1px;
      width: 36px;
      padding: 2px 3px;
      flex: none;
    }

    :global(.ls-ally-mob) img {
      width: 24px;
      height: 24px;
    }

    :global(.ls-ally-mob) .ls-g-pin {
      bottom: auto;
      right: auto;
      top: -2px;
      left: -2px;
    }

    :global(.ls-ally-mob) .ls-hp-track {
      min-width: 0;
      width: 26px;
      height: 2.5px;
    }

    .battle-row {
      display: flex;
      order: 1;
      flex: 1 0 100%;
      min-width: 0;
      gap: 4px;
    }

    .battle-row:not(:global([data-has-battle])):not(.has-opponents) {
      display: none;
    }

    .battle-row :global(button) {
      flex: 1 1 0;
    }

    #ls-live-bar :global(.ls-opponent) {
      justify-content: center;
      padding: 0 2px;
      gap: 2px;
    }

    .ls-opp-body {
      align-items: center;
    }

    .ls-opp-name {
      max-width: none;
    }

    :global(.ls-opponent) img {
      width: 30px;
      height: 30px;
      flex: none;
      transform: scale(1.15);
    }

    .large :global(#ls-battle-btn) {
      flex: 0 1 108px;
    }

    .large :global(.ls-opponent) {
      flex: 1 0 34px;
    }

    .large :global(.ls-opponent img) {
      width: 32px;
      height: 32px;
    }

    .large .ls-opp-body {
      position: absolute;
      inset-inline: 3px;
      bottom: 2px;
      pointer-events: none;
    }

    .large .ls-hp-track {
      min-width: 0;
      height: 2.5px;
    }

    .large .ls-st-ic {
      display: none;
    }

    .ls-turn-tag {
      display: none;
    }

    #ls-synced-pill :global(.synced-label) {
      display: none;
    }

    :global(body.ls-bar-open [data-sonner-toaster]) {
      top: auto !important;
      bottom: calc(64px + env(safe-area-inset-bottom)) !important;
    }

    .compact {
      position: absolute;
      width: 1px;
      height: 1px;
      overflow: hidden;
      clip-path: inset(50%);
    }
  }

  @media (max-width: 370px) {
    #ls-live-bar :global(button) {
      font-size: 11px;
    }

    #ls-live-bar :global(#ls-battle-btn) {
      padding-inline: 3px;
    }

    :global(#ls-battle-btn) :global(svg),
    :global(#ls-af-btn) svg {
      display: none;
    }

    .large :global(.ls-opponent) {
      flex-basis: 32px;
    }

    .large :global(.ls-opponent img) {
      width: 28px;
      height: 28px;
    }
  }

  @media (min-width: 761px) and (hover: hover) and (pointer: fine) {
    #ls-live-bar :global(button[aria-keyshortcuts])::after {
      content: attr(aria-keyshortcuts);
      display: inline-block;
      margin-inline-start: 4px;
      padding: 1px 4px;
      border: 1px solid currentColor;
      border-radius: 4px;
      font: 700 10px/1.2 monospace;
      opacity: 0.78;
    }
  }
</style>
