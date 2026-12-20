<script lang="ts">
  import PatcherHeader from './PatcherHeader.svelte';
  import { Skeleton } from '$lib/components/ui/skeleton';
</script>

<div class="patch-wrap patch-skel" aria-busy="true" aria-label="Loading ROM &amp; 3DS CIA Patcher">
  <PatcherHeader />
  <div class="patch-pending loading-preview flex flex-col gap-3.5" aria-hidden="true">
    <!-- 3-Step Hairline Pipeline Stepper Skeleton -->
    <div class="patch-stepper">
      <div class="patch-stepper-list grid grid-cols-3 divide-x divide-border">
        {#each [1, 2, 3] as step (step)}
          <div class="patch-step-cell">
            <Skeleton class="h-3.5 w-24 max-w-full animate-none bg-foreground/8" />
          </div>
        {/each}
      </div>
    </div>

    <!-- Unified 2-Column Workbench + Bottom Action Band Skeleton -->
    <div class="patch-workbench border border-border rounded-[8px] bg-card overflow-hidden">
      <div class="patch-grid grid grid-cols-1 lg:grid-cols-12 gap-px bg-border">
        <!-- Left Column Skeleton (01 · Configure Build) -->
        <div class="patch-card lg:col-span-5 bg-card flex flex-col min-w-0">
          <div class="patch-sec-hdr">
            <Skeleton class="h-3.5 w-32 animate-none bg-foreground/10" />
            <Skeleton class="h-5 w-22 animate-none bg-foreground/6" />
          </div>
          <div class="px-4 pt-3 pb-2">
            <Skeleton class="h-3 w-24 animate-none bg-foreground/6" />
          </div>
          <div class="grid grid-cols-2 gap-px bg-border border-y border-border">
            {#each [1, 2] as tile (tile)}
              <div class="bg-card p-3.5 min-h-[148px] flex flex-col gap-2.5">
                <div class="flex items-center justify-between gap-2">
                  <Skeleton class="h-4 w-16 animate-none bg-foreground/10" />
                  <Skeleton class="h-4 w-10 animate-none bg-foreground/8" />
                </div>
                <Skeleton class="h-3 w-11/12 animate-none bg-foreground/6" />
                <div class="mt-auto flex flex-col gap-1.5">
                  <Skeleton class="h-2.5 w-4/5 animate-none bg-foreground/6" />
                  <Skeleton class="h-2.5 w-5/6 animate-none bg-foreground/6" />
                  <Skeleton class="h-2.5 w-3/4 animate-none bg-foreground/6" />
                </div>
              </div>
            {/each}
          </div>
          <div class="patch-pipeline-note">
            <Skeleton class="h-5 w-11/12 animate-none bg-foreground/8" />
            <Skeleton class="h-3 w-4/5 animate-none bg-foreground/6" />
          </div>
          <div class="patch-card-foot mt-auto">
            <Skeleton class="h-3 w-5/6 animate-none bg-foreground/6" />
          </div>
        </div>

        <!-- Right Column Skeleton (02 · Supply Required Files) -->
        <div class="patch-card lg:col-span-7 bg-card flex flex-col min-w-0">
          <div class="patch-sec-hdr">
            <Skeleton class="h-3.5 w-40 animate-none bg-foreground/10" />
            <Skeleton class="h-5 w-24 animate-none bg-foreground/6" />
          </div>
          {#each [1, 2] as band (band)}
            <div class={['patch-intake-band', { 'border-t border-border': band === 2 }]}>
              <div class="flex items-center justify-between gap-2 min-h-5">
                <Skeleton class="h-3 w-44 animate-none bg-foreground/8" />
                <Skeleton class="h-4 w-12 animate-none bg-foreground/6" />
              </div>
              <div
                class="h-[66px] rounded-[6px] border border-dashed border-border bg-background/60 px-3.5 py-3 flex items-center gap-3"
              >
                <Skeleton class="size-8 rounded-[6px] shrink-0 animate-none bg-foreground/8" />
                <div class="flex-1 min-w-0 flex flex-col gap-1.5">
                  <Skeleton class="h-3.5 w-3/5 animate-none bg-foreground/10" />
                  <Skeleton class="h-3 w-4/5 animate-none bg-foreground/6" />
                </div>
                <Skeleton class="h-7 w-24 rounded-[6px] shrink-0 animate-none bg-foreground/8" />
              </div>
              <div class="min-h-[34px] flex items-center">
                <Skeleton class="h-3 w-3/5 animate-none bg-foreground/6" />
              </div>
            </div>
          {/each}
        </div>
      </div>

      <!-- Full-Width Bottom Action Band Skeleton (03 · Build & Save) -->
      <div class="patch-action-band">
        <div class="flex items-center justify-between gap-4 flex-wrap">
          <div class="flex-1 min-w-0 flex flex-col gap-1.5">
            <Skeleton class="h-4 w-64 max-w-full animate-none bg-foreground/10" />
            <Skeleton class="h-3 w-80 max-w-full animate-none bg-foreground/6" />
          </div>
          <Skeleton class="h-9 w-40 rounded-[6px] shrink-0 animate-none bg-foreground/10" />
        </div>
      </div>
    </div>
  </div>
</div>
