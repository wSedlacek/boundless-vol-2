import type {
  FileInspectResult,
  PatchDoneResult,
  PatchManifest,
  PatchPart,
  PatchProgressEvent,
  PatchReleaseEntry,
  RomInspectResult,
} from './patcher-types';

let _worker: Worker | null = null;
let _reqId = 1;

function getWorker(): Worker {
  if (!_worker) {
    _worker = new Worker(new URL('./patcher-worker.ts', import.meta.url), { type: 'module' });
  }
  return _worker;
}

export function resolvePartUrl(partUrl: string, baseUrl?: string): string {
  if (/^https?:\/\//i.test(partUrl) || partUrl.startsWith('/')) {
    return partUrl;
  }
  if (baseUrl) {
    const cleanBase = baseUrl.endsWith('/') ? baseUrl : `${baseUrl}/`;
    return new URL(partUrl.replace(/^\.\//, ''), cleanBase).toString();
  }
  return new URL(partUrl, window.location.href).toString();
}

export function resolveReleaseParts(release: PatchReleaseEntry, manifest?: PatchManifest | null): PatchPart[] {
  return (release.parts || []).map((p) => ({
    ...p,
    url: resolvePartUrl(p.url, manifest?.baseUrl),
  }));
}

export async function loadPatchManifest(): Promise<PatchManifest | null> {
  try {
    const res = await fetch('./patcher/manifest.json', { cache: 'no-cache' });
    if (!res.ok) return null;
    const data = (await res.json()) as PatchManifest;
    if (!data || data.schemaVersion !== 1 || !Array.isArray(data.releases)) return null;
    return data;
  } catch {
    return null;
  }
}

export function supportsSaveFilePicker(): boolean {
  return typeof window !== 'undefined' && typeof (window as any).showSaveFilePicker === 'function';
}

export async function promptSaveFileHandle(suggestedName: string): Promise<any | null> {
  if (!supportsSaveFilePicker()) return null;
  const ext = suggestedName.endsWith('.nds') ? '.nds' : '.cia';
  const desc = ext === '.cia' ? 'Nintendo 3DS CIA Package' : 'Nintendo DS ROM';
  return (window as any).showSaveFilePicker({
    suggestedName,
    types: [{ description: desc, accept: { 'application/octet-stream': [ext] } }],
  });
}

export function inspectRomInWorker(
  romFile: File,
  opts: { expectedSize?: number; onProgress?: (p: PatchProgressEvent) => void } = {},
): Promise<RomInspectResult> {
  const worker = getWorker();
  const id = _reqId++;

  return new Promise<RomInspectResult>((resolve, reject) => {
    const onMessage = (ev: MessageEvent) => {
      const msg = ev.data;
      if (!msg || msg.id !== id) return;
      if (msg.type === 'progress') {
        opts.onProgress?.(msg.progress);
      } else if (msg.type === 'done') {
        cleanup();
        resolve(msg.result as RomInspectResult);
      } else if (msg.type === 'error') {
        cleanup();
        reject(new Error(msg.error || 'ROM inspection failed'));
      }
    };
    const onError = (ev: ErrorEvent) => {
      cleanup();
      reject(new Error(ev.message || 'Patcher worker crashed'));
    };
    const cleanup = () => {
      worker.removeEventListener('message', onMessage);
      worker.removeEventListener('error', onError);
    };
    worker.addEventListener('message', onMessage);
    worker.addEventListener('error', onError);
    worker.postMessage({
      type: 'inspect-rom',
      id,
      romFile,
      expectedSize: opts.expectedSize,
    });
  });
}

export function inspectFileInWorker(
  file: File,
  opts: { onProgress?: (p: PatchProgressEvent) => void } = {},
): Promise<FileInspectResult> {
  const worker = getWorker();
  const id = _reqId++;

  return new Promise<FileInspectResult>((resolve, reject) => {
    const onMessage = (ev: MessageEvent) => {
      const msg = ev.data;
      if (!msg || msg.id !== id) return;
      if (msg.type === 'progress') {
        opts.onProgress?.(msg.progress);
      } else if (msg.type === 'done') {
        cleanup();
        resolve(msg.result as FileInspectResult);
      } else if (msg.type === 'error') {
        cleanup();
        reject(new Error(msg.error || 'File inspection failed'));
      }
    };
    const onError = (ev: ErrorEvent) => {
      cleanup();
      reject(new Error(ev.message || 'Patcher worker crashed'));
    };
    const cleanup = () => {
      worker.removeEventListener('message', onMessage);
      worker.removeEventListener('error', onError);
    };
    worker.addEventListener('message', onMessage);
    worker.addEventListener('error', onError);
    worker.postMessage({
      type: 'inspect-file',
      id,
      file,
    });
  });
}

export interface ApplyPatchJob {
  promise: Promise<PatchDoneResult>;
  cancel: () => void;
}

export function applyPatchInWorker(opts: {
  romFile: File;
  virtualRomSize?: number;
  companionFile?: File;
  companionMode?: 'chain' | 'composite';
  companionStage1ExpectedSize?: number;
  companionStage1ExpectedSha256?: string;
  companionStage1Label?: string;
  localPatchFile?: File;
  parts?: PatchPart[];
  totalPatchSize?: number;
  expectedOutputSize?: number;
  expectedOutputSha256?: string;
  outputFilename: string;
  saveHandle?: any;
  onProgress?: (p: PatchProgressEvent) => void;
}): ApplyPatchJob {
  const worker = getWorker();
  const id = _reqId++;

  const promise = new Promise<PatchDoneResult>((resolve, reject) => {
    const onMessage = (ev: MessageEvent) => {
      const msg = ev.data;
      if (!msg || msg.id !== id) return;
      if (msg.type === 'progress') {
        opts.onProgress?.(msg.progress);
      } else if (msg.type === 'done') {
        cleanup();
        resolve(msg.result as PatchDoneResult);
      } else if (msg.type === 'error') {
        cleanup();
        const err = new Error(msg.error || 'Patching failed');
        if (msg.aborted) err.name = 'AbortError';
        reject(err);
      }
    };
    const onError = (ev: ErrorEvent) => {
      cleanup();
      reject(new Error(ev.message || 'Patcher worker crashed'));
    };
    const cleanup = () => {
      worker.removeEventListener('message', onMessage);
      worker.removeEventListener('error', onError);
    };
    worker.addEventListener('message', onMessage);
    worker.addEventListener('error', onError);
    worker.postMessage({
      type: 'apply-patch',
      id,
      romFile: opts.romFile,
      virtualRomSize: opts.virtualRomSize,
      companionFile: opts.companionFile,
      companionMode: opts.companionMode,
      companionStage1ExpectedSize: opts.companionStage1ExpectedSize,
      companionStage1ExpectedSha256: opts.companionStage1ExpectedSha256,
      companionStage1Label: opts.companionStage1Label,
      localPatchFile: opts.localPatchFile,
      parts: opts.parts,
      totalPatchSize: opts.totalPatchSize,
      expectedOutputSize: opts.expectedOutputSize,
      expectedOutputSha256: opts.expectedOutputSha256,
      outputFilename: opts.outputFilename,
      saveHandle: opts.saveHandle,
    });
  });

  return {
    promise,
    cancel: () => {
      worker.postMessage({ type: 'cancel', id });
    },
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
    const handle = await root.getFileHandle(result.opfsPath);
    const file = await handle.getFile();
    url = URL.createObjectURL(file);
    cleanupOpfs = async () => {
      try {
        await root.removeEntry(result.opfsPath!);
      } catch {}
    };
  } else if (result.blob) {
    url = URL.createObjectURL(result.blob);
  } else {
    throw new Error('No output payload available to download.');
  }

  const a = document.createElement('a');
  a.href = url;
  a.download = result.outputFilename;
  a.style.display = 'none';
  document.body.appendChild(a);
  a.click();
  a.remove();

  // Keep ObjectURL + OPFS file alive long enough for the browser download manager to finish reading
  setTimeout(() => {
    URL.revokeObjectURL(url);
    cleanupOpfs?.();
  }, 120_000);
}

export async function cleanupStaleOpfsTempFiles(): Promise<void> {
  try {
    if (!navigator.storage?.getDirectory) return;
    const root = (await navigator.storage.getDirectory()) as any;
    if (typeof root.entries !== 'function') return;
    for await (const [name] of root.entries()) {
      if (
        typeof name === 'string' &&
        (name.startsWith('bb2-patch-out-') || name.startsWith('bb2-patch-stage1-'))
      ) {
        try {
          await root.removeEntry(name);
        } catch {}
      }
    }
  } catch {}
}

export function formatBytes(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes < 0) return '0 B';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  if (bytes < 1024 * 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  return `${(bytes / (1024 * 1024 * 1024)).toFixed(2)} GB`;
}
