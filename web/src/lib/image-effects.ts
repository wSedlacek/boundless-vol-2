import { Data, Effect } from 'effect';

export class ImageFailure extends Data.TaggedError('ImageFailure')<{ readonly cause: unknown }> {}

export const decodeImage = (url: string) =>
  Effect.tryPromise({
    try: async (signal) => {
      const image = new Image();
      const cancel = () => image.removeAttribute('src');
      signal.addEventListener('abort', cancel, { once: true });
      try {
        image.src = url;
        await image.decode();
        signal.throwIfAborted();
        return image;
      } finally {
        signal.removeEventListener('abort', cancel);
      }
    },
    catch: (cause) => new ImageFailure({ cause }),
  });

export const withObjectUrl = <A, E>(file: Blob, use: (url: string) => Effect.Effect<A, E>) =>
  Effect.acquireUseRelease(
    Effect.try({ try: () => URL.createObjectURL(file), catch: (cause) => new ImageFailure({ cause }) }),
    use,
    (url) => Effect.sync(() => URL.revokeObjectURL(url)),
  );
