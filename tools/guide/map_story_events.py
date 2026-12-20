"""ROM-verified chronological registry of EVERY map Story Event pin across Chapters 1-13.

Every `k == 'event'` pin on every map in the guide MUST match an entry here.
Each zone's list is ordered in EXACT chronological player-experience order (re-numbered E1, E2, ...).
- `drop_matches`: duplicate trigger/NPC ghost pins for the exact same battle to remove cleanly.
- Each entry specifies either:
  * `link_to`: existing DOM id in the walkthrough (e.g. `sd-tr-161`, `mb-tr-203`, `boss-red`) —
    clicking the map pin jumps straight to that card (and stamps its `[E#]` badge onto it!), OR
  * `beat`: a woven Story Event Beat card rendered directly into the walkthrough via `_weave_story_beats()`
    at the exact chronological position (`ch`, `placement`, `zid`, `after_stage`, `after_boss`, `order`),
    optionally embedding live trainer team cards (`tids`) for minor scripted battles!
"""
from __future__ import annotations

# Duplicate trigger/NPC battle pins to drop cleanly before re-numbering E1..En
DROP_DUPLICATE_EVENT_PINS: dict[int, list[tuple[str, str]]] = {
    # (label_contains, sub_contains) -> drop the redundant NPC spawn / duplicate trigger copy
    427:  [('Battle: Hugh', 'Tepig')],                  # Keep Lookout Event Battle: Hugh (17.2, 15.3)
    96:   [('Battle: Rood', 'Swoobat')],                # Keep Event Battle: Rood (33.4, 15.6)
    339:  [('Battle: School Kid Alberta', 'Gimmighoul')],  # Keep Event Battle: School Kid Alberta
    120:  [('Battle: Shadow Triad', 'Sneasler')],       # Keep East Exit Event Battle: Shadow Triad (84.1, 81.2)
    515:  [('Battle: Black Belt Rocky', 'Gigalith')],   # Keep Event Battle: Black Belt Rocky
    324:  [('Event Battle: Team Skull Grunt', 'Scrafty')],  # Keep single unified Wellspring Cave Team Skull ambush (handled by keep_first)
    1182: [('Battle: Team Rocket Grunt', 'Muk')],      # Keep Event Battle: Team Rocket Grunt
    552:  [('Full Party Healer', 'Team Plasma'), ('Story Event', 'This is the place')],
    517:  [('Story Event', 'mysterious presence')],
}

# Canonical chronological map event specs per Zone ID (ordered E1, E2, E3, ... as experienced in-game!)
MAP_EVENT_SPECS: dict[int, list[dict]] = {
    # =========================================================================
    # CHAPTER 1 — ASPERTIA CITY, ROUTE 19, FLOCCESY TOWN & RANCH
    # =========================================================================
    427: [
        {
            'match': ('Hugh', ''),
            'label': 'Rival Hugh #1 (Lookout)',
            'sub': 'First Rival Battle right after choosing your starter from Bianca.',
            'link_to': 'sd-tr-161',
        },
    ],
    # Aspertia Gym Lobby (Trainers’ School classroom) — modal interior map
    436: [
        {
            'match': ('Shauna', ''),
            'label': 'Kalos Trio Cameo (Shauna / Tierno)',
            'sub': 'Classroom multi-battle before Cheren’s courtyard — jump to the Kalos Trio card.',
            'link_to': 'mb-tr-821',
        },
    ],
    437: [
        {
            'match': ('DexNav', 'Bianca'),
            'label': 'Bianca’s Catching Tutorial & DexNav',
            'sub': 'Bianca demonstrates catching wild Pokémon and unlocks the DexNav.',
            'beat': {
                'ch': 'ch-1', 'placement': 'area', 'zid': 437, 'after_stage': '1.2', 'order': 10,
                'badge': 'STORY EVENT · ROUTE 19', 'title': 'Bianca’s Catching Tutorial & DexNav Unlock',
                'body': 'As soon as you step onto **Route 19** from Aspertia City, **Bianca** waves you into the tall grass, demonstrates how to weaken and catch a wild Pokémon, and activates your **DexNav** radar so you can track species, Egg Moves, and Hidden Abilities right from the first route.',
                'reward': '🎁 Unlocks: DexNav Radar',
            },
        },
        {
            'match': ('Story Event', 'You there, Trainer'),
            'label': 'Alder Jumps the Ledge (Route 19)',
            'sub': 'Former Champion Alder introduces himself and invites you to Floccesy Town.',
            'beat': {
                'ch': 'ch-1', 'placement': 'area', 'zid': 437, 'after_stage': '1.2', 'order': 25,
                'badge': 'STORY EVENT · ROUTE 19', 'title': 'Meeting Former Champion Alder',
                'body': 'At the eastern hill of **Route 19**, **Alder** leaps straight down from the cliff ledge to greet you. Impressed by your starter, he offers to train you personally and tells you to follow him east into **Floccesy Town**.',
                'reward': '🧭 Next Destination: Floccesy Town',
            },
        },
        {
            'match': ('Oran Berry', 'Oran Berry'),
            'label': 'Alder’s Return Gift — Oran Berries',
            'sub': 'On your return south toward Aspertia Gym, Alder teaches held Berries & gives Oran Berries.',
            'beat': {
                'ch': 'ch-1', 'placement': 'area', 'zid': 0, 'after_stage': '1.4', 'order': 35,
                'badge': 'RETURN CUTSCENE · ROUTE 19', 'title': 'Alder’s Held-Item Lesson — Oran Berries',
                'body': 'As you head back south through **Route 19** after training at Alder’s House to challenge **Cheren’s Aspertia Gym**, **Alder** intercepts you by the eastern grass, explains how held Berries auto-heal in battle, and hands you **Oran Berries** to equip before the Basic Badge trial.',
                'reward': '🎁 Gift: Oran Berries',
            },
        },
    ],
    439: [
        {
            'match': ('Story Event', "Oh, that's right"),
            'label': 'Alder Welcomes You to Floccesy Town',
            'sub': 'Alder points out the Pokémon Center and leads you toward his house.',
            'beat': {
                'ch': 'ch-1', 'placement': 'area', 'zid': 439, 'order': 10,
                'badge': 'STORY EVENT · FLOCCESY TOWN', 'title': 'Alder’s Welcome to Floccesy Town',
                'body': 'Stepping into **Floccesy Town**, **Alder** checks on your Pokémon’s health, points out the local Pokémon Center, and invites you north to his house to begin your training.',
            },
        },
        {
            'match': ('Story Event', 'Shall we start training'),
            'label': 'Alder Spots Hugh’s Extra Town Map',
            'sub': 'Alder sends you north to Route 20 & Floccesy Ranch to deliver Hugh’s Town Map first.',
            'beat': {
                'ch': 'ch-1', 'placement': 'area', 'zid': 439, 'order': 20,
                'badge': 'STORY EVENT · FLOCCESY TOWN', 'title': 'Delivering the Second Town Map to Hugh',
                'body': 'Outside **Alder’s House**, Alder notices you are still carrying a spare **Town Map** from Hugh’s sister. He tells you Hugh headed north to train along **Route 20** and **Floccesy Ranch**, and asks you to deliver the map before returning to spar.',
                'reward': '🧭 Objective: Find Hugh at Floccesy Ranch',
            },
        },
        {
            'match': ('Story Event', 'Bianca: Heeey'),
            'label': 'Bianca Installs the Pokédex Habitat List',
            'sub': 'After Floccesy Ranch & Alder’s House, Bianca upgrades your Pokédex with the Habitat List.',
            'beat': {
                'ch': 'ch-1', 'placement': 'area', 'zid': 0, 'after_stage': '1.4', 'order': 25,
                'badge': 'STORY EVENT · FLOCCESY TOWN', 'title': 'Bianca’s Pokédex Habitat List Upgrade',
                'body': 'After finishing **Floccesy Ranch** and **Alder’s House** (right as you receive the **Medal Box** and prepare to return to Aspertia), **Bianca** catches up with you on the northeast road of Floccesy Town and installs the **Habitat List** into your Pokédex so you can inspect wild species per route.',
                'reward': '🎁 Upgrade: Pokédex Habitat List',
            },
        },
    ],
    446: [
        {
            'match': ('Hiker Jerome Roadblock', ''),
            'label': 'Hiker Jerome’s Eastern Roadblock',
            'sub': 'Blocks the eastern bridge toward Virbank City until you earn the Basic Badge.',
            'beat': {
                'ch': 'ch-1', 'placement': 'area', 'zid': 446, 'order': 10,
                'badge': 'ROADBLOCK · ROUTE 20 WEST', 'title': 'Hiker Jerome Blocks the Eastern Bridge',
                'body': 'A towering **Hiker (Jerome)** stands on the eastern ridge of **Route 20**, refusing to let any Trainer cross toward Virbank City until they prove themselves by winning **Cheren’s Basic Badge** at Aspertia City Gym. Head north into **Floccesy Ranch** instead.',
                'reward': '🔒 Unlocks After: Basic Badge (Ch. 2)',
            },
        },
    ],
    445: [
        {
            'match': ('Hugh', 'Scraggy'),
            'label': 'Rival Hugh #2 (Floccesy Ranch)',
            'sub': 'Deliver the Town Map and battle Hugh’s Lv 8 team before searching for Herdier.',
            'link_to': 'sd-tr-166',
        },
        {
            'match': ('Parlyz Heal', 'share something good'),
            'label': 'Searching for Herdier & Hugh’s Parlyz Heal',
            'sub': 'Hugh gives you a Parlyz Heal right as the missing Herdier barks in the woods.',
            'beat': {
                'ch': 'ch-1', 'placement': 'area', 'zid': 445, 'order': 15,
                'badge': 'STORY EVENT · FLOCCESY RANCH', 'title': 'Searching the Woods & Hugh’s Parlyz Heal',
                'body': 'After your rival battle, the **Ranch Owners** ask you and **Hugh** to help track down their missing **Herdier**. Deeper in the northern pasture, Hugh shares a **Parlyz Heal** with you right as a frantic bark echoes from the wooded clearing to the northeast.',
                'reward': '🎁 Gift: Parlyz Heal',
            },
        },
        {
            'match': ('TM21', 'Herdier'),
            'label': 'Team Plasma Corners Herdier (TM21 Frustration)',
            'sub': 'Corner the Neo Team Plasma Grunt harassing Herdier to receive TM21 Frustration.',
            'beat': {
                'ch': 'ch-1', 'placement': 'area', 'zid': 445, 'order': 18,
                'badge': 'STORY EVENT · FLOCCESY RANCH', 'title': 'Confronting the Team Plasma Grunt & Rescuing Herdier',
                'body': 'In the northeast clearing of **Floccesy Ranch**, you catch a **Neo Team Plasma Grunt** trying to steal the Ranch Owner’s **Herdier**. Rattled by Hugh’s fury and Herdier’s barking, the grunt flings **TM21 Frustration** at you and flees—your first brush with Team Plasma’s resurgence.',
                'reward': '🎁 Reward: TM21 Frustration',
            },
        },
        {
            'match': ('Healer', 'found Herdier'),
            'label': 'Ranch Entrance Full Party Healer',
            'sub': 'Talk to the Ranch Owner’s wife right after your Hugh battle—and permanently after the rescue—for free full HP & PP heals.',
            'beat': {
                'ch': 'ch-1', 'placement': 'area', 'zid': 445, 'order': 25,
                'badge': 'HEALING SERVICE · FLOCCESY RANCH', 'title': 'Free Full Party Healer',
                'body': 'The **Ranch Owner’s wife** by the southern gate heals your full party for free immediately after your **Hugh** battle and stays available permanently after you rescue **Herdier** (just talk to her once more after her one-time congratulations line)—making **Floccesy Ranch** an effortless grinding spot for **Riolu**, **Mareep**, and **Azurill** before Cheren.',
                'reward': '💚 Service: Unlimited Free Healing',
            },
        },
    ],

    # =========================================================================
    # CHAPTER 2 — ROUTE 20 EAST, VIRBANK CITY & COMPLEX
    # =========================================================================
    44602: [
        {
            'match': ('Hiker Jerome', 'Geodude'),
            'label': 'Event Battle: Hiker Jerome',
            'sub': 'Now that you hold the Basic Badge, Jerome tests you and opens Route 20 East.',
            'beat': {
                'ch': 'ch-2', 'placement': 'area', 'zid': 44602, 'order': 10,
                'badge': 'EVENT BATTLE · ROUTE 20 EAST', 'title': 'Hiker Jerome Opens the Eastern Road',
                'body': 'Seeing **Cheren’s Basic Badge** on your case, **Hiker Jerome** challenges you to a friendly test battle with his **Geodude** and **Riolu** before clearing the path east toward **Virbank City**.',
                'tids': [206],
                'reward': '🔓 Opens: Route 20 East → Virbank City',
            },
        },
        {
            'match': ('Pecha Berry', 'Pecha Berry'),
            'label': 'Cheren’s Dark Grass Tutorial & Pecha Berries',
            'sub': 'Cheren explains double wild encounters in dark grass and gifts Pecha Berries.',
            'beat': {
                'ch': 'ch-2', 'placement': 'area', 'zid': 44602, 'order': 20,
                'badge': 'STORY EVENT · ROUTE 20 EAST', 'title': 'Cheren’s Dark Grass Tutorial & Pecha Berries',
                'body': 'Halfway across **Route 20 East**, **Cheren** meets up with you and **Hugh** beside the dark grass patch. He explains that dark grass can trigger wild Double Battles against higher-level Pokémon and hands you **Pecha Berries**—essential cure items ahead of **Roxie’s Poison Gym**.',
                'reward': '🎁 Gift: Pecha Berries (Poison Cure)',
            },
        },
        {
            'match': ('Team Plasma Grunt', 'Purrloin'),
            'label': 'Post-Gym Chase: Fleeing Team Plasma Grunt',
            'sub': 'After Virbank Harbor, corner the fleeing Grunt here to finish the HM01 Cut chase.',
            'link_to': 'mb-tr-763',
        },
    ],
    448: [
        {
            'match': ('Story Event', 'Xtransceiver is ringing'),
            'label': 'Arrival Xtransceiver Call from Mom',
            'sub': 'Your Xtransceiver rings as you arrive in Virbank City from Route 20.',
            'beat': {
                'ch': 'ch-2', 'placement': 'area', 'zid': 448, 'order': 5,
                'badge': 'STORY EVENT · VIRBANK CITY', 'title': 'Arrival Xtransceiver Call from Mom',
                'body': 'The moment you cross into **Virbank City** from Route 20, your **Xtransceiver** rings. **Mom** checks in on your first Gym Badge progress and encourages you to explore the port city and its industrial complex.',
            },
        },
        {
            'match': ('Story Event', "don't try to stop me"),
            'label': 'Roxie & Her Ferry-Captain Dad Argue',
            'sub': 'Roxie scolds her captain dad for ditching the Castelia ferry to audition at Pokéstar Studios.',
            'beat': {
                'ch': 'ch-2', 'placement': 'area', 'zid': 448, 'order': 10,
                'badge': 'STORY EVENT · VIRBANK CITY', 'title': 'Roxie & Her Captain Father Argue',
                'body': 'In central **Virbank City**, you stumble onto Gym Leader **Roxie** arguing with her father, the Castelia ferry captain, who is determined to chase movie stardom at **Pokéstar Studios** instead of sailing his ship. Exasperated, Roxie storms off to her underground **Virbank Gym** while her dad heads north for auditions.',
                'reward': '🧭 Next: Train at Virbank Complex → Virbank Gym',
            },
        },
        {
            'match': ('Story Event', 'Pokéstar Studios'),
            'label': 'Pokéstar Studios Opens (Post-Gym)',
            'sub': 'Blocked during auditions before Roxie; opens right after winning the Toxic Badge.',
            'beat': {
                'ch': 'ch-2', 'placement': 'post_gym', 'zid': 448, 'after_stage': '2.4', 'order': 5,
                'badge': 'POST-GYM STORY EVENT · VIRBANK CITY', 'title': 'Pokéstar Studios Invitation & Debut Film',
                'body': 'Closed while auditions are underway before the Gym, the **North Gate to Pokéstar Studios** opens immediately after you win **Roxie’s Toxic Badge**. A studio scout escorts you inside to watch Roxie’s father’s sci-fi debut, film your own short feature, battle visiting Sinnoh Coordinator **Dawn**, and claim your **Gift Partner Pikachu**.',
                'reward': '🎬 Unlocks: Pokéstar Studios, Dawn & Gift Partner Pikachu',
            },
        },
        {
            'match': ('Story Event', 'are you guys Team Plasma'),
            'label': 'Team Plasma Harbor Confrontation (Post-Gym)',
            'sub': 'Roxie & Hugh confront Neo Team Plasma at Virbank Docks after Pokéstar Studios.',
            'link_to': 'mb-tr-690',
        },
    ],
    457: [
        {
            'match': ('Worker Isaac', ''),
            'label': 'Foreman’s Quest #1: Worker Isaac',
            'sub': 'First of the 3 Workers for the Virbank Complex Foreman’s TM94 Rock Smash quest.',
            'link_to': 'mb-tr-203',
        },
        {
            'match': ('Worker Mitchell', ''),
            'label': 'Foreman’s Quest #2: Worker Mitchell',
            'sub': 'Second of the 3 Workers in Virbank Complex (Inner).',
            'link_to': 'mb-tr-203',
        },
        {
            'match': ('Worker Nathan', ''),
            'label': 'Foreman’s Quest #3: Worker Nathan',
            'sub': 'Final Worker for the Foreman’s quest — return to Foreman for TM94 Rock Smash.',
            'link_to': 'mb-tr-203',
        },
    ],

    # =========================================================================
    # CHAPTER 3 — CASTELIA SEWERS & ROUTE 4 SOUTH
    # =========================================================================
    495: [
        {
            'match': ('Blocker NPC', 'Castelia Park'),
            'label': 'Castelia Park Stairs Blocked (With Hugh)',
            'sub': 'NPC blocks Castelia Park stairs while paired with Hugh until Team Plasma is beaten.',
            'beat': {
                'ch': 'ch-3', 'placement': 'area', 'zid': 495, 'order': 8,
                'badge': 'ROADBLOCK · CASTELIA SEWERS', 'title': 'Castelia Park Stairs Blocked Until Team Plasma Is Cleared',
                'body': 'While **Hugh** is paired with you as your tag healer inside **Castelia Sewers**, a researcher blocks the northeastern staircase up to **Castelia Park**. Defeat the **Neo Team Plasma Grunts** at `E2` first—the NPC immediately steps aside so you can catch early **Eevee**, **Skitty**, and **Cottonee** before Burgh.',
                'reward': '🔓 Clears Immediately After: Sewer Team Plasma Battle',
            },
        },
        {
            'match': ('Team Plasma Double Battle', ''),
            'label': 'Team Plasma Double Battle & Colress Debut (HM04)',
            'sub': 'Tag-battle Neo Team Plasma with Hugh, earn HM04 Strength, and meet Burgh & Colress.',
            'link_to': 'sd-tr-342',
        },
    ],
    32601: [
        {
            'match': ('Crustle Roadblock', ''),
            'label': 'Sleeping Crustle Block Route 4 North',
            'sub': 'Sleeping Crustle block the highway until you defeat Burgh and meet Colress in Ch. 4.',
            'beat': {
                'ch': 'ch-3', 'placement': 'area', 'zid': 32601, 'order': 10,
                'badge': 'ROADBLOCK · ROUTE 4 SOUTH', 'title': 'Sleeping Crustle Block the Northern Highway',
                'body': 'Several sleeping **Crustle** sprawl across the northern end of **Route 4 — South**, preventing passage toward Desert Resort and Nimbasa City. Clear the 4 Lv 19 beach trainers and grab **Mystic Water** now, then defeat **Burgh** for the Insect Badge so **Colress** wakes them in **Chapter 4**.',
                'reward': '🔒 Unlocks After: Insect Badge (Ch. 4 Colress Event)',
            },
        },
    ],

    # =========================================================================
    # CHAPTER 4 — NIMBASA CITY & AMUSEMENT PARK
    # =========================================================================
    62: [
        {
            'match': ('Pop Star Costume', 'Wait up'),
            'label': 'Hoenn Visitor May — Free Pop Star Costume!',
            'sub': 'May from Littleroot Town gifts the Pop Star Costume for Cosplay Pikachu.',
            'beat': {
                'ch': 'ch-4', 'placement': 'area', 'zid': 62, 'order': 15,
                'badge': 'HOENN CAMEO · NIMBASA CITY', 'title': 'May’s Gift — Pop Star Costume for Cosplay Pikachu',
                'body': 'Outside the **Pokémon Musical** in northern **Nimbasa City**, **May** from Littleroot Town (in Unova doing fieldwork for Professor Birch) runs up and hands you the **Pop Star Costume**. Use it from your Bag on your **Gift Partner/Cosplay Pikachu** (from Pokéstar Studios) to unlock its Electric/Fairy form and **Draining Kiss**!',
                'reward': '🎁 Gift: Pop Star Costume',
            },
        },
        {
            'match': ('Team Plasma Grunt', 'Linoone'),
            'label': 'Neo Team Plasma Grunt (Nimbasa)',
            'sub': 'Confront the Neo Team Plasma Grunt patrolling north Nimbasa.',
            'link_to': 'mb-tr-359',
        },
    ],
    64: [
        {
            'match': ('Leader Valerie', ''),
            'label': 'Kalos Gym Leader Valerie (Mawilite)',
            'sub': 'Optional cameo showdown inside the Old Nimbasa Gym for Mawilite & TM96.',
            'link_to': 'mb-tr-823',
        },
    ],

    # =========================================================================
    # CHAPTER 5 — ROUTE 5 & DRIFTVEIL CITY
    # =========================================================================
    329: [
        {
            'match': ('Musician Preston', ''),
            'label': 'Event Battle: Musician Preston',
            'sub': 'Guard battle along Route 5 with Loudred & Grotle.',
            'beat': {
                'ch': 'ch-5', 'placement': 'area', 'zid': 329, 'order': 8,
                'badge': 'EVENT BATTLE · ROUTE 5', 'title': 'Musician Preston Blocks the Busker’s Trail',
                'body': 'Halfway across **Route 5**, **Musician Preston** challenges passersby with his **Loudred** and **Grotle** before you reach Heartbreaker Charles and the Driftveil Drawbridge.',
                'tids': [256],
            },
        },
        {
            'match': ('Motorcyclist Charles', ''),
            'label': 'Heartbreaker Charles — Rotation/Triple Tutorial',
            'sub': 'Battle Charles on Route 5 to learn Rotation & Triple Battle mechanics.',
            'link_to': 'mb-tr-339',
        },
        {
            'match': ('HM02', 'wanting to give you'),
            'label': 'Bianca’s Hidden Grotto Tutorial & HM02 Fly',
            'sub': 'Bianca shows you your first Hidden Grotto and gifts HM02 Fly.',
            'beat': {
                'ch': 'ch-5', 'placement': 'area', 'zid': 329, 'order': 75,
                'badge': 'STORY EVENT · ROUTE 5', 'title': 'Bianca Introduces Hidden Grottos & Gifts HM02 Fly',
                'body': 'Near the northeastern trees of **Route 5**, **Bianca** flags you down, hands you **HM02 Fly** (usable immediately once you earn Clay’s Quake Badge), and walks you into your very first **Hidden Grotto**—introducing the recurring Hidden Ability Pokémon & rare item spots scattered across Unova.',
                'reward': '🎁 Gift: HM02 Fly · Unlocks Hidden Grottos',
            },
        },
    ],
    96: [
        {
            'match': ('Story Event', "C'mon"),
            'label': 'Neo vs. Ex-Team Plasma Argument',
            'sub': 'Neo Plasma harasses a reformed ex-Plasma member; Hugh intervenes and you are invited uphill.',
            'beat': {
                'ch': 'ch-5', 'placement': 'area', 'zid': 96, 'order': 5,
                'badge': 'STORY EVENT · DRIFTVEIL CITY', 'title': 'The Schism of Team Plasma — Old Plasma vs. Neo Plasma',
                'body': 'Arriving in **Driftveil City** from the Drawbridge, you witness a **Neo Team Plasma Grunt** bullying a reformed ex-Plasma member who refuses to steal Pokémon out of loyalty to N. **Hugh** bursts in and sends the Neo grunt packing; the ex-Plasma member reveals the two-year schism and invites you uphill to meet **Sage Rood**.',
                'reward': '🧭 Next: Visit Sage Rood’s House Uphill',
            },
        },
        {
            'match': ('Story Event', 'Twist Mountain'),
            'label': 'Twist Mountain Tunnel Closed (Postgame)',
            'sub': 'Workers explain the Driftveil–Twist Mountain shortcut is under construction until postgame.',
            'beat': {
                'ch': 'ch-5', 'placement': 'area', 'zid': 96, 'order': 8,
                'badge': 'ROADBLOCK · DRIFTVEIL CITY', 'title': 'Clay’s Twist Mountain Tunnel Under Construction',
                'body': 'At the northern excavation site of **Driftveil City**, miners explain that **Clay’s** shortcut tunnel into **Twist Mountain** is still being blasted out—it opens in **Chapter 10 (Postgame)** as **Clay Tunnel**, leading to Regirock/Regice/Registeel and Cyrus.',
                'reward': '🔒 Unlocks In: Chapter 10 (Postgame)',
            },
        },
        {
            'match': ('Rood', 'Swoobat'),
            'label': 'Sage Rood’s Test Battle (N’s Zorua)',
            'sub': 'Pass Sage Rood’s battle to enter the safehouse and receive N’s Zorua.',
            'link_to': 'sd-tr-346',
        },
        {
            'match': ('Motorcyclist Charles', ''),
            'label': 'Heartbreaker Charles — Driftveil Rematch',
            'sub': 'Optional Triple/Rotation showdown outside Driftveil Market.',
            'beat': {
                'ch': 'ch-5', 'placement': 'area', 'zid': 96, 'order': 30,
                'badge': 'OPTIONAL EVENT BATTLE · DRIFTVEIL CITY', 'title': 'Heartbreaker Charles — Driftveil Market Challenge',
                'body': 'Near **Driftveil Market**, **Motorcyclist Charles** awaits for a second multi-format showdown with his **Sigilyph**, **Skuntank**, and **Grovyle**—great extra EXP right before challenging Clay.',
                'tids': [366],
            },
        },
    ],

    # =========================================================================
    # CHAPTER 6 — CHARGESTONE CAVE, MISTRALTON, ROUTE 7 & CELESTIAL TOWER
    # =========================================================================
    195: [
        {
            'match': ('Story Event', 'Did you know this'),
            'label': 'Bianca’s Floating Magnetic Stones Demo',
            'sub': 'Bianca explains how charged floating rocks slide when pushed in Chargestone Cave.',
            'beat': {
                'ch': 'ch-6', 'placement': 'area', 'zid': 195, 'order': 10,
                'badge': 'STORY EVENT · CHARGESTONE CAVE 1F', 'title': 'Bianca Explains the Floating Magnetic Stones',
                'body': 'Just past the entrance to **Chargestone Cave (1F)**, **Bianca** demonstrates how pushing the small electrically charged boulders shifts them toward larger magnetic rocks to clear narrow bridges—before heading deeper to conduct her research.',
            },
        },
    ],
    107: [
        {
            'match': ('Master Ball', 'Hi there'),
            'label': 'Professor Juniper Gifts the Master Ball!',
            'sub': 'Prof. Juniper meets you on Mistralton Runway, checks your Pokédex, and awards a Master Ball.',
            'beat': {
                'ch': 'ch-6', 'placement': 'area', 'zid': 107, 'order': 10,
                'badge': 'STORY EVENT · MISTRALTON CITY', 'title': 'Professor Juniper’s Evaluation — Free Master Ball!',
                'body': 'Stepping onto **Mistralton City’s** runway, **Professor Juniper** greets you in person for the first time, evaluates your Pokédex progress, and rewards you with a **Master Ball** (100% catch rate on any wild Pokémon—save it for a roaming or high-level Legendary!).',
                'reward': '🎁 Gift: Master Ball',
            },
        },
    ],
    33702: [
        {
            'match': ('Story Event', 'Xtransceiver'),
            'label': 'Route 7 Xtransceiver Call',
            'sub': 'Your Xtransceiver rings along the Route 7 raised walkway toward Celestial Tower.',
            'beat': {
                'ch': 'ch-6', 'placement': 'area', 'zid': 33702, 'order': 10,
                'badge': 'STORY EVENT · ROUTE 7', 'title': 'Xtransceiver Call on the Route 7 Beams',
                'body': 'Along the northeastern approach of **Route 7** near **Celestial Tower**, your **Xtransceiver** rings with a check-in call before you climb the tower to meet **Professor Juniper** and **Skyla** (note: standing still on the narrow wooden beams will make you hop off!).',
            },
        },
    ],
    339: [
        {
            'match': ('School Kid Alberta', ''),
            'label': 'Event Battle: School Kid Alberta',
            'sub': 'Ghost-type duel on Celestial Tower 2F (Gimmighoul & Lampent).',
            'beat': {
                'ch': 'ch-6', 'placement': 'area', 'zid': 339, 'order': 10,
                'badge': 'EVENT BATTLE · CELESTIAL TOWER 2F', 'title': 'School Kid Alberta’s Ghost Challenge',
                'body': 'On **Celestial Tower 2F**, **School Kid Alberta** blocks the spiral path with a spooky **Gimmighoul** and **Lampent** duo.',
                'tids': [455],
            },
        },
        {
            'match': ('Nursery Aide Ilse', ''),
            'label': 'Event Battle: Nursery Aide Ilse (Mega Kangaskhan)',
            'sub': 'High-level optional Lv 49 Mega Kangaskhan challenge on Celestial Tower 2F!',
            'beat': {
                'ch': 'ch-6', 'placement': 'area', 'zid': 339, 'order': 20,
                'badge': 'OPTIONAL MINI-BOSS · CELESTIAL TOWER 2F', 'title': '⚠️ Nursery Aide Ilse — Lv 49 Mega Kangaskhan!',
                'body': 'Watch out on **Celestial Tower 2F**: **Nursery Aide Ilse** fields a brutal Lv 48–49 Normal-type squad anchored by **Mega Kangaskhan**—well above Ch. 6’s level cap! Skip her on your first climb and return in **Chapter 7–8** once your squad is ready.',
                'tids': [458],
            },
        },
    ],

    # =========================================================================
    # CHAPTER 7 — REVERSAL MOUNTAIN, UNDELLA & OPELUCID CITY
    # =========================================================================
    461: [
        {
            'match': ('Snorlaxite G', 'Snorlax'),
            'label': 'Ethan’s Pokégear Wakes Snorlax (Snorlaxite G)',
            'sub': 'Johto Champion Ethan plays the Poké Flute channel to wake Snorlax, dropping Snorlaxite G.',
            'beat': {
                'ch': 'ch-7', 'placement': 'area', 'zid': 461, 'order': 10,
                'badge': 'JOHTO CAMEO · REVERSAL MOUNTAIN OUTER', 'title': 'Ethan’s Poké Flute Awakens Snorlax — Snorlaxite G!',
                'body': 'A giant **Snorlax** blocks the rim of **Reversal Mountain (Outer)**. **Ethan** from New Bark Town stops by, tunes his **Pokégear** to the **Poké Flute** radio channel to rouse it into battle, and once you defeat or catch Snorlax, you discover a **Snorlaxite G** left behind where it slept!',
                'reward': '💎 Reward: Snorlaxite G',
            },
        },
    ],
    533: [
        {
            'match': ('Story Event', 'more looking around'),
            'label': 'Bianca Parts Ways — Magma Stone & Heatran Lore',
            'sub': 'At the eastern exit of Reversal Mountain, Bianca stays behind to investigate Heatran.',
            'beat': {
                'ch': 'ch-7', 'placement': 'area', 'zid': 533, 'order': 10,
                'badge': 'STORY EVENT · REVERSAL MOUNTAIN INNER', 'title': 'Bianca’s Heatran & Magma Stone Investigation',
                'body': 'After escorting you through **Reversal Mountain (Inner)** as your tag healer, **Bianca** pauses by the eastern exit toward Undella Town. She explains the legend of the **Magma Stone** and **Heatran** (unlockable in **Chapter 10** once you find the Magma Stone on Route 18!) and bids you farewell.',
                'reward': '🧭 Foreshadows: Postgame Static Heatran',
            },
        },
    ],
    412: [
        {
            'match': ('Hugh', 'Unfezant'),
            'label': 'Rival Hugh #4 (Undella Town)',
            'sub': 'Hugh ambushes you with a 5-Pokémon squad upon arriving in Undella Town.',
            'link_to': 'sd-tr-378',
        },
        {
            'match': ('Story Event', 'Xtransceiver'),
            'label': 'Undella Xtransceiver Alert & Kanto Leader Misty',
            'sub': 'Cheren calls on the Xtransceiver; visit the shoreline to battle Kanto Leader Misty (Gyaradosite).',
            'link_to': 'mb-tr-856',
        },
    ],
    240: [
        {
            'match': ('Story Event', 'Xtransceiver'),
            'label': 'Cheren’s Xtransceiver Alert (Undella Bay)',
            'sub': 'Cheren calls on the Xtransceiver as you cross Undella Bay toward Marine Tube.',
            'beat': {
                'ch': 'ch-7', 'placement': 'area', 'zid': 240, 'order': 10,
                'badge': 'STORY EVENT · UNDELLA BAY', 'title': 'Cheren’s Xtransceiver Briefing Over Undella Bay',
                'body': 'Crossing **Undella Bay** (especially during the **Ch. 8** push after Opelucid freezes), **Cheren** contacts you on the **Xtransceiver** to coordinate your pursuit of **Neo Team Plasma** toward **Humilau City** via Marine Tube.',
            },
        },
    ],
    120: [
        {
            'match': ('Story Event', 'Iris: Yahoo'),
            'label': 'Iris Welcomes You to Opelucid City',
            'sub': 'Iris greets you at the south gate and suggests training on Route 9 before Drayden.',
            'beat': {
                'ch': 'ch-7', 'placement': 'area', 'zid': 120, 'order': 5,
                'badge': 'STORY EVENT · OPELUCID CITY', 'title': 'Iris’s Welcome & Tip for Route 9',
                'body': 'As you enter **Opelucid City**, **Iris** greets you warmly, explains that Mayor **Drayden** is like a grandfather to her, points out Opelucid Gym, and recommends training on **Route 9** (and Shopping Mall Nine) before challenging Drayden’s Dragon-types.',
                'reward': '🧭 Tip: Visit Route 9 / Mall Nine before Drayden',
            },
        },
        {
            'match': ('Story Event', "We're here. OK"),
            'label': 'Drayden’s Legend & Plasma Frigate Freeze Attack!',
            'sub': 'Post-Gym: Inside Drayden’s house, the Plasma Frigate strikes and freezes Opelucid City solid.',
            'beat': {
                'ch': 'ch-7', 'placement': 'post_gym', 'zid': 120, 'after_stage': '7.4', 'order': 5,
                'badge': 'POST-GYM CLIMAX · OPELUCID CITY', 'title': 'Drayden’s Lore & The Freezing of Opelucid City',
                'body': 'After you earn the **Legend Badge**, **Drayden** invites you to his house to reveal the truth of **Kyurem** and the **DNA Splicers**. Mid-conversation, a thunderous roar shakes the city—**Neo Team Plasma’s flying Plasma Frigate** opens fire with its freeze cannon, encasing all of **Opelucid City** in solid ice!',
                'reward': '❄️ Crisis Begins: Drive Team Plasma Out of Opelucid',
            },
        },
        {
            'match': ('Team Plasma Grunt', 'Thievul'),
            'label': 'Frozen Opelucid Grunt #1 (South Plaza)',
            'sub': 'First of the 3 Neo Team Plasma Grunts patrolling frozen Opelucid City.',
            'link_to': 'mb-tr-585',
        },
        {
            'match': ('Team Plasma Grunt (Frigate)', 'Bombirdier'),
            'label': 'Frozen Opelucid Grunt #2 (West Plaza)',
            'sub': 'Second Neo Team Plasma Grunt patrolling frozen Opelucid City.',
            'link_to': 'mb-tr-585',
        },
        {
            'match': ('Team Plasma Grunt', 'Grafaiai'),
            'label': 'Frozen Opelucid Grunt #3 (North Plaza)',
            'sub': 'Third Neo Team Plasma Grunt patrolling frozen Opelucid City.',
            'link_to': 'mb-tr-585',
        },
        {
            'match': ('Zinzolin', 'Abomasnow'),
            'label': 'Sage Zinzolin (Opelucid Gym Courtyard)',
            'sub': 'Post-Gym showdown with Sage Zinzolin outside the frozen Opelucid Gym.',
            'link_to': 'sd-tr-584',
        },
        {
            'match': ('Shadow Triad', 'Sneasler'),
            'label': 'Shadow Triad Ambush — DNA Splicers Stolen!',
            'sub': 'Post-Gym ambush at east Opelucid; Shadow Triad escapes with the DNA Splicers.',
            'link_to': 'sd-tr-583',
        },
        {
            'match': ('Story Event', 'reminded of Iris'),
            'label': 'Drayden Reflects on Champion Iris',
            'sub': 'Post-crisis reflection from Drayden outside his house about Champion Iris.',
            'beat': {
                'ch': 'ch-7', 'placement': 'post_gym', 'zid': 120, 'after_stage': '7.6', 'order': 35,
                'badge': 'POST-GYM STORY EVENT · OPELUCID CITY', 'title': 'Drayden Reflects on Iris & Points Toward Humilau',
                'body': 'Once **Cheren** arrives to help coordinate the counterattack, **Drayden** pauses outside his home to reflect on **Iris’s** growth as Unova’s Champion and urges you to pursue Team Plasma east through **Undella Bay & Marine Tube** to **Humilau City**.',
                'reward': '🧭 Next: Marine Tube → Humilau City (Ch. 8)',
            },
        },
    ],

    # =========================================================================
    # CHAPTER 8 — ROUTE 22 & SEASIDE CAVE (POST-MARLON)
    # =========================================================================
    474: [
        {
            'match': ('Colress MCHN', 'tremendous presence'),
            'label': 'Terrakion Sighting & Colress Machine Gift',
            'sub': 'After Marlon, Terrakion appears on Route 22 and Colress gifts the Colress MCHN.',
            'beat': {
                'ch': 'ch-8', 'placement': 'area', 'zid': 474, 'order': 10,
                'badge': 'POST-GYM STORY EVENT · ROUTE 22', 'title': 'Terrakion Appears & Colress Gifts the Colress Machine',
                'body': 'Leaving **Humilau City** after winning **Marlon’s Wave Badge**, you encounter the legendary **Terrakion** on **Route 22**. **Colress** arrives to analyze its aura and hands you the **Colress MCHN**—use it to wake the sleeping **Crustle** blocking the northern tunnel inside **Seaside Cave** so you can board the Plasma Frigate!',
                'reward': '🎁 Key Item: Colress MCHN (Clears Seaside Cave)',
            },
        },
    ],
    515: [
        {
            'match': ('Black Belt Rocky', ''),
            'label': 'Event Battle: Black Belt Rocky',
            'sub': 'Blocks the narrow passage in Seaside Cave 1F with two Sturdy Gigaliths.',
            'beat': {
                'ch': 'ch-8', 'placement': 'area', 'zid': 515, 'order': 10,
                'badge': 'EVENT BATTLE · SEASIDE CAVE 1F', 'title': 'Black Belt Rocky Guards the Tunnel',
                'body': 'Inside **Seaside Cave (1F)**, **Black Belt Rocky** challenges you to prove your toughness against his twin **Sturdy Gigaliths** before stepping aside to let you reach the sleeping Crustle and the lower cavern.',
                'tids': [580],
            },
        },
        {
            'match': ('Story Event', 'Looker: Ah'),
            'label': 'Looker Directs You to the Plasma Frigate',
            'sub': 'International Police agent Looker greets you at the stairs down to B1F.',
            'beat': {
                'ch': 'ch-8', 'placement': 'area', 'zid': 515, 'order': 20,
                'badge': 'STORY EVENT · SEASIDE CAVE 1F', 'title': 'Looker’s Recon — Down to the Plasma Frigate!',
                'body': 'After waking the Crustle with the **Colress MCHN**, International Police agent **Looker** intercepts you right beside the stairs down to **Seaside Cave (B1F)**, confirming that **Team Plasma’s Grunts** fled below to their docked airship—and heroically insisting *you* go in first.',
                'reward': '🧭 Next: Board the Plasma Frigate in Seaside Cave B1F',
            },
        },
    ],

    # =========================================================================
    # CHAPTER 9 — ROUTE 23 (VICTORY ROAD APPROACH)
    # =========================================================================
    47502: [
        {
            'match': ('Story Event', 'mysterious presence'),
            'label': 'Mysterious Presence — Static Azelf (Post-Cave of Being)',
            'sub': 'After visiting Cave of Being, step here on Route 23 to awaken & catch Azelf!',
            'beat': {
                'ch': 'ch-9', 'placement': 'area', 'zid': 47502, 'order': 10,
                'badge': 'LEGENDARY TRIGGER · ROUTE 23 NORTH', 'title': 'Mysterious Presence — Summoning Static Azelf',
                'body': 'Once you have entered **Cave of Being** (Route 20, via Surf) and released the Lake Guardians across Unova, inspecting this highland cliff tile on **Route 23 — North** summons **Azelf** for a static Legendary encounter. Bring **False Swipe**, status, and **Dusk/Ultra Balls**!',
                'reward': '⭐ Unlocks Static Encounter: Azelf',
            },
        },
    ],

    # =========================================================================
    # CHAPTER 10 — UNOVA POSTGAME & ALOLA / GALACTIC CROSSOVERS
    # =========================================================================
    26302: [
        {
            'match': ('Story Event', 'Lunar Wing'),
            'label': 'Hold Up Lunar Wing — Static Cresselia!',
            'sub': 'With the Lunar Wing from Strange House, hold it aloft here to summon Cresselia.',
            'beat': {
                'ch': 'ch-10', 'placement': 'area', 'zid': 26302, 'order': 10,
                'badge': 'LEGENDARY TRIGGER · MARVELOUS BRIDGE', 'title': 'Holding Up the Lunar Wing — Summoning Cresselia',
                'body': 'Bringing the **Lunar Wing** retrieved from the **Strange House** (Ch. 7) onto **Marvelous Bridge — East** causes it to gleam brightly. Hold it aloft to descend **Cresselia** onto the bridge for a static Legendary battle!',
                'reward': '⭐ Unlocks Static Encounter: Cresselia',
            },
        },
        {
            'match': ('Story Event', 'did she just disappear'),
            'label': 'The Phantom Girl of Marvelous Bridge',
            'sub': 'Mysterious ghost girl cameo on the eastern span (connected to Strange House).',
            'beat': {
                'ch': 'ch-10', 'placement': 'area', 'zid': 26302, 'order': 20,
                'badge': 'EASTER EGG CUTSCENE · MARVELOUS BRIDGE', 'title': 'The Phantom Girl of Marvelous Bridge',
                'body': 'Walking across the eastern span of **Marvelous Bridge**, a quiet girl standing near the railing vanishes into thin air before a startled bystander—an eerie tie-in to the **Strange House** ghost who left behind the **Lunar Wing**.',
            },
        },
    ],
    376: [
        {
            'match': ('Reveal Glass', 'Hmm'),
            'label': 'Abundant Shrine — Landorus & Reveal Glass',
            'sub': 'Bring Landorus here to learn the Therian Forme legend and receive the Reveal Glass.',
            'beat': {
                'ch': 'ch-10', 'placement': 'area', 'zid': 376, 'order': 10,
                'badge': 'STORY EVENT · ABUNDANT SHRINE', 'title': 'The Shrine of Landorus — Receiving the Reveal Glass',
                'body': 'Bringing **Landorus** to the **Abundant Shrine** triggers an elder’s tale of how Landorus calmed the Therian Forme rampage of Tornadus and Thundurus—and rewards you with the **Reveal Glass** to freely switch the Forces of Nature between Incarnate and Therian Formes!',
                'reward': '🎁 Key Item: Reveal Glass',
            },
        },
    ],
    6: [
        {
            'match': ('Gladion', 'Crobat'),
            'label': 'Battle: Gladion (Striaton City)',
            'sub': 'Gladion challenges you in Striaton City and warns of the Ultra Rifts.',
            'link_to': 'sd-tr-837',
        },
    ],
    152: [
        {
            'match': ('Story Event', 'Musharna'),
            'label': 'Team Skull & Guzma Ambush Musharna (Dreamyard)',
            'sub': 'Big bad Guzma & Plumeria harass Musharna for Dream Mist—triggering the Dreamyard showdown.',
            'link_to': 'mb-tr-844',
        },
    ],
    321: [
        {
            'match': ('Story Event', 'road\'s closed'),
            'label': 'Team Skull Roadblock (Hunting Lillie)',
            'sub': 'Team Skull grunts seal Route 3 while cornering Lillie inside Wellspring Cave.',
            'beat': {
                'ch': 'ch-10', 'placement': 'area', 'zid': 321, 'order': 10,
                'badge': 'STORY EVENT · ROUTE 3', 'title': 'Team Skull Seals Route 3 — Hunting the Girl with the Bag',
                'body': 'Two **Team Skull Grunts** block the western road on **Route 3**, boasting that “the Aether lady” is paying top dollar for what’s inside **Lillie’s bag** and warning you to stay out of **Wellspring Cave**—where their crew has Lillie cornered right now!',
                'reward': '🧭 Next: Rescue Lillie in Wellspring Cave',
            },
        },
    ],
    324: [
        {
            'match': ('Team Skull Grunt', 'Scrafty'),
            'label': 'Rescuing Lillie & Nebby from Team Skull',
            'sub': 'Defeat the Team Skull Grunts cornering Lillie & Nebby inside Wellspring Cave.',
            'beat': {
                'ch': 'ch-10', 'placement': 'area', 'zid': 324, 'order': 10,
                'badge': 'ALOLA CROSSOVER BATTLE · WELLSPRING CAVE', 'title': 'Rescuing Lillie & Nebby from Team Skull!',
                'body': 'Deep inside **Wellspring Cave**, two **Team Skull Grunts** corner **Lillie** as **Nebby** chirps (*“Pew!”*) from her bag. Defeat both grunts to send them running back to **Guzma at the Dreamyard**—Lillie thanks you and heads straight for **Professor Juniper’s Lab in Nuvema Town** with Professor Kukui’s letter.',
                'tids': [835, 836],
                'reward': '🧭 Next: Follow Lillie to Nuvema Town Lab',
            },
        },
    ],
    16: [
        {
            'match': ('Story Event', 'mysterious presence'),
            'label': 'Mysterious Presence — Static Uxie (Nacrene Museum)',
            'sub': 'After Cave of Being, inspect the plaza in front of Nacrene Museum to summon Uxie!',
            'beat': {
                'ch': 'ch-10', 'placement': 'area', 'zid': 16, 'order': 10,
                'badge': 'LEGENDARY TRIGGER · NACRENE CITY', 'title': 'Mysterious Presence — Summoning Static Uxie',
                'body': 'After releasing the Lake Guardians at **Cave of Being**, step onto the central tile outside **Nacrene City Museum** to feel a mysterious psychic presence and summon **Uxie** for a static Legendary capture!',
                'reward': '⭐ Unlocks Static Encounter: Uxie',
            },
        },
    ],
    155: [
        {
            'match': ('Story Event', 'Cheren: Stop'),
            'label': 'Cheren Partners Up in Pinwheel Forest',
            'sub': 'Cheren teams up with you to investigate rumors of Team Plasma inside Pinwheel Forest.',
            'beat': {
                'ch': 'ch-10', 'placement': 'area', 'zid': 155, 'order': 10,
                'badge': 'STORY EVENT · PINWHEEL FOREST EAST', 'title': 'Cheren’s Tag-Team Sweep of Pinwheel Forest',
                'body': 'Entering **Pinwheel Forest (Inner)**, **Cheren** recruits you as a tag-battle partner to investigate reports of **Team Plasma** activity in the deep woods—automatically healing your team after every battle as you explore west.',
                'reward': '🤝 Tag Partner: Cheren (Auto-Heals Every Battle)',
            },
        },
    ],
    15502: [
        {
            'match': ('Up-Grade', 'Gorm'),
            'label': 'Ex-Sage Gorm’s Wisdom & Up-Grade Gift',
            'sub': 'Former Seven Sage Gorm meets you & Cheren in the western woods and gifts an Up-Grade.',
            'beat': {
                'ch': 'ch-10', 'placement': 'area', 'zid': 15502, 'order': 10,
                'badge': 'STORY EVENT · PINWHEEL FOREST WEST', 'title': 'Ex-Sage Gorm’s Farewell & Free Up-Grade',
                'body': 'In the quiet western glade of **Pinwheel Forest**, former Seven Sage **Gorm** pops out with a playful *“Boo!”* Rather than fighting, he shares a philosophical reflection with **Cheren** on correcting past mistakes and leaves you an **Up-Grade** (for evolving Porygon).',
                'reward': '🎁 Gift: Up-Grade',
            },
        },
    ],
    397: [
        {
            'match': ('Decoy Poké Ball', 'Foongus'),
            'label': 'Decoy Poké Ball — Wild Foongus Ambush',
            'sub': 'Inspect the suspicious Poké Ball in southwest Accumula Town to trigger a Foongus.',
            'beat': {
                'ch': 'ch-10', 'placement': 'area', 'zid': 397, 'order': 10,
                'badge': 'FIELD EVENT · ACCUMULA TOWN', 'title': 'Decoy Poké Ball — Hidden Foongus',
                'body': 'That lone item ball tucked in southwest **Accumula Town** isn’t treasure—interacting with it springs a disguised **Foongus** ambush!',
            },
        },
    ],
    317: [
        {
            'match': ('Bianca', 'Stoutland'),
            'label': 'Bianca — Route 1 Postgame Rematch (Lv 68)',
            'sub': 'Challenge Bianca’s upgraded Lv 68 squad along Route 1.',
            'link_to': 'sd-tr-706',
        },
    ],
    389: [
        {
            'match': ('Story Event', 'Gladion: Hey'),
            'label': 'Gladion Guards Juniper’s Lab (Lillie Inside)',
            'sub': 'Gladion watches outside Juniper’s Lab while Lillie awaits inside—leading to the Aether Intercept.',
            'beat': {
                'ch': 'ch-10', 'placement': 'area', 'zid': 389, 'order': 10,
                'badge': 'ALOLA CROSSOVER · NUVEMA TOWN', 'title': 'Gladion Stands Watch Outside Professor Juniper’s Lab',
                'body': 'Outside **Professor Juniper’s Lab** in **Nuvema Town**, **Gladion** tells you he hurried ahead to guard the door while **Lillie** delivers her bag and Kukui’s letter inside. Step inside the lab to trigger the **Aether Foundation Intercept** and claim your **Gift Cosmog**!',
                'reward': '🧭 Next: Enter Lab → Aether Intercept & Gift Cosmog',
            },
        },
    ],
    113: [
        {
            'match': ('Team Plasma Shadow', 'Kingambit'),
            'label': 'Battle: Shadow Triad (Icirrus City)',
            'sub': 'Postgame rematch against the Shadow Triad’s Lv 64 Mega Absol team.',
            'link_to': 'sd-tr-687',
        },
    ],
    206: [
        {
            'match': ('Old Gateau', "don't know anything"),
            'label': 'Cedric Juniper’s Dragonspiral Legend (Old Gateau)',
            'sub': 'Cedric Juniper explains the ancient truth & ideals legend at Dragonspiral Tower.',
            'beat': {
                'ch': 'ch-10', 'placement': 'area', 'zid': 206, 'order': 10,
                'badge': 'STORY EVENT · DRAGONSPIRAL TOWER', 'title': 'Cedric Juniper & The Legend of Dragonspiral Tower',
                'body': 'In the courtyard of **Dragonspiral Tower**, **Cedric Juniper** recounts how two years ago a hero awakened the legendary dragon at the summit—guiding you toward **N’s Castle** and the **Dark/Light Stone** dragon awakening at the tower’s peak (plus an **Old Gateau**).',
                'reward': '🎁 Gift: Old Gateau · Dragon Awakening Lore',
            },
        },
    ],
    387: [
        {
            'match': ('Crasher Wake', ''),
            'label': 'Sinnoh Gym Leader Crasher Wake (Swampertite)',
            'sub': 'Optional coastline duel on Route 18 against Crasher Wake’s Lv 72 Mega Swampert.',
            'link_to': 'mb-tr-832',
        },
    ],
    565: [
        {
            'match': ('Story Event', 'great door seems to answer'),
            'label': 'Underground Ruins Seal — Rock Peak, Iron & Iceberg Chambers',
            'sub': 'Stand on the central glowing floor eye, take 6 steps south and 9 steps east, and press A to unseal the Regi chambers!',
            'beat': {
                'ch': 'ch-10', 'placement': 'area', 'zid': 565, 'order': 10,
                'badge': 'LEGENDARY PUZZLE · UNDERGROUND RUINS', 'title': 'Unsealing the Underground Ruins — Regirock, Registeel & Regice',
                'body': 'Deep past **Clay Tunnel**, the **Underground Ruins** hide the ancient sealed doorway of the Hoenn titans. Stand on the glowing circle at the center of the floor, walk **6 steps down and 9 steps right**, and press **A** to trigger the hidden switch—opening the **Rock Peak Chamber** (Regirock) and unlocking the **Iron / Iceberg Chamber** keys for **Registeel** and **Regice** (which together awaken **Regigigas** at Twist Mountain!).',
                'reward': '⭐ Unlocks Static Legendaries: Regirock, Registeel & Regice',
            },
        },
    ],
    90329: [
        {
            'match': ('Cheren', ''),
            'label': 'Postgame Rematch: Gym Leader Cheren (Lv 58)',
            'sub': 'Challenge Cheren’s postgame Lv 58 squad on Route 5.',
            'link_to': 'sd-tr-709',
        },
    ],
    90516: [
        {
            'match': ('Colress', ''),
            'label': 'Postgame Rematch: Colress (Plasma Frigate, Lv 72)',
            'sub': 'Board the docked Plasma Frigate in Seaside Cave B1F to rematch Colress.',
            'link_to': 'sd-tr-852',
        },
    ],

    # =========================================================================
    # CHAPTER 11 — JOHTO LANDING: OLIVINE, CIANWOOD, ECRUTEAK & COUNTRYSIDE
    # =========================================================================
    1024: [
        {
            'match': ('Story Event', 'lighthouse dark'),
            'label': 'Olivine Harbor Welcome — Johto Badge Case!',
            'sub': 'Dockside sailor welcomes you to Johto and hands you the Johto Badge Case.',
            'beat': {
                'ch': 'ch-11', 'placement': 'area', 'zid': 1024, 'order': 5,
                'badge': 'STORY EVENT · OLIVINE CITY', 'title': 'Welcome to Johto — Receiving the Johto Badge Case!',
                'body': 'Stepping off the ferry onto **Olivine City’s** harbor with the Glitter Lighthouse dark overhead, a veteran sailor notices your Poké Balls, gifts you the **Johto Badge Case** (press L/R on your Trainer Card to view Johto’s 8 Badges!), and warns that Johto’s Gym Leaders won’t go easy on a Unova Champion.',
                'reward': '🎁 Key Item: Johto Badge Case',
            },
        },
        {
            'match': ('Story Event', 'Hey. You'),
            'label': 'Silver’s Warning (After Cianwood Storm Badge)',
            'sub': 'Returning from Cianwood, Silver warns you that Team Rocket is hunting a dragon.',
            'beat': {
                'ch': 'ch-11', 'placement': 'area', 'zid': 1079, 'after_boss': 'chuck', 'order': 5,
                'badge': 'STORY EVENT · OLIVINE CITY RETURN', 'title': 'Silver’s Warning Outside Glitter Lighthouse',
                'body': 'When you sail back to **Olivine City** carrying **Chuck’s Storm Badge** and the **SecretPotion**, a red-haired Trainer named **Silver** sizes up your team and warns you not to get in his way as he hunts down **Team Rocket**, who are pursuing a legendary dragon across Johto.',
                'reward': '🧭 Next: Deliver SecretPotion → Olivine Gym (Jasmine)',
            },
        },
    ],
    1061: [
        {
            'match': ('Story Event', 'Hold it right there'),
            'label': 'Dark Lighthouse Sea Guard (Route 40)',
            'sub': 'Blocks Surf to Cianwood until Jasmine asks you to fetch medicine from Cianwood.',
            'beat': {
                'ch': 'ch-11', 'placement': 'area', 'zid': 1061, 'order': 10,
                'badge': 'ROADBLOCK · ROUTE 40', 'title': 'Glitter Lighthouse Blackout — Sea Guard Check',
                'body': 'With **Glitter Lighthouse** dark, a coastal guard on **Route 40** blocks swimmers from surfing out into the choppy sea lanes. Climb Glitter Lighthouse first to speak with **Jasmine**—once you’re on the medicine run for **Amphy**, the guard clears your path to **Cianwood City**.',
                'reward': '🔓 Clears After: Speaking to Jasmine in Glitter Lighthouse',
            },
        },
    ],
    1079: [
        {
            'match': ('Eusine', ''),
            'label': 'Eusine — Pursuer of the North Wind (Lv 77)',
            'sub': 'Battle Eusine on Cianwood’s northern beach after spotting Suicune.',
            'link_to': 'sd-tr-1060',
        },
    ],
    1044: [
        {
            'match': ('Story Event', 'Burned Tower has been rumbling'),
            'label': 'Burned Tower Rumbling — Town Exits Sealed',
            'sub': 'Elders seal Ecruteak’s exits until you investigate Burned Tower & defeat Morty.',
            'beat': {
                'ch': 'ch-11', 'placement': 'area', 'zid': 1044, 'order': 5,
                'badge': 'ROADBLOCK · ECRUTEAK CITY', 'title': 'Burned Tower Rumblings Seal Ecruteak’s Roads',
                'body': 'Upon arriving in **Ecruteak City**, townsfolk warn that **Burned Tower** has been rumbling since last night, and elders have sealed the eastern and southern roads until you investigate the ruin and battle **Gym Leader Morty**.',
                'reward': '🧭 Next: Enter Burned Tower → Ecruteak Gym (Morty)',
            },
        },
        {
            'match': ('Story Event', 'keeping them locked up'),
            'label': 'Silver & Dance Theater Rescue (Ch. 13 Climax)',
            'sub': 'Silver teams up with you outside Ecruteak Dance Theater to free the Kimono Girls from Team Rocket.',
            'beat': {
                'ch': 'ch-13', 'placement': 'area', 'zid': 1207, 'after_stage': '13.2', 'order': 5,
                'badge': 'CLIMAX STORY EVENT · ECRUTEAK CITY', 'title': 'Silver Joins Forces to Free the Kimono Girls!',
                'body': 'During the **Chapter 13** Bell Tower climax, **Silver** meets you outside **Ecruteak Dance Theater**, where **Team Rocket Grunts** have locked the **Kimono Girls** inside. Together you clear the door guards and storm the theater to free the Kimono Girls and unlock the **Bell Tower Summit**!',
                'reward': '🔓 Leads to: 5 Kimono Girls Gauntlet & Bell Tower Summit',
            },
        },
    ],
    1092: [
        {
            'match': ('Story Event', 'My name is Eusine'),
            'label': 'Meeting Eusine & Morty Inside Burned Tower',
            'sub': 'Eusine & Morty greet you inside Burned Tower before the Legendary Beasts awaken.',
            'beat': {
                'ch': 'ch-11', 'placement': 'area', 'zid': 1092, 'order': 5,
                'badge': 'STORY EVENT · BURNED TOWER 1F', 'title': 'Eusine & Morty Investigate Burned Tower',
                'body': 'Stepping into **Burned Tower (1F)**, **Eusine** introduces himself as a seeker of **Suicune** alongside his old friend **Gym Leader Morty**. Right past them waits **Rival Silver #1**—and the chamber below where **Raikou**, **Entei**, and **Suicune** awaken!',
                'reward': '🧭 Next: Battle Rival Silver #1 → Awaken Beasts → Morty',
            },
        },
    ],
    1036: [
        {
            'match': ('Miracle Seed', 'Wait up'),
            'label': 'Violet Gym Check-In — Free Miracle Seed!',
            'sub': 'Friendly NPC on Route 32 North gifts you a Miracle Seed after Violet Gym.',
            'beat': {
                'ch': 'ch-12', 'placement': 'area', 'zid': 1036, 'order': 10,
                'badge': 'GIFT EVENT · ROUTE 32 NORTH', 'title': 'Route 32 Gatekeeper — Free Miracle Seed',
                'body': 'Heading south out of Violet City along **Route 32 — North**, a helpful Veteran checks whether you’ve tested your squad at **Violet Gym** and awards you a **Miracle Seed** (+20% Grass power) for your travels.',
                'reward': '🎁 Gift: Miracle Seed',
            },
        },
    ],
    1123: [
        {
            'match': ('Mable', ''),
            'label': 'Team Flare Scientist Mable (Slowpoke Well)',
            'sub': 'Clear Team Flare Scientist Mable from Slowpoke Well to reopen Azalea Gym.',
            'link_to': 'mb-tr-1112',
        },
    ],
    1120: [
        {
            'match': ('Story Event', 'boss is going to be angry'),
            'label': 'Apprentice’s Missing Farfetch’d Quest',
            'sub': 'Help the charcoal kiln apprentice catch both runaway Farfetch’d in Ilex Forest.',
            'beat': {
                'ch': 'ch-12', 'placement': 'area', 'zid': 1120, 'order': 10,
                'badge': 'SIDEQUEST · ILEX FOREST', 'title': 'The Charcoal Apprentice’s Runaway Farfetch’d',
                'body': 'Inside **Ilex Forest**, the charcoal maker’s apprentice pleads for your help catching two runaway **Farfetch’d** that refuse to obey him—clearing the path to **Goldenrod City**.',
            },
        },
        {
            'match': ('Story Event', "Farfetch'd noticed you"),
            'label': 'Farfetch’d Branch-Stealth Puzzle',
            'sub': 'Step on dry twigs so Farfetch’d turns toward the sound, then sneak up from behind!',
            'beat': {
                'ch': 'ch-12', 'placement': 'area', 'zid': 1120, 'order': 15,
                'badge': 'PUZZLE · ILEX FOREST', 'title': 'Herding Both Farfetch’d with Dry Branches',
                'body': 'Each **Farfetch’d** turns toward the snap of a dry twig when you step on one. Use the branches to turn their backs to you, sneak up from behind to catch both, and the Charcoal Master will clear the cuttable tree blocking northern **Ilex Forest**!',
                'reward': '🔓 Clears Path: Ilex Forest → Route 34 & Goldenrod City',
            },
        },
        {
            'match': ('Story Event', 'Hold it right there, kid'),
            'label': 'Team Rocket Senses the Dragon’s Power',
            'sub': 'Team Rocket grunts surround you in Ilex Forest sensing Reshiram/Zekrom’s energy!',
            'beat': {
                'ch': 'ch-12', 'placement': 'area', 'zid': 1120, 'order': 20,
                'badge': 'STORY EVENT · ILEX FOREST', 'title': 'Team Rocket Ambush — The White Dragon’s Aura',
                'body': 'Deeper in **Ilex Forest**, **Team Rocket Grunts** surround you as the air crackles with storm energy from your Poké Ball—mistaking it for the white dragon they seek to summon Giovanni back—before an unexpected ally intervenes!',
            },
        },
        {
            'match': ('Master Ball', 'Calem'),
            'label': 'Calem & Awakening Xerneas (Ch. 13 Climax)',
            'sub': 'During the Team Flare Radio Tower climax, Calem guides you to catch Xerneas in Ilex Forest!',
            'beat': {
                'ch': 'ch-13', 'placement': 'area', 'zid': 1207, 'after_stage': '13.1', 'order': 5,
                'badge': 'CLIMAX LEGENDARY EVENT · ILEX FOREST', 'title': 'Calem & Awakening Xerneas in Deep Ilex Forest!',
                'body': 'When **Team Flare** hijacks Goldenrod Radio Tower with **Yveltal’s** destructive broadcast, **Calem** summons you back to deep **Ilex Forest** where **Xerneas** has been resting just as AZ foretold. Capture **Xerneas** here—its life energy is the only force capable of countering Lysandre’s signal back in **Goldenrod City**!',
                'reward': '⭐ Story Capture: Xerneas (Required for Radio Tower Climax)',
            },
        },
    ],

    # =========================================================================
    # CHAPTER 12 — AZALEA, ROUTE 34, GOLDENROD, ROUTE 42, MAHOGANY, BLACKTHORN
    # =========================================================================
    1038: [
        {
            'match': ('Story Event', "don't know us"),
            'label': 'Team Flare Seals Slowpoke Well & Azalea Gym',
            'sub': 'Team Flare grunts block Slowpoke Well & shutter Azalea Gym until you raid the well.',
            'beat': {
                'ch': 'ch-12', 'placement': 'area', 'zid': 1038, 'order': 5,
                'badge': 'STORY EVENT · AZALEA TOWN', 'title': 'Team Flare Occupies Slowpoke Well & Closes Azalea Gym',
                'body': 'Arriving in **Azalea Town**, stylishly dressed **Team Flare Grunts** block **Slowpoke Well** and declare **Bugsy’s Gym** closed for the day. Speak with **Kurt** in northwest Azalea Town to raid **Slowpoke Well**, defeat **Scientist Mable**, and reopen Azalea Gym!',
                'reward': '🧭 Next: Raid Slowpoke Well → Defeat Mable → Challenge Bugsy',
            },
        },
    ],
    1039: [
        {
            'match': ('Irene', 'Lumineon'),
            'label': 'Surf Cove Sisters — Ace Trainers Irene & Jenn',
            'sub': 'Optional Surf Cove Water-type gauntlet on Route 34 South (Lv 71).',
            'beat': {
                'ch': 'ch-12', 'placement': 'area', 'zid': 1039, 'order': 10,
                'badge': 'EVENT BATTLE · ROUTE 34 SOUTH', 'title': 'Surf Cove Sisters — Ace Trainers Irene & Jenn',
                'body': 'Surfing west from **Route 34 — South** leads to a hidden cove guarded by the three Water/Ice Ace Trainer sisters. Defeat **Irene** (Lumineon, Barraskewda, Seaking) and **Jenn** (Pelipper, Starmie) first.',
                'tids': [1121, 1122],
            },
        },
        {
            'match': ('Kate', 'Lapras'),
            'label': 'Surf Cove Finale — Ace Trainer Kate',
            'sub': 'Final Surf Cove Ace Trainer (Lapras, Baxcalibur, Cloyster Lv 71).',
            'beat': {
                'ch': 'ch-12', 'placement': 'area', 'zid': 1039, 'order': 20,
                'badge': 'EVENT BATTLE · ROUTE 34 SOUTH', 'title': 'Surf Cove Finale — Ace Trainer Kate',
                'body': 'At the southern tip of the Route 34 Surf Cove, **Ace Trainer Kate** caps the trio with a hard-hitting Lv 71 **Lapras**, **Baxcalibur**, and **Cloyster** lineup.',
                'tids': [1123],
            },
        },
    ],
    1040: [
        {
            'match': ('Story Event', 'Calem: Wait'),
            'label': 'Calem & Serena — Bringing Xerneas to Radio Tower',
            'sub': 'Ch. 13 Climax: Calem & Serena verify Xerneas is with you before storming Radio Tower.',
            'beat': {
                'ch': 'ch-13', 'placement': 'area', 'zid': 1207, 'after_stage': '13.1', 'order': 8,
                'badge': 'CLIMAX STORY EVENT · GOLDENROD CITY', 'title': 'Calem & Serena Storm Goldenrod Radio Tower',
                'body': 'Returning to **Goldenrod City** with **Xerneas** in tow, **Calem** and **Serena** meet you outside **Radio Tower** and charge ahead to clear the lower floors—setting up your rooftop showdown against **Bryony**, **Lysandre**, and **Destruction Yveltal**!',
                'reward': '🧭 Next: Ascend Radio Tower → Lysandre & Yveltal',
            },
        },
    ],
    1050: [
        {
            'match': ('Story Event', 'Eusine: Suicune'),
            'label': 'Suicune Dashes East & Eusine Gives Chase',
            'sub': 'Suicune sprints across the lake toward Mt. Mortar as Eusine pursues it.',
            'beat': {
                'ch': 'ch-12', 'placement': 'area', 'zid': 1050, 'order': 10,
                'badge': 'STORY EVENT · ROUTE 42 WEST', 'title': 'Suicune Flees East — Eusine Heads Through Mt. Mortar',
                'body': 'On **Route 42 — West**, **Suicune** pauses by the water’s edge before bounding east across the lake. **Eusine** arrives breathless, admires Suicune’s grace, and races into **Mt. Mortar’s** tunnels to stay on its trail (keep your eyes peeled for a **Zygarde** tremor nearby too!).',
                'reward': '🧭 Suicune Trail Continues: Route 45 South',
            },
        },
    ],
    1051: [
        {
            'match': ('RageCandyBar', 'Hiya, kid'),
            'label': 'RageCandyBar Vendor & Route 44 Gate',
            'sub': 'Offers a ₽300 RageCandyBar and blocks Route 44 until Lake of Rage & Hideout are cleared.',
            'beat': {
                'ch': 'ch-12', 'placement': 'area', 'zid': 1051, 'order': 5,
                'badge': 'STORY EVENT · MAHOGANY TOWN', 'title': 'The RageCandyBar Salesman & Eastern Roadblock',
                'body': 'At the eastern exit of **Mahogany Town**, a cheerful vendor tries to sell you a ₽300 **RageCandyBar** while blocking **Route 44** until you investigate **Lake of Rage**, raid the **Mahogany Hideout** (Aliana, Xerosic & Calem), and earn **Pryce’s Glacier Badge**.',
                'reward': '🔒 Route 44 Opens After: Mahogany Hideout & Pryce',
            },
        },
    ],
    1054: [
        {
            'match': ('Story Event', 'look of one who has just seen'),
            'label': 'AZ’s Warning About Team Flare, Xerneas & Yveltal',
            'sub': 'The 3,000-year-old wanderer AZ warns you of Team Flare’s search for Kalos’s legends.',
            'beat': {
                'ch': 'ch-12', 'placement': 'area', 'zid': 1054, 'order': 10,
                'badge': 'KALOS CROSSOVER · ROUTE 44', 'title': 'AZ Reveals Team Flare’s True Goal — Xerneas & Yveltal',
                'body': 'Stepping onto **Route 44** after clearing Mahogany Town, the towering 3,000-year-old wanderer **AZ** stops you. He senses the rage-waves from Lake of Rage and warns that **Team Flare’s** broadcasts are merely a test—they are hunting Kalos’s legends of life (**Xerneas**) and death (**Yveltal**), both now stirring in Johto.',
                'reward': '🧭 Foreshadows: Ch. 13 Xerneas, Yveltal & AZ Duel',
            },
        },
    ],
    1055: [
        {
            'match': ('Team Rocket Grunt', 'Drapion'),
            'label': 'Team Rocket Grunt Outside Dragon’s Den',
            'sub': 'Guards the northern water approach to Dragon’s Den (Lv 78 Grimmsnarl).',
            'beat': {
                'ch': 'ch-12', 'placement': 'area', 'zid': 1055, 'order': 5,
                'badge': 'EVENT BATTLE · BLACKTHORN CITY', 'title': 'Team Rocket Sentry Outside Dragon’s Den',
                'body': 'North of **Blackthorn Gym**, a **Team Rocket Boss Grunt** stands guard by the lake leading to **Dragon’s Den**, wielding a fierce Lv 76–78 Dark-type trio (**Drapion**, **Mandibuzz**, **Grimmsnarl**).',
                'tids': [1205],
            },
        },
    ],
    116802: [
        {
            'match': ('Story Event', 'no match for you'),
            'label': 'Eusine Concedes — Final Suicune Encounter!',
            'sub': 'Eusine steps back and lets you battle Suicune as its chosen worthy challenger.',
            'beat': {
                'ch': 'ch-12', 'placement': 'area', 'zid': 116802, 'order': 10,
                'badge': 'LEGENDARY CLIMAX · ROUTE 45 SOUTH', 'title': 'Eusine’s Farewell — Confronting Static Suicune!',
                'body': 'At the climax of **Suicune’s** Johto trail on **Route 45 — South**, **Eusine** graciously steps aside, admitting Suicune has waited all this time to test *you*. Save your game before engaging **Suicune** in a full Legendary battle!',
                'reward': '⭐ Unlocks Static Encounter: Suicune',
            },
        },
    ],
    1246: [
        {
            'match': ('Story Event', 'Hey! You there'),
            'label': 'Draconid Lorekeeper Zinnia — Embedded Tower!',
            'sub': 'Zinnia tells you about the cliffside Embedded Tower and challenges you to beat her there.',
            'beat': {
                'ch': 'ch-12', 'placement': 'area', 'zid': 1246, 'order': 10,
                'badge': 'HOENN CAMEO · ROUTE 47', 'title': 'Zinnia’s Trail to Embedded Tower & Deoxys',
                'body': 'High along the cliffside bridges of **Route 47**, Draconid Lorekeeper **Zinnia** leaps out to greet you, revealing she is chasing an ancient Hoenn legend tied to the sunken **Embedded Tower** (and **Deoxys** overhead). Follow the trail to Embedded Tower for Kyogre, Groudon, and Rayquaza!',
                'reward': '🧭 Unlocks Sidequest: Embedded Tower Legendaries',
            },
        },
    ],

    # =========================================================================
    # CHAPTER 13 — DRAGON’S DEN, JOHTO VICTORY ROAD & MT. SILVER
    # =========================================================================
    1182: [
        {
            'match': ('Team Rocket Grunt', 'Muk'),
            'label': 'Team Rocket Guard at Dragon Shrine & Zygarde',
            'sub': 'Clear the Rocket guard at Dragon’s Den as Zygarde slithers deeper into the cavern.',
            'beat': {
                'ch': 'ch-13', 'placement': 'area', 'zid': 1182, 'order': 10,
                'badge': 'EVENT BATTLE · DRAGON’S DEN', 'title': 'Team Rocket Intruder at Dragon Shrine & Zygarde',
                'body': 'Surfing into **Dragon’s Den**, a **Team Rocket Grunt** (Lv 76 **Muk** & Lv 78 **Sneasler**) blocks the shrine while **Zygarde** slithers deeper into the sacred cavern—clear the guard to claim the Dragon Shrine’s blessing and your **Gift Extreme Speed Dratini**!',
                'tids': [1206],
            },
        },
    ],
    1221: [
        {
            'match': ('Silver', 'Weavile'),
            'label': 'Rival Silver #3 (Johto Victory Road 3F)',
            'sub': 'Final Lv 87 Rival Showdown against Silver before Indigo Plateau.',
            'link_to': 'sd-tr-1260',
        },
    ],
    618: [
        {
            'match': ('Red', 'Snorlax'),
            'label': 'Ultimate Superboss: Trainer Red (Lv 95)',
            'sub': 'Final summit battle against Living Legend Red on Mt. Silver!',
            'link_to': 'boss-red',
        },
    ],
    # =========================================================================
    # NEWLY RENDERED INTERIOR / DUNGEON / TOWN MAPS (ZERO UNMAPPED WARPS)
    # =========================================================================
    490: [
        {
            'match': ('Story Event', 'manage everything'),
            'label': 'Join Avenue Grand Opening',
            'sub': 'The owner hands you control of Join Avenue so you can recruit shops, EV Dojos, Nurseries & Marts!',
            'link_to': 'join-avenue-hub',
        },
    ],
    191: [
        {
            'match': ('Story Event', 'Clay: Here we are'),
            'label': 'Clay’s Driftveil Tournament Challenge (PWT)',
            'sub': 'Clay invites you to enter the Driftveil Tournament right after winning the Quake Badge.',
            'link_to': 'sd-hugh-pwt',
        },
    ],
    517: [
        {
            'match': ('Story Event', 'Professor Juniper'),
            'label': 'Lake Trio Awakening (Uxie, Mesprit & Azelf)',
            'sub': 'Professor Juniper joins you as Uxie, Mesprit & Azelf emerge and scatter across Unova!',
            'beat': {
                'ch': 'ch-6', 'placement': 'area', 'zid': 517, 'order': 10,
                'badge': 'LEGENDARY EVENT · CAVE OF BEING', 'title': 'Professor Juniper & Awakening the Lake Trio!',
                'body': 'Surfing south from **Route 20** into the **Cave of Being**, **Professor Juniper** investigates the glowing stone with you as **Uxie**, **Mesprit**, and **Azelf** awaken and disperse across Unova (Nacrene Museum, Celestial Tower Summit, and Route 23)!',
                'reward': '⭐ Unlocks Static Legendaries: Uxie, Mesprit & Azelf',
            },
        },
    ],
    338: [
        {
            'match': ('Waitress Jan', ''),
            'label': 'Celestial Tower 1F — Nurse & Waitress Jan',
            'sub': 'Optional lobby trainer battle (Torkoal Lv 47, Chandelure Lv 48) near the tower entrance.',
            'beat': {
                'ch': 'ch-6', 'placement': 'area', 'zid': 338, 'order': 10,
                'badge': 'OPTIONAL BATTLE · CELESTIAL TOWER 1F', 'title': 'Waitress Jan at Celestial Tower Entrance',
                'body': 'On the ground floor of **Celestial Tower**, speak with the Nurse to heal anytime and optionally challenge **Waitress Jan** (Lv 47 Torkoal & Lv 48 Chandelure) before climbing to **2F**.',
            },
        },
    ],
    532: [
        {
            'match': ('Story Event', 'Seaside Cave'),
            'label': 'Team Plasma Recon (Reversal Mountain East)',
            'sub': 'Team Plasma grunts spot you exploring the eastern volcanic passages of Reversal Mountain.',
            'beat': {
                'ch': 'ch-7', 'placement': 'area', 'zid': 532, 'order': 10,
                'badge': 'STORY EVENT · REVERSAL MOUNTAIN', 'title': 'Team Plasma Activity in Reversal Mountain',
                'body': 'In the eastern volcanic chamber of **Reversal Mountain**, stray **Team Plasma Grunts** react to your presence while scouting the geothermal caverns.',
            },
        },
    ],
    534: [
        {
            'match': ('Story Event', 'Magma Stone'),
            'label': 'Magma Stone Resonance (Heatran Awakening)',
            'sub': 'Bring the Magma Stone from Route 18 to awaken Static Heatran in Reversal Mountain!',
            'beat': {
                'ch': 'ch-7', 'placement': 'area', 'zid': 534, 'order': 10,
                'badge': 'LEGENDARY EVENT · REVERSAL MOUNTAIN', 'title': 'The Magma Stone Reacts — Awakening Heatran!',
                'body': 'Returning to **Reversal Mountain’s** southern volcanic chamber with the **Magma Stone** (found on Route 18) causes the stone to pulse with volcanic heat—summoning **Static Heatran** right inside the chamber!',
                'reward': '⭐ Unlocks Static Legendary: Heatran',
            },
        },
        {
            'match': ('Story Event', 'very strange'),
            'label': 'Bianca Observes the Strange Chamber',
            'sub': 'While partnered with Bianca, she remarks on the mysterious geothermal altar inside Reversal Mountain.',
            'beat': {
                'ch': 'ch-7', 'placement': 'area', 'zid': 534, 'order': 20,
                'badge': 'PARTNER EVENT · REVERSAL MOUNTAIN', 'title': 'Bianca’s Research Notes in Reversal Mountain',
                'body': 'During your Chapter 7 trek with **Bianca**, she notes the strange volcanic energy radiating from this chamber—foreshadowing **Heatran’s** postgame encounter once you find the **Magma Stone**.',
            },
        },
    ],
    536: [
        {
            'match': ('Story Event', 'Undella Town'),
            'label': 'Bianca Parts Ways — Exit to Undella Town',
            'sub': 'Reaching the eastern exit finishes your Bianca tag-team escort and opens Undella Town!',
            'beat': {
                'ch': 'ch-7', 'placement': 'area', 'zid': 536, 'order': 10,
                'badge': 'STORY EVENT · REVERSAL MOUNTAIN EXIT', 'title': 'Clearing Reversal Mountain → Undella Town',
                'body': 'At the eastern tunnel leading out of **Reversal Mountain**, **Bianca** wraps up her volcano research and parts ways with you as the trail opens straight into coastal **Undella Town**!',
                'reward': '🧭 Next Destination: Undella Town',
            },
        },
    ],
    406: [
        {
            'match': ('Full Party Healer', ''),
            'label': 'Lacunosa Town Party Healer',
            'sub': 'Rest & restore your full squad inside Lacunosa Town before heading west toward Route 12.',
            'beat': {
                'ch': 'ch-7', 'placement': 'area', 'zid': 406, 'order': 5,
                'badge': 'RECOVERY · LACUNOSA TOWN', 'title': 'Lacunosa Town Rest Stop & Kyurem Lore',
                'body': 'Stop by **Lacunosa Town** between **Route 13** and **Route 12** to heal your squad and hear the town elder’s tale of the icy monster of **Giant Chasm** (Kyurem).',
            },
        },
        {
            'match': ('Story Event', 'Professor Juniper'),
            'label': 'Professor Juniper & Bianca — Giant Chasm Legend',
            'sub': 'Professor Juniper meets you in Lacunosa Town to explain the ancient Giant Chasm myth.',
            'beat': {
                'ch': 'ch-7', 'placement': 'area', 'zid': 406, 'order': 15,
                'badge': 'STORY EVENT · LACUNOSA TOWN', 'title': 'Professor Juniper Recounts the Giant Chasm Legend',
                'body': 'Entering **Lacunosa Town**, **Professor Juniper** and **Bianca** introduce you to the village elder, who reveals why Lacunosa is ringed by high walls—warning of the dragon that sleeps inside **Giant Chasm**.',
            },
        },
    ],
    573: [
        {
            'match': ('HM05', 'N:'),
            'label': 'N Gifts HM05 Waterfall (Victory Road Gate)',
            'sub': 'N appears at the entrance to Victory Road and hands you HM05 Waterfall!',
            'beat': {
                'ch': 'ch-9', 'placement': 'area', 'zid': 573, 'order': 10,
                'badge': 'KEY ITEM · VICTORY ROAD GATE', 'title': 'N Arrives & Gifts HM05 Waterfall!',
                'body': 'At the **Victory Road Badge Gate**, **N** intercepts you with his Zoroark, commends the bond you share with your team, and gifts you **HM05 Waterfall**—essential for Victory Road’s upper cascades and postgame shrines!',
                'reward': '🎁 Key HM: HM05 Waterfall',
            },
        },
    ],
    228: [
        {
            'match': ('Hugh', ''),
            'label': 'Rival Hugh #5 — Victory Road Final Test',
            'sub': 'Final pre-League showdown against Rival Hugh at Victory Road’s Upper Exit (Lv 59 Ace)!',
            'link_to': 'sd-tr-684',
        },
    ],
    552: [
        {
            'match': ('Full Party Healer', 'Talk to fully heal'),
            'label': 'Plasma Frigate Rest Bed (Full Heal)',
            'sub': 'Rest aboard the docked Plasma Frigate off P2 Laboratory to heal your party between rematches.',
            'beat': {
                'ch': 'ch-10', 'placement': 'area', 'zid': 552, 'order': 5,
                'badge': 'RECOVERY · PLASMA FRIGATE', 'title': 'Plasma Frigate Postgame Dock (P2 Lab)',
                'body': 'Board the permanently docked **Plasma Frigate** off **P2 Laboratory** to rest at the crew beds and challenge **Scientist Colress** to a daily rematch.',
            },
        },
        {
            'match': ('Colress', ''),
            'label': 'Postgame Rematch: Scientist Colress (Plasma Frigate)',
            'sub': 'Challenge Colress aboard the docked Plasma Frigate (Lv 60–62 Steel/Electric squad)!',
            'beat': {
                'ch': 'ch-10', 'placement': 'area', 'zid': 552, 'order': 15,
                'badge': 'REMATCH · PLASMA FRIGATE', 'title': 'Daily Rematch vs. Scientist Colress',
                'body': 'At the bow of the docked **Plasma Frigate**, **Colress** awaits for an optional high-level Steel/Electric rematch (**Magnezone**, **Rotom**, **Metagross**, **Klinklang**) once per day!',
            },
        },
    ],
    1093: [
        {
            'match': ('Story Event', 'Eusine'),
            'label': 'Awakening the Legendary Beasts (Raikou, Entei & Suicune)',
            'sub': 'Descend to Burned Tower B1F to awaken Raikou, Entei & Suicune as Eusine watches in awe!',
            'beat': {
                'ch': 'ch-11', 'placement': 'area', 'zid': 1093, 'order': 10,
                'badge': 'LEGENDARY EVENT · BURNED TOWER B1F', 'title': 'Raikou, Entei & Suicune Awaken!',
                'body': 'Dropping into **Burned Tower (B1F)**, approach the three dormant statues to awaken **Raikou**, **Entei**, and **Suicune**! Raikou and Entei bound across Johto while **Suicune** pauses to study you before fleeing north—kicking off **Eusine’s** Suicune trail and unlocking **Ecruteak Gym (Morty)**!',
                'reward': '🔓 Unlocks: Ecruteak Gym (Morty) & Johto Legendary Beasts',
            },
        },
    ],
    1109: [
        {
            'match': ('Silver', ''),
            'label': 'Rival Silver — Sprout Tower Summit',
            'sub': 'Encounter Rival Silver atop Sprout Tower 3F (Lv 65–67 with Mega Alakazam)!',
            'beat': {
                'ch': 'ch-12', 'placement': 'area', 'zid': 1109, 'order': 10,
                'badge': 'RIVAL BATTLE · SPROUT TOWER 3F', 'title': 'Rival Silver at the Summit of Sprout Tower!',
                'body': 'Climbing to **Sprout Tower (3F)**, **Rival Silver** confronts you before Elder Li with a blistering Lv 65–67 squad (**Weavile**, **Talonflame**, **Magnezone**, **Mimikyu**, **Mega Alakazam**, **Life Orb Feraligatr**). Defeat him and Elder Li to earn **HM05 Flash** / **TM70** and clear the way to **Violet Gym**!',
            },
        },
    ],

    # =========================================================================
    # MODAL INTERIOR MAPS — CURATED EVENT & GIFT COPY (REPLACES RAW ROM SNIPPETS)
    # =========================================================================
    428: [
        {
            'match': ('Max Revive', ''),
            'label': 'Mom’s Care Package (Max Revive)',
            'sub': 'Check in with Mom at home to receive a free Max Revive and full party rest.',
        },
        {
            'match': ('Full Party Healer', ''),
            'label': 'Home Party Healer (Mom)',
            'sub': 'Talk to Mom anytime for a free full party HP & PP heal.',
        },
    ],
    438: [
        {
            'match': ('Potion', ''),
            'label': 'Gate Attendant Gift (Potion)',
            'sub': 'Gate attendant gifts a free Potion before you head onto Route 19.',
        },
    ],
    447: [
        {
            'match': ('Great Ball', ''),
            'label': 'Gate Attendant Gift (Great Ball)',
            'sub': 'Gate attendant gifts a free Great Ball as you enter Virbank City.',
        },
    ],
    455: [
        {
            'match': ('Fresh Water', ''),
            'label': 'Gym Guide Gift (Fresh Water)',
            'sub': 'Clyde greets you at the Virbank rock club and gifts a free Fresh Water.',
        },
    ],
    51: [
        {
            'match': ('Dowsing MCHN', ''),
            'label': 'Bianca’s Gift (Dowsing MCHN)',
            'sub': 'Bianca stops you inside Route 4 Gate and hands over the Dowsing MCHN for hidden items.',
        },
    ],
    63: [
        {
            'match': ('Fresh Water', ''),
            'label': 'Gym Guide Gift (Fresh Water)',
            'sub': 'Clyde welcomes you to Elesa’s Nimbasa runway and gifts a free Fresh Water.',
        },
    ],
    108: [
        {
            'match': ('Fresh Water', ''),
            'label': 'Gym Guide Gift (Fresh Water)',
            'sub': 'Clyde braves Mistralton Gym’s wind fans to gift you a free Fresh Water.',
        },
    ],
    121: [
        {
            'match': ('Fresh Water', ''),
            'label': 'Gym Guide Gift (Fresh Water)',
            'sub': 'Clyde welcomes you to Drayden’s Dragon Spire and gifts a free Fresh Water.',
        },
    ],
    632: [
        {
            'match': ('Coin Case', ''),
            'label': 'Game Corner Gift (Coin Case)',
            'sub': 'Attendant gifts the Coin Case so you can play the Alley Game Corner machines.',
        },
    ],
}
