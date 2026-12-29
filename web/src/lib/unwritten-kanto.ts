import rawAct3Bosses from './unwritten-act3-bosses.json';
import { REGIONAL_KANTO_GROTTOS, REGIONAL_KANTO_ROUTES } from './guide/regional-routes';
import type {
  RegionalRouteCard,
  UnwrittenAct3BossData,
  UnwrittenAct3BossMeta,
  UnwrittenAct3ChapterSpec,
  UnwrittenAct3Event,
  UnwrittenAct3Stage,
  UnwrittenAct3TimelineItem,
} from './unwritten-act3';
import type { ActThreeStop } from './act-three-index';

const act3BossList: ReadonlyArray<UnwrittenAct3BossData> = rawAct3Bosses as ReadonlyArray<UnwrittenAct3BossData>;
const ACT3_BOSS_BY_TID = new Map<number, UnwrittenAct3BossData>(act3BossList.map((b) => [b.tid, b]));

const KANTO_ROUTES = REGIONAL_KANTO_ROUTES;
const KANTO_ROUTE_BY_NAME = new Map<string, RegionalRouteCard>(KANTO_ROUTES.map((r) => [r.name, r]));
const KANTO_GROTTOS = REGIONAL_KANTO_GROTTOS;

function kantoBoss(meta: UnwrittenAct3BossMeta): UnwrittenAct3TimelineItem {
  const data = ACT3_BOSS_BY_TID.get(meta.tid);
  if (!data) {
    throw new Error(`Missing Kanto boss data for TID ${meta.tid} (${meta.displayName})`);
  }
  return { kind: 'boss', key: `boss-${meta.tid}`, meta, data };
}

function kantoStage(stage: UnwrittenAct3Stage): UnwrittenAct3TimelineItem {
  const id = 'v3-kanto-stage-' + stage.code.toLowerCase().replaceAll(/[^a-z0-9]+/gu, '-');
  return { kind: 'stage', key: id, id, stage };
}

function kantoEvent(ev: UnwrittenAct3Event): UnwrittenAct3TimelineItem {
  return { kind: 'event', key: ev.id, ev };
}

function slugifyArea(name: string): string {
  return name
    .toLowerCase()
    .replaceAll(/[^a-z0-9]+/gu, '-')
    .replaceAll(/^-|-$/gu, '');
}

function kantoArea(chapterId: string, name: string, folioNum: string): UnwrittenAct3TimelineItem {
  const route = KANTO_ROUTE_BY_NAME.get(name) ?? {
    name,
    chapter: chapterId,
    methods: [],
  };
  return {
    kind: 'regionalArea' as const,
    key: `${chapterId}-area-${slugifyArea(name)}`,
    anchorId: `v3-kanto-area-${slugifyArea(name)}`,
    region: 'Kanto' as const,
    folioNum,
    area: route,
  };
}

function kantoAreaList(
  chapterId: string,
  prefix: string,
  startIdx: number,
  names: ReadonlyArray<string>,
): UnwrittenAct3TimelineItem[] {
  return names.map((name, offset) =>
    kantoArea(chapterId, name, `${prefix}.${String(startIdx + offset).padStart(2, '0')}`),
  );
}

export const KANTO_AREA_CHAPTER_MAP: ReadonlyMap<string, string> = new Map([
  ...KANTO_ROUTES.map((r): [string, string] => [r.name, r.chapter]),
  ['Pewter City', 'v3-kanto-1'],
  ["Oak's Lab", 'v3-kanto-1'],
  ['Power Plant', 'v3-kanto-2'],
  ['Lavender Town', 'v3-kanto-2'],
  ['Saffron City', 'v3-kanto-3'],
]);

export const UNWRITTEN_KANTO_CHAPTERS: ReadonlyArray<UnwrittenAct3ChapterSpec> = [
  {
    id: 'v3-kanto-1',
    chNum: 'K1',
    code: 'K-01',
    shortLabel: 'Pewter & Cerulean',
    numberLabel: 'KANTO · CHAPTER 01',
    regionKicker: 'WESTERN & NORTHERN KANTO · BROCK & MISTY',
    title: 'Pallet, Pewter, Mt. Moon & Cerulean',
    capLabel: 'Cap Lv 67',
    accent: '#dc2626',
    artSlug: 'starmie',
    artAlt: 'Official artwork of Starmie',
    guidance:
      'Cross east from the Reception Gate onto Route 22, sweep through Viridian Forest and Mt. Moon, and challenge Brock in Pewter Gym and Misty in Cerulean Gym.',
    leadProse:
      'After the true ending, connected Kanto opens in full across 58 mapped areas, 8 Gyms, 40 challengers, 5 Legendary shrines, and 26 Hidden Grottos. Step east from the Reception Gate onto Route 22, visit Pallet Town and Oak’s Lab, climb through Viridian Forest into Pewter City for Brock, cross Mt. Moon Square (including the Clefairy dance and Deoxys shrine), and sweep Cerulean City, Misty’s Gym, Nugget Bridge, and Cerulean Cape.',
    objectives: [
      'Cross from Reception Gate onto Route 22 and explore Pallet Town, Route 1, Route 2, and Viridian Forest.',
      'Visit Pewter City and defeat Brock inside Pewter City Gym (Cap 67) under Tyranitar’s Sandstorm.',
      'Traverse Route 3, Mt. Moon (1F, B1F, and Mt. Moon Square for the Clefairy dance and Lv 76 Deoxys), and Route 4.',
      'Defeat Misty in Cerulean City Gym (Cap 67) and sweep Route 24 (Nugget Bridge) and Route 25 (Cerulean Cape).',
    ],
    highlights: [
      'Seven Kanto Gym Leaders (Brock, Misty, Lt. Surge, Erika, Janine, Sabrina, and Blaine) can be challenged in any order at Cap 67 before Blue unlocks in Viridian Gym at Cap 75.',
      'Every Kanto route, city, dungeon, and Gym now includes its 3D Nitro map, projected trainer/grotto/legendary pins, and full-roster mosaic trainer cards.',
    ],
    items: [
      kantoStage({
        code: 'K1-01',
        location: 'Route 22 · Pallet Town · Viridian Forest · Pewter City',
        tag: 'KANTO · CAP LV 67',
        title: 'Western Corridor: Pallet Town to Pewter Gym',
        body: 'Step east from the Reception Gate onto Route 22, loop down to Pallet Town and Oak’s Lab via Route 1, then climb Route 2 and Viridian Forest into Pewter City. Check the Pewter Gym floor tab on the Pewter City map before challenging Brock’s Sandstorm squad.',
        reward: 'Pewter Gym Clear',
      }),
      ...kantoAreaList('v3-kanto-1', 'K1', 1, [
        'Route 22',
        'Pallet Town (Waters)',
        'Route 1',
        'Route 2 (South / Diglett Exit)',
        'Viridian Forest',
        'Route 2 (North)',
        'Pewter City',
      ]),
      kantoBoss({
        tid: 1109,
        anchorId: 'v3-a3-boss-kanto-brock',
        displayName: 'Brock (Pewter Gym)',
        kicker: 'POST GAME · KANTO LEADER · CAP LV 67',
        location: 'Pewter Gym',
        trainerSlug: 'brock',
        typeLabel: 'Rock / Ground / Steel',
        gymAccent: '#92400e',
        quote: 'At Blue’s Gym he kept hitting his head on the lamps.',
        storyDeck:
          'Brock brings Golem, Rock/Grass Sudowoodo, Kabutops, Tyranitar, and Steelix, and Sandstorm starts when Tyranitar comes out.',
        tip: 'Fighting moves hit every one of them for at least double damage. Golem has Sturdy, so expect it to survive the first hit.',
      }),
      kantoStage({
        code: 'K1-02',
        location: 'Route 3 · Mt. Moon · Cerulean City · Cape',
        tag: 'KANTO · CAP LV 67',
        title: 'Mt. Moon Crossing & Cerulean Gym',
        body: 'Push east across Route 3 and through Mt. Moon (1F, B1F, and Mt. Moon Square) into Cerulean City. Defeat Misty’s Rain squad inside Cerulean Gym, then clear Nugget Bridge (Route 24) and Route 25 up to Cerulean Cape.',
        reward: 'Cerulean Gym Clear',
      }),
      kantoEvent({
        id: 'v3-kanto-ev-mt-moon',
        code: 'MT. MOON SQUARE',
        badge: 'CLEFAIRY DANCE · DEOXYS LV 76',
        title: 'Mt. Moon Square Clearing & Meteorite Shrine',
        body: 'Take the B1F exit out to Mt. Moon Square to choose the Clefairy Moon Dance clearing, and inspect the crater ridge in Mt. Moon Square after the true ending to confront Lv 76 Deoxys.',
        reward: 'Deoxys (Lv 76) · Clefairy Moon Dance',
      }),
      ...kantoAreaList('v3-kanto-1', 'K1', 8, [
        'Route 3',
        'Mt. Moon (1F)',
        'Mt. Moon (B1F)',
        'Mt. Moon Square',
        'Mt. Moon Square (Clearing)',
        'Route 4',
        'Cerulean City (Waters)',
      ]),
      kantoBoss({
        tid: 1110,
        anchorId: 'v3-a3-boss-kanto-misty',
        displayName: 'Misty (Cerulean Gym)',
        kicker: 'POST GAME · KANTO LEADER · CAP LV 67',
        location: 'Cerulean Gym',
        trainerSlug: 'misty',
        typeLabel: 'Water / Ice / Flying / Psychic',
        gymAccent: '#0ea5e9',
        quote: 'I’ve towed half of your friends up that river, and nobody offered me a battle!',
        storyDeck:
          'Drizzle Politoed starts the rain for Quagsire, Water/Dragon Lapras, Gyarados, and Life Orb Starmie.',
        tip: 'Grass beats Politoed, Starmie, and especially Quagsire. Use Electric on Gyarados and a Fairy move on Lapras.',
      }),
      ...kantoAreaList('v3-kanto-1', 'K1', 15, ['Route 24 (Nugget Bridge)', 'Route 25 (Cerulean Cape)']),
    ],
  },
  {
    id: 'v3-kanto-2',
    chNum: 'K2',
    code: 'K-02',
    shortLabel: 'Vermilion & Celadon',
    numberLabel: 'KANTO · CHAPTER 02',
    regionKicker: 'CENTRAL & EASTERN KANTO · LT. SURGE & ERIKA',
    title: 'Vermilion, Rock Tunnel, Power Plant & Celadon',
    capLabel: 'Cap Lv 67',
    accent: '#eab308',
    artSlug: 'snorlax',
    artAlt: 'Official artwork of Snorlax',
    guidance:
      'Head south to Vermilion Harbor for Lt. Surge and the S.S. Aqua, trek east to the Power Plant and Rock Tunnel into Lavender Town, and sweep west into Celadon City for Erika.',
    leadProse:
      'From Cerulean City, cut south through Routes 5 and 6 to Vermilion Harbor, solve Lt. Surge’s trash-can switch lock, and sail the S.S. Aqua freely between Vermilion and Olivine. Loop east along Route 9 to the Power Plant (where Zapdos perches at Lv 70 outside the Act III reunion site), traverse Rock Tunnel into Lavender Town, and sweep Routes 8 and 7 into Celadon City for Erika and the GB Sounds music player.',
    objectives: [
      'Cross Routes 5 and 6 into Vermilion City, solve the trash-can switch lock, and defeat Lt. Surge (Cap 67).',
      'Explore Diglett’s Cave, Route 11, Route 9, Route 10 North (Zapdos Lv 70 & Power Plant), and both floors of Rock Tunnel.',
      'Pass through Lavender Town and Routes 8 and 7 into Celadon City.',
      'Defeat Erika inside Celadon City Gym (Cap 67) and visit Celadon Condos 3F for GB Sounds after clearing all 8 Kanto Gyms.',
    ],
    highlights: [
      'The Vermilion Harbor pier links directly back to Olivine City aboard the S.S. Aqua once the League reopens the port.',
      'Zapdos (Lv 70) awaits beside the Power Plant on Route 10 North after the true ending.',
    ],
    items: [
      kantoStage({
        code: 'K2-01',
        location: 'Routes 5–6 · Vermilion City · Diglett’s Cave · Route 11',
        tag: 'KANTO · CAP LV 67',
        title: 'Vermilion Harbor, S.S. Aqua & Lt. Surge',
        body: 'Descend from Cerulean through Routes 5 and 6 to Vermilion City. Flip the paired trash-can switches inside Vermilion Gym to challenge Lt. Surge, board the S.S. Aqua at Vermilion Pier for fast transit to Olivine City, and explore Diglett’s Cave and Route 11.',
        reward: 'Vermilion Gym Clear · S.S. Aqua Service',
      }),
      ...kantoAreaList('v3-kanto-2', 'K2', 1, ['Route 5', 'Route 6', 'Vermilion City (Harbor)']),
      kantoBoss({
        tid: 1111,
        anchorId: 'v3-a3-boss-kanto-lt-surge',
        displayName: 'Lt. Surge (Vermilion Gym)',
        kicker: 'POST GAME · KANTO LEADER · CAP LV 67',
        location: 'Vermilion Gym',
        trainerSlug: 'lt-surge',
        typeLabel: 'Electric / Steel / Fighting',
        gymAccent: '#eab308',
        quote: 'Power’s been on for weeks, kid, and I read every paper before I sign it now.',
        storyDeck:
          'Electrode opens with Focus Sash and Explosion, and Magnezone’s Magnet Pull keeps Steel types from switching out.',
        tip: 'Every Pokémon here is weak to Ground, and none of them can dodge it with Levitate.',
      }),
      ...kantoAreaList('v3-kanto-2', 'K2', 4, ['Diglett’s Cave'.replace('’', "'"), 'Route 11']),
      kantoStage({
        code: 'K2-02',
        location: 'Route 9 · Power Plant · Rock Tunnel · Lavender · Celadon',
        tag: 'KANTO · CAP LV 67',
        title: 'Power Plant, Rock Tunnel & Erika’s Celadon Gym',
        body: 'Head east from Cerulean along Route 9 and Surf south down the Route 10 river to the Power Plant (where Zapdos waits outside). Descend through Rock Tunnel 1F and B1F into Lavender Town, then sweep Routes 8 and 7 west into Celadon City.',
        reward: 'Celadon Gym Clear · Zapdos (Lv 70)',
      }),
      kantoEvent({
        id: 'v3-kanto-ev-power-plant',
        code: 'POWER PLANT',
        badge: 'ROUTE 10 NORTH · ZAPDOS LV 70',
        title: 'Power Plant Reunion Site & Zapdos Shrine',
        body: 'Surf down the Route 10 river from Route 9 to reach the Power Plant where you rescued Hilbert from Proton and Team Rocket in Act III. In the postgame, Zapdos roosts beside the turbines at Lv 70.',
        reward: 'Zapdos (Lv 70)',
      }),
      ...kantoAreaList('v3-kanto-2', 'K2', 6, [
        'Route 9',
        'Route 10 (North / Power Plant)',
        'Power Plant',
        'Route 10 (South / Rock Tunnel)',
        'Rock Tunnel (1F)',
        'Rock Tunnel (B1F)',
        'Lavender Town',
        'Route 8',
        'Route 7',
        'Celadon City (Pond)',
      ]),
      kantoEvent({
        id: 'v3-kanto-ev-gb-sounds',
        code: 'CELADON CONDOS 3F',
        badge: 'KEY ITEM GIFT · ALL 8 KANTO BADGES',
        title: 'Sound Designer’s GB Sounds Key Item',
        body: 'Visit the Game Freak Sound Designer on the 3rd floor of Celadon Condominiums after defeating all eight Kanto Gym Leaders to receive GB Sounds, letting you toggle classic chiptune music on demand.',
        reward: 'GB Sounds (Key Item)',
      }),
      kantoBoss({
        tid: 1112,
        anchorId: 'v3-a3-boss-kanto-erika',
        displayName: 'Erika (Celadon Gym)',
        kicker: 'POST GAME · KANTO LEADER · CAP LV 67',
        location: 'Celadon Gym',
        trainerSlug: 'erika',
        typeLabel: 'Grass / Poison / Fairy / Flying',
        gymAccent: '#16a34a',
        quote: 'I replanted the lilies. It was a very long stakeout.',
        storyDeck:
          'Jumpluff and Victreebel both carry Sleep Powder. Tangrowth, Bellossom, and Thick Fat Vileplume follow.',
        tip: 'Flying moves are super effective against the whole team. Fire and Ice are too, but Thick Fat halves both on Vileplume.',
      }),
    ],
  },
  {
    id: 'v3-kanto-3',
    chNum: 'K3',
    code: 'K-03',
    shortLabel: 'Fuchsia & Saffron',
    numberLabel: 'KANTO · CHAPTER 03',
    regionKicker: 'SOUTHERN COAST & METROPOLIS · JANINE & SABRINA',
    title: 'Silence Bridge, Cycling Road, Fuchsia & Saffron',
    capLabel: 'Cap Lv 67',
    accent: '#a855f7',
    artSlug: 'alakazam',
    artAlt: 'Official artwork of Alakazam',
    guidance:
      'Ride Silence Bridge or Cycling Road south into Fuchsia City for Janine and Pal Park, then return to Saffron City for Sabrina, Silph Co., Fighting Dojo, and the Magnet Train.',
    leadProse:
      'Two great highways lead south to Fuchsia City: the wooden boardwalk of Silence Bridge (Routes 12–15) along the eastern bay, and the downhill sweep of Cycling Road (Routes 16–18) west of Celadon. Sweep both highways, visit Pal Park Sanctuary, clear Janine’s four Gym decoys and Poison team in Fuchsia Gym, and return to Saffron City for Sabrina, the Fighting Dojo, Silph Co., and the Magnet Train hub.',
    objectives: [
      'Explore Silence Bridge (Routes 12–15) and Cycling Road (Routes 16–18) on the way south to Fuchsia City.',
      'Defeat Janine and her invisible-wall decoys inside Fuchsia City Gym (Cap 67) and sweep Pal Park Sanctuary.',
      'Explore Saffron City (Sabrina’s Gym, Fighting Dojo, Silph Co., and Magnet Train Station) and defeat Sabrina (Cap 67).',
    ],
    highlights: [
      'Pal Park (Fuchsia Sanctuary) concentrates rare Kanto and sanctuary encounters in one multi-biome preserve.',
      'Saffron City bundles five switchable 3D map layers: City, Saffron Gym, Fighting Dojo, Silph Co., and the Magnet Train Station.',
    ],
    items: [
      kantoStage({
        code: 'K3-01',
        location: 'Routes 12–18 · Fuchsia City · Pal Park Sanctuary',
        tag: 'KANTO · CAP LV 67',
        title: 'Silence Bridge, Cycling Road & Janine’s Gym',
        body: 'Choose either Silence Bridge south of Lavender Town or Cycling Road west of Celadon to descend into Fuchsia City. Watch for the four trainer decoys inside Fuchsia Gym before facing Janine, and explore Pal Park north of town.',
        reward: 'Fuchsia Gym Clear',
      }),
      ...kantoAreaList('v3-kanto-3', 'K3', 1, [
        'Route 12 (Silence Bridge)',
        'Route 13',
        'Route 14',
        'Route 15',
        'Route 16 (East / Celadon)',
        'Route 16 (West)',
        'Route 17 (Cycling Road)',
        'Route 18',
        'Fuchsia City (Pond)',
        'Pal Park (Fuchsia Sanctuary)',
      ]),
      kantoBoss({
        tid: 1146,
        anchorId: 'v3-a3-boss-kanto-janine',
        displayName: 'Janine (Fuchsia Gym)',
        kicker: 'POST GAME · KANTO LEADER · CAP LV 67',
        location: 'Fuchsia Gym',
        trainerSlug: 'janine',
        typeLabel: 'Poison / Bug / Dark / Fire',
        gymAccent: '#9333ea',
        quote: 'I’ve been training since, so watch out!',
        storyDeck:
          'Ariados sets Toxic Spikes, Venomoth uses Sleep Powder and Quiver Dance, and Weezing, Drapion, and Crobat finish.',
        tip: 'Fire handles Ariados and Venomoth. Psychic works on Weezing and Crobat, and Drapion’s only weakness is Ground.',
      }),
      kantoStage({
        code: 'K3-02',
        location: 'Saffron City · Silph Co. · Fighting Dojo · Magnet Train',
        tag: 'KANTO · CAP LV 67',
        title: 'Saffron Metropolis & Sabrina’s Gym',
        body: 'Head to the heart of Kanto in Saffron City. Switch map layers on Saffron City to inspect Sabrina’s warp-tile Gym, the Fighting Dojo challenger, Silph Co., and the Magnet Train platform linking directly to Goldenrod City.',
        reward: 'Saffron Gym Clear · Magnet Train Hub',
      }),
      kantoEvent({
        id: 'v3-kanto-ev-saffron-hub',
        code: 'SAFFRON METROPOLIS',
        badge: 'SILPH CO. · MAGNET TRAIN · DOJO',
        title: 'Silph Co. Climax Site, Fighting Dojo & Magnet Train',
        body: 'Silph Co. reopens its lobby and elevator after your Act III confrontation with Giovanni across present and past. Stop by the Fighting Dojo east of the Gym for a high-level challenger, or board the Magnet Train in the northwest corner back to Goldenrod.',
        reward: 'Fast Transit Between Kanto & Johto',
      }),
      ...kantoAreaList('v3-kanto-3', 'K3', 11, ['Saffron City']),
      kantoBoss({
        tid: 1147,
        anchorId: 'v3-a3-boss-kanto-sabrina',
        displayName: 'Sabrina (Saffron Gym)',
        kicker: 'POST GAME · KANTO LEADER · CAP LV 67',
        location: 'Saffron Gym',
        trainerSlug: 'sabrina',
        typeLabel: 'Psychic / Dark / Water / Fairy',
        gymAccent: '#c026d3',
        quote: 'You were about to ask me for a battle.',
        storyDeck:
          'Bad Dreams Hypno tries to put you to sleep, then come Slowking, Gardevoir, Magic Bounce Espeon, and Life Orb Alakazam.',
        tip: 'Ghost moves are super effective against four of the five. Hypno is Psychic and Dark here, so use a Bug move on it instead.',
      }),
    ],
  },
  {
    id: 'v3-kanto-4',
    chNum: 'K4',
    code: 'K-04',
    shortLabel: 'Seafoam, Blue & Mewtwo',
    numberLabel: 'KANTO · CHAPTER 04',
    regionKicker: 'SOUTHERN SEAS, VIRIDIAN GYM & CERULEAN CAVE · BLAINE & BLUE',
    title: 'Seafoam Islands, Cinnabar, Blue & Cerulean Cave',
    capLabel: 'Cap Lv 67–75',
    accent: '#1d4ed8',
    artSlug: 'mewtwo',
    artAlt: 'Official artwork of Mewtwo',
    guidance:
      'Surf south across Routes 19–21 to Seafoam Islands for Blaine (Cap 67) and Articuno, pass Cinnabar Island for Moltres, challenge Blue in Viridian Gym (Cap 75), and descend Cerulean Cave for Mewtwo.',
    leadProse:
      'Surf south from Fuchsia City across Routes 19 and 20 to the Seafoam Islands, where Blaine rebuilt his Fire Gym above Articuno’s frozen B4F cavern. Sail west to Cinnabar Island (Moltres Lv 70) and north along Route 21 to Viridian City to unlock Blue’s Cap 75 six-Pokémon showcase inside the arrow-tile Gym, then descend through Cerulean Cave B1F to confront Lv 75 Mewtwo.',
    objectives: [
      'Surf Routes 19 and 20 to the Seafoam Islands, defeat Blaine (Cap 67), and descend to B4F for Lv 70 Articuno.',
      'Pass Cinnabar Island (Lv 70 Moltres), Western Channel, and Route 21 back to Viridian City.',
      'With all seven other Kanto Leaders cleared, navigate Viridian Gym’s arrow puzzle and defeat Blue (Cap 75).',
      'Descend Cerulean Cave (1F, 2F, and B1F Mewtwo Sanctum) for Lv 75 Mewtwo and sweep all 26 Kanto Hidden Grottos.',
    ],
    highlights: [
      'Blue unlocks in Viridian Gym after all seven other Kanto Leaders are cleared and brings a full six-Pokémon Cap 75 team anchored by Mega Alakazam.',
      'Articuno (Seafoam B4F), Moltres (Cinnabar Island), and Mewtwo (Cerulean Cave B1F) anchor Kanto’s legendary finale.',
    ],
    items: [
      kantoStage({
        code: 'K4-01',
        location: 'Routes 19–21 · Seafoam Islands · Cinnabar Island',
        tag: 'KANTO · CAP LV 67',
        title: 'Southern Sea Circuit, Blaine & the Legendary Birds',
        body: 'Surf south from Fuchsia onto Routes 19 and 20. Challenge Blaine’s Drought Sun squad inside Seafoam Gym, descend five cavern floors to B4F for Articuno (Lv 70), and visit Cinnabar Island’s volcanic ridge for Moltres (Lv 70) before sailing north up Route 21.',
        reward: 'Seafoam Gym Clear · Articuno & Moltres (Lv 70)',
      }),
      ...kantoAreaList('v3-kanto-4', 'K4', 1, ['Route 19 (Sea)', 'Route 20 (Sea)', 'Seafoam Islands (Shore)']),
      kantoBoss({
        tid: 1181,
        anchorId: 'v3-a3-boss-kanto-blaine',
        displayName: 'Blaine (Seafoam Gym)',
        kicker: 'POST GAME · KANTO LEADER · CAP LV 67',
        location: 'Seafoam Gym',
        trainerSlug: 'blaine',
        typeLabel: 'Fire / Fairy',
        gymAccent: '#ea580c',
        quote: 'What’s bald, lost its Gym to a volcano, and opened a new one in the Seafoam Islands?',
        storyDeck: 'Drought Torkoal brings the sun for Ninetales, Rapidash, Magmortar, and Life Orb Arcanine.',
        tip: 'Ground and Rock are super effective against all five. The sun weakens your Water moves, so don’t count on those.',
      }),
      ...kantoAreaList('v3-kanto-4', 'K4', 4, [
        'Seafoam Islands (1F)',
        'Seafoam Islands (B1F)',
        'Seafoam Islands (B2F)',
        'Seafoam Islands (B3F)',
        'Seafoam Islands (B4F / Articuno Cavern)',
        'Cinnabar Island (Waters)',
        'Western Channel',
        'Route 21 (Sea)',
      ]),
      kantoStage({
        code: 'K4-02',
        location: 'Viridian City Gym · Cerulean Cave B1F',
        tag: 'KANTO FINALE · CAP LV 75',
        title: 'Viridian Champion Blue & Cerulean Cave',
        body: 'With all seven other Kanto Leaders defeated, Viridian Gym opens its directional spin-tile puzzle for Blue’s Cap 75 showcase. Afterward, Surf north of Cerulean City into Cerulean Cave (1F, 2F, B1F) to confront Mewtwo.',
        reward: 'All 8 Kanto Gyms Cleared · Mewtwo (Lv 75)',
      }),
      ...kantoAreaList('v3-kanto-4', 'K4', 12, ['Viridian City (Pond)']),
      kantoBoss({
        tid: 1182,
        anchorId: 'v3-a3-boss-kanto-blue',
        displayName: 'Blue (Viridian Gym)',
        kicker: 'POST GAME · KANTO LEADER · CAP LV 75',
        location: 'Viridian Gym',
        trainerSlug: 'blue',
        typeLabel: 'Mixed / Mega Alakazam',
        gymAccent: '#1d4ed8',
        quote: 'Giovanni had this Gym before me, so I’ve got twice as much winning to do in it.',
        storyDeck:
          'Blue waits until you’ve beaten the other seven. He has six at Cap Lv 75: Gale Wings Pidgeot, Machamp, Psychic Surge Exeggutor, Arcanine, Assault Vest Rhyperior, and Mega Alakazam.',
        tip: 'A Rock move stops Pidgeot, and Water covers Arcanine and Rhyperior. Mega Alakazam has little Defense, so a physical Dark or Bug move ends it quickly.',
      }),
      kantoEvent({
        id: 'v3-kanto-exploration',
        code: 'KANTO GROTTOS & SANCTUM',
        badge: `${KANTO_GROTTOS.length} HIDDEN GROTTOS · MEWTWO LV 75`,
        title: 'Cerulean Cave Sanctum & 26 Kanto Hidden Grottos',
        body: `Connected Kanto hides ${KANTO_GROTTOS.length} Hidden Grottos marked with G pins on the route atlases, stocking high-value lines including ${KANTO_GROTTOS.slice(
          0,
          10,
        )
          .map((g) => g.species)
          .join(', ')}, and more. Descend through Cerulean Cave 1F and 2F to B1F to confront Lv 75 Mewtwo.`,
        reward: 'Mewtwo (Lv 75) · All 26 Kanto Hidden Grottos',
      }),
      ...kantoAreaList('v3-kanto-4', 'K4', 13, [
        'Cerulean Cave (1F)',
        'Cerulean Cave (2F)',
        'Cerulean Cave (B1F / Mewtwo Sanctum)',
      ]),
    ],
  },
];

export const KANTO_CHAPTER_BY_ID: ReadonlyMap<string, UnwrittenAct3ChapterSpec> = new Map(
  UNWRITTEN_KANTO_CHAPTERS.map((ch) => [ch.id, ch]),
);

const KANTO_ANCHOR_TO_CHAPTER = new Map<string, string>();
for (const ch of UNWRITTEN_KANTO_CHAPTERS) {
  KANTO_ANCHOR_TO_CHAPTER.set(ch.id, ch.id);
  for (const item of ch.items) {
    if (item.kind === 'boss') {
      KANTO_ANCHOR_TO_CHAPTER.set(item.meta.anchorId, ch.id);
    } else if (item.kind === 'stage') {
      KANTO_ANCHOR_TO_CHAPTER.set(item.id, ch.id);
    } else if (item.kind === 'event') {
      KANTO_ANCHOR_TO_CHAPTER.set(item.ev.id, ch.id);
    } else if (item.kind === 'regionalArea') {
      KANTO_ANCHOR_TO_CHAPTER.set(item.anchorId, ch.id);
    }
  }
}
KANTO_ANCHOR_TO_CHAPTER.set('v3-kanto', 'v3-kanto-1');

export const KANTO_CHAPTER_STOPS: ReadonlyArray<ActThreeStop> = UNWRITTEN_KANTO_CHAPTERS.flatMap((ch) =>
  ch.items.flatMap((item): ActThreeStop[] => {
    if (item.kind === 'boss') {
      return [{ id: item.meta.anchorId, label: item.meta.displayName, isBoss: true }];
    }
    if (item.kind === 'stage') {
      return [{ id: item.id, label: item.stage.location, isBoss: false }];
    }
    return [];
  }),
);

export function kantoChapterForAnchor(id: string): string | undefined {
  return KANTO_ANCHOR_TO_CHAPTER.get(id);
}
