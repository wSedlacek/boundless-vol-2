import { BASE, esc } from './assets';
import { guideSections, gymBadges } from '../generated/meta.json';
import rawAct3Bosses from './vol3-act3-bosses.json';
import type { Vol3BossMon, Vol3EncounterEntry } from './vol3-walkthrough';
import type { EditorialArtSlug } from './editorial-art';
import type { Difficulty } from './types';
import { renderChapterPlate } from './guide/editorial-chapters';

export interface Vol3Act3BossData {
  readonly tid: number;
  readonly kind: 'gym' | 'rival' | 'story';
  readonly gymOrder: number;
  readonly cap: number;
  readonly name: string;
  readonly location: string;
  readonly badge: string;
  readonly mons: ReadonlyArray<Vol3BossMon>;
  readonly challengeMons?: ReadonlyArray<Vol3BossMon>;
}

export interface Vol3Act3Stage {
  readonly code: string;
  readonly location: string;
  readonly tag: string;
  readonly title: string;
  readonly body: string;
  readonly reward?: string;
  readonly machine?: { readonly key: string; readonly area: string };
}

export interface Vol3Act3Event {
  readonly id: string;
  readonly code: string;
  readonly badge: string;
  readonly title: string;
  readonly body: string;
  readonly reward?: string;
}

export interface Vol3Act3BossMeta {
  readonly tid: number;
  readonly anchorId: string;
  readonly displayName: string;
  readonly kicker: string;
  readonly location: string;
  readonly trainerSlug: string;
  readonly typeLabel: string;
  readonly gymAccent: string;
  readonly badgeName?: string;
  readonly rewardText?: string;
  readonly storyDeck: string;
  readonly tip: string;
}

export interface Vol3Act3RouteBlock {
  readonly encId: number;
  readonly name: string;
  readonly note: string;
}

export type Vol3Act3TimelineItem =
  | { readonly kind: 'stage'; readonly key: string; readonly id: string; readonly stage: Vol3Act3Stage }
  | { readonly kind: 'event'; readonly key: string; readonly ev: Vol3Act3Event }
  | { readonly kind: 'zone'; readonly key: string; readonly zoneId: string; readonly label: string }
  | {
      readonly kind: 'route';
      readonly key: string;
      readonly route: Vol3Act3RouteBlock;
      readonly entries: ReadonlyArray<Vol3EncounterEntry>;
    }
  | { readonly kind: 'boss'; readonly key: string; readonly meta: Vol3Act3BossMeta; readonly data: Vol3Act3BossData };

export interface Vol3Act3ChapterSpec {
  readonly id: string;
  readonly chNum: string;
  readonly code: string;
  readonly shortLabel: string;
  readonly numberLabel: string;
  readonly regionKicker: string;
  readonly title: string;
  readonly capLabel: string;
  readonly accent: string;
  readonly badgeSlug?: string;
  readonly artSlug: EditorialArtSlug;
  readonly artAlt: string;
  readonly guidance: string;
  readonly leadProse: string;
  readonly objectives: ReadonlyArray<string>;
  readonly highlights: ReadonlyArray<string>;
  readonly items: ReadonlyArray<Vol3Act3TimelineItem>;
}

const act3BossList: ReadonlyArray<Vol3Act3BossData> = rawAct3Bosses as ReadonlyArray<Vol3Act3BossData>;
const ACT3_BOSS_BY_TID = new Map<number, Vol3Act3BossData>(act3BossList.map((b) => [b.tid, b]));

function bossItem(meta: Vol3Act3BossMeta): Vol3Act3TimelineItem {
  const data = ACT3_BOSS_BY_TID.get(meta.tid);
  if (!data) {
    throw new Error(`Missing Act III boss data for TID ${meta.tid} (${meta.displayName})`);
  }
  return { kind: 'boss', key: `boss-${meta.tid}`, meta, data };
}

function stageItem(stage: Vol3Act3Stage): Vol3Act3TimelineItem {
  const id = 'v3-a3-stage-' + stage.code.toLowerCase().replaceAll(/[^a-z0-9]+/gu, '-');
  return { kind: 'stage', key: id, id, stage };
}

function eventItem(ev: Vol3Act3Event): Vol3Act3TimelineItem {
  return { kind: 'event', key: ev.id, ev };
}

function zoneItem(zoneId: string, label: string): Vol3Act3TimelineItem {
  return { kind: 'zone', key: `v3a3-${zoneId}`, zoneId, label };
}

export const VOL3_ACT3_CHAPTERS: ReadonlyArray<Vol3Act3ChapterSpec> = [
  {
    id: 'v3-a3-1',
    chNum: '01',
    code: 'III-01',
    shortLabel: 'J1',
    numberLabel: 'ACT III · CH. 01',
    regionKicker: 'EASTERN UNOVA PROLOGUE',
    title: 'Aspertia & Nuvema Lead',
    capLabel: 'Cap Lv 18',
    accent: '#10b981',
    artSlug: 'celebi',
    artAlt: 'Official artwork of Celebi',
    guidance:
      'Start fresh at Lv 5 with Grookey, Fennekin, or Popplio, track Hilbert’s trail to Nuvema Town, and sail from Castelia Pier with N.',
    leadProse:
      'After Ghetsis’s cane fractures your Pokédex inside Giant Chasm, your Act II Pokémon and PC boxes are safely set aside behind the mismatched Owner ID while your Bag items stay with you, leaving only your HM field access reset until you earn it back through Johto Gym Badges. You wake up in Aspertia City with Hilbert’s corner-scratched Pokédex in hand. Meet Bianca on Aspertia Overlook to pick a Lv 5 starter (Grookey, Fennekin, or Popplio), push east through Pinwheel Forest past Neo Plasma stragglers, visit Hilbert’s Mom in Nuvema Town to learn he sailed for Johto last week, and meet N at Castelia Pier to charter the ferry to Olivine Harbor.',
    objectives: [
      'Wake up in Aspertia City and meet Bianca on the Overlook to choose Grookey, Fennekin, or Popplio at Lv 5.',
      'Cross Pinwheel Forest Outer and clear the Neo Plasma Straggler (Cap Lv 18) blocking the eastern trail.',
      'Speak with Hilbert’s Mom in Nuvema Town to learn Hilbert departed for Johto a week ago.',
      'Meet N on Castelia Pier to share the Nuvema lead and sail together to Olivine Harbor.',
    ],
    highlights: [
      'Your Act II party and PC boxes are kept safe until you return to Giant Chasm, and all six HMs stay locked until you earn each Johto Gym clearance.',
      'Eastern Unova’s prologue routes are scaled to a Cap Lv 18 opener so your Lv 5 Grookey, Fennekin, or Popplio team can catch coverage before boarding the ship.',
      'N joins the search at Castelia Pier and splits up with you across Johto so both of you can sweep the region for Hilbert.',
    ],
    items: [
      stageItem({
        code: 'STAGE 1.1',
        location: 'Aspertia City & Overlook',
        tag: 'FRESH START · LV 5',
        title: 'Wake Up After the Fracture & Choose Your Act III Starter',
        body: 'Step downstairs after waking in Aspertia House and head up to Aspertia Overlook. Bianca meets you with three Poké Balls holding Lv 5 Grookey, Fennekin, and Popplio. With Route 19 guarded and your earlier Act II team locked away by the Pokédex fracture, Bianca directs you east to ask Hilbert’s Mom in Nuvema Town where Hilbert went.',
        reward: 'Grookey, Fennekin, or Popplio (Lv 5)',
      }),
      eventItem({
        id: 'v3-a3-ev-s3-01',
        code: 'S3-01',
        badge: 'ASPERTIA HOUSE & OVERLOOK',
        title: 'Fresh Start & Bianca’s Nuvema Lead',
        body: 'Bianca notes that nobody in Unova has heard from Hilbert since N’s Castle and sends you east across Pinwheel Forest to check with Hilbert’s Mom in Nuvema Town.',
      }),
      zoneItem('zone-427', 'Aspertia City'),
      stageItem({
        code: 'STAGE 1.2',
        location: 'Pinwheel Forest (Inner & Outer)',
        tag: 'NEO PLASMA · LV 4 TO 9',
        title: 'Cross Pinwheel Forest & Clear the Neo Plasma Straggler',
        body: 'Cross Skyarrow Bridge into Pinwheel Forest Inner (Lv 4 to 7 wilds and Lv 6 to 7 trainers) and push through Pinwheel Forest Outer toward Nacrene, Route 3, Wellspring Cave, Striaton, Dreamyard, Route 2, Accumula, and Route 1. Defeat the Neo Plasma Straggler (Lv 8 to 9) blocking the outer forest trail.',
      }),
      zoneItem('zone-155', 'Pinwheel Forest Inner (East)'),
      zoneItem('zone-15502', 'Pinwheel Forest Inner (West)'),
      zoneItem('zone-154', 'Pinwheel Forest Outer'),
      bossItem({
        tid: 1330,
        anchorId: 'v3-a3-boss-pinwheel-plasma',
        displayName: 'Pinwheel Neo Plasma Straggler',
        kicker: 'ACT III PROLOGUE · PINWHEEL FOREST',
        location: 'Pinwheel Forest Outer',
        trainerSlug: 'plasma-grunt-m',
        typeLabel: 'Dark / Ground',
        gymAccent: '#475569',
        storyDeck:
          'A Neo Plasma scout left behind in Pinwheel Forest Outer tries to stop trainers heading east toward Nuvema Town.',
        tip: 'Train up to Lv 8 to 9 through Pinwheel Forest Inner first. Oran Berries keep both Purrloin and Sandile healthy against weak neutral hits.',
      }),
      zoneItem('zone-16', 'Nacrene City'),
      zoneItem('zone-321', 'Route 3'),
      zoneItem('zone-324', 'Wellspring Cave'),
      zoneItem('zone-6', 'Striaton City'),
      zoneItem('zone-152', 'Dreamyard'),
      zoneItem('zone-319', 'Route 2'),
      zoneItem('zone-397', 'Accumula Town'),
      zoneItem('zone-317', 'Route 1'),
      zoneItem('zone-389', 'Nuvema Town'),
      eventItem({
        id: 'v3-a3-ev-s3-02b',
        code: 'S3-02B',
        badge: 'NUVEMA TOWN · HILBERT’S HOUSE',
        title: 'Hilbert’s Mom Reveals the Johto Lead',
        body: 'Inside Hilbert’s Nuvema Town home, his mother tells you Hilbert stopped by briefly and left for Johto last week. Passing through Accumula Plaza on the way back echoes the choice made two years earlier.',
        reward: 'Opens Castelia Pier Departure',
      }),
      stageItem({
        code: 'STAGE 1.3',
        location: 'Castelia City · Prime Pier',
        tag: 'DEPARTURE',
        title: 'Partner Up with N & Sail to Olivine Harbor',
        body: 'Head back west across Skyarrow Bridge to Castelia Pier. N meets you at the gangplank; once he learns Hilbert crossed to Johto, he boards the ferry with you and agrees to split the search once you reach Olivine Harbor.',
        reward: 'Ferry Access to Olivine Harbor (Johto)',
      }),
      zoneItem('zone-32', 'Castelia City'),
      eventItem({
        id: 'v3-a3-ev-s3-03',
        code: 'S3-03',
        badge: 'CASTELIA PIER · JOHTO FERRY',
        title: 'Chartering the Boat with N',
        body: 'N listens to your lead from Nuvema Town and decides to travel to Johto alongside you to track down Hilbert. Talk to the sailor at the pier to depart for Olivine Harbor.',
      }),
    ],
  },
  {
    id: 'v3-a3-2',
    chNum: '02',
    code: 'III-02',
    shortLabel: 'J2',
    numberLabel: 'ACT III · CH. 02',
    regionKicker: 'OLIVINE HARBOR & CIANWOOD',
    title: 'Cianwood & Chuck',
    capLabel: 'Cap Lv 24',
    accent: '#ea580c',
    badgeSlug: 'storm',
    artSlug: 'lucario',
    artAlt: 'Official artwork of Lucario',
    guidance:
      'Arrive in Olivine Harbor, cross to Cianwood City, meet Colress on the beach, and earn the Storm Badge from Chuck to restore HM02 Fly.',
    leadProse:
      'The ferry docks at Olivine Harbor under a dark Lighthouse. With Jasmine tending Ampharos upstairs, N suggests taking the Cianwood boat first while he sweeps the western sea lanes. Explore Routes 47, 48, and Whirl Islands 1F to build a Cap Lv 24 squad, run into Colress running seaward Pokédex scans on Cianwood Beach, and defeat Leader Chuck for your first Johto Badge and HM02 Fly clearance.',
    objectives: [
      'Dock at Olivine Harbor, learn the Lighthouse is dark, and board the Cianwood crossing.',
      'Scout Routes 47, 48, and Whirl Islands 1F for Flying, Psychic, and Fairy answers before Cianwood Gym.',
      'Watch Colress run his seaward energy readout on Cianwood Beach (S3-04A).',
      'Defeat Leader Chuck (Cap Lv 24) in Cianwood Gym for the Storm Badge and restored HM02 Fly clearance.',
    ],
    highlights: [
      'Beating Chuck restores HM02 Fly so you can fast-travel back to visited Johto towns.',
      'Chuck’s Normal team caps at Lv 24 Mega Heracross (Heracronite, Skill Link); Challenge Mode adds Croagunk and Eviolite Pancham.',
      'Stop by the Cianwood Pharmacy to pick up the SecretPotion for Olivine Lighthouse before heading back east.',
    ],
    items: [
      eventItem({
        id: 'v3-a3-ev-s3-04',
        code: 'S3-04',
        badge: 'OLIVINE HARBOR · ARRIVAL',
        title: 'Dark Lighthouse & Cianwood Boat',
        body: 'Olivine’s Lighthouse beacon is out and Jasmine cannot leave Ampharos. N heads out to search the coast while you take the crossing to Cianwood City to challenge Chuck first.',
      }),
      zoneItem('zone-1024', 'Olivine City'),
      zoneItem('zone-1061', 'Route 40'),
      zoneItem('zone-1080', 'Route 41'),
      zoneItem('zone-1079', 'Cianwood City'),
      stageItem({
        code: 'STAGE 2.1',
        location: 'Routes 47, 48 & Whirl Islands 1F',
        tag: 'CIANWOOD APPROACH',
        title: 'Build Your Western Sea Roster',
        body: 'Cianwood’s cliffs and tidal caverns hold freshly retabled Gen 1 to 9 species tuned to Lv 16 to 22. Grab Flying, Psychic, or Fairy coverage here to handle Chuck’s Pancham, Meditite, and Heracross.',
      }),
      zoneItem('zone-1246', 'Route 47'),
      zoneItem('zone-1247', 'Cliff Cave'),
      zoneItem('zone-1228', 'Route 48'),
      zoneItem('zone-1250', 'Whirl Islands'),
      eventItem({
        id: 'v3-a3-ev-s3-04a',
        code: 'S3-04A',
        badge: 'CIANWOOD BEACH · COLRESS SCAN',
        title: 'Colress’s Seaward Scan',
        body: 'Colress stands along Cianwood Beach taking anomalous readings from across the strait, tracing the same Pokédex signal that fractured in Giant Chasm.',
      }),
      stageItem({
        code: 'STAGE 2.2',
        location: 'Cianwood City Gym',
        tag: 'GYM #1 · HM02 FLY',
        title: 'Defeat Chuck & Restore HM02 Fly',
        body: 'Shut off the waterfall mechanism inside Cianwood Gym and challenge Leader Chuck. Claiming the Storm Badge lifts your cap to Lv 29 and restores HM02 Fly.',
        reward: 'Storm Badge, HM02 Fly Restored, SecretPotion (Cianwood Pharmacy)',
        machine: { key: 'hm02', area: 'Cianwood Gym · Storm Badge' },
      }),
      zoneItem('zone-1087', 'Cianwood City Gym'),
      bossItem({
        tid: 1059,
        anchorId: 'v3-a3-boss-chuck',
        displayName: 'Chuck',
        kicker: 'JOHTO GYM #01 · CIANWOOD CITY',
        location: 'Cianwood City Gym',
        trainerSlug: 'chuck',
        typeLabel: 'Fighting',
        gymAccent: '#ea580c',
        badgeName: 'Storm Badge',
        rewardText: 'Storm Badge · Restores HM02 Fly',
        storyDeck:
          'Chuck opens Johto’s Olivine-first gauntlet with Pure Power Meditite, Iron Fist Pancham, and Mega Heracross (Heracronite).',
        tip: 'Flying and Fairy moves punish Mega Heracross cleanly before Skill Link multi-hit moves tear through your squad. Watch for Fake Out from Meditite (and Croagunk on Challenge Mode).',
      }),
    ],
  },
  {
    id: 'v3-a3-3',
    chNum: '03',
    code: 'III-03',
    shortLabel: 'J3',
    numberLabel: 'ACT III · CH. 03',
    regionKicker: 'ROUTE 39, OLIVINE LIGHTHOUSE & GYM',
    title: 'Olivine & Jasmine',
    capLabel: 'Cap Lv 29',
    accent: '#64748b',
    badgeSlug: 'mineral',
    artSlug: 'ampharos',
    artAlt: 'Official artwork of Ampharos',
    guidance:
      'Train up on Route 39 past Moomoo Farm, deliver the SecretPotion at Glitter Lighthouse, defeat Jasmine, and spot N heading north in Olivine Plaza.',
    leadProse:
      'Fly or ferry back to Olivine City with the SecretPotion from Cianwood Pharmacy. Before challenging Jasmine, you can scout Route 39 north of town (Lv 22 to 25 wilds and Moomoo Farm healing milk; the eastern exit to Route 38 stays blocked until Jasmine falls). Then climb Glitter Lighthouse to heal Ampharos, defeat Jasmine’s Steel-type squad at Cap Lv 29, and catch N moving north toward Ecruteak in Olivine Plaza.',
    objectives: [
      'Scout Route 39 north of Olivine City and stop by Moomoo Farm to prep Fire, Ground, and Fighting answers for Cap Lv 29.',
      'Deliver Cianwood’s SecretPotion to Jasmine atop Olivine Glitter Lighthouse.',
      'Defeat Leader Jasmine (Cap Lv 29) inside Olivine Gym for the Mineral Badge to clear the Route 39 eastern exit.',
      'Catch N crossing north in Olivine Plaza (S3-04B) as both of you trace Hilbert’s path toward Ecruteak.',
    ],
    highlights: [
      'Route 39 is open before Jasmine (Lv 22 to 25 wilds); the Miltank roadblock on its eastern border clears once you hold both the Storm and Mineral Badges.',
      'Jasmine pairs Eviolite Magnemite and Tinkatuff with Bronzor and Lv 29 Mega Steelix (Steelixite; Challenge Mode adds Eviolite Honedge).',
      'Fire, Ground, and Fighting moves hit her entire core; bring special attackers so Steelix’s high Defense does not stall you out.',
    ],
    items: [
      stageItem({
        code: 'STAGE 3.1',
        location: 'Route 39 & Moomoo Farm',
        tag: 'OLIVINE NORTH ROAD',
        title: 'Train on Route 39 & Stock Moomoo Milk',
        body: 'Head north from Olivine onto Route 39 for Lv 22 to 25 wild encounters, trainers, and Moomoo Milk supplies before challenging Jasmine. The road east into Route 38 opens right after you claim the Mineral Badge.',
      }),
      zoneItem('zone-1046', 'Route 39'),
      stageItem({
        code: 'STAGE 3.2',
        location: 'Glitter Lighthouse & Olivine Gym',
        tag: 'GYM #2 · MINERAL BADGE',
        title: 'Heal Ampharos & Challenge Jasmine',
        body: 'Climb Glitter Lighthouse to hand Jasmine the SecretPotion so the harbor beacon relights, then meet her inside Olivine Gym for Badge #2.',
        reward: 'Mineral Badge (Cap Lv 34)',
      }),
      zoneItem('zone-1062', 'Olivine Lighthouse'),
      zoneItem('zone-1076', 'Olivine City Gym'),
      bossItem({
        tid: 1061,
        anchorId: 'v3-a3-boss-jasmine',
        displayName: 'Jasmine',
        kicker: 'JOHTO GYM #02 · OLIVINE CITY',
        location: 'Olivine City Gym',
        trainerSlug: 'jasmine',
        typeLabel: 'Steel',
        gymAccent: '#64748b',
        badgeName: 'Mineral Badge',
        rewardText: 'Mineral Badge',
        storyDeck:
          'Jasmine tests your special-attacking coverage with Eviolite Magnemite, Tinkatuff, Bronzor, and Mega Steelix (Steelixite).',
        tip: 'Special Fire and Ground attacks melt Magnemite, Bronzor, and Steelix without bouncing off Steelix’s Defense. Watch Tinkatuff’s Fairy typing.',
      }),
      eventItem({
        id: 'v3-a3-ev-s3-04b',
        code: 'S3-04B',
        badge: 'OLIVINE CITY PLAZA',
        title: 'N Crossing North Toward Ecruteak',
        body: 'In Olivine Plaza, you spot N continuing north on Hilbert’s trail toward Ecruteak’s historic towers.',
      }),
    ],
  },
  {
    id: 'v3-a3-4',
    chNum: '04',
    code: 'III-04',
    shortLabel: 'J4',
    numberLabel: 'ACT III · CH. 04',
    regionKicker: 'ROUTE 38, ECRUTEAK & BURNED TOWER',
    title: 'Ecruteak & Morty',
    capLabel: 'Cap Lv 34',
    accent: '#7c3aed',
    badgeSlug: 'fog',
    artSlug: 'gengar',
    artAlt: 'Official artwork of Gengar',
    guidance:
      'Cross Route 38 into Ecruteak, rendezvous with N inside Burned Tower 1F, defeat Morty for the Fog Badge, and restore HM03 Surf.',
    leadProse:
      'With both the Storm and Mineral Badges clearing the eastern border past Route 39, push east across Route 38 into Ecruteak City. Explore Burned Tower 1F to rendezvous with N and examine the marks left by a trainer searching the ruins, and scout Route 37 south of town. Then step into Morty’s shadow-floor Gym at Cap Lv 34 to earn the Fog Badge and restore HM03 Surf across Johto’s waterways.',
    objectives: [
      'Cross Route 38 from Route 39 into Ecruteak City once Jasmine’s Mineral Badge clears the road east.',
      'Explore Ecruteak City and enter Burned Tower 1F for your rendezvous with N (S3-05).',
      'Scout Burned Tower 1F and Route 37 for Dark and Ghost counters before challenging Morty.',
      'Defeat Leader Morty (Cap Lv 34) in Ecruteak Gym for the Fog Badge and restored HM03 Surf clearance.',
    ],
    highlights: [
      'Defeating Morty restores HM03 Surf, opening Johto’s lakes and coastal shortcuts.',
      'Morty’s Ghost roster combines Drifloon, Spell Tag Misdreavus, Mega Sableye (Sablenite), and Lv 34 Gengar (Challenge Mode adds Eviolite Yamask).',
    ],
    items: [
      stageItem({
        code: 'STAGE 4.0',
        location: 'Route 38',
        tag: 'INLAND ROAD',
        title: 'Cross Route 38 Into Ecruteak',
        body: 'With the eastern exit past Route 39 open, work east along Route 38 (Lv 24 to 27 wilds and Lv 26 to 31 trainers) into Ecruteak City.',
      }),
      zoneItem('zone-1045', 'Route 38'),
      eventItem({
        id: 'v3-a3-ev-s3-05',
        code: 'S3-05',
        badge: 'ECRUTEAK CITY & BURNED TOWER 1F',
        title: 'N Rendezvous in the Burned Tower',
        body: 'N meets you in Ecruteak and inside Burned Tower 1F as you compare leads on Hilbert’s route eastward toward Violet City and the southern forests.',
      }),
      zoneItem('zone-1044', 'Ecruteak City'),
      stageItem({
        code: 'STAGE 4.1',
        location: 'Burned Tower 1F & Route 37',
        tag: 'RUINS & ORCHARD',
        title: 'Scout Ghost & Dark Answers Around Ecruteak',
        body: 'Clear Burned Tower 1F and dip south onto Route 37 for Dark, Normal, and Ghost recruits before stepping onto Morty’s invisible bridge.',
      }),
      zoneItem('zone-1092', 'Burned Tower 1F'),
      zoneItem('zone-1093', 'Burned Tower B1F'),
      zoneItem('zone-1043', 'Route 37'),
      stageItem({
        code: 'STAGE 4.2',
        location: 'Ecruteak City Gym',
        tag: 'GYM #3 · HM03 SURF',
        title: 'Defeat Morty & Restore HM03 Surf',
        body: 'Follow the lit tile path through Ecruteak Gym to reach Morty. Claiming the Fog Badge lifts your cap to Lv 39 and restores HM03 Surf.',
        reward: 'Fog Badge, HM03 Surf Restored',
        machine: { key: 'hm03', area: 'Ecruteak Gym · Fog Badge' },
      }),
      zoneItem('zone-1098', 'Ecruteak City Gym'),
      bossItem({
        tid: 1070,
        anchorId: 'v3-a3-boss-morty',
        displayName: 'Morty',
        kicker: 'JOHTO GYM #03 · ECRUTEAK CITY',
        location: 'Ecruteak City Gym',
        trainerSlug: 'morty',
        typeLabel: 'Ghost',
        gymAccent: '#7c3aed',
        badgeName: 'Fog Badge',
        rewardText: 'Fog Badge · Restores HM03 Surf',
        storyDeck:
          'Morty runs a tricky Ghost quartet led by Drifloon, Misdreavus, Mega Sableye (Sablenite), and Gengar.',
        tip: 'Fairy-type attackers break Mega Sableye’s Magic Bounce wall cleanly, while fast Dark or Ground hits punish Gengar before it sweeps. Watch out for Yamask’s bulk on Challenge Mode.',
      }),
    ],
  },
  {
    id: 'v3-a3-5',
    chNum: '05',
    code: 'III-05',
    shortLabel: 'J5',
    numberLabel: 'ACT III · CH. 05',
    regionKicker: 'VIOLET CITY & SPROUT TOWER',
    title: 'Violet & Falkner',
    capLabel: 'Cap Lv 39',
    accent: '#0284c7',
    badgeSlug: 'zephyr',
    artSlug: 'swanna',
    artAlt: 'Official artwork of Swanna',
    guidance:
      'Spot N outside Sprout Tower, battle Silver #1 on Sprout Tower 3F, defeat Falkner for the Zephyr Badge, and restore HM04 Strength.',
    leadProse:
      'Cross Route 36 into Violet City, where N is already investigating Sprout Tower (S3-05B). Climb Sprout Tower 2F to 3F to confront Silver in your first rival clash (Cap Lv 39), explore eastern Routes 31, 30, 29, and 46 if you need extra catches, and challenge Leader Falkner’s five-Pokémon Flying squad for the Zephyr Badge and HM04 Strength clearance.',
    objectives: [
      'Cross Route 36 into Violet City and meet N outside Sprout Tower (S3-05B).',
      'Ascend Sprout Tower and defeat Silver #1 (Cap Lv 39) on 3F.',
      'Scout Routes 31, 30, 29, and 46 for Electric, Rock, or Ice counters.',
      'Defeat Leader Falkner (Cap Lv 39) in Violet Gym for the Zephyr Badge and restored HM04 Strength clearance.',
    ],
    highlights: [
      'Beating Falkner restores HM04 Strength so you can push heavy boulders in Johto’s caves.',
      'Silver #1 fields Sneasel, Golbat, Magic Guard Kadabra, and Mega Feraligatr (Feraligite) at Cap Lv 39.',
      'Falkner scales up to a five-Pokémon Flying squad featuring Eviolite Gligar, Talonflame, Staraptor, and Mega Pidgeot (Pidgeotite; plus Murkrow on Challenge Mode).',
    ],
    items: [
      zoneItem('zone-1042', 'Route 36'),
      zoneItem('zone-1034', 'Violet City'),
      eventItem({
        id: 'v3-a3-ev-s3-05b',
        code: 'S3-05B',
        badge: 'VIOLET CITY · SPROUT TOWER',
        title: 'N Outside Sprout Tower',
        body: 'N greets you outside Sprout Tower after checking Violet City for any trace of Hilbert’s passage and warns you someone else is climbing the pillar ahead.',
      }),
      stageItem({
        code: 'STAGE 5.1',
        location: 'Sprout Tower 2F to 3F',
        tag: 'RIVAL CLASH #1',
        title: 'Climb Sprout Tower & Face Silver #1',
        body: 'Work past the Sage trainers up the swaying pillar to 3F, where Silver challenges you over what is stirring in Johto’s shrines and Rocket territory.',
      }),
      zoneItem('zone-1107', 'Sprout Tower 1F'),
      zoneItem('zone-1108', 'Sprout Tower 2F'),
      zoneItem('zone-1109', 'Sprout Tower 3F'),
      bossItem({
        tid: 1083,
        anchorId: 'v3-a3-boss-silver-1',
        displayName: 'Silver #1',
        kicker: 'ACT III RIVAL CLASH #01 · SPROUT TOWER 3F',
        location: 'Sprout Tower 3F',
        trainerSlug: 'silver',
        typeLabel: 'Mixed / Feraligatr',
        gymAccent: '#dc2626',
        storyDeck:
          'Silver intercepts you atop Sprout Tower with Technician Sneasel, Infiltrator Golbat, Magic Guard Kadabra, and Mega Feraligatr (Feraligite).',
        tip: 'Keep a sturdy Grass or Electric check healthy for Agility / Dragon Dance Feraligatr, and watch for Focus Sash on Challenge Mode Sneasel.',
      }),
      stageItem({
        code: 'STAGE 5.2',
        location: 'Routes 31, 30, 29 & 46',
        tag: 'EASTERN LOOP',
        title: 'Scout the New Bark & Cherrygrove Corridor',
        body: 'Take a quick loop east through Routes 31, 30, 29, and 46 for Electric, Rock, and Ice recruits before stepping into Violet Gym.',
      }),
      zoneItem('zone-1033', 'Route 31'),
      zoneItem('zone-1032', 'Route 30'),
      zoneItem('zone-103202', 'Route 30 North'),
      zoneItem('zone-1031', 'Cherrygrove City'),
      zoneItem('zone-1027', 'Route 29'),
      zoneItem('zone-1028', 'New Bark Town'),
      zoneItem('zone-1048', 'Route 46'),
      zoneItem('zone-1049', 'Ruins of Alph'),
      stageItem({
        code: 'STAGE 5.3',
        location: 'Violet City Gym',
        tag: 'GYM #4 · HM04 STRENGTH',
        title: 'Defeat Falkner & Restore HM04 Strength',
        body: 'Ride Violet Gym’s skyway lift to face Falkner. Winning the Zephyr Badge lifts your cap to Lv 44 and restores HM04 Strength.',
        reward: 'Zephyr Badge, HM04 Strength Restored',
        machine: { key: 'hm04', area: 'Violet Gym · Zephyr Badge' },
      }),
      zoneItem('zone-1110', 'Violet Gym Entrance'),
      zoneItem('zone-1111', 'Violet City Gym'),
      bossItem({
        tid: 1086,
        anchorId: 'v3-a3-boss-falkner',
        displayName: 'Falkner',
        kicker: 'JOHTO GYM #04 · VIOLET CITY',
        location: 'Violet City Gym',
        trainerSlug: 'falkner',
        typeLabel: 'Flying',
        gymAccent: '#0284c7',
        badgeName: 'Zephyr Badge',
        rewardText: 'Zephyr Badge · Restores HM04 Strength',
        storyDeck:
          'Falkner brings Corvisquire, Eviolite Gligar, Charti Berry Talonflame, Staraptor, and Mega Pidgeot (Pidgeotite).',
        tip: 'Ice moves crush Gligar while Electric checks handle Corvisquire, Staraptor, and Pidgeot. Charti Berry softens the first Rock hit on Talonflame.',
      }),
    ],
  },
  {
    id: 'v3-a3-6',
    chNum: '06',
    code: 'III-06',
    shortLabel: 'J6',
    numberLabel: 'ACT III · CH. 06',
    regionKicker: 'UNION CAVE, AZALEA & SLOWPOKE WELL',
    title: 'Azalea & Bugsy',
    capLabel: 'Cap Lv 44',
    accent: '#16a34a',
    badgeSlug: 'hive',
    artSlug: 'scizor',
    artAlt: 'Official artwork of Scizor',
    guidance:
      'Cross Route 32 and Union Cave into Azalea Town, disrupt the Neo Plasma and Rocket handoff, visit Kurt and Ilex Shrine, and beat Bugsy to restore HM01 Cut.',
    leadProse:
      'Travel south along Route 32, through Union Cave 1F, and across Route 33 into Azalea Town. At Slowpoke Well you catch a Neo Plasma defector making a handoff to Team Rocket (S3-05C), then visit Kurt’s House and witness Celebi’s warning at the Ilex Forest Shrine (S3-05A). Defeat Leader Bugsy at Cap Lv 44 for the Hive Badge and restored HM01 Cut clearance to open the path west through Ilex Forest.',
    objectives: [
      'Traverse Route 32, Union Cave 1F, and Route 33 to reach Azalea Town.',
      'Defeat the Azalea Neo Plasma Defector (Cap Lv 44) during the Slowpoke Well handoff (S3-05C).',
      'Visit Kurt’s House and investigate the Ilex Forest Shrine warning (S3-05A).',
      'Defeat Leader Bugsy (Cap Lv 44) in Azalea Gym for the Hive Badge and restored HM01 Cut clearance.',
    ],
    highlights: [
      'Beating Bugsy restores HM01 Cut so you can clear the saplings blocking Ilex Forest into Goldenrod.',
      'Bugsy’s Bug-type roster hits hard with Araquanid, Yanmega, Heracross, Mega Golisopod (Golisopite), and Scizor (plus Leavanny on Challenge Mode).',
    ],
    items: [
      stageItem({
        code: 'STAGE 6.1',
        location: 'Route 32, Union Cave 1F & Route 33',
        tag: 'SOUTHERN PASSAGE',
        title: 'Cross Union Cave Into Azalea Town',
        body: 'Follow the boardwalk south along Route 32, push through Union Cave 1F’s subterranean passages, and emerge on rainy Route 33 outside Azalea Town.',
      }),
      zoneItem('zone-1036', 'Route 32'),
      zoneItem('zone-103602', 'Route 32 South'),
      zoneItem('zone-1113', 'Union Cave 1F'),
      zoneItem('zone-1114', 'Union Cave B1F'),
      zoneItem('zone-1115', 'Union Cave B2F'),
      zoneItem('zone-1037', 'Route 33'),
      zoneItem('zone-1038', 'Azalea Town'),
      zoneItem('zone-1123', 'Slowpoke Well 1F'),
      eventItem({
        id: 'v3-a3-ev-s3-05c',
        code: 'S3-05C',
        badge: 'AZALEA TOWN · SLOWPOKE WELL',
        title: 'Neo Plasma & Team Rocket Handoff',
        body: 'Near Slowpoke Well you intercept a Neo Plasma defector transferring stolen tech to Team Rocket scouts, confirming both syndicates are converging on Johto.',
      }),
      bossItem({
        tid: 1331,
        anchorId: 'v3-a3-boss-azalea-plasma',
        displayName: 'Azalea Neo Plasma Defector',
        kicker: 'ACT III STORY · AZALEA TOWN',
        location: 'Azalea Town Slowpoke Well',
        trainerSlug: 'plasma-grunt-m',
        typeLabel: 'Dark / Poison / Ground',
        gymAccent: '#475569',
        storyDeck:
          'A Neo Plasma defector guarding the Slowpoke Well handoff fields Liepard, Garbodor, and Soft Sand Krookodile.',
        tip: 'Ground and Fighting answers sweep Liepard and Garbodor, while Water or Grass checks answer Soft Sand Krookodile.',
      }),
      eventItem({
        id: 'v3-a3-ev-s3-05a',
        code: 'S3-05A',
        badge: 'KURT’S HOUSE & ILEX FOREST SHRINE',
        title: 'Kurt’s Warning & Celebi’s Startle',
        body: 'Kurt warns that Rocket squads have been probing Ilex Forest’s Shrine. Stepping into the shrine clearing startles Celebi into vanishing before your eyes, foreshadowing the siege to come.',
      }),
      stageItem({
        code: 'STAGE 6.2',
        location: 'Azalea Town Gym',
        tag: 'GYM #5 · HM01 CUT',
        title: 'Defeat Bugsy & Restore HM01 Cut',
        body: 'Ride the Spinarak webs across Azalea Gym to reach Bugsy. Winning the Hive Badge lifts your cap to Lv 49 and restores HM01 Cut for Ilex Forest.',
        reward: 'Hive Badge, HM01 Cut Restored',
        machine: { key: 'hm01', area: 'Azalea Gym · Hive Badge' },
      }),
      zoneItem('zone-1125', 'Azalea Gym Entrance'),
      zoneItem('zone-1126', 'Azalea Town Gym'),
      bossItem({
        tid: 1108,
        anchorId: 'v3-a3-boss-bugsy',
        displayName: 'Bugsy',
        kicker: 'JOHTO GYM #05 · AZALEA TOWN',
        location: 'Azalea Town Gym',
        trainerSlug: 'bugsy',
        typeLabel: 'Bug',
        gymAccent: '#16a34a',
        badgeName: 'Hive Badge',
        rewardText: 'Hive Badge · Restores HM01 Cut',
        storyDeck:
          'Bugsy commands a five-Pokémon Bug squad: Araquanid, Yanmega, Heracross, Mega Golisopod (Golisopite), and Scizor.',
        tip: 'Flying, Rock, and Electric moves cover Araquanid, Yanmega, Heracross, and Mega Golisopod, while Fire shuts down Scizor’s Technician Bullet Punch.',
      }),
    ],
  },
  {
    id: 'v3-a3-7',
    chNum: '07',
    code: 'III-07',
    shortLabel: 'J7',
    numberLabel: 'ACT III · CH. 07',
    regionKicker: 'ILEX FOREST, GOLDENROD & RADIO TOWER',
    title: 'Goldenrod & Whitney',
    capLabel: 'Cap Lv 49',
    accent: '#ec4899',
    badgeSlug: 'plain',
    artSlug: 'stoutland',
    artAlt: 'Official artwork of Stoutland',
    guidance:
      'Use Cut through Ilex Forest into Goldenrod City, defeat Whitney for the Plain Badge, and confront Colress and N atop Radio Tower 6F.',
    leadProse:
      'Slice through Ilex Forest’s sapling with restored HM01 Cut, cross Route 34 into Goldenrod City, and challenge Whitney’s bulky Cap Lv 49 Normal team for the Plain Badge. Then investigate the Team Rocket patrols occupying Goldenrod and ascend Radio Tower 6F (S3-06), where Colress and N reveal why Rocket is broadcasting across eastern Johto.',
    objectives: [
      'Use restored HM01 Cut to cross Ilex Forest and follow Route 34 into Goldenrod City.',
      'Scout Route 35 and stock up at Goldenrod Department Store before entering the Gym.',
      'Defeat Leader Whitney (Cap Lv 49) in Goldenrod Gym for the Plain Badge.',
      'Investigate Rocket patrols in Goldenrod and ascend Radio Tower 6F to meet Colress and N (S3-06).',
    ],
    highlights: [
      'Whitney’s Cap Lv 49 roster pairs Farigiraf, Leftovers Clefable, Rocky Helmet Bewear, and Mega Lopunny (Lopunnite) with Leftovers Miltank (plus Chople Berry Lickilicky on Challenge Mode).',
      'Special Fighting or Steel coverage avoids Rocky Helmet recoil on Bewear and breaks Clefable and Miltank cleanly.',
    ],
    items: [
      stageItem({
        code: 'STAGE 7.1',
        location: 'Ilex Forest, Route 34 & Route 35',
        tag: 'GOLDENROD APPROACH',
        title: 'Cut Through Ilex Forest to Goldenrod Metropolis',
        body: 'Use HM01 Cut to pass through Ilex Forest onto Route 34, stop by the Goldenrod Department Store for TMs and evolution items, and scout Route 35 north of the city.',
      }),
      zoneItem('zone-1120', 'Ilex Forest'),
      zoneItem('zone-1039', 'Route 34'),
      zoneItem('zone-103902', 'Route 34 North'),
      zoneItem('zone-1040', 'Goldenrod City'),
      zoneItem('zone-1041', 'Route 35'),
      zoneItem('zone-1129', 'National Park'),
      stageItem({
        code: 'STAGE 7.2',
        location: 'Goldenrod City Gym',
        tag: 'GYM #6 · PLAIN BADGE',
        title: 'Break Through Whitney’s Normal-Type Core',
        body: 'Navigate Goldenrod Gym’s Clefairy floor to face Whitney at Cap Lv 49 and claim the Plain Badge.',
        reward: 'Plain Badge (Cap Lv 54)',
      }),
      zoneItem('zone-1146', 'Goldenrod City Gym'),
      bossItem({
        tid: 1141,
        anchorId: 'v3-a3-boss-whitney',
        displayName: 'Whitney',
        kicker: 'JOHTO GYM #06 · GOLDENROD CITY',
        location: 'Goldenrod City Gym',
        trainerSlug: 'whitney',
        typeLabel: 'Normal / Fairy',
        gymAccent: '#ec4899',
        badgeName: 'Plain Badge',
        rewardText: 'Plain Badge',
        storyDeck:
          'Whitney anchors Goldenrod with Farigiraf, Leftovers Clefable, Rocky Helmet Bewear, Mega Lopunny (Lopunnite), and Leftovers Miltank.',
        tip: 'Bring a Steel or Poison check for Clefable and a special attacker or burn user to neutralize Bewear and Miltank without eating Rocky Helmet chip.',
      }),
      eventItem({
        id: 'v3-a3-ev-s3-06',
        code: 'S3-06',
        badge: 'GOLDENROD CITY & RADIO TOWER 6F',
        title: 'Rocket Patrols, Colress & N',
        body: 'Inside Radio Tower 6F, you find Colress calibrating the broadcast antenna alongside N. Their findings confirm Team Rocket is mobilizing north around Mahogany Town and Blackthorn City.',
        reward: 'Opens Eastern Johto Pursuit',
      }),
    ],
  },
  {
    id: 'v3-a3-8',
    chNum: '08',
    code: 'III-08',
    shortLabel: 'J8',
    numberLabel: 'ACT III · CH. 08',
    regionKicker: 'ROUTE 42, MAHOGANY & LAKE OF RAGE',
    title: 'Mahogany & Pryce',
    capLabel: 'Cap Lv 54',
    accent: '#06b6d4',
    badgeSlug: 'glacier',
    artSlug: 'suicune',
    artAlt: 'Official artwork of Suicune',
    guidance:
      'Clear Rocket patrols in occupied Mahogany Town, witness N and Silver clash at Lake of Rage, and defeat Pryce for the Glacier Badge.',
    leadProse:
      'Surf east from Ecruteak along Route 42 into occupied Mahogany Town, where Team Rocket patrols hold the streets (S3-06A). Head north on Route 43 to Lake of Rage to witness N and Silver collide (S3-06B), then slide across Pryce’s snow-and-ice Gym at Cap Lv 54 for the Glacier Badge.',
    objectives: [
      'Cross Route 42 into occupied Mahogany Town and clear Mahogany Rocket Patrols #1 and #2 (Cap Lv 54).',
      'Travel north via Route 43 to Lake of Rage for N and Silver’s confrontation (S3-06B).',
      'Defeat Leader Pryce (Cap Lv 54) in Mahogany Gym for the Glacier Badge.',
    ],
    highlights: [
      'Pryce fields a full six-Pokémon Snow team: Mega Abomasnow (Abomasite), Cetitan, Frosmoth, Froslass, Weavile, and Mamoswine.',
      'Beating Pryce opens Route 44 and Ice Path toward Blackthorn City at Cap Lv 59.',
    ],
    items: [
      zoneItem('zone-1050', 'Route 42'),
      zoneItem('zone-105002', 'Route 42 East'),
      zoneItem('zone-1222', 'Mt. Mortar'),
      zoneItem('zone-1051', 'Mahogany Town'),
      stageItem({
        code: 'STAGE 8.1',
        location: 'Occupied Mahogany Town',
        tag: 'ROCKET OCCUPATION',
        title: 'Break the Mahogany Rocket Patrols',
        body: 'Team Rocket patrols lock down Mahogany’s square as part of their push toward Blackthorn. Clear both Rocket Patrol squads before heading north to Lake of Rage.',
      }),
      bossItem({
        tid: 1245,
        anchorId: 'v3-a3-boss-mahogany-rocket-1',
        displayName: 'Mahogany Rocket Patrol #1',
        kicker: 'ACT III STORY · OCCUPIED MAHOGANY',
        location: 'Occupied Mahogany Town',
        trainerSlug: 'rocket-grunt-m',
        typeLabel: 'Poison / Dark',
        gymAccent: '#334155',
        storyDeck:
          'First Rocket sentry squad holding Mahogany Town with Crobat, Intimidate Arbok, and Charcoal Houndoom.',
        tip: 'Ground and Rock coverage sweeps Arbok, Houndoom, and Crobat cleanly.',
      }),
      bossItem({
        tid: 1246,
        anchorId: 'v3-a3-boss-mahogany-rocket-2',
        displayName: 'Mahogany Rocket Patrol #2',
        kicker: 'ACT III STORY · OCCUPIED MAHOGANY',
        location: 'Occupied Mahogany Town',
        trainerSlug: 'rocket-grunt-m',
        typeLabel: 'Poison / Dark',
        gymAccent: '#334155',
        storyDeck: 'Second Rocket patrol guarding Mahogany’s northern exit with Weezing, Skuntank, and Honchkrow.',
        tip: 'Watch for Moxie Honchkrow and Ground-immune Levitate Weezing; Psychic and Electric attacks keep control.',
      }),
      zoneItem('zone-1052', 'Route 43'),
      zoneItem('zone-1053', 'Lake of Rage'),
      eventItem({
        id: 'v3-a3-ev-s3-06b',
        code: 'S3-06B',
        badge: 'LAKE OF RAGE · SHORELINE',
        title: 'N & Silver Clash at Lake of Rage',
        body: 'At Lake of Rage, N and Silver argue over Rocket’s grip on eastern Johto and the whereabouts of the Unova trainer spotted heading through Blackthorn.',
      }),
      stageItem({
        code: 'STAGE 8.2',
        location: 'Mahogany Town Gym',
        tag: 'GYM #7 · GLACIER BADGE',
        title: 'Shatter Pryce’s Snow Team',
        body: 'Slide across Mahogany Gym’s ice sheets and defeat Pryce’s six-Pokémon squad at Cap Lv 54 to claim the Glacier Badge.',
        reward: 'Glacier Badge (Cap Lv 59)',
      }),
      zoneItem('zone-1162', 'Mahogany Gym Room 1'),
      zoneItem('zone-1163', 'Mahogany Gym Room 2'),
      zoneItem('zone-1164', 'Mahogany Town Gym'),
      bossItem({
        tid: 1153,
        anchorId: 'v3-a3-boss-pryce',
        displayName: 'Pryce',
        kicker: 'JOHTO GYM #07 · MAHOGANY TOWN',
        location: 'Mahogany Town Gym',
        trainerSlug: 'pryce',
        typeLabel: 'Ice',
        gymAccent: '#06b6d4',
        badgeName: 'Glacier Badge',
        rewardText: 'Glacier Badge',
        storyDeck:
          'Pryce sets snow pressure with Mega Abomasnow (Abomasite), Cetitan, Frosmoth, Froslass, Weavile, and Mamoswine.',
        tip: 'Fire, Fighting, Steel, and Rock leads break through Pryce’s snow core quickly. Bring weather override or priority if Mega Abomasnow and Focus Sash Frosmoth try to set up.',
      }),
    ],
  },
  {
    id: 'v3-a3-9',
    chNum: '09',
    code: 'III-09',
    shortLabel: 'J9',
    numberLabel: 'ACT III · CH. 09',
    regionKicker: 'ICE PATH, BLACKTHORN, DRAGON’S DEN & CONVERGENCE',
    title: 'Clair, Dragon’s Den & Convergence',
    capLabel: 'Cap Lv 59 / 62',
    accent: '#4f46e5',
    badgeSlug: 'rising',
    artSlug: 'kingdra',
    artAlt: 'Official artwork of Kingdra',
    guidance:
      'Cross Route 44 and Ice Path past Colress’s ambush, clear Blackthorn’s Rocket blockade, earn the Rising Badge from Clair, reunite with Hilbert in Dragon’s Den, win the Ilex Forest Siege, and complete Return #1 and Return #2.',
    leadProse:
      'Push east across Route 44 into Ice Path 1F, where Colress and a Neo Plasma Veteran ambush you (S3-06C). Emerge into occupied Blackthorn City, break past the Blackthorn Rocket Patrol and Executive Proton guarding Dragon’s Den (S3-06A), and defeat Clair at Cap Lv 59 for the Rising Badge and restored HM05 Waterfall and HM06 Dive. Step into Dragon’s Den Cavern to reunite with Hilbert alongside N (S3-07), unlocking SELECT character switching and reclaiming Hilbert’s Act I party and PC boxes. Race back to Ilex Forest for the Shrine Siege against Rocket Sentries, Silver #2, and Boss Giovanni (Kingambit and Ursaluna, Cap Lv 62), then activate the shrine for Return #1 at Giant Chasm (unlocking Rosa’s Act II party and PC boxes) and the one-way Return #2 to Accumula Plaza to finish Act III and unlock the Post Game.',
    objectives: [
      'Cross Route 44 and Ice Path 1F, defeating the Ice Path Neo Plasma Veteran (Lv 54 to 56, S3-06C).',
      'Clear the Blackthorn Rocket Patrol and Executive Proton (Cap Lv 59) guarding Dragon’s Den Gate.',
      'Defeat Leader Clair (Cap Lv 59) in Blackthorn Gym for the Rising Badge and restored HM05 Waterfall and HM06 Dive.',
      'Enter Dragon’s Den Cavern to reunite with Hilbert alongside N (S3-07), unlocking SELECT character switching and Hilbert’s Act I Pokémon.',
      'Return to Ilex Forest Shrine and break the Siege: Rocket Sentries #1 and #2, Silver #2, and Boss Giovanni (Cap Lv 62, S3-08A).',
      'Complete Return #1 at Giant Chasm (defeat Ghetsis with your Act III squad to reclaim Rosa’s Act II Pokémon) and Return #2 in Accumula Plaza (refuse the split) to unlock the Post Game.',
    ],
    highlights: [
      'Reuniting with Hilbert in Dragon’s Den permanently unlocks SELECT character switching between Rosa and Hilbert and restores Hilbert’s Act I party and PC boxes.',
      'Boss Giovanni anchors the Ilex Forest Siege at Cap Lv 62 with Flame Orb Ursaluna, Moxie Honchkrow, Defiant Kingambit, Sheer Force Nidoking, Mega Kangaskhan (Kangaskhanite), and Assault Vest Rhyperior.',
      'After Return #2 in Accumula Plaza fades to black and saves, choose Continue to reload as Hilbert in his Nuvema Town bedroom with all three teams, full PC storage from every act, SELECT switching, and Celebi Time Travel unlocked for all three acts’ post-games.',
    ],
    items: [
      stageItem({
        code: 'STAGE 9.0',
        location: 'Route 44 & Ice Path 1F',
        tag: 'NEO PLASMA AMBUSH',
        title: 'Cross Ice Path & Defeat the Neo Plasma Veteran',
        body: 'Head east across Route 44 into Ice Path 1F. Colress and a Neo Plasma Veteran intercept you on the frozen floor before you can slide through to Blackthorn City.',
      }),
      zoneItem('zone-1054', 'Route 44'),
      zoneItem('zone-1238', 'Ice Path 1F'),
      zoneItem('zone-1239', 'Ice Path B1F'),
      eventItem({
        id: 'v3-a3-ev-s3-06c',
        code: 'S3-06C',
        badge: 'ICE PATH 1F · AMBUSH',
        title: 'Colress & Neo Plasma Ambush',
        body: 'Inside Ice Path 1F, Colress tracks the convergence pulse toward Blackthorn’s Dragon’s Den while a Neo Plasma Veteran tests your team.',
      }),
      bossItem({
        tid: 1332,
        anchorId: 'v3-a3-boss-icepath-plasma',
        displayName: 'Ice Path Neo Plasma Veteran',
        kicker: 'ACT III STORY · ICE PATH 1F',
        location: 'Ice Path 1F',
        trainerSlug: 'plasma-grunt-m',
        typeLabel: 'Ice / Dark / Steel',
        gymAccent: '#475569',
        storyDeck:
          'A Neo Plasma Veteran guarding Ice Path 1F fields Cryogonal, Expert Belt Weavile, and Eviolite Bisharp.',
        tip: 'Fighting-type coverage hits all three members for super-effective damage; watch for Sucker Punch from Lv 56 Bisharp.',
      }),
      zoneItem('zone-1055', 'Blackthorn City'),
      stageItem({
        code: 'STAGE 9.1',
        location: 'Occupied Blackthorn City',
        tag: 'ROCKET BLOCKADE',
        title: 'Break Blackthorn’s Rocket Patrol & Executive Proton',
        body: 'Team Rocket has sealed off Dragon’s Den Gate to keep anyone from reaching Hilbert. Clear the Blackthorn Rocket Patrol and Executive Proton (Cap Lv 59) before stepping into Blackthorn Gym.',
      }),
      eventItem({
        id: 'v3-a3-ev-s3-06a',
        code: 'S3-06A',
        badge: 'BLACKTHORN CITY · DRAGON’S DEN GATE',
        title: 'Executive Proton’s Blockade',
        body: 'Executive Proton holds the stairs to Dragon’s Den with a five-Pokémon Poison and Dark lineup, confirming Hilbert is inside the cavern.',
      }),
      bossItem({
        tid: 1205,
        anchorId: 'v3-a3-boss-blackthorn-rocket',
        displayName: 'Blackthorn Rocket Patrol',
        kicker: 'ACT III STORY · OCCUPIED BLACKTHORN',
        location: 'Occupied Blackthorn City',
        trainerSlug: 'rocket-grunt-m',
        typeLabel: 'Poison / Dark / Fighting',
        gymAccent: '#334155',
        storyDeck:
          'Rocket sentries patrol Blackthorn’s plaza with Scope Lens Drapion, Leftovers Scrafty, and Toxicroak.',
        tip: 'Ground and Fairy coverage cleans up Drapion, Scrafty, and Toxicroak.',
      }),
      bossItem({
        tid: 1207,
        anchorId: 'v3-a3-boss-proton',
        displayName: 'Executive Proton',
        kicker: 'TEAM ROCKET EXECUTIVE · DRAGON’S DEN GATE',
        location: 'Occupied Blackthorn City',
        trainerSlug: 'proton',
        typeLabel: 'Poison / Dark',
        gymAccent: '#334155',
        storyDeck:
          'Proton blocks Dragon’s Den with Weezing, Mega Houndoom (Houndoominite), Overqwil, Life Orb Honchkrow, and Crobat.',
        tip: 'Electric, Rock, and Ground moves break Proton’s Poison/Flying core; pack priority or a bulky Water or Rock check for Mega Houndoom.',
      }),
      stageItem({
        code: 'STAGE 9.2',
        location: 'Blackthorn City Gym',
        tag: 'GYM #8 · HM05 WATERFALL & HM06 DIVE',
        title: 'Defeat Clair & Restore Waterfall and Dive',
        body: 'Push the lava-pit boulders across Blackthorn Gym and defeat Clair’s six-Pokémon Dragon squad at Cap Lv 59. Winning the Rising Badge restores both HM05 Waterfall and HM06 Dive and opens Dragon’s Den.',
        reward: 'Rising Badge, HM05 Waterfall & HM06 Dive Restored',
        machine: { key: 'hm05', area: 'Blackthorn Gym · Rising Badge' },
      }),
      zoneItem('zone-1172', 'Blackthorn City Gym'),
      bossItem({
        tid: 1213,
        anchorId: 'v3-a3-boss-clair',
        displayName: 'Clair',
        kicker: 'JOHTO GYM #08 · BLACKTHORN CITY',
        location: 'Blackthorn City Gym',
        trainerSlug: 'clair',
        typeLabel: 'Dragon',
        gymAccent: '#4f46e5',
        badgeName: 'Rising Badge',
        rewardText: 'Rising Badge · Restores HM05 Waterfall & HM06 Dive',
        storyDeck:
          'Clair anchors Blackthorn with Mega Gyarados (Gyaradosite), Flygon, Assault Vest Archaludon, Noivern, Lum Berry Haxorus, and Scope Lens Kingdra.',
        tip: 'Fairy and Dragon answers handle Haxorus, Noivern, and Kingdra, while Fighting or Ground moves crack Assault Vest Archaludon.',
      }),
      zoneItem('zone-1168', 'Route 45'),
      zoneItem('zone-116802', 'Route 45 South'),
      zoneItem('zone-1225', 'Dark Cave'),
      stageItem({
        code: 'STAGE 9.3',
        location: 'Dragon’s Den Cavern',
        tag: 'HILBERT REUNION · ACT I ROSTER',
        title: 'Reunite with Hilbert & Unlock SELECT Switching',
        body: 'Surf inside Dragon’s Den Cavern to find Hilbert waiting at the inner clearing alongside N. After N and Hilbert settle their long search, Hilbert joins your side, unlocking SELECT character switching between Rosa and Hilbert and restoring Hilbert’s Act I party and PC boxes.',
        reward: 'Hilbert Joins Party, SELECT Switching, Act I Pokémon Restored',
      }),
      zoneItem('zone-1182', 'Dragon’s Den'),
      eventItem({
        id: 'v3-a3-ev-s3-07',
        code: 'S3-07',
        badge: 'DRAGON’S DEN CAVERN · REUNION',
        title: 'Reuniting with Hilbert & Reclaiming Act I Pokémon',
        body: 'N finally reaches Hilbert inside Dragon’s Den. With Hilbert joining your journey, you can switch between Rosa and Hilbert at any time via SELECT and access Hilbert’s Act I party and PC boxes before racing to Ilex Forest.',
        reward: 'SELECT Character Switching + Act I Party & PC Boxes',
      }),
      stageItem({
        code: 'STAGE 9.4',
        location: 'Ilex Forest Shrine',
        tag: 'SHRINE SIEGE · CAP LV 62',
        title: 'Win the Ilex Forest Siege Against Silver #2 & Giovanni',
        body: 'Fly to Azalea Town and step into Ilex Forest Shrine with N and Hilbert behind you. Team Rocket has surrounded the shrine; break through Rocket Sentries #1 and #2, Silver #2, and Team Rocket Boss Giovanni at Cap Lv 62. Once Rocket retreats, Colress arrives to read the shrine’s temporal resonance.',
      }),
      eventItem({
        id: 'v3-a3-ev-s3-08a',
        code: 'S3-08A',
        badge: 'ILEX FOREST SHRINE · SIEGE CLIMAX',
        title: 'Silver #2, Boss Giovanni & Colress’s Reading',
        body: 'You, N, and Hilbert confront Rocket’s siege at the shrine. After Silver and Giovanni are beaten and storm off, Colress reads the shrine’s distortion and identifies the exact point in Giant Chasm you must jump back to.',
      }),
      bossItem({
        tid: 1247,
        anchorId: 'v3-a3-boss-ilex-sentry-1',
        displayName: 'Ilex Siege Rocket Sentry #1',
        kicker: 'ILEX SHRINE SIEGE · SENTRY #1',
        location: 'Ilex Forest Shrine',
        trainerSlug: 'rocket-grunt-m',
        typeLabel: 'Poison / Dark',
        gymAccent: '#334155',
        storyDeck: 'First outer Rocket sentry guarding the shrine clearing with Skuntank, Houndoom, and Honchkrow.',
        tip: 'Ground and Rock coverage clears this opening sentry cleanly to conserve HP for Silver and Giovanni.',
      }),
      bossItem({
        tid: 1248,
        anchorId: 'v3-a3-boss-ilex-sentry-2',
        displayName: 'Ilex Siege Rocket Sentry #2',
        kicker: 'ILEX SHRINE SIEGE · SENTRY #2',
        location: 'Ilex Forest Shrine',
        trainerSlug: 'rocket-grunt-m',
        typeLabel: 'Poison / Dark',
        gymAccent: '#334155',
        storyDeck: 'Second Rocket sentry locking the inner path with Weezing, Drapion, and Muk.',
        tip: 'Psychic and Ground moves punch straight through Weezing, Drapion, and Muk.',
      }),
      bossItem({
        tid: 1244,
        anchorId: 'v3-a3-boss-silver-2',
        displayName: 'Silver #2',
        kicker: 'ACT III RIVAL CLASH #02 · ILEX SHRINE SIEGE',
        location: 'Ilex Forest Shrine',
        trainerSlug: 'silver',
        typeLabel: 'Mixed / Feraligatr',
        gymAccent: '#dc2626',
        storyDeck:
          'Silver pushes your team at the shrine with Focus Sash Weavile, Crobat, Alakazam, Air Balloon Magnezone, and Mega Feraligatr (Feraligite).',
        tip: 'Pop Air Balloon on Magnezone before clicking Ground moves, and keep priority or bulk ready for Weavile and Sheer Force Feraligatr.',
      }),
      bossItem({
        tid: 1249,
        anchorId: 'v3-a3-boss-giovanni',
        displayName: 'Team Rocket Boss Giovanni',
        kicker: 'ILEX FOREST SIEGE CLIMAX · CAP LV 62',
        location: 'Ilex Forest Shrine',
        trainerSlug: 'giovanni',
        typeLabel: 'Ground / Dark / Steel',
        gymAccent: '#991b1b',
        storyDeck:
          'Giovanni commands the full Rocket climax team: Flame Orb Ursaluna, Moxie Honchkrow, Defiant Kingambit, Sheer Force Nidoking, Mega Kangaskhan (Kangaskhanite), and Assault Vest Rhyperior.',
        tip: 'Fighting and Water attackers carry huge value against Ursaluna, Kingambit, Kangaskhan, and Rhyperior. Avoid triggering Defiant on Kingambit with Intimidate.',
      }),
      stageItem({
        code: 'STAGE 9.5',
        location: 'Ilex Shrine · Giant Chasm · Accumula Plaza',
        tag: 'RETURN #1 & RETURN #2',
        title: 'Defeat Ghetsis at Giant Chasm & Refuse the Split in Accumula',
        body: 'Interact with the Ilex Forest Shrine to trigger Return #1 back to Giant Chasm, where you defeat Ghetsis with your Act III team without being sealed off and unlock Rosa’s Act II party and PC boxes. Back at the shrine, Colress realizes the fracture began even earlier; N and Hilbert exchange their final words before Hilbert makes the one-way jump back into the middle of Accumula Plaza’s first speech. Choose the third option refusing both Truth and Ideals, watch N walk off into the quiet fade to black, and choose Continue to reload as Hilbert in Nuvema Town with every era, squad, and post-game unlocked.',
        reward: 'Act II Pokémon Restored, Celebi Time Travel, Post Game Unlocked',
      }),
      eventItem({
        id: 'v3-a3-ev-s3-08',
        code: 'S3-08',
        badge: 'RETURN #1 · GIANT CHASM CONVERGENCE',
        title: 'Return #1: Defeating Ghetsis & Reclaiming Act II Pokémon',
        body: 'Touching the Ilex Shrine sends you straight back to Giant Chasm’s climax with your Act III squad intact. Defeat Ghetsis through the full battle and post-battle resolution to unlock Rosa’s Act II party and PC boxes and return to the shrine.',
        reward: 'Act II Party & PC Boxes Restored',
      }),
      eventItem({
        id: 'v3-a3-ev-s3-09',
        code: 'S3-09',
        badge: 'ILEX SHRINE · ONE-WAY RETURN #2',
        title: 'N & Hilbert’s Farewell at the Shrine',
        body: 'When the timeline still holds its scar, Colress pinpoints Accumula Plaza two years earlier as the true root. N and Hilbert exchange their final words before Hilbert interacts with the shrine for the one-way jump.',
      }),
      eventItem({
        id: 'v3-a3-ev-s3-10',
        code: 'S3-10',
        badge: 'ACCUMULA PLAZA · TRUE ENDING',
        title: 'Refusing the Split & Entering Post Game',
        body: 'Returning mid-conversation in Accumula Town, choose the third option refusing both Truth and Ideals. N reflects quietly and walks off-screen as the scene fades to black, saves, and returns to the title screen. Choosing Continue reloads you as Hilbert in his Nuvema Town bedroom with all three teams, full PC storage from every act, SELECT switching, and Celebi Time Travel open for all three acts’ post-games.',
        reward: 'Post Game (Iris Cap 67, Alder Cap 75, Indigo Cap 86, Red Cap 95)',
      }),
    ],
  },
];

interface CompiledChunkPayload {
  readonly blocks?: ReadonlyArray<string>;
  readonly packs?: ReadonlyArray<{ readonly url: string }>;
}

const ACT3_ZONE_SOURCES: Readonly<Record<string, ReadonlyArray<string>>> = {
  'v3-a3-1': ['ch-1', 'ch-3', 'ch-10'],
  'v3-a3-2': ['ch-11', 'ch-12', 'ch-13'],
  'v3-a3-3': ['ch-11'],
  'v3-a3-4': ['ch-11', 'ch-12'],
  'v3-a3-5': ['ch-11', 'ch-12'],
  'v3-a3-6': ['ch-12'],
  'v3-a3-7': ['ch-12'],
  'v3-a3-8': ['ch-12'],
  'v3-a3-9': ['ch-12', 'ch-13'],
};

const SOURCE_CHUNK_URLS = new Map<string, string>(guideSections.map((sec) => [sec.id, sec.chunkUrl]));
const sourceZoneSpreadCache = new Map<string, Promise<Record<string, string>>>();
const act3ZoneChunkCache = new Map<string, Promise<Record<string, string>>>();

const ACT3_ALLOWED_GIFT_IDS = new Set([
  'gift-440-0',
  'gift-179-0',
  'gift-194-0',
  'gift-218-0',
  'gift-133-0-2',
  'gift-147-0',
  'gift-trade-29',
  'gift-trade-30',
  'gift-trade-31',
  'gift-trade-32',
  'gift-trade-33',
  'gift-trade-34',
  'static-185-0',
  'static-131-0',
  'static-101-0',
  'static-130-0',
]);

const ACT3_GIFT_LEVEL_OVERRIDES: Readonly<Record<string, number>> = {
  'gift-133-0-2': 42,
  'gift-trade-29': 14,
  'gift-trade-30': 14,
  'gift-trade-31': 22,
  'gift-trade-32': 35,
  'gift-trade-33': 45,
  'gift-trade-34': 54,
  'static-185-0': 34,
  'static-131-0': 44,
  'static-101-0': 48,
  'static-130-0': 52,
};

// Vol. II Team Flare, Bell Tower clones, Eastern Unova Postgame cameos, and Act II Castelia trainers hidden in Act III spreads.
const ACT3_EXCLUDED_TRAINER_IDS = new Set([
  357, 494, 495, 496, 501, 502, 503, 592, 691, 692, 706, 709, 837, 844, 1109, 1110, 1111, 1112, 1146, 1147, 1168, 1169,
  1170, 1171, 1172, 1173, 1174, 1175, 1176, 1177, 1178, 1179, 1181, 1182, 1214, 1215, 1216, 1217, 1218, 1219, 1220,
  1222, 1224, 1225, 1226, 1227, 1228, 1229, 1232, 1233, 1234, 1235, 1236, 1254, 1255,
]);

// Vol. II suppressed (Team Skull, Team Flare, AZ) and Post Game / Act II event cards excluded from Act III spreads.
const ACT3_EXCLUDED_EVENT_IDS = new Set([
  'ev-321-e1',
  'ev-16-e1',
  'ev-155-e1',
  'ev-15502-e1',
  'ev-1038-e1',
  'ev-1050-e1',
  'ev-1054-e1',
  'ev-116802-e1',
  'ev-1246-e1',
]);

const ACT3_EXCLUDED_PIN_PATTERNS = [
  /Team Skull/iu,
  /Gladion/iu,
  /Lillie/iu,
  /Team Flare/iu,
  /\bAZ’s Warning\b/iu,
  /\bXerneas\b/iu,
  /\bCalem\b/iu,
  /Cheren Partners Up/iu,
  /Ex-Sage Gorm/iu,
  /Static Uxie/iu,
  /Bianca.*Postgame Rematch/iu,
  /\bEusine\b/iu,
  /Suicune/iu,
  /Zinnia/iu,
  /Dance Theater Rescue/iu,
];

export interface Act3SpreadRoot {
  readonly id: string;
  querySelectorAll<E extends Element = Element>(selectors: string): Iterable<E>;
}

export function scrubAct3SpreadElements(root: Act3SpreadRoot): void {
  for (const el of root.querySelectorAll('.area-beat-stack,.wt-stage,.castelia-puzzles,.cp-box')) {
    el.remove();
  }
  for (const ev of root.querySelectorAll<HTMLElement>('.ev-beat-card[id]')) {
    if (ACT3_EXCLUDED_EVENT_IDS.has(ev.id)) {
      ev.remove();
    }
  }
  for (const pin of root.querySelectorAll<HTMLElement>('.atlas-pin.ap-event,.ak-row')) {
    const text = pin.textContent ?? '';
    if (ACT3_EXCLUDED_PIN_PATTERNS.some((re) => re.test(text))) {
      pin.remove();
    }
  }
  if (root.id === 'zone-32') {
    for (const sub of root.querySelectorAll<HTMLElement>('.ak-sub')) {
      if (/harlequin|clown|opens postgame/iu.test(sub.textContent ?? '')) {
        sub.innerHTML = sub.innerHTML
          .replaceAll(/\s*·\s*Talk to Harlequin inside!/giu, '')
          .replaceAll(/\s*·\s*Harlequin in Lobby \+ /giu, ' · ')
          .replaceAll(/Bianca gifts Dowsing Machine \+ Harlequin check-in/giu, 'North Gate')
          .replaceAll(/\s*·\s*Harlequin check-in inside gate\s*·\s*Opens Postgame/giu, ' · Open to Skyarrow Bridge')
          .replaceAll(/\s*&amp;\s*Harlequin Hunt start on promenade/giu, '');
      }
    }
  }
  for (const gift of root.querySelectorAll<HTMLElement>('article.gift-page')) {
    const id = gift.id || gift.dataset['choiceGroup'] || '';
    if (!ACT3_ALLOWED_GIFT_IDS.has(id)) {
      gift.remove();
      continue;
    }
    const newLv = ACT3_GIFT_LEVEL_OVERRIDES[id];
    if (newLv !== undefined) {
      gift.innerHTML = gift.innerHTML.replaceAll(/Lv(?:\s|&nbsp;)+\d+/gu, `Lv&nbsp;${newLv}`);
    }
  }
  for (const row of root.querySelectorAll<HTMLElement>('.ak-row[onclick*="static-"],.ak-row[onclick*="gift-"]')) {
    const onclick = row.getAttribute('onclick') ?? '';
    const match = /((?:static|gift)-[a-z0-9-]+)/iu.exec(onclick);
    if (!match?.[1]) {
      continue;
    }
    const targetId = match[1];
    if (!ACT3_ALLOWED_GIFT_IDS.has(targetId)) {
      row.remove();
      continue;
    }
    const newLv = ACT3_GIFT_LEVEL_OVERRIDES[targetId];
    if (newLv !== undefined) {
      row.innerHTML = row.innerHTML.replaceAll(/Lv(?:\s|&nbsp;)+\d+/gu, `Lv&nbsp;${newLv}`);
    }
  }
  for (const card of root.querySelectorAll<HTMLElement>('.rt-card[data-tid]')) {
    const tid = Number(card.dataset['tid']);
    if (ACT3_EXCLUDED_TRAINER_IDS.has(tid)) {
      card.remove();
    }
  }
  for (const row of root.querySelectorAll<HTMLElement>('.ak-row[onclick*="scrollToMapTrainer("]')) {
    const m = /scrollToMapTrainer\(\d+,\s*(\d+)\)/u.exec(row.getAttribute('onclick') ?? '');
    if (m && ACT3_EXCLUDED_TRAINER_IDS.has(Number(m[1]))) {
      row.remove();
    }
  }
}

function scrubAct3Spread(root: HTMLElement): void {
  scrubAct3SpreadElements(root);
  if (root.id === 'zone-427') {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      if (node.nodeValue?.includes('Snivy')) {
        node.nodeValue = node.nodeValue
          .replaceAll('Snivy / Tepig / Oshawott', 'Grookey / Fennekin / Popplio')
          .replaceAll('Snivy, Tepig, or Oshawott', 'Grookey, Fennekin, or Popplio');
      }
    }
  }
}

function extractZoneSpreadsFromBlock(html: string, target: Record<string, string>): void {
  const tpl = document.createElement('template');
  tpl.innerHTML = html;
  for (const spread of tpl.content.querySelectorAll<HTMLElement>('article.route-spread[id^="zone-"]')) {
    if (spread.id && !(spread.id in target)) {
      scrubAct3Spread(spread);
      target[spread.id] = spread.outerHTML;
    }
  }
  for (const gym of tpl.content.querySelectorAll<HTMLElement>('[id^="zone-"][data-gym-layout]')) {
    if (gym.id && !(gym.id in target)) {
      scrubAct3Spread(gym);
      const next = gym.nextElementSibling;
      const leadHtml = next?.classList.contains('gym-lead-card') ? next.outerHTML : '';
      target[gym.id] = gym.outerHTML + leadHtml;
    }
  }
}

function loadSourceSectionZones(sourceId: string): Promise<Record<string, string>> {
  const existing = sourceZoneSpreadCache.get(sourceId);
  if (existing) {
    return existing;
  }
  const chunkUrl = SOURCE_CHUNK_URLS.get(sourceId);
  if (!chunkUrl) {
    return Promise.resolve({});
  }
  const req = fetch(`${BASE}${chunkUrl}`)
    .then(async (res) => {
      if (!res.ok) {
        sourceZoneSpreadCache.delete(sourceId);
        return {};
      }
      const payload = (await res.json()) as CompiledChunkPayload;
      const blocks: string[] = [...(payload.blocks ?? [])];
      const packUrls = (payload.packs ?? []).map((pack) => pack.url);
      if (packUrls.length > 0) {
        const packBlocks = await Promise.all(
          packUrls.map((url) =>
            fetch(`${BASE}${url}`)
              .then((packRes) => (packRes.ok ? (packRes.json() as Promise<ReadonlyArray<string>>) : []))
              .catch(() => []),
          ),
        );
        for (const group of packBlocks) {
          blocks.push(...group);
        }
      }
      const spreads: Record<string, string> = {};
      for (const html of blocks) {
        extractZoneSpreadsFromBlock(html, spreads);
      }
      return spreads;
    })
    .catch(() => {
      sourceZoneSpreadCache.delete(sourceId);
      return {};
    });
  sourceZoneSpreadCache.set(sourceId, req);
  return req;
}

export function loadAct3ZoneChunk(chapterId: string): Promise<Record<string, string>> {
  const existing = act3ZoneChunkCache.get(chapterId);
  if (existing) {
    return existing;
  }
  const sources = ACT3_ZONE_SOURCES[chapterId] ?? [];
  const req = Promise.all(sources.map((srcId) => loadSourceSectionZones(srcId))).then((groups) => {
    const merged: Record<string, string> = {};
    for (const group of groups) {
      Object.assign(merged, group);
    }
    if (sources.length > 0 && Object.keys(merged).length === 0) {
      act3ZoneChunkCache.delete(chapterId);
    }
    return merged;
  });
  act3ZoneChunkCache.set(chapterId, req);
  return req;
}

export const VOL3_ACT3_CHAPTER_BY_ID = new Map<string, Vol3Act3ChapterSpec>(
  VOL3_ACT3_CHAPTERS.map((ch) => [ch.id, ch]),
);

export function buildAct3ChapterPlate(ch: Vol3Act3ChapterSpec, diff: Difficulty): string {
  const badges = ch.badgeSlug ? gymBadges.filter((b) => b.slug === ch.badgeSlug) : [];
  const stops = ch.items.flatMap((item) => {
    if (item.kind === 'boss') {
      return [
        {
          href: '#' + item.meta.anchorId,
          code: item.data.kind === 'gym' ? 'GYM ' + item.data.gymOrder : 'VS',
          label: '★ ' + item.meta.displayName,
          isBoss: true,
        },
      ];
    }
    if (item.kind === 'stage') {
      return [
        {
          href: '#' + item.id,
          code: item.stage.code.replace(/^STAGE\s+/u, ''),
          label: item.stage.location,
          isBoss: false,
        },
      ];
    }
    return [];
  });
  return renderChapterPlate({
    secId: ch.id,
    badges,
    chNum: ch.chNum,
    volumeLabel: ch.id === 'v3-a3-1' ? 'UNOVA · ACT III' : 'JOHTO · ACT III',
    eagerArt: ch.chNum === '01',
    kickerText: `${ch.numberLabel} · ${ch.regionKicker}`,
    capRaw:
      diff === 'easy' ? 'EASY · CAPS OFF' : `${ch.capLabel.toUpperCase()}${diff === 'challenge' ? ' · CHALLENGE' : ''}`,
    titleText: ch.title,
    subText: ch.regionKicker,
    leadHtml: esc(ch.leadProse),
    artSlug: ch.artSlug,
    artAlt: ch.artAlt,
    stops,
  });
}
