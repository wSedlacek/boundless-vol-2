import { BASE, esc } from './assets';
import { guideSections, gymBadges } from '../generated/meta.json';
import rawAct3Bosses from './vol3-act3-bosses.json';
import type { Vol3BossMon, Vol3EncounterEntry } from './vol3-walkthrough';
import type { EditorialArtSlug } from './editorial-art';
import type { Difficulty } from './types';
import { renderChapterPlate } from './guide/editorial-chapters';

export interface Vol3Act3BossData {
  readonly tid: number;
  readonly chalTid?: number;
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
  readonly quote?: string;
  readonly arenaBrief?: string;
  readonly dossierLore?: string;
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
    regionKicker: 'OLIVINE HARBOR, ROUTES 39/38 & ECRUTEAK',
    title: 'Ecruteak & Morty',
    capLabel: 'Cap Lv 24',
    accent: '#7c3aed',
    badgeSlug: 'fog',
    artSlug: 'gengar',
    artAlt: 'Official artwork of Gengar',
    guidance:
      'Arrive at Olivine Harbor with Surf locked, push north across Routes 39 and 38 into Ecruteak, meet N inside Burned Tower 1F, and defeat Morty for the Fog Badge, Sablenite, and restored HM03 Surf.',
    leadProse:
      'The ferry docks at Olivine Harbor under a dark Lighthouse while HM03 Surf stays locked behind your first Johto Gym clearance. Head north overland through Route 39 past Moomoo Farm and east across Route 38 into Ecruteak City. Rendezvous with N inside Burned Tower 1F, scout Burned Tower B1F and Route 37 for Dark and Fairy coverage, and defeat Leader Morty at Cap Lv 24 for the Fog Badge, Sablenite, and restored HM03 Surf so you can cross the western sea to Cianwood.',
    objectives: [
      'Dock at Olivine Harbor (S3-04), note the dark Lighthouse and locked Surf access, and head north overland toward Ecruteak.',
      'Scout Route 39, Route 38, Burned Tower, and Route 37 for Dark, Normal, and Fairy answers before challenging Ecruteak Gym.',
      'Rendezvous with N inside Burned Tower 1F (S3-05) to compare notes on Hilbert’s trail through Johto.',
      'Defeat Leader Morty (Cap Lv 24) in Ecruteak Gym for the Fog Badge, Sablenite, and restored HM03 Surf clearance.',
    ],
    highlights: [
      'Beating Morty awards Sablenite and restores HM03 Surf so you can cross Routes 40 and 41 to Cianwood City.',
      'Morty’s Cap Lv 24 Ghost roster pairs Drifloon and Spell Tag Misdreavus with Mega Sableye (Sablenite; Challenge Mode adds Eviolite Yamask).',
      'Stop by Moomoo Farm on Route 39 on the way north to stock healing Moomoo Milk for your fresh Act III squad.',
    ],
    items: [
      eventItem({
        id: 'v3-a3-ev-s3-04',
        code: 'S3-04',
        badge: 'OLIVINE HARBOR · ARRIVAL',
        title: 'Dark Lighthouse & Inland Route North',
        body: 'Olivine’s Lighthouse beacon is out and Jasmine cannot leave Ampharos. With HM03 Surf still locked until you earn your first Johto clearance, N heads inland to trace Hilbert’s trail while you follow Routes 39 and 38 north to Ecruteak City.',
      }),
      zoneItem('zone-1024', 'Olivine City'),
      stageItem({
        code: 'STAGE 2.1',
        location: 'Routes 39 & 38, Burned Tower & Route 37',
        tag: 'MAINLAND APPROACH',
        title: 'Build Your Mainland Squad Around Ecruteak',
        body: 'Follow Route 39 past Moomoo Farm and push east along Route 38 into Ecruteak City. Explore Burned Tower and dip south onto Route 37 for Dark, Normal, and Fairy recruits before stepping onto Morty’s shadow bridge.',
      }),
      zoneItem('zone-1046', 'Route 39'),
      zoneItem('zone-1045', 'Route 38'),
      eventItem({
        id: 'v3-a3-ev-s3-05',
        code: 'S3-05',
        badge: 'ECRUTEAK CITY & BURNED TOWER 1F',
        title: 'N Rendezvous in the Burned Tower',
        body: 'N meets you in Ecruteak and inside Burned Tower 1F as you examine the clues left behind and plan how to reopen the sea lanes toward Cianwood and Olivine.',
      }),
      zoneItem('zone-1044', 'Ecruteak City'),
      zoneItem('zone-1092', 'Burned Tower 1F'),
      zoneItem('zone-1093', 'Burned Tower B1F'),
      zoneItem('zone-1043', 'Route 37'),
      stageItem({
        code: 'STAGE 2.2',
        location: 'Ecruteak City Gym',
        tag: 'GYM #1 · HM03 SURF',
        title: 'Defeat Morty & Restore HM03 Surf',
        body: 'Follow the lit tile path through Ecruteak Gym to reach Leader Morty. Claiming the Fog Badge lifts your cap to Lv 29, awards Sablenite, and restores HM03 Surf.',
        reward: 'Fog Badge, HM03 Surf Restored, Sablenite',
        machine: { key: 'hm03', area: 'Ecruteak Gym · Fog Badge' },
      }),
      zoneItem('zone-1098', 'Ecruteak City Gym'),
      bossItem({
        tid: 1070,
        anchorId: 'v3-a3-boss-morty',
        displayName: 'Morty',
        kicker: 'JOHTO GYM #01 · ECRUTEAK CITY',
        location: 'Ecruteak City Gym',
        trainerSlug: 'morty',
        typeLabel: 'Ghost',
        gymAccent: '#7c3aed',
        badgeName: 'Fog Badge',
        rewardText: 'Fog Badge · Restores HM03 Surf · Sablenite',
        quote:
          'Legends never answer noise or force. Step onto the shadow floor and show me what your heart still holds.',
        arenaBrief:
          'Follow the lit stepping stones through Ecruteak Gym’s pitch-dark hall; stepping off the narrow path drops you back to the entrance.',
        dossierLore:
          'Ecruteak’s mystic Seer has kept quiet vigil over the Burned and Bell Towers for years, watching the city’s harmony fray as the Kimono Girls drift apart and unfamiliar trainers pass through from Unova. Facing your rebuilt team alongside N’s search convinces Morty that quiet sincerity still moves people and Pokémon alike. His Cap Lv 24 Ghost squad pairs Drifloon and Spell Tag Misdreavus with Mega Sableye (Sablenite), rewarding Fairy and Normal pivots and restoring HM03 Surf so you can cross the western sea.',
        storyDeck:
          'Morty opens Johto’s Mainland-first gauntlet at Cap Lv 24 with Drifloon, Spell Tag Misdreavus, and Mega Sableye (Sablenite).',
        tip: 'Fairy-type attacks break Mega Sableye cleanly without triggering Magic Bounce, and Normal-type pivots soak Ghost STAB while you clear Drifloon and Misdreavus (plus Eviolite Yamask on Challenge Mode).',
      }),
    ],
  },
  {
    id: 'v3-a3-3',
    chNum: '03',
    code: 'III-03',
    shortLabel: 'J3',
    numberLabel: 'ACT III · CH. 03',
    regionKicker: 'ROUTES 40/41, CIANWOOD & CLIFF CAVE',
    title: 'Cianwood & Chuck',
    capLabel: 'Cap Lv 29',
    accent: '#ea580c',
    badgeSlug: 'storm',
    artSlug: 'lucario',
    artAlt: 'Official artwork of Lucario',
    guidance:
      'Surf west from Olivine across Routes 40 and 41 to Cianwood City, meet Colress on the beach, defeat Chuck for the Storm Badge, Heracronite, and HM02 Fly, and pick up the SecretPotion.',
    leadProse:
      'With HM03 Surf restored by Morty’s Fog Badge, return to Olivine’s western shoreline and Surf across Routes 40 and 41 to Cianwood City. Scout Route 47, Cliff Cave, and Route 48 to round out a Cap Lv 29 squad, watch Colress run seaward Pokédex scans on Cianwood Beach (S3-04A), and defeat Leader Chuck for the Storm Badge, Heracronite, and restored HM02 Fly before collecting the SecretPotion from Cianwood Pharmacy.',
    objectives: [
      'Use restored HM03 Surf from Olivine to cross Routes 40 and 41 into Cianwood City.',
      'Scout Route 47, Cliff Cave, and Route 48 for Flying, Psychic, and Fairy answers before Cianwood Gym.',
      'Watch Colress run his seaward energy readout on Cianwood Beach (S3-04A).',
      'Defeat Leader Chuck (Cap Lv 29) in Cianwood Gym for the Storm Badge, Heracronite, and restored HM02 Fly, then grab the SecretPotion.',
    ],
    highlights: [
      'Beating Chuck awards Heracronite and restores HM02 Fly so you can fast-travel back to Olivine and Ecruteak.',
      'Chuck’s Cap Lv 29 Fighting roster pairs Meditite, Black Belt Pancham, and Sitrus Berry Machoke with Mega Heracross (Heracronite, Skill Link; Challenge Mode adds Black Sludge Croagunk).',
      'Stop by the Cianwood Pharmacy before flying back east so you have the SecretPotion ready for Olivine Lighthouse.',
    ],
    items: [
      stageItem({
        code: 'STAGE 3.1',
        location: 'Routes 40, 41, 47, Cliff Cave & Route 48',
        tag: 'WESTERN SEA CROSSING',
        title: 'Surf to Cianwood & Scout the Western Cliffs',
        body: 'Surf southwest from Olivine across Routes 40 and 41 into Cianwood City, then explore Route 47, Cliff Cave, and Route 48 for Flying, Psychic, and Fairy coverage tuned for Cap Lv 29.',
      }),
      zoneItem('zone-1061', 'Route 40'),
      zoneItem('zone-1080', 'Route 41'),
      zoneItem('zone-1079', 'Cianwood City'),
      zoneItem('zone-1246', 'Route 47'),
      zoneItem('zone-1247', 'Cliff Cave'),
      zoneItem('zone-1228', 'Route 48'),
      eventItem({
        id: 'v3-a3-ev-s3-04a',
        code: 'S3-04A',
        badge: 'CIANWOOD BEACH · COLRESS SCAN',
        title: 'Colress’s Seaward Scan',
        body: 'Colress stands along Cianwood Beach taking anomalous readings from across the strait, tracing the same Pokédex signal that fractured in Giant Chasm.',
      }),
      stageItem({
        code: 'STAGE 3.2',
        location: 'Cianwood City Gym',
        tag: 'GYM #2 · HM02 FLY',
        title: 'Defeat Chuck & Restore HM02 Fly',
        body: 'Shut off the waterfall mechanism inside Cianwood Gym and challenge Leader Chuck at Cap Lv 29. Claiming the Storm Badge lifts your cap to Lv 34, awards Heracronite, and restores HM02 Fly.',
        reward: 'Storm Badge, HM02 Fly Restored, Heracronite, SecretPotion (Cianwood Pharmacy)',
        machine: { key: 'hm02', area: 'Cianwood Gym · Storm Badge' },
      }),
      zoneItem('zone-1087', 'Cianwood City Gym'),
      bossItem({
        tid: 1059,
        anchorId: 'v3-a3-boss-chuck',
        displayName: 'Chuck',
        kicker: 'JOHTO GYM #02 · CIANWOOD CITY',
        location: 'Cianwood City Gym',
        trainerSlug: 'chuck',
        typeLabel: 'Fighting',
        gymAccent: '#ea580c',
        badgeName: 'Storm Badge',
        rewardText: 'Storm Badge · Restores HM02 Fly · Heracronite',
        quote:
          'You surfed the western strait just to fetch medicine for Olivine? Good! Show me that grit under the waterfall!',
        arenaBrief:
          'Climb the twin stairways and hit the red wheel valve at the top of Cianwood Gym to shut off the waterfall blocking Chuck’s training mat.',
        dossierLore:
          'Cianwood’s boisterous martial-arts master has been chomping at the bit to help Olivine across the rough strait while the lighthouse beacon sits dark. Where Jasmine’s vigil is quiet and worn thin, Chuck answers trouble with thunderous optimism and hard sparring. Seeing you cross Routes 40 and 41 with a brand-new squad fires him up: his Cap Lv 29 roster layers Pure Power Meditite, Black Belt Pancham, and Sitrus Berry Machoke ahead of Skill Link Mega Heracross, awarding Heracronite and restoring HM02 Fly for the trip back to Olivine.',
        storyDeck:
          'Chuck tests your western sea squad at Cap Lv 29 with Pure Power Meditite, Black Belt Pancham, Machoke, and Mega Heracross (Heracronite).',
        tip: 'Flying and Fairy moves punish Mega Heracross cleanly before Skill Link multi-hit attacks tear through your squad. Watch for Fake Out from Meditite (and Black Sludge Croagunk on Challenge Mode).',
      }),
    ],
  },
  {
    id: 'v3-a3-4',
    chNum: '04',
    code: 'III-04',
    shortLabel: 'J4',
    numberLabel: 'ACT III · CH. 04',
    regionKicker: 'WHIRL ISLANDS, OLIVINE LIGHTHOUSE & GYM',
    title: 'Olivine & Jasmine',
    capLabel: 'Cap Lv 34',
    accent: '#64748b',
    badgeSlug: 'mineral',
    artSlug: 'ampharos',
    artAlt: 'Official artwork of Ampharos',
    guidance:
      'Scout Whirl Islands on the way back east, deliver the SecretPotion at Glitter Lighthouse, defeat Jasmine for the Mineral Badge and Steelixite, and spot N heading east past Ecruteak toward Violet.',
    leadProse:
      'With HM03 Surf and HM02 Fly both restored and Cianwood Pharmacy’s SecretPotion in your Bag, explore Whirl Islands for Water and Ground coverage before flying back to Olivine City. Climb Glitter Lighthouse to heal Ampharos, defeat Jasmine’s Cap Lv 34 Steel-type squad for the Mineral Badge and Steelixite, and catch N in Olivine Plaza heading east past Ecruteak toward Violet City.',
    objectives: [
      'Explore Whirl Islands off Route 41 if you want extra Water, Ice, or Ground catches before returning to Olivine.',
      'Deliver Cianwood’s SecretPotion to Jasmine atop Olivine Glitter Lighthouse to relight the harbor beacon.',
      'Defeat Leader Jasmine (Cap Lv 34) inside Olivine Gym for the Mineral Badge and Steelixite.',
      'Catch N in Olivine City Plaza (S3-04B) heading east past Ecruteak toward Violet City.',
    ],
    highlights: [
      'Beating Jasmine awards Steelixite and lifts your level cap to Lv 39 for the eastern push into Violet City.',
      'Jasmine anchors Olivine Gym at Cap Lv 34 with Magnet Magneton, Tinkatuff, Eviolite Bronzor, and Mega Steelix (Steelixite; Challenge Mode adds Eviolite Honedge).',
      'Special Fire, Ground, and Water attacks melt through her high-Defense Steel core without bouncing off Mega Steelix.',
    ],
    items: [
      stageItem({
        code: 'STAGE 4.1',
        location: 'Whirl Islands & SecretPotion Return',
        tag: 'SEA CAVERN & RETURN',
        title: 'Scout Whirl Islands & Fly Back to Olivine',
        body: 'Dip into Whirl Islands off Route 41 for extra Water or Ground teammates, then Fly back to Olivine City with the SecretPotion from Cianwood Pharmacy.',
      }),
      zoneItem('zone-1250', 'Whirl Islands'),
      stageItem({
        code: 'STAGE 4.2',
        location: 'Glitter Lighthouse & Olivine Gym',
        tag: 'GYM #3 · MINERAL BADGE',
        title: 'Heal Ampharos & Challenge Jasmine',
        body: 'Climb Glitter Lighthouse to hand Jasmine the SecretPotion so the harbor beacon relights, then meet her inside Olivine Gym for Badge #3 and Steelixite.',
        reward: 'Mineral Badge, Steelixite (Cap Lv 39)',
      }),
      zoneItem('zone-1062', 'Olivine Lighthouse'),
      zoneItem('zone-1076', 'Olivine City Gym'),
      bossItem({
        tid: 1061,
        anchorId: 'v3-a3-boss-jasmine',
        displayName: 'Jasmine',
        kicker: 'JOHTO GYM #03 · OLIVINE CITY',
        location: 'Olivine City Gym',
        trainerSlug: 'jasmine',
        typeLabel: 'Steel',
        gymAccent: '#64748b',
        badgeName: 'Mineral Badge',
        rewardText: 'Mineral Badge · Steelixite',
        quote:
          'Amphy is shining again because you did not turn away. Now let me honor that kindness with my full strength.',
        arenaBrief:
          'Deliver the SecretPotion to Amphy atop Glitter Lighthouse first; once the beacon is lit, Jasmine returns to Olivine Gym’s straight steel hall with no trainer gauntlet.',
        dossierLore:
          'For weeks Jasmine refused to leave sick Amphy’s side at the top of the darkened Glitter Lighthouse, bearing the weight of an entire harbor alone. Her vigil mirrors the loss you carried out of Giant Chasm, and bringing the SecretPotion back from Cianwood restores both the lighthouse beam and Jasmine’s resolve. Back inside Olivine Gym, she fields Magneton, Tinkatuff, Eviolite Bronzor, and Mega Steelix (Steelixite) at Cap Lv 34, opening the mainland road east toward Violet City once defeated.',
        storyDeck:
          'Jasmine tests your special-attacking coverage at Cap Lv 34 with Magneton, Tinkatuff, Eviolite Bronzor, and Mega Steelix (Steelixite).',
        tip: 'Special Fire, Ground, and Water attacks melt Magneton, Bronzor, and Mega Steelix without bouncing off Steelix’s massive Defense. Watch for Tinkatuff’s Fairy coverage and Eviolite Honedge on Challenge Mode.',
      }),
      eventItem({
        id: 'v3-a3-ev-s3-04b',
        code: 'S3-04B',
        badge: 'OLIVINE CITY PLAZA',
        title: 'N Heading East Toward Violet',
        body: 'In Olivine Plaza, you catch sight of N heading east past Ecruteak toward Violet City on Hilbert’s trail.',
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
      'Beating Falkner awards Pidgeotite and restores HM04 Strength so you can push heavy boulders in Johto’s caves.',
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
        quote:
          'My father says only strength decides who keeps what they have. If your team cannot hold this floor, get out of my way.',
        storyDeck:
          'Still trapped under Giovanni’s cold creed of raw power, Silver corners you atop Sprout Tower 3F to prove a rebuilt Unova team cannot survive Johto. He leads with Technician Sneasel, Infiltrator Golbat, and Magic Guard Kadabra before unleashing Mega Feraligatr (Feraligite).',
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
        body: 'Ride Violet Gym’s skyway lift to face Falkner. Winning the Zephyr Badge lifts your cap to Lv 44, awards Pidgeotite, and restores HM04 Strength.',
        reward: 'Zephyr Badge, HM04 Strength Restored, Pidgeotite',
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
        rewardText: 'Zephyr Badge · Restores HM04 Strength · Pidgeotite',
        quote:
          'My father never lost a match on this skyway, so I drilled every wingbeat until it hurt. Maybe it is time I trusted my birds to fly.',
        arenaBrief:
          'Step onto Violet Gym’s entrance platform lift to ride up to the suspended skywalk above the rafters and cross past Falkner’s Bird Keepers.',
        dossierLore:
          'Inheriting Violet City Gym under his father’s shadow has driven Falkner to over-drill his birds while Team Rocket scouts begin testing Johto’s outer roads. Standing in direct contrast to Silver’s harsh clash atop Sprout Tower, battling your patient, trust-built squad reminds Falkner that leadership comes from letting partners breathe instead of gripping the reins too tightly. His Cap Lv 39 roster pairs Corvisquire, Eviolite Gligar, Charti Berry Talonflame, and Staraptor with No Guard Mega Pidgeot, awarding Pidgeotite and restoring HM04 Strength.',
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
      'Beating Bugsy awards Golisopite and restores HM01 Cut so you can clear the saplings blocking Ilex Forest into Goldenrod.',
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
        body: 'Ride the Spinarak webs across Azalea Gym to reach Bugsy. Winning the Hive Badge lifts your cap to Lv 49, awards Golisopite, and restores HM01 Cut for Ilex Forest.',
        reward: 'Hive Badge, HM01 Cut Restored, Golisopite',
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
        rewardText: 'Hive Badge · Restores HM01 Cut · Golisopite',
        quote:
          'Bug Pokémon adapt faster than anyone expects. After what happened at Slowpoke Well, Azalea needs that adaptability more than ever!',
        arenaBrief:
          'Ride the mechanical Spinarak gondolas across Azalea Gym’s web rails and flip the colored floor levers to steer your track toward Bugsy’s perch.',
        dossierLore:
          'Azalea Town’s young Bug-type researcher balances wide-eyed field curiosity with a fierce sense of duty whenever outsiders threaten his town. With Kurt injured and Neo Plasma trading contraband to Team Rocket outside Slowpoke Well, clearing the well lets Bugsy put his notebook back down and test your fast-rising Act III squad at full speed. His Cap Lv 44 team stacks Araquanid, Yanmega, Heracross, Mega Golisopod (Golisopite), and Scizor, restoring HM01 Cut so you can open Ilex Forest.',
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
      'Beating Whitney awards Lopunnite alongside the Plain Badge and lifts your cap to Lv 54 for eastern Johto.',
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
        body: 'Navigate Goldenrod Gym’s Clefairy floor to face Whitney at Cap Lv 49 and claim the Plain Badge and Lopunnite.',
        reward: 'Plain Badge, Lopunnite (Cap Lv 54)',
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
        rewardText: 'Plain Badge · Lopunnite',
        quote:
          'Team Rocket thinks they can march around Goldenrod and scare everybody indoors? Not in my city! Let’s show them some real energy!',
        arenaBrief:
          'Weave around Goldenrod Gym’s Clefairy-shaped tile gallery past Whitney’s Lass and Beauty trainers to reach the central arena.',
        dossierLore:
          'Loud, fiery, and flatly unwilling to let Team Rocket patrols dampen Goldenrod City’s spirit, Whitney brings an infectious jolt of defiance right before the eastern occupation intensifies. Behind her bright banter sits one of Johto’s most punishingly bulky Normal/Fairy cores: Farigiraf, Leftovers Clefable, Rocky Helmet Bewear, Scrappy Mega Lopunny (Lopunnite), and Leftovers Miltank at Cap Lv 49. Clearing her Gym opens your climb up Radio Tower 6F to meet Colress and N.',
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
      'Beating Pryce awards Abomasite and opens Route 44 and Ice Path toward Blackthorn City at Cap Lv 59.',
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
        body: 'Slide across Mahogany Gym’s ice sheets and defeat Pryce’s six-Pokémon squad at Cap Lv 54 to claim the Glacier Badge and Abomasite.',
        reward: 'Glacier Badge, Abomasite (Cap Lv 59)',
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
        rewardText: 'Glacier Badge · Abomasite',
        quote:
          'I have lived through harsher winters than Team Rocket. Show me the warmth that carried your Pokémon this far.',
        arenaBrief:
          'Push the snowballs and slide across Mahogany Gym’s three frozen chambers, using ice blocks as backstops to reach Pryce’s frost throne.',
        dossierLore:
          'Even with Team Rocket checkpoints choking Mahogany Town and their signal stirring Lake of Rage to the north, the Willow of Winter remains completely unshaken. Decades of hard seasons taught Pryce that no storm lasts forever and that steady bonds outlive any occupation. Recognizing the quiet endurance in the team you built from scratch across Johto, he tests you at Cap Lv 54 with a full six-Pokémon Snow roster led by Mega Abomasnow (Abomasite), Cetitan, Frosmoth, Froslass, Weavile, and Mamoswine.',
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
      'Beating Clair awards Gyaradosite and restores HM05 Waterfall and HM06 Dive before you step into Dragon’s Den.',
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
        rewardText: 'Clears Dragon’s Den Gate Blockade',
        quote:
          'Boss Giovanni wants the sanctuary sealed until the shrine operation is finished. Nobody crosses this bridge.',
        arenaBrief:
          'Clear the Blackthorn Rocket Patrol in the northern square first, then confront Proton directly outside the entrance to Dragon’s Den.',
        dossierLore:
          'Team Rocket’s most ruthless field executive has locked down Blackthorn’s upper terraces to keep you and N from reaching the Unova trainer sheltering inside Dragon’s Den. While Rocket’s main force prepares to converge on Ilex Forest Shrine, Proton holds the northern gate with a fast, high-pressure Poison/Dark core: Weezing, Mega Houndoom (Houndoominite), Overqwil, Life Orb Honchkrow, and Crobat at Cap Lv 59.',
        storyDeck:
          'Proton blocks Dragon’s Den with Weezing, Mega Houndoom (Houndoominite), Overqwil, Life Orb Honchkrow, and Crobat.',
        tip: 'Electric, Rock, and Ground moves break Proton’s Poison/Flying core; pack priority or a bulky Water or Rock check for Mega Houndoom.',
      }),
      stageItem({
        code: 'STAGE 9.2',
        location: 'Blackthorn City Gym',
        tag: 'GYM #8 · HM05 WATERFALL & HM06 DIVE',
        title: 'Defeat Clair & Restore Waterfall and Dive',
        body: 'Push the lava-pit boulders across Blackthorn Gym and defeat Clair’s six-Pokémon Dragon squad at Cap Lv 59. Winning the Rising Badge awards Gyaradosite, restores both HM05 Waterfall and HM06 Dive, and opens Dragon’s Den.',
        reward: 'Rising Badge, HM05 Waterfall & HM06 Dive Restored, Gyaradosite',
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
        rewardText: 'Rising Badge · Restores HM05 Waterfall & HM06 Dive · Gyaradosite',
        quote:
          'Team Rocket thinks they can force open Dragon’s Den, and you expect me to step aside? Prove you can stand beside Dragons first!',
        arenaBrief:
          'Ride and rotate the floating stone platforms across Blackthorn Gym’s lava chasm to bridge each gap toward Clair’s dais.',
        dossierLore:
          'Proud guardian of Blackthorn’s Dragon clan, Clair has turned her mountain city into an unyielding proving ground while Team Rocket troops press against Dragon’s Den. Watching you break Proton’s blockade and then defeat her Cap Lv 59 Dragon gauntlet (Mega Gyarados, Flygon, Assault Vest Archaludon, Noivern, Lum Berry Haxorus, and Scope Lens Kingdra) earns her genuine respect. She awards the Rising Badge and Gyaradosite, restores HM05 Waterfall and HM06 Dive, and opens the waters of Dragon’s Den for your reunion with Hilbert.',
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
        quote:
          'I followed you all the way from Sprout Tower to Lake of Rage to see if your way actually beats his. Do not hold back now.',
        storyDeck:
          'Standing at the threshold of Giovanni’s siege in Ilex Forest, Silver puts everything he learned watching you and N on the line. His Cap Lv 61 squad brings Focus Sash Weavile, Crobat, Alakazam, Air Balloon Magnezone, and Sheer Force Mega Feraligatr (Feraligite).',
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
        rewardText: 'Breaks the Ilex Siege · Unlocks Return #1 & Return #2',
        quote:
          'Time itself bends to whoever is strong enough to seize it. Step aside, or watch your precious bonds break here.',
        arenaBrief:
          'Fight straight through Rocket Sentries #1 and #2 and Silver #2 inside Ilex Forest’s clearing; heal between clashes before stepping up to the shrine.',
        dossierLore:
          'Drawn out of hiding by the temporal pulse radiating from Ilex Forest Shrine and Neo Plasma’s stolen tech, Giovanni has mobilized Team Rocket across eastern Johto to claim Celebi’s power for himself. Standing between you and the Return to Giant Chasm, he commands a ruthless Cap Lv 62 climax roster: Flame Orb Ursaluna, Moxie Honchkrow, Defiant Kingambit, Sheer Force Nidoking, Parental Bond Mega Kangaskhan (Kangaskhanite), and Assault Vest Rhyperior. Breaking his siege in front of Silver, N, and Hilbert frees the shrine and opens the final bridge back to Unova.',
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
  'v3-a3-2': ['ch-11', 'ch-12'],
  'v3-a3-3': ['ch-11', 'ch-12'],
  'v3-a3-4': ['ch-11', 'ch-13'],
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
  // Extract gym layout slots BEFORE scrubAct3Spread strips .area-beat-stack containers that wrap them.
  for (const gym of tpl.content.querySelectorAll<HTMLElement>('[id^="zone-"][data-gym-layout]')) {
    if (gym.id && !(gym.id in target)) {
      const clone = gym.cloneNode(true) as HTMLElement;
      scrubAct3Spread(clone);
      const next = gym.nextElementSibling;
      const leadHtml = next?.classList.contains('gym-lead-card') ? next.outerHTML : '';
      target[gym.id] = clone.outerHTML + leadHtml;
    }
  }
  for (const spread of tpl.content.querySelectorAll<HTMLElement>('article.route-spread[id^="zone-"]')) {
    if (spread.id && !(spread.id in target)) {
      scrubAct3Spread(spread);
      target[spread.id] = spread.outerHTML;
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
