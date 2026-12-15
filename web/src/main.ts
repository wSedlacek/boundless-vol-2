import './styles/01-base-topbar.css';
import './styles/02-walkthrough-dex.css';
import './styles/03-modals.css';
import './styles/04-atlas.css';
import './styles/05-school.css';
import './styles/06-dark.css';
import './styles/07-tracker-badges.css';
import './styles/08-mobile.css';
import './generated/ui-css.css';

import { mount } from 'svelte';
import App from './App.svelte';
import { META } from './lib/assets';
import { ensureCoreLoaded, fetchChunk } from './lib/data';

// Kick off critical parallel downloads immediately before component mount
fetchChunk(META.chunks.guideIntro).catch(() => {});
ensureCoreLoaded().catch(() => {});

mount(App, {
  target: document.getElementById('app')!,
});
