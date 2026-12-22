<script lang="ts">
  import TeamMemberCard from '$lib/components/guide/TeamMemberCard.svelte';
  import TypeIcon from '$lib/components/guide/TypeIcon.svelte';
  import DialogShell from '$lib/components/layout/DialogShell.svelte';
  import { Button } from '$lib/components/ui/button';
  import { TYPES } from '$lib/assets';
  import { DEX_BY_PERSONAL_INDEX } from '$lib/data';

  let shell = $state<HTMLDialogElement>();
  const close = () => shell?.close();
</script>

<div data-no-translate class="grid justify-items-start gap-6 text-foreground">
  <section class="grid gap-2">
    <h1 class="m-0 text-xl font-black">Type icon</h1>
    <div class="flex flex-wrap gap-2">
      {#each TYPES as type (type)}<TypeIcon name={type} />{/each}
    </div>
    <div class="flex items-center gap-2">
      <TypeIcon name="Fire" size="small" />
      <TypeIcon name="Water" size="thumbnail" category={2} />
      <TypeIcon name="Grass" decorative />
    </div>
  </section>

  <section class="grid w-full max-w-lg gap-2">
    <h1 class="m-0 text-xl font-black">Team member card</h1>
    <TeamMemberCard
      species={DEX_BY_PERSONAL_INDEX[6]}
      build={{ level: 50, moves: [53, 19], ability: 'Blaze', stats: [78, 84, 78, 109, 85, 100], up: 3, down: 1 }}
      ace
    />
    <TeamMemberCard fallback={494} build={{ level: 5, moves: [], nature: null }} lead />
  </section>

  <section class="grid gap-2">
    <h1 class="m-0 text-xl font-black">Dialog shell</h1>
    <Button variant="outline" onclick={() => shell?.showModal()}>Open dialog</Button>
    <DialogShell
      id="story-dialog"
      class="m-auto rounded-md border border-border bg-card p-0 text-foreground"
      titleId="story-dialog-title"
      panelClass="grid gap-3 p-4"
      behavior={(node) => {
        shell = node;
      }}
      onDismiss={close}
    >
      <h2 id="story-dialog-title" class="m-0 text-base font-bold">Escape or click outside to close</h2>
      <Button size="sm" onclick={close}>Close</Button>
    </DialogShell>
  </section>
</div>
