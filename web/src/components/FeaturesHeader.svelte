<script lang="ts">
  import CoverHeader from '$lib/components/layout/CoverHeader.svelte';
  import CoverStat from '$lib/components/layout/CoverStat.svelte';
  import { story } from '$lib/campaign-story';
  import { Button } from '$lib/components/ui/button';
  import { t } from '$lib/i18n';
  import { FEATURE_GROUPS } from '../lib/features-data';
  import { FEATURES_BASE_NOTE } from '../lib/features-note';

  let {
    onJump,
    onNavigate,
  }: {
    onJump: (anchor: string) => void;
    onNavigate: (target: string) => void;
  } = $props();

  const baseCount = FEATURE_GROUPS.find((g) => g.id === 'base')?.entries.length ?? 0;
  const vol1Count = FEATURE_GROUPS.find((g) => g.id === 'vol1')?.entries.length ?? 0;
  const vol2Count = FEATURE_GROUPS.find((g) => g.id === 'vol2')?.entries.length ?? 0;
  const vol3Count = FEATURE_GROUPS.find((g) => g.id === 'vol3')?.entries.length ?? 0;
  const n3dsCount = FEATURE_GROUPS.find((g) => g.id === '3ds')?.entries.length ?? 0;

  const stackLayers = [
    {
      step: '01',
      id: 'base',
      anchor: 'features-base',
      name: 'Base Boundless Black 2',
      version: 'v1.1.0 · magickappy',
      summary: '1,025 Gens 1–9 Pokémon · 758 moves · TM01–194 · Johto',
      tone: 'amber',
    },
    {
      step: '02',
      id: 'vol1',
      anchor: 'features-vol1',
      name: 'Vol. I',
      version: 'Engine · QoL · Audio · Modes',
      summary: 'Strategy Dex · Battle HUD · Temperaments · OST V26 · Nuzlocke (vanilla moves & balance)',
      tone: 'sky',
    },
    {
      step: '03',
      id: 'vol2',
      anchor: 'features-vol2',
      name: 'Vol. II (Optional)',
      version: '16 badges · 3 difficulty modes',
      summary:
        'Gym Leaders build their teams around a strategy. Defeat a Leader who uses Mega Evolution to earn the same stone for your own Pokémon.',
      tone: 'emerald',
    },
    {
      step: '04',
      id: 'vol3',
      anchor: 'features-vol3',
      name: 'Vol. III',
      version: '24 Badges · New 3DS Exclusive',
      summary: 'Choose who goes first, then finish both stories to open the way to Johto.',
      tone: 'teal',
    },
  ] as const;
</script>

<CoverHeader
  localized
  glow={[
    'color-mix(in oklch, var(--info-fg) 75%, transparent)',
    'color-mix(in oklch, var(--primary) 82%, transparent)',
  ]}
  columns="minmax(0, 1.15fr) minmax(300px, 0.85fr)"
>
  {#snippet kicker()}{t('features.kicker')}{/snippet}
  {#snippet title()}{t('features.title')}{/snippet}
  {#snippet lead()}
    {FEATURES_BASE_NOTE.headerLead}
    {story('pitch')}
  {/snippet}
  {#snippet actions()}
    <Button
      variant="default"
      size="sm"
      class="no-underline"
      href="/patcher"
      onclick={(e) => {
        e.preventDefault();
        onNavigate('vol-patcher');
      }}
    >
      <span aria-hidden="true" class="icon-[lucide--download] size-3.5 shrink-0"></span>
      <span>Open Patcher</span>
    </Button>
    <Button
      variant="outline"
      size="sm"
      class="no-underline"
      href="#features-driftveil"
      onclick={(e) => {
        e.preventDefault();
        onJump('features-driftveil');
      }}
    >
      <span aria-hidden="true" class="icon-[lucide--swords] size-3.5 shrink-0 text-muted-foreground"></span>
      <span>{story('scout')}</span>
    </Button>
    <Button
      variant="outline"
      size="sm"
      class="no-underline"
      href={FEATURES_BASE_NOTE.href}
      target="_blank"
      rel="noopener noreferrer"
    >
      <span aria-hidden="true" class="icon-[lucide--external-link] size-3.5 shrink-0 text-muted-foreground"></span>
      <span>Base BB2 Site</span>
    </Button>
  {/snippet}
  {#snippet facts()}
    <CoverStat href="#features-base" onjump={() => onJump('features-base')} value={baseCount}>Base pillars</CoverStat>
    <CoverStat href="#features-vol1" onjump={() => onJump('features-vol1')} value={vol1Count}>
      Vol. I features
    </CoverStat>
    <CoverStat href="#features-vol2" onjump={() => onJump('features-vol2')} value={vol2Count}>
      Vol. II overhauls
    </CoverStat>
    <CoverStat href="#features-vol3" onjump={() => onJump('features-vol3')} value={vol3Count}>
      Vol. III Trilogy
    </CoverStat>
    <CoverStat href="#features-3ds" onjump={() => onJump('features-3ds')} value={n3dsCount}>New 3DS upgrades</CoverStat>
    <CoverStat href="#features-badges" onjump={() => onJump('features-badges')} value="16">Vol. II · Badges</CoverStat>
  {/snippet}
  {#snippet aside()}
    <aside class="stack-diagram" aria-label={FEATURES_BASE_NOTE.stackAria}>
      <div class="stack-diagram-head">
        <span class="font-mono text-[10px] font-bold tracking-[0.12em] uppercase text-muted-foreground">
          Modular Layer Stack
        </span>
        <span class="font-mono text-[10px] text-muted-foreground">Click any layer</span>
      </div>

      <div class="stack-grid">
        <ol class="stack-rail m-0 p-0 list-none">
          {#each stackLayers as layer (layer.id)}
            <li>
              <button type="button" class={`stack-card tone-${layer.tone}`} onclick={() => onJump(layer.anchor)}>
                <div class="stack-card-top">
                  <span class="stack-step">{layer.step}</span>
                  <span class="stack-name">{layer.name}</span>
                  <span class="stack-ver">{layer.version}</span>
                </div>
                <p class="stack-sum">{layer.summary}</p>
              </button>
            </li>
          {/each}
        </ol>

        <button type="button" class="stack-3ds" onclick={() => onJump('features-3ds')}>
          <span class="stack-3ds-kicker">Orthogonal Hardware Layer</span>
          <span class="stack-3ds-title">Native New 3DS CIA</span>
          <span class="stack-3ds-meta"> Vol. I · Vol. II · Vol. III · 400×240 · 60 FPS · Stereo 3D </span>
        </button>
      </div>
    </aside>
  {/snippet}
</CoverHeader>

<style>
  .stack-diagram {
    border: 1px solid var(--border);
    border-radius: 8px;
    background: color-mix(in oklch, var(--card) 92%, var(--background));
    padding: 14px;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }

  .stack-diagram-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }

  .stack-grid {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }

  .stack-rail {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  .stack-card {
    width: 100%;
    text-align: left;
    border: 1px solid var(--border);
    border-left-width: 3px;
    border-radius: 6px;
    background: var(--background);
    padding: 9px 11px;
    cursor: pointer;
    transition:
      background-color 140ms ease,
      border-color 140ms ease;
  }

  .stack-card:hover {
    background: var(--surface-elevated);
  }

  .stack-card.tone-amber {
    border-left-color: var(--milestone-fg);
  }

  .stack-card.tone-sky {
    border-left-color: var(--info-fg);
  }

  .stack-card.tone-emerald {
    border-left-color: var(--success-fg);
  }

  .stack-card.tone-teal {
    border-left-color: var(--teal-fg);
  }

  .stack-card-top {
    display: flex;
    align-items: baseline;
    flex-wrap: wrap;
    gap: 6px;
  }

  .stack-step {
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 10px;
    font-weight: 800;
    color: var(--muted-foreground);
    font-variant-numeric: tabular-nums;
  }

  .stack-name {
    font-size: 12.5px;
    font-weight: 700;
    color: var(--foreground);
  }

  .stack-ver {
    margin-left: auto;
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 10px;
    color: var(--muted-foreground);
  }

  .stack-sum {
    margin: 3px 0 0;
    font-size: 11.5px;
    line-height: 1.42;
    color: var(--muted-foreground);
  }

  .stack-3ds {
    width: 100%;
    text-align: left;
    border: 1px dashed color-mix(in oklch, var(--violet-fg) 55%, var(--border));
    border-radius: 6px;
    background: color-mix(in oklch, var(--violet-fg) 7%, var(--background));
    padding: 9px 11px;
    display: flex;
    flex-direction: column;
    gap: 2px;
    cursor: pointer;
    transition: background-color 140ms ease;
  }

  .stack-3ds:hover {
    background: color-mix(in oklch, var(--violet-fg) 13%, var(--background));
  }

  .stack-3ds-kicker {
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 9.5px;
    font-weight: 700;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: var(--violet-fg);
  }

  .stack-3ds-title {
    font-size: 12.5px;
    font-weight: 700;
    color: var(--foreground);
  }

  .stack-3ds-meta {
    font-size: 11px;
    line-height: 1.4;
    color: var(--muted-foreground);
  }
</style>
