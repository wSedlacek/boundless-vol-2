<script lang="ts">
  import { StoryBeatCard } from '$lib/components/guide/index.js';
  import type { StoryBeatData } from '$lib/components/guide/index.js';

  let checkedState = $state<Record<string, boolean>>({
    'beat-chapter-kyurem': false,
    'beat-milestone-lucario': true,
    'beat-legendary-reshiram': false,
  });

  const CHAPTER_BANNER: StoryBeatData = {
    id: 'beat-chapter-kyurem',
    kicker: 'Chapter 09 · Giant Chasm Climax',
    badgeLabel: 'Chapter Banner',
    title: 'Frozen Core of the Plasma Frigate',
    leadCopy:
      'Descending into the glacial crater of Giant Chasm brings Team Plasma campaign to a head as Ghetsis awakens Black Kyurem with the DNA Splicers.',
    bodyCopy:
      'Stock Ice resists, clear Colress aboard the Frigate deck first, and verify your level cap (Lv 59) before stepping across the frozen bridge.',
    artUrl: '/art/kyurem-black.webp',
    artAlt: 'Black Kyurem official Sugimori artwork',
    variant: 'chapter',
    rewardLabel: 'Master Ball · Victory Road Unlock',
    mapJumpLabel: 'Open Giant Chasm Map',
    mapJumpHref: '#giant-chasm',
    trackable: true,
  };

  const STORY_BEAT: StoryBeatData = {
    id: 'beat-milestone-lucario',
    kicker: 'Chapter 01 · Floccesy Ranch',
    badgeLabel: 'Story Beat',
    title: 'Herdier Rescue & Early Riolu Scouting',
    leadCopy:
      'Cornering the Plasma Grunt inside the back clearing of Floccesy Ranch yields TM21 Frustration and opens the northern grass patch where 5% Riolu spawns.',
    bodyCopy:
      'Friendship-evolving Riolu before Burgh or Elesa gives your squad an elite Steel/Fighting pivot with Aura Sphere and Force Palm.',
    artUrl: '/art/lucario.webp',
    artAlt: 'Lucario official Sugimori artwork',
    variant: 'milestone',
    rewardLabel: 'TM21 Frustration · Ranch Access',
    mapJumpLabel: 'Jump to Floccesy Ranch',
    mapJumpHref: '#floccesy-ranch',
    trackable: true,
  };

  const LEGENDARY_CREST: StoryBeatData = {
    id: 'beat-legendary-reshiram',
    kicker: 'Postgame · Dragonspiral Tower',
    badgeLabel: 'Legendary Crest',
    title: 'Awakening the Vast White Dragon',
    leadCopy:
      'Bringing the Light Stone received from N at the ruins of N Castle to the summit of Dragonspiral Tower summons Reshiram at Level 70 in a blazing crescendo.',
    bodyCopy:
      'Bring Dusk Balls, a False Swiper, and a Flash Fire or Thick Fat pivot to absorb Blue Flare while locking down the capture cleanly.',
    artUrl: '/art/reshiram.webp',
    artAlt: 'Reshiram official Sugimori artwork',
    variant: 'legendary',
    rewardLabel: 'Reshiram Lv 70 · Kyurem Fusion Unlock',
    mapJumpLabel: 'Dragonspiral Summit',
    mapJumpHref: '#dragonspiral-tower',
    trackable: true,
  };

  const CHAPTER_STOPS = [
    { code: '01', name: 'Plasma Frigate' },
    { code: '02', name: 'Colress', isBoss: true },
    { code: '03', name: 'Giant Chasm' },
    { code: '04', name: 'Ghetsis', isBoss: true },
    { code: '05', name: 'Victory Road' },
    { code: 'CHAMP', name: '★ Iris', isBoss: true },
  ];

  const LEGEND_TELEMETRY = [
    { value: 'LV 70', label: 'POSTGAME ENCOUNTER' },
    { value: '150 SPA', label: 'TURBOBLAZE BYPASS' },
    { value: '3× WEAK', label: 'GROUND · ROCK · DRAGON' },
    { value: 'RATE 3', label: 'DUSK BALL TARGET' },
  ];

  const ALL_BEATS: ReadonlyArray<StoryBeatData> = [CHAPTER_BANNER, STORY_BEAT, LEGENDARY_CREST];
</script>

<div data-no-translate class="mx-auto flex w-full max-w-4xl flex-col gap-5 text-foreground">
  <header class="flex flex-col gap-1 border-b border-border pb-3">
    <span class="text-2xs font-black tracking-widest uppercase text-primary">Editorial Narrative Blocks</span>
    <h1 class="m-0 text-2xl font-black tracking-tight text-foreground">
      Chapter Banner, Story Beat &amp; Legendary Crest
    </h1>
    <p class="m-0 text-xs text-muted-foreground">
      Floated shape-outside Sugimori artwork paired with CSS initial-letter drop caps and semantic surface framing.
    </p>
  </header>

  <div class="flex flex-col gap-4">
    {#each ALL_BEATS as beat (beat.id)}
      <StoryBeatCard
        beat={{ ...beat, checked: Boolean(checkedState[beat.id]) }}
        transitStops={beat.variant === 'chapter' ? CHAPTER_STOPS : undefined}
        telemetry={beat.variant === 'legendary' ? LEGEND_TELEMETRY : undefined}
        bleedLabel={beat.variant === 'legendary' ? 'RESHIRAM' : undefined}
        onCheckedChange={(id, next) => {
          checkedState[id] = next;
        }}
      />
    {/each}
  </div>
</div>
