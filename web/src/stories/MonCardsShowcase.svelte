<script lang="ts">
  import { MonCardCompact, MonCardTactical, MonChip } from '$lib/components/guide/index.js';
  import type { MonCardData, MonChipData, MonTacticalData } from '$lib/components/guide/index.js';

  let chipCheckedMap = $state<Record<string, boolean>>({
    'chip-riolu': true,
    'chip-minccino': false,
    'chip-mareep': false,
    'chip-sandile': true,
  });

  let compactCheckedMap = $state<Record<string, boolean>>({
    'compact-lucario': true,
    'compact-excadrill': false,
    'compact-reshiram': false,
  });

  const TIER1_CHIPS: ReadonlyArray<MonChipData> = [
    {
      id: 'chip-riolu',
      dexId: 447,
      name: 'Riolu',
      spriteUrl: '/mon/447_f0.webp',
      types: ['Fighting'],
      contextLabel: '5% Tall Grass',
      contextTone: 'info',
      subLabel: 'Floccesy Ranch · Lv 5-7',
      trackable: true,
    },
    {
      id: 'chip-minccino',
      dexId: 572,
      name: 'Minccino',
      spriteUrl: '/mon/572_f0.webp',
      types: ['Normal'],
      contextLabel: 'Hidden Grotto',
      contextTone: 'legendary',
      subLabel: 'Route 5 · Skill Link HA',
      trackable: true,
    },
    {
      id: 'chip-mareep',
      dexId: 179,
      name: 'Mareep',
      spriteUrl: '/mon/179_f0.webp',
      types: ['Electric'],
      contextLabel: '15% Common',
      contextTone: 'success',
      subLabel: 'Floccesy Ranch · Lv 5-7',
      trackable: true,
    },
    {
      id: 'chip-sandile',
      dexId: 551,
      name: 'Sandile',
      spriteUrl: '/mon/551_f0.webp',
      types: ['Ground', 'Dark'],
      contextLabel: '20% Sand',
      contextTone: 'warning',
      subLabel: 'Route 4 · Moxie / Intimidate',
      trackable: true,
    },
    {
      id: 'chip-mega-venusaur',
      dexId: 3,
      name: 'Mega Venusaur',
      spriteUrl: '/mon/3_f1.webp',
      types: ['Grass', 'Poison'],
      contextLabel: 'BST 625',
      contextTone: 'legendary',
      subLabel: 'Thick Fat · Venusaurite',
      trackable: false,
    },
  ];

  const TIER2_COMPACT: ReadonlyArray<MonCardData> = [
    {
      id: 'compact-lucario',
      dexId: 448,
      dexNumber: '#448',
      name: 'Lucario',
      spriteUrl: '/mon/448_f0.webp',
      types: ['Fighting', 'Steel'],
      level: 34,
      ability: 'Inner Focus / Justified',
      heldItem: 'Expert Belt',
      location: 'Evolve Floccesy Ranch Riolu',
      roleNote: 'Sweeps Cheren and pressures Clay & Colress Steel cores.',
      stats: { hp: 70, atk: 110, def: 70, spa: 115, spd: 70, spe: 90 },
      moves: [
        { name: 'Aura Sphere', type: 'Fighting', category: 'Special', power: 80, stab: true },
        { name: 'Flash Cannon', type: 'Steel', category: 'Special', power: 80, stab: true },
        { name: 'Ice Punch', type: 'Ice', category: 'Physical', power: 75 },
        { name: 'Extreme Speed', type: 'Normal', category: 'Physical', power: 80 },
      ],
      trackable: true,
    },
    {
      id: 'compact-excadrill',
      dexId: 530,
      dexNumber: '#530',
      name: 'Excadrill',
      spriteUrl: '/mon/530_f0.webp',
      types: ['Ground', 'Steel'],
      level: 42,
      ability: 'Mold Breaker',
      heldItem: 'Soft Sand',
      location: 'Relic Passage Dust Cloud',
      roleNote: 'Hard counter to Elesa Volt Switch loops and Rotom Levitate.',
      stats: { hp: 110, atk: 135, def: 60, spa: 50, spd: 65, spe: 88 },
      moves: [
        { name: 'Earthquake', type: 'Ground', category: 'Physical', power: 100, stab: true },
        { name: 'Iron Head', type: 'Steel', category: 'Physical', power: 80, stab: true },
        { name: 'Rock Slide', type: 'Rock', category: 'Physical', power: 75 },
        { name: 'Swords Dance', type: 'Normal', category: 'Status' },
      ],
      trackable: true,
    },
    {
      id: 'compact-reshiram',
      dexId: 643,
      dexNumber: '#643',
      name: 'Reshiram',
      spriteUrl: '/mon/643_f0.webp',
      types: ['Dragon', 'Fire'],
      level: 70,
      ability: 'Turboblaze',
      heldItem: 'None',
      location: 'Dragonspiral Tower Summit',
      roleNote: 'Ignores Thick Fat and Flash Fire on postgame rematches.',
      isLegendary: true,
      legendaryTitle: 'Vast White Pokemon',
      stats: { hp: 100, atk: 120, def: 100, spa: 150, spd: 120, spe: 90 },
      moves: [
        { name: 'Blue Flare', type: 'Fire', category: 'Special', power: 130, stab: true },
        { name: 'Dragon Pulse', type: 'Dragon', category: 'Special', power: 85, stab: true },
        { name: 'Fusion Flare', type: 'Fire', category: 'Special', power: 100, stab: true },
        { name: 'Extrasensory', type: 'Psychic', category: 'Special', power: 80 },
      ],
      trackable: true,
    },
  ];

  const TIER3_TACTICAL: ReadonlyArray<MonTacticalData> = [
    {
      id: 'tac-hydreigon',
      dexId: 635,
      name: 'Hydreigon',
      spriteUrl: '/mon/635_f0.webp',
      types: ['Dark', 'Dragon'],
      level: 61,
      crest: 'LEAD',
      nature: 'Timid',
      ability: 'Levitate',
      heldItem: 'Life Orb',
      speedNote: '154 Spe',
      stats: { hp: 92, atk: 105, def: 90, spa: 125, spd: 90, spe: 98 },
      weaknesses: [
        { type: 'Fairy', multiplier: 4 },
        { type: 'Fighting', multiplier: 2 },
        { type: 'Ice', multiplier: 2 },
        { type: 'Dragon', multiplier: 2 },
      ],
      moves: [
        { name: 'Dragon Pulse', type: 'Dragon', category: 'Special', power: 85, accuracy: 100, stab: true },
        { name: 'Dark Pulse', type: 'Dark', category: 'Special', power: 80, accuracy: 100, stab: true },
        { name: 'Flamethrower', type: 'Fire', category: 'Special', power: 90, accuracy: 100 },
        { name: 'Surf', type: 'Water', category: 'Special', power: 90, accuracy: 100 },
      ],
    },
    {
      id: 'tac-haxorus',
      dexId: 612,
      name: 'Haxorus',
      spriteUrl: '/mon/612_f0.webp',
      types: ['Dragon'],
      level: 63,
      crest: 'ACE',
      isAce: true,
      nature: 'Jolly',
      ability: 'Mold Breaker',
      heldItem: 'Focus Sash',
      speedNote: '157 Spe',
      stats: { hp: 76, atk: 147, def: 90, spa: 60, spd: 70, spe: 97 },
      weaknesses: [
        { type: 'Ice', multiplier: 2 },
        { type: 'Dragon', multiplier: 2 },
        { type: 'Fairy', multiplier: 2 },
      ],
      moves: [
        { name: 'Outrage', type: 'Dragon', category: 'Physical', power: 120, accuracy: 100, stab: true },
        { name: 'Earthquake', type: 'Ground', category: 'Physical', power: 100, accuracy: 100 },
        { name: 'X-Scissor', type: 'Bug', category: 'Physical', power: 80, accuracy: 100 },
        { name: 'Dragon Dance', type: 'Dragon', category: 'Status', power: null, accuracy: null },
      ],
    },
    {
      id: 'tac-volcarona',
      dexId: 637,
      name: 'Volcarona',
      spriteUrl: '/mon/637_f0.webp',
      types: ['Bug', 'Fire'],
      level: 64,
      crest: 'MEGA',
      nature: 'Modest',
      ability: 'Flame Body',
      heldItem: 'Passho Berry',
      speedNote: '152 Spe',
      stats: { hp: 85, atk: 60, def: 65, spa: 135, spd: 105, spe: 100 },
      weaknesses: [
        { type: 'Rock', multiplier: 4 },
        { type: 'Water', multiplier: 2 },
        { type: 'Flying', multiplier: 2 },
      ],
      moves: [
        { name: 'Fiery Dance', type: 'Fire', category: 'Special', power: 80, accuracy: 100, stab: true },
        { name: 'Bug Buzz', type: 'Bug', category: 'Special', power: 90, accuracy: 100, stab: true },
        { name: 'Giga Drain', type: 'Grass', category: 'Special', power: 75, accuracy: 100 },
        { name: 'Quiver Dance', type: 'Bug', category: 'Status', power: null, accuracy: null },
      ],
    },
  ];
</script>

<div data-no-translate class="mx-auto flex w-full max-w-6xl flex-col gap-6 text-foreground">
  <header class="flex flex-col gap-1 border-b border-border pb-3">
    <span class="text-2xs font-black tracking-widest uppercase text-primary">3-Tier Pokemon Hierarchy</span>
    <h1 class="m-0 text-2xl font-black tracking-tight text-foreground">
      MonChip, MonCardCompact &amp; MonCardTactical
    </h1>
    <p class="m-0 text-xs text-muted-foreground">
      Progressive information density across wild encounters, Pokedex/counter entries, and full boss team dossiers.
    </p>
  </header>

  <section class="flex flex-col gap-2.5">
    <h2 class="m-0 text-xs font-extrabold tracking-wider uppercase text-muted-foreground">
      Tier 1: MonChip (Wild &amp; Hidden Grotto)
    </h2>
    <div class="ed-chip-subgrid">
      {#each TIER1_CHIPS as chip (chip.id)}
        <MonChip
          mon={{ ...chip, checked: Boolean(chipCheckedMap[chip.id]) }}
          onCheckedChange={(id, next) => {
            chipCheckedMap[id] = next;
          }}
        />
      {/each}
    </div>
  </section>

  <section class="flex flex-col gap-2.5">
    <h2 class="m-0 text-xs font-extrabold tracking-wider uppercase text-muted-foreground">
      Tier 2: MonCardCompact (Counter Picks &amp; Legendary Encounters)
    </h2>
    <div class="ed-compact-grid">
      {#each TIER2_COMPACT as mon (mon.id)}
        <MonCardCompact
          mon={{ ...mon, checked: Boolean(compactCheckedMap[mon.id]) }}
          onCheckedChange={(id, next) => {
            compactCheckedMap[id] = next;
          }}
        />
      {/each}
    </div>
  </section>

  <section class="flex flex-col gap-2.5">
    <h2 class="m-0 text-xs font-extrabold tracking-wider uppercase text-muted-foreground">
      Tier 3: MonCardTactical (Boss Lead, Ace &amp; Mega Sets)
    </h2>
    <div class="ed-tactical-grid">
      {#each TIER3_TACTICAL as mon (mon.id)}
        <MonCardTactical {mon} onCalc={() => {}} />
      {/each}
    </div>
  </section>
</div>
