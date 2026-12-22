<script lang="ts">
  import type { Snippet } from 'svelte';
  import * as Collapsible from '$lib/components/ui/collapsible';
  import UiIcon from './UiIcon.svelte';
  let {
    title,
    expanded = false,
    children,
    class: className,
  }: { title: string; expanded?: boolean; children: Snippet; class?: string } = $props();
  let override = $state<boolean>();
  let open = $derived(override ?? expanded);
</script>

<Collapsible.Root {open} onOpenChange={(value) => (override = value)} class={className}>
  <Collapsible.Trigger class="group flex w-full items-center gap-2 py-2 text-left font-bold text-pretty">
    <UiIcon icon="icon-[lucide--chevron-right]" class="size-3.5 shrink-0 group-aria-expanded:rotate-90" />
    {title}
  </Collapsible.Trigger>
  <Collapsible.Content>{@render children()}</Collapsible.Content>
</Collapsible.Root>
