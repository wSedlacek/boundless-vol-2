<script lang="ts">
  import { onMount } from 'svelte';
  import DirectoryLink from '$lib/components/layout/DirectoryLink.svelte';
  import { battleTrainer } from '$lib/guide/battle-records';
  import { TR_SPR_IMG } from '$lib/assets';
  import { coreReady, ensureCoreLoaded, getTrainers } from '$lib/data';
  import { appState } from '$lib/state.svelte';
  import { resolveDifficultyTid } from '$lib/trainer-dossier';
  import type { Difficulty } from '$lib/types';

  let {
    trainerId,
    title,
    label,
    mode,
  }: {
    trainerId: number;
    title: string;
    label?: string;
    mode?: Difficulty;
  } = $props();

  let ready = $state(coreReady);
  onMount(() => {
    if (!ready) {
      void ensureCoreLoaded()
        .then(() => {
          ready = true;
        })
        .catch(() => {});
    }
  });
  const difficulty = $derived(mode ?? appState.diff);
  const tid = $derived(ready ? resolveDifficultyTid(String(trainerId), difficulty, getTrainers()) : String(trainerId));
  const trainer = $derived(ready ? battleTrainer(tid) : undefined);
  const sprite = $derived(trainer ? TR_SPR_IMG[String(trainer.s)] : undefined);
</script>

<DirectoryLink data-trainer-link={tid} data-card-mode={difficulty} aria-haspopup="dialog" aria-label={label}>
  {#if mode}
    <span
      aria-hidden="true"
      class={[
        'size-4 shrink-0',
        mode === 'challenge' ? 'icon-[lucide--flame] text-warning' : 'icon-[lucide--shield] text-info',
      ]}
    ></span>
  {/if}
  <span class="inline-flex size-[42px] shrink-0">
    {#if sprite}<img
        src={sprite}
        alt=""
        width="42"
        height="42"
        loading={mode ? 'eager' : 'lazy'}
        class="size-full object-contain [image-rendering:pixelated]"
      />{/if}
  </span>
  <span class="flex flex-col min-w-0 gap-0.5 text-[13px]">
    {title}
    {#if !mode && trainer?.loc}<span class="text-[11px] leading-tight font-medium text-muted-foreground">
        {trainer.loc}
      </span>{/if}
  </span>
</DirectoryLink>
