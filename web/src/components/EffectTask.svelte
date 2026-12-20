<script lang="ts">
  import { Effect, Fiber } from 'effect';
  import type { Effect as Program } from 'effect/Effect';

  let { task }: { task: Program<void> } = $props();

  $effect(() => {
    const fiber = Effect.runFork(task);

    return () => {
      void Effect.runFork(Fiber.interrupt(fiber));
    };
  });
</script>
