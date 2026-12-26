import { downloadUrl } from './download';
import { patcherErrors } from './patcher-errors';
import { t } from './i18n';
import { Context, Data, Effect, Schema } from 'effect';
import { json } from './requests';
import type {
  FileInspectResult,
  PatchDoneResult,
  PatchManifest,
  PatchPart,
  PatchProgressEvent,
  PatchReleaseEntry,
  RomInspectResult,
  WorkerReq,
} from './patcher-types';

declare const __PATCH_MANIFEST__: PatchManifest | null | undefined;

/** The release list as of this build. The patcher starts with it, then checks for a newer one. */
// oxlint-disable-next-line unicorn/no-typeof-undefined -- Tests run without build-time defines.
export const builtManifest = typeof __PATCH_MANIFEST__ === 'undefined' ? null : __PATCH_MANIFEST__;

let _worker: Worker | null = null;
let _reqId = 1;

function getWorker(): Worker {
  if (!_worker) {
    _worker = new Worker(new URL('patcher-worker.ts', import.meta.url), { type: 'module' });
  }

  return _worker;
}

function resolvePartUrl(partUrl: string, baseUrl?: string): string {
  if (/^https?:\/\//i.test(partUrl) || partUrl.startsWith('/')) {
    return partUrl;
  }

  if (baseUrl) {
    const cleanBase = baseUrl.endsWith('/') ? baseUrl : `${baseUrl}/`;

    return new URL(partUrl.replace(/^\.\//, ''), cleanBase).toString();
  }

  return new URL(partUrl, window.location.href).toString();
}

export function resolveReleaseParts(release: PatchReleaseEntry, manifest?: PatchManifest | null): Array<PatchPart> {
  return (release.parts || []).map((p) => ({
    ...p,
    url: resolvePartUrl(p.url, manifest?.baseUrl),
  }));
}

const byteCount = Schema.Number.check(Schema.isInt(), Schema.isGreaterThanOrEqualTo(0));

const manifestSchema = Schema.Struct({
  schemaVersion: Schema.Literal(1),
  updatedAt: Schema.String,
  releases: Schema.Array(
    Schema.Struct({
      id: Schema.String,
      platform: Schema.Literals(['3ds-cia', 'nds-rom']),
      parts: Schema.Array(Schema.Struct({ url: Schema.String, size: byteCount, sha256: Schema.String })),
    }),
  ),
});

// Validate the wire format without stripping optional release metadata.
export const loadPatchManifest = Effect.gen(function* readManifest() {
  const data = yield* json<PatchManifest>('/patcher/manifest.json', { cache: 'no-cache' });
  yield* Schema.decodeEffect(manifestSchema)(data);

  return data;
});

type SaveFilePickerWindow = Window & {
  showSaveFilePicker?: (options: {
    suggestedName: string;
    types: Array<{ description: string; accept: Record<string, string[]> }>;
  }) => Promise<FileSystemFileHandle>;
};

export function supportsSaveFilePicker(): boolean {
  return typeof window !== 'undefined' && 'showSaveFilePicker' in window;
}

export async function promptSaveFileHandle(suggestedName: string): Promise<FileSystemFileHandle | null> {
  const picker = (window as SaveFilePickerWindow).showSaveFilePicker;
  if (!picker) {
    return null;
  }

  const ext = suggestedName.endsWith('.nds') ? '.nds' : '.cia';
  const desc = ext === '.cia' ? 'Nintendo 3DS CIA Package' : 'Nintendo DS ROM';

  return picker.call(window, {
    suggestedName,
    types: [{ description: desc, accept: { 'application/octet-stream': [ext] } }],
  });
}

type WorkerResults = {
  'inspect-file': FileInspectResult;
  'inspect-rom': RomInspectResult;
  'apply-patch': PatchDoneResult;
};

type Job<K extends keyof WorkerResults> = Omit<Extract<WorkerReq, { type: K }>, 'id' | 'type'>;
type Progress = { readonly onProgress?: (p: PatchProgressEvent) => void };

export const PatchWorker = Context.Reference<() => Worker>('guide/PatchWorker', {
  defaultValue: () => getWorker,
});

export class WorkerFailure extends Data.TaggedError('WorkerFailure')<{
  readonly message: string;
  readonly cause?: unknown;
}> {}

type Reply<A> = { id: number } & (
  | { type: 'progress'; progress: PatchProgressEvent }
  | { type: 'done'; result: A }
  | { type: 'error'; error: string; aborted?: boolean }
);

// One subscription per execution. A patch cancellation waits for the worker
// to acknowledge cleanup of partially written files before settling the job.
export const workerTask = Effect.fn('patcher.workerTask')(function* <K extends keyof WorkerResults>(
  type: K,
  input: Job<K>,
  progress?: Progress['onProgress'],
  cancel?: AbortSignal,
) {
  const factory = yield* PatchWorker;
  const worker = yield* Effect.try({
    try: factory,
    catch: (cause) => new WorkerFailure({ message: 'Could not start patcher worker', cause }),
  });
  const id = _reqId++;
  const signal = yield* Effect.abortSignal;
  const sendCancel = () => worker.postMessage({ type: 'cancel', id });
  return yield* Effect.callback<WorkerResults[K], WorkerFailure | DOMException>((resume) => {
    const options = { signal };
    worker.addEventListener(
      'message',
      (event: MessageEvent<Reply<WorkerResults[K]>>) => {
        const msg = event.data;
        if (msg?.id !== id) {
          return;
        }
        if (msg.type === 'progress') {
          progress?.(msg.progress);
        } else if (msg.type === 'done') {
          resume(Effect.succeed(msg.result));
        } else if (msg.type === 'error') {
          const message = workerMessage(msg.error) || 'Patcher operation failed';
          resume(Effect.fail(msg.aborted ? new DOMException(message, 'AbortError') : new WorkerFailure({ message })));
        }
      },
      options,
    );
    worker.addEventListener(
      'error',
      (event) => {
        if (_worker === worker) {
          worker.terminate();
          _worker = null;
        }
        resume(Effect.fail(new WorkerFailure({ message: event.message || 'Patcher worker crashed' })));
      },
      options,
    );
    worker.addEventListener(
      'messageerror',
      () => {
        resume(Effect.fail(new WorkerFailure({ message: 'Failed to decode patcher worker message' })));
      },
      options,
    );
    if (cancel?.aborted) {
      resume(Effect.fail(new DOMException('Patch cancelled', 'AbortError')));
      return;
    }
    cancel?.addEventListener('abort', sendCancel, options);
    try {
      worker.postMessage({ ...input, type, id });
    } catch (error) {
      resume(Effect.fail(new WorkerFailure({ message: 'Failed to send patcher request', cause: error })));
    }
    return Effect.sync(() => {
      if (type === 'apply-patch' && !cancel?.aborted) {
        sendCancel();
      }
    });
  });
}, Effect.scoped);

export async function inspectRomInWorker(
  romFile: File,
  opts: Progress & { expectedSize?: number } = {},
): Promise<RomInspectResult> {
  return Effect.runPromise(workerTask('inspect-rom', { romFile, expectedSize: opts.expectedSize }, opts.onProgress));
}

export async function inspectFileInWorker(file: File, opts: Progress = {}): Promise<FileInspectResult> {
  return Effect.runPromise(workerTask('inspect-file', { file }, opts.onProgress));
}

export interface ApplyPatchJob {
  promise: Promise<PatchDoneResult>;
  cancel: () => void;
}

export function applyPatchInWorker({ onProgress, ...input }: Job<'apply-patch'> & Progress): ApplyPatchJob {
  const controller = new AbortController();
  return {
    promise: Effect.runPromise(workerTask('apply-patch', input, onProgress, controller.signal)),
    cancel: () => controller.abort(),
  };
}

export async function triggerResultDownload(result: PatchDoneResult): Promise<void> {
  if (result.delivery === 'fs-handle') {
    return; // Already saved straight to user-chosen file on disk
  }

  let url = '';
  let cleanupOpfs: (() => Promise<void>) | null = null;

  if (result.delivery === 'opfs' && result.opfsPath) {
    const root = await navigator.storage.getDirectory();
    const { opfsPath } = result;
    const handle = await root.getFileHandle(opfsPath);
    const file = await handle.getFile();
    url = URL.createObjectURL(file);
    cleanupOpfs = async () => {
      try {
        await root.removeEntry(opfsPath);
      } catch {
        /* ignore OPFS cleanup error */
      }
    };
  } else if (result.blob) {
    url = URL.createObjectURL(result.blob);
  } else {
    throw new Error(t('error.download'));
  }

  downloadUrl(url, result.outputFilename);

  // Keep ObjectURL + OPFS file alive long enough for the browser download manager to finish reading
  setTimeout(() => {
    URL.revokeObjectURL(url);
    cleanupOpfs?.().catch(() => undefined);
  }, 120_000);
}

export async function cleanupStaleOpfsTempFiles(): Promise<void> {
  try {
    if (!navigator.storage?.getDirectory) {
      return;
    }

    const root = (await navigator.storage.getDirectory()) as any;

    if (typeof root.entries !== 'function') {
      return;
    }

    for await (const [name] of root.entries()) {
      if (typeof name === 'string' && (name.startsWith('bb2-patch-out-') || name.startsWith('bb2-patch-stage1-'))) {
        try {
          await root.removeEntry(name);
        } catch {
          /* ignore OPFS cleanup error */
        }
      }
    }
  } catch {
    /* ignore OPFS cleanup error */
  }
}

export function formatBytes(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes < 0) {
    return '0 B';
  }

  if (bytes < 1024) {
    return `${bytes} B`;
  }

  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }

  if (bytes < 1024 * 1024 * 1024) {
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  }

  return `${(bytes / (1024 * 1024 * 1024)).toFixed(2)} GB`;
}

function workerMessage(message: string) {
  switch (message) {
    case patcherErrors.codeTable:
      return t('error.codeTable');
    case patcherErrors.patchSource:
      return t('error.patchSource');
    case patcherErrors.overflow:
      return t('error.overflow');
    case patcherErrors.addressEnd:
      return t('error.addressEnd');
    case patcherErrors.streamEnd:
      return t('error.streamEnd');
    case patcherErrors.integerEnd:
      return t('error.integerEnd');
    default:
      return message;
  }
}
