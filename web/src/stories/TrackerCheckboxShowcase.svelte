<script lang="ts">
  import TrackerCheckbox from '$lib/components/guide/TrackerCheckbox.svelte';

  let open = $state(false);
  let done = $state(true);
</script>

<div data-no-translate class="grid justify-items-start gap-4 text-foreground">
  <h1 class="m-0 text-xl font-black">Tracker checkbox</h1>
  <label class="flex items-center gap-2 text-sm">
    <TrackerCheckbox bind:checked={open} label="Scout Floccesy Ranch" /> Scout Floccesy Ranch
  </label>
  <label class="flex items-center gap-2 text-sm">
    <TrackerCheckbox bind:checked={done} label="Defeat Cheren" /> Defeat Cheren
  </label>
  <label class="flex items-center gap-2 text-sm">
    <TrackerCheckbox track="preview:native" label="Collect TM83" /> Collect TM83 (saved to progress)
  </label>
</div>
