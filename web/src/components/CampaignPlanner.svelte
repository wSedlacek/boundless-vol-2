<script lang="ts">
  import { untrack } from 'svelte';
  import { SvelteMap, SvelteSet } from 'svelte/reactivity';
  import type { PlannerSnapshot } from '$lib/campaign-planner';
  import { loadStoredList, saveStoredList } from '$lib/profile/stored-list';
  import { openingAdvice, remainingChance } from '$lib/campaign-planner';
  import { plannerGyms, plannerGymIndex, seasons } from '$lib/planner-gyms';
  import * as NativeSelect from '$lib/components/ui/native-select';
  import { Button } from '$lib/components/ui/button';
  import { Checkbox } from '$lib/components/ui/checkbox';
  import { Label } from '$lib/components/ui/label';
  import DividedGrid from '$lib/components/layout/DividedGrid.svelte';
  import DirectoryLink from '$lib/components/layout/DirectoryLink.svelte';
  import SpeciesList from '$lib/components/guide/SpeciesList.svelte';
  import Disclosure from '$lib/components/layout/Disclosure.svelte';

  let { snapshot }: { snapshot: PlannerSnapshot } = $props();
  const storageKey = $derived(snapshot.edition + '-used-areas-' + snapshot.profile);
  const used = new SvelteSet(untrack(() => loadStoredList(storageKey)));
  const gyms = $derived(plannerGyms(snapshot.edition, snapshot.starter));
  const rewards = $derived(gyms.filter((g) => g.boss && !snapshot.earned.has('boss:' + g.boss)));
  let selected = $state<string>();
  let gym = $derived(selected ?? String(plannerGymIndex(snapshot.edition, snapshot.capIndex)));
  let season = $state('spring');
  const data = $derived(gyms[Number(gym)]);
  const rolls = $derived(data?.seasons[seasons.indexOf(season)] ?? {});
  const answers = $derived(data?.answers.filter((a) => a.seasons.includes(season)) ?? []);
  const groups = $derived.by(() => {
    const options = new SvelteMap<string, typeof answers>();
    for (const entry of answers) {
      const list = options.get(entry.recruit) ?? [];
      list.push(entry);
      options.set(entry.recruit, list);
    }
    return [...options];
  });
  const areas = $derived([...new Set([...Object.keys(rolls), ...answers.map((a) => a.area)])]);
  const areaKey = (area: string) => (data?.actOne ? 'bw1:' + area : area);
  const spent = $derived(new Set(areas.filter((area) => used.has(areaKey(area)))));
  const odds = $derived(remainingChance(rolls, spent));
  function toggle(area: string, checked: boolean) {
    const key = areaKey(area);
    if (checked) {
      used.add(key);
    } else {
      used.delete(key);
    }
    saveStoredList(storageKey, used);
  }
</script>

{#snippet prizeList(inherited: boolean)}
  {#each snapshot.rewards.filter((row) => !row.location === inherited) as row (row.id)}
    {@const trainer = snapshot.trainers[row.id]}
    <p class="my-2">
      <b>{row.prize}</b> · {#if trainer}<Button
          variant="link"
          size="auto"
          class="text-milestone-fg whitespace-normal"
          data-trainer-link={row.id}
        >
          {row.name}
        </Button>{:else}{row.name}{/if} · {row.location || trainer?.loc || 'Trainer #' + row.id}
    </p>
  {/each}
{/snippet}

<section class="pf-wb-band pf-planner-band border-b border-border px-4 py-2 text-sm" data-planner>
  <Disclosure title="Plan encounters & trainer rewards">
    {#if snapshot.party.length}
      <h4 class="mt-3 font-bold">Party moves through the current cap · staying in this form</h4>
      {#each snapshot.party as line, i (i)}<p>{line}</p>{/each}
    {/if}
    <div class="flex flex-wrap gap-3 my-3">
      <Label class="flex-col items-start gap-1 min-w-0">
        Gym
        <NativeSelect.Root
          aria-label="Gym"
          value={gym}
          onchange={(e) => (selected = e.currentTarget.value)}
          class="max-w-full"
        >
          {#each gyms as entry, i (entry.name)}<NativeSelect.Option value={String(i)}>
              {entry.name}
            </NativeSelect.Option>{/each}
        </NativeSelect.Root>
      </Label>
      <Label class="flex-col items-start gap-1">
        Season
        <NativeSelect.Root aria-label="Season" bind:value={season}>
          {#each seasons as name (name)}<NativeSelect.Option value={name}>{name}</NativeSelect.Option>{/each}
        </NativeSelect.Root>
      </Label>
    </div>
    {#if data?.anchor}<DirectoryLink class="mb-2 rounded-md border border-border" data-guide-jump={data.anchor}>
        {data.name}
      </DirectoryLink>{/if}
    {#if Number(gym) === (snapshot.edition === 'unwritten' ? 8 : 0)}<p class="my-2">
        {openingAdvice(snapshot.team, spent).join(' ')}
      </p>{/if}
    <div data-options>
      <DividedGrid class="sm:grid-cols-2">
        {#each groups as [name, sources] (name)}
          {@const target = sources[0]?.species ?? name}
          <div class="bg-card p-3 flex flex-col gap-1.5 min-w-0">
            <SpeciesList items={[name === target ? name : name + ' -> ' + target]} />
            {#each sources as a, i (i)}
              <div class="text-xs leading-relaxed">
                <b>{a.area}</b> · {a.method}
                <div class="text-muted-foreground">
                  {data?.actOne ? 'Found up to' : 'Prepared at'} Lv {a.level}{a.ability ? ' · ' + a.ability : ''}
                </div>
              </div>
            {/each}
          </div>
        {/each}
      </DividedGrid>
      <h4 class="font-bold mt-3">Used areas</h4>
      {#each areas as area (areaKey(area))}
        <Label class="flex gap-2 py-1 text-sm font-normal">
          <Checkbox checked={spent.has(area)} onCheckedChange={(checked) => toggle(area, checked)} />
          {area} · {rolls[area] ? Number((100 * (rolls[area] ?? 0)).toFixed(2)) + '%' : 'outside grass sample'}
        </Label>
      {/each}
    </div>
    <div aria-live="polite" class="font-bold my-2">
      {(100 * odds).toFixed(2)}% chance of at least one listed counter from unused grass areas
    </div>
    <p class="pf-muted">
      Check the areas you’ve used. The odds assume one encounter in ordinary grass per remaining area, including
      optional routes. Gifts and other encounter methods are excluded.
    </p>
    <Disclosure
      class="mt-3"
      title={`Trainer rewards · ${snapshot.rewards.length + rewards.length} battles without a recorded win`}
    >
      <p class="pf-muted">
        Uses save and tracker wins across the campaign. Story branches and later locations may be unavailable.
      </p>
      {#each rewards as g (g.boss)}
        <p class="my-2">
          <b>{g.reward}</b> · <Button
            variant="link"
            size="auto"
            class="text-milestone-fg whitespace-normal"
            data-guide-jump={g.anchor}
          >
            {g.name}
          </Button>
        </p>
      {/each}
      {@render prizeList(false)}
      <Disclosure title="Inherited trainer rewards">
        <p class="pf-muted">
          Includes alternate rosters and rematches. A prize in trainer data does not establish story access.
        </p>
        {@render prizeList(true)}
      </Disclosure>
    </Disclosure>
  </Disclosure>
</section>
