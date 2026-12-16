<script lang="ts">
  import { onMount } from 'svelte';
  import { appState } from '../lib/state.svelte';
  import { getLang, onLangChange, t, type GuideLang } from '../lib/i18n';

  let lang = $state<GuideLang>(getLang());

  const w = () => window as any;

  function goView(view: 'guide' | 'ref' | 'dex' | 'profile' | 'patcher' | 'credits' | 'features', target?: string) {
    if (typeof w().setGuideView === 'function') {
      w().setGuideView(view, target);
    }
  }

  function prewarmCredits() {
    if (typeof w().__bb2EnsureCredits === 'function') {
      w().__bb2EnsureCredits().catch?.(() => {});
    }
  }

  function prewarmFeatures() {
    if (typeof w().__bb2EnsureFeatures === 'function') {
      w().__bb2EnsureFeatures().catch?.(() => {});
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
          <button
            type="button"
            class="ft-link"
            id="ft-features-link"
            class:is-active={appState.view === 'features'}
            onmouseenter={prewarmFeatures}
            ontouchstart={prewarmFeatures}
            onclick={() => goView('features')}
          >
            <svg class="ui-ic" aria-hidden="true"><use href="#ic-sparkle" /></svg>
            <span>{lang ? t('nav.features') : 'Features'}</span>
          </button>
          <button
            type="button"
            class="ft-link"
            id="ft-credits-link"
            class:is-active={appState.view === 'credits'}
            onmouseenter={prewarmCredits}
            ontouchstart={prewarmCredits}
            onclick={() => goView('credits')}
          >
            <svg class="ui-ic" aria-hidden="true"><use href="#ic-ribbon" /></svg>
            <span>{lang ? t('nav.credits') : 'Credits & Sources'}</span>
          </button>
        </div>

        <div class="ft-nav-col">
          <div class="ft-nav-hdr">{lang ? t('footer.companion') : 'Companion'}</div>
          <button
            type="button"
            class="ft-link"
            class:is-active={appState.view === 'profile' && appState.activeToolPage === 'sync'}
            onclick={() => goView('profile', 'vol-sync')}
          >
            <svg class="ui-ic" aria-hidden="true"><use href="#ic-signal" /></svg>
            <span>Trainer Profile</span>
          </button>
          <button
            type="button"
            class="ft-link"
            class:is-active={appState.view === 'profile' && appState.activeToolPage === 'calc'}
            onclick={() => goView('profile', 'tool-calc')}
          >
            <svg class="ui-ic" aria-hidden="true"><use href="#ic-swords" /></svg>
            <span>Damage Calc</span>
          </button>
          <button
            type="button"
            class="ft-link"
            class:is-active={appState.view === 'profile' && appState.activeToolPage === 'unova'}
            onclick={() => goView('profile', 'tool-unova')}
          >
            <svg class="ui-ic" aria-hidden="true"><use href="#ic-globe" /></svg>
            <span>Unova Connect</span>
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
          <button type="button" class="ft-link" onclick={() => jumpRef('type-chart-sec')}>
            <svg class="ui-ic" aria-hidden="true"><use href="#ic-swords" /></svg>
            <span>18×18 Type Chart</span>
          </button>
        </div>
      </nav>
    </div>

    <div class="ft-disclaimer" role="note" aria-label="Fan Project Disclaimer">
      <svg class="ui-ic" aria-hidden="true"><use href="#ic-shield" /></svg>
      <p>{lang ? t('footer.disclaimer') : 'Unofficial, non-commercial fan project — not affiliated with, endorsed by, or sponsored by Pokémon, Nintendo, Game Freak, or Creatures Inc.'}</p>
    </div>

    <div class="ft-bottom">
      <span class="ft-colophon">{lang ? t('footer.colophon') : ''}</span>
      <div class="ft-bottom-right">
        <button
          type="button"
          class="ft-inline-link"
          class:is-active={appState.view === 'features'}
          onmouseenter={prewarmFeatures}
          ontouchstart={prewarmFeatures}
          onclick={() => goView('features')}
        >
          {lang ? t('nav.features') : 'Features'}
        </button>
        <span class="ft-sep" aria-hidden="true">·</span>
        <button
          type="button"
          class="ft-inline-link"
          class:is-active={appState.view === 'credits'}
          onmouseenter={prewarmCredits}
          ontouchstart={prewarmCredits}
          onclick={() => goView('credits')}
        >
          {lang ? t('nav.credits') : 'Credits & Sources'}
        </button>
        <span class="ft-sep" aria-hidden="true">·</span>
        <span class="ft-domain">boundless.pokebw.dev</span>
      </div>
    </div>
  </div>
</footer>
