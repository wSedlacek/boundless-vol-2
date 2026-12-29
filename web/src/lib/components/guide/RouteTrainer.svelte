<script lang="ts">
  import { trainerAnchorId } from '$lib/unwritten-anchors';
  import RouteParty from './RouteParty.svelte';
  import ProgressPill from '$lib/components/guide/ProgressPill.svelte';
  import { appState } from '$lib/state.svelte';
  import { act1TrainerId } from '$lib/unwritten-walkthrough';
  import { unwrittenAdjustedLevel } from '$lib/level-caps-data';
  import type { UnwrittenWorldTrainer } from '$lib/unwritten-walkthrough';
  let {
    tr,
    code,
    anchorId,
    onhover,
  }: {
    tr: UnwrittenWorldTrainer;
    code: string;
    anchorId: string;
    onhover?: ((code: string | null) => void) | undefined;
  } = $props();
  const tid = $derived(act1TrainerId(tr.tid));
  const diff = $derived(appState.diff);
  const key = $derived(`v3tr:${tr.tid}`);
</script>

{#key diff}
  <div
    class="rt-card scroll-mt-28"
    id={trainerAnchorId(anchorId, tr.tid)}
    data-tid={tid}
    role="group"
    aria-label={`${tr.className} ${tr.name}`}
    onmouseenter={() => onhover?.(code)}
    onmouseleave={() => onhover?.(null)}
    data-q={[
      code,
      tr.className,
      tr.name,
      tr.isDouble ? 'double' : 'single',
      tr.isHealer ? 'healer' : '',
      ...tr.party.flatMap((mon) => [mon.species, mon.ability, mon.item, ...mon.moves]),
    ].join(' ')}
    data-fmt={tr.isDouble ? 'double' : 'single'}
  >
    <div class="rt-hdr clk-tr-hdr" data-trainer-link={tid}>
      <span class="rt-name"><span class="rt-pin-code">{code}</span>{tr.className} {tr.name}</span>
      <span class="rt-meta">
        <span class="fmt-pill">{tr.isDouble ? 'DOUBLE' : 'SINGLE'}</span>
        {#if tr.isHealer}<span class="fmt-pill">HEALER</span>{/if}
        <span class="rt-id">Lv {unwrittenAdjustedLevel(tr.maxLv, diff)}</span>
        <ProgressPill class="trk-pill-sm rt-hdr-cb" stopClick track={key} label="Mark trainer defeated" />
      </span>
    </div>
    <RouteParty {tid} trainer={tr} />
  </div>
{/key}
