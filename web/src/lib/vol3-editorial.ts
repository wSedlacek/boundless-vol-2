import gifts from '../../../data/vol3/bw1_gifts.json';
import type { EditorialArtSlug } from './editorial-art';

export interface Vol3WalkthroughStage {
  readonly machine?: { key: string; area: string };
  readonly code: string;
  readonly location: string;
  readonly tag: string;
  readonly title: string;
  readonly body: string;
  readonly reward?: string;
}

export interface Vol3EventBeat {
  readonly id: string;
  readonly badge: string;
  readonly title: string;
  readonly body: string;
  readonly reward?: string;
}

export interface Vol3LandmarkMap {
  readonly id: string;
  readonly name: string;
  readonly subtitle: string;
  readonly mapId: string;
  readonly notes: ReadonlyArray<string>;
}

export interface Vol3GiftOrTrade {
  readonly id: string;
  readonly kind: 'gift' | 'trade';
  readonly zone: number;
  readonly title: string;
  readonly location: string;
  readonly species: ReadonlyArray<string>;
  readonly giveSpecies?: string;
  readonly level: number;
  readonly detail: string;
}

function chapterGifts(id: keyof typeof gifts): Vol3GiftOrTrade[] {
  return gifts[id].map((gift) => ({
    ...gift,
    kind: 'giveSpecies' in gift ? 'trade' : 'gift',
  }));
}

export interface Vol3ChapterEditorial {
  readonly id: string;
  readonly volumeLabel: string;
  readonly artSlug: EditorialArtSlug;
  readonly artAlt: string;
  readonly stages: ReadonlyArray<Vol3WalkthroughStage>;
  readonly events: ReadonlyArray<Vol3EventBeat | { readonly giftId: string }>;
  readonly landmarks: ReadonlyArray<Vol3LandmarkMap>;
  readonly gifts?: ReadonlyArray<Vol3GiftOrTrade>;
}

export interface Vol3CounterPick {
  readonly species: string;
  readonly ability: string;
  readonly location: string;
  readonly moves: ReadonlyArray<string>;
  readonly role: string;
}

export interface Vol3PlaybookPlan {
  readonly title: string;
  readonly tag: string;
  readonly prep: string;
  readonly gameplan: string;
  readonly counters: ReadonlyArray<Vol3CounterPick>;
}

export interface Vol3BossEditorial {
  readonly id: string;
  readonly displayName: string;
  readonly kicker: string;
  readonly location: string;
  readonly badgeName: string;
  readonly typeLabel: string;
  readonly gymAccent: string;
  readonly trainerSlug: string;
  readonly variantSlugs?: ReadonlyArray<string>;
  readonly rewardText: string;
  readonly quote: string;
  readonly storyDeck: string;
  readonly arenaBrief: string;
  readonly dossierLore: string;
  readonly gymPuzzleNote: string;
  readonly plans: ReadonlyArray<Vol3PlaybookPlan>;
}

export const VOL3_CHAPTER_EDITORIAL: Readonly<Record<string, Vol3ChapterEditorial>> = {
  'v3-ch-1': {
    id: 'v3-ch-1',
    volumeLabel: 'UNOVA · ACT I',
    artSlug: 'snivy',
    artAlt: 'Official artwork of Snivy',
    stages: [
      {
        code: 'STAGE 1.1',
        location: 'Nuvema Town',
        tag: 'PROLOGUE',
        title: "Open Juniper's Gift Box and Clear the Bedroom Clashes",
        body: 'Check the green gift box on your bedroom table to pick Snivy, Tepig, or Oshawott. Bianca challenges you right away and trashes your room; Cheren heals your starter and tests your matchup right after. Head downstairs to pick up the Xtransceiver from Mom, visit Bianca and Cheren at their houses, and meet Professor Juniper in her lab for the Pokedex.',
        reward: 'Unova Starter, Pokedex, Town Map',
      },
      {
        code: 'STAGE 1.2',
        location: 'Route 1 & Accumula Town',
        tag: 'PLASMA DEBUT',
        title: 'Catching Tutorial, Route 1 Scouting & Accumula Plaza',
        body: 'Watch Juniper demonstrate catching on Route 1 to get 5 Poke Balls. Early grass already mixes Unova staples (Lillipup, Purrloin, Sewaddle) with Gen 8-9 newcomers like Rookidee, Pawmi, Fidough, and Maschiff, plus Eevee in the rustling spots. Enter Accumula Town, heal at Juniper’s Pokemon Center tour, and step into the plaza for Ghetsis’s liberation speech and your first clash with N (Lv 7 Purrloin).',
        reward: '5x Poke Ball, Potion (Route 1 Clerk)',
      },
      {
        code: 'STAGE 1.3',
        machine: { key: 'tm83', area: 'Striaton Gym' },
        location: 'Route 2, Dreamyard & Striaton City',
        tag: 'GYM #1',
        title: 'Claim Your Elemental Monkey and Challenge Striaton Gym',
        body: 'Pick up the Running Shoes from Mom on Route 2. Beat Bianca at the north end, heal in Striaton City, then challenge Cheren at the Trainers’ School. Head east to the Dreamyard and talk to the girl by the fence for a partner that counters your Gym Leader. Look for Munna, Abra, Espurr, or Flabébé in the grass before heading back to the Gym for the Trio Badge and TM83 Work Up.',
        reward: 'Elemental Monkey Gift, Trio Badge, TM83 Work Up',
      },
      {
        code: 'STAGE 1.4',
        machine: { key: 'hm01', area: 'Striaton City · Fennel’s Lab' },
        location: 'Dreamyard Ruins',
        tag: 'HM01 CUT',
        title: 'Fennel’s HM01 Cut and the Dream Mist Rescue',
        body: 'Outside Striaton Gym, Fennel invites you to her lab upstairs and hands over HM01 Cut. Teach Cut to a party member or HM carrier, slice the sapling blocking Dreamyard’s eastern ruins, and drive off the two Team Plasma Grunts harassing Munna. Musharna’s illusion scares Ghetsis away, earning you the C-Gear back at Fennel’s apartment.',
        reward: 'HM01 Cut, C-Gear, Pal Pad',
      },
    ],
    events: [
      {
        id: 'v3-ev-152-5',
        badge: 'Dreamyard · Ruins',
        title: 'Protect Munna with Bianca',
        body: 'Cut the tree and follow Bianca toward the cry. Defeat both grunts, then watch Musharna drive them off. Return to Fennel for the C-Gear and talk to Amanita about the PC.',
      },
      {
        id: 'v3-ev-6-14',
        badge: 'Striaton City · Fennel’s lab',
        title: 'Fennel needs a sample of Dream Mist',
        body: 'Leave the Gym and follow Fennel upstairs. She gives you Cut so you can reach the ruins. Teach it to a compatible partner and return east to the Dreamyard.',
      },
      {
        id: 'v3-ev-319-1',
        badge: 'Route 2 · South entrance',
        title: 'Mom catches up with you',
        body: 'Answer the Xtransceiver and wait for Mom on the path. Once she hands you the Running Shoes, hold B to run.',
      },
      {
        id: 'v3-ev-398-8',
        badge: 'Accumula Town · Pokémon Center',
        title: 'Juniper shows you around',
        body: 'Follow Juniper inside, heal at the counter, then check the PC and shop with her. Leave the building to hear the commotion outside.',
      },
      {
        id: 'v3-ev-317-5',
        badge: 'Route 1 · North end',
        title: 'Compare catches with Bianca',
        body: 'Catch something in the grass before meeting your friends if you want to enter Bianca’s contest. Juniper calls to tell you where to meet in Accumula.',
      },
      {
        id: 'v3-ev-389-14',
        badge: 'Nuvema Town · North exit',
        title: 'Take the first step together',
        body: 'Walk up to Bianca and Cheren at the edge of town. Cross onto Route 1 together and watch Juniper demonstrate how to catch a Pokémon.',
      },
      {
        id: 'v3-ev-396-1',
        badge: 'Nuvema Town · Laboratory',
        title: 'Juniper asks for help with her research',
        body: 'Talk to Professor Juniper to name your partner and accept the Pokédex. Outside, Mom gives each of you a Town Map. Follow the others north.',
      },
      {
        id: 'v3-ev-392-3',
        badge: 'Nuvema Town · Bianca’s house',
        title: 'Bianca stands up to her father',
        body: 'Visit the house southwest of yours. Bianca leaves for the lab after the argument. Meet her and Cheren at the lab entrance.',
      },
      {
        id: 'v3-ev-390-1',
        badge: 'Nuvema Town · Home',
        title: 'Mom sends you downstairs with a fresh team',
        body: 'After the bedroom battles, go downstairs with Cheren. Mom heals your team and gives you the Xtransceiver. Step outside and follow Bianca home.',
      },
      {
        id: 'v3-ev-accumula-n',
        badge: 'ACCUMULA TOWN PLAZA · FIRST CLASH',
        title: "Ghetsis's Speech and N's First Test",
        body: 'Ghetsis addresses the crowd about separating Pokemon from Trainers, then N steps forward claiming he can hear your starter’s voice. His Lv 7 Purrloin carries an Oran Berry and Scratch/Growl pressure; finish it with STAB attacks before heading north to Route 2.',
        reward: 'Unlocks Route 2 North Exit',
      },
      { giftId: 'v3-gf-dreamyard-monkey' },
    ],
    landmarks: [
      {
        id: 'v3-lm-nuvema',
        name: 'Nuvema Town',
        subtitle: 'Starting Town · Juniper Lab',
        mapId: '389',
        notes: [
          'Player House 2F: Pick Snivy, Tepig, or Oshawott from Juniper’s gift box and clear both bedroom rival clashes.',
          'Juniper Pokemon Lab: Receive the Pokédex and Town Map.',
        ],
      },
      {
        id: 'v3-lm-accumula',
        name: 'Accumula Town',
        subtitle: 'Plaza Speech · First N Clash',
        mapId: '397',
        notes: [
          'Pokemon Center: Professor Juniper explains healing and the Pokemart counter.',
          'Town Plaza: Watch Ghetsis’s liberation address and battle N (Lv 7 Purrloin).',
        ],
      },
      {
        id: 'v3-lm-striaton-gym',
        name: 'Striaton Gym',
        subtitle: 'Gym #1 · Trio Restaurant Arena',
        mapId: 'bw1_striaton_gym',
        notes: [
          'Step on the floor switches matching the winning type against each curtain emblem (Water > Fire > Grass > Water).',
          'Fennel’s Lab (west of Gym): Claim HM01 Cut immediately after winning the Trio Badge.',
        ],
      },
    ],
    gifts: chapterGifts('v3-ch-1'),
  },
  'v3-ch-2': {
    id: 'v3-ch-2',
    volumeLabel: 'UNOVA · ACT I',
    artSlug: 'stoutland',
    artAlt: 'Official artwork of Stoutland',
    stages: [
      {
        code: 'STAGE 2.1',
        location: 'Route 3 & Wellspring Cave',
        tag: 'PLASMA TAG',
        title: 'Day Care Corridor and the Wellspring Cave Rescue',
        body: 'Cheren ambushes you right outside Striaton’s west gate, then Bianca rushes in shouting that Team Plasma stole a little girl’s Pokemon. Follow Cheren into Wellspring Cave 1F for a pair of Plasma fights (including a tag battle). Inside the cave, Roggenrola, Woobat, and Drilbur in dust clouds give you early Rock and Ground answers; check the preschool on Route 3 for free healing.',
        reward: '3x Heal Ball, Route 3 Day Care Access',
      },
      {
        code: 'STAGE 2.2',
        location: 'Pinwheel Forest Outer',
        tag: 'RECRUIT DETOUR',
        title: 'Scout Pinwheel Outer for Lenora Counters',
        body: 'Do not walk straight into Nacrene Gym underprepared. Walk west from Nacrene City into Pinwheel Forest Outer first: the tall grass holds Timburr, Throh, Sawk, Riolu, Croagunk, Machop, Pancham, and Shroomish, while Route 3 also carries Tinkatink and Magnemite. Pick up the Cheri Berry / Chesto Berry from the Gym Guide or stock Awakening cures for Watchog’s Hypnosis.',
        reward: 'Rock Smash (TM94) from Pinwheel Outer Girl',
      },
      {
        code: 'STAGE 2.3',
        machine: { key: 'tm67', area: 'Nacrene Gym' },
        location: 'Nacrene Museum & Library Gym',
        tag: 'GYM #2',
        title: "Beat N at the Museum Plaza, Then Descend Into Lenora's Basement",
        body: 'N stops you at the Nacrene Museum steps with Pidove, Tympole, and Timburr (Lv 15-16). Heal up, tour Hawes’s museum exhibits, and step into the rear library. Follow the book clues in order until the hidden bookshelf slides open to reveal the basement staircase. Beat Lenora (Cap Lv 21) for the Basic Badge and TM67 Retaliate.',
        reward: 'Basic Badge, TM67 Retaliate',
      },
      {
        code: 'STAGE 2.4',
        location: 'Nacrene Museum',
        tag: 'STORY CLIMAX',
        title: 'The Dragon Skull Heist',
        body: 'Seconds after your win, Team Plasma storms the museum and steals the Dragon Skull. Burgh arrives from Castelia City and splits the search with Lenora, sending you into Pinwheel Forest Inner to track the grunts down.',
        reward: 'Unlocks Pinwheel Forest Inner Path',
      },
    ],
    events: [
      {
        id: 'v3-ev-17-16',
        badge: 'Nacrene Museum · Main hall',
        title: 'Hawes shows you the exhibits',
        body: 'Follow Hawes past the skeleton and the stone display. Enter the library at the back and start with the book on the shelf nearest the entrance.',
      },
      {
        id: 'v3-ev-16-10',
        badge: 'Nacrene City · Entrance',
        title: 'Cheren points out the museum',
        body: 'Follow Cheren to the Pokémon Center. He gives you Chesto Berries. Equip one before Lenora if you want to wake up immediately after Hypnosis.',
      },
      {
        id: 'v3-ev-321-8',
        badge: 'Route 3 · Fork',
        title: 'Bianca looks after a little girl',
        body: 'The grunts have run off with the girl’s Pokémon. Follow Cheren west at the fork and enter Wellspring Cave before taking the southern road.',
      },
      {
        id: 'v3-ev-wellspring-tag',
        badge: 'WELLSPRING CAVE 1F · DOUBLE BATTLE',
        title: 'Team Plasma Cave Ambush with Cheren',
        body: 'You and Cheren corner the Plasma grunts inside Wellspring Cave 1F. After winning, return to the little girl on Route 3 for 3 Heal Balls and pause to catch a dust-cloud Drilbur or Roggenrola for upcoming Normal and Electric Gyms.',
        reward: '3x Heal Ball',
      },
      {
        id: 'v3-ev-dragon-skull',
        badge: 'NACRENE MUSEUM · TEAM PLASMA HEIST',
        title: 'The Stolen Dragon Skull',
        body: 'Plasma Grunts snatch the ancient Dragon Skull right out of the Nacrene Museum display hall. Follow Burgh west through Pinwheel Forest Inner to recover the relic and open Skyarrow Bridge into Castelia City.',
        reward: 'Moon Stone (Lenora Reward After Recovery)',
      },
    ],
    landmarks: [
      {
        id: 'v3-lm-nacrene',
        name: 'Nacrene City',
        subtitle: 'Warehouse Arts District · Museum & Gym #2',
        mapId: '16',
        notes: [
          'Cafe Warehouse: Free Soda Pop on Wednesdays; talk to the girl for a Charcoal/Mystic Water/Miracle Seed.',
          'Museum Steps: N challenges you (Lv 15-16) before you enter the library Gym.',
        ],
      },
      {
        id: 'v3-lm-nacrene-gym',
        name: 'Nacrene Library Gym',
        subtitle: 'Gym #2 · Bookshelf Puzzle & Basement Arena',
        mapId: 'bw1_nacrene_gym',
        notes: [
          'Read the desk book and follow each shelf clue in sequence to reveal the hidden basement stairs to Lenora.',
          'Fossil Restoration Desk (front hall): Revive Cover or Plume Fossils once obtained in Relic Castle.',
        ],
      },
    ],
    gifts: chapterGifts('v3-ch-2'),
  },
  'v3-ch-3': {
    id: 'v3-ch-3',
    volumeLabel: 'UNOVA · ACT I',
    artSlug: 'leavanny',
    artAlt: 'Official artwork of Leavanny',
    stages: [
      {
        code: 'STAGE 3.1',
        location: 'Pinwheel Forest Inner',
        tag: 'DRAGON SKULL',
        title: 'Track Down Team Plasma Through the Woods',
        body: 'Wind through Pinwheel Forest Inner’s boardwalks and hollow logs while catching Bulbasaur, Venipede, Cottonee, Petilil, or Phantump along the way. A Nurse near the middle clearing heals your team after you beat her. Corner the final Plasma Grunt at the northern road to reclaim the Dragon Skull; Gorm appears and retreats before Lenora hands you a Moon Stone.',
        reward: 'Moon Stone, TM86 Grass Knot, Skyarrow Bridge Access',
      },
      {
        code: 'STAGE 3.2',
        location: 'Skyarrow Bridge & Castelia City',
        tag: 'METROPOLIS',
        title: 'Rescue Bianca’s Munna and Grab Castelia’s Key Gear',
        body: 'Cross Skyarrow Bridge into Castelia City. Before challenging Burgh, sweep the piers and side streets: pick up the Exp. Share in Battle Company 55F, claim a Kanto/Unova elemental stone from the Scientist on Prime Pier, grab TM45 Attract and Eviolite inside the Studio/Route 4 gate building, and visit Castelia Street with Burgh and Iris to rescue Bianca’s Munna from Ghetsis and the Plasma Grunts.',
        reward: 'Exp. Share, Eviolite, Leaf/Water/Fire Stone',
      },
      {
        code: 'STAGE 3.3',
        machine: { key: 'tm76', area: 'Castelia Gym' },
        location: 'Castelia Gym',
        tag: 'GYM #3 · MEGA',
        title: "Break Through Burgh's Honey Walls & Mega Scolipede",
        body: 'Push through the honey-screen partitions and toggle switches to reach Burgh’s studio. Burgh’s Cap Lv 25 team introduces your first opposing Mega Evolution: Lv 26 Mega Scolipede carrying Speed Boost and Venoshock/Steamroller pressure. Bring Flying, Fire, or Rock checks to claim the Insect Badge, TM76 Struggle Bug, and Scolipite.',
        reward: 'Insect Badge, TM76 Struggle Bug, Scolipite',
      },
      {
        code: 'STAGE 3.4',
        machine: { key: 'tm28', area: 'Route 4' },
        location: 'Liberty Pier & Route 4',
        tag: 'LIBERTY PASS',
        title: 'Sail to Liberty Garden for Victini, Then Clear Route 4 Rivals',
        body: 'With Badge 3 in hand, walk down to Castelia’s western Liberty Pier to automatically receive the Liberty Pass and ferry out to Liberty Garden for Lv 25 Victini. Afterward, head north through Castelia Gate onto Route 4 where both Bianca (Lv 20) and Cheren (Lv 22) challenge you back-to-back along the desert road.',
        reward: 'Liberty Pass, Victini (Lv 25 Static), TM28 Dig',
      },
    ],
    events: [
      {
        id: 'v3-ev-56-1',
        badge: 'Castelia City · Plasma hideout',
        title: 'Ghetsis returns Munna',
        body: 'Enter the building after the street fight. Wait for Bianca and Iris to catch up. Check the floor after Team Plasma leaves and return across the street to challenge Burgh.',
      },
      {
        id: 'v3-ev-28-19',
        badge: 'Castelia City · Prime Pier',
        title: 'Iris stays with Bianca',
        body: 'Bianca’s Munna has been stolen. Follow Burgh west along the waterfront, then turn north into Gym Street. Check the building facing the Gym.',
      },
      {
        id: 'v3-ev-31-4',
        badge: 'Castelia City · Gym entrance',
        title: 'Cheren and Burgh meet you outside',
        body: 'Check the Gym door first. After Cheren leaves, Burgh asks you to meet him at Prime Pier. Walk south to the waterfront and find Bianca and Iris.',
      },
      {
        id: 'v3-ev-155-21',
        badge: 'Pinwheel Forest · Clearing',
        title: 'Lenora recovers the Dragon Skull',
        body: 'Defeat the last grunt and stay for the confrontation with Gorm. Lenora takes the skull and gives you a Moon Stone. Take the eastern shortcut back to the road.',
      },
      {
        id: 'v3-ev-155-12',
        badge: 'Pinwheel Forest · Fork',
        title: 'Burgh takes the straight road',
        body: 'Take the winding western trail while Burgh covers the paved road. Follow the grunts through the hollow logs. The last one has the Dragon Skull.',
      },
      {
        id: 'v3-ev-castelia-plasma',
        badge: 'CASTELIA STREET · PLASMA STANDOFF',
        title: "Rescuing Bianca's Munna from Ghetsis",
        body: 'Team Plasma steals Bianca’s Munna at Prime Pier. Follow Burgh and Iris to the Plasma safehouse across from the Gym; once you defeat the guard grunt, Ghetsis returns Munna to avoid an escalation and Burgh reopens Castelia Gym.',
        reward: 'Yache Berry (Iris), Opens Castelia Gym',
      },
      {
        id: 'v3-ev-liberty-pass',
        badge: 'CASTELIA LIBERTY PIER · BADGE 3 UNLOCK',
        title: 'Liberty Pass & Liberty Garden Victini',
        body: 'Step onto Liberty Pier right after beating Burgh to receive the Liberty Pass and sail to Liberty Garden. Clear the Plasma grunts inside the lighthouse basement to battle and catch Lv 25 Victini.',
        reward: 'Liberty Pass, Static Victini (Lv 25)',
      },
    ],
    landmarks: [
      {
        id: 'v3-lm-skyarrow',
        name: 'Skyarrow Bridge Gate',
        subtitle: 'Pinwheel Exit · Approach to Castelia',
        mapId: '252',
        notes: ['Grab a Quick Claw / Eviolite check on the Castelia side once you clear the Dragon Skull recovery.'],
      },
      {
        id: 'v3-lm-castelia-park',
        name: 'Castelia City Plaza',
        subtitle: 'Unova Metropolis · Battle Company & Piers',
        mapId: 'bw1_zone_30',
        notes: [
          'Battle Company 55F: Beat the janitor and director for the Exp. Share.',
          'Prime Pier Scientist: Free Leaf Stone, Fire Stone, or Water Stone.',
        ],
      },
      {
        id: 'v3-lm-castelia-gym',
        name: 'Castelia Gym',
        subtitle: 'Gym #3 · Honey-Wall Studio (Mega Scolipede)',
        mapId: 'bw1_castelia_gym',
        notes: ['Push directly through honey walls and step on every blue button to open Burgh’s studio.'],
      },
      {
        id: 'v3-lm-liberty-garden',
        name: 'Liberty Garden',
        subtitle: 'Castelia Liberty Pier Ferry · Victini Shrine',
        mapId: 'bw1_liberty_garden',
        notes: [
          'Unlocks automatically at Castelia Liberty Pier right after Badge 3 (Burgh).',
          'Clear the Plasma grunts inside the lighthouse to encounter Lv 25 Victini. You can catch it only once.',
        ],
      },
    ],
  },
  'v3-ch-4': {
    id: 'v3-ch-4',
    volumeLabel: 'UNOVA · ACT I',
    artSlug: 'zebstrika',
    artAlt: 'Official artwork of Zebstrika',
    stages: [
      {
        code: 'STAGE 4.1',
        location: 'Desert Resort & Relic Castle',
        tag: 'MEGA ORIGIN',
        title: 'Uncover the Ancient Key Stone and Claim Your Fossil',
        body: 'After you beat Burgh, meet Lenora and Professor Juniper near Relic Castle. Their dig turns up the Ancient Key Stone and Scolipite. Ask the Backpacker inside for the Cover Fossil (Tirtouga) or Plume Fossil (Archen). Look for Sandile, Darumaka, Charmander, Gligar and Hippopotas in the desert.',
        reward: 'Ancient Key Stone, Scolipite, Cover or Plume Fossil',
      },
      {
        code: 'STAGE 4.2',
        machine: { key: 'hm04', area: 'Nimbasa City · Northwest House' },
        location: 'Nimbasa City & Amusement Park',
        tag: 'FERRIS WHEEL',
        title: 'Save the Day Care Man, Grab the Bicycle, and Ride with N',
        body: 'Walk north into Nimbasa City and knock out the two Plasma Grunts bullying the Day Care Man to receive the Bicycle. Visit the Musical Theater, pick up HM04 Strength in the northwest house, and walk east into the Amusement Park where N reveals himself as Team Plasma’s King and challenges you (Lv 24-25 Sandile, Darumaka, Scraggy, Sigilyph) before you enter the Gym.',
        reward: 'Bicycle, HM04 Strength, Vs. Recorder',
      },
      {
        code: 'STAGE 4.3',
        machine: { key: 'tm72', area: 'Nimbasa Gym' },
        location: 'Nimbasa Roller Coaster Gym',
        tag: 'GYM #4 · MEGA',
        title: "Stop Elesa's Volt Switch Pivot Chain & Mega Manectric",
        body: 'Ride the roller-coaster tracks and flip floor switches to reach Elesa. Her Cap Lv 30 roster chains Volt Switch from Emolga and Rotom into Shuca Berry Zebstrika and Lv 31 Mega Manectric (Intimidate). Ground-types shut down Volt Switch momentum immediately, earning the Bolt Badge, TM72 Volt Switch, and Manectite.',
        reward: 'Bolt Badge, TM72 Volt Switch, Manectite',
      },
      {
        code: 'STAGE 4.4',
        location: 'Route 16 & Lostlorn Forest',
        tag: 'SHRINE DETOUR',
        title: 'Detour East for Tapu Lele Shrine and Lostlorn Recruits',
        body: 'With four badges, walk east onto Route 16 and enter Lostlorn Forest. Not only does the grove hold Zorua, Impidimp, Roselia, Hattrem, and Poltchageist, but the clearing now hosts the Lv 35 Tapu Lele shrine. Grab TM95 Snarl from the backpacker before heading west to Route 5.',
        reward: 'Tapu Lele Shrine (Lv 35), Rare Candy, Leaf Stone',
      },
    ],
    events: [
      {
        id: 'v3-ev-62-20',
        badge: 'Nimbasa City · Theater steps',
        title: 'Elesa speaks up for Bianca',
        body: 'Outside the theater, Bianca’s father wants her to come home. Stay until Elesa has spoken to them both, then head east to the amusement park.',
      },
      {
        id: 'v3-ev-77-11',
        badge: 'Nimbasa City · Musical Theater',
        title: 'Bianca wants to try the Musical',
        body: 'Follow Bianca inside the theater north of the stadiums. Take the Prop Case from the owner and try dressing up a partner. Meet Bianca outside afterward.',
      },
      {
        id: 'v3-ev-62-1',
        badge: 'Nimbasa City · Southern gate',
        title: 'Help the Day Care man',
        body: 'Drive the grunts away from the Day Care man to receive a Bicycle. He heads back to Route 3, where you can now leave two Pokémon together.',
      },
      {
        id: 'v3-ev-ancient-keystone',
        badge: 'DESERT RESORT · VOL. 3 MEGA ORIGIN',
        title: 'The Ancient Key Stone of Relic Castle',
        body: 'Lenora and Professor Juniper have uncovered the Ancient Key Stone and Scolipite near Relic Castle. Visit them after beating Burgh. Your Mega Stones stay in the vault until you defeat Iris.',
        reward: 'Key Stone + Scolipite',
      },
      {
        id: 'v3-ev-ferris-wheel',
        badge: 'NIMBASA AMUSEMENT PARK · KING REVEAL',
        title: "N's Confession on the Ferris Wheel",
        body: 'N boards the Nimbasa Ferris Wheel with you to stall his own grunts, admits he is the King of Team Plasma, and tests your team with four Desert Resort Pokemon led by Lv 25 Sigilyph before stepping aside.',
        reward: 'Unlocks Nimbasa Gym & Route 5 Story Beat',
      },
    ],
    landmarks: [
      {
        id: 'v3-lm-nimbasa',
        name: 'Nimbasa City',
        subtitle: 'Entertainment Hub · Musical, Stadiums & Gear Station',
        mapId: '62',
        notes: [
          'Rescue the Day Care Man at the southern plaza to receive the Bicycle immediately.',
          'Northwest House: Pick up HM04 Strength before heading to Driftveil or Relic Castle.',
        ],
      },
      {
        id: 'v3-lm-nimbasa-park',
        name: 'Nimbasa Amusement Park',
        subtitle: 'Ferris Wheel Reveal · King N Clash',
        mapId: 'bw1_nimbasa_park',
        notes: ['Ride the Ferris Wheel with N and clear his Lv 24-25 Desert Resort squad before challenging Elesa.'],
      },
      {
        id: 'v3-lm-nimbasa-gym',
        name: 'Nimbasa Roller Coaster Gym',
        subtitle: 'Gym #4 · Roller Coaster (Mega Manectric)',
        mapId: 'bw1_nimbasa_gym',
        notes: [
          'Board coaster cars and flip colored platform switches to reroute tracks into Elesa’s spotlight stage.',
        ],
      },
    ],
    gifts: chapterGifts('v3-ch-4'),
  },
  'v3-ch-5': {
    id: 'v3-ch-5',
    volumeLabel: 'UNOVA · ACT I',
    artSlug: 'excadrill',
    artAlt: 'Official artwork of Excadrill',
    stages: [
      {
        code: 'STAGE 5.1',
        location: 'Route 5 & Driftveil Drawbridge',
        tag: 'BRIDGE CROSSING',
        title: 'Beat Cheren on Route 5 and Cross Into Driftveil Harbor',
        body: 'Cheren intercepts you on Route 5 with his Lv 26-28 squad, followed by a brief clash with Elesa and Alder’s kids before Elesa asks Clay to lower Driftveil Drawbridge. Collect Feather drops (EV wings) from shadows across the bridge, then enter Driftveil City to watch Clay confront Team Plasma over the missing grunts.',
        reward: 'EV Feathers, Driftveil Market Access (Moomoo Milk & Herbal Meds)',
      },
      {
        code: 'STAGE 5.2',
        location: 'Cold Storage',
        tag: 'DOCKYARD',
        title: 'Raid Cold Storage and Flush Out Zinzolin’s Plasma Squad',
        body: 'Walk south to the Cold Storage dockyard. The outer grass carries Vanillite, Sneasel, Swinub, Squirtle, Cetoddle, and Snorunt (prime Ice and Water recruits for Clay and Drayden!). Slide across the freezer ice floor inside the warehouse to find Zinzolin and the shivering Plasma Grunts; Clay arrests them and invites you back to his Gym.',
        reward: 'TM55 Scald (from Cold Storage Worker), Unlocks Driftveil Gym',
      },
      {
        code: 'STAGE 5.3',
        location: 'Driftveil Lift Gym',
        tag: 'GYM #5 · MEGA',
        title: "Survive Clay's Hazards, Excadrill, and Mega Camerupt",
        body: 'Descend Driftveil’s industrial elevators to face Clay’s Cap Lv 35 Ground juggernaut. Focus Sash Krokorok sets pressure, Claydol sets screens with Light Clay, Soft Sand Excadrill hits brutal speeds, and Lv 36 Mega Camerupt nukes slow checks with Sheer Force Earth Power and Flamethrower. Water, Grass, and Ice breakers earn the Quake Badge and Cameruptite.',
        reward: 'Quake Badge, Cameruptite',
      },
      {
        code: 'STAGE 5.4',
        machine: { key: 'hm02', area: 'Route 6 · Bianca' },
        location: 'Cold Storage Freezer & Route 6',
        tag: 'SHRINE + HM02',
        title: 'Claim Articuno in Cold Storage, Beat Bianca, and Earn HM02 Fly',
        body: 'Right after Badge 5, walk back inside Cold Storage’s freezer to encounter Lv 40 Articuno. Then exit west to Route 6 where Bianca challenges you (Lv 28-30) and hands over HM02 Fly! Check the Deerling Research Lab on Route 6 for free healing and a Shiny Stone before continuing to Chargestone Cave.',
        reward: 'Articuno Shrine (Lv 40), HM02 Fly',
      },
    ],
    events: [
      {
        id: 'v3-ev-96-9',
        badge: 'Driftveil City · Gym doors',
        title: 'Ghetsis bargains with Clay',
        body: 'Meet Cheren outside the Gym to see what becomes of the captured grunts. Once Clay steps inside, follow him down to the lifts.',
      },
      {
        id: 'v3-ev-96-8',
        badge: 'Driftveil City · Drawbridge',
        title: 'Clay puts you to work',
        body: 'Meet Clay on the far side of the bridge. Team Plasma slipped through while the bridge was down. Head south past the market to search the warehouses with Cheren.',
      },
      {
        id: 'v3-ev-329-5',
        badge: 'Route 5 · Festival',
        title: 'Alder asks Cheren a question',
        body: 'Follow Cheren over to Alder. Pair up with Cheren against the two children, then follow Elesa west to the raised bridge.',
      },
      {
        id: 'v3-ev-cold-storage',
        badge: 'COLD STORAGE · FREEZER',
        title: 'Zinzolin’s Freezer Hideout & Post-Badge Articuno',
        body: 'Clay wants Zinzolin in custody before he’ll take your challenge. Search the freezer, then ask the worker outside for TM55 Scald. Come back with five badges to find Lv 40 Articuno.',
        reward: 'TM55 Scald, Articuno Static (Lv 40, Badge 5+)',
      },
      {
        id: 'v3-ev-route6-bianca',
        badge: 'ROUTE 6 GATE · HM02 FLY',
        title: 'Bianca’s Driftveil Farewell & HM02 Fly',
        body: 'Bianca meets you at the Route 6 gate with Herdier, Musharna, Mienshao, and her Lv 30 starter. Winning earns HM02 Fly, opening fast travel back to Castelia, Nimbasa, and Cold Storage.',
        reward: 'HM02 Fly',
      },
    ],
    landmarks: [
      {
        id: 'v3-lm-driftveil-bridge',
        name: 'Driftveil Drawbridge',
        subtitle: 'Charizard Bridge · EV Feather Drops',
        mapId: '253',
        notes: ['Step on moving shadows across the span for EV Feathers and wild Ducklett encounters.'],
      },
      {
        id: 'v3-lm-cold-freezer',
        name: 'Cold Storage Freezer',
        subtitle: 'Zinzolin’s Hideout & Articuno Shrine',
        mapId: 'bw1_cold_storage_freezer',
        notes: [
          'Slide across the warehouse ice to flush out Zinzolin and unlock Driftveil Gym.',
          'Return with 5 Badges to battle Lv 40 Articuno inside the frozen chamber.',
        ],
      },
      {
        id: 'v3-lm-driftveil-gym',
        name: 'Driftveil Gym',
        subtitle: 'Gym #5 · Underground Mine Lifts (Mega Camerupt)',
        mapId: 'bw1_driftveil_gym',
        notes: ['Ride five elevator shafts to the bottom mine chamber to face Clay.'],
      },
    ],
    gifts: chapterGifts('v3-ch-5'),
  },
  'v3-ch-6': {
    id: 'v3-ch-6',
    volumeLabel: 'UNOVA · ACT I',
    artSlug: 'swanna',
    artAlt: 'Official artwork of Swanna',
    stages: [
      {
        code: 'STAGE 6.1',
        machine: { key: 'tm78', area: 'Chargestone Cave Entrance' },
        location: 'Chargestone Cave (1F / B1F / B2F)',
        tag: 'N CLASH #4',
        title: 'Push Magnetic Boulders & Defeat N in B2F',
        body: 'Meet Clay at Chargestone Cave’s entrance. He clears the web and gives you TM78 Bulldoze. Push floating magnetic rocks into larger stones to open bridges across 1F, B1F, and B2F; a Doctor on B1F heals your team on repeat visits. Grab Beldum, Drilbur, Joltik, Ferroseed, Magnemite, or Tinkatuff along the way, clear the Shadow Triad’s Plasma ambush, and defeat N (Lv 30-31 Boldore, Joltik, Ferroseed, Klang) right before the Mistralton exit.',
        reward: 'TM78 Bulldoze, Lucky Egg (Juniper at Cave Entrance), Magnet, Thunderstone',
      },
      {
        code: 'STAGE 6.2',
        location: 'Mistralton City, Route 7 & Celestial Tower',
        tag: 'STORY DETOUR',
        title: 'Meet Skyla and Ring the Bell Atop Celestial Tower',
        body: 'Arrive in Mistralton City, visit the Move Deleter and Move Reminder, then check the airstrip for TM58. Skyla asks you to help an injured Pokemon atop Celestial Tower on Route 7 first. Climb the tower’s five floors (picking up TM61 Will-O-Wisp, Spell Tag, and TM65 Shadow Claw, plus Litwick, Dreepy, and Mimikyu) and ring the rooftop bell so Skyla returns to her Gym.',
        reward: 'TM61 Will-O-Wisp, TM65 Shadow Claw, Lucky Egg Spot',
      },
      {
        code: 'STAGE 6.3',
        machine: { key: 'tm62', area: 'Mistralton Gym' },
        location: 'Mistralton Cannon Gym',
        tag: 'GYM #6 · MEGA',
        title: "Weather Skyla's Speed Tiers & Mega Aerodactyl",
        body: 'Launch through Mistralton Gym’s human cannons to reach Skyla’s runway. Her Cap Lv 40 team plays blistering Flying offense: Focus Sash Swoobat, Wacan Berry Swanna, Flying Gem Archeops, Rocky Helmet Skarmory, and Lv 41 Mega Aerodactyl (Tough Claws). Electric, Rock, and Ice attackers with sturdy physical bulk win you the Jet Badge, TM62 Acrobatics, and Aerodactylite.',
        reward: 'Jet Badge, TM62 Acrobatics, Aerodactylite',
      },
      {
        code: 'STAGE 6.4',
        location: 'Chargestone B2F & Celestial Tower 1F',
        tag: 'DUAL SHRINES',
        title: 'Badge 6 Shrines: Zapdos & Spectrier',
        body: 'Before climbing Twist Mountain, Fly back to two newly unlocked Badge 6 Shrines: Lv 44 Zapdos crackles in Chargestone Cave B2F, and Lv 45 Spectrier materializes inside Celestial Tower 1F.',
        reward: 'Zapdos (Lv 44) & Spectrier (Lv 45) Shrines',
      },
    ],
    events: [
      {
        id: 'v3-ev-107-13',
        badge: 'Mistralton City · Outside the Gym',
        title: 'N listens to your partner',
        body: 'After winning the Jet Badge, step outside. N wants to hear from the first Pokémon in your party. Continue northeast along Route 7 to Twist Mountain.',
      },
      {
        id: 'v3-ev-107-8',
        badge: 'Mistralton City · Runway',
        title: 'Skyla spots trouble at the tower',
        body: 'Meet Skyla and Cedric Juniper near the runway. Cedric upgrades the Pokédex. Skyla heads to Celestial Tower to help an injured Pokémon, so follow Route 7 north.',
      },
      {
        id: 'v3-ev-195-1',
        badge: 'Chargestone Cave · Floating stones',
        title: 'Juniper shares her findings',
        body: 'Talk to the professor for a Lucky Egg. Give it to the partner you want to train, then push the small floating stones toward the larger charged rocks.',
      },
      {
        id: 'v3-ev-195-7',
        badge: 'Chargestone Cave · Entrance',
        title: 'The Shadow Triad leads you to N',
        body: 'Step onto the cave path and let the Shadow Triad take you to N. After he leaves, approach Bianca and Juniper near the floating stones.',
      },
      {
        id: 'v3-ev-chargestone-n',
        badge: 'CHARGESTONE CAVE B2F · IDEOLOGY TEST',
        title: "N's Magnetic Cavern Challenge",
        body: 'After Professor Juniper gives you the Lucky Egg at the cave mouth, N intercepts you near the B2F exit with four local Electric/Steel/Rock Pokemon. Beware Focus Sash Joltik and Rocky Helmet Ferroseed; Ground and Fire moves dismantle his squad quickly.',
        reward: 'Lucky Egg (Juniper), Unlocks Mistralton City',
      },
      {
        id: 'v3-ev-celestial-bell',
        badge: 'CELESTIAL TOWER ROOF · SKYLA EVENT',
        title: 'Ringing the Tower Bell for Skyla',
        body: 'Climb past Ghost trainers and wild Litwick/Mimikyu to meet Skyla on the roof. Ringing the bell completes her side quest, opens Mistralton Gym, and foreshadows the Lv 70 Jirachi Shrine that answers the same bell after you defeat Ghetsis.',
        reward: 'Opens Mistralton Gym',
      },
    ],
    landmarks: [
      {
        id: 'v3-lm-mistralton',
        name: 'Mistralton City',
        subtitle: 'Runway Hub · Move Reminder & Airstrip Pickups',
        mapId: '107',
        notes: [
          'Move Deleter & Move Reminder House (northeast of Pokemon Center): Relearn egg/level moves for Heart Scales.',
          'Runway Greenhouse & Hangar: Check the flowerbeds for TM40 Aerial Ace and TM58 Sky Drop.',
        ],
      },
      {
        id: 'v3-lm-mistralton-gym',
        name: 'Mistralton Cannon Gym',
        subtitle: 'Gym #6 · Runway Cannons (Mega Aerodactyl)',
        mapId: 'bw1_mistralton_gym',
        notes: ['Enter directional cannons from the side to angle your flight toward Skyla’s cockpit platform.'],
      },
    ],
    gifts: chapterGifts('v3-ch-6'),
  },
  'v3-ch-7': {
    id: 'v3-ch-7',
    volumeLabel: 'UNOVA · ACT I',
    artSlug: 'chandelure',
    artAlt: 'Official artwork of Chandelure',
    stages: [
      {
        code: 'STAGE 7.1',
        machine: { key: 'hm03', area: 'Twist Mountain · Alder' },
        location: 'Twist Mountain',
        tag: 'RIVAL & MINES',
        title: 'Beat Cheren at the Gate and Navigate Twist Mountain',
        body: 'Cheren challenges you at Twist Mountain’s southern archway with his fully evolved Lv 38 starter and Lv 37 Haxorus. Alder gives you HM03 Surf after the battle. For Cobalion, Fly back to Driftveil City, take Route 6 and Surf east along the river to Mistralton Cave. Return to the gate when you’re ready to cross the mountain. Work through Twist Mountain’s stacked shafts and mine bridges (scouting Larvitar, Metang, Mudkip, Excadrill, Piloswine, and Frigibax) and talk to the daily Fossil Worker near the lower cavern exit.',
        reward: 'HM03 Surf (Alder), Daily Fossil Gift, TM91 Flash Cannon',
      },
      {
        code: 'STAGE 7.2',
        machine: { key: 'tm79', area: 'Icirrus Gym' },
        location: 'Icirrus City & Ice-Slide Gym',
        tag: 'GYM #7 · MEGA',
        title: "Shatter Brycen's Hail & Mega Froslass",
        body: 'Explore Icirrus City’s wetlands and speak to Cedric Juniper outside the Pokemon Center before entering Brycen’s skating-rink Gym. Slide between curved bumpers to reach his stage. Brycen’s Cap Lv 44 team stacks Icy Rock Vanilluxe Hail, Light Clay Cryogonal Aurora Veil/Screens, Focus Sash Weavile, Sitrus Berry Beartic, and Lv 45 Mega Froslass. Fire, Fighting, Steel, and Rock leads win the Freeze Badge, TM79 Frost Breath, and Froslassite.',
        reward: 'Freeze Badge, TM79 Frost Breath, Froslassite',
      },
      {
        code: 'STAGE 7.3',
        location: 'Dragonspiral Tower & Relic Castle',
        tag: 'LEGEND AWAKENS',
        title: 'Climb Dragonspiral Tower, Then Descend Into Relic Castle',
        body: 'Immediately after earning the Freeze Badge, climb Dragonspiral Tower north of Icirrus (catching Axew, Dratini, Deino, Gabite, or Golett outside). Reach the 7F summit to witness N awaken Zekrom and vow to await you at the League. Fly back to Desert Resort and descend Relic Castle’s quicksand floors with Cheren and Alder to claim the Light Stone at Nacrene Museum.',
        reward: 'Light Stone / Dark Stone, Moor of Icirrus Keldeo Shrine (Lv 46)',
      },
      {
        code: 'STAGE 7.4',
        location: 'Route 8, Moor of Icirrus & Tubeline Bridge',
        tag: 'ROAD TO OPELUCID',
        title: 'Claim Keldeo Shrine, Beat Bianca on Route 8, and Cross Tubeline',
        body: 'With 7 Badges, detour north into Moor of Icirrus for the Lv 46 Keldeo Shrine and rare Goomy/Clodsire catches. Walk east onto Route 8 where Bianca awaits with a 5-Pokemon Lv 39-41 team, then confront Ghetsis on Tubeline Bridge to open Route 9 and Opelucid City.',
        reward: 'Keldeo Shrine (Lv 46), TM36 Sludge Bomb, TM42 Facade',
      },
    ],
    events: [
      {
        id: 'v3-ev-254-12',
        badge: 'Tubeline Bridge · Eastern end',
        title: 'The Shadow Triad escorts you to Ghetsis',
        body: 'Walk toward the far end of the bridge. Listen to Ghetsis, then pass through the gate onto Route 9.',
      },
      {
        id: 'v3-ev-16-7',
        badge: 'Nacrene City · Museum steps',
        title: 'Lenora brings out the Light Stone',
        body: 'Answer Juniper’s call and return to the museum. Speak to Lenora and Alder outside to take custody of the stone. Return to Icirrus and head east.',
      },
      {
        id: 'v3-ev-158-3',
        badge: 'Desert Resort · Return visit',
        title: 'Cheren waits by Relic Castle',
        body: 'Travel back to the Desert Resort and meet Cheren outside the ruins. Follow Alder down through the quicksand. Walk along the edges to avoid falling too early.',
      },
      {
        id: 'v3-ev-212-1',
        badge: 'Dragonspiral Tower · Upper chamber',
        title: 'Giallo surrounds you',
        body: 'Heal before crossing the center of the room. Four grunts challenge you in succession. Once the last one falls, climb to the top to find N.',
      },
      {
        id: 'v3-ev-210-1',
        badge: 'Dragonspiral Tower · Stairway',
        title: 'Brycen and Cheren hold the stairs',
        body: 'Cross the fallen pillars and climb the one-way ramps. Your friends will keep the grunts busy while you take the stairs toward the summit.',
      },
      {
        id: 'v3-ev-205-1',
        badge: 'Dragonspiral Tower · Bridge',
        title: 'Cedric waits at the bridge',
        body: 'Approach Cedric and Bianca before crossing the bridge. Take the supplies Cedric offers, then enter the opening at the base of the tower.',
      },
      {
        id: 'v3-ev-113-2',
        badge: 'Icirrus City · Gym entrance',
        title: 'Brycen exposes the Shadow Triad',
        body: 'Leave the Gym and talk to Cheren and Bianca. Brycen notices the hidden messengers. Follow him and Cheren north after the warning.',
      },
      {
        id: 'v3-ev-113-1',
        badge: 'Icirrus City · Eastern path',
        title: 'Cedric explains the tower',
        body: 'Speak to Cedric outside the mine. He points out Dragonspiral Tower north of town. Head to the Gym first to meet Brycen.',
      },
      {
        id: 'v3-ev-202-1',
        badge: 'Twist Mountain · Eastern exit',
        title: 'Cheren corners a pair of grunts',
        body: 'Follow the tunnel to the far side of the central pit. Listen to the grunts’ plans for Dragonspiral Tower, then leave through the eastern exit.',
      },
      {
        id: 'v3-ev-198-2',
        badge: 'Twist Mountain · Entrance',
        title: 'Alder hands over Surf',
        body: 'Meet Alder and Cheren at the mountain entrance. Teach Surf to a partner to explore the waterways behind you or continue into the mine.',
      },
      {
        id: 'v3-ev-dragonspiral',
        badge: 'DRAGONSPIRAL TOWER 7F · TAO DRAGON',
        title: 'N Awakens the Legendary Dragon',
        body: 'Push past Team Plasma grunts up all seven floors of Dragonspiral Tower. At the peak, N bonds with Zekrom and flies toward the Unova League, kicking off the Relic Castle & Nacrene Museum search for its counterpart stone.',
        reward: 'Unlocks Relic Castle Deep Floors & Light Stone',
      },
      {
        id: 'v3-ev-keldeo-moor',
        badge: 'MOOR OF ICIRRUS · BADGE 7 SHRINE',
        title: 'Swords of Justice Shrine: Keldeo',
        body: 'Step into the northern marsh of Moor of Icirrus once you hold the Freeze Badge to encounter Lv 46 Keldeo. Its Secret Sword coverage shreds both Brycen rematches and the upcoming Opelucid/League gauntlet.',
        reward: 'Static Keldeo (Lv 46)',
      },
    ],
    landmarks: [
      {
        id: 'v3-lm-icirrus-gym',
        name: 'Icirrus Ice-Rink Gym',
        subtitle: 'Gym #7 · Ice Puzzle (Mega Froslass)',
        mapId: 'bw1_icirrus_gym',
        notes: [
          'Brycen leaves the Gym for Pokéstar Studios two years later.',
          'Step on floor buttons to rotate curved bumpers and slide cleanly into Brycen’s rink.',
        ],
      },
      {
        id: 'v3-lm-tubeline',
        name: 'Tubeline Bridge',
        subtitle: 'Railway Span · Ghetsis Confrontation',
        mapId: 'bw1_tubeline_bridge',
        notes: [
          'Cross east from Route 8 to meet Ghetsis and open the approach to Shopping Mall Nine and Opelucid City.',
        ],
      },
    ],
  },
  'v3-ch-8': {
    id: 'v3-ch-8',
    volumeLabel: 'UNOVA · CLIMAX',
    artSlug: 'haxorus',
    artAlt: 'Official artwork of Haxorus',
    stages: [
      {
        code: 'STAGE 8.1',
        machine: { key: 'tm82', area: 'Opelucid Gym' },
        location: 'Route 9 & Opelucid City',
        tag: 'GYM #8 · MEGA',
        title: 'Gear Up at Shopping Mall Nine and Challenge Drayden / Iris',
        body: 'Stock up on healing items, Choice/EV supplies, and evolution stones at Shopping Mall Nine on Route 9 (catching Bisharp, Houndoom, Tepig, or Duosion outside). In Opelucid City, listen to Ghetsis’s town square address and Drayden/Iris’s dragon legend, then ride the giant stone dragon lifts inside Opelucid Gym. Beat Drayden/Iris’s Cap Lv 48 six-Pokemon squad (anchored by Lum Berry Haxorus and Lv 49 Mega Ampharos) for the Legend Badge, TM82 Dragon Tail, and Ampharosite.',
        reward: 'Legend Badge, TM82 Dragon Tail, Ampharosite, Master Ball (Juniper)',
      },
      {
        code: 'STAGE 8.2',
        location: 'Route 10',
        tag: 'BADGE GATES',
        title: 'Walk Autumn Route 10, Beat Cheren, and Claim Ogerpon',
        body: 'Head north onto Route 10. Cheren delivers his final main-story rival duel (Lv 45-47 five-Pokemon team) and hands over Max Revives before you pass through all eight Badge Gates. Explore the grassy eastern clearing for the Lv 48 Ogerpon Shrine before entering Victory Road.',
        reward: 'Ogerpon Shrine (Lv 48), Dusk Stone, Badge Gate Walk',
      },
      {
        code: 'STAGE 8.3',
        location: 'Victory Road',
        tag: 'FINAL ASCENT',
        title: 'Slide Down Victory Road’s Cliffs & Visit Terrakion',
        body: 'Climb the cliffs of Victory Road, grabbing TM02 Dragon Claw, TM12 Taunt, TM93 Wild Charge, and late-game pseudo-legendaries like Gabite, Zweilous, Metang, Pupitar, and Corviknight. Optional detour: push the Strength boulder on the western middle floor to reach Trial Chamber for Lv 48 Terrakion before arriving at the Pokemon League.',
        reward: 'TM02 Dragon Claw, TM93 Wild Charge, Terrakion (Lv 48)',
      },
      {
        code: 'STAGE 8.4',
        location: "Unova League & N's Castle",
        tag: 'ACT I CLIMAX',
        title: 'Clear the Elite Four (Cap 55), Awaken Reshiram, and Topple N & Ghetsis (Cap 58)',
        body: 'Defeat Shauntal (Golurkite), Grimsley (Sharpedonite), Marshal (Galladite), and Caitlin (Audinite) in any order at Cap Lv 55. Step into the Champion’s chamber to watch N’s Castle burst from beneath the League! Inside the castle, the Six Sages stand down against Unova’s Gym Leaders; heal at the Plasma Grunt nurse, catch Lv 50 Reshiram in the Throne Room, defeat King N (Cap Lv 58), and immediately face Ghetsis’s Lv 59 Mega Tyranitar (Tyranitarite).',
        reward: 'Golurkite, Sharpedonite, Galladite, Audinite, Reshiram (Lv 50), Tyranitarite',
      },
    ],
    events: [
      {
        id: 'v3-ev-273-1',
        badge: 'N’s Castle · Upper floors',
        title: 'Visit N’s childhood room',
        body: 'Look for the room filled with toys on the upper floor. Check the train and the basketball, then return to the corridor before entering the throne room.',
      },
      {
        id: 'v3-ev-264-1',
        badge: 'N’s Castle · Entrance hall',
        title: 'The Gym Leaders stand against the sages',
        body: 'Enter the great hall. When the sages block the way, the Gym Leaders arrive to clear a path. Take the stairs and check the side rooms before going higher.',
      },
      {
        id: 'v3-ev-144-1',
        badge: 'Pokémon League · Champion’s room',
        title: 'N defeats Alder',
        body: 'After all four Elite Four battles, use the statue in the courtyard. Climb the stairs and approach Alder and N to see the castle rise around the League.',
      },
      {
        id: 'v3-ev-214-4',
        badge: 'Victory Road · Cliffs',
        title: 'Learn to slide down the slopes',
        body: 'Watch the demonstration outside the cave. Step off the low edges to slide to the ledges below. Check the landing before committing to a drop.',
      },
      {
        id: 'v3-ev-356-2',
        badge: 'Route 10 · Badge Check Gates',
        title: 'Present all eight Badges',
        body: 'Continue north through the eight gates. Each guard looks for a different Badge. Cross the final stretch to reach Victory Road.',
      },
      {
        id: 'v3-ev-120-17',
        badge: 'Opelucid City · North gate',
        title: 'Juniper sees you off',
        body: 'Follow Juniper to the northern exit after earning the Legend Badge. She gives you a Master Ball before you head onto Route 10.',
      },
      {
        id: 'v3-ev-123-1',
        badge: 'Opelucid City · Drayden’s house',
        title: 'Iris and Drayden tell the story of the dragons',
        body: 'Go inside to learn why the two dragons separated and what happened to the twin heroes. Leave the house and head to the Gym.',
      },
      {
        id: 'v3-ev-120-1',
        badge: 'Opelucid City · Plaza',
        title: 'Alder takes you to the crowd',
        body: 'Follow Alder to the plaza for Ghetsis’s speech. When the crowd disperses, talk to Drayden and Iris and follow Iris to the house.',
      },
      {
        id: 'v3-ev-route10-ogerpon',
        badge: 'ROUTE 10 · BADGE GATES',
        title: 'The Eight Badge Gates & Ogerpon Shrine',
        body: 'Each guard checks a different badge. Listen for a new instrument as you pass through each gate. A rockslide closes this road two years later.',
        reward: 'Ogerpon (Lv 48 Static)',
      },
      {
        id: 'v3-ev-ns-castle-climax',
        badge: "N'S CASTLE THRONE ROOM · ACT I FINALE",
        title: 'Reshiram Awakening, King N & Ghetsis',
        body: 'The Light Stone awakens Lv 50 Reshiram in the throne room. N heals your party after your duel, just before Ghetsis attacks. Defeat Ghetsis to finish Hilbert’s journey.',
        reward: 'Reshiram (Lv 50), Tyranitarite',
      },
    ],
    landmarks: [
      {
        id: 'v3-lm-opelucid',
        name: 'Opelucid City',
        subtitle: 'Dragon Capital · Master Ball Gift & Gym #8',
        mapId: '120',
        notes: [
          'Meet Drayden/Iris for the Tao Dragon legend before entering the Gym.',
          'Exit Opelucid Gym after winning the Legend Badge to receive the Master Ball from Professor Juniper.',
        ],
      },
      {
        id: 'v3-lm-opelucid-gym',
        name: 'Opelucid Dragon Gym',
        subtitle: 'Gym #8 · Twin Stone Dragons (Mega Ampharos)',
        mapId: 'bw1_opelucid_gym',
        notes: ['Step onto the dragon jaws and tail switches to elevate and rotate the walkways to Drayden or Iris.'],
      },
      {
        id: 'v3-lm-league',
        name: 'Unova Pokemon League',
        subtitle: 'Elite Four Chambers · Cap Lv 55',
        mapId: '137',
        notes: [
          'Challenge Shauntal, Grimsley, Marshal, and Caitlin in any order at Cap Lv 55.',
          'Each chamber awards a Mega Stone (Golurkite, Sharpedonite, Galladite, Audinite).',
        ],
      },
      {
        id: 'v3-lm-ns-castle',
        name: "N's Castle",
        subtitle: 'Reshiram, King N & Ghetsis (Cap Lv 58)',
        mapId: 'bw1_ns_castle',
        notes: [
          'Talk to the friendly Plasma Grunt in the corridor for unlimited healing and PC access.',
          'Awaken Lv 50 Reshiram in the Throne Room, defeat King N, and immediately face Ghetsis for Tyranitarite.',
        ],
      },
    ],
  },
  'v3-ch-9': {
    id: 'v3-ch-9',
    volumeLabel: 'UNOVA · POSTGAME',
    artSlug: 'volcarona',
    artAlt: 'Official artwork of Volcarona',
    stages: [
      {
        code: 'STAGE 9.1',
        location: 'Eastern Unova (Routes 11-15, Village Bridge, Undella)',
        tag: 'CAP 75 OPEN WORLD',
        title: 'Tour Eastern Unova, Hunt the Six Sages, and Challenge Cynthia',
        body: 'Looker visits your house in Nuvema Town and hands over the Super Rod, kicking off the Six Sages hunt across Unova. Cross Tubeline and Opelucid’s eastern gate into Route 11, Village Bridge (Meloetta Shrine), Lacunosa Town, Undella Town (Champion Cynthia’s Lv 74-76 villa fight!), Route 14 (Enamorus Shrine), Abundant Shrine (Landorus, Tapu Bulu, TM35 Flamethrower and TM92 Trick Room), and Marvelous Bridge.',
        reward: 'Super Rod (Looker), HM06 Dive (Undella Town), TM26 Earthquake (Relic Castle), Cynthia Villa Showdown',
      },
      {
        code: 'STAGE 9.2',
        location: "Challenger's Cave, Giant Chasm & Relic Vault",
        tag: 'DUNGEONS',
        title: "Conquer Challenger's Cave, Kyurem, and Volcarona",
        body: 'Route 9 now opens Challenger’s Cave (16 trainers, Lv 70 Diancie on 1F and Lv 70 Marshadow on B1F!). Then trek into Giant Chasm for Lv 75 Kyurem, descend Relic Castle’s deep maze for Lv 70 Volcarona, and visit P2 Laboratory for Lv 70 Genesect and Route 17/18 for the Larvesta Egg and HM05 Waterfall.',
        reward: 'Diancie, Marshadow, Genesect, Kyurem, Volcarona, HM05 Waterfall',
      },
      {
        code: 'STAGE 9.3',
        location: 'Pokemon League & Unova Superbosses',
        tag: 'CAP 75 REMASTERS',
        title: 'Defeat the Upgraded Elite Four, Champion Alder, Bianca, Cheren & Morimoto',
        body: 'Every postgame boss scales cleanly to Cap Lv 75: rematch Bianca in Nuvema Lab, Cheren in Victory Road, Game Freak Morimoto in Castelia HQ, all four 6-Pokemon Elite Four rematches (Lv 72-74), and True Champion Alder (Lv 74-76 Accelgor, Bouffalant, Druddigon, Vanilluxe, Escavalier, Volcarona).',
        reward: 'Hall of Fame Crown, Boss Checklist',
      },
      {
        code: 'STAGE 9.4',
        location: 'Nuvema Town Bedroom (SE Bed)',
        tag: 'OPT-IN TIMESKIP',
        title: 'Return Home to Nuvema Town',
        body: 'Catch any remaining legendary Pokémon before you leave. You won’t get another chance after the timeskip. When you’re ready to leave, go upstairs at home in Nuvema Town and rest in the southeast bed. Confirm to store your party, all 40 boxes, Day Care Pokémon and Mega Stones. If you started with Hilbert, name Rosa and her rival in Aspertia City. If you started with Rosa, the journal closes and you return to her team.',
        reward: 'PC Vault, Memory Link',
      },
    ],
    events: [
      {
        id: 'v3-ev-342-4',
        badge: 'Celestial Tower · Rooftop',
        title: 'Meet Alder by the bell',
        body: 'Return to the top of Celestial Tower after beating Alder. Speak to him at the bell to learn about the partner he lost.',
      },
      {
        id: 'v3-ev-152-8',
        badge: 'Unova · Six Sages',
        title: 'Help Looker find the six sages',
        body: 'Find Gorm in the Dreamyard, Bronius in Chargestone Cave, Ryoku in Relic Castle, Zinzolin in Cold Storage, Giallo on Route 14 and Rood on Route 18. Talk to each sage to receive a TM before Looker arrives.',
      },
      {
        id: 'v3-ev-263-1',
        badge: 'Marvelous Bridge · Main span',
        title: 'The Shadow Triad delivers a final message',
        body: 'Cross the bridge and meet the Shadow Triad to receive the Adamant, Lustrous and Griseous Orbs. Check the eastern end for the girl who disappears.',
      },
      {
        id: 'v3-ev-389-15',
        badge: 'Nuvema Town · Outside',
        title: 'Cedric updates the Pokédex',
        body: 'Step outside to meet Cheren and Bianca. Talk to Cedric Juniper for the National Pokédex before heading toward the eastern routes.',
      },
      {
        id: 'v3-ev-390-4',
        badge: 'Nuvema Town · Home',
        title: 'Looker reveals his disguise',
        body: 'Go downstairs at home. One of the two people who look like Mom is Looker. Speak to him to receive the Super Rod and begin the search for the remaining sages.',
      },
      {
        id: 'v3-ev-challengers-cave',
        badge: 'ROUTE 9 · CHALLENGER’S CAVE',
        title: "Challenger's Cave: Diancie & Marshadow",
        body: 'Visit Challenger’s Cave after beating Ghetsis, before the cave collapses. Bring Flash and Rock Smash to clear its 16 trainers, then claim both Lv 70 Diancie (1F) and Lv 70 Marshadow (B1F).',
        reward: 'Diancie & Marshadow',
      },
      {
        id: 'v3-ev-optin-timeskip',
        badge: 'NUVEMA BEDROOM · TRILOGY TRANSITION',
        title: 'Back to Rosa',
        body: 'After you defeat Ghetsis, rest in your bed in Nuvema Town when you’re ready to move ahead two years. If Rosa already beat Iris, this ends Hilbert’s memories and reunites the two teams for Johto.',
        reward: 'PC Vault · Up to 1,208 Pokémon and all Mega Stones',
      },
    ],
    landmarks: [
      {
        id: 'v3-lm-lacunosa',
        name: 'Lacunosa Town',
        subtitle: 'Walled Town · Kyurem Legend & Giant Chasm Gateway',
        mapId: '406',
        notes: [
          'Speak to the old woman in town to hear the legend of Giant Chasm’s monster before heading east to Route 13.',
        ],
      },
      {
        id: 'v3-lm-undella-bay',
        name: 'Undella Bay',
        subtitle: 'Coastal Waters · Abyssal Ruins Dive Point',
        mapId: '240',
        notes: [
          'Talk to the person at marker 2 in Undella Town for HM06 Dive. Teach Dive to a Pokémon and use it in the dark water to reach Abyssal Ruins 1F (Lv 70 Tapu Fini Shrine).',
          'Visit Undella Town Villa to battle Champion Cynthia (Lv 74-76).',
        ],
      },
      {
        id: 'v3-lm-black-city',
        name: 'Black City',
        subtitle: 'East Unova Metropolis · Cap 75 Battle Hub',
        mapId: 'bw1_black_city',
        notes: [
          'Explore between Route 14 and Route 15 on the Eastern Unova loop; rare evolution stones appear in the market.',
        ],
      },
      {
        id: 'v3-lm-marvelous-bridge',
        name: 'Marvelous Bridge',
        subtitle: 'Route 15 to Route 16 · Completing the Unova Ring',
        mapId: '263',
        notes: ['Cross west to link East Unova directly back into Nimbasa City.'],
      },
      {
        id: 'v3-lm-kyurem-cave',
        name: "Kyurem's Cave",
        subtitle: 'Giant Chasm Core · Lv 75 Kyurem Encounter',
        mapId: '234',
        notes: ['Trigger the snowfall in Giant Chasm’s crater to open the northern cavern and challenge Lv 75 Kyurem.'],
      },
    ],
    gifts: chapterGifts('v3-ch-9'),
  },
};

export const VOL3_BOSS_EDITORIAL: Readonly<Record<string, Vol3BossEditorial>> = {
  bw1_gym1_striaton: {
    id: 'bw1_gym1_striaton',
    displayName: 'Cilan, Chili & Cress',
    kicker: 'GYM #01 · STRIATON CITY',
    location: 'Striaton City Restaurant Gym',
    badgeName: 'Trio Badge',
    typeLabel: 'Fire / Grass / Water',
    gymAccent: 'grass',
    trainerSlug: 'cilan',
    variantSlugs: ['chili', 'cilan', 'cress'],
    rewardText: 'Trio Badge · TM83 Work Up · Cap Lv 21',
    quote: 'Match the flavor to the course! Our trio serves whichever specialty tests your partner hardest.',
    storyDeck:
      'Whichever starter you picked in Nuvema Town determines the brother waiting behind the curtain: Chili (Fire) faces Snivy, Cilan (Grass) faces Oshawott, and Cress (Water) faces Tepig. Each opens with an Oran Berry Lillipup before escalating through a mid-slot type mate into a type-resist Berry elemental monkey ace.',
    arenaBrief:
      'Step on the floor switches matching the type that beats the curtain emblem to open all three dining rooms.',
    dossierLore:
      'Cilan, Chili and Cress choose the brother who has the advantage over your starter. His Lv 15 partner carries a Passho, Occa or Rindo Berry. Weaken it first or use Work Up before committing your strongest attack.',
    gymPuzzleNote:
      'Read each curtain symbol (Fire, Grass, Water) and step on the winning floor button: Water beats Fire, Fire beats Grass, Grass beats Water.',
    plans: [
      {
        title: 'Dreamyard Monkey Counter + Lillipup Chip',
        tag: '3 PICKS',
        prep: 'Pick up the free Lv 10 elemental monkey in the Dreamyard ruins first and train it to Lv 14-15. Lead with a neutral physical attacker or starter against Lillipup so your monkey stays healthy for the ace.',
        gameplan:
          'Burn through Lillipup’s Oran Berry without letting it stack Work Up. Switch your Dreamyard monkey onto the Lv 14 second slot to grab momentum, then expect the ace’s resist Berry (Passho/Occa/Rindo) to absorb the first super-effective hit and finish on turn two.',
        counters: [
          {
            species: 'Panpour',
            ability: 'Gluttony',
            location: 'Dreamyard Gift (for Snivy) · Lv 10',
            moves: ['Water Pulse', 'Bite', 'Work Up'],
            role: 'Walls Chili’s Growlithe and Pansear; two-shots through Passho Berry.',
          },
          {
            species: 'Pansear',
            ability: 'Gluttony',
            location: 'Dreamyard Gift (for Oshawott) · Lv 10',
            moves: ['Incinerate', 'Bite', 'Work Up'],
            role: 'Burns Cilan’s Sewaddle and consumes Pansage’s Occa Berry with Incinerate.',
          },
          {
            species: 'Pansage',
            ability: 'Gluttony',
            location: 'Dreamyard Gift (for Tepig) · Lv 10',
            moves: ['Razor Leaf', 'Bite', 'Work Up'],
            role: 'Crushes Cress’s Tympole and trades cleanly into Rindo Berry Panpour.',
          },
        ],
      },
      {
        title: 'Early Route 1 & Dreamyard Neutral Bully',
        tag: '2 PICKS',
        prep: 'If you prefer skipping the gift monkey, scout Route 1 and Dreamyard for high-stat neutral hitters that ignore the starter triangle.',
        gameplan:
          'Use Bite or Special Psychic/Fairy chip to punish low early-game defenses, and keep Oran Berries equipped so a crit Bite from Lillipup cannot snow-ball.',
        counters: [
          {
            species: 'Munna',
            ability: 'Synchronize',
            location: 'Dreamyard Grass · Lv 8-10',
            moves: ['Psyshock', 'Moonblast'],
            role: 'High early HP shrugs off Work Up neutral hits while chipping every slot.',
          },
          {
            species: 'Lillipup',
            ability: 'Vital Spirit',
            location: 'Route 1 / Route 2 Grass · Lv 2-7',
            moves: ['Bite', 'Work Up'],
            role: 'Matches opposing Lillipup blow-for-blow and punishes mid-slot bugs/monkeys.',
          },
        ],
      },
    ],
  },
  bw1_gym2_lenora: {
    id: 'bw1_gym2_lenora',
    displayName: 'Lenora',
    kicker: 'GYM #02 · NACRENE CITY',
    location: 'Nacrene Museum Library Basement',
    badgeName: 'Basic Badge',
    typeLabel: 'Normal',
    gymAccent: 'normal',
    trainerSlug: 'lenora',
    rewardText: 'Basic Badge · TM67 Retaliate · Cap Lv 25',
    quote: 'Read the board before you strike! Reckless KOs walk straight into my Watchog’s Retaliate.',
    storyDeck:
      'Lenora’s Cap Lv 21 library showdown punishes careless sweepers. Intimidate Herdier cuts your physical lead, Sitrus Berry Audino stalls with healing and coverage, and Chople Berry Watchog waits in the back to fire a doubled 140-BP STAB Retaliate the turn after any teammate falls.',
    arenaBrief:
      'Read the four library books in order to uncover the secret switch that slides the central bookshelf aside.',
    dossierLore:
      'Lenora gives Watchog a Chople Berry to soften the first Fighting move it takes. Keep a second attacker ready for Retaliate.',
    gymPuzzleNote:
      'Inspect the open book on the central desk, then follow each shelf clue until the Scientist reveals the switch behind the far-right bookcase.',
    plans: [
      {
        title: 'Rock/Steel Pivot + Fighting Finisher',
        tag: '3 PICKS',
        prep: 'Visit Pinwheel Forest Outer and Wellspring Cave before the Gym. Equip Pecha or Chesto Berries if you have them to blunt Hypnosis.',
        gameplan:
          'Knock out Herdier and Audino with a Fighting lead, then immediately switch to Roggenrola or Tinkatink on the exact turn Watchog enters. They resist doubled Retaliate for minimal damage, letting you break Watchog’s Chople Berry and finish safely.',
        counters: [
          {
            species: 'Roggenrola',
            ability: 'Sturdy',
            location: 'Wellspring Cave 1F · Lv 10-13',
            moves: ['Rock Tomb', 'Stealth Rock'],
            role: 'Resists Normal STAB, shrugs off doubled Retaliate, and drops Watchog’s Speed with Rock Tomb.',
          },
          {
            species: 'Timburr',
            ability: 'Guts',
            location: 'Pinwheel Forest Outer · Lv 12-15',
            moves: ['Low Kick', 'Rock Smash', 'Bulk Up'],
            role: 'Hits Herdier and Audino super-effectively; Guts even turns status into extra wallbreaking.',
          },
          {
            species: 'Tinkatink',
            ability: 'Mold Breaker',
            location: 'Route 3 Grass · Lv 10-13',
            moves: ['Rock Smash', 'Fake Out', 'Draining Kiss'],
            role: 'Steel/Fairy typing resists Normal Retaliate and Dark Crunch from Herdier and Watchog.',
          },
        ],
      },
      {
        title: 'Bulk Up / Fighting Core Tempo',
        tag: '2 PICKS',
        prep: 'Catch Sawk, Throh, or Riolu in Pinwheel Forest Outer and bring Awakening/Chesto Berry cures for Hypnosis.',
        gameplan:
          'Avoid dropping to low HP before Watchog enters. Use Bulk Up or Fake Out chip to clear Audino cleanly, then tank one hit and close with two Fighting hits through Chople Berry.',
        counters: [
          {
            species: 'Throh',
            ability: 'Guts',
            location: 'Pinwheel Forest Outer · Lv 12-15',
            moves: ['Brick Break', 'Bulk Up', 'Rock Tomb'],
            role: 'Massive early-game HP/Def absorbs Watchog’s Retaliate even at full power.',
          },
          {
            species: 'Riolu',
            ability: 'Inner Focus',
            location: 'Pinwheel Forest Outer · Lv 12-15',
            moves: ['Force Palm', 'Quick Attack', 'Bite'],
            role: 'Inner Focus blocks Flinch tricks; evolves via friendship into Steel/Fighting Lucario early if raised.',
          },
        ],
      },
    ],
  },
  bw1_gym3_burgh: {
    id: 'bw1_gym3_burgh',
    displayName: 'Burgh',
    kicker: 'GYM #03 · CASTELIA CITY',
    location: 'Castelia Street Art Gym',
    badgeName: 'Insect Badge',
    typeLabel: 'Bug',
    gymAccent: 'bug',
    trainerSlug: 'burgh',
    rewardText: 'Insect Badge · TM76 Struggle Bug · Scolipite · Cap Lv 30',
    quote: 'Watch my canvas come alive! Speed, silk, and a Mega-evolved centerpiece!',
    storyDeck:
      'Burgh saves his first Mega Evolution for the end of your battle in Castelia. Berry Juice Dwebble sets hazards or Rock coverage, Eviolite Swadloon and Occa Berry Leavanny soak neutral attacks, and Lv 26 Mega Scolipede accelerates every turn with Speed Boost.',
    arenaBrief:
      'Push straight through the translucent honey walls and step on every blue floor plate to open Burgh’s central studio.',
    dossierLore:
      'Burgh wears your team down with entry hazards before he sends out Mega Scolipede. He gives you Scolipite when you win.',
    gymPuzzleNote:
      'Every honey curtain yields when you walk directly into it; clear both side gates to lower the barriers guarding Burgh.',
    plans: [
      {
        title: 'Fire & Flying Wallbreakers',
        tag: '3 PICKS',
        prep: 'Check Route 3/Pinwheel/Castelia for Fire or Flying attackers, and remove Dwebble’s Sturdy/Berry Juice cleanly before letting Mega Scolipede snowball.',
        gameplan:
          'Lead a Water or Fighting check into Dwebble so your Fire/Flying sweeper never takes a Rock Blast. Once Swadloon and Leavanny drop, hit Mega Scolipede immediately with Fire or Flying STAB before it racks up two Speed Boosts.',
        counters: [
          {
            species: 'Growlithe',
            ability: 'Intimidate',
            location: 'Route 3 Grass · Lv 10-13 (Fire Stone in Castelia)',
            moves: ['Flame Charge', 'Bite', 'Fire Fang'],
            role: 'Intimidate blunts Dwebble and Mega Scolipede while quad-resisting Grass/Bug coverage.',
          },
          {
            species: 'Tranquill',
            ability: 'Super Luck',
            location: 'Route 3 / Pinwheel Outer (Pidove) · Lv 10-15',
            moves: ['Aerial Ace', 'Roost'],
            role: 'Resists Bug and Grass cleanly and threatens Leavanny and Scolipede with Flying STAB.',
          },
          {
            species: 'Darumaka',
            ability: 'Hustle',
            location: 'Route 4 / Desert Access (or Pansear Gift)',
            moves: ['Fire Fang', 'Incinerate', 'Rock Tomb'],
            role: 'Melts Swadloon and powers straight through Leavanny’s Occa Berry.',
          },
        ],
      },
      {
        title: 'Steel/Rock Defensive Anchor vs Mega Scolipede',
        tag: '2 PICKS',
        prep: 'Evolve Roggenrola into Boldore (Lv 25) or bring Magnemite/Drilbur to resist Bug and Poison STAB.',
        gameplan:
          'Use Rock Tomb or Thunder Wave to strip away Mega Scolipede’s Speed Boost turns so even slower teammates outspeed and finish it.',
        counters: [
          {
            species: 'Boldore',
            ability: 'Sturdy',
            location: 'Wellspring Cave 1F (Roggenrola) · Lv 10-13',
            moves: ['Rock Tomb', 'Rock Slide'],
            role: 'Resists Poison STAB, takes Bug moves comfortably, and hammers Scolipede with Rock STAB.',
          },
          {
            species: 'Magnemite',
            ability: 'Sturdy',
            location: 'Route 3 Grass · Lv 10-13',
            moves: ['Thunder Wave', 'Volt Switch', 'Flash Cannon'],
            role: 'Immune to Poison and resists Bug/Grass; cripples Mega Scolipede with paralysis.',
          },
        ],
      },
    ],
  },
  bw1_gym4_elesa: {
    id: 'bw1_gym4_elesa',
    displayName: 'Elesa',
    kicker: 'GYM #04 · NIMBASA CITY',
    location: 'Nimbasa Roller Coaster Gym',
    badgeName: 'Bolt Badge',
    typeLabel: 'Electric',
    gymAccent: 'electric',
    trainerSlug: 'elesa',
    rewardText: 'Bolt Badge · TM72 Volt Switch · Manectite · Cap Lv 35',
    quote: 'Your eyes are going to dazzle! Try keeping pace when my Volt Switch circuit never stops moving.',
    storyDeck:
      'Elesa changes Pokémon almost as often as her roller coaster changes tracks. Charti Berry Emolga and Sitrus Berry Rotom bounce in and out with Volt Switch, Shuca Berry Zebstrika catches Ground leads with Flame Charge, and Lv 31 Mega Manectric drops Intimidate while blasting Thunderbolt and Flamethrower.',
    arenaBrief:
      'Board the colored coaster cars and toggle track switches at each platform to route your train into Elesa’s stage.',
    dossierLore:
      'Elesa relies on Volt Switch to keep her team moving. Switch a Ground type into it to hold her in place. Save a Rock move for Emolga and a special attacker for Mega Manectric’s Intimidate.',
    gymPuzzleNote:
      'Remember to grab the Ancient Key Stone in Desert Resort right before Nimbasa so you can Mega Evolve Scolipede (or bring Ground answers from Desert Resort).',
    plans: [
      {
        title: 'Ground Circuit-Breakers + Rock Coverage',
        tag: '3 PICKS',
        prep: 'Catch Sandile, Hippopotas, or Drilbur in Desert Resort / Wellspring Cave and teach TM39 Rock Tomb (found in Desert Resort Inner).',
        gameplan:
          'Ground immunity cancels Volt Switch outright, stranding Rotom and Mega Manectric on the field. Watch for Emolga’s Flying immunity (hit it with Rock Tomb) and Zebstrika’s Shuca Berry (break it first, then finish on turn two).',
        counters: [
          {
            species: 'Krokorok',
            ability: 'Intimidate',
            location: 'Route 4 / Desert Resort (Sandile) · Lv 16-22',
            moves: ['Dig', 'Crunch', 'Rock Tomb'],
            role: 'Blocks Volt Switch, crushes Rotom with Crunch, and hits Emolga with Rock Tomb.',
          },
          {
            species: 'Palpitoad',
            ability: 'Water Absorb',
            location: 'Route 3 / Pinwheel Forest (Tympole) · Lv 12-16',
            moves: ['Bulldoze', 'Scald', 'Rock Tomb'],
            role: 'Immune to Electric while resisting Zebstrika and Mega Manectric’s Fire coverage!',
          },
          {
            species: 'Hippopotas',
            ability: 'Sand Stream',
            location: 'Desert Resort Inner · Lv 19-22',
            moves: ['Dig', 'Rock Tomb', 'Crunch'],
            role: 'Bulky Ground wall that chips Sash/Berries with Sandstorm and absorbs physical hits.',
          },
        ],
      },
      {
        title: 'Special Tanking Through Mega Manectric Intimidate',
        tag: '2 PICKS',
        prep: 'Mega Manectric triggers Intimidate on Mega Evolution, softening physical Ground leads; pair your Ground anchor with a Special attacker or bulky resist.',
        gameplan:
          'Save your freshest special check for Mega Manectric so Intimidate does zero harm, or bring Victini from Liberty Garden to nuke Emolga and Zebstrika.',
        counters: [
          {
            species: 'Victini',
            ability: 'Victory Star',
            location: 'Liberty Garden (Badge 3 Liberty Pass) · Lv 25',
            moves: ['Psyshock', 'Flame Charge', 'Incinerate'],
            role: '100 across-the-board base stats overwhelm Emolga and Rotom while resisting Electric/Fire.',
          },
          {
            species: 'Gligar',
            ability: 'Hyper Cutter',
            location: 'Desert Resort Inner · Lv 19-22',
            moves: ['Dig', 'Acrobatics', 'Rock Tomb'],
            role: 'Hyper Cutter ignores Mega Manectric’s Intimidate and Ground/Flying laughs at Volt Switch.',
          },
        ],
      },
    ],
  },
  bw1_gym5_clay: {
    id: 'bw1_gym5_clay',
    displayName: 'Clay',
    kicker: 'GYM #05 · DRIFTVEIL CITY',
    location: 'Driftveil Underground Mine Gym',
    badgeName: 'Quake Badge',
    typeLabel: 'Ground',
    gymAccent: 'ground',
    trainerSlug: 'clay',
    rewardText: 'Quake Badge · Cameruptite · Cap Lv 40',
    quote: "If ya can't weather a tunnel collapse, ya got no business challengin' Driftveil!",
    storyDeck:
      'Clay runs a five-Pokemon Cap Lv 35 pressure gauntlet. Focus Sash Krokorok disrupts your lead, Rindo Berry Palpitoad baits Grass moves, Light Clay Claydol tries to raise Reflect and Light Screen, Soft Sand Excadrill punishes anything slower, and Lv 36 Mega Camerupt hits like a freight train.',
    arenaBrief:
      'Ride the underground mining platforms down through five levels of workers until the deepest lift opens into Clay’s cavern.',
    dossierLore:
      'Clay pairs the speed of Excadrill with Mega Camerupt’s special attacks. Pick up TM55 Scald outside Cold Storage before heading into the mine. Clay hands over Cameruptite when you win.',
    gymPuzzleNote:
      'Do not skip Cold Storage: aside from unlocking the Gym, its outer grass gives you Squirtle, Swinub, and Vanillite, and the worker hands over TM55 Scald.',
    plans: [
      {
        title: 'Water & Grass Dual-Core + Screen Denial',
        tag: '3 PICKS',
        prep: 'Teach TM55 Scald (Cold Storage) to your Water carry and bring a Grass or Brick Break user for Claydol’s screens and Palpitoad.',
        gameplan:
          'Pressure Krokorok and Claydol before screens go up. Watch Palpitoad’s Rindo Berry on your Grass attacker, then switch your healthiest Water type straight into Mega Camerupt (4x weak to Water!) to OHKO it before Sheer Force Earth Power fires.',
        counters: [
          {
            species: 'Seismitoad',
            ability: 'Water Absorb',
            location: 'Route 3 / Route 6 (Tympole/Palpitoad) · Lv 12-26',
            moves: ['Scald', 'Bulldoze', 'Drain Punch'],
            role: 'Dominates Krokorok, Excadrill, and 4x-weak Mega Camerupt while taking neutral Ground hits well.',
          },
          {
            species: 'Lilligant',
            ability: 'Own Tempo',
            location: 'Route 3 / Lostlorn (Petilil + Sun Stone) · Lv 10-24',
            moves: ['Giga Drain', 'Quiver Dance', 'Sleep Powder'],
            role: 'Sets up on Claydol or Palpitoad and heals back chip damage with Giga Drain.',
          },
          {
            species: 'Azumarill',
            ability: 'Huge Power',
            location: 'Route 1 / Route 6 Waters (Marill) · Lv 15-26',
            moves: ['Waterfall', 'Aqua Jet', 'Play Rough'],
            role: 'Priority Aqua Jet picks off Focus Sash Krokorok and annihilates Mega Camerupt and Excadrill.',
          },
        ],
      },
      {
        title: 'Cold Storage Ice & Fighting Breakers',
        tag: '2 PICKS',
        prep: 'Recruit Sneasel, Swinub, or Squirtle outside Cold Storage to double up on Excadrill and Claydol weaknesses.',
        gameplan:
          'Keep Excadrill out of free setup turns; a Fighting or Water priority hit stops Soft Sand Bulldoze/Drill Run cleanly.',
        counters: [
          {
            species: 'Blastoise',
            ability: 'Torrent',
            location: 'Cold Storage Outer (Squirtle) · Lv 22-25',
            moves: ['Scald', 'Ice Beam', 'Protect'],
            role: 'Natural physical bulk tanks Excadrill’s hits and splashes Mega Camerupt cleanly.',
          },
          {
            species: 'Sneasel',
            ability: 'Inner Focus',
            location: 'Cold Storage Outer · Lv 22-25',
            moves: ['Ice Punch', 'Knock Off', 'Low Kick'],
            role: 'Outspeeds Krokorok, Claydol, and Excadrill while knocking off Claydol’s Light Clay.',
          },
        ],
      },
    ],
  },
  bw1_gym6_skyla: {
    id: 'bw1_gym6_skyla',
    displayName: 'Skyla',
    kicker: 'GYM #06 · MISTRALTON CITY',
    location: 'Mistralton Runway Cannon Gym',
    badgeName: 'Jet Badge',
    typeLabel: 'Flying',
    gymAccent: 'flying',
    trainerSlug: 'skyla',
    rewardText: 'Jet Badge · TM62 Acrobatics · Aerodactylite · Cap Lv 44',
    quote: 'Clear the tarmac! Once my Ace goes Mega, nobody in Unova flies faster.',
    storyDeck:
      'Skyla brings pure Speed control at Cap Lv 40. Focus Sash Swoobat threatens Calm Mind/Air Slash, Wacan Berry Swanna baits Electric attacks, Flying Gem Archeops launches an opening nuke, Rocky Helmet Skarmory walls frail physical sweepers, and Lv 41 Mega Aerodactyl outruns nearly the entire Pokedex.',
    arenaBrief:
      'Step into the directional cannons around the hangar to launch yourself across platforms onto Skyla’s cockpit runway.',
    dossierLore:
      'Skyla saves Mega Aerodactyl for last. Look for Steel and Electric types in Chargestone Cave before you take her cannons up to the runway. She awards Aerodactylite.',
    gymPuzzleNote:
      'If a cannon points the wrong direction, step inside from its side angle to fire diagonally instead of straight ahead.',
    plans: [
      {
        title: 'Chargestone Steel/Electric Wall + Priority Check',
        tag: '3 PICKS',
        prep: 'Scout Chargestone Cave before entering the Gym: Magnemite, Ferroseed, Boldore, Joltik, and Rotom all sit steps away from Mistralton.',
        gameplan:
          'Lead with a sturdy Electric or Steel anchor against Swoobat and Archeops; Flying Gem Acrobatics bounces right off Magneton and Boldore. Respect Mega Aerodactyl’s Tough Claws Crunch/Earthquake coverage by keeping a bulky Water, Steel, or Ice Shard user healthy for the finish.',
        counters: [
          {
            species: 'Magnezone',
            ability: 'Sturdy',
            location: 'Chargestone Cave 1F (Magnemite) · Lv 25-28',
            moves: ['Thunderbolt', 'Flash Cannon', 'Volt Switch'],
            role: 'Quad-resists Flying Gem Archeops, fries Skarmory and Swanna, and tanks Mega Aerodactyl’s Flying STAB.',
          },
          {
            species: 'Galvantula',
            ability: 'Compound Eyes',
            location: 'Chargestone Cave 1F (Joltik) · Lv 25-28',
            moves: ['Thunderbolt', 'Bug Buzz', 'Volt Switch'],
            role: 'Outspeeds Swoobat, Swanna, and Skarmory with accurate Electric STAB and pivots safely.',
          },
          {
            species: 'Gigalith',
            ability: 'Sturdy',
            location: 'Chargestone Cave 1F (Boldore) · Lv 25-28',
            moves: ['Rock Slide', 'Stealth Rock', 'Iron Head'],
            role: 'Sturdy guarantees Stealth Rock or an OHKO onto Archeops and Mega Aerodactyl.',
          },
        ],
      },
      {
        title: 'Ice Shard & Bulky Water Counterplay',
        tag: '2 PICKS',
        prep: 'Bring Articuno (Cold Storage Badge 5 Shrine) or Piloswine/Mamoswine to ignore Mega Aerodactyl’s 150 Base Speed.',
        gameplan:
          'Set Stealth Rock early to strip Swoobat’s Focus Sash and chunk Archeops below Defeatist range immediately upon entry.',
        counters: [
          {
            species: 'Piloswine',
            ability: 'Thick Fat',
            location: 'Cold Storage (Swinub) · Lv 22-25',
            moves: ['Ice Shard', 'Rock Slide', 'Earthquake'],
            role: 'Priority Ice Shard finishes weakened Archeops and Mega Aerodactyl without winning a speed tie.',
          },
          {
            species: 'Jellicent',
            ability: 'Water Absorb',
            location: 'Driftveil Harbor Waters (Frillish) · Lv 20-26',
            moves: ['Scald', 'Ice Beam', 'Will-O-Wisp'],
            role: 'Walls Swanna and burns Mega Aerodactyl or Skarmory with Scald/Will-O-Wisp.',
          },
        ],
      },
    ],
  },
  bw1_gym7_brycen: {
    id: 'bw1_gym7_brycen',
    displayName: 'Brycen',
    kicker: 'GYM #07 · ICIRRUS CITY',
    location: 'Icirrus Ice-Rink Gym',
    badgeName: 'Freeze Badge',
    typeLabel: 'Ice',
    gymAccent: 'ice',
    trainerSlug: 'brycen',
    rewardText: 'Freeze Badge · TM79 Frost Breath · Froslassite · Cap Lv 48',
    quote: 'Cold air strips away hesitation. Endure the blizzard, or shatter before my final act.',
    storyDeck:
      'Brycen uses screens to buy time while hail wears down your team. Icy Rock Vanilluxe starts the storm, Light Clay Cryogonal sets screens, Focus Sash Weavile threatens fast dark/ice sweeps, Sitrus Berry Beartic powers up in Hail, and Lv 45 Mega Froslass punishes careless Fighting attacks with Ghost immunity.',
    arenaBrief:
      'Slide across frozen corridors and hit angled ice switches to redirect your momentum toward Brycen’s stage.',
    dossierLore:
      'Brycen awards the Freeze Badge and Froslassite before he leaves for Pokéstar Studios. Change the weather or bring Brick Break to tear down Cryogonal’s screens.',
    gymPuzzleNote:
      'Watch for the curved ice bumpers; stepping on floor buttons flips which direction the bumpers deflect you.',
    plans: [
      {
        title: 'Fire & Steel Breakers (Bypassing Mega Froslass Ghost Immunity)',
        tag: '3 PICKS',
        prep: 'Recruit Litwick/Chandelure (Celestial Tower), Excadrill (Twist Mountain), or Metang (Twist Mountain) before challenging the rink.',
        gameplan:
          'Do not over-rely on pure Fighting moves because Mega Froslass is immune! Fire and Steel attackers smash Vanilluxe, Cryogonal, Weavile, Beartic, and Mega Froslass alike. Bring Brick Break or Taunt to stop Cryogonal’s Light Clay screens.',
        counters: [
          {
            species: 'Chandelure',
            ability: 'Flash Fire',
            location: 'Celestial Tower 2F-3F (Litwick + Dusk Stone) · Lv 26-30',
            moves: ['Flamethrower', 'Shadow Ball', 'Energy Ball'],
            role: 'Resists Ice STAB and OHKOs Vanilluxe, Cryogonal, Beartic, and Mega Froslass with Fire/Ghost STAB.',
          },
          {
            species: 'Excadrill',
            ability: 'Sand Rush',
            location: 'Twist Mountain / Chargestone (Drilbur) · Lv 25-35',
            moves: ['Iron Head', 'Rock Slide', 'Earthquake'],
            role: 'Steel STAB shreds all five Ice-types, and Rock Slide checks Froslass safely.',
          },
          {
            species: 'Darmanitan',
            ability: 'Sheer Force',
            location: 'Desert Resort (Darumaka) · Lv 19-22',
            moves: ['Flare Blitz', 'Brick Break', 'Rock Slide'],
            role: 'Shatters Cryogonal’s screens with Brick Break and vaporizes everything in one hit.',
          },
        ],
      },
      {
        title: 'Fighting/Dark Pivot Core vs Weavile & Froslass',
        tag: '2 PICKS',
        prep: 'Bring a Dark or Steel switch-in for Mega Froslass’s Shadow Ball and Priority Mach Punch/Bullet Punch for Focus Sash Weavile.',
        gameplan:
          'Break Weavile’s Focus Sash with Fake Out, stealth hazards, or priority so it never gets a free Swords Dance.',
        counters: [
          {
            species: 'Scrafty',
            ability: 'Intimidate',
            location: 'Route 4 / Desert Resort (Scraggy) · Lv 16-22',
            moves: ['Drain Punch', 'Crunch', 'Brick Break'],
            role: 'Intimidate weakens Weavile/Beartic, Drain Punch heals Hail chip, and Crunch drops Mega Froslass.',
          },
          {
            species: 'Lucario',
            ability: 'Inner Focus',
            location: 'Pinwheel Outer (Riolu) · Lv 12-15',
            moves: ['Bullet Punch', 'Aura Sphere', 'Shadow Claw'],
            role: 'Resists Ice and Dark; Bullet Punch clips Focus Sash Weavile and dents Mega Froslass.',
          },
        ],
      },
    ],
  },
  bw1_gym8_drayden: {
    id: 'bw1_gym8_drayden',
    displayName: 'Drayden & Iris',
    kicker: 'GYM #08 · OPELUCID CITY',
    location: 'Opelucid Dragon-Track Gym',
    badgeName: 'Legend Badge',
    typeLabel: 'Dragon',
    gymAccent: 'dragon',
    trainerSlug: 'drayden',
    variantSlugs: ['iris', 'drayden'],
    rewardText: 'Legend Badge · TM82 Dragon Tail · Ampharosite · Cap Lv 55',
    quote: 'Show me the strength of a Trainer worthy of the Legendary Dragon of Truth!',
    storyDeck:
      'Opelucid Gym pushes you to your first full six-Pokemon Cap Lv 48 battle. Rocky Helmet Druddigon punishes contact moves, Yache Berry Altaria/Flygon shrugs off your first Ice move, Life Orb Flygon / Scope Lens Kingdra pressures speed tiers, Haban Berry Hydreigon punishes Dragon mirrors, Lum Berry Haxorus threatens Dragon Dance sweeps, and Lv 49 Mega Ampharos flips the script with Mold Breaker Electric/Dragon bulk.',
    arenaBrief:
      'Ride the two colossal dragon statues up and down the arena, stepping onto their jaws and tail switches to rotate bridges.',
    dossierLore:
      'Drayden and Iris guard the Legend Badge with the same six dragons. The winner takes home Ampharosite and TM82 Dragon Tail. Two years later, Iris holds the Champion’s title.',
    gymPuzzleNote:
      'After beating Drayden/Iris, Professor Juniper meets you outside Opelucid Gym and gifts you the Master Ball before Route 10.',
    plans: [
      {
        title: 'Fairy & Ice Core + Mega Ampharos Ground Check',
        tag: '3 PICKS',
        prep: 'Bring at least one Fairy-type (immune to Outrage/Dragon Tail!) and a Ground or Ice attacker to handle Mega Ampharos and Yache Berry.',
        gameplan:
          'Lock Haxorus or Hydreigon into Outrage, then pivot to a Fairy wall for free turns. Expect Yache Berry on Flygon/Altaria and Haban Berry on Hydreigon, and keep a Ground attacker ready for Lv 49 Mega Ampharos (Dragon/Electric resists Water and Flying).',
        counters: [
          {
            species: 'Mamoswine',
            ability: 'Thick Fat',
            location: 'Cold Storage / Twist Mtn (Swinub/Piloswine) · Lv 22-35',
            moves: ['Ice Shard', 'Icicle Crash', 'Earthquake'],
            role: 'Smears Flygon, Altaria, and Hydreigon with Ice STAB while OHKOing Mega Ampharos with Earthquake.',
          },
          {
            species: 'Tinkaton',
            ability: 'Mold Breaker',
            location: 'Route 3 / Chargestone (Tinkatink/Tinkatuff) · Lv 10-30',
            moves: ['Play Rough', 'Gigaton Hammer', 'Fake Out'],
            role: 'Steel/Fairy completely walls Outrage/Dragon Claw and crushes Hydreigon and Haxorus.',
          },
          {
            species: 'Weavile',
            ability: 'Pressure',
            location: 'Cold Storage / Twist Mtn (Sneasel) · Lv 22-35',
            moves: ['Ice Punch', 'Ice Shard', 'Night Slash'],
            role: 'Outspeeds every Dragon on the team including Flygon, Hydreigon, and Haxorus.',
          },
        ],
      },
      {
        title: 'Keldeo / Articuno Shrine Power Core',
        tag: '2 PICKS',
        prep: 'Pair Badge 5 Articuno or Badge 7 Keldeo (Moor of Icirrus) with a bulky Steel anchor like Excadrill or Ferrothorn.',
        gameplan:
          'Use Will-O-Wisp or Intimidate to neutralize Lum Berry Haxorus after burning its Lum Berry on turn one.',
        counters: [
          {
            species: 'Keldeo',
            ability: 'Justified',
            location: 'Moor of Icirrus (Badge 7 Shrine) · Lv 46',
            moves: ['Secret Sword', 'Scald', 'Icy Wind'],
            role: 'Hits Hydreigon 2x with Secret Sword, slows Haxorus with Icy Wind, and resists Kingdra.',
          },
          {
            species: 'Excadrill',
            ability: 'Mold Breaker',
            location: 'Twist Mountain / Chargestone · Lv 25-35',
            moves: ['Earthquake', 'Iron Head', 'Rock Slide'],
            role: 'Shuts down Mega Ampharos immediately and resists Druddigon/Haxorus Dragon STAB.',
          },
        ],
      },
    ],
  },
  bw1_e4_shauntal: {
    id: 'bw1_e4_shauntal',
    displayName: 'Shauntal',
    kicker: 'ELITE FOUR · GHOST CHAMBER',
    location: 'Pokemon League (Upper-Left Chamber)',
    badgeName: 'Ghost Chamber',
    typeLabel: 'Ghost',
    gymAccent: 'ghost',
    trainerSlug: 'shauntal',
    rewardText: 'Golurkite · 1/4 League Seal',
    quote: 'Welcome, challenger! Let us write a chapter together that haunts the library forever.',
    storyDeck:
      'Shauntal opens with Leftovers Cofagrigus (Mummy + Will-O-Wisp hazard), pivots through Sitrus Berry Jellicent and Drifblim, brings Choice Scarf Chandelure as a blistering revenge killer, and closes with Lv 56 Mega Golurk.',
    arenaBrief:
      'Choose any of the four Elite Four chambers in any order. Heal fully between rooms using Hyper Potions/Full Restores.',
    dossierLore:
      'Shauntal gives you Golurkite when you win. Her biggest trap is Choice Scarf Chandelure outspeeding frail Dark attackers after a KO.',
    gymPuzzleNote:
      'Equip a Rawst/Lum Berry on your physical Dark lead so Cofagrigus’s Will-O-Wisp cannot cripple your sweep.',
    plans: [
      {
        title: 'Dark Wallbreakers + Scarf Chandelure Answer',
        tag: '3 PICKS',
        prep: 'Bring a Dark attacker (Krookodile, Bisharp, Weavile, or Hydreigon) plus a Water/Ground check that absorbs Choice Scarf Fire Blast/Shadow Ball.',
        gameplan:
          'Scout Chandelure’s locked move on entry: if it locks Shadow Ball, switch in a Normal/Dark sponge; if it locks Fire move, bring in Water/Dragon to force it out. Mega Golurk hates Water, Grass, Ice, and Dark hits equally.',
        counters: [
          {
            species: 'Krookodile',
            ability: 'Moxie',
            location: 'Desert Resort (Sandile) · Lv 19-22',
            moves: ['Crunch', 'Earthquake', 'Rock Slide'],
            role: 'Snowballs through Cofagrigus, Jellicent, and Golurk with Moxie Crunch while resisting Ghost.',
          },
          {
            species: 'Bisharp',
            ability: 'Defiant',
            location: 'Route 9 / Victory Road (Pawniard/Bisharp) · Lv 38-46',
            moves: ['Sucker Punch', 'Iron Head', 'Swords Dance'],
            role: 'Sucker Punch bypasses Choice Scarf Chandelure’s speed completely.',
          },
          {
            species: 'Hydreigon',
            ability: 'Levitate',
            location: 'Victory Road (Deino/Zweilous) · Lv 42-48',
            moves: ['Dark Pulse', 'Surf', 'Dragon Pulse'],
            role: 'Special Dark attacker ignores Cofagrigus’s Mummy/Burn and resists Fire, Water, and Ghost!',
          },
        ],
      },
    ],
  },
  bw1_e4_grimsley: {
    id: 'bw1_e4_grimsley',
    displayName: 'Grimsley',
    kicker: 'ELITE FOUR · DARK CHAMBER',
    location: 'Pokemon League (Lower-Right Chamber)',
    badgeName: 'Dark Chamber',
    typeLabel: 'Dark',
    gymAccent: 'dark',
    trainerSlug: 'grimsley',
    rewardText: 'Sharpedonite · 1/4 League Seal',
    quote: 'Life is a serious battle, and you have to use the tools you are given. Let us see your hand.',
    storyDeck:
      'Grimsley plays high-risk offense at Cap Lv 55. Focus Sash Liepard disrupts leads, Lum Berry Scrafty sets up Bulk Up/Dragon Dance, Choice Scarf Krookodile looks for Moxie chains, Life Orb Bisharp threatens Sucker Punch, and Lv 56 Mega Sharpedo shreds frail teams with Speed Boost into Strong Jaw Crunch.',
    arenaBrief: 'Step onto the velvet stairs to enter Grimsley’s casino hall.',
    dossierLore:
      'Grimsley awards Sharpedonite. Never let Mega Sharpedo Protect for a free Speed Boost without a bulky Fighting or Fairy answer ready to take a boosted Crunch.',
    gymPuzzleNote:
      'Watch Bisharp’s Defiant: avoid dropping its stats with Intimidate unless you can KO it immediately with a 4x Fighting move.',
    plans: [
      {
        title: 'Fighting & Fairy Priority Core',
        tag: '3 PICKS',
        prep: 'Pack Mach Punch, Vacuum Wave, or a bulky Fairy wall to stop both Life Orb Bisharp and Mega Sharpedo cleanly.',
        gameplan:
          'Lead Fighting into Liepard (break Focus Sash without giving up momentum), keep Intimidate off the field against Bisharp, and hold a Mach Punch or Fairy check in reserve for Mega Sharpedo.',
        counters: [
          {
            species: 'Conkeldurr',
            ability: 'Guts',
            location: 'Pinwheel Outer / Twist Mtn (Timburr/Gurdurr) · Lv 12-35',
            moves: ['Drain Punch', 'Mach Punch', 'Stone Edge'],
            role: 'Priority Mach Punch deletes Bisharp and Mega Sharpedo while Drain Punch outheals Scrafty.',
          },
          {
            species: 'Mienshao',
            ability: 'Regenerator',
            location: 'Dragonspiral Tower / Victory Road (Mienfoo) · Lv 38-46',
            moves: ['Fake Out', 'High Jump Kick', 'U-turn'],
            role: 'Fake Out strips Liepard’s Focus Sash for free and U-turn pivots cleanly off threats.',
          },
          {
            species: 'Ogerpon',
            ability: 'Defiant',
            location: 'Route 10 (Badge 8 Shrine) · Lv 48',
            moves: ['Horn Leech', 'Brick Break', 'Play Rough'],
            role: 'Punishes Krookodile and Mega Sharpedo with Grass STAB and breaks Scrafty with Play Rough.',
          },
        ],
      },
    ],
  },
  bw1_e4_marshal: {
    id: 'bw1_e4_marshal',
    displayName: 'Marshal',
    kicker: 'ELITE FOUR · FIGHTING CHAMBER',
    location: 'Pokemon League (Upper-Right Chamber)',
    badgeName: 'Fighting Chamber',
    typeLabel: 'Fighting',
    gymAccent: 'fighting',
    trainerSlug: 'marshal',
    rewardText: 'Galladite · 1/4 League Seal',
    quote: 'Stand firm! Every blow in this ring tests whether your resolve bends or breaks.',
    storyDeck:
      'Marshal opens with Throh and Sawk. Life Orb Mienshao pivots with U-turn/High Jump Kick, Flame Orb Guts Conkeldurr hits astronomical Attack, and Lv 56 Mega Gallade blends Fighting and Psychic coverage at 110 Speed.',
    arenaBrief: 'Climb the stone dojo steps to face Alder’s senior apprentice.',
    dossierLore:
      'Marshal rewards Galladite. Every single member carries Rock Slide or Stone Edge coverage, so Flying sweepers must be fast or backed by Ghost/Fairy pivots.',
    gymPuzzleNote:
      'Watch for Focus Sash Sawk and Flame Orb Conkeldurr; Psychic, Fairy, and Ghost attackers punish his low Special Defense.',
    plans: [
      {
        title: 'Psychic, Ghost & Fairy Wallbreakers',
        tag: '3 PICKS',
        prep: 'Bring a Psychic or Ghost lead with high Special Attack and a Flying/Fairy switch-in that does not fold to Rock Slide.',
        gameplan:
          'Chip Sawk with hazards or multi-hit/Fake Out to clear its Sash/Sturdy. Never leave a slow normal/steel mon in front of Flame Orb Conkeldurr; nuke it immediately with Psychic or Moonblast, then check Mega Gallade with Ghost or Flying STAB.',
        counters: [
          {
            species: 'Chandelure',
            ability: 'Flash Fire',
            location: 'Celestial Tower (Litwick) · Lv 26-30',
            moves: ['Shadow Ball', 'Psychic', 'Flamethrower'],
            role: 'Immune to Fighting STAB and OHKOs Mega Gallade and Conkeldurr with massive Special Attack.',
          },
          {
            species: 'Reuniclus',
            ability: 'Magic Guard',
            location: 'Route 9 (Duosion) · Lv 38-41',
            moves: ['Psychic', 'Shadow Ball', 'Recover'],
            role: 'Bulky Psychic wall shrugs off Fighting moves and sweeps Throh, Sawk, and Conkeldurr.',
          },
          {
            species: 'Tapu Lele',
            ability: 'Psychic Surge',
            location: 'Lostlorn Forest (Badge 4 Shrine) · Lv 35',
            moves: ['Psychic', 'Moonblast', 'Shadow Ball'],
            role: 'Psychic Terrain disables Mach Punch and boosts Psychic to clean one-shots across Marshal’s entire ring.',
          },
        ],
      },
    ],
  },
  bw1_e4_caitlin: {
    id: 'bw1_e4_caitlin',
    displayName: 'Caitlin',
    kicker: 'ELITE FOUR · PSYCHIC CHAMBER',
    location: 'Pokemon League (Lower-Left Chamber)',
    badgeName: 'Psychic Chamber',
    typeLabel: 'Psychic',
    gymAccent: 'psychic',
    trainerSlug: 'caitlin',
    rewardText: 'Audinite · 1/4 League Seal',
    quote: 'Do not bore me with clumsy tactics. Show me elegance worthy of waking me from sleep.',
    storyDeck:
      'Caitlin runs bulky Special offense at Cap Lv 55: Leftovers Musharna, Life Orb Magic Guard Reuniclus, Flame Orb Sigilyph, Choice Specs Gothitelle (Shadow Tag trap!), and Lv 56 Mega Audino (Normal/Fairy wall with Calm Mind and Dazzling Gleam).',
    arenaBrief: 'Step onto the floating bedchamber dais to wake Caitlin for battle.',
    dossierLore:
      'Caitlin awards Audinite. Her biggest danger is Choice Specs Gothitelle trapping a weakened Fighting/Poison mon, followed by Mega Audino walling pure Dark sweepers.',
    gymPuzzleNote:
      'Pair your Dark/Ghost sweeper with a Steel or Poison attacker so Mega Audino’s Fairy typing cannot stall you out.',
    plans: [
      {
        title: 'Dark/Ghost Sweeper + Steel Anchor for Mega Audino',
        tag: '3 PICKS',
        prep: 'Bring a Dark or Bug attacker for Musharna/Reuniclus/Gothitelle and a Steel attacker specifically for Mega Audino.',
        gameplan:
          'Never stay in with a mon trapped by Gothitelle unless you can threaten a 2HKO with Crunch/Shadow Ball/U-turn (U-turn escapes Shadow Tag!). Once Mega Audino drops in, switch straight to Excadrill, Bisharp, or Magnezone and blast it with Steel STAB.',
        counters: [
          {
            species: 'Bisharp',
            ability: 'Defiant',
            location: 'Route 9 / Victory Road · Lv 38-46',
            moves: ['Iron Head', 'Night Slash', 'Sucker Punch'],
            role: 'Immune to Psychic STAB and hits both Caitlin’s Psychics AND Fairy-type Mega Audino super-effectively!',
          },
          {
            species: 'Volcarona',
            ability: 'Flame Body',
            location: 'Relic Castle Mid/Deep (Larvesta) · Lv 30+',
            moves: ['Quiver Dance', 'Bug Buzz', 'Flamethrower'],
            role: 'Sets up Quiver Dance on Musharna and sweeps every Psychic on her squad.',
          },
          {
            species: 'Weavile',
            ability: 'Pressure',
            location: 'Twist Mountain / Cold Storage (Sneasel) · Lv 22-35',
            moves: ['Night Slash', 'Ice Punch', 'Knock Off'],
            role: 'Outspeeds Sigilyph and Gothitelle and strips Leftovers/Choice Specs with Knock Off.',
          },
        ],
      },
    ],
  },
  bw1_climax_n: {
    id: 'bw1_climax_n',
    displayName: 'King N',
    kicker: "ACT I CLIMAX · N'S CASTLE",
    location: "N's Castle Throne Room",
    badgeName: 'Castle Climax',
    typeLabel: 'Dragon / Legend',
    gymAccent: 'champion',
    trainerSlug: 'n',
    rewardText: 'Full Party Heal · Reshiram Bond · Faces Ghetsis Next',
    quote: 'You have chosen your truth, and I have chosen my ideal. Let our Dragons decide Unova’s future!',
    storyDeck:
      'After the Elite Four, your Cap jumps to Lv 58 as N’s Castle rises beneath the League. N fields his iconic six-Pokemon climax roster: Focus Sash Carracosta, Flying Gem Archeops, Choice Specs Vanilluxe, Air Balloon Klinklang, Life Orb Zoroark (disguised via Illusion!), and Lv 58 Zekrom.',
    arenaBrief:
      'Before confronting N, talk to the friendly Plasma Grunt in the castle hallway to heal or access your PC. Your Light Stone awakens Lv 50 Reshiram right before the clash!',
    dossierLore:
      'Reshiram joins you in the throne room. N heals your party after the battle, so you can face Ghetsis at full strength. You can still meet Zekrom at Dragonspiral Tower.',
    gymPuzzleNote:
      'Watch N’s team order: Zoroark enters disguised as his last healthy slot (often Klinklang or Zekrom), so test suspicious entries with Fighting or Bug moves!',
    plans: [
      {
        title: 'Ground/Fighting Core + Illusion Check',
        tag: '3 PICKS',
        prep: 'You can add newly caught Lv 50 Reshiram directly to your party or stick with your Cap Lv 58 squad. Bring Ground and Fighting coverage.',
        gameplan:
          'Break Carracosta’s Focus Sash with Grass/Fighting, knock Archeops out before Acrobatics lands, and crush Vanilluxe and Air Balloon Klinklang with Fighting/Fire moves. Keep a bulky Ground or Fairy check healthy to absorb Lv 58 Zekrom’s Fusion Bolt.',
        counters: [
          {
            species: 'Excadrill',
            ability: 'Mold Breaker',
            location: 'Chargestone / Twist Mtn / Victory Road · Lv 25-46',
            moves: ['Earthquake', 'Rock Slide', 'Iron Head'],
            role: 'Resists Electric/Dragon from Zekrom, pops Klinklang after its Balloon breaks, and drops Vanilluxe and Archeops.',
          },
          {
            species: 'Conkeldurr',
            ability: 'Guts',
            location: 'Twist Mountain / Pinwheel · Lv 12-35',
            moves: ['Drain Punch', 'Mach Punch', 'Stone Edge'],
            role: 'Destroys Carracosta, Vanilluxe, Klinklang, and disguised Zoroark.',
          },
          {
            species: 'Reshiram',
            ability: 'Turboblaze',
            location: "N's Castle Throne Room Story Capture · Lv 50",
            moves: ['Fusion Flare', 'Dragon Breath', 'Extrasensory'],
            role: 'Your story-bound Dragon melts Klinklang and Vanilluxe and goes toe-to-toe with Zekrom.',
          },
        ],
      },
    ],
  },
  bw1_climax_ghetsis: {
    id: 'bw1_climax_ghetsis',
    displayName: 'Ghetsis',
    kicker: 'ACT I FINAL BOSS · TEAM PLASMA',
    location: "N's Castle Throne Room",
    badgeName: 'N’s Castle',
    typeLabel: 'Dark / Mixed',
    gymAccent: 'dark',
    trainerSlug: 'ghetsis',
    rewardText: 'Tyranitarite · Credits · Level Cap 75',
    quote: 'You meddling child! I am perfection! I alone will rule Unova with absolute power!',
    storyDeck:
      'Ghetsis steps over N immediately after the Throne Room clash (N heals you first) with one of the toughest final-boss teams in the trilogy. Leftovers Cofagrigus burns physical leads, Choice Band Bouffalant nukes switches, Sitrus Berry Seismitoad checks Fire/Electric, Focus Sash Bisharp threatens Sucker Punch, Expert Belt Eelektross carries zero weaknesses, and Lv 59 Mega Tyranitar unleashes Sand Stream devastation.',
    arenaBrief:
      'No trip back to the Pokemon Center between N and Ghetsis, though N restores your HP and PP completely right before Ghetsis attacks.',
    dossierLore:
      'Ghetsis saves Lv 59 Mega Tyranitar for last. Beat him to earn Tyranitarite and raise the level cap to 75. You can explore eastern Unova until you choose to rest at home in Nuvema Town.',
    gymPuzzleNote:
      'Mega Tyranitar is 4x weak to Fighting! Keep your Fighting breaker healthy and unburned past Cofagrigus so you can one-shot Mega Tyranitar before Dragon Dance or Sand boosts get rolling.',
    plans: [
      {
        title: 'Preserve Your Fighting Breaker for Mega Tyranitar',
        tag: '3 PICKS',
        prep: 'Do NOT lead your Fighting attacker into Cofagrigus (Will-O-Wisp + Protect + Toxic stalls physical leads). Lead a Special attacker instead.',
        gameplan:
          'Dispatch Cofagrigus with Dark/Ghost Special attacks, lure Bouffalant into a Steel/Ghost resist, nuke Seismitoad with a 4x Grass move, and bring your fresh Fighting ace cleanly onto Bisharp and Lv 59 Mega Tyranitar for decisive 4x KOs.',
        counters: [
          {
            species: 'Mienshao',
            ability: 'Regenerator',
            location: 'Dragonspiral Tower / Victory Road · Lv 38-46',
            moves: ['Fake Out', 'Drain Punch', 'U-turn'],
            role: 'Strips Bisharp’s Focus Sash with Fake Out and obliterates both Bisharp and Mega Tyranitar with 4x Fighting STAB.',
          },
          {
            species: 'Hydreigon',
            ability: 'Levitate',
            location: 'Victory Road (Deino/Zweilous) · Lv 42-48',
            moves: ['Dark Pulse', 'Dragon Pulse', 'Surf'],
            role: 'Smears Cofagrigus without fearing Mummy/Burn and hits Eelektross hard with neutral Dragon STAB.',
          },
          {
            species: 'Ogerpon',
            ability: 'Defiant',
            location: 'Route 10 (Badge 8 Shrine) · Lv 48',
            moves: ['Horn Leech', 'Brick Break', 'Play Rough'],
            role: 'OHKOs 4x-weak Seismitoad, heals back chip damage, and punishes Mega Tyranitar with Grass/Fighting coverage.',
          },
        ],
      },
    ],
  },
};

export const VOL3_EXTRA_BOSS_META: Readonly<
  Record<
    string,
    {
      readonly displayName: string;
      readonly kicker: string;
      readonly location: string;
      readonly trainerSlug: string;
      readonly gymAccent: string;
      readonly quote: string;
      readonly tip: string;
      readonly winCondition?: string;
    }
  >
> = {
  bw1_bianca_nuvema: {
    winCondition: 'Use Tackle',
    displayName: 'Bianca',
    kicker: 'RIVAL CLASH · NUVEMA TOWN',
    location: 'Your bedroom · First battle',
    trainerSlug: 'bianca',
    gymAccent: 'normal',
    quote: '',
    tip: 'Your starter knows Tackle. Use it right away. Bianca’s partner has no Water, Grass, or Fire attack yet, so the type matchup won’t decide this fight.',
  },
  bw1_cheren_nuvema: {
    winCondition: 'Use Tackle',
    displayName: 'Cheren',
    kicker: 'RIVAL CLASH · NUVEMA TOWN',
    location: 'Your bedroom · Second battle',
    trainerSlug: 'cheren',
    gymAccent: 'normal',
    quote: '',
    tip: 'Start with Tackle again. Cheren picked the starter that counters yours, but its only damaging move here is Tackle. After the battle, go downstairs to see Mom.',
  },
  bw1_bianca_r2: {
    winCondition: 'Switch after Yawn',
    displayName: 'Bianca',
    kicker: 'RIVAL CLASH · ROUTE 2',
    location: 'North exit to Striaton City',
    trainerSlug: 'bianca',
    gymAccent: 'normal',
    quote: '',
    tip: 'If Lillipup uses Yawn, switch out before your lead falls asleep. Save your starter’s elemental attack for Bianca’s second Pokémon.',
  },
  bw1_cheren_school: {
    winCondition: 'Protect your starter',
    displayName: 'Cheren',
    kicker: 'RIVAL CLASH · STRIATON CITY',
    location: 'Trainers’ School',
    trainerSlug: 'cheren',
    gymAccent: 'normal',
    quote: '',
    tip: 'Lead with a second catch to avoid the bad matchup against Cheren’s starter. Its Oran Berry restores 10 HP. Leave enough health for Purrloin, whose Lick can paralyze you.',
  },
  bw1_cheren_r3: {
    winCondition: 'Lead with your monkey',
    displayName: 'Cheren',
    kicker: 'RIVAL CLASH · ROUTE 3',
    location: 'West of Striaton City',
    trainerSlug: 'cheren',
    gymAccent: 'normal',
    quote: '',
    tip: 'Lead with your Dreamyard monkey to counter Cheren’s starter. Keep a second attacker healthy for Purrloin. Snarl lowers Special Attack, so physical moves work well here.',
  },
  bw1_n_accumula: {
    displayName: 'N',
    kicker: 'RIVAL CLASH · ACCUMULA TOWN',
    location: 'Accumula Town Plaza',
    trainerSlug: 'n',
    gymAccent: 'dark',
    quote: 'Your Pokemon... just now, it was saying something!',
    tip: 'Purrloin holds an Oran Berry at Lv 7; hit it twice with STAB attacks and keep a Potion handy if Growl slows you down.',
  },
  bw1_n_nacrene: {
    displayName: 'N',
    kicker: 'RIVAL CLASH · NACRENE CITY',
    location: 'Nacrene Museum Courtyard',
    trainerSlug: 'n',
    gymAccent: 'fighting',
    quote: 'I want to see how strongly your Pokemon trust you before you challenge the Gym.',
    tip: 'Pidove, Tympole, and Oran Berry Timburr sit right outside the Museum. A Grass or Flying lead clears Tympole and Timburr cleanly.',
  },
  bw1_bianca_r4: {
    displayName: 'Bianca',
    kicker: 'RIVAL CLASH · ROUTE 4',
    location: 'Route 4 South Gate',
    trainerSlug: 'bianca',
    gymAccent: 'normal',
    quote: 'Hey! Let’s see how much stronger our teams got in Castelia!',
    tip: 'Bianca’s Munna carries a Sitrus Berry; bring Bite/Crunch or Bug STAB so it cannot stall with Yawn.',
  },
  bw1_cheren_r4: {
    displayName: 'Cheren',
    kicker: 'RIVAL CLASH · ROUTE 4',
    location: 'Route 4 Construction Site',
    trainerSlug: 'cheren',
    gymAccent: 'fire',
    quote: 'Badges alone don’t prove strength. Show me what your team can really do.',
    tip: 'Cheren fields four Pokemon including a matching elemental monkey and Sitrus Berry Lv 22 starter. Heal right after Bianca before walking north.',
  },
  bw1_n_nimbasa: {
    displayName: 'N',
    kicker: 'PLASMA KING · NIMBASA PARK',
    location: 'Nimbasa Amusement Park Ferris Wheel',
    trainerSlug: 'n',
    gymAccent: 'psychic',
    quote: 'Let us ride the Ferris wheel. There is something you must know about Team Plasma.',
    tip: 'Watch out for Sitrus Berry Sigilyph and Eviolite Scraggy; Electric, Rock, or Ice attacks clean up Sigilyph before it snowballs.',
  },
  bw1_cheren_r5: {
    displayName: 'Cheren',
    kicker: 'RIVAL CLASH · ROUTE 5',
    location: 'Route 5 East Plaza',
    trainerSlug: 'cheren',
    gymAccent: 'normal',
    quote: 'I still need to know what true strength means. Battle me here!',
    tip: 'Cheren’s starter now holds an Expert Belt and Herdier packs Sitrus Berry; bring Fighting coverage for Liepard and Herdier.',
  },
  bw1_bianca_driftveil: {
    displayName: 'Bianca',
    kicker: 'RIVAL CLASH · ROUTE 6 GATE',
    location: 'Driftveil West Exit (Route 6)',
    trainerSlug: 'bianca',
    gymAccent: 'fighting',
    quote: 'Before you head into Chargestone Cave, let’s have one more battle! I brought a present!',
    tip: 'Mienshao (Expert Belt) and Leftovers Musharna are real threats at Lv 29-30. Winning earns HM02 Fly.',
  },
  bw1_n_chargestone: {
    displayName: 'N',
    kicker: 'PLASMA KING · CHARGESTONE CAVE',
    location: 'Chargestone Cave B2F Exit',
    trainerSlug: 'n',
    gymAccent: 'steel',
    quote: 'My friends here in the cave are angry at being forced into Poke Balls. Hear them out!',
    tip: 'Ground and Fire moves shred N’s entire magnetic cave team (Boldore, Focus Sash Joltik, Rocky Helmet Ferroseed, Klang).',
  },
  bw1_cheren_twist: {
    displayName: 'Cheren',
    kicker: 'RIVAL CLASH · TWIST MOUNTAIN',
    location: 'Twist Mountain South Gate',
    trainerSlug: 'cheren',
    gymAccent: 'dragon',
    quote: 'Alder asked me what I will do after becoming Champion. First, I need to beat you.',
    tip: 'Cheren debuts Yache Berry Haxorus (Lv 37) alongside his fully evolved Lv 38 starter. Fairy or Steel walls stop Haxorus cold.',
  },
  bw1_bianca_r8: {
    displayName: 'Bianca',
    kicker: 'RIVAL CLASH · ROUTE 8',
    location: 'Route 8 Eastern Exit',
    trainerSlug: 'bianca',
    gymAccent: 'ghost',
    quote: 'I figured out my own path! Still, I want to battle you with everything I’ve learned.',
    tip: 'Bianca’s five-Pokemon squad adds Expert Belt Chandelure and Life Orb Mienshao. Dark and Ground coverage punish both.',
  },
  bw1_cheren_r10: {
    displayName: 'Cheren',
    kicker: 'FINAL RIVAL DUEL · ROUTE 10',
    location: 'Route 10 Badge Gate Approach',
    trainerSlug: 'cheren',
    gymAccent: 'rock',
    quote: 'Right past this road lies Victory Road. Give me your absolute best!',
    tip: 'Cheren brings Custap Berry Gigalith, Lum Berry Haxorus, and Life Orb starter (Lv 47). Keep a Water/Fighting answer ready.',
  },
  bw1_post_bianca: {
    displayName: 'Bianca',
    kicker: 'POSTGAME REMATCH · NUVEMA LAB',
    location: 'Professor Juniper’s Lab (Nuvema Town)',
    trainerSlug: 'bianca',
    gymAccent: 'water',
    quote: 'I’m Professor Juniper’s assistant now, and my team didn’t stop training either!',
    tip: 'Watch Choice Scarf Chandelure (Lv 65) and Life Orb Mienshao; bring a bulky Dark or Water check.',
  },
  bw1_post_cheren: {
    displayName: 'Cheren',
    kicker: 'POSTGAME REMATCH · VICTORY ROAD',
    location: 'Victory Road Summit Chamber',
    trainerSlug: 'cheren',
    gymAccent: 'dragon',
    quote: 'I’ve been waiting at the top of Victory Road. Let’s test our Cap 75 teams!',
    tip: 'Cheren fields a full six-Pokemon Cap 75 squad led by Focus Sash Liepard, Custap Gigalith, Lum Haxorus, and Life Orb Lv 68 starter.',
  },
  bw1_post_e4_rematch: {
    displayName: 'Elite Four',
    kicker: 'POSTGAME GAUNTLET · POKEMON LEAGUE',
    location: 'Unova Pokemon League (Cap 75)',
    trainerSlug: 'shauntal',
    gymAccent: 'champion',
    quote: 'Now that you have saved Unova, face the Elite Four at full six-Pokemon strength!',
    tip: 'All four Elite Four expand to six Pokemon (Lv 72-74) while keeping their Mega Evolutions (Mega Golurk, Mega Gallade, Mega Sharpedo, Mega Audino).',
  },
  bw1_post_alder: {
    displayName: 'Alder',
    kicker: 'TRUE CHAMPION · POKEMON LEAGUE',
    location: 'Unova League Champion Chamber',
    trainerSlug: 'alder',
    gymAccent: 'bug',
    quote: 'Travel with your Pokemon, cherish them, and show this old Champion everything you have!',
    tip: 'Alder leads with Focus Sash Accelgor and Choice Band Bouffalant before culminating in Lv 76 Lum Berry Volcarona. Rock Slide/Stone Edge deletes Accelgor and Volcarona.',
  },
  bw1_post_cynthia: {
    displayName: 'Cynthia',
    kicker: 'SUPERBOSS · UNDELLA VILLA',
    location: 'Undella Town Vacation Villa',
    trainerSlug: 'cynthia',
    gymAccent: 'champion',
    quote: 'I heard a remarkable Trainer defeated Team Plasma. Shall we see how bright your bond burns?',
    tip: 'Cynthia fields Leftovers Spiritomb, Assault Vest Eelektross, Flame Orb Marvel Scale Milotic, Choice Scarf Braviary, Life Orb Lucario, and Lv 76 Yache Berry Garchomp. Bring Fairy + Ice + Electric answers.',
  },
  bw1_post_morimoto: {
    displayName: 'Morimoto',
    kicker: 'SUPERBOSS · CASTELIA HQ',
    location: 'Game Freak HQ 22F (Castelia City)',
    trainerSlug: 'veteran-m',
    gymAccent: 'electric',
    quote: 'Welcome to Game Freak! Ready to test your Cap 75 squad against all three elemental monkeys?',
    tip: 'Morimoto pairs Focus Sash Liepard with all three fully evolved elemental monkeys (Life Orb Simipour, Choice Specs Simisear, Sash Simisage), Swoobat, and Lv 76 Expert Belt Zebstrika.',
  },
};
