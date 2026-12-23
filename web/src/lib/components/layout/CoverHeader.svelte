<script lang="ts">
  import type { Snippet } from 'svelte';
  import type { HTMLAttributes } from 'svelte/elements';

  type Props = Omit<HTMLAttributes<HTMLElement>, 'title'> & {
    /** Set when the copy is already localized, so the page translator skips it. */
    localized?: boolean;
    /** Colors of the two background glows, near the title and near the aside. */
    glow: readonly [title: string, aside: string];
    /** Grid tracks for the copy and the aside on wide screens. */
    columns: string;
    kicker: Snippet;
    title: Snippet;
    lead: Snippet;
    actions?: Snippet;
    facts: Snippet;
    aside: Snippet;
  };

  let { localized = false, glow, columns, kicker, title, lead, actions, facts, aside, ...rest }: Props = $props();
  const skip = $derived(localized ? { 'data-no-translate': '' } : {});
</script>

<header {...rest} class="cover-hdr" style:--glow-a={glow[0]} style:--glow-b={glow[1]} style:--cover-columns={columns}>
  <div class="inner">
    <div class="copy">
      <div class="kicker" {...skip}>
        <span class="rule" aria-hidden="true"></span>
        <span>{@render kicker()}</span>
      </div>
      <h1 {...skip}>{@render title()}</h1>
      <p>{@render lead()}</p>
      {#if actions}<div class="actions">{@render actions()}</div>{/if}
      <div class="facts">{@render facts()}</div>
    </div>
    {@render aside()}
  </div>
</header>

<style>
  .cover-hdr {
    position: relative;
    overflow: hidden;
    isolation: isolate;
    width: 100%;
    background: var(--background);
    padding: 28px 24px;
    border-bottom: 1px solid var(--border);
    color: var(--foreground);
  }
  .cover-hdr::before {
    content: '';
    position: absolute;
    inset: -12%;
    z-index: 0;
    pointer-events: none;
    opacity: 0.18;
    background-image:
      radial-gradient(circle at 1px 1px, color-mix(in oklch, var(--foreground) 45%, transparent) 1px, transparent 0),
      radial-gradient(ellipse 52% 68% at 18% 26%, var(--glow-a) 0%, transparent 68%),
      radial-gradient(ellipse 48% 64% at 84% 72%, var(--glow-b) 0%, transparent 70%);
    background-size:
      28px 28px,
      100% 100%,
      100% 100%;
    background-repeat: repeat, no-repeat, no-repeat;
  }
  .inner {
    position: relative;
    z-index: 1;
    max-width: 1232px;
    width: 100%;
    margin: 0 auto;
    display: grid;
    grid-template-columns: var(--cover-columns);
    gap: 24px 36px;
    align-items: center;
  }
  .copy {
    min-width: 0;
    display: flex;
    flex-direction: column;
    align-items: flex-start;
  }
  .kicker {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 12px;
    font-family: var(--font-mono);
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.14em;
    line-height: 1;
    text-transform: uppercase;
    color: var(--muted-foreground);
  }
  .rule {
    display: inline-block;
    width: 14px;
    height: 2px;
    background: var(--primary);
    flex-shrink: 0;
  }
  h1 {
    margin: 0 0 10px;
    font-family: var(--font-display);
    font-variation-settings:
      'opsz' 144,
      'wght' 820,
      'SOFT' 0,
      'WONK' 0;
    font-size: clamp(28px, 3.6vw, 44px);
    font-weight: 820;
    line-height: 1.04;
    letter-spacing: -0.032em;
    color: var(--foreground);
    text-wrap: balance;
  }
  p {
    margin: 0 0 18px;
    max-width: 62ch;
    font-size: clamp(13.5px, 1.3vw, 14.5px);
    line-height: 1.56;
    color: var(--muted-foreground);
    text-wrap: pretty;
  }
  .actions {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 18px;
  }
  .facts {
    display: flex;
    flex-wrap: wrap;
    align-items: stretch;
    gap: 12px 0;
    padding-top: 14px;
    border-top: 1px solid color-mix(in oklch, var(--border) 80%, transparent);
    width: 100%;
  }
  @media (max-width: 960px) {
    .inner {
      grid-template-columns: minmax(0, 1fr);
      gap: 20px;
    }
  }
  @media (max-width: 760px) {
    .cover-hdr {
      padding: 22px 16px 20px;
    }
    h1 {
      font-size: clamp(24px, 6.4vw, 32px);
    }
  }
  @media (max-width: 560px) {
    .facts {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 10px 14px;
    }
  }
</style>
