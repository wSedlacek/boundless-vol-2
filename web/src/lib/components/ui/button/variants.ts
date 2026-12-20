import { tv } from 'tailwind-variants';
import type { VariantProps } from 'tailwind-variants';
import type { WithElementRef } from '$lib/utils.js';
import type { HTMLAnchorAttributes, HTMLButtonAttributes } from 'svelte/elements';

export const buttonVariants = tv({
  base: "focus-visible:border-ring focus-visible:ring-ring/40 aria-invalid:ring-destructive/20 dark:aria-invalid:ring-destructive/40 aria-invalid:border-destructive dark:aria-invalid:border-destructive/50 rounded-[var(--radius-control,6px)] border border-transparent bg-clip-padding [font-family:var(--font-sans)] text-[13px] font-semibold tracking-[-0.005em] leading-none shadow-none focus-visible:ring-2 aria-invalid:ring-2 [&_svg:not([class*='size-'])]:size-3.5 group/button inline-flex shrink-0 items-center justify-center whitespace-nowrap transition-[color,background-color,border-color,opacity] outline-none select-none cursor-pointer disabled:pointer-events-none disabled:opacity-50 [&_svg]:pointer-events-none [&_svg]:shrink-0",
  variants: {
    variant: {
      default: 'bg-primary text-primary-foreground border-primary hover:bg-primary/90',
      section:
        'group/section relative gap-1.5 rounded-none border-0 bg-transparent text-[12.5px] font-semibold text-muted-foreground transition-colors hover:text-foreground focus-visible:ring-inset focus-visible:ring-2 min-[960px]:gap-2 min-[960px]:text-[13px] after:absolute after:inset-x-1 after:bottom-0 after:h-0.5 after:bg-current after:opacity-0 after:transition-opacity aria-[current=location]:after:opacity-100 motion-reduce:after:transition-none',
      outline:
        'border-border bg-surface-elevated text-foreground hover:border-primary hover:bg-secondary aria-expanded:bg-secondary aria-expanded:border-primary',
      secondary:
        'border-border bg-card text-foreground hover:bg-surface-elevated hover:border-primary aria-expanded:bg-surface-elevated',
      subtle:
        'border-border bg-card text-muted-foreground hover:bg-surface-elevated hover:text-foreground hover:border-primary',
      success: 'border-success-border bg-success-bg text-success hover:brightness-105',
      ghost:
        'border-transparent bg-transparent text-foreground hover:bg-surface-elevated aria-expanded:bg-surface-elevated',
      destructive:
        'border-destructive/40 bg-destructive/10 text-destructive hover:bg-destructive/18 focus-visible:ring-destructive/20 dark:focus-visible:ring-destructive/40',
      link: 'border-0 bg-transparent text-primary underline-offset-4 hover:underline',
    },
    size: {
      auto: 'h-auto shrink whitespace-normal [font-size:inherit] leading-[normal] font-normal',
      xs: "h-6 gap-1 rounded-[4px] px-2 text-[11px] has-data-[icon=inline-end]:pr-1.5 has-data-[icon=inline-start]:pl-1.5 [&_svg:not([class*='size-'])]:size-3",
      sm: "h-7 gap-1.5 rounded-[var(--radius-control,6px)] px-2.5 text-[12px] has-data-[icon=inline-end]:pr-2 has-data-[icon=inline-start]:pl-2 [&_svg:not([class*='size-'])]:size-3.5",
      default:
        'h-8.5 gap-1.5 rounded-[var(--radius-control,6px)] px-3.5 text-[13px] has-data-[icon=inline-end]:pr-2.5 has-data-[icon=inline-start]:pl-2.5',
      md: 'h-8.5 gap-1.5 rounded-[var(--radius-control,6px)] px-3.5 text-[13px] has-data-[icon=inline-end]:pr-2.5 has-data-[icon=inline-start]:pl-2.5',
      lg: 'h-10 gap-2 rounded-[var(--radius-control,6px)] px-4.5 text-[14px] has-data-[icon=inline-end]:pr-3.5 has-data-[icon=inline-start]:pl-3.5',
      icon: 'size-8.5 rounded-[var(--radius-control,6px)]',
      'icon-xs': "size-6 rounded-[4px] [&_svg:not([class*='size-'])]:size-3",
      'icon-sm': 'size-7 rounded-[var(--radius-control,6px)]',
      'icon-lg': 'size-10 rounded-[var(--radius-control,6px)]',
    },
  },
  compoundVariants: [{ variant: 'section', size: 'default', class: 'h-11 px-2 min-[960px]:px-3' }],
  defaultVariants: {
    variant: 'default',
    size: 'default',
  },
});

export type ButtonVariant = VariantProps<typeof buttonVariants>['variant'];

export type ButtonSize = VariantProps<typeof buttonVariants>['size'];

export type ButtonProps = WithElementRef<HTMLButtonAttributes> &
  WithElementRef<HTMLAnchorAttributes> & {
    variant?: ButtonVariant;
    size?: ButtonSize;
  };
