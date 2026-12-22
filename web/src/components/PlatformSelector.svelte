<script lang="ts">
  import * as RadioGroup from '$lib/components/ui/radio-group';
  import PlatformChoice from './PlatformChoice.svelte';
  import type { OutputPlatform } from '$lib/patcher-form';
  let {
    labelledBy,
    outputPlatform,
    setOutputPlatform,
    manifestLoaded,
    patching,
    hasNdsOption,
    hasCiaOption,
    volume,
  }: {
    labelledBy: string;
    outputPlatform: OutputPlatform;
    setOutputPlatform: (value: OutputPlatform) => void;
    manifestLoaded: boolean;
    patching: boolean;
    hasNdsOption: boolean;
    hasCiaOption: boolean;
    volume: 1 | 2;
  } = $props();
</script>

<RadioGroup.Root
  value={outputPlatform}
  onValueChange={(v) => {
    if (v === 'nds-rom' || v === '3ds-cia') {
      setOutputPlatform(v);
    }
  }}
  class="pform-choices grid grid-cols-2 gap-px bg-border border-y border-border"
  aria-labelledby={labelledBy}
  aria-busy={!manifestLoaded}
>
  <PlatformChoice
    value="nds-rom"
    {volume}
    selected={outputPlatform}
    disabled={!manifestLoaded || patching || !hasNdsOption}
  />
  <PlatformChoice
    value="3ds-cia"
    {volume}
    selected={outputPlatform}
    disabled={!manifestLoaded || patching || !hasCiaOption}
    comingSoon={manifestLoaded && !hasCiaOption}
  />
</RadioGroup.Root>
