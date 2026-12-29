import type { UnwrittenSaveSummary } from './profile/save-parser';
import type { TrackerCategoryKey } from './guide/tracker';

export const UNWRITTEN_BW1_FLAG_BASE = 0x60_00;
export const UNWRITTEN_BW1_WORK_BASE = 0x60_00;
export const UNWRITTEN_BW1_TRAINER_BASE = 1344;
export const UNWRITTEN_BW1_TRAINER_COUNT = 616;
export const UNWRITTEN_BW1_ZONE_BASE = 1280;
export const UNWRITTEN_WORK_CAMPAIGN_STAGE = 0x51_f0;
export const UNWRITTEN_WORK_IDEOLOGY_CHOICE = 0x51_f1;
export const UNWRITTEN_SINNOH_STORY_WORK = 0x51_da;

const SINNOH_BADGE_THRESHOLDS: readonly number[] = [28, 42, 52, 57, 63, 81, 90, 122];

export function unwrittenSinnohBadgesFromWork(progress: number): number {
  let count = 0;
  for (const threshold of SINNOH_BADGE_THRESHOLDS) {
    if (progress >= threshold) {
      count++;
    }
  }
  return count;
}

export function unwrittenSinnohBadgeMaskFromWork(progress: number): number {
  const count = unwrittenSinnohBadgesFromWork(progress);
  return count > 0 ? (1 << count) - 1 : 0;
}

/** Option A Mainland-first Johto Gym badge bit index in RGNF 0x3F62..0x3F69 for Act III chapters v3-a3-2..v3-a3-9. */
export const ACT3_MAINLAND_BADGE_BITS: readonly number[] = [3, 4, 5, 0, 1, 2, 6, 7];

export interface UnwrittenAct3BossSyncEntry {
  readonly tid: number;
  readonly chalTid?: number;
  readonly trkKey: string;
  readonly canonicalSlug?: string;
  readonly anchorId: string;
  readonly label: string;
  readonly badgeBit?: number;
  readonly storyFlag?: number;
  readonly megaStoneSlug?: string;
  readonly megaStoneItemId?: number;
  readonly megaStoneLabel?: string;
}

const ACT3_GYM_META: Readonly<
  Record<
    number,
    {
      readonly slug: string;
      readonly anchorId: string;
      readonly badgeBit: number;
      readonly megaStoneSlug: string;
      readonly megaStoneItemId: number;
      readonly megaStoneLabel: string;
    }
  >
> = {
  1070: {
    slug: 'morty',
    anchorId: 'v3-a3-boss-morty',
    badgeBit: 3,
    megaStoneSlug: 'sablenite',
    megaStoneItemId: 671,
    megaStoneLabel: 'Sablenite',
  },
  1059: {
    slug: 'chuck',
    anchorId: 'v3-a3-boss-chuck',
    badgeBit: 4,
    megaStoneSlug: 'heracronite',
    megaStoneItemId: 663,
    megaStoneLabel: 'Heracronite',
  },
  1061: {
    slug: 'jasmine',
    anchorId: 'v3-a3-boss-jasmine',
    badgeBit: 5,
    megaStoneSlug: 'steelixite',
    megaStoneItemId: 678,
    megaStoneLabel: 'Steelixite',
  },
  1086: {
    slug: 'falkner',
    anchorId: 'v3-a3-boss-falkner',
    badgeBit: 0,
    megaStoneSlug: 'pidgeotite',
    megaStoneItemId: 679,
    megaStoneLabel: 'Pidgeotite',
  },
  1108: {
    slug: 'bugsy',
    anchorId: 'v3-a3-boss-bugsy',
    badgeBit: 1,
    megaStoneSlug: 'golisopite',
    megaStoneItemId: 725,
    megaStoneLabel: 'Golisopite',
  },
  1141: {
    slug: 'whitney',
    anchorId: 'v3-a3-boss-whitney',
    badgeBit: 2,
    megaStoneSlug: 'lopunnite',
    megaStoneItemId: 683,
    megaStoneLabel: 'Lopunnite',
  },
  1153: {
    slug: 'pryce',
    anchorId: 'v3-a3-boss-pryce',
    badgeBit: 6,
    megaStoneSlug: 'abomasite',
    megaStoneItemId: 657,
    megaStoneLabel: 'Abomasite',
  },
  1213: {
    slug: 'clair',
    anchorId: 'v3-a3-boss-clair',
    badgeBit: 7,
    megaStoneSlug: 'gyaradosite',
    megaStoneItemId: 659,
    megaStoneLabel: 'Gyaradosite',
  },
};

const ACT3_STORY_BOSS_META: Readonly<
  Record<number, { readonly anchorId: string; readonly canonicalSlug?: string; readonly storyFlag: number }>
> = {
  1220: { anchorId: 'v3-a3-boss-pinwheel-plasma', storyFlag: 0x3e_48 },
  1083: { anchorId: 'v3-a3-boss-silver-1', canonicalSlug: 'silver-1', storyFlag: 0x3e_30 },
  1222: { anchorId: 'v3-a3-boss-azalea-plasma', storyFlag: 0x3e_50 },
  1225: { anchorId: 'v3-a3-boss-silver-ilex', storyFlag: 0x3e_32 },
  1245: { anchorId: 'v3-a3-boss-mahogany-rocket-1', storyFlag: 0x3e_35 },
  1246: { anchorId: 'v3-a3-boss-mahogany-rocket-2', storyFlag: 0x3e_36 },
  1224: { anchorId: 'v3-a3-boss-icepath-plasma', storyFlag: 0x3e_54 },
  1205: { anchorId: 'v3-a3-boss-blackthorn-rocket', storyFlag: 0x3e_38 },
  1207: { anchorId: 'v3-a3-boss-proton', storyFlag: 0x3e_33 },
  1247: { anchorId: 'v3-a3-boss-ilex-sentry-1', storyFlag: 0x3e_3a },
  1248: { anchorId: 'v3-a3-boss-ilex-sentry-2', storyFlag: 0x3e_3b },
  1244: { anchorId: 'v3-a3-boss-silver-2', canonicalSlug: 'silver-2', storyFlag: 0x3e_3c },
  1249: { anchorId: 'v3-a3-boss-giovanni', storyFlag: 0x3e_3c },
  // Chapter 10 bosses without a flag of their own use the first story flag set after the battle.
  1214: { anchorId: 'v3-a3-boss-kimono-zuki', storyFlag: 0x3e_70 },
  1215: { anchorId: 'v3-a3-boss-kimono-naoko', storyFlag: 0x3e_71 },
  1216: { anchorId: 'v3-a3-boss-kimono-miki', storyFlag: 0x3e_72 },
  1217: { anchorId: 'v3-a3-boss-kimono-sayo', storyFlag: 0x3e_73 },
  1218: { anchorId: 'v3-a3-boss-kimono-kuni', storyFlag: 0x3e_74 },
  1219: { anchorId: 'v3-a3-boss-roof-grunt', storyFlag: 0x3e_6f },
  1168: { anchorId: 'v3-a3-boss-rt45-rocket', storyFlag: 0x3e_64 },
  1169: { anchorId: 'v3-a3-boss-rt29-rocket', storyFlag: 0x3e_65 },
  1170: { anchorId: 'v3-a3-boss-new-bark-triad', storyFlag: 0x3e_66 },
  1171: { anchorId: 'v3-a3-boss-tohjo-rocket', storyFlag: 0x3e_67 },
  1172: { anchorId: 'v3-a3-boss-gate-driver', storyFlag: 0x3e_68 },
  1173: { anchorId: 'v3-a3-boss-plant-guard', storyFlag: 0x3e_69 },
  1174: { anchorId: 'v3-a3-boss-cell-guard', storyFlag: 0x3e_6a },
  1175: { anchorId: 'v3-a3-boss-plant-triad', storyFlag: 0x3e_6b },
  1176: { anchorId: 'v3-a3-boss-plant-proton', storyFlag: 0x3e_6c },
  1177: { anchorId: 'v3-a3-boss-silph-rocket', storyFlag: 0x3e_6c },
  1178: { anchorId: 'v3-a3-boss-giovanni-today', storyFlag: 0x3e_6e },
  1179: { anchorId: 'v3-a3-boss-giovanni-past', storyFlag: 0x3e_6e },
  1109: { anchorId: 'v3-a3-boss-kanto-brock', storyFlag: 0x3e_77 },
  1110: { anchorId: 'v3-a3-boss-kanto-misty', storyFlag: 0x3e_78 },
  1111: { anchorId: 'v3-a3-boss-kanto-lt-surge', storyFlag: 0x3e_79 },
  1112: { anchorId: 'v3-a3-boss-kanto-erika', storyFlag: 0x3e_7a },
  1146: { anchorId: 'v3-a3-boss-kanto-janine', storyFlag: 0x3e_7b },
  1147: { anchorId: 'v3-a3-boss-kanto-sabrina', storyFlag: 0x3e_7c },
  1181: { anchorId: 'v3-a3-boss-kanto-blaine', storyFlag: 0x3e_7d },
  1182: { anchorId: 'v3-a3-boss-kanto-blue', storyFlag: 0x3e_7e },
};

const ACT3_BOSS_ROWS: ReadonlyArray<readonly [tid: number, chalTid: number | undefined, name: string]> = [
  [1070, 935, 'Morty'],
  [1059, 933, 'Chuck'],
  [1061, 934, 'Jasmine'],
  [1086, 936, 'Falkner'],
  [1108, 937, 'Bugsy'],
  [1141, 939, 'Whitney'],
  [1153, 938, 'Pryce'],
  [1213, 940, 'Clair'],
  [1083, 990, 'Silver #1'],
  [1244, 991, 'Silver #2'],
  [1245, undefined, 'Mahogany Rocket Patrol #1'],
  [1246, undefined, 'Mahogany Rocket Patrol #2'],
  [1205, undefined, 'Blackthorn Rocket Patrol'],
  [1207, 992, 'Executive Proton'],
  [1247, undefined, 'Ilex Siege Rocket Sentry #1'],
  [1248, undefined, 'Ilex Siege Rocket Sentry #2'],
  [1249, 993, 'Team Rocket Boss Giovanni'],
  [1220, undefined, 'Pinwheel Neo Plasma Straggler'],
  [1222, undefined, 'Azalea Neo Plasma Defector'],
  [1225, undefined, 'Silver (Ilex Forest)'],
  [1224, undefined, 'Ice Path Neo Plasma Veteran'],
  [1214, undefined, 'Kimono Girl Zuki'],
  [1215, undefined, 'Kimono Girl Naoko'],
  [1216, undefined, 'Kimono Girl Miki'],
  [1217, undefined, 'Kimono Girl Sayo'],
  [1218, undefined, 'Kimono Girl Kuni'],
  [1219, undefined, 'Bell Tower Rocket Grunt'],
  [1168, undefined, 'Route 45 Rocket Patrol'],
  [1169, undefined, 'Route 29 Rocket Patrol'],
  [1170, undefined, 'Shadow Triad (New Bark Town)'],
  [1171, undefined, 'Tohjo Falls Rocket Grunt'],
  [1172, undefined, 'Reception Gate Rocket Driver'],
  [1173, undefined, 'Power Plant Rocket Guard'],
  [1174, undefined, 'Power Plant Cell Guard'],
  [1175, undefined, 'Shadow Triad (Power Plant)'],
  [1176, undefined, 'Executive Proton (Power Plant)'],
  [1177, undefined, 'Silph Co. Rocket Grunt'],
  [1178, undefined, 'Giovanni (Silph Co., today)'],
  [1179, undefined, 'Giovanni (Silph Co., three years ago)'],
  [1109, undefined, 'Brock (Pewter Gym)'],
  [1110, undefined, 'Misty (Cerulean Gym)'],
  [1111, undefined, 'Lt. Surge (Vermilion Gym)'],
  [1112, undefined, 'Erika (Celadon Gym)'],
  [1146, undefined, 'Janine (Fuchsia Gym)'],
  [1147, undefined, 'Sabrina (Saffron Gym)'],
  [1181, undefined, 'Blaine (Seafoam Gym)'],
  [1182, undefined, 'Blue (Viridian Gym)'],
];

export const ACT3_BOSS_ENTRIES: ReadonlyArray<UnwrittenAct3BossSyncEntry> = ACT3_BOSS_ROWS.map(
  ([tid, chalTid, name]) => {
    const gym = ACT3_GYM_META[tid];
    const story = ACT3_STORY_BOSS_META[tid];
    const canonicalSlug = gym?.slug ?? story?.canonicalSlug;
    const entry: {
      tid: number;
      chalTid?: number;
      trkKey: string;
      canonicalSlug?: string;
      anchorId: string;
      label: string;
      badgeBit?: number;
      storyFlag?: number;
      megaStoneSlug?: string;
      megaStoneItemId?: number;
      megaStoneLabel?: string;
    } = {
      tid,
      trkKey: `boss:v3a3_${tid}`,
      anchorId: gym?.anchorId ?? story?.anchorId ?? `v3-a3-boss-${tid}`,
      label: name,
    };
    if (chalTid !== undefined) {
      entry.chalTid = chalTid;
    }
    if (canonicalSlug !== undefined) {
      entry.canonicalSlug = canonicalSlug;
    }
    if (gym?.badgeBit !== undefined) {
      entry.badgeBit = gym.badgeBit;
    }
    if (story?.storyFlag !== undefined) {
      entry.storyFlag = story.storyFlag;
    }
    if (gym?.megaStoneSlug) {
      entry.megaStoneSlug = gym.megaStoneSlug;
      entry.megaStoneItemId = gym.megaStoneItemId;
      entry.megaStoneLabel = gym.megaStoneLabel;
    }
    return entry;
  },
);

export const ACT3_BOSS_BY_TID: ReadonlyMap<number, UnwrittenAct3BossSyncEntry> = new Map(
  ACT3_BOSS_ENTRIES.flatMap((entry) => {
    const pairs: Array<[number, UnwrittenAct3BossSyncEntry]> = [[entry.tid, entry]];
    if (entry.chalTid !== undefined) {
      pairs.push([entry.chalTid, entry]);
    }
    return pairs;
  }),
);

export const ACT3_GYM_BY_SLUG: ReadonlyMap<string, UnwrittenAct3BossSyncEntry> = new Map(
  ACT3_BOSS_ENTRIES.flatMap((entry) =>
    entry.badgeBit !== undefined && entry.canonicalSlug ? ([[entry.canonicalSlug, entry]] as const) : [],
  ),
);

/** Companion alias keys for boss checkboxes (e.g., boss:morty <-> boss:v3a3_1070, boss:silver-1 <-> boss:v3a3_1083). */
export const UNWRITTEN_BOSS_KEY_ALIASES: ReadonlyMap<string, string> = new Map(
  ACT3_BOSS_ENTRIES.flatMap((entry) =>
    entry.canonicalSlug
      ? ([
          [entry.trkKey, `boss:${entry.canonicalSlug}`],
          [`boss:${entry.canonicalSlug}`, entry.trkKey],
        ] as const)
      : [],
  ),
);

/** Act III boss keys (`boss:v3a3_*`) that alias an existing canonical Vol. II `boss:<slug>` key. */
export const ACT3_ALIAS_BOSS_KEYS: ReadonlySet<string> = new Set(
  ACT3_BOSS_ENTRIES.flatMap((entry) => (entry.canonicalSlug ? [entry.trkKey] : [])),
);

interface Act1BossLookupEntry {
  readonly id: string;
  readonly trkKey: string;
  readonly label: string;
}

const ACT1_BOSS_ROWS: ReadonlyArray<readonly [id: string, name: string, tids: ReadonlyArray<number>]> = [
  ['bw1_gym1_striaton', 'Striaton Trio (Cilan / Chili / Cress)', [11, 12, 13]],
  ['bw1_gym2_lenora', 'Leader Lenora (Nacrene Gym)', [21]],
  ['bw1_gym3_burgh', 'Leader Burgh (BW1 Castelia Gym)', [22]],
  ['bw1_gym4_elesa', 'Leader Elesa (BW1 Nimbasa Roller Coaster)', [23]],
  ['bw1_gym5_clay', 'Leader Clay (BW1 Driftveil Gym)', [24]],
  ['bw1_gym6_skyla', 'Leader Skyla (BW1 Mistralton Cannon Gym)', [25]],
  ['bw1_gym7_brycen', 'Leader Brycen (Icirrus Ice Gym)', [131]],
  ['bw1_gym8_drayden', 'Leader Drayden / Iris (BW1 Opelucid Gym)', [132, 133]],
  ['bw1_e4_shauntal', 'Elite Four Shauntal (BW1)', [228]],
  ['bw1_e4_grimsley', 'Elite Four Grimsley (BW1)', [230]],
  ['bw1_e4_marshal', 'Elite Four Marshal (BW1)', [229]],
  ['bw1_e4_caitlin', 'Elite Four Caitlin (BW1)', [231]],
  ['bw1_climax_n', "King N (N's Castle Throne Room)", [586, 587]],
  ['bw1_climax_ghetsis', "Team Plasma Leader Ghetsis (N's Castle)", [232]],
  ['bw1_bianca_nuvema', 'Bianca (Nuvema Town)', [59, 60, 61]],
  ['bw1_cheren_nuvema', 'Cheren (Nuvema Town)', [53, 54, 55]],
  ['bw1_bianca_r2', 'Bianca (Route 2)', [498, 499, 500]],
  ['bw1_cheren_school', 'Cheren (Trainers’ School)', [287, 288, 289]],
  ['bw1_cheren_r3', 'Cheren (Route 3)', [56, 57, 58]],
  ['bw1_n_accumula', 'N (Accumula Town)', [64]],
  ['bw1_n_nacrene', 'N (Nacrene Museum Plaza)', [65]],
  ['bw1_bianca_r4', 'Bianca (Route 4)', [507, 508, 509]],
  ['bw1_cheren_r4', 'Cheren (Route 4)', [403, 404, 405]],
  ['bw1_n_nimbasa', 'N (Nimbasa Ferris Wheel)', [89]],
  ['bw1_cheren_r5', 'Cheren (Route 5)', [90, 91, 92]],
  ['bw1_bianca_driftveil', 'Bianca (Driftveil Gate)', [491, 492, 493]],
  ['bw1_n_chargestone', 'N (Chargestone Cave)', [218]],
  ['bw1_cheren_twist', 'Cheren (Twist Mountain)', [539, 540, 541]],
  ['bw1_bianca_r8', 'Bianca (Route 8)', [494, 495, 496]],
  ['bw1_cheren_r10', 'Cheren (Route 10)', [588, 589, 590]],
  ['bw1_post_bianca', 'Bianca (Nuvema Lab Postgame)', [594, 595, 596]],
  ['bw1_post_cheren', 'Cheren (Victory Road Postgame)', [591, 592, 593]],
  ['bw1_post_e4_rematch', 'BW1 Elite Four Rematches', [563, 564, 565, 566]],
  ['bw1_post_alder', 'Champion Alder (BW1 Postgame)', [407]],
  ['bw1_post_cynthia', 'Champion Cynthia (Undella Villa)', [567]],
  ['bw1_post_morimoto', 'Game Freak Morimoto (Castelia)', [542]],
];

/** Maps raw BW1 trainer ID (0..615) -> Act I boss tracker entry (`boss:bw1_*`). */
export const ACT1_BOSS_BY_RAW_TID: ReadonlyMap<number, Act1BossLookupEntry> = new Map(
  ACT1_BOSS_ROWS.flatMap(([id, name, tids]) =>
    tids.map((tid) => [tid, { id, trkKey: `boss:${id}`, label: name }] as const),
  ),
);

/** Act I Mega Stone rewards mapped from item ID to ki_app slug & label. */
export const ACT1_MEGA_STONE_BY_ITEM_ID: Readonly<Record<number, readonly [string, string]>> = {
  685: ['ki_app:megastones:beedrillite', 'Beedrillite'],
  665: ['ki_app:megastones:manectite', 'Manectite'],
  682: ['ki_app:megastones:cameruptite', 'Cameruptite'],
  655: ['ki_app:megastones:aerodactylite', 'Aerodactylite'],
  693: ['ki_app:megastones:froslassite', 'Froslassite'],
  641: ['ki_app:megastones:ampharosite', 'Ampharosite'],
  722: ['ki_app:megastones:golurkite', 'Golurkite'],
  676: ['ki_app:megastones:sharpedonite', 'Sharpedonite'],
  673: ['ki_app:megastones:galladite', 'Galladite'],
  674: ['ki_app:megastones:audinite', 'Audinite'],
  652: ['ki_app:megastones:tyranitarite', 'Tyranitarite'],
};

/** Distinct Act III tracker keys not already counted in Vol. II TRK_TOTALS_INIT or ACT_ONE_KEYS. */
export const ACT_THREE_EXTRA_KEYS: ReadonlyMap<string, TrackerCategoryKey> = new Map([
  // 37 story-only Act III bosses (the 8 Johto Gyms + Silver #1/#2 already exist in Vol. II totals)
  ...ACT3_BOSS_ENTRIES.flatMap((entry) => (!entry.canonicalSlug ? ([[entry.trkKey, 'boss']] as const) : [])),
  // 5 Act III HM-restore StageReward pills
  ['v3a3hm:hm01', 'ki'],
  ['v3a3hm:hm02', 'ki'],
  ['v3a3hm:hm03', 'ki'],
  ['v3a3hm:hm04', 'ki'],
  ['v3a3hm:hm05', 'ki'],
  // 42 Act III chapter objectives (v3-a3-1..v3-a3-10)
  ...[4, 4, 4, 4, 4, 4, 4, 3, 5, 6].flatMap((count, idx) =>
    Array.from({ length: count }, (_, oi) => [`obj:v3-a3-${idx + 1}:${oi}`, 'obj'] as const),
  ),
]);

/** Resolve any Act I (1344..1959) or Act III (933..1249) trainer ID to all matching tracker keys + metadata. */
export function resolveUnwrittenTrainerSync(tid: number): {
  readonly keys: ReadonlyArray<readonly [string, string]>;
  readonly anchorId?: string;
  readonly label?: string;
} | null {
  if (tid >= UNWRITTEN_BW1_TRAINER_BASE && tid < UNWRITTEN_BW1_TRAINER_BASE + UNWRITTEN_BW1_TRAINER_COUNT) {
    const rawTid = tid - UNWRITTEN_BW1_TRAINER_BASE;
    const boss = ACT1_BOSS_BY_RAW_TID.get(rawTid);
    if (boss) {
      return {
        keys: [
          [boss.trkKey, boss.label],
          [`v3tr:${rawTid}`, boss.label],
        ],
        label: boss.label,
      };
    }
    return {
      keys: [[`v3tr:${rawTid}`, `Act I Trainer #${rawTid}`]],
      label: `Act I Trainer #${rawTid}`,
    };
  }
  const act3 = ACT3_BOSS_BY_TID.get(tid);
  if (act3) {
    const keys: Array<readonly [string, string]> = [[act3.trkKey, act3.label]];
    if (act3.canonicalSlug) {
      keys.push([`boss:${act3.canonicalSlug}`, act3.label]);
    }
    return { keys, anchorId: act3.anchorId, label: act3.label };
  }
  return null;
}

const ACT1_CHAPTER_EVENTS: ReadonlyArray<readonly [number, ReadonlyArray<string>]> = [
  [
    0,
    [
      'v3-ev-390-1',
      'v3-ev-392-3',
      'v3-ev-396-1',
      'v3-ev-389-14',
      'v3-ev-317-5',
      'v3-ev-398-8',
      'v3-ev-accumula-n',
      'v3-ev-319-1',
      'v3-ev-6-14',
      'v3-ev-152-5',
    ],
  ],
  [1, ['v3-ev-321-8', 'v3-ev-wellspring-tag', 'v3-ev-16-10', 'v3-ev-17-16', 'v3-ev-dragon-skull']],
  [2, ['v3-ev-155-12', 'v3-ev-155-21', 'v3-ev-31-4', 'v3-ev-28-19', 'v3-ev-castelia-plasma', 'v3-ev-56-1']],
  [3, ['v3-ev-ancient-keystone', 'v3-ev-62-1', 'v3-ev-77-11', 'v3-ev-62-20', 'v3-ev-ferris-wheel']],
  [4, ['v3-ev-329-5', 'v3-ev-96-8', 'v3-ev-cold-storage', 'v3-ev-96-9', 'v3-ev-route6-bianca']],
  [5, ['v3-ev-195-7', 'v3-ev-195-1', 'v3-ev-chargestone-n', 'v3-ev-107-8', 'v3-ev-celestial-bell', 'v3-ev-107-13']],
  [
    6,
    [
      'v3-ev-198-2',
      'v3-ev-202-1',
      'v3-ev-113-1',
      'v3-ev-113-2',
      'v3-ev-205-1',
      'v3-ev-210-1',
      'v3-ev-212-1',
      'v3-ev-dragonspiral',
      'v3-ev-158-3',
      'v3-ev-16-7',
      'v3-ev-keldeo-moor',
      'v3-ev-254-12',
    ],
  ],
  [
    7,
    [
      'v3-ev-120-1',
      'v3-ev-123-1',
      'v3-ev-120-17',
      'v3-ev-356-2',
      'v3-ev-route10-ogerpon',
      'v3-ev-214-4',
      'v3-ev-144-1',
      'v3-ev-264-1',
      'v3-ev-273-1',
      'v3-ev-ns-castle-climax',
    ],
  ],
];

export interface UnwrittenSyncInput {
  readonly unwritten: UnwrittenSaveSummary | null | undefined;
  readonly activeFlags: ReadonlySet<number>;
  readonly workVars: Readonly<Record<number, number>>;
  readonly trainerWins: ReadonlySet<number>;
  readonly visitedZones: ReadonlySet<number>;
  readonly zoneId: number | null | undefined;
  readonly johtoBadgeMask: number;
  readonly ownedItemIds: ReadonlySet<number>;
  readonly caughtIds: ReadonlySet<number>;
}

/**
 * Evaluates 100% of Unwritten Act I and Act III tracker keys (bosses, trainers,
 * story events, chapter objectives, HM restores, and Mega Stones) from live
 * 3DS LiveSync state or a parsed 2 MiB save.
 */
export function evaluateUnwrittenProgress(input: UnwrittenSyncInput): Array<[string, string]> {
  const out: Array<[string, string]> = [];
  const seen = new Set<string>();
  const add = (key: string, label: string): void => {
    if (!seen.has(key)) {
      seen.add(key);
      out.push([key, label]);
    }
  };

  const {
    unwritten,
    activeFlags,
    workVars,
    trainerWins,
    visitedZones,
    zoneId,
    johtoBadgeMask,
    ownedItemIds,
    caughtIds,
  } = input;
  const stage = Math.max(unwritten?.campaignStage ?? 0, Number(workVars[UNWRITTEN_WORK_CAMPAIGN_STAGE] ?? 0));
  const jMask = johtoBadgeMask || 0;
  const hasFlag = (f: number): boolean => activeFlags.has(f);
  const hasWin = (...tids: Array<number>): boolean => tids.some((t) => trainerWins.has(t));
  const hasBw1Win = (...rawTids: Array<number>): boolean =>
    rawTids.some(
      (t) => trainerWins.has(UNWRITTEN_BW1_TRAINER_BASE + t) || activeFlags.has(UNWRITTEN_BW1_FLAG_BASE + 0x05_f0 + t),
    );
  const hasZone = (...zids: Array<number>): boolean => zids.some((z) => z === zoneId || visitedZones.has(z));
  const hasBw1Zone = (...rawZids: Array<number>): boolean =>
    rawZids.some((z) => {
      const rel = UNWRITTEN_BW1_ZONE_BASE + z;
      return rel === zoneId || visitedZones.has(rel);
    });
  const hasJBadge = (bit: number): boolean => Boolean(jMask & (1 << bit)) || hasFlag(0x3f_62 + bit);
  const act3Active = Boolean(unwritten) && (stage >= 3 || jMask !== 0 || hasFlag(0x3e_20) || hasFlag(0x3e_43));

  // 1. Act III Bosses (38 bosses: 8 Johto Gyms + 2 Silvers + 28 story battles)
  for (const entry of ACT3_BOSS_ENTRIES) {
    const defeatedByWin = hasWin(entry.tid) || (entry.chalTid !== undefined && hasWin(entry.chalTid));
    const defeatedByBadge = entry.badgeBit !== undefined && hasJBadge(entry.badgeBit);
    const defeatedByFlag = entry.storyFlag !== undefined && hasFlag(entry.storyFlag);
    if (defeatedByWin || defeatedByBadge || defeatedByFlag) {
      add(entry.trkKey, entry.label);
      if (entry.canonicalSlug) {
        add(`boss:${entry.canonicalSlug}`, entry.label);
      }
      if (entry.megaStoneSlug && entry.megaStoneLabel && (defeatedByBadge || defeatedByWin)) {
        add(`ki_app:megastones:${entry.megaStoneSlug}`, entry.megaStoneLabel);
      }
    }
  }

  // Johto Gym Mega Stones also sync directly from bag/owned item IDs
  for (const entry of ACT3_BOSS_ENTRIES) {
    if (
      entry.megaStoneItemId &&
      entry.megaStoneSlug &&
      entry.megaStoneLabel &&
      ownedItemIds.has(entry.megaStoneItemId)
    ) {
      add(`ki_app:megastones:${entry.megaStoneSlug}`, entry.megaStoneLabel);
    }
  }

  // 2. Act III HM Restore Stage Pills (v3a3hm:hm01..hm05)
  const trueEnding = stage >= 6;
  if (hasJBadge(3) || trueEnding) {
    add('v3a3hm:hm03', 'HM03 Surf Restored (Morty)');
  }
  if (hasJBadge(4) || trueEnding) {
    add('v3a3hm:hm02', 'HM02 Fly Restored (Chuck)');
  }
  if (hasJBadge(0) || trueEnding) {
    add('v3a3hm:hm04', 'HM04 Strength Restored (Falkner)');
  }
  if (hasJBadge(1) || trueEnding) {
    add('v3a3hm:hm01', 'HM01 Cut Restored (Bugsy)');
  }
  if (hasJBadge(7) || trueEnding) {
    add('v3a3hm:hm05', 'HM05 Waterfall & HM06 Dive Restored (Clair)');
  }

  // 3. Act III Story Events (all 31 EventCards: ev:v3-a3-ev-*)
  const s301 = hasFlag(0x3e_20) || hasFlag(0x3e_43) || hasFlag(0x3e_47) || stage >= 4 || jMask !== 0;
  const s302b = hasFlag(0x3e_47) || hasFlag(0x3e_21) || hasFlag(0x3e_2c) || stage >= 4 || jMask !== 0;
  const s303 = hasFlag(0x3e_21) || hasFlag(0x3e_2c) || hasZone(1024, 1025, 1044, 1046) || stage >= 4 || jMask !== 0;
  const s304 = s303;
  const s305 = hasFlag(0x3e_22) || hasFlag(0x3e_2d) || hasJBadge(3) || stage >= 4;
  const s305a = hasFlag(0x3e_4a) || hasJBadge(4) || stage >= 4;
  const s305b = hasFlag(0x3e_4c) || hasJBadge(0) || stage >= 4;
  const s305c = hasFlag(0x3e_4e) || hasFlag(0x3e_30) || hasJBadge(0) || stage >= 4;
  const s305e = hasFlag(0x3e_50) || hasWin(1222) || hasJBadge(1) || stage >= 4;
  const s305f = hasFlag(0x3e_32) || hasFlag(0x3e_31) || hasJBadge(2) || stage >= 4;
  const s306 = hasFlag(0x3e_23) || hasFlag(0x3e_2e) || hasJBadge(6) || stage >= 4;
  const s306b = hasFlag(0x3e_52) || hasJBadge(6) || stage >= 4;
  const s306c = hasFlag(0x3e_54) || hasWin(1224) || hasJBadge(7) || stage >= 4;
  const s306d = hasFlag(0x3e_33) || hasWin(1207, 992) || stage >= 4;
  const s307 = hasFlag(0x3e_24) || stage >= 4;
  const s308a = hasFlag(0x3e_3c) || hasWin(1249, 993) || stage >= 5;
  const s309 = stage >= 5;
  // Chapter 10 only runs forward, so each later flag also proves the scenes before it.
  const train = hasFlag(0x3e_6e) || s309;
  const silphDoor = hasFlag(0x3e_6d) || train;
  const joined = hasFlag(0x3e_6b) || silphDoor;
  const lightsOut = hasFlag(0x3e_69) || joined;
  const shelter = hasFlag(0x3e_68) || lightsOut;
  const tohjo = hasFlag(0x3e_67) || shelter;
  const newBark = hasFlag(0x3e_66) || tohjo;
  const wing = hasFlag(0x3e_75) || newBark;
  const hoOh = newBark || (hasFlag(0x3e_6f) && caughtIds.has(250));
  const s310 = stage >= 6;
  const s311 = stage >= 6;

  if (act3Active) {
    const act3Events: ReadonlyArray<readonly [string, string, boolean]> = [
      ['ev:v3-a3-ev-s3-01', 'S3-01: Fresh Start & Bianca’s Nuvema Lead', s301],
      ['ev:v3-a3-ev-s3-02b', 'S3-02B: Hilbert’s Mom Reveals the Johto Lead', s302b],
      ['ev:v3-a3-ev-s3-03', 'S3-03: Chartering the Boat with N', s303],
      ['ev:v3-a3-ev-s3-04', 'S3-04: Dark Lighthouse & Inland Route North', s304],
      ['ev:v3-a3-ev-s3-05', 'S3-05: N Rendezvous in the Burned Tower', s305],
      ['ev:v3-a3-ev-s3-04a', 'S3-05A: Colress’s Seaward Scan', s305a],
      ['ev:v3-a3-ev-s3-04b', 'S3-05B: N Heading East Toward Violet', s305b],
      ['ev:v3-a3-ev-s3-05b', 'S3-05C: N Outside Sprout Tower', s305c],
      ['ev:v3-a3-ev-s3-05c', 'S3-05E: Neo Plasma & Team Rocket Handoff', s305e],
      ['ev:v3-a3-ev-s3-05a', 'S3-05F: Kurt’s Warning & Celebi’s Startle', s305f],
      ['ev:v3-a3-ev-s3-06', 'S3-06: Rocket Patrols, Colress & N', s306],
      ['ev:v3-a3-ev-s3-06b', 'S3-06B: N & Silver Clash at Lake of Rage', s306b],
      ['ev:v3-a3-ev-s3-06c', 'S3-06C: Colress & Neo Plasma Ambush', s306c],
      ['ev:v3-a3-ev-s3-06a', 'S3-06D: Executive Proton’s Blockade', s306d],
      ['ev:v3-a3-ev-s3-07', 'S3-07: N Finds Hilbert, and Celebi Calls for Help', s307],
      ['ev:v3-a3-ev-s3-08a', 'S3-08A: Rocket Takes N & Hilbert', s308a],
      ['ev:v3-a3-ev-s3-08b', 'S3-08B: Morty & the Five Kimono Girls', wing],
      ['ev:v3-a3-ev-s3-08c', 'S3-08C: Ho-Oh Answers the Wing', hoOh],
      ['ev:v3-a3-ev-s3-08d', 'S3-08D: Professor Elm’s Storeroom', newBark],
      ['ev:v3-a3-ev-s3-08e', 'S3-08E: Giovanni’s Old Hideout', tohjo],
      ['ev:v3-a3-ev-s3-08f', 'S3-08F: Blue & the Jammer Truck', shelter],
      ['ev:v3-a3-ev-s3-08g', 'S3-08G: The Shelter at Viridian Gym', shelter],
      ['ev:v3-a3-ev-s3-08h', 'S3-08H: Lights Out', lightsOut],
      ['ev:v3-a3-ev-s3-08i', 'S3-08I: Hilbert’s Escape', joined],
      ['ev:v3-a3-ev-s3-08j', 'S3-08J: Rosa & Hilbert Join Up', joined],
      ['ev:v3-a3-ev-s3-08k', 'S3-08K: The Open Door', silphDoor],
      ['ev:v3-a3-ev-s3-08l', 'S3-08L: Two Giovannis', train],
      ['ev:v3-a3-ev-s3-08m', 'S3-08M: Taking Celebi Home', train],
      ['ev:v3-a3-ev-s3-08', 'S3-09: Return #1 at Giant Chasm', s309],
      ['ev:v3-a3-ev-s3-09', 'S3-10: N & Hilbert’s Farewell at the Shrine', s310],
      ['ev:v3-a3-ev-s3-10', 'S3-11: Refusing the Split & Post Game', s311],
    ];
    for (const [k, lbl, ok] of act3Events) {
      if (ok) {
        add(k, lbl);
      }
    }

    // 4. Act III Chapter Objectives (all 42: obj:v3-a3-1:0 .. obj:v3-a3-10:5)
    const act3Objectives: ReadonlyArray<readonly [string, string, boolean]> = [
      // Ch. 1: Aspertia & Nuvema Lead
      ['obj:v3-a3-1:0', 'Act III Ch. 1 · Fresh Start Partner', s301],
      ['obj:v3-a3-1:1', 'Act III Ch. 1 · Pinwheel Neo Plasma Straggler', hasFlag(0x3e_48) || hasWin(1220) || s302b],
      ['obj:v3-a3-1:2', 'Act III Ch. 1 · Hilbert’s Mom in Nuvema Town', s302b],
      ['obj:v3-a3-1:3', 'Act III Ch. 1 · Castelia Pier Departure with N', s303],
      // Ch. 2: Ecruteak & Morty
      ['obj:v3-a3-2:0', 'Act III Ch. 2 · Olivine Harbor Arrival', s304],
      [
        'obj:v3-a3-2:1',
        'Act III Ch. 2 · Routes 39, 38 & Ecruteak Approach',
        hasZone(1046, 1045, 1044, 1092, 1043) || s305,
      ],
      ['obj:v3-a3-2:2', 'Act III Ch. 2 · Burned Tower Rendezvous with N', s305],
      ['obj:v3-a3-2:3', 'Act III Ch. 2 · Fog Badge (Morty)', hasJBadge(3)],
      // Ch. 3: Cianwood & Chuck
      ['obj:v3-a3-3:0', 'Act III Ch. 3 · Surf Across Routes 40 & 41', hasZone(1061, 1080, 1079) || s305a],
      ['obj:v3-a3-3:1', 'Act III Ch. 3 · Route 47, Cliff Cave & Route 48', hasZone(1246, 1247, 1228) || hasJBadge(4)],
      ['obj:v3-a3-3:2', 'Act III Ch. 3 · Colress on Cianwood Beach', s305a],
      ['obj:v3-a3-3:3', 'Act III Ch. 3 · Storm Badge (Chuck)', hasJBadge(4)],
      // Ch. 4: Olivine & Jasmine
      ['obj:v3-a3-4:0', 'Act III Ch. 4 · Whirl Islands Scouting', hasZone(1250) || hasJBadge(5)],
      ['obj:v3-a3-4:1', 'Act III Ch. 4 · Glitter Lighthouse SecretPotion', hasZone(1062, 1076) || hasJBadge(5)],
      ['obj:v3-a3-4:2', 'Act III Ch. 4 · Mineral Badge (Jasmine)', hasJBadge(5)],
      ['obj:v3-a3-4:3', 'Act III Ch. 4 · N in Olivine Plaza', s305b],
      // Ch. 5: Violet & Falkner
      ['obj:v3-a3-5:0', 'Act III Ch. 5 · N Outside Sprout Tower', s305c],
      [
        'obj:v3-a3-5:1',
        'Act III Ch. 5 · Silver #1 (Sprout Tower 3F)',
        hasFlag(0x3e_30) || hasWin(1083, 990) || hasJBadge(0),
      ],
      [
        'obj:v3-a3-5:2',
        'Act III Ch. 5 · Eastern Loop Scouting',
        hasZone(1033, 1032, 1031, 1027, 1028, 1048) || hasJBadge(0),
      ],
      ['obj:v3-a3-5:3', 'Act III Ch. 5 · Zephyr Badge (Falkner)', hasJBadge(0)],
      // Ch. 6: Azalea & Bugsy
      ['obj:v3-a3-6:0', 'Act III Ch. 6 · Route 32, Union Cave & Azalea', hasZone(1036, 1113, 1037, 1038) || s305e],
      ['obj:v3-a3-6:1', 'Act III Ch. 6 · Azalea Neo Plasma Defector', s305e],
      ['obj:v3-a3-6:2', 'Act III Ch. 6 · Kurt’s House & Ilex Shrine', s305f],
      ['obj:v3-a3-6:3', 'Act III Ch. 6 · Hive Badge (Bugsy)', hasJBadge(1)],
      // Ch. 7: Goldenrod & Whitney
      ['obj:v3-a3-7:0', 'Act III Ch. 7 · Cut Through Ilex Forest to Goldenrod', hasZone(1039, 1040) || hasJBadge(2)],
      ['obj:v3-a3-7:1', 'Act III Ch. 7 · Route 35 & Goldenrod Prep', hasZone(1041, 1129, 1146) || hasJBadge(2)],
      ['obj:v3-a3-7:2', 'Act III Ch. 7 · Plain Badge (Whitney)', hasJBadge(2)],
      ['obj:v3-a3-7:3', 'Act III Ch. 7 · Radio Tower 6F (Colress & N)', s306],
      // Ch. 8: Mahogany & Pryce
      [
        'obj:v3-a3-8:0',
        'Act III Ch. 8 · Mahogany Rocket Patrols #1 & #2',
        (hasFlag(0x3e_35) && hasFlag(0x3e_36)) || (hasWin(1245) && hasWin(1246)) || hasJBadge(6),
      ],
      ['obj:v3-a3-8:1', 'Act III Ch. 8 · Lake of Rage (N & Silver)', s306b],
      ['obj:v3-a3-8:2', 'Act III Ch. 8 · Glacier Badge (Pryce)', hasJBadge(6)],
      // Ch. 9: Clair, Dragon's Den & the Siege
      ['obj:v3-a3-9:0', 'Act III Ch. 9 · Ice Path Neo Plasma Veteran', s306c],
      [
        'obj:v3-a3-9:1',
        'Act III Ch. 9 · Blackthorn Rocket Patrol & Proton',
        s306d || (hasFlag(0x3e_38) && hasFlag(0x3e_33)),
      ],
      ['obj:v3-a3-9:2', 'Act III Ch. 9 · Rising Badge (Clair)', hasJBadge(7)],
      ['obj:v3-a3-9:3', 'Act III Ch. 9 · Hilbert Found in Dragon’s Den', s307],
      ['obj:v3-a3-9:4', 'Act III Ch. 9 · Ilex Forest Siege (Silver #2 & Giovanni)', s308a],
      // Ch. 10: Ho-Oh, Kanto & the Returns
      ['obj:v3-a3-10:0', 'Act III Ch. 10 · Rainbow Wing (Kimono Girls)', wing],
      ['obj:v3-a3-10:1', 'Act III Ch. 10 · Ho-Oh Caught', hoOh],
      ['obj:v3-a3-10:2', 'Act III Ch. 10 · Viridian Gym Shelter', shelter],
      ['obj:v3-a3-10:3', 'Act III Ch. 10 · Power Plant Escape & Proton', hasWin(1176) || hasFlag(0x3e_6c) || silphDoor],
      ['obj:v3-a3-10:4', 'Act III Ch. 10 · Two Giovannis at Silph Co.', train],
      ['obj:v3-a3-10:5', 'Act III Ch. 10 · Return #1 & Return #2', s311],
    ];
    for (const [k, lbl, ok] of act3Objectives) {
      if (ok) {
        add(k, lbl);
      }
    }
  }

  // 5. Act I (BW1) Progression: Badges, Bosses, Trainers, HMs, Gifts, Events, Objectives
  if (unwritten) {
    const bw1Mask = unwritten.bw1BadgeMask || 0;
    const bw1Done = Boolean(unwritten.bw1Completed);
    const hasB1 = (bit: number): boolean => bw1Done || Boolean(bw1Mask & (1 << bit));

    // All BW1 trainer wins -> boss:bw1_* and v3tr:*
    for (const [rawTid, entry] of ACT1_BOSS_BY_RAW_TID) {
      if (hasBw1Win(rawTid)) {
        add(entry.trkKey, entry.label);
        add(`v3tr:${rawTid}`, entry.label);
      }
    }
    for (const tid of trainerWins) {
      if (tid >= UNWRITTEN_BW1_TRAINER_BASE && tid < UNWRITTEN_BW1_TRAINER_BASE + UNWRITTEN_BW1_TRAINER_COUNT) {
        const rawTid = tid - UNWRITTEN_BW1_TRAINER_BASE;
        add(`v3tr:${rawTid}`, `Act I Trainer #${rawTid}`);
      }
    }

    // Act I E4 & Climax flags from header_flags / bw1Completed
    if (unwritten.bw1E4Cleared || bw1Done) {
      add('boss:bw1_e4_shauntal', 'Shauntal (Act I)');
      add('boss:bw1_e4_grimsley', 'Grimsley (Act I)');
      add('boss:bw1_e4_marshal', 'Marshal (Act I)');
      add('boss:bw1_e4_caitlin', 'Caitlin (Act I)');
    }
    if (bw1Done) {
      add('boss:bw1_climax_n', 'King N (Act I)');
      add('boss:bw1_climax_ghetsis', 'Ghetsis (Act I)');
    }

    // Act I Vaulted Mega Stones & Ancient Key Stone
    if (unwritten.bw1MegaRingClaimed) {
      add('ki_app:tools:keystone', 'Ancient Key Stone');
      add('ev:v3-ev-ancient-keystone', 'Ancient Key Stone Discovery');
    }
    if (unwritten.bw1LibertyPassClaimed) {
      add('ev:v3-ev-liberty-pass', 'Liberty Pass Claimed');
    }
    for (const itemId of unwritten.bw1MegaStones ?? []) {
      const hit = ACT1_MEGA_STONE_BY_ITEM_ID[itemId];
      if (hit) {
        add(hit[0], hit[1]);
      }
    }

    // Act I HMs (v3hm:hm01..hm04)
    if (hasB1(0) || ownedItemIds.has(420)) {
      add('v3hm:hm01', 'Act I · HM01 Cut');
    }
    if (hasB1(3) || ownedItemIds.has(423)) {
      add('v3hm:hm04', 'Act I · HM04 Strength');
    }
    if (hasB1(4) || hasBw1Win(491, 492, 493) || ownedItemIds.has(421)) {
      add('v3hm:hm02', 'Act I · HM02 Fly');
    }
    if (hasB1(6) || hasBw1Win(539, 540, 541) || ownedItemIds.has(422)) {
      add('v3hm:hm03', 'Act I · HM03 Surf');
    }

    // Act I Starter & Spotlight Gifts
    if (unwritten.bw1Starter || (unwritten.bw1Started && (bw1Mask !== 0 || hasBw1Win(59, 60, 61, 53, 54, 55)))) {
      add('gift:choice:v3-gf-starter', 'Act I · Unova Starter');
    }
    if (caughtIds.has(511) || caughtIds.has(513) || caughtIds.has(515)) {
      add('gift:choice:v3-gf-dreamyard-monkey', 'Act I · Dreamyard Elemental Monkey');
    }
    if (caughtIds.has(564) || caughtIds.has(566)) {
      add('gift:choice:v3-gf-relic-fossil', 'Act I · Relic Castle Fossil');
    }
    if (caughtIds.has(636) && (hasB1(6) || bw1Done)) {
      add('ev:v3-gf-route18-larvesta', 'Act I · Route 18 Larvesta Egg');
    }

    // Act I Story Events (ev:v3-ev-*) cleared when their chapter badge is earned (or bw1Completed)
    for (const [badgeBit, eventIds] of ACT1_CHAPTER_EVENTS) {
      if (hasB1(badgeBit)) {
        for (const evId of eventIds) {
          add(`ev:${evId}`, `Act I Event · ${evId}`);
        }
      }
    }
    if (hasBw1Win(407)) {
      for (const evId of [
        'v3-ev-390-4',
        'v3-ev-389-15',
        'v3-ev-263-1',
        'v3-ev-challengers-cave',
        'v3-ev-152-8',
        'v3-ev-342-4',
      ]) {
        add(`ev:${evId}`, `Act I Postgame Event · ${evId}`);
      }
    }

    // Act I Chapter Objectives (all 38: obj:v3-ch-1:0 .. obj:v3-ch-9:4)
    const act1Objectives: ReadonlyArray<readonly [string, string, boolean]> = [
      // v3-ch-1
      [
        'obj:v3-ch-1:0',
        'Act I Ch. 1 · Starter & Bedroom Rivals',
        Boolean(unwritten.bw1Starter || hasBw1Win(59, 60, 61, 53, 54, 55) || hasB1(0)),
      ],
      ['obj:v3-ch-1:1', 'Act I Ch. 1 · N in Accumula Town', hasBw1Win(64) || hasB1(0)],
      ['obj:v3-ch-1:2', 'Act I Ch. 1 · Routes 1–2 & Dreamyard Monkey', hasBw1Zone(317, 319, 152) || hasB1(0)],
      ['obj:v3-ch-1:3', 'Act I Ch. 1 · Trio Badge (Striaton Gym)', hasB1(0)],
      // v3-ch-2
      ['obj:v3-ch-2:0', 'Act I Ch. 2 · Wellspring Cave Plasma', hasBw1Zone(324, 325) || hasB1(1)],
      ['obj:v3-ch-2:1', 'Act I Ch. 2 · Route 3 & Pinwheel Outer', hasBw1Zone(321, 154) || hasB1(1)],
      ['obj:v3-ch-2:2', 'Act I Ch. 2 · N Outside Nacrene Museum', hasBw1Win(65) || hasB1(1)],
      ['obj:v3-ch-2:3', 'Act I Ch. 2 · Basic Badge (Lenora)', hasB1(1)],
      // v3-ch-3
      ['obj:v3-ch-3:0', 'Act I Ch. 3 · Dragon Skull & Skyarrow Bridge', hasBw1Zone(155, 31) || hasB1(2)],
      ['obj:v3-ch-3:1', 'Act I Ch. 3 · Castelia City & Plasma Rescue', hasBw1Zone(28, 32, 56) || hasB1(2)],
      ['obj:v3-ch-3:2', 'Act I Ch. 3 · Insect Badge (Burgh)', hasB1(2)],
      [
        'obj:v3-ch-3:3',
        'Act I Ch. 3 · Liberty Pass & Route 4 Rivals',
        Boolean(unwritten.bw1LibertyPassClaimed || hasBw1Win(507, 508, 509, 403, 404, 405) || hasB1(3)),
      ],
      // v3-ch-4
      [
        'obj:v3-ch-4:0',
        'Act I Ch. 4 · Ancient Key Stone (Desert Resort)',
        Boolean(unwritten.bw1MegaRingClaimed || hasB1(3)),
      ],
      ['obj:v3-ch-4:1', 'Act I Ch. 4 · Desert Resort & Relic Castle Fossil', hasBw1Zone(157, 158, 160) || hasB1(3)],
      ['obj:v3-ch-4:2', 'Act I Ch. 4 · Nimbasa City & N at Ferris Wheel', hasBw1Win(89) || hasB1(3)],
      ['obj:v3-ch-4:3', 'Act I Ch. 4 · Bolt Badge (Elesa)', hasB1(3)],
      // v3-ch-5
      ['obj:v3-ch-5:0', 'Act I Ch. 5 · Cheren on Route 5 & Driftveil', hasBw1Win(90, 91, 92) || hasB1(4)],
      ['obj:v3-ch-5:1', 'Act I Ch. 5 · Cold Storage Plasma Hideout', hasBw1Zone(96) || hasB1(4)],
      ['obj:v3-ch-5:2', 'Act I Ch. 5 · Quake Badge (Clay)', hasB1(4)],
      ['obj:v3-ch-5:3', 'Act I Ch. 5 · Bianca at Route 6 Gate (HM02 Fly)', hasBw1Win(491, 492, 493) || hasB1(5)],
      // v3-ch-6
      ['obj:v3-ch-6:0', 'Act I Ch. 6 · Chargestone Cave & N', hasBw1Win(218) || hasB1(5)],
      ['obj:v3-ch-6:1', 'Act I Ch. 6 · Route 7 & Celestial Tower', hasBw1Zone(337, 338, 341) || hasB1(5)],
      ['obj:v3-ch-6:2', 'Act I Ch. 6 · Jet Badge (Skyla)', hasB1(5)],
      ['obj:v3-ch-6:3', 'Act I Ch. 6 · Mistralton Prep & TMs', hasBw1Zone(107) || hasB1(6)],
      // v3-ch-7
      ['obj:v3-ch-7:0', 'Act I Ch. 7 · Twist Mountain & HM03 Surf', hasBw1Win(539, 540, 541) || hasB1(6)],
      ['obj:v3-ch-7:1', 'Act I Ch. 7 · Freeze Badge (Brycen)', hasB1(6)],
      ['obj:v3-ch-7:2', 'Act I Ch. 7 · Mistralton Cave & Moor of Icirrus', hasBw1Zone(346, 345) || hasB1(7)],
      ['obj:v3-ch-7:3', 'Act I Ch. 7 · Dragonspiral Tower & Relic Castle', hasBw1Zone(205, 210, 212) || hasB1(7)],
      // v3-ch-8
      ['obj:v3-ch-8:0', 'Act I Ch. 8 · Legend Badge (Opelucid Gym)', hasB1(7)],
      [
        'obj:v3-ch-8:1',
        'Act I Ch. 8 · Route 10 & Cheren',
        hasBw1Win(588, 589, 590) || Boolean(unwritten.bw1E4Cleared) || bw1Done,
      ],
      [
        'obj:v3-ch-8:2',
        'Act I Ch. 8 · Victory Road',
        hasBw1Zone(214, 218, 222, 226) || Boolean(unwritten.bw1E4Cleared) || bw1Done,
      ],
      ['obj:v3-ch-8:3', 'Act I Ch. 8 · Act I Elite Four', Boolean(unwritten.bw1E4Cleared) || bw1Done],
      ['obj:v3-ch-8:4', 'Act I Ch. 8 · N’s Castle & Ghetsis', bw1Done],
      // v3-ch-9 (Act I Post Game)
      [
        'obj:v3-ch-9:0',
        'Act I Post Game · Return to Hilbert’s House',
        bw1Done && (hasBw1Zone(390, 389, 342) || hasBw1Win(594, 595, 596, 407)),
      ],
      [
        'obj:v3-ch-9:1',
        'Act I Post Game · Eastern Unova Routes 11–15',
        bw1Done && (hasBw1Zone(349, 350, 351, 352, 353, 263) || hasBw1Win(407)),
      ],
      [
        'obj:v3-ch-9:2',
        'Act I Post Game · Challenger’s Cave, Giant Chasm & P2 Lab',
        bw1Done && (hasBw1Win(407) || hasBw1Zone(152)),
      ],
      [
        'obj:v3-ch-9:3',
        'Act I Post Game · Cynthia, Cheren & Morimoto',
        hasBw1Win(567) || hasBw1Win(591, 592, 593) || hasBw1Win(542),
      ],
      ['obj:v3-ch-9:4', 'Act I Post Game · Elite Four Rematch & Champion Alder', hasBw1Win(407)],
    ];
    for (const [k, lbl, ok] of act1Objectives) {
      if (ok) {
        add(k, lbl);
      }
    }
  }

  const sinnohProgress = Number(workVars[UNWRITTEN_SINNOH_STORY_WORK] ?? 0);
  if (sinnohProgress > 0) {
    const sBadges = unwrittenSinnohBadgesFromWork(sinnohProgress);
    const sinnohObjectives: ReadonlyArray<readonly [string, string, boolean]> = [
      ['obj:v3-sinnoh:0', 'Sinnoh · Twinleaf & Route 201 Starter', sinnohProgress >= 9],
      ['obj:v3-sinnoh:1', 'Sinnoh · Coal, Forest, Relic & Cobble Badges', sBadges >= 4],
      ['obj:v3-sinnoh:2', 'Sinnoh · Fen, Mine, Icicle & Giratina', sinnohProgress >= 115],
      ['obj:v3-sinnoh:3', 'Sinnoh · Beacon Badge & Champion Cynthia', sinnohProgress >= 137],
      ['obj:v3-sinnoh:4', 'Sinnoh · Battle Zone & National Dex', sinnohProgress >= 138],
    ];
    for (const [k, lbl, ok] of sinnohObjectives) {
      if (ok) {
        add(k, lbl);
      }
    }
  }

  return out;
}
