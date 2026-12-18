<script lang="ts">
  import { Button } from '$lib/components/ui/button';
  import { appState } from '../lib/state.svelte';
  import { getLang, t } from '../lib/i18n';

  const lang = $derived(getLang());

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
            <strong class="ft-title">{t('footer.title')}</strong>
          </div>
        </div>
        <p class="ft-desc m-0 max-w-[480px] text-[12.5px] leading-[1.55] text-slate-600">
          {t('footer.desc')}
        </p>
        <div class="ft-chips" aria-label="Edition Highlights">
          <span
            class="ft-chip inline-flex items-center h-5.5 py-0 px-2 rounded-full text-[10.5px] font-bold tracking-[0.01em] bg-white text-slate-700 [border:1px_solid_#cbd5e1]"
          >
            {t('footer.chipRegions')}
          </span>
          <span
            class="ft-chip inline-flex items-center h-5.5 py-0 px-2 rounded-full text-[10.5px] font-bold tracking-[0.01em] bg-white text-slate-700 [border:1px_solid_#cbd5e1]"
          >
            {t('footer.chipDex')}
          </span>
          <span
            class="ft-chip inline-flex items-center h-5.5 py-0 px-2 rounded-full text-[10.5px] font-bold tracking-[0.01em] bg-white text-slate-700 [border:1px_solid_#cbd5e1]"
          >
            {t('footer.chipPwa')}
          </span>
        </div>
      </div>
    </div>

    <div class="ft-disclaimer" role="note" aria-label="Fan Project Disclaimer">
      <span aria-hidden="true" class="ui-ic icon-[lucide--shield]"></span>
      <p>
        {t('footer.disclaimer')}
      </p>
    </div>

    <div class="ft-bottom">
      <span class="ft-colophon">{t('footer.colophon')}</span>
      <div class="ft-bottom-right">
        <Button
          variant="ghost"
          size="auto"
          type="button"
          class={['ft-inline-link', { 'is-active': appState.view === 'features' }]}
          onclick={() => goView('features')}
        >
          {t('nav.features')}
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
          {t('nav.credits')}
        </Button>
        <span class="ft-sep" aria-hidden="true">·</span>
        <span class="ft-domain">boundless.pokebw.dev</span>
      </div>
    </div>
  </div>
</footer>
