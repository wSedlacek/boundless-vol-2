export interface PatchPart {
  url: string;
  size: number;
  sha256: string;
}

export interface PatchReleaseEntry {
  id: string;
  title: string;
  subtitle: string;
  badge?: string;
  version: string;
  platform: '3ds-cia' | 'nds-rom';
  featured?: boolean;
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

export interface PatchProgressEvent {
  phase: 'verify-rom' | 'download-patch' | 'apply-patch' | 'finalize';
  fraction: number;
  bytesDone: number;
  bytesTotal: number;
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
