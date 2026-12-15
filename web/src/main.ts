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
import { ensureCoreLoaded } from './lib/data';

// Start loading core metadata immediately in parallel with Svelte mount
ensureCoreLoaded().catch(() => {});

const appRoot = document.getElementById('app')!;
appRoot.textContent = '';
delete document.documentElement.dataset.ssrSkip;

mount(App, {
  target: appRoot,
});
