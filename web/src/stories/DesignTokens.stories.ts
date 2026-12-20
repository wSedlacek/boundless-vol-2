import type { Meta, StoryObj } from '@storybook/svelte-vite';
import DesignTokensShowcase from './DesignTokensShowcase.svelte';

const meta: Meta<typeof DesignTokensShowcase> = {
  title: 'Foundation/Design Tokens',
  component: DesignTokensShowcase,
  parameters: {
    layout: 'padded',
  },
};

export default meta;
type Story = StoryObj<typeof meta>;

export const PaletteAndScale: Story = {};
