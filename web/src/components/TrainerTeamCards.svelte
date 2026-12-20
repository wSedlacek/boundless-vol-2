<script lang="ts">
  import { Effect } from 'effect';
  import { ABILITIES_DB, ITEMS_DB, MOVES, getTrainers, loadCore, loadDexIndex, loadTrMons } from '$lib/data';
  import { CAT_LBL, ITEM_ICONS, MON_IMG, TYPES, TYPE_EFF, getShinyImg, loadSpritePack } from '$lib/assets';
  import { trainerParty } from '$lib/guide/engine-renderers';
  import { STAT_LABELS, computeTeamScouting } from '$lib/trainer-dossier';
  import { normalizeKey } from '$lib/text-utils';
  import { parallel } from '$lib/tasks';
  import EffectTask from './EffectTask.svelte';

  let { trainerId, mode }: { trainerId: number; mode: 'normal' | 'challenge' | 'easy' } = $props();

  let ready = $state(false);
  const prepare = Effect.gen(function* () {
    yield* Effect.all(
      [Effect.ignore(loadCore), Effect.ignore(loadDexIndex), Effect.ignore(loadTrMons), Effect.ignore(loadSpritePack)],
      parallel,
    );
    ready = true;
  });

  const STAT_SHORT = ['HP', 'ATK', 'DEF', 'SPA', 'SPD', 'SPE'] as const;

  const teamData = $derived.by(() => {
    if (!ready) {
      return null;
    }
    const tr = getTrainers()[trainerId];
    if (!tr) {
      return null;
    }
    const mons = trainerParty(tr, mode);
    const scouting = computeTeamScouting(mons, TYPES, TYPE_EFF, false);
    return { mons, scouting };
  });

  function formatPower(bp: number): string {
    if (bp > 1) {
      return String(bp);
    }
    return bp === 1 ? 'Var' : '–';
  }
</script>

<EffectTask task={prepare} />
<div class="v2-team-stack" aria-busy={!ready}>
  {#if teamData && teamData.mons.length > 0}
    {#each teamData.mons as entry, idx (entry.k)}
      {@const { k, tm, p } = entry}
      {#if p}
        {@const isLead = idx === 0 && teamData.mons.length > 1}
        {@const isAce = teamData.mons.length > 1 && idx === teamData.mons.length - 1}
        {@const spr = (tm.sh ? getShinyImg(p.s) || MON_IMG[p.s] : MON_IMG[p.s]) || ''}
        {@const abKey = normalizeKey(tm.ab)}
        {@const itKey = normalizeKey(tm.it)}
        {@const abRec = abKey ? ABILITIES_DB[abKey] : null}
        {@const itRec = itKey ? ITEMS_DB[itKey] : null}
        {@const abTip = abRec?.[1] ? `${tm.ab} - ${abRec[1]}` : `View Ability: ${tm.ab || ''}`}
        {@const itTip = itRec?.[3] ? `${tm.it} - ${itRec[3]}` : `View Held Item: ${tm.it || ''}`}
        {@const monDef = teamData.scouting.monDefenses[idx]}
        {@const stats = Array.isArray(tm.st) && tm.st.length >= 6 ? tm.st : null}
        {@const maxThreatStat = stats ? Math.max(...stats.slice(1, 6)) : 0}
        <article class={['v2-mon-cell', isAce && 'is-ace']}>
          <div class="v2-mc-grid">
            <div class="v2-mc-left">
              <button
                type="button"
                class="v2-mc-hdr is-interactive w-full border-0 bg-transparent p-0 text-left cursor-pointer"
                data-trmon={k}
                data-card-mode={mode}
                aria-haspopup="dialog"
                aria-label="View {p.n} at level {tm.lv}"
              >
                <div class="v2-mc-media">
                  {#if spr}
                    <img class="px" src={spr} width="46" height="46" alt={p.n} />
                  {/if}
                </div>
                <div class="v2-mc-id min-w-0">
                  <div class="v2-mc-name-row flex items-center gap-1.5 min-w-0">
                    <span class="v2-mc-name">{p.n}</span>
                    <span
                      class="v2-lv-tag shrink-0 font-mono text-[10px] font-semibold text-muted-foreground tabular-nums"
                    >
                      Lv {tm.lv}
                    </span>
                    {#if isLead}
                      <span class="v2-role is-lead">LEAD</span>
                    {/if}
                    {#if isAce}
                      <span class="v2-role is-ace">★ ACE</span>
                    {/if}
                  </div>
                  <div class="v2-mc-types">
                    {#each p.t as ti (ti)}
                      {@const typeName = TYPES[ti] ?? 'Normal'}
                      <i class="t-img t-bg-{typeName.toLowerCase()}" role="img" aria-label={typeName} title={typeName}
                      ></i>
                    {/each}
                  </div>
                </div>
              </button>

              <div class="v2-mc-meta">
                <div class="inline-flex items-center gap-1 min-w-0 text-[11px] font-semibold">
                  <span
                    class="font-mono text-[8.5px] font-bold uppercase tracking-[0.08em] text-muted-foreground mr-0.5 shrink-0"
                  >
                    ABILITY
                  </span>
                  {#if tm.ab && abKey}
                    <button
                      type="button"
                      class="v2-meta-link [color:var(--body-ink)]"
                      data-ab-link={abKey}
                      title={abTip}
                    >
                      {tm.ab}
                    </button>
                  {:else}
                    <span class="text-muted-foreground">–</span>
                  {/if}
                </div>
                {#if tm.it}
                  <div class="inline-flex items-center gap-1 min-w-0 shrink-0 max-w-[52%] text-[11px] font-semibold">
                    <span
                      class="font-mono text-[8.5px] font-bold uppercase tracking-[0.08em] text-muted-foreground mr-0.5 shrink-0"
                    >
                      ITEM
                    </span>
                    {#if itKey}
                      <button type="button" class="v2-meta-link v2-mc-item" data-item-link={itKey} title={itTip}>
                        {#if ITEM_ICONS[itKey]}
                          <img
                            class="size-[15px] [image-rendering:pixelated] shrink-0"
                            src={ITEM_ICONS[itKey]}
                            width="15"
                            height="15"
                            alt=""
                          />
                        {/if}
                        <span class="truncate">{tm.it}</span>
                      </button>
                    {:else}
                      <span class="v2-mc-item truncate">{tm.it}</span>
                    {/if}
                  </div>
                {/if}
              </div>

              {#if stats}
                <div class="v2-mc-stats" aria-label="Battle stats">
                  {#each STAT_SHORT as lbl, si (lbl)}
                    {@const val = stats[si] ?? 0}
                    {@const isUp = si === tm.pi}
                    {@const isDn = si === tm.mi}
                    {@const isPeak = si > 0 && maxThreatStat > 0 && val >= maxThreatStat}
                    <div
                      class={[
                        'v2-st border-t-2',
                        isUp && 'up',
                        isDn && 'dn',
                        isPeak ? 'border-t-primary/70' : 'border-t-transparent',
                        isPeak && !isUp && !isDn && 'bg-surface-elevated/60',
                      ]}
                      title="{STAT_LABELS[si]}: {val}"
                    >
                      <span>{lbl}</span>
                      <strong>{val > 0 ? val : '–'}</strong>
                    </div>
                  {/each}
                </div>
              {/if}

              {#if monDef && monDef.weakAll.length > 0}
                <div class="v2-mc-weak">
                  <span class="v2-mc-wk-lbl">WEAK</span>
                  <div class="v2-mc-wk-pills">
                    {#each monDef.weakAll as w (w.ti)}
                      {@const wName = TYPES[w.ti] ?? 'Normal'}
                      {#if w.mult >= 3.5}
                        <span class="v2-mc-wk-item is-quad" title="{wName}: 4× damage taken">
                          <i class="t-img t-bg-{wName.toLowerCase()}" role="img" aria-label={wName}></i>
                          <span class="v2-mc-wk-4x">4×</span>
                        </span>
                      {:else}
                        <i
                          class="t-img t-bg-{wName.toLowerCase()}"
                          role="img"
                          aria-label={wName}
                          title="{wName}: 2× damage taken"
                        ></i>
                      {/if}
                    {/each}
                  </div>
                </div>
              {/if}
            </div>

            <div class="v2-mc-right-pane">
              <div class="v2-mc-mv-hdr"><span>MOVESET</span><span>CAT · BP</span></div>
              <div class="v2-mc-moves v2-mv-list">
                {#each tm.mvs || [] as mid (mid)}
                  {@const mv = MOVES[mid]}
                  {#if mv}
                    {@const typeName = TYPES[mv[1]] ?? 'Normal'}
                    {@const typeSlug = typeName.toLowerCase()}
                    {@const catIdx = mv[2]}
                    {@const catTitle = CAT_LBL[catIdx] ?? 'Status'}
                    {@const isStatus = catIdx === 0}
                    {@const isStab = !isStatus && p.t.includes(mv[1])}
                    {@const priority = Number(mv[9] ?? 0)}
                    {@const rank = priority > 0 ? `+${priority}` : String(priority)}
                    {@const bp = formatPower(mv[3])}
                    <button
                      type="button"
                      class="v2-mv v2-mv-btn group/mv hover:bg-surface-elevated active:bg-secondary cursor-pointer rounded-[3px] transition-colors"
                      data-move-link={mid}
                      title="Open {mv[0]} move details ({typeName} · {catTitle} · BP {bp})"
                    >
                      <span class="v2-mv-bar tp-{typeSlug}" aria-hidden="true"></span>
                      <span
                        class={[
                          'v2-mv-nm group-hover/mv:text-milestone-fg transition-colors',
                          isStab && 'stab',
                          isStatus
                            ? 'font-medium text-muted-foreground'
                            : isStab
                              ? 'font-bold text-foreground'
                              : 'font-medium text-foreground/90',
                        ]}
                      >
                        {mv[0]}{#if priority}<small
                            class="ml-1 font-mono text-[9.5px] font-bold text-muted-foreground tabular-nums"
                          >
                            {rank}
                          </small>{/if}
                      </span>
                      <i class="cat-img cat-bg-{catIdx}" role="img" aria-label={catTitle} title={catTitle}></i>
                      <span class="v2-mv-pw">{bp}</span>
                    </button>
                  {/if}
                {/each}
              </div>
            </div>
          </div>
        </article>
      {/if}
    {/each}
  {:else}
    <p class="bg-card p-3 text-sm text-muted-foreground">
      {ready ? 'Team unavailable. Open the trainer for details.' : 'Loading team…'}
    </p>
  {/if}
</div>

<style>
  .v2-team-stack {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    gap: 1px;
    background: var(--border);
  }
  .v2-meta-link {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    min-width: 0;
    border: 0;
    background: none;
    padding: 0;
    cursor: pointer;
    font-size: inherit;
    font-weight: inherit;
    text-align: left;
    text-underline-offset: 2px;
  }
  .v2-meta-link:hover {
    color: var(--milestone-fg);
    text-decoration: underline;
  }
  .v2-mv-list {
    font-size: 11px;
    font-weight: 600;
  }
  @container (min-width: 440px) {
    .v2-mv-list {
      font-size: 11.5px;
    }
  }
  .v2-mv-btn {
    width: 100%;
    border-top: 0;
    border-left: 0;
    border-right: 0;
    background: transparent;
    text-align: left;
    font-size: inherit;
    font-weight: inherit;
  }
  .v2-mv-btn:focus-visible,
  .v2-meta-link:focus-visible,
  .v2-mc-hdr:focus-visible {
    outline: 2px solid var(--ring);
    outline-offset: -2px;
    border-radius: 3px;
  }
</style>
