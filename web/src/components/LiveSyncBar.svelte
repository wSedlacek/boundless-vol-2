<script lang="ts">
  import { Button } from '$lib/components/ui/button';
  import { observeGuideIcons } from '../lib/assets';
  import { liveOpponents } from '../lib/live-opponents';
  import { isHtmlElement } from '../lib/dom-guards';

  let bar: HTMLDivElement;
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
    if (!/^[AZBP1-6]$/.test(key)) {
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
    button.click();
  }

  const w = () => window as any;
</script>

<svelte:window onkeydown={shortcut} />

<div bind:this={bar} id="ls-live-bar" class="ls-live-bar" hidden {@attach observeGuideIcons}>
  <span class="ls-live-tag"><span class="tb-sync-dot is-live"></span> 3DS LiveSync</span>
  <span id="ls-live-loc">Connected</span>
  <span id="ls-season-pill" class="ls-season-pill" hidden></span>
  <span
    id="ls-synced-pill"
    class="ls-live-sync-cnt text-[11px] font-extrabold text-emerald-800 bg-emerald-50 [border:1px_solid_#6ee7b7] rounded-full py-0.5 px-2"
    hidden
  >
    ✓ 0 synced
  </span>
  <Button
    variant="ghost"
    size="auto"
    type="button"
    class="ls-live-btn ls-af-on"
    id="ls-af-btn"
    aria-keyshortcuts="A"
    onclick={() => w().lsToggleAutoFollow?.()}
    title="Auto-scroll walkthrough to battles and zones"
  >
    <span aria-hidden="true" class="ui-ic ui-ic-gold icon-[lucide--compass]"></span>
    <span class="follow-label">Auto-Follow: ON</span>
    <span class="follow-mobile follow-mobile-on">Follow on</span>
    <span class="follow-mobile follow-mobile-off">Follow off</span>
  </Button>
  <Button
    variant="ghost"
    size="auto"
    type="button"
    class="ls-live-btn"
    id="ls-jump-loc-btn"
    aria-keyshortcuts="Z"
    onclick={() => w().pfJumpLiveZone?.()}
  >
    <svg class="ui-ic ui-ic-red" aria-hidden="true"><use href="#ic-pin" /></svg>
    <span class="desktop">Zone</span>
    <span class="mobile" id="ls-zone-name">Connected</span>
  </Button>
  <div class={['battle-row', { large: $liveOpponents.length > 2, 'has-opponents': $liveOpponents.length > 0 }]}>
    <Button
      variant="ghost"
      size="auto"
      type="button"
      class="ls-live-btn ls-live-battle"
      id="ls-battle-btn"
      aria-keyshortcuts="B"
      hidden
      onclick={() => w().pfOpenLiveBattleModal?.()}
    >
      <svg class="ui-ic ui-ic-red" aria-hidden="true"><use href="#ic-swords" /></svg>
      Current Battle
    </Button>
    {#each $liveOpponents as opponent (opponent.slot)}
      <Button
        variant="ghost"
        size="auto"
        type="button"
        class="ls-live-btn ls-opponent"
        aria-keyshortcuts={String(opponent.slot)}
        title={`Open ${opponent.name}${opponent.level ? ' Lv ' + opponent.level : ''} (${opponent.slot})`}
        onclick={opponent.open}
      >
        {#if opponent.sprite}<img src={opponent.sprite} alt="" width="24" height="24" />{/if}
        <span class={{ compact: $liveOpponents.length > 2 && Boolean(opponent.sprite) }}>{opponent.name}</span>
      </Button>
    {/each}
  </div>
  <Button
    variant="ghost"
    size="auto"
    type="button"
    class="ls-live-btn"
    aria-keyshortcuts="P"
    aria-label="Profile"
    onclick={() => w().setGuideView?.('profile')}
  >
    <svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-user" /></svg>
    <span class="desktop">Profile</span>
  </Button>
</div>

<style>
  :global(.ls-opponent) {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding-block: 1px;
  }
  :global(.ls-opponent) img {
    object-fit: contain;
    image-rendering: pixelated;
  }
  .mobile,
  .follow-mobile {
    display: none;
  }
  .battle-row {
    display: contents;
  }
  @media (max-width: 760px) {
    #ls-live-bar {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 5px;
      padding: 5px 7px;
      background: #fff;
      border-color: #a7d8c5;
      box-shadow: 0 4px 14px rgb(15 23 42 / 14%);
    }
    :global(html[data-theme='dark']) #ls-live-bar {
      background: #101a2c;
      border-color: #27534c;
    }
    .desktop,
    .ls-live-tag,
    #ls-live-loc,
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
      min-height: 36px;
      padding: 0 6px;
      font-size: 12px;
      border-radius: 8px;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    :global(#ls-jump-loc-btn) {
      order: -2;
      display: flex;
      align-items: center;
      gap: 6px;
      flex: 1 1 0;
      color: inherit;
      background: transparent;
      border: 0;
      font-weight: 850;
    }
    :global(#ls-jump-loc-btn)::before {
      content: '';
      flex: none;
      width: 7px;
      height: 7px;
      border-radius: 50%;
      background: #22c55e;
      box-shadow: 0 0 0 3px rgb(34 197 94 / 15%);
    }
    :global(#ls-jump-loc-btn) svg {
      display: none;
    }
    #ls-synced-pill {
      order: -1;
      border: 0;
      background: transparent;
      padding: 0 3px;
      font-size: 11px;
    }
    :global(#ls-af-btn) {
      flex: none;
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
    #ls-live-bar :global(button[aria-keyshortcuts='P']) {
      width: 36px;
      flex: none;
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
    :global(.ls-opponent) span {
      overflow: hidden;
      text-overflow: ellipsis;
    }
    :global(.ls-opponent) img {
      width: 30px;
      height: 30px;
      flex: none;
    }
    .large :global(#ls-battle-btn) {
      flex: 0 1 112px;
    }
    .large :global(.ls-opponent) {
      flex: 1 0 34px;
    }
    .large :global(.ls-opponent img) {
      width: 34px;
      height: 34px;
    }
    :global(.ls-opponent) img {
      transform: scale(1.2);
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
      width: 30px;
      height: 30px;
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
    }
  }
</style>
