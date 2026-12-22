import type { Meta, StoryObj } from '@storybook/svelte-vite';
import SharedControlsShowcase from './SharedControlsShowcase.svelte';
const meta: Meta<typeof SharedControlsShowcase> = { title: 'Guide/Shared controls', component: SharedControlsShowcase };
export default meta;
export const Controls: StoryObj<typeof meta> = {};
