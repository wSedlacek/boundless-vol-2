import type { Meta, StoryObj } from '@storybook/svelte-vite';
import GuideToolsShowcase from './GuideToolsShowcase.svelte';
const meta: Meta<typeof GuideToolsShowcase> = { title: 'Guide/Tools', component: GuideToolsShowcase };
export default meta;
export const Controls: StoryObj<typeof meta> = {};
