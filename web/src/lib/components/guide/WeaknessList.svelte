<script lang="ts">
  import { weaknessList } from './battle-details';
  let {
    weaknesses,
    typeNames,
  }: { typeNames?: readonly string[] | undefined; weaknesses: Parameters<typeof weaknessList>[0] } = $props();
</script>

<div
  class="v2-mc-weak"
  {@attach (node) => {
    node.innerHTML = weaknessList(weaknesses, typeNames);
  }}
></div>
