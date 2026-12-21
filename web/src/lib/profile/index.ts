export {
  DESMUME_FOOTER_MAGIC,
  DESMUME_FOOTER_SIZE,
  GEN5_CHAR_MAP,
  NAT_NAMES,
  PK5_PERMS,
  RAW_SAVE_SIZE,
  VOL3_SAVE_SIZE,
  SaveParseError,
  TYPE_NAMES,
  crc16,
  decodePk5,
  normBb2InternalSpecies,
  normWireSpecies,
  parseBb2Save,
  parseBb2SaveEffect,
  parseVol3Metadata,
  readAscii,
  readU16Str,
  stripDesmumeFooter,
  trainerIdFromFlag,
} from './save-parser';
export type {
  LiveBattleMon,
  LiveBattleOpponent,
  LiveBattleState,
  ParsedMon,
  ParsedSave,
  SaveParseOptions,
  StoredBox,
  Vol3SaveSummary,
} from './save-parser';
export {
  BATTLE_MON_FLAGS,
  BATTLE_STATUS_LABELS,
  GENDER_GLYPHS,
  applyLiveBattleUpdate,
  decodeBattleMon,
  formatGenderBadgeHtml,
  formatGenderChar,
  formatGenderLabel,
  formatGenderSuffix,
  normalizeLiveBattle,
  normalizeMonGender,
  normalizeWireMon,
} from './battle-wire';
export type { MonGenderCode, MonGenderInput } from './battle-wire';

export {
  CameraMediaProvider,
  CameraUnavailableError,
  acquireCameraStream,
  buildQrCropPasses,
  createCameraSessionController,
  stopStreamTracks,
} from './qr-scanner';
export type {
  CameraConstraints,
  CameraSessionController,
  CameraSessionHandle,
  CameraStreamAcquirer,
  MediaStreamLike,
  MediaTrackLike,
  QrCropPass,
} from './qr-scanner';

export {
  LIVESYNC_BURST_MS,
  LIVESYNC_INITIAL_RETRY_MS,
  LIVESYNC_MAX_RETRY_MS,
  LIVESYNC_RETRY_FACTOR,
  computeReconnectDelayMs,
  createBurstCoalescer,
  liveSyncReconnectSchedule,
  nextReconnectDelayMs,
} from './livesync-service';
export type { BurstCoalescer } from './livesync-service';
