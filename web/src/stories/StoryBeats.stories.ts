import type { Meta, StoryObj } from '@storybook/svelte-vite';
import StoryBeatsShowcase from './StoryBeatsShowcase.svelte';

const meta: Meta<typeof StoryBeatsShowcase> = {
  title: 'Guide/Story Beats & Banners',
  component: StoryBeatsShowcase,
  parameters: {
    layout: 'padded',
  },
};

export default meta;
type Story = StoryObj<typeof meta>;

export const EditorialNarrativeCards: Story = {};
