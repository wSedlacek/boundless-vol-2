import { Duration, Effect, Fiber, Schedule } from 'effect';

export const LIVESYNC_BURST_MS = 50;
export const LIVESYNC_INITIAL_RETRY_MS = 1500;
export const LIVESYNC_MAX_RETRY_MS = 12_000;
export const LIVESYNC_RETRY_FACTOR = 1.5;

// Capped exponential reconnect schedule for 3DS LiveSync WebSocket recovery.
export const liveSyncReconnectSchedule = Schedule.exponential(
  Duration.millis(LIVESYNC_INITIAL_RETRY_MS),
  LIVESYNC_RETRY_FACTOR,
).pipe(
  Schedule.modifyDelay((metadata) =>
    Effect.succeed(Duration.min(metadata.duration, Duration.millis(LIVESYNC_MAX_RETRY_MS))),
  ),
);

// Deterministic reconnect backoff calculation matching the capped exponential schedule.
export function computeReconnectDelayMs(
  attempt: number,
  initialMs = LIVESYNC_INITIAL_RETRY_MS,
  maxMs = LIVESYNC_MAX_RETRY_MS,
  factor = LIVESYNC_RETRY_FACTOR,
): number {
  const safeAttempt = Math.max(0, Math.floor(attempt));
  let delay = initialMs;
  for (let i = 0; i < safeAttempt; i++) {
    delay = Math.min(maxMs, Math.round(delay * factor));
  }
  return Math.min(maxMs, Math.max(0, Math.round(delay)));
}

export function nextReconnectDelayMs(
  currentDelayMs: number,
  maxMs = LIVESYNC_MAX_RETRY_MS,
  factor = LIVESYNC_RETRY_FACTOR,
): number {
  return Math.min(maxMs, Math.round(currentDelayMs * factor));
}

export interface BurstCoalescer {
  readonly schedule: () => void;
  readonly flushNow: () => void;
  readonly cancel: () => void;
  readonly isPending: () => boolean;
}

// Coalesces high-frequency LiveSync bursts within a 50ms window using an interruptible Effect fiber.
export function createBurstCoalescer(onFlush: () => void, windowMs = LIVESYNC_BURST_MS): BurstCoalescer {
  let pendingFiber: Fiber.Fiber<void> | null = null;

  const cancel = (): void => {
    if (pendingFiber) {
      const active = pendingFiber;
      pendingFiber = null;
      Effect.runFork(Fiber.interrupt(active));
    }
  };

  const flushNow = (): void => {
    cancel();
    onFlush();
  };

  const schedule = (): void => {
    if (pendingFiber) {
      return;
    }
    const task = Effect.sleep(Duration.millis(windowMs)).pipe(
      Effect.andThen(
        Effect.sync(() => {
          pendingFiber = null;
          onFlush();
        }),
      ),
    );
    pendingFiber = Effect.runFork(task);
  };

  return {
    schedule,
    flushNow,
    cancel,
    isPending: () => pendingFiber !== null,
  };
}

export interface ReconnectController {
  readonly scheduleNext: () => number;
  readonly reset: () => void;
  readonly cancel: () => void;
  readonly isPending: () => boolean;
}

// Interruptible reconnect driver powered directly by `liveSyncReconnectSchedule`.
export function createReconnectController(
  onReconnect: () => void,
  schedule: Schedule.Schedule<Duration.Duration, unknown> = liveSyncReconnectSchedule,
): ReconnectController {
  const makeStep = () => Effect.runSync(Schedule.toStep(schedule));
  let stepFn: ReturnType<typeof makeStep> | null = null;
  let pendingFiber: Fiber.Fiber<void> | null = null;

  const ensureStep = () => {
    if (!stepFn) {
      stepFn = makeStep();
    }
    return stepFn;
  };

  const cancel = (): void => {
    if (pendingFiber) {
      const active = pendingFiber;
      pendingFiber = null;
      Effect.runFork(Fiber.interrupt(active));
    }
  };

  const reset = (): void => {
    cancel();
    stepFn = null;
  };

  const scheduleNext = (): number => {
    cancel();
    let delayDuration: Duration.Duration;
    try {
      const step = ensureStep();
      const [, nextDelay] = Effect.runSync(step(Date.now(), undefined));
      delayDuration = nextDelay;
    } catch {
      stepFn = null;
      delayDuration = Duration.millis(LIVESYNC_MAX_RETRY_MS);
    }
    const delayMs = Math.max(0, Math.round(Duration.toMillis(delayDuration)));
    const task = Effect.sleep(delayDuration).pipe(
      Effect.andThen(
        Effect.sync(() => {
          pendingFiber = null;
          onReconnect();
        }),
      ),
    );
    pendingFiber = Effect.runFork(task);
    return delayMs;
  };

  return {
    scheduleNext,
    reset,
    cancel,
    isPending: () => pendingFiber !== null,
  };
}
