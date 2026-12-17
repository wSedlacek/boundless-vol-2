<script lang="ts">
  import { onMount } from 'svelte';
  import { appState } from '../lib/state.svelte';
  import { getLang, onLangChange, t, type GuideLang } from '../lib/i18n';

  let lang = $state<GuideLang>(getLang());

  const w = () => window as any;

  // Footer is the single home for Features + Credits; every other page lives in the header / tab bar.
  function goView(view: 'credits' | 'features', target?: string) {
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



  onMount(() => {
    lang = getLang();
    return onLangChange((next) => {
      lang = next;
    });
  });
</script>

<footer class="footer ft-compact" aria-label="Guide Footer" data-lang={lang} data-no-translate>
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
