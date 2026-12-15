<script lang="ts">
  import { onMount } from 'svelte';
  import { appState } from '../lib/state.svelte';
  import { getLang, onLangChange, t, type GuideLang } from '../lib/i18n';

  let lang = $state<GuideLang>(getLang());

  const w = () => window as any;

  function goView(view: 'guide' | 'ref' | 'dex' | 'profile' | 'patcher', target?: string) {
    if (typeof w().setGuideView === 'function') {
      w().setGuideView(view, target);
    }
  }

  function jumpRef(anchor: string) {
    if (typeof w().jumpToGuideAnchor === 'function') {
      w().jumpToGuideAnchor(anchor);
    } else {
      goView('ref', anchor);
    }
  }

  function openWorldMap() {
    if (typeof w().openWorldMapModal === 'function') {
      w().openWorldMapModal();
    }
  }

  onMount(() => {
    lang = getLang();
    return onLangChange((next) => {
      lang = next;
    });
  });
</script>

<footer class="footer" aria-label="Guide Footer" data-lang={lang} data-no-translate>
  <div class="ft-inner">
    <div class="ft-main">
      <div class="ft-brand-col">
        <div class="ft-brand-head">
          <span class="ft-brand-mark" aria-hidden="true">
            <svg class="ui-ic"><use href="#ic-brand" /></svg>
          </span>
          <div class="ft-brand-titles">
            <span class="ft-kicker">Pokémon Boundless Black 2 Redux</span>
            <strong class="ft-title">{lang ? t('footer.title') : 'Strategy Guide & National Pokédex'}</strong>
          </div>
        </div>
        <p class="ft-desc">{lang ? t('footer.desc') : ''}</p>
        <div class="ft-chips" aria-label="Edition Highlights">
          <span class="ft-chip">{lang ? t('footer.chipRegions') : 'Unova + Johto'}</span>
          <span class="ft-chip">{lang ? t('footer.chipDex') : '1,372 Pokédex'}</span>
          <span class="ft-chip">{lang ? t('footer.chipPwa') : 'Offline PWA'}</span>
        </div>
      </div>

      <nav class="ft-nav" aria-label="Footer Quick Navigation">
        <div class="ft-nav-col">
          <div class="ft-nav-hdr">{lang ? t('footer.explore') : 'Explore'}</div>
          <button
            type="button"
            class="ft-link"
            class:is-active={appState.view === 'guide'}
            onclick={() => goView('guide', 'top')}
          >
            <svg class="ui-ic" aria-hidden="true"><use href="#ic-compass" /></svg>
            <span>{lang ? t('nav.walkthrough') : 'Walkthrough'}</span>
          </button>
          <button
            type="button"
            class="ft-link"
            class:is-active={appState.view === 'ref'}
            onclick={() => goView('ref')}
          >
            <svg class="ui-ic" aria-hidden="true"><use href="#ic-book" /></svg>
            <span>{lang ? t('nav.reference') : 'Reference'}</span>
          </button>
          <button
            type="button"
            class="ft-link"
            class:is-active={appState.view === 'dex'}
            onclick={() => goView('dex')}
          >
            <svg class="ui-ic" aria-hidden="true"><use href="#ic-pokeball" /></svg>
            <span>{lang ? t('nav.pokedex') : 'Pokédex'}</span>
          </button>
          <button type="button" class="ft-link" onclick={openWorldMap}>
            <svg class="ui-ic" aria-hidden="true"><use href="#ic-map" /></svg>
            <span>{lang ? t('nav.worldMap') : 'World Map'}</span>
          </button>
        </div>

        <div class="ft-nav-col">
          <div class="ft-nav-hdr">{lang ? t('footer.companion') : 'Companion'}</div>
          <button
            type="button"
            class="ft-link"
            class:is-active={appState.view === 'profile'}
            onclick={() => goView('profile')}
          >
            <svg class="ui-ic" aria-hidden="true"><use href="#ic-signal" /></svg>
            <span>{lang ? t('nav.profile') : 'Profile'}</span>
          </button>
          <button
            type="button"
            class="ft-link"
            class:is-active={appState.view === 'patcher'}
            onclick={() => goView('patcher')}
          >
            <svg class="ui-ic" aria-hidden="true"><use href="#ic-install" /></svg>
            <span>{lang ? t('nav.patcher') : '3DS Patcher'}</span>
          </button>
          <button type="button" class="ft-link" onclick={() => jumpRef('app-tutors')}>
            <svg class="ui-ic" aria-hidden="true"><use href="#ic-school" /></svg>
            <span>{lang ? t('nav.tutors') : 'Tutors'}</span>
          </button>
          <button type="button" class="ft-link" onclick={() => jumpRef('app-facilities')}>
            <svg class="ui-ic" aria-hidden="true"><use href="#ic-trophy" /></svg>
            <span>{lang ? t('nav.facilities') : 'Facilities'}</span>
          </button>
        </div>
      </nav>
    </div>

    <div class="ft-bottom">
      <span class="ft-colophon">{lang ? t('footer.colophon') : ''}</span>
      <span class="ft-domain">boundless.pokebw.dev</span>
    </div>
  </div>
</footer>
