<script lang="ts">
  import { STORAGE_KEYS, readStored, writeStored } from '../lib/storage';
  import { Input } from '$lib/components/ui/input';
  import { Label } from '$lib/components/ui/label';
  import * as NativeSelect from '$lib/components/ui/native-select';
  import SegmentedControl from '$lib/components/layout/SegmentedControl.svelte';
  import { Button } from '$lib/components/ui/button';
  import { CopyButton } from '$lib/components/ui-extras/copy-button/index.js';
  import { DEX, ITEMS_DB, MOVES, ensureCoreLoaded, ensureDexLoaded } from '$lib/data';
  import { t } from '$lib/i18n';
  import type { Member, Proposal, Route } from '$lib/route-proposal';
  import { draft, key, minimum, preview, readProposal, routeTactics } from '$lib/route-proposal';
  import type { DexEntry } from '$lib/types';
  let { autoOpen = false }: { autoOpen?: boolean } = $props();
  const ALLOWED_PROPOSAL_KEYS = new Set(['id', 'pokemon', 'mode']);
  const ALLOWED_MEMBER_KEYS = new Set(['species', 'ability', 'level', 'item', 'moves', 'form', 'shiny', 'ivs']);

  let routes = $state.raw<Route[]>([]);
  let nonMegaDex = $state.raw<DexEntry[]>([]);
  let dexBySpeciesForm = new Map<string, DexEntry>();
  let validMoveKeys = new Set<string>();
  let moveOptions = $state.raw<Array<[string, string]>>([]);
  let itemOptions = $state.raw<Array<[string, string]>>([]);
  let proposal = $state<Proposal>();
  let slot = $state(0);
  let targetId = $state(495);
  let paste = $state('');
  let status = $state('');
  let loading = $state(false);
  let format = $state('');
  const route = $derived(routes.find((r) => r.id === proposal?.id));
  const mon = $derived(proposal?.pokemon[slot]);
  const findEntry = (m: Member) => dexBySpeciesForm.get(`${m.form ?? 0}:${m.species}`);
  const entry = $derived(mon && findEntry(mon));
  const target = $derived(proposal && DEX.find((p) => p.i === targetId));
  const damage = $derived(
    mon && entry && target && mon.level >= 1 && mon.level <= 100 ? preview(mon, entry, target, MOVES) : null,
  );

  function sameLoadout(a: Member, b: Member) {
    if (key(a.item ?? '') !== key(b.item ?? '') || a.moves.length !== b.moves.length) {
      return false;
    }
    const aMoves = a.moves.map(key).sort();
    const bMoves = b.moves.map(key).sort();
    return aMoves.every((mv, idx) => mv === bMoves[idx]);
  }

  function validateProposal(p: Proposal, currentRoute: Route): string {
    if (format !== currentRoute.battle_format) {
      return 'Preview only. Export requires the existing map format.';
    }
    if (
      Object.keys(p).some((k) => !ALLOWED_PROPOSAL_KEYS.has(k)) ||
      ('mode' in p && (p.mode !== 'Challenge' || !currentRoute.challenge))
    ) {
      return t('proposal.trainer');
    }
    if (
      !Array.isArray(p.pokemon) ||
      p.pokemon.length < (minimum[currentRoute.battle_format] ?? 1) ||
      p.pokemon.length > 5
    ) {
      return t('proposal.size');
    }

    for (const [i, member] of p.pokemon.entries()) {
      if (
        !member ||
        Object.keys(member).some((k) => !ALLOWED_MEMBER_KEYS.has(k)) ||
        !Number.isInteger(member.level) ||
        member.level < 1 ||
        member.level > 100 ||
        !Array.isArray(member.moves) ||
        !member.moves.length ||
        member.moves.length > 4 ||
        new Set(member.moves.map((v) => (typeof v === 'string' ? key(v) : ''))).size !== member.moves.length ||
        ![member.species, member.ability, ...member.moves, ...('item' in member ? [member.item] : [])].every(
          (v) => typeof v === 'string' && v.trim(),
        ) ||
        ('shiny' in member && typeof member.shiny !== 'boolean') ||
        [member.form, member.ivs].some((n) => n !== undefined && (!Number.isInteger(n) || n < 0 || n > 255))
      ) {
        return 'Check the level, fields and distinct moves for slot ' + (i + 1) + '.';
      }

      const base = currentRoute.pokemon[i];
      if (
        currentRoute.challenge &&
        (!base ||
          currentRoute.pokemon.length !== p.pokemon.length ||
          member.species !== base.species ||
          (member.form ?? 0) !== (base.form ?? 0) ||
          member.ability !== base.ability ||
          member.level !== base.level ||
          member.shiny !== base.shiny ||
          member.ivs !== base.ivs)
      ) {
        return t('proposal.paired');
      }

      const entryMatch = findEntry(member);
      if (!entryMatch || !entryMatch.ab.some((a) => key(a) === key(member.ability))) {
        return 'Check the species and ability for ' + member.species + '.';
      }
      if (member.item && !ITEMS_DB[key(member.item)]) {
        return 'Unknown item on ' + member.species + '.';
      }
      if (member.moves.some((n) => !validMoveKeys.has(key(n)))) {
        return 'Unknown move on ' + member.species + '.';
      }
    }

    if (currentRoute.challenge) {
      const opposite = draft(currentRoute, p.mode !== 'Challenge');
      if (
        p.pokemon.every((m, i) => {
          const opp = opposite.pokemon[i];
          return opp !== undefined && sameLoadout(m, opp);
        })
      ) {
        return t('proposal.change');
      }
    }

    if (p.mode === 'Challenge') {
      const slots = routeTactics[p.id];
      if (slots?.length !== p.pokemon.length) {
        return t('proposal.missing');
      }
      for (const [i, rule] of slots.entries()) {
        const slotMon = p.pokemon[i];
        if (!slotMon) {
          return t('proposal.missing');
        }
        const missing = rule.moves.find((move) => !slotMon.moves.includes(move));
        if (
          missing ||
          (rule.item && rule.item !== slotMon.item) ||
          (rule.ability && rule.ability !== slotMon.ability) ||
          rule.species !== slotMon.species
        ) {
          return (
            'Slot ' +
            (i + 1) +
            ' needs ' +
            (missing || (rule.item !== slotMon.item && rule.item) || rule.ability || rule.species) +
            ' for the published tactic.'
          );
        }
      }
    }

    return '';
  }

  const problem = $derived(proposal && route ? validateProposal(proposal, route) : '');
  const json = $derived(proposal && !problem ? JSON.stringify(proposal, null, 2) : '');
  const teamShareText = $derived.by(() => {
    if (!route || !proposal) {
      return '';
    }
    return [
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
        import('../../../data/unwritten/base/trainers_routes.json'),
        ensureCoreLoaded(),
        ensureDexLoaded(),
      ]);
      routes = data.default.trainers.filter((t) => t.role !== 'unused_placeholder');
      dexBySpeciesForm = new Map(DEX.map((p) => [`${p.f}:${p.rx ?? p.n}`, p]));
      nonMegaDex = DEX.filter((p) => !p.m);
      validMoveKeys = new Set(Object.values(MOVES).map((row) => key(row[0])));
      moveOptions = Object.entries(MOVES).map(([id, m]) => [id, m[0]]);
      itemOptions = Object.entries(ITEMS_DB).map(([id, item]) => [id, item[0]]);
      const first = routes.find((t) => t.id === 181) ?? routes[0];
      if (first) {
        select(first);
      }
    } catch {
      status = 'Could not load trainer data. Try again.';
    }
    loading = false;
  }
  function changeSpecies(m: Member, p: DexEntry) {
    m.species = p.rx ?? p.n;
    if (p.f) {
      m.form = p.f;
    } else {
      delete m.form;
    }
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
    status = writeStored(STORAGE_KEYS.trainerDraft, json)
      ? 'Draft saved on this device.'
      : 'Storage unavailable. Download the JSON to keep your work.';
  }
  function reopen() {
    try {
      const saved = readStored(STORAGE_KEYS.trainerDraft);
      if (saved) {
        restore(saved);
      } else {
        status = 'No saved draft.';
      }
    } catch {
      status = 'Storage unavailable.';
    }
  }
  function handleShareCopy(copyStatus: 'success' | 'failure') {
    if (copyStatus === 'success') {
      status = 'Team copied.';
    } else {
      paste = teamShareText;
      status = 'Copy the team from the text box below.';
    }
  }
  $effect(() => {
    if (autoOpen && !routes.length && !loading) {
      void load();
    }
  });
</script>

<details
  open={autoOpen}
  class="mt-4 mb-4 rounded-[8px] border border-border bg-card p-4 shadow-none"
  ontoggle={(e) => {
    if (e.currentTarget.open && !routes.length && !loading) void load();
  }}
>
  <summary class="cursor-pointer font-bold">Trainer workbench</summary>
  <p class="my-2 text-sm">Draft a route battle, test its damage and share the team. Changes stay on this device.</p>
  {#if loading}<p>Loading teams…</p>{:else if proposal && route && mon}
    <div class="flex flex-wrap items-center gap-2">
      <Label class="grid gap-1 min-w-0 max-w-full text-sm">
        Trainer<NativeSelect.Root
          inline
          class="w-full max-w-full"
          value={route.id}
          onchange={(e) => {
            const t = routes.find((r) => r.id === Number(e.currentTarget.value));
            if (t) select(t);
          }}
        >
          {#each routes as t (t.id)}<option value={t.id}>
              {t.name} · #{t.id}{t.challenge ? ' · ' + t.challenge.tier : t.lesson ? ' · specialist' : ''}
            </option>{/each}
        </NativeSelect.Root>
      </Label>
      <Label class="grid gap-1 min-w-0 max-w-full text-sm">
        Format<NativeSelect.Root inline class="w-full max-w-full" bind:value={format}>
          {#each ['Single', 'Double', 'Triple', 'Rotation'] as name (name)}<option>{name}</option>{/each}
        </NativeSelect.Root>
      </Label>
      {#if route.challenge}<Button variant="outline" size="sm" onclick={() => route && select(route, !proposal?.mode)}>
          Load {proposal.mode ? 'standard' : 'Challenge'} team
        </Button>{/if}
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
      <SegmentedControl
        label="Team"
        options={proposal.pokemon.map((member, i) => `${i + 1} · ${member.species}`)}
        bind:selected={slot}
      />
      {#if !route.challenge}
        <Button
          variant="outline"
          size="sm"
          disabled={proposal.pokemon.length >= 5}
          onclick={() => {
            if (proposal && mon) {
              proposal.pokemon.push($state.snapshot(mon));
              slot = proposal.pokemon.length - 1;
            }
          }}
        >
          Add slot
        </Button>
        <Button
          variant="outline"
          size="sm"
          disabled={proposal.pokemon.length === 1}
          onclick={() => {
            proposal?.pokemon.splice(slot, 1);
            slot = 0;
          }}
        >
          Remove
        </Button>
      {/if}
    </div>
    <div class="grid gap-3 sm:grid-cols-2">
      <Label class="grid gap-1 min-w-0 max-w-full text-sm">
        Species<NativeSelect.Root
          inline
          class="w-full max-w-full"
          disabled={!!route.challenge}
          value={entry?.i}
          onchange={(e) => {
            const p = DEX.find((v) => v.i === Number(e.currentTarget.value));
            if (mon && p) changeSpecies(mon, p);
          }}
        >
          {#each nonMegaDex as p (p.i)}<option value={p.i}>{p.n}</option>{/each}
        </NativeSelect.Root>
      </Label>
      <Label class="grid gap-1 min-w-0 max-w-full text-sm">
        Base level<Input disabled={!!route.challenge} type="number" min="1" max="100" bind:value={mon.level} />
      </Label>
      <Label class="grid gap-1 min-w-0 max-w-full text-sm">
        Ability<NativeSelect.Root
          inline
          class="w-full max-w-full"
          disabled={!!route.challenge}
          bind:value={mon.ability}
        >
          {#each [...new Set([mon.ability, ...(entry?.ab ?? [])])] as a (a)}<option>{a}</option>{/each}
        </NativeSelect.Root>
      </Label>
      <Label class="grid gap-1 min-w-0 max-w-full text-sm">
        Held item<Input
          list="route-items"
          value={mon.item ?? ''}
          oninput={(e) => {
            if (mon) {
              if (e.currentTarget.value) mon.item = e.currentTarget.value;
              else delete mon.item;
            }
          }}
        />
      </Label>
      {#each [0, 1, 2, 3] as i (i)}
        <Label class="grid gap-1 min-w-0 max-w-full text-sm">
          Move {i + 1}<Input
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
        </Label>
      {/each}
    </div>
    <datalist id="route-moves">
      {#each moveOptions as [id, name] (id)}<option value={name}></option>{/each}
    </datalist>
    <datalist id="route-items">
      {#each itemOptions as [id, name] (id)}<option value={name}></option>{/each}
    </datalist>
    <div class="my-4 rounded-[6px] border border-border bg-[var(--surface-elevated)] p-3 text-sm">
      <Label class="grid gap-1 min-w-0 max-w-full text-sm">
        Compare against<NativeSelect.Root inline class="w-full max-w-full" bind:value={targetId}>
          {#each DEX as p (p.i)}<option value={p.i}>{p.n}</option>{/each}
        </NativeSelect.Root>
      </Label>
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
    <div class="my-3 flex flex-wrap items-center gap-2">
      <Button variant="outline" size="sm" disabled={!!problem} onclick={save}>Save draft</Button><Button
        variant="outline"
        size="sm"
        onclick={reopen}
      >
        Restore draft
      </Button><CopyButton
        text={teamShareText}
        variant="outline"
        size="sm"
        ariaLabel="Copy team"
        onCopy={handleShareCopy}
      >
        Copy team
      </CopyButton>
      {#if !problem}<Button
          variant="outline"
          size="sm"
          class="no-underline"
          href={'data:application/json;charset=utf-8,' + encodeURIComponent(json)}
          download={'route-' + route.id + '.json'}
        >
          Download JSON
        </Button>{/if}
    </div>
    <Label class="grid gap-1 min-w-0 max-w-full text-sm">
      Import proposal<textarea
        class="min-w-0 w-full p-2 rounded-lg border border-input bg-background text-sm"
        rows="3"
        bind:value={paste}></textarea>
    </Label>
    <Button variant="outline" size="sm" class="mt-2" onclick={() => restore(paste)}>Load JSON</Button>
    <p class="mt-2 text-xs text-muted-foreground">
      Run tools/unwritten/validate_base.py --check-route FILE to check learnsets and progression before submitting.
    </p>
  {/if}
  <p role="status" class="mt-2 text-xs text-muted-foreground">{status}</p>
</details>
