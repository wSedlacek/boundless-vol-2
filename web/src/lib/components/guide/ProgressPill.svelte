<script lang="ts">
  import TrackerCheckbox from './TrackerCheckbox.svelte';
  import { upgradeTrackerActionPill } from './action-pill';

  let {
    track,
    label,
    verb,
    stopClick = false,
    class: className = '',
  }: {
    track: string;
    label: string;
    verb?: string;
    stopClick?: boolean;
    class?: string;
  } = $props();
</script>

<label
  class={['trk-pill-lbl', 'trk-cb-only', className]}
  title={label}
  {@attach (el) => {
    if (verb) {
      upgradeTrackerActionPill(el, verb);
    }
  }}
>
  <TrackerCheckbox {track} {label} stopPropagation={stopClick} />
</label>
