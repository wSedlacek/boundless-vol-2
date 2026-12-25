<script lang="ts">
  import { upgradeWalkthroughStagesV2 } from '$lib/guide/editorial-extras';
  import StageReward from './StageReward.svelte';
  let {
    stage,
    id,
    detail,
    machineScope,
  }: {
    id: string;
    stage: {
      code: string;
      location: string;
      tag: string;
      title: string;
      body: string;
      reward?: string;
      machine?: { key: string; area: string };
    };
    detail?: HTMLElement | undefined;
    machineScope?: 'act1' | 'act3' | undefined;
  } = $props();
</script>

<div id={id || undefined} data-guide-stage class="wt-stage" {@attach upgradeWalkthroughStagesV2}>
  <div class="wt-stage-hdr">
    <span class="wt-num">{stage.code}</span>
    <span class="wt-loc">{stage.location}</span>
    <span class="wt-tag">{stage.tag}</span>
  </div>
  <h4>{stage.title}</h4>
  {#if detail}
    <svelte:element
      this={detail.localName}
      class={detail.className}
      data-i18n-stage-grid={detail.dataset['i18nStageGrid']}
      {@attach (el) => {
        el.append(...detail.childNodes);
      }}
    />
  {:else if stage.body}
    <p>
      {stage.body}
      {#if stage.reward}
        <strong>{` Key rewards: ${stage.reward}.`}</strong>
      {/if}
    </p>
  {/if}
  {#if stage.machine}
    <StageReward machine={stage.machine} scope={machineScope} />
  {/if}
</div>
