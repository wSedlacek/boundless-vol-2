import type { JsonValue } from './guide/tracker';

/** Every key the guide persists. Renaming one abandons data players already saved. */
export const STORAGE_KEYS = {
  tracker: 'unwritten_tracker_v1',
  trackerHideDone: 'unwritten_tracker_hide_v1',
  trackerPctUnwritten: 'unwritten_trk_pct_v1',
  edition: 'unwritten_guide_edition_v1',
  difficulty: 'bb2_guide_diff',
  starter: 'bb2_guide_starter',
  theme: 'bb2_guide_theme',
  lang: 'bb2_guide_lang_v1',
  giftChoices: 'bb2_guide_gift_choices_v1',
  mapLayers: 'bb2-map-layers',
  profile: 'unwritten_profile_v1',
  legacyProfile: 'bb2_pf_v1',
  shinyHunt: 'unwritten_shinyhunt_v1',
  shinyPro: 'bb2_sh_pro_v1',
  favoriteShinies: 'bb2_pf_fav_shinies_v1',
  liveHost: 'unwritten_livesync_host',
  legacyLiveHost: 'bb2_ls_host_v1',
  livePeers: 'unwritten_livesync_peers_v1',
  liveRecentHosts: 'unwritten_livesync_recent_hosts',
  liveAutoFollow: 'unwritten_ls_autofollow_v1',
  unovaConnect: 'unwritten_unova_connect_v1',
  recentSearches: 'bb2_universal_search_recent_v1',
  obsLayout: 'bb2_obs_layout_v1',
  storyPins: 'bb2_adv_pins_v1',
  trainerDraft: 'unwritten.trainer.draft',
} as const;

const previousKeys = {
  tracker: 'bb2_vol2_tracker_v1',
  trackerHideDone: 'bb2_vol2_tracker_hide_v1',
  trackerPctUnwritten: 'bb2_trk_pct_vol3_v1',
  profile: 'bb2_vol2_profile_v1',
  shinyHunt: 'bb2_vol2_shinyhunt_v1',
  liveHost: 'bb2_vol2_livesync_host',
  livePeers: 'bb2_vol2_livesync_peers_v1',
  liveRecentHosts: 'bb2_vol2_livesync_recent_hosts',
  liveAutoFollow: 'bb2_vol2_ls_autofollow_v1',
  unovaConnect: 'bb2_vol2_unova_connect_v1',
  trainerDraft: 'vol2.trainer.draft',
} as const;

export function migrateGuideStorage(storage: Pick<Storage, 'getItem' | 'setItem'>) {
  const marker = 'unwritten_storage_migrated_v1';
  if (storage.getItem(marker)) {
    return;
  }
  for (const name of Object.keys(previousKeys) as Array<keyof typeof previousKeys>) {
    const key = STORAGE_KEYS[name];
    if (storage.getItem(key) !== null) {
      continue;
    }
    let value = storage.getItem(previousKeys[name]);
    if (name === 'trackerPctUnwritten') {
      value ??= storage.getItem('bb2_trk_pct_v1');
    }
    if (value === null) {
      continue;
    }
    if (name === 'tracker' || name === 'profile') {
      try {
        const record: Record<string, JsonValue> = JSON.parse(value);
        if (!record || typeof record !== 'object' || Array.isArray(record)) {
          continue;
        }
        if (name === 'profile' && 'vol3' in record) {
          if (!('unwritten' in record)) {
            record['unwritten'] = record['vol3'];
          }
          delete record['vol3'];
        }
        if (name === 'tracker') {
          for (const [old, progress] of Object.entries(record)) {
            const next = old.replace(/(^|:)vol3-/, '$1unwritten-').replace(/(^|:)v3-lm-/, '$1uw-lm-');
            if (next !== old) {
              if (!(next in record)) {
                record[next] = progress;
              }
              delete record[old];
            }
          }
        }
        value = JSON.stringify(record);
      } catch {
        continue;
      }
    }
    storage.setItem(key, value);
  }
  storage.setItem(marker, '1');
}

try {
  if (typeof localStorage !== 'undefined') {
    migrateGuideStorage(localStorage);
  }
} catch {
  // Leave the marker unset so a later load can retry after quota or privacy failures.
}

/** Reads never throw. Storage can be blocked, full or absent during server rendering. */
export function readStored(key: string): string | null {
  try {
    return typeof localStorage === 'undefined' ? null : localStorage.getItem(key);
  } catch {
    return null;
  }
}

/** Returns false when the browser refused the write. */
export function writeStored(key: string, value: string): boolean {
  try {
    localStorage.setItem(key, value);
    return true;
  } catch {
    return false;
  }
}

export function removeStored(key: string): void {
  try {
    localStorage.removeItem(key);
  } catch {
    // Blocked storage has nothing to remove.
  }
}
