<script lang="ts">
  import type { PlannerSnapshot } from '$lib/campaign-planner';
  import * as Table from '$lib/components/ui/table';
  import Disclosure from '../layout/Disclosure.svelte';
  import UiIcon from '../layout/UiIcon.svelte';
  let { snapshot }: { snapshot: PlannerSnapshot } = $props();
  const difficulty = $derived(snapshot.difficulty);
  const enabled = $derived(difficulty !== 'easy');
</script>

<section class="pf-wb-band border-b border-border">
  <div class="pf-wb-hdr">
    <h3><UiIcon icon="icon-[lucide--shield]" tone="ui-ic-sky" /> Level Caps</h3>
    <span class={['pf-pill', { 'is-ok': enabled }]}>
      {enabled
        ? `${difficulty === 'challenge' ? 'Challenge' : 'Normal'} · Current Lv ${snapshot.currentCap}`
        : 'Easy · Caps OFF'}
    </span>
  </div>
  <div class="pf-wb-body">
    <Disclosure
      class="text-xs text-muted-foreground"
      expanded={enabled}
      title="Normal and Challenge share the same level cap. Easy Mode has no caps. After Red, you can train to Lv 100."
    >
      <Table.Root class="pf-cap-tbl" regionLabel="Level Caps">
        <Table.Header>
          <Table.Row>
            <Table.Head>Next Battle</Table.Head><Table.Head class="num">Cap</Table.Head><Table.Head class="num">
              Norm Ace
            </Table.Head><Table.Head class="num">Chal Ace</Table.Head>
          </Table.Row>
        </Table.Header>
        <Table.Body>
          {#each snapshot.caps as row, index (row.id)}
            {#if row.region !== snapshot.caps[index - 1]?.region}
              <Table.Row class="is-reg"><Table.Cell colspan={4}>{row.region}</Table.Cell></Table.Row>
            {/if}
            <Table.Row class={enabled && snapshot.capIndex === index ? 'is-now' : ''}>
              <Table.Cell>{row.label}</Table.Cell>
              <Table.Cell class={enabled ? 'num is-col' : 'num'}>{row.normal}</Table.Cell>
              <Table.Cell class={difficulty === 'normal' ? 'num is-col' : 'num'}>{row.normalAce}</Table.Cell>
              <Table.Cell class={difficulty === 'challenge' ? 'num is-col' : 'num'}>{row.challengeAce}</Table.Cell>
            </Table.Row>
          {/each}
        </Table.Body>
      </Table.Root>
    </Disclosure>
  </div>
</section>
