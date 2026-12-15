export interface PatchPart {
  url: string;
  size: number;
  sha256: string;
}

export interface PatchCompanionSpec {
  /** 'chain': Stage 1 applies this patch to the base ROM, then Stage 2 applies our delta to Stage 1's output.
   *  'composite': True 3-way merge — concatenates [base ROM || companion patch] as a virtual source for our delta. */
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
  /** True when this build includes the 84 animated 3D battle backgrounds (requires Cascade White 2 base ROM). */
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
  parts: PatchPart[];
  highlights?: string[];
  installNote?: string;
  savePath?: string;
  titleId?: string;
}

export interface PatchManifest {
  schemaVersion: 1;
  updatedAt: string;
  baseUrl?: string;
  releases: PatchReleaseEntry[];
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
  opfsPath?: string;
  blob?: Blob;
}
