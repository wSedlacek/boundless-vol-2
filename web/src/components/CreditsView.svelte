<script lang="ts">
  import { onMount } from 'svelte';
  import '../styles/13-credits.css';
  import { CREDIT_GROUPS, FAN_PROJECT_NOTICE } from '../lib/credits-data';
  import { getLang, onLangChange, t, type GuideLang } from '../lib/i18n';

  let lang = $state<GuideLang>(getLang());
  let activeAnchor = $state<string>('credits-legal');
  let railEl = $state<HTMLElement | null>(null);

  const w = () => window as any;

  const JUMP_ITEMS = [
    { anchor: 'credits-legal', label: 'Notice', iconId: 'shield', count: 0 },
    ...CREDIT_GROUPS.map((g) => ({ anchor: g.anchor, label: g.shortTitle, iconId: g.iconId, count: g.entries.length })),
  ];

  const totalCredits = CREDIT_GROUPS.reduce((sum, g) => sum + g.entries.length, 0);
  const patchCount = CREDIT_GROUPS.find((g) => g.id === 'patches')?.entries.length ?? 0;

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

  // Keep the active pill visible inside the horizontally scrolling mobile rail.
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

    // Highlight whichever section currently sits just below the fixed header.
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

<section id="vol-credits" class="cred-wrap" aria-label="Credits, Patch Sources and Attributions" data-lang={lang}>
  <header class="cred-top-hdr">
    <div class="cred-kicker" data-no-translate>
      {lang ? t('credits.kicker') : 'Boundless Black 2 Redux · Open Attribution'}
    </div>
    <h1 class="cred-title" data-no-translate>
      {lang ? t('credits.title') : 'Credits, Patch Sources & Attributions'}
    </h1>
    <p class="cred-sub">
      Everyone whose work makes Boundless Black 2 Enhanced &amp; Redux possible — upstream ROM patches, base-hack artists, the native 3DS stack, B4Ya’s Boundless Black 2 Community Guide (<a class="cred-inline-link" href="https://b4yaa.github.io/boundless-black-2/" target="_blank" rel="noopener noreferrer">b4yaa.github.io/boundless-black-2/</a>) for Live Sync tech (<a class="cred-inline-link" href="https://github.com/B4Yaa/BB2-LiveSync" target="_blank" rel="noopener noreferrer">BB2-LiveSync</a>) and Trainer Profile docs (<a class="cred-inline-link" href="https://b4yaa.github.io/boundless-black-2/docs/profile/" target="_blank" rel="noopener noreferrer">docs/profile/</a>), research sources, tooling, and AI assistance.
    </p>
    <p class="cred-meta">
      <span>{patchCount} upstream patches</span>
      <span class="cred-meta-dot" aria-hidden="true">·</span>
      <span>DS + New 3DS builds</span>
      <span class="cred-meta-dot" aria-hidden="true">·</span>
      <span>{totalCredits} credits</span>
    </p>
  </header>

  <nav class="cred-jump" aria-label="Credits Sections">
    <div class="cred-jump-rail" bind:this={railEl}>
      {#each JUMP_ITEMS as item}
        <button
          type="button"
          class="cred-jump-pill"
          class:is-active={activeAnchor === item.anchor}
          aria-current={activeAnchor === item.anchor ? 'true' : undefined}
          data-jump={item.anchor}
          onclick={() => jumpToGroup(item.anchor)}
        >
          <svg class="ui-ic" aria-hidden="true"><use href={`#ic-${item.iconId}`} /></svg>
          <span>{item.label}</span>
          {#if item.count}
            <span class="cred-jump-cnt">{item.count}</span>
          {/if}
        </button>
      {/each}
    </div>
  </nav>

  <!-- Prominent Fan Project & Legal Disclaimer Card -->
  <article id="credits-legal" class="cred-legal-card" aria-labelledby="cred-legal-heading">
    <div class="cred-legal-head">
      <span class="cred-legal-icon" aria-hidden="true">
        <svg class="ui-ic"><use href="#ic-shield" /></svg>
      </span>
      <div>
        <div class="cred-legal-kicker">Legal &amp; Non-Affiliation Notice</div>
        <h2 id="cred-legal-heading" class="cred-legal-title">{FAN_PROJECT_NOTICE.headline}</h2>
      </div>
    </div>

    <div class="cred-legal-body">
      <p class="cred-legal-lead">{FAN_PROJECT_NOTICE.summary}</p>
      <p>{FAN_PROJECT_NOTICE.trademarks}</p>
      <p>{FAN_PROJECT_NOTICE.noRoms}</p>
    </div>

    <div class="cred-project-bar">
      <div class="cred-maintainer">
        <span class="cred-meta-lbl">Redux &amp; Companion Maintainer</span>
        <strong>{FAN_PROJECT_NOTICE.maintainer}</strong>
      </div>
      <div class="cred-repo-links">
        {#each FAN_PROJECT_NOTICE.repos as repo}
          <a class="cred-ext-btn" href={repo.url} target="_blank" rel="noopener noreferrer">
            <svg class="ui-ic" aria-hidden="true"><use href="#ic-link" /></svg>
            <span>{repo.label}</span>
          </a>
        {/each}
      </div>
    </div>
  </article>

  <!-- Structured Attribution Groups -->
  {#each CREDIT_GROUPS as group}
    <section id={group.anchor} class={`cred-section tone-${group.tone}`} aria-labelledby={`hdr-${group.id}`}>
      <header class="cred-sec-hdr">
        <span class="cred-sec-icon" aria-hidden="true">
          <svg class="ui-ic"><use href={`#ic-${group.iconId}`} /></svg>
        </span>
        <div class="cred-sec-copy">
          <div class="cred-sec-kicker">{group.kicker}</div>
          <h2 id={`hdr-${group.id}`} class="cred-sec-title">{group.title}</h2>
          <p class="cred-sec-intro">{group.intro}</p>
        </div>
      </header>

      <div class="cred-grid">
        {#each group.entries as entry}
          <article class="cred-card" class:is-wide={entry.wide} data-credit-id={entry.id}>
            <div class="cred-card-top">
              <div class="cred-card-titles">
                <h3 class="cred-card-name">{entry.name}</h3>
                <div class="cred-card-author">by <strong>{entry.author}</strong></div>
              </div>
              {#if entry.version || entry.license}
                <div class="cred-card-badges">
                  {#if entry.version}
                    <span class="cred-pill is-ver">{entry.version}</span>
                  {/if}
                  {#if entry.license}
                    <span class="cred-pill is-lic">{entry.license}</span>
                  {/if}
                </div>
              {/if}
            </div>

            <div class="cred-card-role">{entry.role}</div>
            <p class="cred-card-desc">{entry.details}</p>

            {#if entry.roster && entry.roster.length > 0}
              <dl class="cred-roster">
                {#each entry.roster as row}
                  <div class="cred-roster-row">
                    <dt>{row.label}</dt>
                    <dd>{row.names}</dd>
                  </div>
                {/each}
              </dl>
            {/if}

            {#if (entry.tags && entry.tags.length > 0) || entry.url || entry.secondaryUrl}
              <footer class="cred-card-foot">
                {#if entry.tags && entry.tags.length > 0}
                  <div class="cred-tags">
                    {#each entry.tags as tag}
                      <span class="cred-tag">{tag}</span>
                    {/each}
                  </div>
                {/if}
                {#if entry.url || entry.secondaryUrl}
                  <div class="cred-links">
                    {#if entry.url}
                      <a class="cred-link" href={entry.url} target="_blank" rel="noopener noreferrer">
                        <span>{entry.urlLabel || 'Source'}</span>
                        <span aria-hidden="true">↗</span>
                      </a>
                    {/if}
                    {#if entry.secondaryUrl}
                      <a class="cred-link" href={entry.secondaryUrl} target="_blank" rel="noopener noreferrer">
                        <span>{entry.secondaryUrlLabel || 'More'}</span>
                        <span aria-hidden="true">↗</span>
                      </a>
                    {/if}
                  </div>
                {/if}
              </footer>
            {/if}
          </article>
        {/each}
      </div>
    </section>
  {/each}

  <!-- Closing Note -->
  <aside class="cred-closing-note" aria-label="Corrections and Attribution Policy">
    <p>
      <strong>Missing an attribution or notice?</strong> Boundless Black 2 Redux strives to credit every upstream creator, patch author, reverse engineer, and open-source dependency accurately. If your work is referenced or depended on and needs an updated credit or link, please open an issue or pull request on
      <a href="https://github.com/wSedlacek/bw2-boundless" target="_blank" rel="noopener noreferrer">wSedlacek/bw2-boundless</a>.
    </p>
  </aside>
</section>
