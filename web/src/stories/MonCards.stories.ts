import type { Meta, StoryObj } from '@storybook/svelte-vite';
import MonCardsShowcase from './MonCardsShowcase.svelte';

const meta: Meta<typeof MonCardsShowcase> = {
  title: 'Guide/Mon Cards (3-Tier Hierarchy)',
  component: MonCardsShowcase,
  parameters: {
    layout: 'padded',
  },
};

export default meta;
type Story = StoryObj<typeof meta>;

export const AllThreeTiers: Story = {};
