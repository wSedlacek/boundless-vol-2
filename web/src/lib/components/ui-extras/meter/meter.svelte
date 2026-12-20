<script lang="ts">
  import { meterFillVariants, meterTrackVariants } from './variants';
  import type { MeterSize, MeterTone } from './variants';
  import { cn } from '$lib/utils.js';

  interface Props {
    readonly value: number;
    readonly min?: number | undefined;
    readonly max?: number | undefined;
    readonly tone?: MeterTone | undefined;
    readonly size?: MeterSize | undefined;
    readonly label?: string | undefined;
    readonly valueText?: string | undefined;
    readonly class?: string | undefined;
    readonly barClass?: string | undefined;
  }

  let {
    value,
    min = 0,
    max = 100,
    tone = 'primary',
    size = 'default',
    label,
    valueText,
    class: className,
    barClass,
  }: Props = $props();

  const safeMin = $derived(Number.isFinite(min) ? min : 0);
  const safeMax = $derived(Number.isFinite(max) && max > safeMin ? max : safeMin + 1);
  const clamped = $derived(Math.min(safeMax, Math.max(safeMin, Number.isFinite(value) ? value : safeMin)));
  const percent = $derived(((clamped - safeMin) / (safeMax - safeMin)) * 100);
</script>

<div
  role="meter"
  data-slot="meter"
  data-tone={tone}
  aria-valuenow={clamped}
  aria-valuemin={safeMin}
  aria-valuemax={safeMax}
  aria-label={label}
  aria-valuetext={valueText}
  class={cn(meterTrackVariants({ size }), className)}
>
  <div
    data-slot="meter-indicator"
    class={cn(meterFillVariants({ tone }), barClass)}
    style:width={`${percent.toFixed(2)}%`}
  ></div>
</div>
