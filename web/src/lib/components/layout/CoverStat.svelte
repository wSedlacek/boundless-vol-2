<script lang="ts">
  import type { Snippet } from 'svelte';
  import type { HTMLAnchorAttributes } from 'svelte/elements';

  let {
    value,
    onjump,
    children,
    ...rest
  }: Omit<HTMLAnchorAttributes, 'children' | 'onclick'> & {
    value: string | number;
    /** Handles the click inside the view. Without it the link navigates normally. */
    onjump?: () => void;
    children: Snippet;
  } = $props();
</script>

<a
  {...rest}
  onclick={onjump &&
    ((event) => {
      event.preventDefault();
      onjump();
    })}
>
  <b>{value}</b><span>{@render children()}</span>
</a>

<style>
  a {
    padding: 0 18px 0 0;
    margin-right: 18px;
    border-right: 1px solid color-mix(in oklch, var(--border) 70%, transparent);
    display: flex;
    flex-direction: column;
    justify-content: center;
    text-decoration: none !important;
  }
  a:last-child {
    border-right: 0;
    padding-right: 0;
    margin-right: 0;
  }
  b {
    display: block;
    font-family: var(--font-display);
    font-variation-settings:
      'opsz' 48,
      'wght' 760,
      'SOFT' 0,
      'WONK' 0;
    font-size: 18px;
    font-weight: 760;
    line-height: 1.15;
    color: var(--foreground);
    font-variant-numeric: tabular-nums;
    transition: color 140ms ease;
  }
  a:hover b {
    color: var(--milestone-fg);
  }
  span {
    display: block;
    margin-top: 2px;
    font-family: var(--font-mono);
    font-size: 9.5px;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: var(--muted-foreground);
    white-space: nowrap;
  }
  @media (max-width: 560px) {
    a {
      border-right: 0;
      padding-right: 0;
      margin-right: 0;
    }
  }
</style>
