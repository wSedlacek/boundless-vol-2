<script lang="ts">
  import { Button } from '$lib/components/ui/button';
  import { CAT_LBL, ITEM_ICONS, MON_IMG, TR_SPR_IMG, TYPES } from '$lib/assets';
  import { getTrainers } from '$lib/data';
  import { useMethodologyAssets } from '$lib/methodology-assets';

  let {
    kind,
    name,
    size = 28,
    link = true,
  }: {
    kind: 'pokemon' | 'type' | 'move' | 'ability' | 'item' | 'trainer';
    name: string;
    size?: number;
    link?: boolean;
  } = $props();
  const assets = useMethodologyAssets();
  const mon = $derived(kind === 'pokemon' ? assets()?.pokemon.get(name) : undefined);
  const move = $derived(kind === 'move' ? assets()?.moves.get(name) : undefined);
  const key = $derived(name.toLowerCase().replaceAll(/[^a-z0-9]/g, ''));
  const item = $derived(kind === 'item' && assets()?.items.has(key) ? key : undefined);
  const ability = $derived(kind === 'ability' && assets()?.abilities.has(key) ? key : undefined);
  const image = $derived.by(() => {
    if (!assets()?.sprites) {
      return '';
    }
    if (mon) {
      return MON_IMG[mon.s];
    }
    if (item) {
      return ITEM_ICONS[item];
    }
    if (kind === 'trainer') {
      return TR_SPR_IMG[String(getTrainers()[name]?.s)];
    }
    return '';
  });
</script>

{#snippet label()}
  {#if kind === 'pokemon' || kind === 'trainer' || kind === 'item'}
    <span class="inline-flex shrink-0" style:width={size + 'px'} style:height={size + 'px'}>
      {#if image}<img
          src={image}
          alt=""
          width={size}
          height={size}
          class="size-full object-contain [image-rendering:pixelated]"
        />{/if}
    </span>
  {:else if kind === 'type'}
    <i class="t-img t-bg-{name.toLowerCase()}" aria-hidden="true"></i>
  {:else if kind === 'move'}
    <span class="inline-flex shrink-0 items-center gap-1">
      {#if move}
        <i
          class="t-img-sm t-bg-{TYPES[move.type]?.toLowerCase()}"
          role="img"
          title={TYPES[move.type]}
          aria-label={TYPES[move.type]}
        ></i>
        <i
          class="cat-img-sm cat-bg-{move.category}"
          role="img"
          title={CAT_LBL[move.category]}
          aria-label={CAT_LBL[move.category]}
        ></i>
      {/if}
    </span>
  {:else}
    <svg class="ui-ic size-4 shrink-0 text-emerald-600 dark:text-emerald-400" aria-hidden="true">
      <use href="#ic-dna" />
    </svg>
  {/if}
  {#if kind !== 'trainer'}{name}{/if}
{/snippet}

{#if link && (mon || move || item || ability)}
  <Button
    variant="ghost"
    size="auto"
    type="button"
    class="inline-flex h-auto max-w-full cursor-pointer items-center gap-1.5 rounded border-0 bg-transparent! p-0 text-left align-middle [font-size:inherit]! [font-weight:inherit]! font-inherit tracking-inherit text-inherit hover:underline focus-visible:outline-2"
    data-dex={mon?.i}
    data-move-link={move?.id}
    data-item-link={item}
    data-ab-link={ability}
  >
    {@render label()}
  </Button>
{:else}
  <span class="inline-flex max-w-full items-center gap-1.5 align-middle">{@render label()}</span>
{/if}
