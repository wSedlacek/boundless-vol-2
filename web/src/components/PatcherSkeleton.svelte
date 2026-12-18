<script lang="ts">
  import PatcherHeader from './PatcherHeader.svelte';
  import { Card } from '$lib/components/ui/card';
  import { Skeleton } from '$lib/components/ui/skeleton';
</script>

<div class="patch-wrap patch-skel" aria-busy="true" aria-label="Loading ROM &amp; 3DS CIA Patcher">
  <PatcherHeader />
  <div class="patch-pending loading-preview flex flex-col gap-3.5" aria-hidden="true">
    <div class="patch-stepper flex gap-3 rounded-xl border border-border bg-card px-3.5 py-4">
      {#each [1, 2, 3] as step (step)}
        <Skeleton class="h-6 flex-1 animate-none bg-foreground/6" />
      {/each}
    </div>
    <div class="patch-grid grid grid-cols-2 gap-3.5">
      {#each [1, 2] as panel (panel)}
        <Card size="sm" class="gap-4 p-4 shadow-none">
          <Skeleton class="h-5 w-2/5 animate-none bg-foreground/10" />
          <Skeleton class="h-3 w-4/5 animate-none bg-foreground/6" />
          <Skeleton class="h-32 animate-none bg-foreground/6" />
          <Skeleton class="h-24 animate-none bg-foreground/6" />
        </Card>
      {/each}
    </div>
  </div>
</div>
