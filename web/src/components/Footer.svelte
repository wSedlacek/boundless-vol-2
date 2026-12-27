<script lang="ts">
  import { guideWindow } from '$lib/guide/guide-window';
  import UiIcon from '$lib/components/layout/UiIcon.svelte';
  import { Button } from '$lib/components/ui/button';
  import { Separator } from '$lib/components/ui/separator';
  import { Link } from '$lib/components/ui-extras/link/index.js';
  import { appState } from '../lib/state.svelte';
  import { getLang, t } from '../lib/i18n';

  const lang = $derived(getLang());

  function goView(view: 'methodology' | 'credits' | 'features' | 'report-bug', target?: string) {
    guideWindow().setGuideView?.(view, target);
  }

  function prewarmMethodology() {
    if (guideWindow().__bb2EnsureMethodology) {
      guideWindow()
        .__bb2EnsureMethodology?.()
        .catch(() => {});
    }
  }

  function prewarmCredits() {
    if (guideWindow().__bb2EnsureCredits) {
      guideWindow()
        .__bb2EnsureCredits?.()
        .catch(() => {});
    }
  }
</script>

<footer class="footer ft-compact" aria-label="Guide Footer" data-lang={lang} data-no-translate>
  <div class="ft-inner">
    <div class="ft-main grid grid-cols-[minmax(0,_1.35fr)_minmax(0,_1fr)] gap-y-7 gap-x-10 [align-items:start]">
      <div class="ft-brand-col">
        <div class="ft-brand-head">
          <span class="ft-brand-mark" aria-hidden="true">
            <svg class="ui-ic" aria-hidden="true"><use href="#ic-brand" /></svg>
          </span>
          <div class="ft-brand-titles">
            <span class="ft-kicker">
              {appState.edition === 'vol3'
                ? 'Pokémon Boundless Black & White 2 Vol. III'
                : 'Pokémon Boundless Black 2 Vol. II'}
            </span>
            <strong class="ft-title">{t('footer.title')}</strong>
          </div>
        </div>
        <p class="ft-desc m-0 max-w-[480px] text-xs leading-relaxed text-muted-foreground">
          {t('footer.desc')}
        </p>
        <div class="ft-chips" aria-label="Edition Highlights">
          <span
            class="ft-chip inline-flex items-center h-5.5 py-0 px-2 rounded-[4px] font-mono text-[10px] font-bold uppercase tracking-[0.06em] bg-card text-muted-foreground border border-border"
          >
            {t('footer.chipRegions')}
          </span>
          <span
            class="ft-chip inline-flex items-center h-5.5 py-0 px-2 rounded-[4px] font-mono text-[10px] font-bold uppercase tracking-[0.06em] bg-card text-muted-foreground border border-border"
          >
            {t('footer.chipDex')}
          </span>
          <span
            class="ft-chip inline-flex items-center h-5.5 py-0 px-2 rounded-[4px] font-mono text-[10px] font-bold uppercase tracking-[0.06em] bg-card text-muted-foreground border border-border"
          >
            {t('footer.chipPwa')}
          </span>
        </div>
      </div>
    </div>

    <div class="ft-disclaimer" role="note" aria-label="Fan Project Disclaimer">
      <UiIcon icon="icon-[lucide--shield]" />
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
          aria-current={appState.view === 'features' ? 'page' : undefined}
          onclick={() => goView('features')}
        >
          {t('nav.features')}
        </Button>
        <Separator orientation="vertical" class="ft-sep h-3.5" />
        <Button
          variant="ghost"
          size="auto"
          type="button"
          class={['ft-inline-link', { 'is-active': appState.view === 'methodology' }]}
          aria-current={appState.view === 'methodology' ? 'page' : undefined}
          onmouseenter={prewarmMethodology}
          ontouchstart={prewarmMethodology}
          onclick={() => goView('methodology')}
        >
          {t('nav.methodology')}
        </Button>
        <Separator orientation="vertical" class="ft-sep h-3.5" />
        <Button
          variant="ghost"
          size="auto"
          type="button"
          class={['ft-inline-link', { 'is-active': appState.view === 'credits' }]}
          aria-current={appState.view === 'credits' ? 'page' : undefined}
          onmouseenter={prewarmCredits}
          ontouchstart={prewarmCredits}
          onclick={() => goView('credits')}
        >
          {t('nav.credits')}
        </Button>
        <Separator orientation="vertical" class="ft-sep h-3.5" />
        <Button
          variant="ghost"
          size="auto"
          type="button"
          class={['ft-inline-link', { 'is-active': appState.view === 'report-bug' }]}
          aria-current={appState.view === 'report-bug' ? 'page' : undefined}
          onclick={() => goView('report-bug')}
        >
          {t('bug.title')}
        </Button>
        <Separator orientation="vertical" class="ft-sep h-3.5" />
        <Link href="https://vol2.pokebw.dev" tone="muted" underline="hover" class="ft-domain text-xs">
          vol2.pokebw.dev
        </Link>
      </div>
    </div>
  </div>
</footer>
