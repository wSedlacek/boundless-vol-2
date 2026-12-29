import type { Vol3Act3ChapterSpec, Vol3Act3Event, Vol3Act3Stage, Vol3Act3TimelineItem } from './vol3-act3';

export interface SinnohBossSummary {
  readonly order: number;
  readonly name: string;
  readonly title: string;
  readonly location: string;
  readonly badge: string;
  readonly cap: number;
  readonly ace: string;
  readonly progressWork: number;
}

export const SINNOH_GYM_LEADERS: ReadonlyArray<SinnohBossSummary> = [
  {
    order: 1,
    name: 'Roark',
    title: 'Oreburgh Gym Leader',
    location: 'Oreburgh City',
    badge: 'Coal Badge',
    cap: 14,
    ace: 'Cranidos Lv 14',
    progressWork: 29,
  },
  {
    order: 2,
    name: 'Gardenia',
    title: 'Eterna Gym Leader',
    location: 'Eterna City',
    badge: 'Forest Badge',
    cap: 22,
    ace: 'Roserade Lv 22',
    progressWork: 43,
  },
  {
    order: 3,
    name: 'Fantina',
    title: 'Hearthome Gym Leader',
    location: 'Hearthome City',
    badge: 'Relic Badge',
    cap: 26,
    ace: 'Mega Gengar G Lv 26',
    progressWork: 53,
  },
  {
    order: 4,
    name: 'Maylene',
    title: 'Veilstone Gym Leader',
    location: 'Veilstone City',
    badge: 'Cobble Badge',
    cap: 32,
    ace: 'Mega Lucario Z Lv 32',
    progressWork: 68,
  },
  {
    order: 5,
    name: 'Crasher Wake',
    title: 'Pastoria Gym Leader',
    location: 'Pastoria City',
    badge: 'Fen Badge',
    cap: 37,
    ace: 'Mega Swampert Lv 37',
    progressWork: 72,
  },
  {
    order: 6,
    name: 'Byron',
    title: 'Canalave Gym Leader',
    location: 'Canalave City',
    badge: 'Mine Badge',
    cap: 41,
    ace: 'Mega Mawile Lv 41',
    progressWork: 78,
  },
  {
    order: 7,
    name: 'Candice',
    title: 'Snowpoint Gym Leader',
    location: 'Snowpoint City',
    badge: 'Icicle Badge',
    cap: 44,
    ace: 'Mega Glalie Lv 44',
    progressWork: 86,
  },
  {
    order: 8,
    name: 'Volkner',
    title: 'Sunyshore Gym Leader',
    location: 'Sunyshore City',
    badge: 'Beacon Badge',
    cap: 50,
    ace: 'Mega Raichu Y Lv 50',
    progressWork: 97,
  },
];

export const SINNOH_LEAGUE_BOSSES: ReadonlyArray<SinnohBossSummary> = [
  {
    order: 9,
    name: 'Aaron',
    title: 'Sinnoh Elite Four · Bug',
    location: 'Sinnoh Pokémon League',
    badge: 'Elite Four 1',
    cap: 58,
    ace: 'Mega Orbeetle G Lv 58',
    progressWork: 105,
  },
  {
    order: 10,
    name: 'Bertha',
    title: 'Sinnoh Elite Four · Ground',
    location: 'Sinnoh Pokémon League',
    badge: 'Elite Four 2',
    cap: 59,
    ace: 'Mega Sandaconda G Lv 59',
    progressWork: 105,
  },
  {
    order: 11,
    name: 'Flint',
    title: 'Sinnoh Elite Four · Fire',
    location: 'Sinnoh Pokémon League',
    badge: 'Elite Four 3',
    cap: 60,
    ace: 'Mega Blaziken Lv 60',
    progressWork: 105,
  },
  {
    order: 12,
    name: 'Lucian',
    title: 'Sinnoh Elite Four · Psychic',
    location: 'Sinnoh Pokémon League',
    badge: 'Elite Four 4',
    cap: 61,
    ace: 'Mega Chimecho Lv 61',
    progressWork: 105,
  },
  {
    order: 13,
    name: 'Cynthia',
    title: 'Sinnoh League Champion',
    location: 'Sinnoh Pokémon League',
    badge: 'Champion',
    cap: 62,
    ace: 'Mega Garchomp Z Lv 62',
    progressWork: 105,
  },
];

export const SINNOH_LEVEL_CAPS: readonly number[] = [14, 22, 26, 32, 37, 41, 44, 50, 62];

function stage(s: Vol3Act3Stage): Vol3Act3TimelineItem {
  const id = 'v3-sinnoh-stage-' + s.code.toLowerCase().replaceAll(/[^a-z0-9]+/gu, '-');
  return { kind: 'stage', key: id, id, stage: s };
}

function event(ev: Vol3Act3Event): Vol3Act3TimelineItem {
  return { kind: 'event', key: ev.id, ev };
}

export const VOL3_SINNOH_CHAPTER: Vol3Act3ChapterSpec = {
  id: 'v3-sinnoh',
  chNum: 'SN',
  code: 'SINNOH',
  shortLabel: 'Sinnoh',
  numberLabel: 'POSTGAME · SINNOH',
  regionKicker: 'PLATINUM REFORGED REGION · 3DS',
  title: 'Sinnoh · Twinleaf to Battle Zone',
  capLabel: 'Cap Lv 14–62',
  accent: '#6366f1',
  artSlug: 'giratina-origin',
  artAlt: 'Official artwork of Origin Forme Giratina',
  guidance:
    'Fly from Mistralton Airfield after the true ending, start fresh in Twinleaf Town with a Sinnoh starter, clear all eight Gyms, the Distortion World, and Champion Cynthia, then unlock the Battle Zone, five Battle Frontier facilities, and all 18 Sinnoh legendaries.',
  leadProse:
    'After completing the true ending, speak to the pilot at Mistralton Airfield to fly to Twinleaf Town. Your Unova and Johto PC stays sealed until you defeat Champion Cynthia, giving Sinnoh its own fresh 8-badge progression (Caps 14, 22, 26, 32, 37, 41, 44, 50, and 62), Platinum day/night music, independent Sinnoh Badge Case page (press L or R on the Badge Case), and dedicated Sinnoh Nuzlocke area flags.',
  objectives: [
    'Fly from Mistralton Airfield to Twinleaf Town and pick Rowlet, Scorbunny, or Piplup at Lake Verity.',
    'Earn Coal (Roark, Cap 14), Forest (Gardenia, Cap 22), Relic (Fantina, Cap 26), and Cobble (Maylene, Cap 32) Badges across southern and central Sinnoh.',
    'Clear Pastoria, Canalave, and Snowpoint Gyms (Wake Cap 37, Byron Cap 41, Candice Cap 44), then pursue Team Galactic to Spear Pillar and the Distortion World.',
    'Defeat Volkner in Sunyshore City (Cap 50), climb Victory Road, and defeat Aaron, Bertha, Flint, Lucian, and Champion Cynthia (Cap 62) to lift the Sinnoh PC lock.',
    'Sail from Snowpoint to the Battle Zone: complete Stark Mountain (Heatran), challenge all five Battle Frontier facilities, and visit the Ribbon Syndicate and Resort Area Villa.',
    'Play Veilstone Game Corner Slots for TM64 / PP Max and explore the Great Marsh, Trophy Garden, Amity Square, and Pal Park upstairs gallery.',
    'Track down all 18 Sinnoh legendaries and mythicals, including Regieleki & Regidrago (Snowpoint Temple B5F), Diancie (Iron Island B3F), and Enamorus (Sendoff Spring).',
  ],
  highlights: [
    'Sinnoh uses Platinum Reforged encounters, Honey Trees, Great Marsh daily binoculars, Trophy Garden Backlot rolls, daily outbreaks (Dawn’s sister), and cross-zone Dowsing MCHN radar.',
    'Platinum music plays across Sinnoh zones (with day/night switching), wild & legendary battles, Gym Leaders, Team Galactic, Elite Four, Cynthia, and Battle Frontier; all 71 tracks unlock in the Jukebox.',
    'Press L or R inside the Trainer Card Badge Case to switch between Unova, Johto, and Sinnoh Badges with obtain dates and Gym Leader portraits.',
    'PC boxes unlock automatically after beating Cynthia, letting you combine teams across Unova, Johto, and Sinnoh or return to Mistralton anytime.',
  ],
  items: [
    stage({
      code: 'SN-01',
      location: 'Mistralton Airfield · Twinleaf Town · Oreburgh City',
      tag: 'Cap Lv 14 · Coal Badge',
      title: 'Departure, Lake Verity & Roark',
      body: 'Board the charter plane at Mistralton Airfield to arrive in Twinleaf Town. Visit Lake Verity with Barry to choose Rowlet, Scorbunny, or Piplup from Professor Rowan’s briefcase, pass through Sandgem Town and Jubilife City (Trainer’s School, Pokétch Watch, Galactic Grunt double battle), and clear Oreburgh Mine to challenge Roark (Geodude, Nacli, Cranidos Lv 14 under Sandstorm).',
      reward: 'Coal Badge · HM06 Rock Smash · Raises Level Cap to 22',
    }),
    stage({
      code: 'SN-02',
      location: 'Floaroma Town · Eterna Forest · Eterna City',
      tag: 'Cap Lv 22 · Forest Badge',
      title: 'Valley Windworks, Team Galactic & Gardenia',
      body: 'Stop Commander Mars at Valley Windworks (check Friday Drifloon outside), escort Cheryl through Eterna Forest, visit the Old Chateau (Rotom upstairs at night), and defeat Gardenia (Cherubi, Grotle, Bellossom, Roserade Lv 22 under Sun). Raid the Eterna Galactic Building against Commander Jupiter to rescue the Bike Shop owner and claim the Bicycle plus Cynthia’s Togepi Egg.',
      reward: 'Forest Badge · Bicycle · HM01 Cut · Raises Level Cap to 26',
    }),
    stage({
      code: 'SN-03',
      location: 'Cycling Road · Mt. Coronet · Hearthome City',
      tag: 'Cap Lv 26 · Relic Badge',
      title: 'Hearthome City & Fantina',
      body: 'Ride Cycling Road south through Route 206 (Wayward Cave hidden entrance holds Gible) and Route 207 into Hearthome City. Visit Bebe for Eevee, pick up the Poffin Case at the Fan Club, meet Keira and Mom at the Contest Hall lobby (auditorium stages are closed for renovations following the Mt. Coronet tremors), and defeat Fantina (Drifloon, Misdreavus, Mismagius, Mega Gengar G Lv 26 on Haunted Floor).',
      reward: 'Relic Badge · Amity Square · Raises Level Cap to 32',
    }),
    stage({
      code: 'SN-04',
      location: 'Solaceon Town · Veilstone City',
      tag: 'Cap Lv 32 · Cobble Badge',
      title: 'Solaceon Ruins, Game Corner & Maylene',
      body: 'Head east past Lost Tower and Solaceon Ruins (Unown alphabet & Seal Case) onto Route 215 to Veilstone City. Try the Veilstone Game Corner slot machines and prize counter, visit the Department Store, and challenge Maylene (Meditite, Machoke, Hawlucha, Mega Lucario Z Lv 32 in Iron Dojo). Afterward, team up with Dawn/Lucas outside the Galactic Warehouse to recover Rowan’s Pokédex.',
      reward: 'Cobble Badge · HM02 Fly · Game Corner Slots · Raises Level Cap to 37',
    }),
    stage({
      code: 'SN-05',
      location: 'Route 214 · Valor Lakefront · Pastoria City',
      tag: 'Cap Lv 37 · Fen Badge',
      title: 'Great Marsh Safari & Crasher Wake',
      body: 'Travel south past Hotel Grand Lake (Seven Stars Restaurant double battles) to Pastoria City. Explore the Great Marsh Safari Game (30 Safari Balls, daily binocular spawns, mud slopes), clear the Pastoria Gym water-level puzzle, and defeat Crasher Wake (Pelipper, Floatzel, Gastrodon, Basculegion, Mega Swampert Lv 37 in Rain). Chase the Galactic Grunt to Valor Lakefront and cure the Route 210 Psyduck with Cynthia’s SecretPotion.',
      reward: 'Fen Badge · HM05 Defog · Great Marsh · Raises Level Cap to 41',
    }),
    stage({
      code: 'SN-06',
      location: 'Celestic Town · Canalave City · Iron Island',
      tag: 'Cap Lv 41 · Mine Badge',
      title: 'Celestic Ruins, Riley & Byron',
      body: 'Defeat Cyrus at Celestic Ruins for HM03 Surf, then Surf west from Jubilife across Route 218 to Canalave City. Sail to Iron Island to escort Riley through the caverns (receiving the Riolu Egg; return to B3F after beating Cynthia for Diancie!), read the myths in Canalave Library, and defeat Byron (Bronzong, Bastiodon, Magnezone, Steelix, Mega Mawile Lv 41 in Lighthouse Forge).',
      reward: 'Mine Badge · HM04 Strength · Riolu Egg · Raises Level Cap to 44',
    }),
    stage({
      code: 'SN-07',
      location: 'Lake Valor · Lake Verity · Route 216/217 · Snowpoint City',
      tag: 'Cap Lv 44 · Icicle Badge',
      title: 'Lake Crisis, Snowpoint Gym & Galactic HQ',
      body: 'Defeat Commanders Saturn (Lake Valor) and Mars (Lake Verity), trek north through Mt. Coronet and blizzard-swept Route 217 (grab HM08 Rock Climb!), and defeat Candice (Abomasnow, Froslass, Weavile, Mamoswine, Mega Glalie Lv 44 in Snow). Infiltrate Veilstone Galactic HQ to defeat Cyrus and Saturn and free Uxie, Mesprit, and Azelf.',
      reward: 'Icicle Badge · Master Ball · Galactic Key · Raises Level Cap to 50',
    }),
    stage({
      code: 'SN-08',
      location: 'Mt. Coronet Summit · Spear Pillar · Distortion World',
      tag: 'Climax · Origin Giratina',
      title: 'Spear Pillar & the Distortion World',
      body: 'Ascend Mt. Coronet with Surf, Strength, and Rock Climb to reach Spear Pillar. Team up with Barry against Mars and Jupiter, enter the Distortion World with Cynthia, navigate the gravity-shifted platforms and boulder puzzle, defeat Cyrus, and battle or capture Giratina (Lv 47). After the Distortion World, return to Sendoff Spring and Spear Pillar (with Adamant/Lustrous Orbs) for Dialga and Palkia.',
      reward: 'Griseous Orb · Distortion World Cleared',
    }),
    stage({
      code: 'SN-09',
      location: 'Sunyshore City · Victory Road · Sinnoh Pokémon League',
      tag: 'Cap Lv 50 to 62 · Champion',
      title: 'Volkner, Sinnoh Elite Four & Champion Cynthia',
      body: 'Visit Vista Lighthouse to bring Volkner back to Sunyshore Gym (Jolteon, Luxray, Hisuian Electrode, Electivire, Mega Raichu Y Lv 50 on Live Wire), receive HM07 Waterfall from Jasmine on the beach, and cross Victory Road (plus Marley’s Route 224 escort after National Dex). Defeat Aaron (Mega Orbeetle G), Bertha (Mega Sandaconda G), Flint (Mega Blaziken), Lucian (Mega Chimecho), and Champion Cynthia (Spiritomb, Roserade, Togekiss, Milotic, Lucario, Mega Garchomp Z Lv 62) to unlock the Sinnoh PC and Battle Zone!',
      reward: 'Beacon Badge · Sinnoh Champion · PC Unlocked · Raises Level Cap to 100',
    }),
    stage({
      code: 'SN-10',
      location: 'Fight Area · Survival Area · Stark Mountain · Resort Area',
      tag: 'Postgame · Battle Zone & Frontier',
      title: 'Battle Frontier, Stark Mountain & Resort Area',
      body: 'Sail from Snowpoint City to the Fight Area. Challenge all five Battle Frontier facilities (Battle Tower, Battle Factory with rental swaps, Battle Arcade roulette, Battle Castle CP shop, and Battle Hall single-species streak) to earn Silver and Gold Prints. Escort Buck through Stark Mountain to stop Charon and battle Heatran, visit the Battleground Gym Leader rematches in Survival Area, and furnish your Villa in the Resort Area.',
      reward: '5 Frontier Facilities · Stark Mountain · Resort Area Villa',
    }),
    event({
      id: 'v3-sinnoh-legends',
      code: 'LEGENDS',
      badge: 'ALL 18 SINNOH LEGENDS',
      title: 'Complete Sinnoh Legendary & Mythical Directory',
      body: 'Lake Trio: Uxie (Acuity Cavern), Azelf (Valor Cavern), Mesprit (Verity Cavern / Roaming). Creation Trio & Arceus: Giratina (Distortion World / Turnback Cave), Dialga & Palkia (Spear Pillar with Adamant/Lustrous Orbs), Arceus (Hall of Origin via Azure Flute). Lunar & Dream: Cresselia (Fullmoon Island), Darkrai (Newmoon Island via Member Card). Nature & Sea: Shaymin (Flower Paradise via Oak’s Letter), Manaphy & Phione (Canalave Poké Mart Egg + Solaceon Day Care), Heatran (Stark Mountain). Titans & New Sinnoh Shrines (Post-Cynthia): Regigigas (Snowpoint Temple B5F with the Hoenn Regis), Regieleki & Regidrago (Snowpoint Temple B5F shrines, Lv 70), Diancie (Iron Island B3F crystal shrine, Lv 70), and Enamorus (Sendoff Spring shrine, Lv 70).',
      reward: 'Completes All 18 Sinnoh National Dex Legendaries',
    }),
  ],
};
