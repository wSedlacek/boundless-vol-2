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
