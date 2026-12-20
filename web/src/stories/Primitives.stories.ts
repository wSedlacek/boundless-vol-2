import type { Meta, StoryObj } from '@storybook/svelte-vite';
import PrimitivesShowcase from './PrimitivesShowcase.svelte';

const meta: Meta<typeof PrimitivesShowcase> = {
  title: 'Foundation/Primitives & Extras',
  component: PrimitivesShowcase,
  parameters: {
    layout: 'padded',
  },
};

export default meta;
type Story = StoryObj<typeof meta>;

export const Gallery: Story = {};
