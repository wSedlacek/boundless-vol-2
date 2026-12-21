<script lang="ts">
  import type { FeatureMediaPlaceholder } from '../lib/features-data';

  let { media, flush = false }: { media: FeatureMediaPlaceholder; flush?: boolean } = $props();

  const isVideo = $derived(Boolean(media.src && /\.(mp4|webm)$/i.test(media.src)));
  const kindLabel = $derived(media.kind === 'clip' ? 'Clip' : 'Screenshot');
  const kindIcon = $derived(media.kind === 'clip' ? 'icon-[lucide--clapperboard]' : 'icon-[lucide--camera]');

  const ASPECT_CLASS: Record<FeatureMediaPlaceholder['aspect'], string> = {
    '3ds-wide': 'aspect-[16/10]',
    'ds-single': 'aspect-[16/10]',
    'ds-dual': 'aspect-[16/10]',
    '3ds-dual': 'aspect-[16/10]',
  };

  const aspectClass = $derived(ASPECT_CLASS[media.aspect]);
</script>

<figure
  class={[
    'feat-media m-0 bg-[var(--background)] overflow-hidden',
    flush ? 'rounded-none border-0 h-full flex flex-col' : 'rounded-[6px] border border-border',
  ]}
  data-media-slot={media.id}
  data-media-kind={media.kind}
>
  {#if media.src}
    <div class={`feat-media-frame relative ${aspectClass} w-full flex-1 overflow-hidden`}>
      {#if isVideo}
        <video
          class="block w-full h-full object-cover bg-black"
          src={media.src}
          controls
          loop
          muted
          playsinline
          preload="metadata"
        >
          <track kind="captions" />
        </video>
      {:else}
        <img
          class="feat-media-img block w-full h-full object-cover"
          src={media.src}
          alt={media.title}
          loading="lazy"
          decoding="async"
        />
      {/if}
    </div>
    <figcaption
      class="px-3.5 py-2 border-t border-border bg-[var(--card)]/75 text-[11px] leading-snug text-muted-foreground flex items-center justify-between gap-2 flex-wrap"
    >
      <span class="inline-flex items-center gap-1.5 font-medium text-foreground">
        <span aria-hidden="true" class={`${kindIcon} size-3 text-[var(--feat-accent,var(--primary))]`}></span>
        <span>{media.title}</span>
      </span>
      <span class="font-mono text-[10px] uppercase tracking-[0.06em]">{media.platforms}</span>
    </figcaption>
  {:else}
    <div
      class={`feat-media-stage relative ${aspectClass} w-full flex-1 flex flex-col justify-between p-4 select-none`}
      role="img"
      aria-label={`${kindLabel} placeholder: ${media.title}`}
    >
      <span class="reticle tl" aria-hidden="true"></span>
      <span class="reticle tr" aria-hidden="true"></span>
      <span class="reticle bl" aria-hidden="true"></span>
      <span class="reticle br" aria-hidden="true"></span>

      <div class="relative z-10 flex items-center justify-between gap-2 flex-wrap">
        <span
          class="inline-flex items-center gap-1.5 rounded-[4px] border border-border bg-[var(--card)]/90 px-2 py-0.5 font-mono text-[10px] font-bold uppercase tracking-[0.08em] text-foreground"
        >
          <span aria-hidden="true" class={`${kindIcon} size-3 text-[var(--feat-accent,var(--primary))]`}></span>
          <span>{kindLabel}</span>
        </span>
        <span class="font-mono text-[10px] font-semibold uppercase tracking-[0.06em] text-muted-foreground">
          {media.platforms}
        </span>
      </div>

      <div class="relative z-10 my-auto py-3 flex flex-col items-center text-center gap-1.5 max-w-[34ch] mx-auto">
        <span aria-hidden="true" class={`${kindIcon} size-5 text-[var(--feat-accent,var(--primary))] opacity-80`}
        ></span>
        <div class="font-display text-[14px] font-bold text-foreground leading-snug text-balance">
          {media.title}
        </div>
        <p class="m-0 text-[11.5px] leading-relaxed text-muted-foreground text-pretty">
          {media.capturePrompt}
        </p>
      </div>

      <div
        class="relative z-10 flex items-center justify-between gap-2 pt-2 border-t border-border/60 font-mono text-[9.5px] text-muted-foreground"
      >
        <code class="text-[9.5px] text-muted-foreground/90">{media.id}</code>
        <span class="uppercase tracking-[0.08em]">Capture slot</span>
      </div>
    </div>
  {/if}
</figure>

<style>
  .feat-media-frame {
    background-color: #0a0b0f;
    background-image: radial-gradient(
      ellipse 70% 70% at 50% 50%,
      color-mix(in oklch, var(--feat-accent, var(--primary)) 10%, transparent) 0%,
      transparent 75%
    );
  }
  .feat-media-img {
    image-rendering: crisp-edges;
  }
  .feat-media-stage {
    background-color: color-mix(in oklch, var(--surface-elevated) 55%, var(--background));
    background-image:
      radial-gradient(
        ellipse 65% 65% at 50% 45%,
        color-mix(in oklch, var(--feat-accent, var(--primary)) 11%, transparent) 0%,
        transparent 72%
      ),
      linear-gradient(to right, color-mix(in oklch, var(--border) 48%, transparent) 1px, transparent 1px),
      linear-gradient(to bottom, color-mix(in oklch, var(--border) 48%, transparent) 1px, transparent 1px);
    background-size:
      100% 100%,
      22px 22px,
      22px 22px;
  }
  .reticle {
    position: absolute;
    width: 10px;
    height: 10px;
    pointer-events: none;
    border-color: color-mix(in oklch, var(--feat-accent, var(--primary)) 60%, var(--border));
    border-style: solid;
    border-width: 0;
  }
  .reticle.tl {
    top: 8px;
    left: 8px;
    border-top-width: 1.5px;
    border-left-width: 1.5px;
  }
  .reticle.tr {
    top: 8px;
    right: 8px;
    border-top-width: 1.5px;
    border-right-width: 1.5px;
  }
  .reticle.bl {
    bottom: 8px;
    left: 8px;
    border-bottom-width: 1.5px;
    border-left-width: 1.5px;
  }
  .reticle.br {
    bottom: 8px;
    right: 8px;
    border-bottom-width: 1.5px;
    border-right-width: 1.5px;
  }
</style>
