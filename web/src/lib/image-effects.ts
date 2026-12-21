import { Data, Effect } from 'effect';

export class ImageFailure extends Data.TaggedError('ImageFailure')<{ readonly cause: unknown }> {}

export const decodeImage = (url: string, readPixels = false) =>
  Effect.tryPromise({
    try: async (signal) => {
      const image = new Image();
      if (readPixels) {
        image.crossOrigin = 'anonymous';
      }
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

// GIFs include asymmetric transparent margins. Keep the resting frame's center
// throughout playback so the animation can still move naturally.
export function spriteOffset(image: HTMLImageElement) {
  const { naturalWidth: w, naturalHeight: h } = image;
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext('2d');
  if (!ctx || !w || !h) {
    return '';
  }
  ctx.drawImage(image, 0, 0);
  const pixels = ctx.getImageData(0, 0, w, h).data;
  let left = w;
  let top = h;
  let right = 0;
  let bottom = 0;
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      if (pixels[4 * (y * w + x) + 3]) {
        left = Math.min(left, x);
        right = Math.max(right, x + 1);
        top = Math.min(top, y);
        bottom = Math.max(bottom, y + 1);
      }
    }
  }
  const scale = 50 / Math.max(w, h);
  return (w - left - right) * scale + '% ' + (h - top - bottom) * scale + '%';
}
