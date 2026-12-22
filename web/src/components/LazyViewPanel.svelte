<script lang="ts" generics="C extends Component<any>">
  import type { Component, Snippet } from 'svelte';
  import type { LazyView } from '$lib/lazy-view.svelte';
  import DirectorySkeleton from './DirectorySkeleton.svelte';
  import ViewLoadError from './ViewLoadError.svelte';

  let {
    id,
    view,
    active,
    label,
    cards = false,
    keepAlive = true,
    children,
    frame,
    loading,
  }: {
    id: string;
    view: LazyView<C>;
    active: boolean;
    label: string;
    cards?: boolean;
    keepAlive?: boolean;
    children: Snippet<[C]>;
    /** Wraps the skeleton and the load error. */
    frame?: Snippet<[Snippet]>;
    loading?: Snippet;
  } = $props();
</script>

{#snippet status()}
  {#if view.error}
    <ViewLoadError stale={view.error.stale} onRetry={view.load} />
  {:else}
    <DirectorySkeleton {label} {cards} />
  {/if}
{/snippet}

<div {id} hidden={!active}>
  {#if view.component && (active || keepAlive)}
    {@render children(view.component)}
  {:else if active}
    {#if loading && !view.error}
      {@render loading()}
    {:else if frame}
      {@render frame(status)}
    {:else}
      <div class="mx-auto mt-5 w-full max-w-[1120px] px-5">{@render status()}</div>
    {/if}
  {/if}
</div>
