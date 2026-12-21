<script lang="ts">
  import type { Snippet } from 'svelte';
  import { atlasNumber } from './atlas-frame';
  let {
    title,
    subtitle,
    region,
    folio,
    children,
    before = [],
    after = [],
  }: {
    title: string;
    subtitle?: string | undefined;
    region: string;
    folio: string;
    children?: Snippet;
    before?: Element[];
    after?: Element[];
  } = $props();
  function addCompiledLinks(node: HTMLElement) {
    node.prepend(...before);
    node.append(...after);
  }
</script>

<div class="rs-hdr-left v2-rf-id" data-location-heading {@attach addCompiledLinks}>
  <h4 class="rs-title v2-rf-title" title={subtitle || undefined}>{title}</h4>
  <span class="v2-rf-num v2-mono">{atlasNumber(region, folio)}</span>
  {@render children?.()}
</div>
