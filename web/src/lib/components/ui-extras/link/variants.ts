import { tv } from 'tailwind-variants';
import type { VariantProps } from 'tailwind-variants';

export const linkVariants = tv({
  base: 'inline-flex items-center gap-1 rounded-xs font-medium underline-offset-4 transition-colors outline-none focus-visible:ring-ring/50 focus-visible:ring-3',
  variants: {
    tone: {
      default: 'text-foreground hover:text-milestone-fg dark:hover:text-primary',
      primary: 'text-milestone-fg hover:text-milestone-fg/80 dark:text-primary dark:hover:text-primary/80',
      muted: 'text-muted-foreground hover:text-foreground',
    },
    underline: {
      always: 'underline decoration-current/60 hover:decoration-current',
      hover: 'no-underline hover:underline',
      none: 'no-underline',
    },
  },
  defaultVariants: {
    tone: 'default',
    underline: 'hover',
  },
});

export type LinkTone = VariantProps<typeof linkVariants>['tone'];
export type LinkUnderline = VariantProps<typeof linkVariants>['underline'];
