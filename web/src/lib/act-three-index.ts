export interface ActThreeStop {
  readonly id: string;
  readonly label: string;
  readonly isBoss: boolean;
}

export interface ActThreeIndexItem {
  readonly id: string;
  readonly chNum: string;
  readonly code: string;
  readonly shortLabel: string;
  readonly title: string;
  readonly capLabel: string;
  readonly accent: string;
  readonly guidance: string;
  readonly stops: ReadonlyArray<ActThreeStop>;
}

export const ACT_THREE_CHAPTERS: ReadonlyArray<ActThreeIndexItem> = [
  {
    id: 'v3-a3-1',
    chNum: '01',
    code: 'III-01',
    shortLabel: 'J1',
    title: 'Aspertia & Nuvema Lead',
    capLabel: 'Cap 18',
    accent: '#10b981',
    guidance:
      'Pick Grookey, Fennekin, or Popplio at Lv 5, visit Hilbert’s Mom in Nuvema Town, and sail from Castelia Pier with N.',
    stops: [
      { id: 'v3-a3-zone-427', label: 'Aspertia City', isBoss: false },
      { id: 'v3-a3-zone-155', label: 'Pinwheel Forest Inner (East)', isBoss: false },
      { id: 'v3-a3-zone-15502', label: 'Pinwheel Forest Inner (West)', isBoss: false },
      { id: 'v3-a3-zone-154', label: 'Pinwheel Forest Outer', isBoss: false },
      { id: 'v3-a3-boss-pinwheel-plasma', label: 'Pinwheel Neo Plasma Straggler', isBoss: true },
      { id: 'v3-a3-zone-16', label: 'Nacrene City', isBoss: false },
      { id: 'v3-a3-zone-321', label: 'Route 3', isBoss: false },
      { id: 'v3-a3-zone-324', label: 'Wellspring Cave', isBoss: false },
      { id: 'v3-a3-zone-6', label: 'Striaton City', isBoss: false },
      { id: 'v3-a3-zone-152', label: 'Dreamyard', isBoss: false },
      { id: 'v3-a3-zone-319', label: 'Route 2', isBoss: false },
      { id: 'v3-a3-zone-397', label: 'Accumula Town', isBoss: false },
      { id: 'v3-a3-zone-317', label: 'Route 1', isBoss: false },
      { id: 'v3-a3-zone-389', label: 'Nuvema Town', isBoss: false },
      { id: 'v3-a3-zone-32', label: 'Castelia City', isBoss: false },
    ],
  },
  {
    id: 'v3-a3-2',
    chNum: '02',
    code: 'III-02',
    shortLabel: 'J2',
    title: 'Ecruteak & Morty',
    capLabel: 'Cap 24',
    accent: '#7c3aed',
    guidance:
      'Head north from Olivine across Routes 39 and 38 into Ecruteak, meet N inside Burned Tower 1F, and defeat Morty for Sablenite and HM03 Surf.',
    stops: [
      { id: 'v3-a3-zone-1024', label: 'Olivine City', isBoss: false },
      { id: 'v3-a3-zone-1046', label: 'Route 39', isBoss: false },
      { id: 'v3-a3-zone-1045', label: 'Route 38', isBoss: false },
      { id: 'v3-a3-zone-1044', label: 'Ecruteak City', isBoss: false },
      { id: 'v3-a3-zone-1092', label: 'Burned Tower 1F', isBoss: false },
      { id: 'v3-a3-zone-1093', label: 'Burned Tower B1F', isBoss: false },
      { id: 'v3-a3-zone-1043', label: 'Route 37', isBoss: false },
      { id: 'v3-a3-zone-1098', label: 'Ecruteak City Gym', isBoss: false },
      { id: 'v3-a3-boss-morty', label: 'Morty', isBoss: true },
    ],
  },
  {
    id: 'v3-a3-3',
    chNum: '03',
    code: 'III-03',
    shortLabel: 'J3',
    title: 'Cianwood & Chuck',
    capLabel: 'Cap 29',
    accent: '#ea580c',
    guidance:
      'Surf west across Routes 40 and 41 to Cianwood City, meet Colress on the beach, and defeat Chuck for Heracronite and HM02 Fly.',
    stops: [
      { id: 'v3-a3-zone-1061', label: 'Route 40', isBoss: false },
      { id: 'v3-a3-zone-1080', label: 'Route 41', isBoss: false },
      { id: 'v3-a3-zone-1079', label: 'Cianwood City', isBoss: false },
      { id: 'v3-a3-zone-1246', label: 'Route 47', isBoss: false },
      { id: 'v3-a3-zone-1247', label: 'Cliff Cave', isBoss: false },
      { id: 'v3-a3-zone-1228', label: 'Route 48', isBoss: false },
      { id: 'v3-a3-zone-1087', label: 'Cianwood City Gym', isBoss: false },
      { id: 'v3-a3-boss-chuck', label: 'Chuck', isBoss: true },
    ],
  },
  {
    id: 'v3-a3-4',
    chNum: '04',
    code: 'III-04',
    shortLabel: 'J4',
    title: 'Olivine & Jasmine',
    capLabel: 'Cap 34',
    accent: '#64748b',
    guidance:
      'Explore Whirl Islands, deliver the SecretPotion at Glitter Lighthouse, defeat Jasmine for Steelixite, and spot N heading east toward Violet.',
    stops: [
      { id: 'v3-a3-zone-1250', label: 'Whirl Islands', isBoss: false },
      { id: 'v3-a3-zone-1062', label: 'Olivine Lighthouse', isBoss: false },
      { id: 'v3-a3-zone-1076', label: 'Olivine City Gym', isBoss: false },
      { id: 'v3-a3-boss-jasmine', label: 'Jasmine', isBoss: true },
    ],
  },
  {
    id: 'v3-a3-5',
    chNum: '05',
    code: 'III-05',
    shortLabel: 'J5',
    title: 'Violet & Falkner',
    capLabel: 'Cap 39',
    accent: '#0284c7',
    guidance: 'Meet N outside Sprout Tower, beat Silver #1 on 3F, and defeat Falkner to restore HM04 Strength.',
    stops: [
      { id: 'v3-a3-zone-1042', label: 'Route 36', isBoss: false },
      { id: 'v3-a3-zone-1034', label: 'Violet City', isBoss: false },
      { id: 'v3-a3-zone-1107', label: 'Sprout Tower 1F', isBoss: false },
      { id: 'v3-a3-zone-1108', label: 'Sprout Tower 2F', isBoss: false },
      { id: 'v3-a3-zone-1109', label: 'Sprout Tower 3F', isBoss: false },
      { id: 'v3-a3-boss-silver-1', label: 'Silver #1', isBoss: true },
      { id: 'v3-a3-zone-1033', label: 'Route 31', isBoss: false },
      { id: 'v3-a3-zone-1032', label: 'Route 30', isBoss: false },
      { id: 'v3-a3-zone-103202', label: 'Route 30 North', isBoss: false },
      { id: 'v3-a3-zone-1031', label: 'Cherrygrove City', isBoss: false },
      { id: 'v3-a3-zone-1027', label: 'Route 29', isBoss: false },
      { id: 'v3-a3-zone-1028', label: 'New Bark Town', isBoss: false },
      { id: 'v3-a3-zone-1048', label: 'Route 46', isBoss: false },
      { id: 'v3-a3-zone-1049', label: 'Ruins of Alph', isBoss: false },
      { id: 'v3-a3-zone-1110', label: 'Violet Gym Entrance', isBoss: false },
      { id: 'v3-a3-zone-1111', label: 'Violet City Gym', isBoss: false },
      { id: 'v3-a3-boss-falkner', label: 'Falkner', isBoss: true },
    ],
  },
  {
    id: 'v3-a3-6',
    chNum: '06',
    code: 'III-06',
    shortLabel: 'J6',
    title: 'Azalea & Bugsy',
    capLabel: 'Cap 44',
    accent: '#16a34a',
    guidance:
      'Disrupt the Neo Plasma and Rocket handoff at Slowpoke Well, visit Kurt, beat Silver at Ilex Shrine, and beat Bugsy to restore HM01 Cut.',
    stops: [
      { id: 'v3-a3-zone-1036', label: 'Route 32', isBoss: false },
      { id: 'v3-a3-zone-103602', label: 'Route 32 South', isBoss: false },
      { id: 'v3-a3-zone-1113', label: 'Union Cave 1F', isBoss: false },
      { id: 'v3-a3-zone-1114', label: 'Union Cave B1F', isBoss: false },
      { id: 'v3-a3-zone-1115', label: 'Union Cave B2F', isBoss: false },
      { id: 'v3-a3-zone-1037', label: 'Route 33', isBoss: false },
      { id: 'v3-a3-zone-1038', label: 'Azalea Town', isBoss: false },
      { id: 'v3-a3-zone-1123', label: 'Slowpoke Well 1F', isBoss: false },
      { id: 'v3-a3-boss-azalea-plasma', label: 'Azalea Neo Plasma Defector', isBoss: true },
      { id: 'v3-a3-boss-silver-ilex', label: 'Silver (Ilex Forest)', isBoss: true },
      { id: 'v3-a3-zone-1125', label: 'Azalea Gym Entrance', isBoss: false },
      { id: 'v3-a3-zone-1126', label: 'Azalea Town Gym', isBoss: false },
      { id: 'v3-a3-boss-bugsy', label: 'Bugsy', isBoss: true },
    ],
  },
  {
    id: 'v3-a3-7',
    chNum: '07',
    code: 'III-07',
    shortLabel: 'J7',
    title: 'Goldenrod & Whitney',
    capLabel: 'Cap 49',
    accent: '#ec4899',
    guidance:
      'Cut through Ilex Forest into Goldenrod City, defeat Whitney, and meet Colress and N atop Radio Tower 6F.',
    stops: [
      { id: 'v3-a3-zone-1120', label: 'Ilex Forest', isBoss: false },
      { id: 'v3-a3-zone-1039', label: 'Route 34', isBoss: false },
      { id: 'v3-a3-zone-103902', label: 'Route 34 North', isBoss: false },
      { id: 'v3-a3-zone-1040', label: 'Goldenrod City', isBoss: false },
      { id: 'v3-a3-zone-1041', label: 'Route 35', isBoss: false },
      { id: 'v3-a3-zone-1129', label: 'National Park', isBoss: false },
      { id: 'v3-a3-zone-1146', label: 'Goldenrod City Gym', isBoss: false },
      { id: 'v3-a3-boss-whitney', label: 'Whitney', isBoss: true },
    ],
  },
  {
    id: 'v3-a3-8',
    chNum: '08',
    code: 'III-08',
    shortLabel: 'J8',
    title: 'Mahogany & Pryce',
    capLabel: 'Cap 54',
    accent: '#06b6d4',
    guidance:
      'Clear Rocket patrols in Mahogany Town, witness N and Silver at Lake of Rage, defeat Pryce, and cross Ice Path 1F.',
    stops: [
      { id: 'v3-a3-zone-1050', label: 'Route 42', isBoss: false },
      { id: 'v3-a3-zone-105002', label: 'Route 42 East', isBoss: false },
      { id: 'v3-a3-zone-1222', label: 'Mt. Mortar', isBoss: false },
      { id: 'v3-a3-zone-1051', label: 'Mahogany Town', isBoss: false },
      { id: 'v3-a3-boss-mahogany-rocket-1', label: 'Mahogany Rocket Patrol #1', isBoss: true },
      { id: 'v3-a3-boss-mahogany-rocket-2', label: 'Mahogany Rocket Patrol #2', isBoss: true },
      { id: 'v3-a3-zone-1052', label: 'Route 43', isBoss: false },
      { id: 'v3-a3-zone-1053', label: 'Lake of Rage', isBoss: false },
      { id: 'v3-a3-zone-1162', label: 'Mahogany Gym Room 1', isBoss: false },
      { id: 'v3-a3-zone-1163', label: 'Mahogany Gym Room 2', isBoss: false },
      { id: 'v3-a3-zone-1164', label: 'Mahogany Town Gym', isBoss: false },
      { id: 'v3-a3-boss-pryce', label: 'Pryce', isBoss: true },
    ],
  },
  {
    id: 'v3-a3-9',
    chNum: '09',
    code: 'III-09',
    shortLabel: 'J9',
    title: 'Clair, Dragon’s Den & the Siege',
    capLabel: 'Cap 59/62',
    accent: '#4f46e5',
    guidance: 'Defeat Proton and Clair, find Hilbert in Dragon’s Den, and follow him and N to Ilex Forest Shrine.',
    stops: [
      { id: 'v3-a3-zone-1054', label: 'Route 44', isBoss: false },
      { id: 'v3-a3-zone-1238', label: 'Ice Path 1F', isBoss: false },
      { id: 'v3-a3-zone-1239', label: 'Ice Path B1F', isBoss: false },
      { id: 'v3-a3-boss-icepath-plasma', label: 'Ice Path Neo Plasma Veteran', isBoss: true },
      { id: 'v3-a3-zone-1055', label: 'Blackthorn City', isBoss: false },
      { id: 'v3-a3-boss-blackthorn-rocket', label: 'Blackthorn Rocket Patrol', isBoss: true },
      { id: 'v3-a3-boss-proton', label: 'Executive Proton', isBoss: true },
      { id: 'v3-a3-zone-1172', label: 'Blackthorn City Gym', isBoss: false },
      { id: 'v3-a3-boss-clair', label: 'Clair', isBoss: true },
      { id: 'v3-a3-zone-1168', label: 'Route 45', isBoss: false },
      { id: 'v3-a3-zone-116802', label: 'Route 45 South', isBoss: false },
      { id: 'v3-a3-zone-1225', label: 'Dark Cave', isBoss: false },
      { id: 'v3-a3-zone-1182', label: 'Dragon’s Den', isBoss: false },
      { id: 'v3-a3-boss-ilex-sentry-1', label: 'Ilex Siege Rocket Sentry #1', isBoss: true },
      { id: 'v3-a3-boss-ilex-sentry-2', label: 'Ilex Siege Rocket Sentry #2', isBoss: true },
      { id: 'v3-a3-boss-silver-2', label: 'Silver #2', isBoss: true },
      { id: 'v3-a3-boss-giovanni', label: 'Team Rocket Boss Giovanni', isBoss: true },
    ],
  },
  {
    id: 'v3-a3-10',
    chNum: '10',
    code: 'III-10',
    shortLabel: 'J10',
    title: 'Ho-Oh, Kanto & the Returns',
    capLabel: 'Cap 62',
    accent: '#ea580c',
    guidance:
      'Catch Ho-Oh, break Hilbert and N out of Kanto’s Power Plant, stop Giovanni at Silph Co., and complete Return #1 and Return #2.',
    stops: [
      { id: 'v3-a3-boss-kimono-zuki', label: 'Kimono Girl Zuki', isBoss: true },
      { id: 'v3-a3-boss-kimono-naoko', label: 'Kimono Girl Naoko', isBoss: true },
      { id: 'v3-a3-boss-kimono-miki', label: 'Kimono Girl Miki', isBoss: true },
      { id: 'v3-a3-boss-kimono-sayo', label: 'Kimono Girl Sayo', isBoss: true },
      { id: 'v3-a3-boss-kimono-kuni', label: 'Kimono Girl Kuni', isBoss: true },
      { id: 'v3-a3-boss-roof-grunt', label: 'Bell Tower Rocket Grunt', isBoss: true },
      { id: 'v3-a3-boss-rt45-rocket', label: 'Route 45 Rocket Patrol', isBoss: true },
      { id: 'v3-a3-boss-rt29-rocket', label: 'Route 29 Rocket Patrol', isBoss: true },
      { id: 'v3-a3-boss-new-bark-triad', label: 'Shadow Triad (New Bark Town)', isBoss: true },
      { id: 'v3-a3-boss-tohjo-rocket', label: 'Tohjo Falls Rocket Grunt', isBoss: true },
      { id: 'v3-a3-boss-gate-driver', label: 'Reception Gate Rocket Driver', isBoss: true },
      { id: 'v3-a3-boss-plant-guard', label: 'Power Plant Rocket Guard', isBoss: true },
      { id: 'v3-a3-boss-cell-guard', label: 'Power Plant Cell Guard', isBoss: true },
      { id: 'v3-a3-boss-plant-triad', label: 'Shadow Triad (Power Plant)', isBoss: true },
      { id: 'v3-a3-boss-plant-proton', label: 'Executive Proton (Power Plant)', isBoss: true },
      { id: 'v3-a3-boss-silph-rocket', label: 'Silph Co. Rocket Grunt', isBoss: true },
      { id: 'v3-a3-boss-giovanni-today', label: 'Giovanni (Silph Co., Today)', isBoss: true },
      { id: 'v3-a3-boss-giovanni-past', label: 'Giovanni (Silph Co., Three Years Ago)', isBoss: true },
      { id: 'v3-a3-boss-kanto-brock', label: 'Brock (Viridian Gym)', isBoss: true },
      { id: 'v3-a3-boss-kanto-misty', label: 'Misty (Viridian Gym)', isBoss: true },
      { id: 'v3-a3-boss-kanto-lt-surge', label: 'Lt. Surge (Viridian Gym)', isBoss: true },
      { id: 'v3-a3-boss-kanto-erika', label: 'Erika (Viridian Gym)', isBoss: true },
      { id: 'v3-a3-boss-kanto-janine', label: 'Janine (Viridian Gym)', isBoss: true },
      { id: 'v3-a3-boss-kanto-sabrina', label: 'Sabrina (Viridian Gym)', isBoss: true },
      { id: 'v3-a3-boss-kanto-blaine', label: 'Blaine (Viridian Gym)', isBoss: true },
      { id: 'v3-a3-boss-kanto-blue', label: 'Blue (Viridian Gym)', isBoss: true },
    ],
  },
];

const ACT_THREE_ANCHOR_OWNER: ReadonlyMap<string, string> = new Map(
  ACT_THREE_CHAPTERS.flatMap((chapter) => [
    [chapter.id, chapter.id] as const,
    ...chapter.stops.map((stop) => [stop.id, chapter.id] as const),
  ]),
);

const ACT_THREE_ZONE_ANCHOR: ReadonlyMap<string, { readonly id: string; readonly chapter: string }> = new Map(
  ACT_THREE_CHAPTERS.flatMap((chapter) =>
    chapter.stops
      .filter((stop) => stop.id.startsWith('v3-a3-zone-'))
      .map((stop) => [stop.id.slice('v3-a3-'.length), { id: stop.id, chapter: chapter.id }] as const),
  ),
);

export function resolveActThreeZoneAnchor(zoneId: string, activeChapterId?: string): string | undefined {
  const hit = ACT_THREE_ZONE_ANCHOR.get(zoneId);
  if (!hit) {
    return undefined;
  }
  // Johto chapters (v3-a3-2..10) replace Vol. II's ch-11/ch-12 in Vol. III, so Johto zone-* always maps to Act III.
  // Eastern Unova prologue zones (v3-a3-1) also exist in Act II (ch-1..ch-10), so remap them only from Act III pages.
  if (hit.chapter !== 'v3-a3-1' || activeChapterId?.startsWith('v3-a3-')) {
    return hit.id;
  }
  return undefined;
}

export function actThreeTargetForAnchor(id: string): { chapter: string; block?: number } | undefined {
  if (!id.startsWith('v3-a3-')) {
    return undefined;
  }
  const chapter = ACT_THREE_ANCHOR_OWNER.get(id);
  return chapter ? { chapter } : undefined;
}

export function actThreeChapterForAnchor(id: string): string | undefined {
  return actThreeTargetForAnchor(id)?.chapter;
}
