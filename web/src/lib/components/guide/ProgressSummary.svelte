<script lang="ts">
  let { metrics, percent, id }: { metrics: readonly [string, number, number][]; percent: number; id: string } =
    $props();
</script>

<div {id}>
  <div class="pf-trdex-kpi-strip grid grid-cols-3 gap-px bg-border border-b border-border">
    {#each metrics as [label, count, total] (label)}
      <div class="pf-trdex-kpi"><span>{label}</span><b>{count}<small>/{total}</small></b></div>
    {/each}
    <div class="pf-trdex-kpi"><span>Complete</span><b>{percent}%</b></div>
  </div>
  <div class="h-[3px] w-full bg-secondary overflow-hidden" aria-hidden="true">
    <div class="h-full bg-primary transition-[width] duration-200" style:width={percent + '%'}></div>
  </div>
</div>
