import type { Meta, StoryObj } from '@storybook/svelte-vite';
import { RivalSpread } from '$lib/components/guide/index.js';
import type { RivalSpreadData } from '$lib/components/guide/index.js';

const HUGH_ASPERTIA_SHOWDOWN: RivalSpreadData = {
  id: 'story-rival-hugh-1',
  showdownCode: 'RIVAL SHOWDOWN № 01',
  locationLabel: 'ASPERTIA LOOKOUT · LV 5',
  rivalName: 'Hugh #1',
  rivalBleed: 'HUGH',
  rivalArtUrl: '/art/trainers/hugh.webp',
  teamSizeLabel: '1 POKÉMON',
  narrative:
    "Bianca barely finishes handing you your Poké Ball before Hugh demands a mirror test on Aspertia's overlook. Neither starter has STAB yet: this duel is pure Tackle math.",
  defaultStarter: 'tepig',
  branches: {
    snivy: {
      starter: 'snivy',
      starterName: 'Snivy',
      starterType: 'Grass',
      starterColor: '#4ade80',
      starterArtUrl: '/art/snivy.webp',
      counterLabel: 'FIRE 2×',
      counterColor: '#fb923c',
      opponentName: 'Tepig',
      opponentSubtitle: 'TEPIG · LV 5 · BLAZE',
      opponentArtUrl: '/art/tepig.webp',
      leadTitle: 'Tepig · Lv 5',
      leadSub: 'Fire · Blaze',
      movesetTitle: 'Tackle (40) · Tail Whip',
      movesetSub: 'No Fire STAB at Lv 5',
      winConditionTitle: 'Outspeed & Spam Tackle',
      winConditionSub: 'Snivy moves first every turn',
    },
    tepig: {
      starter: 'tepig',
      starterName: 'Tepig',
      starterType: 'Fire',
      starterColor: '#fb923c',
      starterArtUrl: '/art/tepig.webp',
      counterLabel: 'WATER 2×',
      counterColor: '#60a5fa',
      opponentName: 'Oshawott',
      opponentSubtitle: 'OSHAWOTT · LV 5 · TORRENT',
      opponentArtUrl: '/art/oshawott.webp',
      leadTitle: 'Oshawott · Lv 5',
      leadSub: 'Water · Torrent',
      movesetTitle: 'Tackle (40) · Tail Whip',
      movesetSub: 'No Water STAB at Lv 5',
      winConditionTitle: 'Spam Tackle · 4HKO',
      winConditionSub: 'Hugh heals once below 50% HP',
    },
    oshawott: {
      starter: 'oshawott',
      starterName: 'Oshawott',
      starterType: 'Water',
      starterColor: '#60a5fa',
      starterArtUrl: '/art/oshawott.webp',
      counterLabel: 'GRASS 2×',
      counterColor: '#4ade80',
      opponentName: 'Snivy',
      opponentSubtitle: 'SNIVY · LV 5 · OVERGROW',
      opponentArtUrl: '/art/snivy.webp',
      leadTitle: 'Snivy · Lv 5',
      leadSub: 'Grass · Overgrow',
      movesetTitle: 'Tackle (40) · Leer',
      movesetSub: 'No Grass STAB at Lv 5',
      winConditionTitle: 'Trade Tackle · Watch Leer',
      winConditionSub: 'Snivy outspeeds; heal at 50%',
    },
  },
};

const meta = {
  title: 'Guide/RivalSpread',
  component: RivalSpread,
  parameters: {
    layout: 'padded',
  },
} satisfies Meta<typeof RivalSpread>;

export default meta;
type Story = StoryObj<typeof meta>;

export const HughAspertiaShowdown: Story = {
  args: {
    spread: HUGH_ASPERTIA_SHOWDOWN,
  },
};
