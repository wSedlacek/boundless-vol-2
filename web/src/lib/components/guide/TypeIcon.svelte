<script lang="ts">
  import type { TypeIconSize } from './battle-icons';
  import { CAT_LBL, typeIconClass } from './battle-icons';
  const MOVE_CAT_ICON: Record<number, string> = {
    0: 'icon-[lucide--activity]',
    1: 'icon-[lucide--hand-fist]',
    2: 'icon-[lucide--wand-sparkles]',
  };

  let {
    name = 'Normal',
    size = 'normal',
    decorative = false,
    title,
    category,
    class: className,
  }: {
    name?: string | undefined;
    size?: TypeIconSize;
    decorative?: boolean;
    title?: string;
    category?: number | null | undefined;
    class?: string;
  } = $props();
  const thumbnail = $derived(size === 'thumbnail');
  const label = $derived(
    thumbnail && category !== null && category !== undefined && CAT_LBL[category]
      ? `${name} · ${CAT_LBL[category]}`
      : name,
  );
</script>

<i
  class={[typeIconClass(name, size), className]}
  role={decorative ? undefined : 'img'}
  aria-hidden={decorative ? true : undefined}
  aria-label={decorative ? undefined : label}
  title={title ?? (decorative ? undefined : label)}
>
  {#if thumbnail}<span
      class={[MOVE_CAT_ICON[category ?? 1] || 'icon-[lucide--sparkles]', 'size-3.5 text-white']}
      aria-hidden="true"
    ></span>{/if}
</i>
