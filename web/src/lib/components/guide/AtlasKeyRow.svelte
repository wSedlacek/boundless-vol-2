<script lang="ts">
  import { ITEM_ICONS } from '$lib/assets';
  import { Button } from '$lib/components/ui/button';
  import UiIcon from '../layout/UiIcon.svelte';
  import TrackerCheckbox from './TrackerCheckbox.svelte';
  import type { AtlasKeyEntry } from '$lib/guide/atlas-key';
  let { entry, hovered = $bindable(null) }: { entry: AtlasKeyEntry; hovered?: string | null } = $props();
  const pickup = $derived(entry.tone === 'item' || entry.tone === 'hidden');
  const icon = $derived(entry.itemKey && ITEM_ICONS[entry.itemKey]);
  const action = $derived(
    entry.tone === 'trainer'
      ? `Mark ${entry.label} defeated`
      : pickup
        ? `Mark ${entry.tone === 'hidden' ? 'hidden ' : ''}${entry.label} collected`
        : `Mark ${entry.label} obtained`,
  );
  const jump = $derived(!entry.track && (entry.activate || entry.href));
  function highlight(active: boolean) {
    hovered = active ? entry.key : null;
    entry.highlight?.(active);
  }
</script>

<svelte:element
  this={entry.track ? 'div' : entry.href ? 'a' : entry.activate ? 'button' : 'div'}
  type={jump && entry.activate ? 'button' : undefined}
  href={entry.track ? undefined : entry.href}
  aria-label={entry.track ? entry.label : undefined}
  role={jump ? undefined : 'group'}
  class={[
    'ak-row',
    entry.track ? 'ak-jump v2-item-row' : 'atlas-place',
    { 'ak-jump': jump, 'is-hovered': hovered === entry.key },
  ]}
  onmouseenter={() => highlight(true)}
  onmouseleave={() => highlight(false)}
  onfocusin={() => highlight(true)}
  onfocusout={() => highlight(false)}
  onclick={entry.track ? undefined : entry.activate}
>
  {#if entry.track}
    <TrackerCheckbox track={entry.track} mapPin={entry.mapPin} label={action} />
    <Button
      type="button"
      variant="ghost"
      size="auto"
      class="col-span-2 min-w-0 gap-2 justify-between p-0 text-left whitespace-normal"
      data-item-link={entry.itemKey || undefined}
      disabled={pickup && !entry.itemKey}
      onclick={entry.activate}
      aria-haspopup="dialog"
    >
      <span class="v2-ir-name">
        <span class={pickup ? 'v2-ir-head inline-flex items-center gap-1.5' : 'ak-link'}>
          {#if icon}<img
              class="ak-ic size-5 shrink-0 object-contain ed-pixel-sprite"
              data-item={entry.itemKey}
              src={icon}
              alt=""
              width="20"
              height="20"
              loading="lazy"
              decoding="async"
            />{/if}
          <b>{entry.label}</b>
        </span>
        {#if entry.detail}<span class="ak-sub v2-ir-loc">{entry.detail}</span>{/if}
      </span>
      {@render code()}
    </Button>
  {:else}
    {@render code()}
    <span class="v2-ir-name">
      <span class="ak-link">
        <b>
          {#if entry.tone === 'building'}
            <svg class="ui-ic ui-ic-amber" aria-hidden="true"><use href="#ic-home" /></svg>
          {/if}
          {entry.label}
        </b>
      </span>
      {#if entry.detail}<span class="ak-sub v2-ir-loc">{entry.detail}</span>{/if}
    </span>
  {/if}
</svelte:element>

{#snippet code()}
  {#if entry.code}
    <span class="ak-code v2-mono v2-code-pill shrink-0">
      {#if entry.tone === 'warp'}
        <UiIcon icon="icon-[lucide--arrow-right]" class="size-3" />
      {:else}
        {entry.code}
      {/if}
    </span>
  {/if}
{/snippet}

<style>
  .ak-row.atlas-place {
    background: var(--background) !important;
    color: var(--foreground) !important;
    font-weight: 650;
    width: 100%;
    text-align: left;
    text-decoration: none;
  }
  .ak-row.is-hovered {
    background: color-mix(in oklch, var(--primary) 10%, var(--card)) !important;
    box-shadow: inset 2px 0 0 var(--primary) !important;
  }
</style>
