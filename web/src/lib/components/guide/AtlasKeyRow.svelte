<script lang="ts">
  import { ITEM_ICONS } from '$lib/assets';
  import { Button } from '$lib/components/ui/button';
  import TrackerCheckbox from './TrackerCheckbox.svelte';
  import type { Snippet } from 'svelte';
  import type { AtlasKeyEntry } from '$lib/guide/atlas-key';
  let {
    entry,
    hovered = $bindable(null),
    leading,
    children,
  }: { entry: AtlasKeyEntry; hovered?: string | null; leading?: Snippet; children?: Snippet } = $props();
  const pickup = $derived(entry.tone === 'item' || entry.tone === 'hidden');
  const icon = $derived(entry.itemKey && ITEM_ICONS[entry.itemKey]);
  const action = $derived(
    pickup
      ? `Mark ${entry.tone === 'hidden' ? 'hidden ' : ''}${entry.label} collected`
      : `Mark ${entry.label} defeated`,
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
    { 'atlas-exit': entry.tone === 'warp' },
    entry.track ? 'ak-jump v2-item-row' : entry.tone === 'building' ? 'atlas-building' : 'bt-item-row',
    { 'ak-jump v3-ak-jump': jump, 'v3-row-hi': hovered === entry.key },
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
          {#if entry.tag}<span class="v3-ak-lv shrink-0">{entry.tag}</span>{/if}
        </span>
        {#if entry.detail}<span class="ak-sub v2-ir-loc">{entry.detail}</span>{/if}
      </span>
      {@render code()}
    </Button>
  {:else}
    {@render leading?.()}
    {@render code()}
    {#if children}
      {@render children()}
    {:else if entry.tone === 'building'}
      <span class="v2-ir-name">
        <span class="ak-link">
          <b><svg class="ui-ic ui-ic-amber" aria-hidden="true"><use href="#ic-home" /></svg> {entry.label}</b>
        </span><span class="ak-sub v2-ir-loc">{entry.detail}</span>
      </span>
    {:else if entry.tone === 'note'}
      <span class="flex-1 min-w-0 text-xs">{entry.label}</span>
    {:else}
      <span class="ak-txt v3-ak-txt">
        <b>{entry.label}</b>{#if entry.detail}<span class="v3-ak-lv">{entry.detail}</span>{/if}
      </span>
    {/if}
  {/if}
</svelte:element>

{#snippet code()}
  {#if entry.code}<span
      class={[
        'ak-code',
        { 'v2-mono shrink-0': entry.track || entry.tone === 'building' },
        {
          'is-heal': entry.tone === 'heal',
          'is-tr-pill': !entry.track && entry.tone === 'trainer',
          'is-warp-pill': entry.tone === 'warp',
          'is-hidden-pill': entry.tone === 'hidden',
          'v2-code-pill':
            entry.track ||
            entry.tone === 'building' ||
            entry.tone === 'item' ||
            entry.tone === 'hidden' ||
            entry.tone === 'note',
        },
      ]}
    >
      {entry.code}
    </span>{/if}
{/snippet}

<style>
  .ak-row.atlas-building,
  .ak-row.atlas-exit {
    background: var(--background) !important;
    color: var(--foreground) !important;
    font-weight: 650;
    width: 100%;
    text-align: left;
  }
  .ak-row.atlas-exit:is(:hover, :focus-visible, .v3-row-hi) {
    background: var(--card) !important;
  }

  .v3-ak-jump {
    width: 100%;
    text-align: left;
    cursor: pointer;
    text-decoration: none;
    color: inherit;
  }
  .v3-row-hi {
    background: color-mix(in oklch, var(--primary) 10%, var(--card)) !important;
    box-shadow: inset 2px 0 0 var(--primary) !important;
  }

  .v3-ak-txt {
    display: flex;
    flex-wrap: wrap;
    gap: 0.25rem 0.5rem;
    align-items: center;
    flex: 1;
    min-width: 0;
    font-size: 12px;
    line-height: 1.4;
  }

  .v3-ak-lv {
    margin-left: auto;
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 10px;
    font-weight: 700;
    color: var(--muted-foreground);
    overflow-wrap: anywhere;
    text-align: right;
  }

  .ak-code.is-tr-pill {
    background: rgba(239, 68, 68, 0.12);
    color: #b91c1c;
    border: 1px solid rgba(239, 68, 68, 0.4);
  }

  :global(html[data-theme='dark']) .ak-code.is-tr-pill {
    color: #fda4af;
  }

  .ak-code.is-heal {
    background: rgba(16, 185, 129, 0.16);
    color: #047857;
    border: 1px solid rgba(16, 185, 129, 0.4);
  }

  :global(html[data-theme='dark']) .ak-code.is-heal {
    color: #6ee7b7;
  }

  .ak-code.is-warp-pill {
    background: rgba(16, 185, 129, 0.14);
    color: #047857;
    border: 1px solid rgba(52, 211, 153, 0.55);
  }

  :global(html[data-theme='dark']) .ak-code.is-warp-pill {
    background: rgba(6, 78, 59, 0.65);
    color: #a7f3d0;
    border-color: rgba(110, 231, 183, 0.55);
  }
  .ak-code.is-hidden-pill {
    background: rgba(56, 189, 248, 0.14);
    color: #0369a1;
    border: 1px solid rgba(56, 189, 248, 0.4);
  }

  :global(html[data-theme='dark']) .ak-code.is-hidden-pill {
    color: #7dd3fc;
  }
</style>
