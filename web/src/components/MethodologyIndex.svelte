<script lang="ts">
  import { required } from '../lib/required';

  const chapters = [
    ['research', 'Research', 'icon-[lucide--microscope]'],
    ['compare', 'Game comparison', 'icon-[lucide--chart-scatter]'],
    ['teams', 'Trainer teams', 'icon-[lucide--users]'],
    ['habitats', 'Encounters', 'icon-[lucide--trees]'],
    ['pokemon', 'Pokémon edits', 'icon-[lucide--dna]'],
    ['balance', 'Boss design', 'icon-[lucide--swords]'],
    ['odds', 'Encounter odds', 'icon-[lucide--dices]'],
    ['laws', 'The 24 laws', 'icon-[lucide--book-open]'],
    ['testing', 'Testing', 'icon-[lucide--shield-check]'],
    ['battle-ai', 'Battle AI', 'icon-[lucide--brain-circuit]'],
    ['review', 'Balance review', 'icon-[lucide--list-checks]'],
    ['sources', 'Sources', 'icon-[lucide--library]'],
  ] as const;
  const groups: Record<number, string> = { 0: 'Overview', 2: 'Game design', 7: 'Verification' };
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
        <span class={icon} aria-hidden="true"></span>{label}<small>{String(i + 1).padStart(2, '0')}</small>
      </a>
    {/each}
  </div>
  <div class="compact">
    <span aria-hidden="true" class="icon-[lucide--list] size-4"></span>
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
    padding-right: 16px;
    border-right: 1px solid var(--line);
    max-height: calc(100dvh - var(--topbar-h) - 30px);
    overflow-y: auto;
    scrollbar-width: thin;
  }
  .group-name {
    font-size: 0.68rem;
    letter-spacing: 0.12em;
    font-weight: 750;
    text-transform: uppercase;
    color: var(--muted);
    padding: 20px 10px 6px;
  }
  .group-name:first-child {
    padding-top: 4px;
  }
  a {
    display: flex;
    align-items: center;
    gap: 9px;
    min-height: 38px;
    padding: 0 10px;
    color: var(--muted) !important;
    text-decoration: none !important;
    font-weight: 550;
    font-size: 0.845rem;
    border-radius: 8px;
  }
  a span {
    width: 16px;
    height: 16px;
    flex-shrink: 0;
  }
  a small {
    margin-left: auto;
    font-size: 0.7rem !important;
    font-variant-numeric: tabular-nums;
  }
  a:hover {
    background: var(--surface-elevated);
  }
  a[aria-current] {
    background: color-mix(in srgb, var(--primary) 16%, var(--card));
    color: var(--foreground) !important;
    font-weight: 750;
    box-shadow: inset 3px 0 var(--primary);
  }
  .compact {
    display: none;
  }
  @media (max-width: 1179px) {
    nav {
      top: var(--topbar-h);
      background: var(--paper);
      border-bottom: 1px solid var(--line);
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
      background: var(--paper);
      color: var(--ink);
      padding: 7px 0;
      font: inherit;
      font-weight: 700;
      font-size: 0.875rem;
    }
    a {
      background: var(--card);
      border: 1px solid var(--line);
      min-height: 34px;
    }
  }
</style>
