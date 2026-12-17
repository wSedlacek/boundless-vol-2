<script lang="ts" effect>
  import type { Effect as Program } from 'effect/Effect';

  // SER owns the fiber and interrupts it on replacement or unmount.
  let { task }: { task: Program<void> } = $props();
  // @ts-expect-error SER lowers this top-level yield before Svelte compiles it.
  yield* task;
</script>
