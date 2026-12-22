<script lang="ts">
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

<header class="feat-cover">
  <div class="feat-cover-inner">
    <div class="feat-cover-main">
      <div class="feat-cover-kicker" data-no-translate>
        <span class="feat-cover-kicker-rule" aria-hidden="true"></span>
        <span>{t('features.kicker')}</span>
      </div>
      <h1 data-no-translate>{t('features.title')}</h1>
      <p class="feat-cover-sub">
        {FEATURES_BASE_NOTE.headerLead}
        {story('pitch')}
      </p>

      <div class="feat-cover-actions">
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
      </div>

      <div class="feat-cover-facts">
        <a
          class="feat-cstat"
          href="#features-base"
          onclick={(e) => {
            e.preventDefault();
            onJump('features-base');
          }}
        >
          <b>{baseCount}</b>
          <span>Base pillars</span>
        </a>
        <a
          class="feat-cstat"
          href="#features-vol1"
          onclick={(e) => {
            e.preventDefault();
            onJump('features-vol1');
          }}
        >
          <b>{vol1Count}</b>
          <span>Vol. I features</span>
        </a>
        <a
          class="feat-cstat"
          href="#features-vol2"
          onclick={(e) => {
            e.preventDefault();
            onJump('features-vol2');
          }}
        >
          <b>{vol2Count}</b>
          <span>Vol. II overhauls</span>
        </a>
        <a
          class="feat-cstat"
          href="#features-vol3"
          onclick={(e) => {
            e.preventDefault();
            onJump('features-vol3');
          }}
        >
          <b>{vol3Count}</b>
          <span>Vol. III Trilogy</span>
        </a>
        <a
          class="feat-cstat"
          href="#features-3ds"
          onclick={(e) => {
            e.preventDefault();
            onJump('features-3ds');
          }}
        >
          <b>{n3dsCount}</b>
          <span>New 3DS upgrades</span>
        </a>
        <a
          class="feat-cstat"
          href="#features-badges"
          onclick={(e) => {
            e.preventDefault();
            onJump('features-badges');
          }}
        >
          <b>16</b><span>Vol. II · Badges</span>
        </a>
      </div>
    </div>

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
  </div>
</header>

<style>
  .feat-cover {
    position: relative;
    overflow: hidden;
    isolation: isolate;
    width: 100%;
    background: var(--background);
    padding: 28px 24px;
    border-bottom: 1px solid var(--border);
    color: var(--foreground);
  }
  .feat-cover::before {
    content: '';
    position: absolute;
    inset: -12%;
    z-index: 0;
    pointer-events: none;
    opacity: 0.18;
    background-image:
      radial-gradient(circle at 1px 1px, color-mix(in oklch, var(--foreground) 45%, transparent) 1px, transparent 0),
      radial-gradient(
        ellipse 52% 68% at 18% 24%,
        color-mix(in oklch, var(--info-fg) 75%, transparent) 0%,
        transparent 68%
      ),
      radial-gradient(
        ellipse 48% 64% at 84% 72%,
        color-mix(in oklch, var(--primary) 82%, transparent) 0%,
        transparent 70%
      );
    background-size:
      28px 28px,
      100% 100%,
      100% 100%;
    background-repeat: repeat, no-repeat, no-repeat;
  }
  .feat-cover::after {
    content: '';
    position: absolute;
    inset: -15% -50%;
    z-index: 1;
    pointer-events: none;
    opacity: 0.07;
    background: linear-gradient(
      112deg,
      transparent 38%,
      color-mix(in oklch, var(--primary) 55%, var(--foreground)) 47%,
      color-mix(in oklch, var(--foreground) 72%, transparent) 50%,
      color-mix(in oklch, var(--info-fg) 42%, transparent) 53%,
      transparent 62%
    );
  }
  .feat-cover-inner {
    position: relative;
    z-index: 2;
    max-width: 1232px;
    width: 100%;
    margin: 0 auto;
    display: grid;
    grid-template-columns: minmax(0, 1.15fr) minmax(300px, 0.85fr);
    gap: 24px 36px;
    align-items: center;
  }
  .feat-cover-main {
    min-width: 0;
    display: flex;
    flex-direction: column;
    align-items: flex-start;
  }
  .feat-cover-kicker {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 12px;
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.14em;
    line-height: 1;
    text-transform: uppercase;
    color: var(--muted-foreground);
  }
  .feat-cover-kicker-rule {
    display: inline-block;
    width: 14px;
    height: 2px;
    background: var(--primary);
    flex-shrink: 0;
  }
  h1 {
    margin: 0 0 10px;
    font-family: var(--font-display, 'Fraunces Variable', Georgia, serif);
    font-variation-settings:
      'opsz' 144,
      'wght' 820,
      'SOFT' 0,
      'WONK' 0;
    font-size: clamp(28px, 3.6vw, 44px);
    font-weight: 820;
    line-height: 1.04;
    letter-spacing: -0.032em;
    color: var(--foreground);
    text-wrap: balance;
  }
  .feat-cover-sub {
    margin: 0 0 18px;
    max-width: 60ch;
    font-size: clamp(13.5px, 1.3vw, 14.5px);
    line-height: 1.56;
    color: var(--muted-foreground);
    text-wrap: pretty;
  }
  .feat-cover-actions {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 18px;
  }
  .feat-cover-facts {
    display: flex;
    flex-wrap: wrap;
    align-items: stretch;
    gap: 12px 0;
    padding-top: 14px;
    border-top: 1px solid color-mix(in oklch, var(--border) 80%, transparent);
    width: 100%;
  }
  .feat-cstat {
    padding: 0 18px 0 0;
    margin-right: 18px;
    border-right: 1px solid color-mix(in oklch, var(--border) 70%, transparent);
    display: flex;
    flex-direction: column;
    justify-content: center;
    text-decoration: none !important;
  }
  .feat-cstat:last-child {
    border-right: 0;
    padding-right: 0;
    margin-right: 0;
  }
  .feat-cstat b {
    display: block;
    font-family: var(--font-display, 'Fraunces Variable', Georgia, serif);
    font-variation-settings:
      'opsz' 48,
      'wght' 760,
      'SOFT' 0,
      'WONK' 0;
    font-size: 18px;
    font-weight: 760;
    line-height: 1.15;
    color: var(--foreground);
    font-variant-numeric: tabular-nums;
    transition: color 140ms ease;
  }
  .feat-cstat:hover b {
    color: var(--milestone-fg);
  }
  .feat-cstat span {
    display: block;
    margin-top: 2px;
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 9.5px;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: var(--muted-foreground);
    white-space: nowrap;
  }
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
  @media (max-width: 960px) {
    .feat-cover-inner {
      grid-template-columns: minmax(0, 1fr);
      gap: 20px;
    }
  }
  @media (max-width: 760px) {
    .feat-cover {
      padding: 22px 16px 20px;
    }
    h1 {
      font-size: clamp(24px, 6.4vw, 32px);
    }
  }
  @media (max-width: 560px) {
    .feat-cover-facts {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 10px 14px;
    }
    .feat-cstat {
      border-right: 0;
      padding-right: 0;
      margin-right: 0;
    }
  }
</style>
