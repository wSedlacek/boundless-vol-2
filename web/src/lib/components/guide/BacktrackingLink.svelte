<script lang="ts">
  import UiIcon from '../layout/UiIcon.svelte';
  let { activity, when, destination }: { activity: string; when: string; destination: string } = $props();
</script>

<div class="enc-defer-bar" data-return-link>
  <span><UiIcon icon="icon-[lucide--compass]" class="size-3.5" /> <b>{activity}</b> {when}</span>
  <a class="enc-defer-link" data-guide-jump={destination} href={'#' + destination}>Backtracking Sweep</a>
</div>
