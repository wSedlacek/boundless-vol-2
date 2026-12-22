<script lang="ts">
  import { Checkbox } from '$lib/components/ui/checkbox';
  import { Label } from '$lib/components/ui/label';
  import type { Snippet } from 'svelte';
  let {
    id,
    checked = $bindable(),
    onChange,
    children,
  }: { id: string; checked: boolean; onChange?: (checked: boolean) => void; children: Snippet } = $props();
</script>

<Label class="pf-chip-toggle calc-toggle-row">
  <Checkbox
    {id}
    {checked}
    onCheckedChange={(next) => {
      checked = next;
      onChange?.(next);
    }}
  />
  {@render children()}
</Label>
