import type { Meta, StoryObj } from '@storybook/svelte-vite';
import ProgressShowcase from './ProgressShowcase.svelte';

const meta: Meta<typeof ProgressShowcase> = { title: 'Guide/Progress', component: ProgressShowcase };
export default meta;
export const ZoneExplorer: StoryObj<typeof meta> = {};
