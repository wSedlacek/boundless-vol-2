import { tv } from 'tailwind-variants';
import type { VariantProps } from 'tailwind-variants';

export const meterTrackVariants = tv({
  base: 'relative w-full overflow-hidden rounded-full bg-muted',
  variants: {
    size: {
      sm: 'h-1.5',
      default: 'h-2',
      lg: 'h-2.5',
    },
  },
  defaultVariants: {
    size: 'default',
  },
});

export const meterFillVariants = tv({
  base: 'h-full rounded-full transition-[width] duration-200 ease-out motion-reduce:transition-none',
  variants: {
    tone: {
      default: 'bg-foreground',
      primary: 'bg-primary',
      success: 'bg-emerald-500 dark:bg-emerald-400',
      warning: 'bg-amber-500 dark:bg-amber-400',
      destructive: 'bg-destructive',
      info: 'bg-sky-500 dark:bg-sky-400',
      violet: 'bg-violet-500 dark:bg-violet-400',
    },
  },
  defaultVariants: {
    tone: 'primary',
  },
});

export type MeterSize = VariantProps<typeof meterTrackVariants>['size'];
export type MeterTone = VariantProps<typeof meterFillVariants>['tone'];
