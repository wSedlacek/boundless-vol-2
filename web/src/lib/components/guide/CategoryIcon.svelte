<script lang="ts">
  import { CAT_LBL, categoryIconClass } from './battle-icons';
  let { category, small = false }: { category: number; small?: boolean } = $props();
  const label = $derived(CAT_LBL[category] ?? 'Status');
</script>

<i class={categoryIconClass(category, small)} role="img" aria-label={label} title={label}></i>
