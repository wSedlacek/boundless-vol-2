import './styles/01-base-topbar.css';
import './styles/02-walkthrough-dex.css';
import './styles/03-modals.css';
import './styles/04-atlas.css';
import './styles/05-school.css';
import './styles/06-dark.css';
import './styles/07-tracker-badges.css';
import './styles/08-mobile.css';
import './styles/12-skeletons.css';
import './styles/11-enhancements.css';
import './generated/ui-css.css';

import { mount } from 'svelte';
import App from './App.svelte';
import { ensureCoreLoaded, ensureDexIndexLoaded } from './lib/data';
import { ensureSpritePackLoaded, ensureMapLqipLoaded } from './lib/assets';

// Start loading core metadata, lightweight Pokédex index, 1-request binary sprite pack, and map LQIPs in parallel!
ensureCoreLoaded().catch(() => {});
ensureDexIndexLoaded().catch(() => {});
ensureSpritePackLoaded().catch(() => {});
ensureMapLqipLoaded().catch(() => {});

const appRoot = document.getElementById('app')!;
appRoot.textContent = '';
delete document.documentElement.dataset.ssrSkip;
delete document.documentElement.dataset.ssrHash;

mount(App, {
  target: appRoot,
});
