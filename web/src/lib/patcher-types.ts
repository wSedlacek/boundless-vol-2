export interface PatchPart {
  url: string;
  size: number;
  sha256: string;
}

export interface PatchCompanionSpec {
  /** 'chain': Stage 1 applies this patch to the base ROM, then Stage 2 applies our delta to Stage 1's output.
   *  'composite': True 3-way merge  -  concatenates [base ROM || companion patch] as a virtual source for our delta. */
  mode: 'chain' | 'composite';
  id: string;
  title: string;
  filename: string;
  size: number;
  sha256: string;
  stage1OutputSize?: number;
  stage1OutputSha256?: string;
  stage1OutputLabel?: string;
  downloadUrl?: string;
  downloadLabel?: string;
  description?: string;
}

export interface PatchReleaseEntry {
  id: string;
  title: string;
  subtitle: string;
  badge?: string;
  version: string;
  platform: '3ds-cia' | 'nds-rom';
  featured?: boolean;
  /** Legacy metadata for local patch manifests; public builds use native backgrounds. */
  has3dBackgrounds?: boolean;
  inputHint?: string;
  companionPatch?: PatchCompanionSpec;
  builtAt?: string;
  outputFilename: string;
  outputSize: number;
  outputSha256: string;
  expectedInputTitle: string;
  expectedInputGameCode: string;
  expectedInputSize: number;
  expectedInputSha256: string;
  patchSize: number;
  patchUncompressedSize?: number;
  patchSha256?: string;
  parts: Array<PatchPart>;
  highlights?: Array<string>;
  installNote?: string;
  savePath?: string;
  titleId?: string;
}

export interface PatchManifest {
  schemaVersion: 1;
  updatedAt: string;
  baseUrl?: string;
  releases: Array<PatchReleaseEntry>;
}

export interface RomInspectResult {
  fileName: string;
  fileSize: number;
  virtualSize: number;
  isTrimmed: boolean;
  headerTitle: string;
  gameCode: string;
  makerCode: string;
  rawSha256: string;
  paddedSha256: string;
}

export interface FileInspectResult {
  fileName: string;
  fileSize: number;
  sha256: string;
}

export interface PatchProgressEvent {
  phase: 'verify-rom' | 'stage-1' | 'download-patch' | 'apply-patch' | 'finalize';
  fraction: number;
  bytesDone: number;
  bytesTotal: number;
  stageIndex?: number;
  stageCount?: number;
  downloadBytes?: number;
  downloadTotal?: number;
  outputBytes?: number;
  outputTotal?: number;
  speedBps?: number;
  detail: string;
}

export interface PatchDoneResult {
  outputFilename: string;
  outputBytes: number;
  outputSha256: string;
  sha256Verified: boolean | null;
  windows: number;
  elapsedMs: number;
  delivery: 'fs-handle' | 'opfs' | 'blob';
  opfsPath?: string | undefined;
  blob?: Blob | undefined;
}

export interface SyncAccessHandleLike {
  write(buffer: ArrayBufferView, options?: { at?: number }): number | undefined;
  read(buffer: ArrayBufferView, options?: { at?: number }): number | undefined;
  flush(): void;
  close(): void;
  truncate(newSize: number): void;
  getSize(): number;
}

export interface WritableStreamLike {
  write(data: Uint8Array): Promise<void>;
  close(): Promise<void>;
  abort?(): Promise<void>;
}

export interface FileHandleLike {
  createWritable?(): Promise<WritableStreamLike>;
  createSyncAccessHandle?(): Promise<SyncAccessHandleLike>;
}

export type WorkerReq =
  | {
      type: 'inspect-rom';
      id: number;
      romFile: File;
      expectedSize?: number | undefined;
    }
  | {
      type: 'inspect-file';
      id: number;
      file: File;
    }
  | {
      type: 'apply-patch';
      id: number;
      romFile: File;
      virtualRomSize?: number | undefined;
      companionFile?: File | undefined;
      companionMode?: 'chain' | 'composite' | undefined;
      companionStage1ExpectedSize?: number | undefined;
      companionStage1ExpectedSha256?: string | undefined;
      companionStage1Label?: string | undefined;
      localPatchFile?: File | undefined;
      parts?: Array<PatchPart> | undefined;
      totalPatchSize?: number | undefined;
      expectedOutputSize?: number | undefined;
      expectedOutputSha256?: string | undefined;
      outputFilename: string;
      saveHandle?: FileHandleLike | undefined;
    }
  | {
      type: 'cancel';
      id: number;
    };
