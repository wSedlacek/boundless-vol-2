<script lang="ts">
  import { Button } from '$lib/components/ui/button';
  import { onMount } from 'svelte';
  import { appState } from '../lib/state.svelte';
  import { getLang, onLangChange, t } from '../lib/i18n';
  import type { GuideLang } from '../lib/i18n';

  let lang = $state<GuideLang>(getLang());

  const w = () => window as any;

  // Footer is the single home for the guide’s About pages; every other page lives in the header / tab bar.
  function goView(view: 'methodology' | 'credits' | 'features', target?: string) {
    if (typeof w().setGuideView === 'function') {
      w().setGuideView(view, target);
    }
  }

  function prewarmMethodology() {
    if (typeof w().__bb2EnsureMethodology === 'function') {
      w()
        .__bb2EnsureMethodology()
        .catch?.(() => {});
    }
  }

  function prewarmCredits() {
    if (typeof w().__bb2EnsureCredits === 'function') {
      w()
        .__bb2EnsureCredits()
        .catch?.(() => {});
    }
  }

  function prewarmFeatures() {
    if (typeof w().__bb2EnsureFeatures === 'function') {
      w()
        .__bb2EnsureFeatures()
        .catch?.(() => {});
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
    <div class="ft-main grid grid-cols-[minmax(0,_1.35fr)_minmax(0,_1fr)] gap-y-7 gap-x-10 [align-items:start]">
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
        <p class="ft-desc m-0 max-w-[480px] text-[12.5px] leading-[1.55] text-slate-600">
          {lang ? t('footer.desc') : ''}
        </p>
        <div class="ft-chips" aria-label="Edition Highlights">
          <span
            class="ft-chip inline-flex items-center h-5.5 py-0 px-2 rounded-full text-[10.5px] font-bold tracking-[0.01em] bg-white text-slate-700 [border:1px_solid_#cbd5e1]"
          >
            {lang ? t('footer.chipRegions') : 'Unova + Johto'}
          </span>
          <span
            class="ft-chip inline-flex items-center h-5.5 py-0 px-2 rounded-full text-[10.5px] font-bold tracking-[0.01em] bg-white text-slate-700 [border:1px_solid_#cbd5e1]"
          >
            {lang ? t('footer.chipDex') : '1,372 Pokédex'}
          </span>
          <span
            class="ft-chip inline-flex items-center h-5.5 py-0 px-2 rounded-full text-[10.5px] font-bold tracking-[0.01em] bg-white text-slate-700 [border:1px_solid_#cbd5e1]"
          >
            {lang ? t('footer.chipPwa') : 'Offline PWA'}
          </span>
        </div>
      </div>
    </div>

    <div class="ft-disclaimer" role="note" aria-label="Fan Project Disclaimer">
      <span aria-hidden="true" class="ui-ic icon-[lucide--shield]"></span>
      <p>
        {lang
          ? t('footer.disclaimer')
          : 'Unofficial, non-commercial fan project  -  not affiliated with, endorsed by, or sponsored by Pokémon, Nintendo, Game Freak, or Creatures Inc.'}
      </p>
    </div>

    <div class="ft-bottom">
      <span class="ft-colophon">{lang ? t('footer.colophon') : ''}</span>
      <div class="ft-bottom-right">
        <Button
          variant="ghost"
          size="auto"
          type="button"
          class={['ft-inline-link', { 'is-active': appState.view === 'features' }]}
          onmouseenter={prewarmFeatures}
          ontouchstart={prewarmFeatures}
          onclick={() => goView('features')}
        >
          {lang ? t('nav.features') : 'Features'}
        </Button>
        <span class="ft-sep" aria-hidden="true">·</span>
        <Button
          variant="ghost"
          size="auto"
          type="button"
          class={['ft-inline-link', { 'is-active': appState.view === 'methodology' }]}
          onmouseenter={prewarmMethodology}
          ontouchstart={prewarmMethodology}
          onclick={() => goView('methodology')}
        >
          {lang ? t('nav.methodology') : 'Methodology'}
        </Button>
        <span class="ft-sep" aria-hidden="true">·</span>
        <Button
          variant="ghost"
          size="auto"
          type="button"
          class={['ft-inline-link', { 'is-active': appState.view === 'credits' }]}
          onmouseenter={prewarmCredits}
          ontouchstart={prewarmCredits}
          onclick={() => goView('credits')}
        >
          {lang ? t('nav.credits') : 'Credits & Sources'}
        </Button>
        <span class="ft-sep" aria-hidden="true">·</span>
        <span class="ft-domain">boundless.pokebw.dev</span>
      </div>
    </div>
  </div>
</footer>
