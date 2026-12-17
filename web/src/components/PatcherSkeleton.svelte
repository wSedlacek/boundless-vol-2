<script lang="ts">
  import { Card } from '$lib/components/ui/card';
  import { Skeleton } from '$lib/components/ui/skeleton';
</script>

<div class="pf-skel patch-skel" aria-busy="true" aria-label="Loading ROM &amp; 3DS CIA Patcher">
  <div class="pf-skel-hdr">
    <Skeleton class="pf-sk pf-sk-kicker w-[240px]!" />
    <Skeleton class="pf-sk pf-sk-title w-[300px]!" />
    <Skeleton class="pf-sk pf-sk-sub w-[min(520px,100%)]!" />
    <div class="patch-skel-chips">
      <Skeleton class="pf-sk patch-sk-chip" />
      <Skeleton class="pf-sk patch-sk-chip" />
      <Skeleton class="pf-sk patch-sk-chip" />
    </div>
  </div>
  <div class="pf-skel-hero patch-skel-stepper">
    <Skeleton class="pf-sk pf-sk-row h-10!" />
    <Skeleton class="pf-sk pf-sk-row h-10!" />
    <Skeleton class="pf-sk pf-sk-row h-10!" />
  </div>
  <div class="pf-skel-grid">
    <Card
      size="sm"
      class="pf-skel-card rounded-[14px] py-4 px-4.5 bg-white [border:1px_solid_#e2e8f0] flex flex-col gap-3"
    >
      <Skeleton class="pf-sk pf-sk-ct" />
      <div class="patch-skel-pair grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-2.5">
        <Skeleton class="pf-sk patch-sk-opt" />
        <Skeleton class="pf-sk patch-sk-opt" />
      </div>
      <div class="patch-skel-pair grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-2.5">
        <Skeleton class="pf-sk patch-sk-opt" />
        <Skeleton class="pf-sk patch-sk-opt" />
      </div>
      <Skeleton class="pf-sk pf-sk-drop h-[110px]!" />
    </Card>
    <Card
      size="sm"
      class="pf-skel-card rounded-[14px] py-4 px-4.5 bg-white [border:1px_solid_#e2e8f0] flex flex-col gap-3"
    >
      <Skeleton class="pf-sk pf-sk-ct" />
      <div class="patch-skel-pair grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-2.5">
        <Skeleton class="pf-sk pf-sk-drop h-[148px]!" />
        <Skeleton class="pf-sk pf-sk-drop h-[148px]!" />
      </div>
      <Skeleton class="pf-sk pf-sk-btn h-12!" />
    </Card>
  </div>
</div>
