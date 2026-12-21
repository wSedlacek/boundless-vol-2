<script lang="ts">
  import { required } from '../lib/required';

  const chapters = [
    ['goals', 'Inside a Gym battle', 'icon-[lucide--compass]'],
    ['campaign', 'Campaign & modes', 'icon-[lucide--trending-up]'],
    ['pokemon', 'Pokémon & moves', 'icon-[lucide--dna]'],
    ['habitats', 'Curated habitats', 'icon-[lucide--trees]'],
    ['teams', 'Milestone design', 'icon-[lucide--swords]'],
    ['odds', 'Simulations & odds', 'icon-[lucide--dices]'],
    ['battle-ai', 'Battle AI', 'icon-[lucide--brain-circuit]'],
    ['compare', 'Game comparison', 'icon-[lucide--chart-scatter]'],
    ['laws', 'The 23 laws', 'icon-[lucide--book-open]'],
    ['testing', 'Audits & guide', 'icon-[lucide--shield-check]'],
    ['review', 'Review & sources', 'icon-[lucide--library]'],
  ] as const;
  const groups: Record<number, string> = { 0: 'The campaign', 5: 'Testing the design', 8: 'Evidence' };
  let current = $state(0);

  const href = (i: number) => '/methodology#methodology-' + required(chapters[i])[0];
  function track(nav: HTMLElement) {
    const targets = chapters.map(([key]) => required(document.getElementById('methodology-' + key)));
    function update() {
      if (!nav.getClientRects().length) {
        return;
      }
      const threshold = Number.parseFloat(getComputedStyle(nav).top) + 85;
      const end = window.scrollY + innerHeight >= document.documentElement.scrollHeight - 3;
      let next = targets.length - 1;
      while (!end && next > 0 && required(targets[next]).getBoundingClientRect().top > threshold) {
        next--;
      }
      current = next;
    }
    update();
    window.addEventListener('scroll', update, { passive: true });
    window.addEventListener('resize', update);
    return () => {
      window.removeEventListener('scroll', update);
      window.removeEventListener('resize', update);
    };
  }
</script>

<nav {@attach track} aria-label="Methodology sections">
  <div class="rail">
    {#each chapters as [key, label, icon], i (key)}
      {#if groups[i]}<div class="group-name">{groups[i]}</div>{/if}
      <a href={href(i)} aria-current={current === i ? 'location' : undefined}>
        <span class={icon} aria-hidden="true"></span>
        <span class="rail-lbl">{label}</span>
        <small>{String(i + 1).padStart(2, '0')}</small>
      </a>
    {/each}
  </div>
  <div class="compact">
    <span aria-hidden="true" class="icon-[lucide--list] size-4 shrink-0 text-muted-foreground"></span>
    <select
      aria-label="Jump to section"
      value={current}
      onchange={(e) =>
        e.currentTarget
          .closest('nav')
          ?.querySelectorAll<HTMLAnchorElement>('.rail a')
          [Number(e.currentTarget.value)]?.click()}
    >
      {#each chapters as [key, label], i (key)}
        <option value={i}>{String(i + 1).padStart(2, '0')} · {label}</option>
      {/each}
    </select>
    <a
      href={current > 0 ? href(current - 1) : '/methodology'}
      aria-label={current ? 'Previous section' : 'Back to top'}
    >
      <span class="icon-[lucide--arrow-up]"></span>
    </a>
    {#if current < chapters.length - 1}<a href={href(current + 1)} aria-label="Next section">
        <span class="icon-[lucide--arrow-down]"></span>
      </a>{/if}
  </div>
</nav>

<style>
  nav {
    position: sticky;
    top: calc(var(--topbar-h) + 16px);
    align-self: start;
    z-index: 5;
    min-width: 0;
  }
  .rail {
    padding-right: 14px;
    border-right: 1px solid var(--border);
    max-height: calc(100dvh - var(--topbar-h) - 32px);
    overflow-y: auto;
    scrollbar-width: thin;
  }
  .group-name {
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 0.625rem;
    letter-spacing: 0.14em;
    font-weight: 700;
    text-transform: uppercase;
    color: var(--muted-foreground);
    padding: 18px 8px 6px;
  }
  .group-name:first-child {
    padding-top: 2px;
  }
  a {
    display: flex;
    align-items: center;
    gap: 8px;
    min-height: 34px;
    padding: 0 8px;
    color: var(--muted-foreground) !important;
    text-decoration: none !important;
    font-weight: 500;
    font-size: 0.8125rem;
    border-radius: 4px;
    transition:
      background-color 120ms ease,
      color 120ms ease;
  }
  a > span:first-child {
    width: 14px;
    height: 14px;
    flex-shrink: 0;
    opacity: 0.78;
  }
  .rail-lbl {
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  a small {
    margin-left: auto;
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 0.65625rem !important;
    font-weight: 600;
    font-variant-numeric: tabular-nums;
  }
  a:hover {
    background: var(--surface-elevated);
    color: var(--foreground) !important;
  }
  a[aria-current] {
    background: var(--surface-elevated);
    color: var(--foreground) !important;
    font-weight: 700;
    box-shadow: inset 2px 0 0 var(--primary);
  }
  a[aria-current] > span:first-child,
  a[aria-current] small {
    color: var(--milestone-fg);
    opacity: 1;
  }
  .compact {
    display: none;
  }
  @media (max-width: 1179px) {
    nav {
      top: var(--topbar-h);
      background: var(--background);
      border-bottom: 1px solid var(--border);
    }
    .rail {
      display: none;
    }
    .compact {
      display: flex;
      align-items: center;
      height: 46px;
      gap: 8px;
    }
    select {
      border: none;
      min-width: 0;
      flex: 1;
      background: var(--background);
      color: var(--foreground);
      padding: 7px 0;
      font: inherit;
      font-weight: 700;
      font-size: 0.875rem;
    }
    a {
      background: var(--card);
      border: 1px solid var(--border);
      min-height: 32px;
      border-radius: 6px;
    }
  }
</style>
