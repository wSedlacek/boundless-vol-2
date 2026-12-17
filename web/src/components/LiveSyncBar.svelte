<script lang="ts">
  import { Button } from '$lib/components/ui/button';

  const w = () => window as any;
</script>

<div id="ls-live-bar" class="ls-live-bar" hidden>
  <span class="ls-live-tag inline-flex items-center gap-1.5 text-emerald-800 font-black">
    <span class="tb-sync-dot is-live"></span> 3DS LiveSync
  </span>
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
    onclick={() => w().lsToggleAutoFollow?.()}
    title="Auto-scroll walkthrough to battles and zones"
  >
    <span aria-hidden="true" class="ui-ic ui-ic-gold icon-[lucide--compass]"></span>
    Auto-Follow: ON
  </Button>
  <Button
    variant="ghost"
    size="auto"
    type="button"
    class="ls-live-btn"
    id="ls-jump-loc-btn"
    onclick={() => w().pfJumpLiveZone?.()}
  >
    <span aria-hidden="true" class="ui-ic ui-ic-red icon-[lucide--map-pin]"></span>
    Zone
  </Button>
  <Button
    variant="ghost"
    size="auto"
    type="button"
    class="ls-live-btn ls-live-battle"
    id="ls-battle-btn"
    hidden
    onclick={() => w().pfOpenLiveBattleModal?.()}
  >
    <span aria-hidden="true" class="ui-ic ui-ic-red icon-[lucide--swords]"></span>
    Current Battle
  </Button>
  <Button variant="ghost" size="auto" type="button" class="ls-live-btn" onclick={() => w().setGuideView?.('profile')}>
    <span aria-hidden="true" class="ui-ic ui-ic-sky icon-[lucide--user]"></span>
    Profile
  </Button>
</div>
