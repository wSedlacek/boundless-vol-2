import type { Meta, StoryObj } from '@storybook/svelte-vite';
import GuidePiecesShowcase from './GuidePiecesShowcase.svelte';
const meta: Meta<typeof GuidePiecesShowcase> = { title: 'Guide/Pieces', component: GuidePiecesShowcase };
export default meta;
export const Pieces: StoryObj<typeof meta> = {};
