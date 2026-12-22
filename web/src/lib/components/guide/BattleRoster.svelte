<script lang="ts">
  import type { ComponentProps } from 'svelte';
  import TeamMemberCard from './TeamMemberCard.svelte';
  let {
    members,
    summary = '',
    route = false,
  }: { members: readonly ComponentProps<typeof TeamMemberCard>[]; summary?: string; route?: boolean } = $props();
  function appendSummary(node: HTMLElement) {
    if (summary) {
      node.insertAdjacentHTML('beforeend', summary);
    }
  }
</script>

{#if members.length}
  <div
    class={route
      ? [
          'v2-tr-party-grid flex flex-col gap-px bg-[var(--border)]',
          { '@[680px]:grid @[680px]:grid-cols-2': members.length > 1 },
        ]
      : 'v2-ledger-grid'}
    {@attach appendSummary}
  >
    {#each members as member, index (index)}
      <TeamMemberCard
        {...member}
        {route}
        wide={route && members.length > 1 && members.length % 2 === 1 && index === members.length - 1}
      />
    {/each}
  </div>
{:else}
  <div class="v2-ledger-empty">Roster details unavailable.</div>
{/if}
