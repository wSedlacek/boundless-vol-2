<script lang="ts">
  const w = () => window as any;
</script>

<div id="ls-live-bar" class="ls-live-bar" hidden>
  <span class="ls-live-tag"><span class="tb-sync-dot is-live"></span> 3DS LiveSync</span>
  <span id="ls-live-loc">Connected</span>
  <span id="ls-season-pill" class="ls-season-pill" hidden></span>
  <span id="ls-synced-pill" class="ls-live-sync-cnt" hidden>✓ 0 synced</span>
  <button
    type="button"
    class="ls-live-btn ls-af-on"
    id="ls-af-btn"
    onclick={() => w().lsToggleAutoFollow?.()}
    title="Auto-scroll walkthrough to battles and zones"
  >
    <svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-compass" /></svg>
    Auto-Follow: ON
  </button>
  <button
    type="button"
    class="ls-live-btn"
    id="ls-jump-loc-btn"
    onclick={() => w().pfJumpLiveZone?.()}
  >
    <svg class="ui-ic ui-ic-red" aria-hidden="true"><use href="#ic-pin" /></svg>
    Zone
  </button>
  <button
    type="button"
    class="ls-live-btn ls-live-battle"
    id="ls-battle-btn"
    hidden
    onclick={() => w().pfOpenLiveBattleModal?.()}
  >
    <svg class="ui-ic ui-ic-red" aria-hidden="true"><use href="#ic-swords" /></svg>
    Current Battle
  </button>
  <button
    type="button"
    class="ls-live-btn"
    onclick={() => w().setGuideView?.('profile')}
  >
    <svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-user" /></svg>
    Profile
  </button>
</div>
