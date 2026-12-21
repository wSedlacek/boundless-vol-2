<script lang="ts">
  import { Button } from '$lib/components/ui/button';
  import type { ButtonProps } from '$lib/components/ui/button';
  import { cn } from '$lib/utils';
  let { children, class: className, ...rest }: ButtonProps = $props();
</script>

<Button
  variant="ghost"
  size="lg"
  class={cn(
    'h-auto min-h-10 w-full min-w-0 justify-start gap-2 rounded-none bg-[var(--background)]/60 px-3 py-2 text-left font-bold whitespace-normal focus-visible:outline-offset-[-3px]! focus-visible:shadow-none!',
    className,
  )}
  {...rest}
>
  {@render children?.()}
  <span aria-hidden="true" class="icon-[lucide--arrow-up-right] ml-auto size-4 shrink-0 text-muted-foreground"></span>
</Button>
