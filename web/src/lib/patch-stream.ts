import { Effect, Stream } from 'effect';
import { Sha256 } from './sha256';
import { request, RequestFailure } from './requests';
import type { PatchPart } from './patcher-types';

type Progress = (downloadedBytes: number, totalBytes: number, partIdx: number, partCount: number) => void;

function partStream(part: PatchPart, label: string) {
  return Stream.unwrap(
    Effect.gen(function* openPart() {
      const body = yield* request(
        part.url,
        async (response) => {
          if (!response.ok || !response.body) {
            throw new RequestFailure({ cause: `Failed to fetch patch chunk ${label} (HTTP ${response.status})` });
          }
          return response.body;
        },
        { init: { cache: 'force-cache' }, timeoutMs: 0 },
      );

      const hash = part.sha256 ? new Sha256() : null;
      const bytes = Stream.fromReadableStream({
        evaluate: () => body,
        onError: (cause) => new RequestFailure({ cause }),
      });
      if (!hash) {
        return bytes;
      }

      // Concat runs only on normal EOF. A partial read must never verify or open the next part.
      const verify = Effect.suspend(() => {
        const actual = hash.digestHex();
        return actual === part.sha256.toLowerCase()
          ? Effect.void
          : Effect.fail(
              new RequestFailure({
                cause: `Patch chunk ${label} corrupted (SHA-256 mismatch: expected ${part.sha256.slice(0, 12)}, got ${actual.slice(0, 12)}).`,
              }),
            );
      });
      return bytes.pipe(
        Stream.tap((chunk) => Effect.sync(() => hash.update(chunk))),
        Stream.concat(Stream.fromEffectDrain(verify)),
      );
    }),
  );
}

export function patchBytes(parts: ReadonlyArray<PatchPart>, progress: Progress) {
  return Stream.suspend(() => {
    let downloaded = 0;
    let total = 0;
    for (const part of parts) {
      total += part.size;
    }
    return Stream.fromIterable(parts.entries()).pipe(
      Stream.flatMap(([index, part]) =>
        partStream(part, `${index + 1}/${parts.length}`).pipe(
          Stream.tap((chunk) =>
            Effect.sync(() => {
              downloaded += chunk.byteLength;
              progress(downloaded, total, index + 1, parts.length);
            }),
          ),
        ),
      ),
    );
  });
}

export function createMultiPartStream(
  parts: ReadonlyArray<PatchPart>,
  signal: AbortSignal,
  onDownloadProgress: Progress,
): ReadableStream<Uint8Array> {
  const cancelled = Effect.callback<never, DOMException>((resume) => {
    const abort = () => resume(Effect.fail(new DOMException('Patch cancelled', 'AbortError')));
    if (signal.aborted) {
      return abort();
    }
    signal.addEventListener('abort', abort, { once: true });
    return Effect.sync(() => signal.removeEventListener('abort', abort));
  });
  return Stream.toReadableStream(patchBytes(parts, onDownloadProgress).pipe(Stream.interruptWhen(cancelled)));
}
