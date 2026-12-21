<script lang="ts">
  import * as Card from '$lib/components/ui/card';
  import { story } from '$lib/campaign-story';
  import { MON_IMG } from '$lib/assets';
</script>

<Card.Root class="flex-row items-center gap-3 rounded-lg border px-4 py-3 sm:gap-5">
  <div aria-hidden="true" class="flex shrink-0 items-center">
    <img class="size-14 object-contain [image-rendering:pixelated]" src={MON_IMG['271_f0']} alt="" />
    <img class="size-8 object-contain [image-rendering:pixelated]" src="/items/waterstone.webp" alt="" />
    <img class="hidden size-14 object-contain [image-rendering:pixelated] sm:block" src={MON_IMG['120_f0']} alt="" />
  </div>
  <div class="text-[13px] leading-normal text-muted-foreground">
    <strong class="font-display text-base text-foreground">{story('stone')}</strong>
    <p class="m-0">{story('stoneBody')}</p>
  </div>
</Card.Root>
