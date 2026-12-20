import { Context, Data, Effect, Exit, Scope } from 'effect';

export interface MediaTrackLike {
  stop(): void;
}

export interface MediaStreamLike {
  getTracks(): ReadonlyArray<MediaTrackLike>;
}

export type CameraConstraints = MediaStreamConstraints;

export type CameraStreamAcquirer = (constraints: CameraConstraints) => Promise<MediaStreamLike>;

export class CameraUnavailableError extends Data.TaggedError('CameraUnavailableError')<{
  readonly reason: 'unsupported' | 'denied';
  readonly cause: unknown;
}> {}

// Resolve camera access via Effect Context so tests can inject deterministic mock tracks.
export const CameraMediaProvider = Context.Reference<CameraStreamAcquirer | null>('profile/CameraMediaProvider', {
  defaultValue: () =>
    typeof navigator !== 'undefined' &&
    navigator.mediaDevices &&
    typeof navigator.mediaDevices.getUserMedia === 'function'
      ? (constraints) => navigator.mediaDevices.getUserMedia(constraints)
      : null,
});

export function stopStreamTracks(stream: MediaStreamLike | null | undefined): void {
  if (!stream) {
    return;
  }
  for (const track of stream.getTracks()) {
    try {
      track.stop();
    } catch {
      // Ignore already-stopped track errors during shutdown.
    }
  }
}

// Acquire a camera stream inside a Scope so every track stops on close, interruption, or error.
export function acquireCameraStream(
  constraints: CameraConstraints,
): Effect.Effect<MediaStreamLike, CameraUnavailableError, Scope.Scope> {
  return Effect.acquireRelease(
    Effect.flatMap(CameraMediaProvider, (provider) => {
      if (!provider) {
        return Effect.fail(new CameraUnavailableError({ reason: 'unsupported', cause: 'mediaDevices unavailable' }));
      }
      return Effect.tryPromise({
        try: () => provider(constraints),
        catch: (cause) => new CameraUnavailableError({ reason: 'denied', cause }),
      });
    }),
    (stream) => Effect.sync(() => stopStreamTracks(stream)),
    { interruptible: true },
  );
}

export interface QrCropPass {
  readonly sx: number;
  readonly sy: number;
  readonly sw: number;
  readonly sh: number;
  readonly maxDim: number;
}

export function buildQrCropPasses(srcW: number, srcH: number): ReadonlyArray<QrCropPass> {
  return [
    { sx: 0, sy: 0, sw: srcW, sh: srcH, maxDim: 960 },
    {
      sx: Math.round(srcW * 0.16),
      sy: Math.round(srcH * 0.16),
      sw: Math.round(srcW * 0.68),
      sh: Math.round(srcH * 0.68),
      maxDim: 960,
    },
    {
      sx: Math.round(srcW * 0.35),
      sy: Math.round(srcH * 0.25),
      sw: Math.round(srcW * 0.65),
      sh: Math.round(srcH * 0.75),
      maxDim: 960,
    },
    { sx: 0, sy: 0, sw: srcW, sh: srcH, maxDim: 1600 },
  ];
}

export interface CameraSessionHandle {
  readonly sessionId: number;
  readonly stream: MediaStreamLike;
}

export interface CameraSessionController {
  readonly acquire: (
    constraints: CameraConstraints,
    provider?: CameraStreamAcquirer,
  ) => Effect.Effect<CameraSessionHandle, CameraUnavailableError>;
  readonly close: Effect.Effect<void>;
  readonly currentSessionId: () => number;
  readonly isActive: (sessionId: number) => boolean;
}

// Manages a single active camera Scope; acquiring a new stream closes any previous Scope first.
export function createCameraSessionController(): CameraSessionController {
  let activeScope: Scope.Closeable | null = null;
  let sessionSeq = 0;

  const closeScope: Effect.Effect<void> = Effect.gen(function* () {
    sessionSeq += 1;
    const prev = activeScope;
    activeScope = null;
    if (prev) {
      yield* Scope.close(prev, Exit.void);
    }
  }).pipe(Effect.withSpan('profile.qr.close'));

  const acquire = Effect.fn('profile.qr.acquire')(function* (
    constraints: CameraConstraints,
    provider?: CameraStreamAcquirer,
  ) {
    yield* closeScope;
    const mySeq = ++sessionSeq;
    const scope = yield* Scope.make();
    const baseEffect = acquireCameraStream(constraints);
    const providedEffect = provider
      ? baseEffect.pipe(Effect.provideService(CameraMediaProvider, provider))
      : baseEffect;

    const stream = yield* Scope.provide(providedEffect, scope).pipe(
      Effect.onError(() => Scope.close(scope, Exit.void)),
    );

    if (mySeq !== sessionSeq) {
      yield* Scope.close(scope, Exit.void);
      return yield* new CameraUnavailableError({ reason: 'denied', cause: 'superseded' });
    }

    activeScope = scope;
    return { sessionId: mySeq, stream } satisfies CameraSessionHandle;
  });

  return {
    acquire,
    close: closeScope,
    currentSessionId: () => sessionSeq,
    isActive: (sessionId: number) => activeScope !== null && sessionId === sessionSeq,
  };
}
