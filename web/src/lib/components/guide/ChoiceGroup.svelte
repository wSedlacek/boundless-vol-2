<script lang="ts" generics="Value extends string">
  import { MediaQuery } from 'svelte/reactivity';
  import UiIcon from '../layout/UiIcon.svelte';
  interface Option {
    value: Value;
    title: string;
    tag: string;
    pitch: string;
    icon: string;
    specs: readonly (readonly [string, string])[];
    who: string;
    idle: string;
  }
  let {
    kind,
    heading,
    eyebrow,
    sub,
    sync,
    bestFor,
    activeLabel,
    options,
    value,
    onSelect,
  }: {
    kind: 'edition' | 'difficulty';
    heading: string;
    eyebrow: string;
    sub: string;
    sync: string;
    bestFor: string;
    activeLabel: string;
    options: readonly Option[];
    value: Value;
    onSelect: (value: Value) => void;
  } = $props();
  const edition = $derived(kind === 'edition');
  const mobile = new MediaQuery('(max-width: 760px)');
</script>

{#snippet details(option: Option)}
  <p class="dc-pitch">{option.pitch}</p>
  <div class="dc-specs">
    {#each option.specs as [label, description] (label)}
      <div class="dc-spec-row"><span class="dc-spec-k">{label}</span><span class="dc-spec-v">{description}</span></div>
    {/each}
  </div>
  <div class="dc-who"><b>{bestFor}</b> {option.who}</div>
{/snippet}
<section class={['diff-sec', { 'edition-sec': edition }]} id={kind + '-select'} aria-label={heading}>
  <div class="diff-sec-hdr">
    <div>
      <div class="sec-eyebrow">{eyebrow}</div>
      <h2>{heading}</h2>
      <p class="diff-sec-sub">{sub}</p>
    </div>
    <span class="diff-sync-note">{sync}</span>
  </div>
  <div class={['diff-cards', { 'edition-cards': edition }]} role="radiogroup" aria-label={heading}>
    {#each options as option (option.value)}
      {@const active = value === option.value}
      <button
        type="button"
        class={['diff-card', { active, 'edition-card': edition }]}
        role="radio"
        aria-checked={active}
        data-edition-card={edition ? option.value : undefined}
        data-diff-card={edition ? undefined : option.value}
        onclick={() => onSelect(option.value)}
      >
        <div class="dc-top">
          <span class="dc-ico" aria-hidden="true"><UiIcon icon={option.icon} /></span>
          <div class="dc-title-wrap">
            <div class="dc-title-row">
              <span class="dc-title">{option.title}</span><span class="dc-tag">{option.tag}</span>
            </div>
          </div>
        </div>
        {@render details(option)}
        <span class="dc-cta" data-cta-idle={option.idle}>
          <UiIcon icon="icon-[lucide--check]" class="dc-cta-check" />
          <span class="dc-cta-lbl">
            {!edition && mobile.current ? (active ? 'Active' : 'Select') : active ? activeLabel : option.idle}
          </span>
        </span>
      </button>
    {/each}
  </div>
  {#if !edition}
    <div class="diff-mob-detail" id="diff-mob-detail" data-diff-card={value} aria-live="polite">
      {#each options as option (option.value)}
        <div
          class={['diff-mob-pane', { active: value === option.value }]}
          data-diff-pane={option.value}
          aria-hidden={value !== option.value}
        >
          {@render details(option)}
        </div>
      {/each}
    </div>
  {/if}
</section>
