<script lang="ts">
  import { liveOpponents } from '../lib/live-opponents';

  let bar: HTMLDivElement;
  function shortcut(event: KeyboardEvent) {
    if (!bar || bar.hidden || event.defaultPrevented || event.repeat || event.isComposing ||
        event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    const target = event.target;
    if (target instanceof HTMLElement && (target.isContentEditable ||
        target.closest('input, textarea, select, [role="textbox"]'))) return;
    const key = event.key.toUpperCase();
    if (!/^[AZBP1-6]$/.test(key)) return;
    const dialog = document.querySelector('dialog[open], .guide-modal.is-open, .atlas-modal.is-open');
    if (dialog && !(dialog.matches('#guide-modal[data-mtype="tr"], #guide-modal[data-mtype="dex"]') &&
        /^[B1-6]$/.test(key))) return;
    const button = bar.querySelector<HTMLButtonElement>(`button[aria-keyshortcuts="${key}"]`);
    if (!button || button.hidden || button.disabled) return;
    event.preventDefault();
    button.click();
  }

  const w = () => window as any;
</script>

<svelte:window onkeydown={shortcut} />

<div bind:this={bar} id="ls-live-bar" class="ls-live-bar" hidden>
  <span class="ls-live-tag"><span class="tb-sync-dot is-live"></span> 3DS LiveSync</span>
  <span id="ls-live-loc">Connected</span>
  <span id="ls-season-pill" class="ls-season-pill" hidden></span>
  <span id="ls-synced-pill" class="ls-live-sync-cnt" hidden>✓ 0 synced</span>
  <button
    type="button"
    class="ls-live-btn ls-af-on"
    id="ls-af-btn"
    aria-keyshortcuts="A"
    onclick={() => w().lsToggleAutoFollow?.()}
    title="Auto-scroll walkthrough to battles and zones"
  >
    <svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-compass" /></svg>
    <span class="follow-label">Auto-Follow: ON</span>
  </button>
  <button
    type="button"
    class="ls-live-btn"
    id="ls-jump-loc-btn"
    aria-keyshortcuts="Z"
    onclick={() => w().pfJumpLiveZone?.()}
  >
    <svg class="ui-ic ui-ic-red" aria-hidden="true"><use href="#ic-pin" /></svg>
    <span class="desktop">Zone</span>
    <span class="mobile" id="ls-zone-name">Connected</span>
  </button>
  <div class="battle-row" class:large={$liveOpponents.length > 2}>
    <button
      type="button"
      class="ls-live-btn ls-live-battle"
      id="ls-battle-btn"
      aria-keyshortcuts="B"
      hidden
      onclick={() => w().pfOpenLiveBattleModal?.()}
    >
      <svg class="ui-ic ui-ic-red" aria-hidden="true"><use href="#ic-swords" /></svg>
      Current Battle
    </button>
    {#each $liveOpponents as opponent (opponent.slot)}
      <button
        type="button"
        class="ls-live-btn ls-opponent"
        aria-keyshortcuts={String(opponent.slot)}
        title={`Open ${opponent.name}${opponent.level ? ' Lv ' + opponent.level : ''} (${opponent.slot})`}
        onclick={opponent.open}
      >
        {#if opponent.sprite}<img src={opponent.sprite} alt="" width="24" height="24" />{/if}
        <span class:compact={$liveOpponents.length > 2 && !!opponent.sprite}>{opponent.name}</span>
      </button>
    {/each}
  </div>
  <button
    type="button"
    class="ls-live-btn"
    aria-keyshortcuts="P"
    aria-label="Profile"
    onclick={() => w().setGuideView?.('profile')}
  >
    <svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-user" /></svg>
    <span class="desktop">Profile</span>
  </button>
</div>

<style>
  .ls-opponent {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding-block: 1px;
  }
  .ls-opponent img { object-fit: contain; image-rendering: pixelated; }
  .mobile { display: none; }
  .battle-row { display: contents; }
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
    :global(html[data-theme="dark"]) #ls-live-bar {
      background: #101a2c;
      border-color: #27534c;
    }
    .desktop, .ls-live-tag, #ls-live-loc, #ls-season-pill { display: none; }
    .mobile { display: block; overflow: hidden; text-overflow: ellipsis; }
    #ls-live-bar button {
      min-width: 0;
      min-height: 36px;
      padding: 0 6px;
      font-size: 12px;
      border-radius: 8px;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    #ls-jump-loc-btn {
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
    #ls-jump-loc-btn::before {
      content: '';
      flex: none;
      width: 7px;
      height: 7px;
      border-radius: 50%;
      background: #22c55e;
      box-shadow: 0 0 0 3px rgb(34 197 94 / 15%);
    }
    #ls-jump-loc-btn svg { display: none; }
    #ls-synced-pill {
      order: -1;
      border: 0;
      background: transparent;
      padding: 0 3px;
      font-size: 11px;
    }
    #ls-af-btn { flex: none; }
    #ls-af-btn .follow-label { display: none; }
    #ls-af-btn::after { content: ' Follow off'; }
    #ls-af-btn.ls-af-on::after { content: ' Follow on'; }
    button[aria-keyshortcuts="P"] { width: 36px; flex: none; }
    .battle-row { display: flex; order: 1; flex: 1 0 100%; min-width: 0; gap: 4px; }
    .battle-row:not(:has(button:not([hidden]))) { display: none; }
    .battle-row button { flex: 1 1 0; }
    #ls-live-bar .ls-opponent { justify-content: center; padding: 0 2px; gap: 2px; }
    .ls-opponent span { overflow: hidden; text-overflow: ellipsis; }
    .ls-opponent img { width: 30px; height: 30px; flex: none; }
    .large #ls-battle-btn { flex: 0 1 112px; }
    .large .ls-opponent { flex: 1 0 34px; }
    .large .ls-opponent img { width: 34px; height: 34px; }
    .ls-opponent img { transform: scale(1.2); }
    #ls-synced-pill :global(.synced-label) { display: none; }
    :global(body.ls-bar-open .guide-toast) {
      top: auto;
      bottom: calc(18px + env(safe-area-inset-bottom));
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
    #ls-live-bar button { font-size: 11px; }
    #ls-live-bar #ls-battle-btn { padding-inline: 3px; }
    #ls-battle-btn :global(svg), #ls-af-btn svg { display: none; }
    .large .ls-opponent { flex-basis: 32px; }
    .large .ls-opponent img { width: 30px; height: 30px; }
  }
  @media (min-width: 761px) and (hover: hover) and (pointer: fine) {
    button[aria-keyshortcuts]::after {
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
