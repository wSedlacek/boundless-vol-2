<script lang="ts">
  import { battleMetadata } from './battle-details';
  let { ability, nature, item, abilityKey, itemKey }: Parameters<typeof battleMetadata>[0] = $props();
</script>

<div
  class="v2-mc-meta"
  {@attach (node) => {
    node.innerHTML = battleMetadata({ ability, nature, item, abilityKey, itemKey });
  }}
></div>
