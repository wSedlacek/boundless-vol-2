<script lang="ts">
  import { DEX, ITEMS_DB, MOVES, ensureCoreLoaded, ensureDexLoaded } from '$lib/data';
  import type { Member, Proposal, Route } from '$lib/route-proposal';
  import { draft, key, preview, readProposal } from '$lib/route-proposal';
  import type { DexEntry } from '$lib/types';
  let routes = $state.raw<Route[]>([]);
  let proposal = $state<Proposal>();
  let slot = $state(0);
  let targetId = $state(495);
  let paste = $state('');
  let status = $state('');
  let loading = $state(false);
  let format = $state('');
  const route = $derived(routes.find((t) => t.id === proposal?.id));
  const mon = $derived(proposal?.pokemon[slot]);
  const findEntry = (m: Member) => DEX.find((p) => p.f === (m.form ?? 0) && (p.rx ?? p.n) === m.species);
  const entry = $derived(mon && findEntry(mon));
  const target = $derived(proposal && DEX.find((p) => p.i === targetId));
  const damage = $derived(
    mon && entry && target && mon.level >= 1 && mon.level <= 100 ? preview(mon, entry, target, MOVES) : null,
  );
  const json = $derived(JSON.stringify(proposal, null, 2));
  const problem = $derived.by(() => {
    if (!proposal || !route) return '';
    if (format !== route.battle_format) return 'Preview only. Export requires the existing map format.';
    try {
      readProposal(json, routes);
    } catch (error) {
      return String(error);
    }
    for (const member of proposal.pokemon) {
      const p = findEntry(member);
      if (!p || !p.ab.some((a) => key(a) === key(member.ability)))
        return 'Check the species and ability for ' + member.species + '.';
      if (member.item && !ITEMS_DB[key(member.item)]) return 'Unknown item on ' + member.species + '.';
      if (member.moves.some((n) => !Object.values(MOVES).some((row) => key(row[0]) === key(n))))
        return 'Unknown move on ' + member.species + '.';
    }
    return '';
  });
  function select(t: Route, alternate = false) {
    proposal = draft(t, alternate);
    slot = 0;
    format = t.battle_format;
    status = '';
  }
  async function load() {
    loading = true;
    try {
      const [data] = await Promise.all([
        import('../../../data/redux/trainers_routes.json'),
        ensureCoreLoaded(),
        ensureDexLoaded(),
      ]);
      routes = data.default.trainers.filter((t) => t.role !== 'unused_placeholder');
      const first = routes.find((t) => t.id === 181) ?? routes[0];
      if (first) select(first);
    } catch {
      status = 'Could not load trainer data. Try again.';
    }
    loading = false;
  }
  function changeSpecies(m: Member, p: DexEntry) {
    m.species = p.rx ?? p.n;
    if (p.f) m.form = p.f;
    else delete m.form;
    m.ability = p.ab[0] ?? '';
  }
  function restore(raw: string) {
    try {
      const next = readProposal(raw, routes);
      const original = routes.find((t) => t.id === next.id);
      if (original) {
        select(original);
        proposal = next;
        status = 'Proposal loaded.';
      }
    } catch (error) {
      status = String(error);
    }
  }
  function save() {
    try {
      localStorage.setItem('redux.trainer.draft', json);
      status = 'Draft saved on this device.';
    } catch {
      status = 'Storage unavailable. Download the JSON to keep your work.';
    }
  }
  function reopen() {
    try {
      const saved = localStorage.getItem('redux.trainer.draft');
      if (saved) restore(saved);
      else status = 'No saved draft.';
    } catch {
      status = 'Storage unavailable.';
    }
  }
  async function share() {
    if (!route || !proposal) return;
    const text = [
      route.name + ' · ' + format + ' · ' + (proposal.mode ?? 'Standard'),
      ...proposal.pokemon.map(
        (m) =>
          m.species +
          ' Lv ' +
          m.level +
          ' · ' +
          m.ability +
          (m.item ? ' @ ' + m.item : '') +
          '\n' +
          m.moves.join(' / '),
      ),
    ].join('\n');
    try {
      await navigator.clipboard.writeText(text);
      status = 'Team copied.';
    } catch {
      paste = text;
      status = 'Copy the team from the text box below.';
    }
  }
</script>

<details
  class="mt-4 mb-4 rounded-xl border border-border bg-card p-4"
  ontoggle={(e) => {
    if (e.currentTarget.open && !routes.length && !loading) void load();
  }}
>
  <summary class="cursor-pointer font-bold">Trainer workbench</summary>
  <p class="my-2 text-sm">Draft a route battle, test its damage and share the team. Changes stay on this device.</p>
  {#if loading}<p>Loading teams…</p>{:else if proposal && route && mon}
    <div class="flex flex-wrap items-center gap-2">
      <label>
        Trainer<select
          value={route.id}
          onchange={(e) => {
            const t = routes.find((r) => r.id === Number(e.currentTarget.value));
            if (t) select(t);
          }}
        >
          {#each routes as t (t.id)}<option value={t.id}>
              {t.name} · #{t.id}{t.challenge ? ' · ' + t.challenge.tier : t.lesson ? ' · specialist' : ''}
            </option>{/each}
        </select>
      </label>
      <label>
        Format<select bind:value={format}>
          {#each ['Single', 'Double', 'Triple', 'Rotation'] as name (name)}<option>{name}</option>{/each}
        </select>
      </label>
      {#if route.challenge}<button onclick={() => route && select(route, !proposal?.mode)}>
          Load {proposal.mode ? 'standard' : 'Challenge'} team
        </button>{/if}
    </div>
    {#if route.challenge}
      <p class="my-2 text-sm">
        <strong>Challenge · {route.challenge.tier}</strong> · {route.challenge.window} · Prize · {route.victory_item}
      </p>
    {:else if route.lesson}
      <p class="my-2 text-sm">Specialist · {route.lesson.lesson} · {route.lesson.mechanic}</p>
    {/if}
    {#if proposal.mode && route.challenge}<p class="my-3 text-sm">
        {route.challenge.plan}
        {route.challenge.responses.join(' ')}
      </p>{/if}
    <div class="my-3 flex flex-wrap gap-2">
      {#each proposal.pokemon as member, i (i)}<button aria-pressed={i === slot} onclick={() => (slot = i)}>
          {i + 1} · {member.species}
        </button>{/each}
      {#if !route.challenge}
        <button
          disabled={proposal.pokemon.length >= 5}
          onclick={() => {
            if (proposal && mon) {
              proposal.pokemon.push($state.snapshot(mon));
              slot = proposal.pokemon.length - 1;
            }
          }}
        >
          Add slot
        </button>
        <button
          disabled={proposal.pokemon.length === 1}
          onclick={() => {
            proposal?.pokemon.splice(slot, 1);
            slot = 0;
          }}
        >
          Remove
        </button>
      {/if}
    </div>
    <div class="grid gap-3 sm:grid-cols-2">
      <label>
        Species<select
          disabled={!!route.challenge}
          value={entry?.i}
          onchange={(e) => {
            const p = DEX.find((v) => v.i === Number(e.currentTarget.value));
            if (mon && p) changeSpecies(mon, p);
          }}
        >
          {#each DEX.filter((p) => !p.m) as p (p.i)}<option value={p.i}>{p.n}</option>{/each}
        </select>
      </label>
      <label>
        Base level<input disabled={!!route.challenge} type="number" min="1" max="100" bind:value={mon.level} />
      </label>
      <label>
        Ability<select disabled={!!route.challenge} bind:value={mon.ability}>
          {#each [...new Set([mon.ability, ...(entry?.ab ?? [])])] as a (a)}<option>{a}</option>{/each}
        </select>
      </label>
      <label>
        Held item<input
          list="route-items"
          value={mon.item ?? ''}
          oninput={(e) => {
            if (mon) {
              if (e.currentTarget.value) mon.item = e.currentTarget.value;
              else delete mon.item;
            }
          }}
        />
      </label>
      {#each [0, 1, 2, 3] as i (i)}
        <label>
          Move {i + 1}<input
            list="route-moves"
            value={mon.moves[i] ?? ''}
            disabled={i > mon.moves.length}
            onchange={(e) => {
              if (mon) {
                const v = e.currentTarget.value.trim();
                if (v) mon.moves[i] = v;
                else mon.moves.splice(i, 1);
              }
            }}
          />
        </label>
      {/each}
    </div>
    <datalist id="route-moves">
      {#each Object.entries(MOVES) as [id, m] (id)}<option value={m[0]}></option>{/each}
    </datalist>
    <datalist id="route-items">
      {#each Object.entries(ITEMS_DB) as [id, item] (id)}<option value={item[0]}></option>{/each}
    </datalist>
    <div class="my-4 rounded-lg bg-muted p-3 text-sm">
      <label>
        Compare against<select bind:value={targetId}>
          {#each DEX as p (p.i)}<option value={p.i}>{p.n}</option>{/each}
        </select>
      </label>
      {#if damage && target}<p class="my-2">HP / Atk / Def / SpA / SpD / Spe · {damage.stats}</p>
        <strong>{damage.rolls.join(' · ') || 'No fixed-power attack selected'}</strong>
        <p>
          Equal levels, neutral natures, 15 IVs, no EVs. Target uses {target.ab[0]}. Actual training varies by
          difficulty.
        </p>
        {#if route.split != null && target.wildSplit != null}
          <p>
            {target.wildSplit <= route.split ? 'Listed by this split' : 'Wild encounters start later'} · split {target.wildSplit}.
            Check season, method and story access.
          </p>
        {/if}
        <p class="mt-2">
          {target.n} · {target.lc
            ?.slice(0, 3)
            .map((x) => x.split('||||')[0])
            .join(' · ') || 'No wild location listed'}
        </p>{/if}
    </div>
    {#if route.challenge}<p>
        Paired teams share species, levels and abilities. Edit their moves and held items here.
      </p>{/if}
    {#if problem}<p role="alert">{problem}</p>{/if}
    <div class="my-3 flex flex-wrap gap-2">
      <button disabled={!!problem} onclick={save}>Save draft</button><button onclick={reopen}>
        Restore draft
      </button><button onclick={share}>Copy team</button>
      {#if !problem}<a
          class="underline"
          href={'data:application/json;charset=utf-8,' + encodeURIComponent(json)}
          download={'route-' + route.id + '.json'}
        >
          Download JSON
        </a>{/if}
    </div>
    <label>Import proposal<textarea rows="3" bind:value={paste}></textarea></label>
    <button onclick={() => restore(paste)}>Load JSON</button>
    <p class="mt-2 text-xs">
      Run tools/validate_redux.py --check-route FILE to check learnsets and progression before submitting.
    </p>
  {/if}
  <p role="status">{status}</p>
</details>

<style>
  label {
    display: grid;
    gap: 0.25rem;
    min-width: 0;
    font-size: 0.875rem;
  }
  select,
  input,
  textarea,
  button {
    border: 1px solid var(--border);
    border-radius: 0.5rem;
    padding: 0.5rem;
    background: var(--background);
    color: inherit;
    min-width: 0;
    max-width: 100%;
  }
  button {
    cursor: pointer;
    font-weight: 600;
    font-size: 0.875rem;
  }
  button[aria-pressed='true'] {
    background: var(--primary);
    color: var(--primary-foreground);
  }
  :disabled {
    opacity: 0.65;
  }
</style>
