import type { Meta, StoryObj } from '@storybook/svelte-vite';
import DirectoryShowcase from './DirectoryShowcase.svelte';
const meta: Meta<typeof DirectoryShowcase> = { title: 'Guide/Directory', component: DirectoryShowcase };
export default meta;
export const Pages: StoryObj<typeof meta> = {};
