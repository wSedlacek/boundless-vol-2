<script lang="ts">
  import { onMount } from 'svelte';
  import '../styles/14-features.css';
  import { FEATURE_GROUPS, FEATURES_START_NOTE } from '../lib/features-data';
  import { getLang, onLangChange, t, type GuideLang } from '../lib/i18n';

  let lang = $state<GuideLang>(getLang());
  let activeAnchor = $state<string>('features-enhanced');
  let railEl = $state<HTMLElement | null>(null);

  const w = () => window as any;

  const JUMP_ITEMS = FEATURE_GROUPS.map((g) => ({
    anchor: g.anchor,
    label: g.shortTitle,
    iconId: g.iconId,
    count: g.entries.length,
  }));

  const enhancedCount = FEATURE_GROUPS.find((g) => g.id === 'enhanced')?.entries.length ?? 0;
  const reduxCount = FEATURE_GROUPS.find((g) => g.id === 'redux')?.entries.length ?? 0;
  const n3dsCount = FEATURE_GROUPS.find((g) => g.id === '3ds')?.entries.length ?? 0;
  const totalFeatures = enhancedCount + reduxCount + n3dsCount;

  function jumpToGroup(anchor: string) {
    activeAnchor = anchor;
    const el = document.getElementById(anchor);
    if (!el) return;
    if (typeof w().scrollToAnchor === 'function') {
      w().scrollToAnchor(anchor, { behavior: 'smooth', centerIfSmall: false, updateHash: false });
    } else {
      el.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  }

  function followGuideLink(href: string) {
    const id = href.replace(/^#/, '');
    if (typeof w().jumpToGuideAnchor === 'function') {
      w().jumpToGuideAnchor(id);
    } else if (typeof w().setGuideView === 'function') {
      if (id === 'view-guide' || id === 'top') w().setGuideView('guide', 'top');
      else if (id === 'vol-patcher' || id === 'view-patcher') w().setGuideView('patcher');
      else if (id === 'vol-credits' || id === 'view-credits' || id.startsWith('credits-')) w().setGuideView('credits', id.startsWith('credits-') ? id : '');
      else if (id === 'vol-features' || id === 'view-features' || id.startsWith('features-')) {
        w().setGuideView('features', id.startsWith('features-') ? id : '');
      } else if (id === 'vol-sync' || id === 'vol-profile' || id.startsWith('tool-')) w().setGuideView('profile', id);
      else if (id === 'vol-ref' || id === 'controls-options' || id === 'trainers-school' || id.startsWith('app-')) {
        w().setGuideView('ref', id === 'vol-ref' ? '' : id);
      } else {
        w().setGuideView('guide', id);
      }
    }
  }

  $effect(() => {
    const anchor = activeAnchor;
    if (!railEl) return;
    const pill = railEl.querySelector<HTMLElement>(`[data-jump="${anchor}"]`);
    if (!pill || railEl.scrollWidth <= railEl.clientWidth) return;
    const target = pill.offsetLeft - (railEl.clientWidth - pill.offsetWidth) / 2;
    railEl.scrollTo({ left: Math.max(0, target), behavior: 'smooth' });
  });

  onMount(() => {
    lang = getLang();
    const offLang = onLangChange((next) => {
      lang = next;
    });

    const targets = JUMP_ITEMS.map((it) => document.getElementById(it.anchor)).filter(Boolean) as HTMLElement[];
    const visible = new Map<string, number>();
    const io = new IntersectionObserver(
      (entries) => {
        for (const e of entries) {
          if (e.isIntersecting) visible.set(e.target.id, e.boundingClientRect.top);
          else visible.delete(e.target.id);
        }
        let best = '';
        let bestTop = Infinity;
        for (const [id, top] of visible) {
          if (top < bestTop) {
            bestTop = top;
            best = id;
          }
        }
        if (best) activeAnchor = best;
      },
      { rootMargin: '-140px 0px -55% 0px', threshold: 0 }
    );
    targets.forEach((el) => io.observe(el));

    return () => {
      offLang();
      io.disconnect();
    };
  });
</script>

<section id="vol-features" class="feat-wrap" aria-label="Boundless Black 2 Redux Features" data-lang={lang}>
  <header class="feat-top-hdr">
    <div class="feat-kicker" data-no-translate>
      {lang ? t('features.kicker') : 'Boundless Black 2 Redux · What’s Included'}
    </div>
    <h1 class="feat-title" data-no-translate>
      {lang ? t('features.title') : 'Enhanced, Redux & New 3DS Features'}
    </h1>
    <p class="feat-sub">
      <b>Enhanced</b> for UI polish and QoL on the vanilla Boundless curve;
      <b>Redux</b> for difficulty and the balance overhaul (new save);
      <b>New 3DS</b> for widescreen, 60 FPS, stereo 3D, and HOME Menu CIA presentation.
    </p>
    <p class="feat-meta">
      <span>{enhancedCount} Enhanced</span>
      <span class="feat-meta-dot" aria-hidden="true">·</span>
      <span>{reduxCount} Redux</span>
      <span class="feat-meta-dot" aria-hidden="true">·</span>
      <span>{n3dsCount} New 3DS</span>
      <span class="feat-meta-dot" aria-hidden="true">·</span>
      <span>{totalFeatures} feature cards</span>
    </p>
  </header>

  <nav class="feat-jump" aria-label="Features Sections">
    <div class="feat-jump-rail" bind:this={railEl}>
      {#each JUMP_ITEMS as item}
        <button
          type="button"
          class="feat-jump-pill"
          class:is-active={activeAnchor === item.anchor}
          aria-current={activeAnchor === item.anchor ? 'true' : undefined}
          data-jump={item.anchor}
          onclick={() => jumpToGroup(item.anchor)}
        >
          <svg class="ui-ic" aria-hidden="true"><use href={`#ic-${item.iconId}`} /></svg>
          <span>{item.label}</span>
          {#if item.count}
            <span class="feat-jump-cnt">{item.count}</span>
          {/if}
        </button>
      {/each}
    </div>
  </nav>

  <article id="features-start" class="feat-note-card" aria-labelledby="feat-start-heading">
    <div class="feat-note-head">
      <span class="feat-note-icon" aria-hidden="true">
        <svg class="ui-ic"><use href="#ic-warn" /></svg>
      </span>
      <div>
        <div class="feat-note-kicker">Before You Patch</div>
        <h2 id="feat-start-heading" class="feat-note-title">{FEATURES_START_NOTE.headline}</h2>
      </div>
    </div>

    <div class="feat-note-body">
      <p class="feat-note-lead">{FEATURES_START_NOTE.summary}</p>
      <p>{FEATURES_START_NOTE.layers}</p>
    </div>

    <div class="feat-project-bar">
      <div class="feat-maintainer">
        <span class="feat-meta-lbl">Deep dives</span>
        <strong>Controls · Difficulty · Reference appendices</strong>
      </div>
      <div class="feat-repo-links">
        <button type="button" class="feat-more" onclick={() => followGuideLink('controls-options')}>
          Controls &amp; Options
          <span aria-hidden="true">→</span>
        </button>
        <button type="button" class="feat-more" onclick={() => followGuideLink('vol-patcher')}>
          3DS Patcher
          <span aria-hidden="true">→</span>
        </button>
      </div>
    </div>
  </article>

  {#each FEATURE_GROUPS as group}
    <section id={group.anchor} class={`feat-section tone-${group.tone}`} aria-labelledby={`feat-hdr-${group.id}`}>
      <header class="feat-sec-hdr">
        <span class="feat-sec-icon" aria-hidden="true">
          <svg class="ui-ic"><use href={`#ic-${group.iconId}`} /></svg>
        </span>
        <div class="feat-sec-copy">
          <div class="feat-sec-kicker">{group.kicker}</div>
          <h2 id={`feat-hdr-${group.id}`} class="feat-sec-title">{group.title}</h2>
          <p class="feat-sec-intro">{group.intro}</p>
        </div>
      </header>

      <div class="feat-grid">
        {#each group.entries as entry}
          <article class="feat-card" data-feature-id={entry.id}>
            <header class="feat-card-hd">
              <h3 class="feat-card-name">{entry.name}</h3>
              {#if entry.badge}
                <span class="feat-card-where">{entry.badge}</span>
              {/if}
            </header>

            <p class="feat-card-lead">{entry.blurb}</p>
            <p class="feat-card-desc">{entry.details}</p>

            {#if entry.highlights && entry.highlights.length > 0}
              <dl class="feat-roster">
                {#each entry.highlights as row}
                  <div class="feat-roster-row">
                    <dt>{row.label}</dt>
                    <dd>{row.value}</dd>
                  </div>
                {/each}
              </dl>
            {/if}

            {#if (entry.tags && entry.tags.length > 0) || entry.guideHref}
              <footer class="feat-card-foot">
                {#if entry.tags && entry.tags.length > 0}
                  <div class="feat-tags">
                    {#each entry.tags as tag}
                      <span class="feat-tag">{tag}</span>
                    {/each}
                  </div>
                {/if}
                {#if entry.guideHref}
                  <button type="button" class="feat-more" onclick={() => followGuideLink(entry.guideHref!)}>
                    {entry.guideLabel || 'Open in guide'}
                    <span aria-hidden="true">→</span>
                  </button>
                {/if}
              </footer>
            {/if}
          </article>
        {/each}
      </div>
    </section>
  {/each}

  <aside class="feat-closing-note" aria-label="Further reading">
    <p>
      <strong>Want the full tables?</strong>
      Species, moves, wild rates, mart inventories, and boss ladders live in the Reference appendices and the
      <a href="https://github.com/wSedlacek/bw2-boundless/tree/main/docs/redux" target="_blank" rel="noopener noreferrer">docs/redux</a>
      player hub. Credits for every upstream patch are on the
      <button type="button" class="feat-inline-link" onclick={() => followGuideLink('vol-credits')}>Credits &amp; Sources</button>
      page.
    </p>
  </aside>
</section>
