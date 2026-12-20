<script lang="ts">
  import * as Card from '$lib/components/ui/card/index.js';
  import { Badge } from '$lib/components/ui/badge/index.js';

  interface SurfaceToken {
    readonly name: string;
    readonly cssVar: string;
    readonly role: string;
  }

  interface TypeScaleSample {
    readonly label: string;
    readonly className: string;
    readonly sample: string;
  }

  interface SemanticToneToken {
    readonly name: string;
    readonly badgeClass: string;
    readonly note: string;
  }

  const SURFACE_TIERS: ReadonlyArray<SurfaceToken> = [
    { name: 'Page Canvas', cssVar: '--page-bg', role: 'Outer backdrop behind spreads' },
    { name: 'Background', cssVar: '--background', role: 'Primary reading plane' },
    { name: 'Card', cssVar: '--card', role: 'Elevated editorial sheets and cards' },
    { name: 'Surface Elevated', cssVar: '--surface-elevated', role: 'Inset panels, tables, sprite pedestals' },
    { name: 'Secondary', cssVar: '--secondary', role: 'Muted controls and secondary pills' },
  ];

  const ACCENT_TOKENS: ReadonlyArray<SurfaceToken> = [
    { name: 'Primary', cssVar: '--primary', role: 'Primary actions and active tab rules' },
    { name: 'Accent', cssVar: '--accent', role: 'Focus rings and interactive accents' },
    { name: 'Gold', cssVar: '--gold', role: 'Chapter drop caps and badge highlights' },
    { name: 'Border', cssVar: '--border', role: '1px hairline structural rules' },
    { name: 'Destructive', cssVar: '--destructive', role: 'Dangerous reset or delete actions' },
  ];

  const TYPE_SCALE: ReadonlyArray<TypeScaleSample> = [
    {
      label: 'text-2xs (11px)',
      className: 'text-2xs font-extrabold tracking-wider uppercase',
      sample: 'CHAPTER 04 · LEVEL CAP 34',
    },
    {
      label: 'text-xs (12px)',
      className: 'text-xs font-medium',
      sample: 'Scout boss speed tiers, coverage gaps, and held items before entering.',
    },
    {
      label: 'text-sm (14px)',
      className: 'text-sm font-semibold',
      sample: 'Nimbasa Gym: Elesa pivots aggressively with Volt Switch and Flame Charge.',
    },
    {
      label: 'text-base (16px)',
      className: 'text-base font-bold',
      sample: 'Boundless Black 2 Vol. II Editorial Strategy Guide',
    },
    {
      label: 'text-lg (18px)',
      className: 'text-lg font-extrabold tracking-tight',
      sample: 'Route 19 & Aspertia Gate Folio',
    },
    {
      label: 'text-xl (20px)',
      className: 'text-xl font-black tracking-tight',
      sample: 'Unova League Championship Spread',
    },
    {
      label: 'text-2xl (24px)',
      className: 'text-2xl font-black tracking-tight',
      sample: 'Champion Iris: Sovereign of Dragons',
    },
  ];

  const SPACING_STEPS: ReadonlyArray<{ readonly token: string; readonly widthClass: string; readonly px: string }> = [
    { token: 'space-1', widthClass: 'w-1', px: '4px' },
    { token: 'space-2', widthClass: 'w-2', px: '8px' },
    { token: 'space-3', widthClass: 'w-3', px: '12px' },
    { token: 'space-4', widthClass: 'w-4', px: '16px' },
    { token: 'space-6', widthClass: 'w-6', px: '24px' },
    { token: 'space-8', widthClass: 'w-8', px: '32px' },
    { token: 'space-12', widthClass: 'w-12', px: '48px' },
  ];

  const RADII_STEPS: ReadonlyArray<{ readonly token: string; readonly radiusClass: string }> = [
    { token: 'rounded-sm', radiusClass: 'rounded-sm' },
    { token: 'rounded-md', radiusClass: 'rounded-md' },
    { token: 'rounded-lg', radiusClass: 'rounded-lg' },
    { token: 'rounded-xl', radiusClass: 'rounded-xl' },
    { token: 'rounded-full', radiusClass: 'rounded-full' },
  ];

  const SEMANTIC_BADGES: ReadonlyArray<SemanticToneToken> = [
    {
      name: 'Success',
      badgeClass: 'border-success-border bg-success-bg text-success',
      note: 'Cleared gyms, caught species, verified ROM checksums',
    },
    {
      name: 'Warning',
      badgeClass: 'border-warning-border bg-warning-bg text-warning',
      note: 'Tough trainers, double-battle spikes, Nuzlocke hazards',
    },
    {
      name: 'Info',
      badgeClass: 'border-info-border bg-info-bg text-info',
      note: 'Lead roles, weather notes, route shortcuts',
    },
    {
      name: 'Violet',
      badgeClass: 'border-violet-border bg-violet-bg text-violet-fg',
      note: 'Hidden Grottos, psychic anomalies, special events',
    },
    {
      name: 'Teal',
      badgeClass: 'border-teal-border bg-teal-bg text-teal-fg',
      note: 'Tactical lessons, tutorial tips, tutor services',
    },
    {
      name: 'Milestone',
      badgeClass: 'border-milestone-border bg-milestone-bg text-milestone-fg',
      note: 'Gym Badges, level caps, major chapter splits',
    },
    {
      name: 'Legendary',
      badgeClass: 'border-legendary-border bg-legendary-bg text-legendary-fg',
      note: 'Static legendaries, Mega bosses, mythicals',
    },
  ];
</script>

<div data-no-translate class="mx-auto flex w-full max-w-5xl flex-col gap-6 text-foreground">
  <header class="flex flex-col gap-1.5 border-b border-border pb-4">
    <span class="text-2xs font-black tracking-widest uppercase text-primary">Boundless Design System</span>
    <h1 class="m-0 text-2xl font-black tracking-tight text-foreground">Obsidian Dark &amp; Crisp Light Tokens</h1>
    <p class="m-0 max-w-2xl text-sm text-muted-foreground">
      Live CSS custom property tokens shared across the Strategy Guide, National Pokedex, and 3DS Patcher. Switch the
      Storybook toolbar theme to inspect both palettes.
    </p>
  </header>

  <section class="flex flex-col gap-3">
    <h2 class="m-0 text-sm font-extrabold tracking-wider uppercase text-muted-foreground">Surface Elevation Tiers</h2>
    <div class="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
      {#each SURFACE_TIERS as tier (tier.cssVar)}
        <Card.Root size="sm" class="flex flex-col gap-2.5 rounded-xl border border-border bg-card p-3 shadow-none">
          <div class="h-14 w-full rounded-lg border border-border" style:background={`var(${tier.cssVar})`}></div>
          <div class="flex flex-col gap-0.5">
            <strong class="text-xs font-extrabold text-foreground">{tier.name}</strong>
            <code class="text-2xs font-semibold text-primary">{tier.cssVar}</code>
            <span class="text-2xs leading-snug text-muted-foreground">{tier.role}</span>
          </div>
        </Card.Root>
      {/each}
    </div>
  </section>

  <section class="flex flex-col gap-3">
    <h2 class="m-0 text-sm font-extrabold tracking-wider uppercase text-muted-foreground">Brand &amp; Rule Tokens</h2>
    <div class="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
      {#each ACCENT_TOKENS as token (token.cssVar)}
        <Card.Root size="sm" class="flex flex-col gap-2 rounded-xl border border-border bg-card p-3 shadow-none">
          <div class="h-10 w-full rounded-lg border border-border" style:background={`var(${token.cssVar})`}></div>
          <div class="flex flex-col gap-0.5">
            <strong class="text-xs font-extrabold text-foreground">{token.name}</strong>
            <code class="text-2xs font-semibold text-primary">{token.cssVar}</code>
            <span class="text-2xs leading-snug text-muted-foreground">{token.role}</span>
          </div>
        </Card.Root>
      {/each}
    </div>
  </section>

  <section class="flex flex-col gap-3">
    <h2 class="m-0 text-sm font-extrabold tracking-wider uppercase text-muted-foreground">Semantic Status Badges</h2>
    <div class="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
      {#each SEMANTIC_BADGES as badge (badge.name)}
        <Card.Root size="sm" class="flex flex-col gap-2 rounded-xl border border-border bg-card p-3 shadow-none">
          <Badge
            variant="outline"
            class={`h-6 w-fit rounded-full px-2.5 text-2xs font-extrabold uppercase ${badge.badgeClass}`}
          >
            {badge.name}
          </Badge>
          <p class="m-0 text-xs leading-snug text-muted-foreground">{badge.note}</p>
        </Card.Root>
      {/each}
    </div>
  </section>

  <section class="flex flex-col gap-3">
    <h2 class="m-0 text-sm font-extrabold tracking-wider uppercase text-muted-foreground">Typography Scale</h2>
    <Card.Root
      size="sm"
      class="flex flex-col divide-y divide-border rounded-xl border border-border bg-card p-0 shadow-none"
    >
      {#each TYPE_SCALE as step (step.label)}
        <div class="flex flex-col gap-1 px-4 py-3 sm:flex-row sm:items-baseline sm:gap-4">
          <code class="w-36 shrink-0 text-2xs font-bold text-muted-foreground">{step.label}</code>
          <span class={`min-w-0 break-words text-foreground ${step.className}`}>{step.sample}</span>
        </div>
      {/each}
    </Card.Root>
  </section>

  <section class="grid grid-cols-1 gap-4 md:grid-cols-2">
    <Card.Root size="sm" class="flex flex-col gap-3 rounded-xl border border-border bg-card p-4 shadow-none">
      <h2 class="m-0 text-sm font-extrabold tracking-wider uppercase text-muted-foreground">Spacing Scale</h2>
      <div class="flex flex-col gap-2">
        {#each SPACING_STEPS as step (step.token)}
          <div class="flex items-center gap-3">
            <code class="w-20 shrink-0 text-2xs font-bold text-muted-foreground">{step.token}</code>
            <div class={`h-3 rounded-sm bg-primary ${step.widthClass}`}></div>
            <span class="text-2xs tabular-nums text-muted-foreground">{step.px}</span>
          </div>
        {/each}
      </div>
    </Card.Root>

    <Card.Root size="sm" class="flex flex-col gap-3 rounded-xl border border-border bg-card p-4 shadow-none">
      <h2 class="m-0 text-sm font-extrabold tracking-wider uppercase text-muted-foreground">Border Radii</h2>
      <div class="flex flex-wrap items-center gap-3">
        {#each RADII_STEPS as radius (radius.token)}
          <div class="flex flex-col items-center gap-1.5">
            <div class={`size-12 border-2 border-primary bg-muted ${radius.radiusClass}`}></div>
            <code class="text-2xs font-semibold text-muted-foreground">{radius.token}</code>
          </div>
        {/each}
      </div>
    </Card.Root>
  </section>
</div>
