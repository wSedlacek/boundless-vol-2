import type { Meta, StoryObj } from '@storybook/svelte-vite';
import TrackerCheckboxShowcase from './TrackerCheckboxShowcase.svelte';

const meta: Meta<typeof TrackerCheckboxShowcase> = {
  title: 'Guide/TrackerCheckbox',
  component: TrackerCheckboxShowcase,
  parameters: {
    layout: 'padded',
  },
};

export default meta;
type Story = StoryObj<typeof meta>;

export const StatesAndSpringDemo: Story = {};
