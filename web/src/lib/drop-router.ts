export type DroppedFileKind = 'save' | 'rom' | 'patch' | 'unknown';

export interface ClassifiedDrop<T extends { name?: string }> {
  saveFile: T | null;
  romFile: T | null;
  patchFile: T | null;
  unknownFiles: Array<T>;
}

const SAVE_EXT_RE = /\.(sav|dsv|srm)$/i;
const ROM_EXT_RE = /\.(nds|dsi|srl)$/i;
const PATCH_EXT_RE = /(\.(vcdiff|xdelta)\.gz|\.(vcdiff|xdelta|delta|patch|gz))$/i;

export function classifyDroppedFile(file: { name?: string } | null | undefined): DroppedFileKind {
  const name = (file?.name || '').trim();

  if (!name) {
    return 'unknown';
  }

  if (SAVE_EXT_RE.test(name)) {
    return 'save';
  }

  if (ROM_EXT_RE.test(name)) {
    return 'rom';
  }

  if (PATCH_EXT_RE.test(name)) {
    return 'patch';
  }

  return 'unknown';
}

export function classifyDroppedFiles<T extends { name?: string }>(files: ReadonlyArray<T>): ClassifiedDrop<T> {
  let saveFile: T | null = null;
  let romFile: T | null = null;
  let patchFile: T | null = null;
  const unknownFiles: Array<T> = [];

  for (const file of files) {
    const kind = classifyDroppedFile(file);

    if (kind === 'save' && !saveFile) {
      saveFile = file;
    } else if (kind === 'rom' && !romFile) {
      romFile = file;
    } else if (kind === 'patch' && !patchFile) {
      patchFile = file;
    } else if (kind === 'unknown') {
      unknownFiles.push(file);
    }
  }

  return { saveFile, romFile, patchFile, unknownFiles };
}

export function isFileDragEvent(e: DragEvent | null | undefined): boolean {
  const dt = e?.dataTransfer;

  if (!dt) {
    return false;
  }

  if (dt.types && [...dt.types].includes('Files')) {
    return true;
  }

  if (dt.items && [...dt.items].some((it) => it.kind === 'file')) {
    return true;
  }

  return Boolean(dt.files && dt.files.length > 0);
}

export function extractDroppedFiles(dt: DataTransfer | null | undefined): Array<File> {
  if (!dt) {
    return [];
  }

  if (dt.files && dt.files.length > 0) {
    return [...dt.files];
  }

  if (dt.items && dt.items.length > 0) {
    const out: Array<File> = [];

    for (let i = 0; i < dt.items.length; i++) {
      const item = dt.items[i];

      if (item?.kind === 'file') {
        const f = item.getAsFile();

        if (f) {
          out.push(f);
        }
      }
    }

    return out;
  }

  return [];
}
