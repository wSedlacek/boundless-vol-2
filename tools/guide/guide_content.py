"""Comprehensive Official Story Walkthroughs (Chapters 1-13) and
Full-Page Upcoming Gift Pokémon Spotlight Specifications for
Boundless Black 2 Redux Strategy Guide.

All Pokémon stats, abilities, types, level-up moves, evolutions, Megas, and
TM compatibility are pulled LIVE from build/bb2_enhanced_redux.nds by
build_full_guide.py using these chapter placements and tactical write-ups.
"""
from __future__ import annotations

# ---------------------------------------------------------------------------
# Full Official-Guide Story Walkthroughs (Chapters 1-13)
# Each chapter contains:
#   - 'stages': ordered list of (step_code, location, title, narrative_text, tag)
#   - 'secrets': list of (title, detail) don't-miss puzzles, tutors, pickups & sidequests
# ---------------------------------------------------------------------------
CHAPTER_WALKTHROUGHS: dict[str, dict] = {
    'ch-1': {
        'stages': [
            (
                '1.1', 'Aspertia City', 'Setting Out & Claiming Your Starter at Aspertia Lookout',
                'Your adventure begins in Aspertia City, two years after Team Plasma’s first crisis. Step outside to meet your rival Hugh, then climb the northern stairs past the Pokémon Center to **Aspertia Lookout** (Map Pin ★1), where Bianca waits with the three starters. Stop by the Pokémon Center for Bianca’s quick tour before heading east.',
                'STORY + GIFT'
            ),
            (
                '1.2', 'Route 19 & Floccesy Town', 'Catching Tutorial & Alder’s Invitation',
                'Head east onto Route 19. Poké Balls cost only ₽100 and Repels ₽10, so stock up generously. The route ends at the ledge into Floccesy Town.',
                'STORY'
            ),
            (
                '1.3', 'Route 20 & Floccesy Ranch', 'Rival Rematch & Team Plasma’s First Confrontation',
                'Pass north through Route 20 (Rookidee, Mareep, and Azurill in the grass) into Floccesy Ranch. The northern trail winds past the pond and Youngsters to the secluded northeast clearing (Map Pins E2–E4). Scout the ranch grass for Riolu (learns Force Palm at Lv 13) and Machop while you’re here.',
                'VILLAIN EVENT'
            ),
            (
                '1.4', 'Floccesy Town — Alder’s House', 'Alder’s Sparring Trial & Oran Berries',
                'On your way back from Floccesy Ranch, stop by **Alder’s House** on the north side of Floccesy Town before returning west to Aspertia City.',
                'STORY SPARRING'
            ),
            (
                '1.5', 'Aspertia Trainers’ School', 'Kalos Trio Cameo & Cheren’s Basic Badge Trial',
                'Return to **Aspertia City’s Trainers’ School**, now Cheren’s Gym. The Kalos Trio waits in the classroom lobby, the Gym Guide at the door hands out Fresh Water, and two Gym Trainers (Lv 10) stand before Cheren’s outdoor courtyard. After the badge, step outside—Bianca has **TM27 Return** for you.',
                'GYM #1'
            ),
        ],
        'secrets': [
            ('Opening supplies', 'Collect three Poké Balls on Route 19. The Aspertia specialty counter sells berries. Keep a Pecha Berry for Roxie and a Cheri Berry for paralysis.'),
            ('Soothe Bell Early', 'Explore Floccesy Town’s northwest house to prepare happiness evolutions like Azurill → Marill. Riolu and Snom evolve at Lv 24 into Lucario and Frosmoth respectively. Look for Eevee in Castelia Park.'),
            ('SELECT Quick Menu', 'Press SELECT anytime in the overworld for Portable PC, Auto Run, and persistent Change Season (great for previewing seasonal spawns later!).'),
        ],
    },
    'ch-2': {
        'stages': [
            (
                '2.1', 'Route 20 (East) & Virbank City', 'Arrival at the Industrial Port & Roxie’s Argument',
                'Follow Route 20 East down to Virbank City. Press SELECT on the Summary moves screen to relearn eligible level-up moves for free. Heart Scales are optional.',
                'STORY'
            ),
            (
                '2.2', 'Virbank Complex (Outer & Inner)', 'Scouting Poison Counters',
                'Head south into Virbank Complex before the Gym—this two-tier industrial yard is packed with answers to Roxie’s Poison team. Both yards offer Magnemite, Koffing and Timburr. Magnemite ignores Toxic Spikes, but Corrosion lets Salandit poison it with Toxic. A grounded Koffing with Neutralizing Gas absorbs Toxic Spikes on entry. Look for Glimmet in the inner yard.',
                'DUNGEON + ITEM'
            ),
            (
                '2.3', 'Virbank Gym (Lobby & Underground Stage)', 'Lt. Surge’s Cameo & Roxie’s Punk Club Showdown',
                'Step down the neon staircase into Virbank Gym. Talk to the Gym Guide for Fresh Water, then clear Roughneck Nicky and Guitarist Billy Jo on stage before Roxie.',
                'GYM #2 + CAMEO'
            ),
        ],
        'secrets': [
            ('Daily Great Ball Swap', 'In Virbank Complex Outer, the Roughneck down the east stairs swaps a Great Ball for your Poké Ball once a day—and a Silk Scarf sits right behind him!'),
        ],
    },
    'ch-3': {
        'stages': [
            (
                '3.1', 'Castelia City Harbor & Streets', 'Metropolis Exploration, Harlequin Hunt & Battle Company',
                'Castelia’s four avenues run north from Central Plaza (west to east: Gym Street, Narrow Street, Mode Street, Castelia Street). Use the city map above to find the Harlequin Hunt clowns, the Massage Girl, the Medal Office (2F) and Amanita’s Lab (3F) across from the Gym, and the Name Rater and Eviolite on North Boulevard. Walking toward the Gym, Iris tells you Burgh is down in the Castelia Sewers chasing Team Plasma.',
                'CITY + STORY'
            ),
            (
                '3.2', 'Castelia Sewers & Castelia Park', 'Multi-Battle with Hugh, Seasonal Water Levels, Colress & Castelia Park Unlock',
                'Descend the eastern pier staircase into Castelia Sewers. Hugh partners with you for Double Battles here and heals your party after every fight, making it a free training zone. Watch the season: in **Autumn & Winter** the canals drain so you can walk the lower floor for Lum Berry, Pearl, Black Sludge, TM41 Torment, and hidden loot without Surf; in **Spring & Summer** they flood for Surf and Fishing (toggle the Map Variant above or use SELECT → Change Season). Grab the Safety Goggles (blocks Challenge Vivillon’s Sleep Powder) and the scarce early Fire Stone.',
                'DUNGEON + STORY'
            ),
            (
                '3.3', 'Relic Passage & Castelia Gym', 'Burgh’s Cocoon Maze & Your First Mega Evolution Showdown (Mega Scizor)',
                'Optional detour: the northern archway inside Castelia Sewers leads to Relic Passage’s southern chamber (Sturdy Roggenrola, Drilbur, Woobat, and early ground pickups). Then enter Castelia Gym and ride the silk-cocoon passages up to Burgh’s studio.',
                'GYM #3 + MEGA'
            ),
        ],
        'secrets': [
            ('Clearing hazards', 'Keep Rapid Spin on Drilbur from Relic Passage to clear your side. Heavy-Duty Boots from Mistralton protect only the holder.'),
            ('Castelia Cones & Eviolite', 'Grab the Eviolite from the Pokémon Fanatic on 1F of the eastern building along North Boulevard (between Central Plaza and the Route 4 Gate) once you’ve seen 40+ Pokémon—invaluable for Scyther, Golbat, Boldore, or Porygon2! Also grab TM44 Rest (11F Guitarist on Castelia Street), TM70 Flash (man by dumpsters on Narrow Street), a free Moomoo Milk in Café Sonata (plus the Musician teaches Meloetta Relic Song!), and a daily Berry at Studio Castelia on Mode Street.'),
            ('Safety Goggles + Fire Stone', 'Both sit inside Castelia Sewers—check the numbered 3D map pins above so you don’t walk past them.'),
            ('Secret Game Corner Megas', 'Speak to the doorman across the alley from Café Sonata to enter Castelia’s secret Game Corner (Coin Case → Clefablite for 10,000 Coins!), and check the Rich Boy inside Café Sonata for Meowthite G (₽25,000).'),
        ],
    },
    'ch-4': {
        'stages': [
            (
                '4.1', 'Route 4 & Colress’s First Test', 'Awakening the Crustle & Crossing the Desert Highway',
                'Head north through Castelia’s gate onto Route 4, a half-built desert boulevard leading to Desert Resort (west) and Join Avenue and Nimbasa City (north).',
                'STORY + BOSS'
            ),
            (
                '4.2', 'Desert Resort & Relic Castle', 'Sand Basin Exploration, Fossil Revival & Ground Counters',
                'Detour west into Desert Resort before Nimbasa! Beware the constant Sandstorm, and talk to the Doctor in the northern rest house for free healing whenever needed. '
                'This desert hands you Elesa’s exact answers: Intimidate Sandile, Trapinch (evolves into Vibrava right at Lv 30!), Gligar, and Maractus, plus TM39 Rock Tomb and Soft Sand. '
                'Inside Relic Castle (1F & B1F), walk—do not run—near the quicksand whirlpools unless you want to drop down a floor; grab the Cover or Plume Fossil from the Backpacker inside (revivable later at Nacrene Museum) and loot the Fire/Ground pickups.',
                'DUNGEON'
            ),
            (
                '4.3', 'Join Avenue, Nimbasa City & Elesa’s Runway', 'Tier 2 Mart Upgrade, Battle Subway Tag & Bolt Badge',
                'Pass through Join Avenue (your customizable player-run shopping mall) into Nimbasa City. Nimbasa’s Tier 2 PokéMart unlocks ₽10,000 Ability Capsules, all four ₽200 Color Shards, and TM78 Bulldoze. Elesa has moved out of the Old Gym roller coaster to the neon runway next door.',
                'GYM #4 + MEGA'
            ),
        ],
        'secrets': [
            ('Early Lostlorn Forest', 'Grab the Macho Brace from the Infielder in Nimbasa’s east gate, then head through Route 16 into Lostlorn Forest for extra trainers, a Hidden Grotto, and TM95 Snarl from the transforming Zoroark Backpacker in the northwest!'),
            ('Desert Heals & Anville', 'Rest for free at the Route 4 Rest House and beat Nurse Mariah in southeast Desert Resort for unlimited desert heals! In Nimbasa, grab TM49 Echoed Voice inside the Musical Theater, and ride the Brown Line from Gear Station to Anville Town for a free Rare Candy from the Lost & Found Depot Agent (and Battle Subway streak rewards).'),
            ('Nimbasa Sports Domes', 'Big Stadium and Small Court reset daily with repeatable trainers carrying great EXP and prize money.'),
            ('Ability Capsule Unlock', 'Tier 2 Marts now sell Ability Capsules for ₽10,000—ideal for flipping Sandile to Intimidate or Magnemite to Analytic/Sturdy.'),
            ('Lopunnite & Garbodorite G', 'Find the Theater boy’s lost Buneary in Lostlorn Forest for Lopunnite, and inspect the Amusement Park trash can for Garbodorite G!'),
        ],
    },
    'ch-5': {
        'stages': [
            (
                '5.1', 'Route 5 & Charles the Heartbreaker', 'Bianca’s Hidden Grotto Tutorial & First Wild Starter (Bulbasaur)',
                'Exit Nimbasa west onto Route 5. Check its Dark Grass before moving on: wild Bulbasaur, Iron Barbs Ferroseed, and Scyther all appear here.',
                'STORY + GROTTO'
            ),
            (
                '5.2', 'Driftveil Drawbridge & Driftveil City', 'Ex-Plasma Sanctuary, Rood’s Challenge & N’s Zorua',
                'Cross Driftveil Drawbridge (EV-boosting Wings appear in the shadows on the bridge) into Driftveil City. Driftveil Market sells cheap MooMoo Milk, Herbs, Incenses, and tactical items, and the PWT lies south of town.',
                'STORY + BOSS'
            ),
            (
                '5.3', 'Driftveil Gym', 'Breaking Clay’s Sand Core & Mega Excadrill (Cap Lv 35)',
                'Descend the conveyor-belt minecart maze inside Driftveil Gym, clearing Clay’s 7 Underground Workers (Lv 31) on the way to his platform.',
                'GYM #5'
            ),
        ],
        'secrets': [
            ('Relic Passage via Driftveil', 'South of the PWT lies the northern mouth of Relic Passage—connecting all the way back to Castelia Sewers and housing Volcarona’s secret Relic Castle chamber (Lv 35 static!) once you have Strength.'),
            ('Move Tutor in Driftveil', 'Driftveil’s Red Shard Move Tutor (next to Chateau Hotel) teaches clutch coverage like Ice Punch and Dual Chop—and Color Shards are just ₽200! Also check Driftveil’s 4 Hotels for Shell Bell (Grand Hotel 1F at 70+ seen), a daily Heart Scale & Everstone (Luxury Suites 1F/23F), and Big Root (Continental Hotel 25F), plus the Hungry Maid in Route 5’s trailer who buys Casteliacones and rare foods at huge markups.'),
            ('PWT Tutors & HP Checker', 'Outside the PWT building you’ll find the Move Reminder, Move Deleter, Hidden Power Type Checker, Pledge Tutor (Grass/Fire/Water Pledge), and Ultimate Starter Move Tutor (Frenzy Plant, Blast Burn, Hydro Cannon)!'),
            ('✨ Shiny Hisuian Zorua', 'Take N’s Zorua (or Zoroark) to Anthea in Rood’s house, then talk to the disguised Ace Trainer in Driftveil with Zorua following you!'),
            ('Competitive Vendors', 'Show an Espurr or Meowstic following you to the Market Breeder for Meowsticite, browse the Kalos Veteran for Chesnaughtite/Delphoxite/Greninjite, and visit the PWT Veteran (36 Battle Items at ₽4,000: Assault Vest, Heavy-Duty Boots, Weakness Policy, Booster Energy!) and Reminder Girl (Mints, Bottle Caps, Ability Patch).'),
        ],
    },
    'ch-6': {
        'stages': [
            (
                '6.1', 'Route 6 & Season Research Lab', 'Cheren’s Surf Gift, Weather Institute Deerling & Dual Grottos',
                'Head north out of Driftveil onto rainy Route 6. The Season Research Lab sits halfway up the route, and two Hidden Grottos are tucked along the northern riverbanks (Surf to reach the eastern bank and Mistralton Cave).',
                'STORY + GIFT'
            ),
            (
                '6.2', 'Chargestone Cave (1F, B1F, B2F)', 'Floating Magnetic Stones, Magnezone Evolution & N’s Warnings',
                'Push the magnetized boulders through Chargestone Cave’s three floors. Leveling Magneton, Nosepass, or Charjabug anywhere inside evolves them immediately. A Doctor on B1F gives free full heals; grab the Thunder Stone, Metal Coat, and TM pickups marked on the maps before emerging at Mistralton.',
                'DUNGEON'
            ),
            (
                '6.3', 'Mistralton City, Route 7 & Celestial Tower', 'Professor Juniper’s Master Ball & Skyla’s Wind-Tunnel Gym',
                'Before Skyla accepts your challenge, head north up Route 7 (two fake Poké Balls hide Foongus/Amoonguss ambushes—see the map) and climb Celestial Tower’s five floors, collecting the Lucky Egg from Juniper on 2F, to ring the summit bell with Skyla. Back in Mistralton, the Tier 3 PokéMart now stocks Heavy-Duty Boots and utility gear. Inside Skyla’s wind-tunnel Gym, duck behind the steel walls whenever the jet-blast countdown hits zero.',
                'GYM #6 + MEGA'
            ),
        ],
        'secrets': [
            ('Mistralton Cave', 'Surf east on Route 6 to explore Mistralton Cave (requires Flash & Strength for deeper floors; Guidance Chamber holds Zamazenta in postgame!).'),
            ('Mistralton Move Relearner', 'Press SELECT on the Summary moves screen to relearn level-up moves for free, including moves from earlier evolutionary stages. The paid NPC is optional.'),
            ('Route 6 Heal & Big Nugget', 'Rest at the free heal house east of Route 6’s bridge before surfing to Mistralton Cave. Inside Chargestone Cave, push the floating magnetic stones toward blue boulders to clear paths, and talk to the Nugget Man & Boy on B1F for both a free Nugget and Big Nugget!'),
            ('Route 7 Heals & Freebies', 'Beat Nurse Dixie on Celestial Tower 3F for free heals, and check Route 7’s Eastern House for a free heal plus Tornadus/Thundurus/Landorus Pokédex entries. In Mistralton City, visit the TM Collector (HP Ups) and the Cargo Service Worker (5 Net Balls if you have a Flying or Psychic Pokémon in your party)!'),
            ('Hidden TM40 Aerial Ace', 'In Mistralton’s greenhouse garden, find the hidden treasure (Map Pin 1) from the kids with the Ducklett for TM40 Aerial Ace.'),
        ],
    },
    'ch-7': {
        'stages': [
            (
                '7.1', 'Lentimas Town, Strange House & Reversal Mountain', 'Bianca Escort, Lunar Wing & Volcanic Cavern',
                'Board Skyla’s cargo plane at Mistralton Airport to fly to Lentimas Town. Optional: the Strange House nearby rearranges its furniture every time you re-enter the central hall—follow the ghostly girl’s clues through the basement. Inside Reversal Mountain, Bianca joins you as a Double-Battle partner (healing after every fight) across the magma chambers (watch for wild Charmander) toward Undella Town.',
                'DUNGEON + STORY'
            ),
            (
                '7.2', 'Undella Town, Route 13, Route 12 & Village Bridge', 'Hugh Ambush, Cobalion Encounter & Path to Opelucid',
                'From Undella Town, swim north into Undella Bay (static Jellicent, Lv 40; Marine Tube entrance) and head north onto Route 13. Continue west across Route 12 and Village Bridge, then cross Route 11 to reach Opelucid City.',
                'STORY + STATIC'
            ),
            (
                '7.3', 'Opelucid Gym', 'Drayden’s Dragon Statues & Mega Drampa (Cap Lv 47)',
                'Inside Opelucid Gym, climb the giant mechanical dragon statues—defeating each of the 5 Dragon Veterans (including a Triple and a Rotation Battle) rotates the dragon’s head to bridge the gap to the next platform.',
                'GYM #7'
            ),
        ],
        'secrets': [
            ('Route 9 & Shopping Mall 9', 'Just west of Opelucid lies Route 9—visit Shopping Mall Nine’s ground-floor Waitress in the evening for bargain deals, bring the ground-floor Lady a Hyper Potion the same day for a free Energy Root, and check the Hidden Grotto right outside!'),
            ('Strange House Maze', 'To claim the Lunar Wing (which summons Cresselia on Marvelous Bridge in Postgame): take the left stairs to B1F (grab Spell Tag) → climb the east stairs → walk up to the upper level and loop to the lower-west room → climb the east stairs for a Rare Candy → finally ascend the center staircase to the Lunar Wing!'),
            ('Shard Tutor & Free Items', 'Lentimas Town’s Blue Shard Move Tutor teaches Icy Wind and Dragon Pulse (huge for Drayden!). On Route 13, visit the Treasure Hunter daily on the western beach for free Flutes/Evo items; in Lacunosa Town, visit the northeast house at night for free Lum/Leppa Berries; and at Village Bridge, use the eastern Rest Stop for free heals and inspect the singing woman under the west bridge for a free Lum Berry!'),
            ('Early Swords of Justice', 'Cobalion (Route 13, Lv 50) and Virizion (Route 11, Lv 50) can both be battled and caught immediately in Chapter 7—and if defeated, they respawn at Lv 65 after the Hall of Fame!'),
        ],
    },
    'ch-8': {
        'stages': [
            (
                '8.1', 'Undella Bay, Marine Tube & Humilau City', 'Underwater Tunnel, Galar Leader Nessa & Marlon’s Lily-Pad Gym',
                'Enter the glass Marine Tube from Undella Town and follow it under the sea to Humilau City, a resort town built on stilts over the lagoons. Humilau’s Tier 4 PokéMart adds ₽10,000 Weather TMs (Sunny Day, Sandstorm, Hail) and high-power coverage TMs. Inside the Gym, ride the floating lily pads to reach Marlon.',
                'GYM #8 + CAMEO'
            ),
            (
                '8.2', 'Route 22, Terrakion & Seaside Cave', 'Colress Machine Gift & Breaking Into the Plasma Frigate',
                'Head west out of Humilau onto Route 22 (wild Piplup in the grass), then descend through Seaside Cave (1F & B1F—push boulders with Strength) to the hidden cove where the Plasma Frigate is moored.',
                'DUNGEON + STORY'
            ),
        ],
        'secrets': [
            ('Humilau Tutor & Mienfoo', 'Visit Humilau’s southeast house (north of Marine Tube) for the Yellow Shard Move Tutor (Giga Drain, Synthesis—clutch against Marlon!), and walk the Socialite’s Mienfoo in the northwest house once daily for a free Pearl.'),
            ('Frigate Bed & Deck Switches', 'Aboard the Plasma Frigate, rest anytime in the bed inside the northeast cabin. Flip all four deck switches (or grab the Plasma Card from the northern Grunt and collect the password clues from Grunts to deactivate the electric barrier) to reach the Command Center!'),
        ],
    },
    'ch-9': {
        'stages': [
            (
                '9.1', 'Giant Chasm & Plasma Frigate Finale', 'Teleporter Password, Colress (Lv 57) & Kyurem’s Awakening',
                'Pass through Route 22 into Giant Chasm’s Entrance Cave and out into the crater forest where the Plasma Frigate has landed (wild Treecko in the crater grass). Aboard, battle the cabin Grunts to gather the numeric password (or read it off the terminals) and drop the laser barrier, then work through the engine room to the command bridge. Afterward, head north into Giant Chasm’s Inner Cave.',
                'VILLAIN CLIMAX'
            ),
            (
                '9.2', 'Giant Chasm Inner Cave', 'Ghetsis, White/Black Kyurem & Mega Malamar (Lv 57)',
                'The Black/White Kyurem fight inside the frozen cavern (Lv 70) is an uncatchable story battle—you only need to defeat it. Victory over Ghetsis clears the road east to Route 23 and Unova Victory Road.',
                'FINAL VILLAIN'
            ),
            (
                '9.3', 'Route 23 & Unova Victory Road', 'Final Gauntlet, Hugh’s Climax & Tier 5 League Mart',
                'Pass the Badge Check Gates and march up Route 23 (high-tier veterans, a Hidden Grotto, and strong TM pickups) into Unova Victory Road. Each sector (Outer Cliffs, Ruin Grove, Main Cavern, Summit Trail) has its own wild pool. Wild encounters reach Lv 62 before Iris and Lv 65 with the postgame Super Rod. A Doctor near the grove heals for free. At the Pokémon League courtyard, the **Tier 5 League Mart** stocks unlimited Evolution Stones, Linking Cords, and competitive items, and the **League Plaza Statue** gives Redux briefings on every Elite Four member and Champion Iris.',
                'FINAL DUNGEON'
            ),
            (
                '9.4', 'Unova Pokémon League', 'Shauntal, Grimsley, Marshal, Caitlin (Lv 60) & Champion Iris (Lv 62)',
                'Challenge the four Elite Four chambers in any order; defeating all four raises the central platform to Champion Iris’s throne room. Entering the Hall of Fame unlocks Eastern Unova’s postgame, Ultra Space, the Distortion World, and the ferry to Johto.',
                'CHAMPIONSHIP'
            ),
        ],
        'secrets': [
            ('Route 23 Heal & TM35', 'Right outside Giant Chasm on Route 23, an Ace Trainer in the first house heals your team for free! Wade across the river valley to the second house for TM35 Flamethrower from the old man.'),
            ('Triad’s Malamarite Reward', 'After defeating Ghetsis, speak with the Shadow Triad / post-climax event in Giant Chasm to receive Malamarite—matching Ghetsis’s Mega Malamar!'),
            ('Tier 5 League Mart Unlocked', 'Unlimited Fire, Water, Thunder, Leaf, Moon, Sun, Shiny, Dusk, Dawn, and Ice Stones plus Metal Coat, Razor Claw, Linking Cord, ₽1,200 Ether, and ₽1,200 Rare Candy are now permanently stocked.'),
        ],
    },
    'ch-10': {
        'stages': [
            (
                '10.1', 'Eastern Unova Tour & Nuvema Town', 'Cosmog Gift, Juniper’s Lab & The Ultra Wormhole Storyline',
                'Becoming Champion opens Unova’s eastern half: Routes 1–3, Striaton City, Dreamyard, Nacrene City, and Nuvema Town. The Alola storyline starts in Striaton City and runs through Dreamyard and Professor Juniper’s Lab in Nuvema Town to P2 Laboratory and the Giant Chasm Ultra Wormhole, where all 10 Ultra Beasts and Necrozma can be hunted across the Ultra Space worlds. Dreamyard also holds static **Latias & Latios**, and P2 Laboratory static **Genesect**.',
                'ULTRA SPACE + GIFTS'
            ),
            (
                '10.2', 'Anville Town, Distortion World & Castelia Pier Expeditions', 'Cyrus & Giratina, Shaymin, Mew & Unova Mythicals',
                'Take the Battle Subway Brown Line to **Anville Town** for Team Galactic’s Distortion World storyline. Castelia City’s **Liberty Pier** sails to three islands: **Liberty Garden** (Victini), **Flower Paradise** (Shaymin, needs Oak’s Letter), and **Faraway Island** (Mew, needs the Old Sea Map). The rest of Unova’s Legendaries are clamped to **Lv 66** to match the post-Champion cap: **Mewtwo** (Wellspring Cave), **Kyogre** (Abyssal Ruins), **Groudon** (Clay Tunnel), **Regirock/Regice/Registeel** (Underground Ruins), **Regigigas** (Twist Mountain), **Dialga/Heatran** (Reversal Mountain), **Palkia** (Seaside Cave), **Reshiram/Zekrom** (Dragonspiral Tower), **Kyurem** (Giant Chasm), **Eternatus** (Route 10), **Ogerpon & Diancie** (Unova Victory Road), and **Cresselia** (Marvelous Bridge, needs the Lunar Wing).',
                'LEGENDARY HUNT'
            ),
            (
                '10.3', 'Unova Champion Return Gifts, Black Tower & League Round 2 Rematches', 'Kubfu, HA Eevee, Manaphy Egg, Cap Pikachus, Benga & Champion Iris R2 (Lv 66)',
                'Entering the Hall of Fame unlocks a wave of Champion-gated return gifts and rematches across Unova—each has its own card in this chapter. Also pick up the **Happiny Egg** at Nacrene Gate and the **Magikarp** on Marvelous Bridge, and test your squad against the **Unova League Round 2 Rematches** (Elite Four Lv 64–65, Champion Iris Lv 66) before sailing to Johto. *(Postgame level scaling: Unova’s postgame opens at Cap **Lv 66**; optional **Black Tower Areas 4–10 (Lv 67–80)**, **Benga (Lv 80)**, and **Crasher Wake (Lv 72)** scale in parallel as you earn Johto Badges, raising the cap from **66 → 80**.)*',
                'POSTGAME + GIFTS'
            ),
        ],
        'secrets': [
            ('✨ Shiny Haxorus Preserve', 'Unlock the Nature Preserve flight from Mistralton after seeing the Unova Pokédex to encounter a guaranteed Shiny Lv 60 Static Haxorus!'),
            ('Regigigas, Fossils & Dive', 'Inside Twist Mountain B1F, push the west boulder right, middle boulder south, and east boulder left to reach Regigigas—and talk to the nearby Worker once daily for a free Fossil (revive at Nacrene Museum, where you also get a Cover/Plume Fossil and Green Shard Move Tutor!). Meet Hugh at Undella’s gate for HM06 Dive to explore Abyssal Ruins (500-step relic maze—sell treasures to Undella’s Billionaire for ₽500,000+!).'),
            ('Icirrus Ores & Magma Stone', 'Sell Nuggets, Comet Shards, and Pearl Strings to the Gentleman in Icirrus Pokémon Center for 2× value, show well-trained Pokémon to Icirrus’s Fan Club Chairman for Exp. Share / Cleanse Tag / King’s Rock, and pick up the Magma Stone on Route 18 to awaken Heatran (Lv 66) in Reversal Mountain!'),
            ('✨ Musharna & White Key', 'Return to Dreamyard on Fridays after freeing it from Team Skull for Lv 66 Shiny Musharna! Also clear all 10 Areas of Black Tower and talk to the lobby researcher for the White Key (activate in Unova Link → Keys to transform Black City into White Forest / White Treehollow!).'),
            ('Lillie’s Necrozma Fusers', 'After catching Necrozma in a Grade 4 Ultra Wormhole, return to Juniper’s Lab in Nuvema Town with Necrozma following you—Lillie gifts both the N-Solarizer and N-Lunarizer!'),
        ],
    },
    'ch-11': {
        'stages': [
            (
                '11.1', 'Olivine City Landing & Cianwood Island', 'Glitter Lighthouse, Chuck (Lv 66) & SecretPotion',
                'Climb Olivine’s **Glitter Lighthouse**, where Jasmine asks you to fetch medicine for her ailing Ampharos, Amphy, from Cianwood City. Surf southwest across Routes 40 and 41 (the Whirl Islands guarding Lugia come later) to **Cianwood City**, home to static **Raging Bolt** (Lv 72). Push the boulders inside Cianwood Gym to reach Chuck, then collect the SecretPotion from Cianwood Pharmacy.',
                'GYM #9 + STORY'
            ),
            (
                '11.2', 'Olivine City Gym', 'Curing Amphy & Jasmine’s Steel Showdown (Lv 68)',
                'Bring the SecretPotion to the top of Glitter Lighthouse to cure Amphy—Jasmine then returns to Olivine Gym for your challenge.',
                'GYM #10'
            ),
            (
                '11.3', 'Routes 38–39, Ecruteak City & Burned Tower', 'Dance Theater, Rival Silver #1 & Morty (Lv 70)',
                'Travel north up Routes 38 and 39 (static **Gouging Fire**, Lv 70, on Route 39) into **Ecruteak City**. Meet **Bill** in the Pokémon Center to unlock his gift Eevee in Goldenrod, and explore the **Burned Tower** (static **Volcanion**, Lv 70, inside) before crossing Ecruteak Gym’s shadow floor to reach Morty.',
                'GYM #11 + STORY'
            ),
            (
                '11.4', 'Johto’s Peaceful Starter Countryside & Ruins of Alph', 'New Bark, Routes 29–33, Youngster Joey & Sinjoh Ruins (Arceus)',
                'Explore classic southern Johto—New Bark Town, Cherrygrove, Routes 29–33, Union Cave, Slowpoke Well (Static **Pecharunt Lv 74**), and Ilex Forest (Static **Xerneas & Munkidori Lv 74**)! Johto’s peaceful starter routes are home to young wild Pokémon (Lv 8–15) and local beginners like Youngster Joey’s iconic Lv 12 Rattata, while Johto’s veteran route trainers (Lv 64–88) offer tough battles to prepare your squad for each Gym. Don’t miss the **Mareep Egg** in Violet City and the **Ruins of Alph** warp to **Sinjoh Ruins**, where Cynthia leads you onto the Mystri Stage to confront **Arceus (Lv 72)**!',
                'STORY + ARCEUS'
            ),
        ],
        'secrets': [
            ('Legendary Beast Statics', 'Raikou (Violet City Lv 72), Entei (Route 32 Lv 72), and Suicune (Route 45 Lv 70) can all be challenged directly in the overworld!'),
            ('Union Cave Friday Lapras', 'Check the deep basement pool of Union Cave for Lv 70 Static Lapras.'),
            ('✨ Shiny Johto Starter', 'Inside Professor Elm’s Lab in New Bark Town, inspect the device beside Professor Elm to claim a guaranteed Shiny Chikorita, Cyndaquil, or Totodile (once)!'),
        ],
    },
    'ch-12': {
        'stages': [
            (
                '12.1', 'Non-Linear West Branch — Violet, Azalea & Goldenrod', 'Falkner (Lv 72) → Bugsy (Lv 74) → Whitney (Lv 78) & Bill’s Eevee',
                'After earning Morty’s Fog Badge, Johto opens into two parallel branches you can clear in either order! Going West: climb Sprout Tower in **Violet City** before challenging **Falkner (Lv 72)** for the Zephyr Badge. Push south through Route 32, Union Cave, and Slowpoke Well into **Azalea Town** to defeat **Bugsy (Lv 74)** for the Hive Badge. Cross Ilex Forest and Route 34 into bustling **Goldenrod City** (home to Static **Iron Crown Lv 74**) to face **Whitney (Lv 78)** for the Plain Badge, and check National Park (Static **Fezandipiti Lv 74**) and Route 36 (Static **Sudowoodo Lv 70**)!',
                'WEST GYMS #12–14'
            ),
            (
                '12.2', 'Non-Linear East Branch — Lake of Rage, Mahogany & Blackthorn', 'Red Gyarados, Pryce (Lv 76), Ice Path & Clair (Lv 80)',
                'Going east from Ecruteak, traverse Route 42 (static **Zygarde 10%**, Lv 74) and **Mt. Mortar**’s outer cavern (return with HM07 Waterfall in Chapter 13) into **Mahogany Town**. North up Route 43, **Lake of Rage** also holds static **Yveltal** (Lv 74) and **Walking Wake** (Lv 72). Slide across Mahogany Gym to reach Pryce, then solve **Ice Path**’s sliding puzzles (static **Galarian Articuno**, Lv 72) to reach **Blackthorn City** (static **Iron Boulder**, Lv 72) and cross Clair’s lava platforms.',
                'EAST GYMS #15–16'
            ),
            (
                '12.3', 'Route 47 & Embedded Tower Sidequest', 'Zinnia’s Dragon Lore, Rayquaza (Lv 76) & Deoxys (Lv 76)',
                'Take the western cliffside route past Cianwood onto **Route 47** and **Route 48**, where the sunken **Embedded Tower** holds **Rayquaza** (Lv 76) and **Deoxys** (Lv 76) watches over the sea cliffs.',
                'SIDEQUEST'
            ),
        ],
        'secrets': [
            ('Bell Tower & Ho-Oh (Lv 87)', 'Climb the ten wooden floors of Bell Tower in Ecruteak City to battle Ho-Oh (Lv 87) at the rooftop!'),
            ('Dark Cave South', 'Explore Dark Cave’s subterranean chambers to find Static Okidogi (Lv 74) and rare cavern items.'),
        ],
    },
    'ch-13': {
        'stages': [
            (
                '13.1', 'Goldenrod Radio Tower — Team Flare Climax', 'Scientist Bryony (HM07 Waterfall) & Boss Lysandre’s Destruction Yveltal',
                'Storm **Goldenrod Radio Tower** once you hold 7 Johto Badges (Cap **Lv 80**).',
                'TEAM FLARE FINALE'
            ),
            (
                '13.2', 'Ecruteak Dance Theater & Bell Tower Summit', 'The 5 Kimono Girls, Ho-Oh (Lv 87) & AZ’s Eternal Flower Floette',
                'With Radio Tower liberated, return to **Ecruteak City’s Dance Theater**. Clearing the Kimono Girls awakens **Ho-Oh (Lv 87)** atop **Bell Tower**, and AZ then appears in Ecruteak Courtyard.',
                'BELL TOWER CLIMAX'
            ),
            (
                '13.3', 'Mt. Mortar Waterfall Depths & Dragon’s Den', 'Karate King Kiyo’s Gift Tyrogue, Extreme Speed Dratini & Lugia',
                'Put **HM07 Waterfall** to work: Mt. Mortar’s waterfall chambers lead to Karate King Kiyo and static **Galarian Moltres** (Lv 87); **Dragon’s Den** behind Blackthorn Gym holds the Dragon Shrine and **Zygarde 50%** (Lv 87); and the **Whirl Islands** hide **Lugia** (Lv 87).',
                'WATERFALL SECRETS'
            ),
            (
                '13.4', 'Route 27, Tohjo Falls, Route 26 & Johto Victory Road', 'Miraidon, Iron Leaves, Koraidon & Galarian Zapdos',
                'Surf east from New Bark Town onto **Route 27** (Static **Iron Leaves Lv 72**), climb the waterfall inside **Tohjo Falls** (Static **Miraidon Lv 87**), and hike north up Route 26 into **Johto Victory Road**. '
                'Wild levels rise from 59–62 on Johto Victory Road 1F to 60–64 on 2F and 62–65 on 3F. A 1F Tyranitar can help against Silver’s Crobat and Will’s Xatu. Look for Static **Koraidon (Lv 87)** on 2F and **Galarian Zapdos (Lv 87)** on 3F—before stepping onto the snow-dusted steps of Indigo Plateau!',
                'FINAL GAUNTLET'
            ),
            (
                '13.5', 'Indigo Plateau & Mt. Silver Summit', 'Johto Elite Four (Lv 87–89), Champion Lance (Lv 90) & Trainer Red (Lv 95)',
                'Once all 8 Johto Badges are earned, your Act III cap unlocks to **Lv 87**. Then face the **Indigo Plateau Pokémon League**: Psychic Will (Lv 87–88), Poison ninja Koga (Lv 87–88), Fighting master Bruno (Lv 88–89), Dark tactician Karen (Lv 88–89), and **Champion Lance (Lv 90)**. The Johto Championship unlocks Route 28 and **Mt. Silver**—climb its slopes (**Chien-Pao**, Lv 95), Chamber A (**Terapagos**, Lv 95), and Chamber B to the **Mt. Silver Summit**, where **Trainer Red (Lv 95)** waits for the final battle of the game.',
                'GRAND FINALE'
            ),
        ],
        'secrets': [
            ('✨ Shiny Tyranitar', 'Use the Pokémon Center at Mt. Silver’s base camp to tune held items, TMs, and Mega Stones—and don’t miss the guaranteed Shiny Lv 95 Tyranitar waiting inside Mt. Silver 1F!'),
            ('Dual-Region Mastery', 'Every Mega Stone, Form Item, Secret, Legendary, Ultra Beast, and alternate form across both Unova and Johto is now at your fingertips—check Appendices E, G, H, and Volume 2 Pokédex to complete 100%!'),
        ],
    },
}

# ---------------------------------------------------------------------------
# Full-Page "Upcoming Gift Pokémon" Spotlight Spreads (Embedded inside Chapters!)
# Stats, types, abilities, evolutions, Mega forms, level-up moves, and TMs are
# dynamically compiled from build/bb2_enhanced_redux.nds at guide build time!
# ---------------------------------------------------------------------------
CHAPTER_GIFT_PAGES: dict[str, list[dict]] = {
    'ch-1': [
        {
            'after_stage': '1.1', 'order': 10,
            'species_id': 495, 'form': 0, 'evo_sid': 497, 'evo_fm': 0,
            'level': 5, 'badge': 'STARTER CHOICE #1 · ASPERTIA LOOKOUT',
            'giver': 'Bianca · Aspertia Lookout',
            'when': 'Start of Chapter 1',
            'headline': 'Snivy → Serperior',
            'summary': 'In Redux, Serperior gains a huge Dragon secondary typing alongside Contrary Leaf Storm + Draco Meteor snowball potential, making it one of the strongest fast setup sweepers in Unova.',
            'nature': 'Timid (+Spe / -Atk) or Modest (+SpA / -Atk)',
            'ability_tip': 'Contrary turns Leaf Storm and Draco Meteor into +2 SpA boosts every single click! Overgrow is solid early until you swap via Tier 2 Ability Capsule / Dream Patch.',
            'matchups': 'Dominates Clay (Ch. 5), Marlon (Ch. 8), and Chuck/Clair/Lance late; watch out for Roxie (Ch. 2) and Burgh (Ch. 3) early by pairing with Magnemite or Growlithe.',
            'key_tms': ['TM53 Energy Ball', 'TM20 Safeguard', 'TM16 Light Screen', 'TM33 Reflect', 'TM59 Dragon Pulse', 'TM105 Dazzling Gleam'],
        },
        {
            'after_stage': '1.1', 'order': 10,
            'species_id': 498, 'form': 0, 'evo_sid': 500, 'evo_fm': 0,
            'level': 5, 'badge': 'STARTER CHOICE #2 · ASPERTIA LOOKOUT',
            'giver': 'Bianca · Aspertia Lookout',
            'when': 'Start of Chapter 1',
            'headline': 'Tepig → Emboar',
            'summary': 'Redux retypes Emboar to Fire/Ground (carried cleanly onto Mega Emboar too!) giving it terrifying STAB Earthquake + Flare Blitz / Headlong Rush wallbreaking right through Unova’s mid-game.',
            'nature': 'Adamant (+Atk / -SpA) or Jolly (+Spe / -SpA)',
            'ability_tip': 'Reckless supercharges Flare Blitz, Wild Charge, and Head Smash; Mega Emboar becomes a monster physical tank/breaker with massive HP and Attack.',
            'matchups': 'Crushes Cheren, Burgh’s Mega Scizor (Ch. 3), Elesa’s Electric core (Ch. 4), Colress, and Grimsley—pair with a Water/Grass teammate for Clay and Marlon.',
            'key_tms': ['TM26 Earthquake', 'TM78 Bulldoze', 'TM31 Brick Break', 'TM80 Rock Slide', 'TM93 Wild Charge', 'TM08 Bulk Up'],
        },
        {
            'after_stage': '1.1', 'order': 10,
            'species_id': 501, 'form': 0, 'evo_sid': 503, 'evo_fm': 0,
            'level': 5, 'badge': 'STARTER CHOICE #3 · ASPERTIA LOOKOUT',
            'giver': 'Bianca · Aspertia Lookout',
            'when': 'Start of Chapter 1',
            'headline': 'Oshawott → Samurott',
            'summary': 'Samurott boasts Water/Fighting STAB and Sharpness, turning Razor Shell, Sacred Sword, X-Scissor, and Night Slash into +50%-boosted slicing nukes with great mixed bulk.',
            'nature': 'Jolly (+Spe / -SpA) or Adamant (+Atk / -SpA)',
            'ability_tip': 'Sharpness boosts every slicing move by 1.5×—prioritize Razor Shell, Sacred Sword, Air Slash/Night Slash, and Aqua Jet for reliable priority finishes.',
            'matchups': 'Smashes Cheren, Clay’s Sand Excadrill (Ch. 5), Drayden (with Ice coverage), Grimsley, and Iris’s Rock/Ice/Dark threats.',
            'key_tms': ['TM55 Scald', 'TM13 Ice Beam', 'TM31 Brick Break', 'TM81 X-Scissor', 'TM75 Swords Dance', 'TM94 Rock Smash'],
        },
    ],
    'ch-2': [
        {
            'placement': 'post_gym', 'after_stage': '2.4', 'order': 20,
            'species_id': 25, 'form': 1, 'evo_sid': 25, 'evo_fm': 1,
            'level': 20, 'badge': 'STUDIO REWARD GIFT · POKÉSTAR STUDIOS',
            'giver': 'Stu Deeoh · Pokéstar Studios',
            'when': 'After Roxie & your first film',
            'headline': 'Partner Pikachu',
            'summary': 'Received at Lv 20 (right under Burgh’s Cap Lv 24!) — unlike standard Pikachu, Cosplay Pikachu **cannot evolve into Raichu**, but makes up for it with **430 BST**, blazing **120 Speed**, **Light Ball** compatibility, and **5 switchable dual-typed Costumes** unlocked across Unova!',
            'nature': 'Timid (+Spe / -Atk) for Pop Star / Ph.D. special sets · Jolly (+Spe / -SpA) for Libre / Rock Star · Hasty/Naive for mixed Light Ball sets',
            'ability_tip': 'Base form’s **Costar** copies an ally’s stat boosts in Double/Triple Battles—and swapping Costumes changes both typing and Ability (**Rock Star**: Electric/Steel · Punk Rock, **Belle**: Electric/Ice · Ice Scales, **Pop Star**: Electric/Fairy · Pixilate, **Ph.D.**: Electric/Psychic · Electric Surge, **Libre**: Electric/Fighting · Tough Claws)! Equip a **Light Ball** to double both Attack and Sp. Atk.',
            'matchups': 'Rock Star & Belle unlock immediately from Dawn at Pokéstar Studios; Pop Star (Nimbasa) and Libre (Mistralton) tear through Skyla (Ch. 6), Marlon (Ch. 8), and Dark/Dragon foes—watch out for Ground moves.',
            'key_tms': ['TM24 Thunderbolt', 'TM72 Volt Switch', 'TM86 Grass Knot', 'TM73 Thunder Wave', 'TM31 Brick Break', 'TM105 Dazzling Gleam'],
        },
    ],
    'ch-6': [
        {
            'species_id': 585, 'form': 0, 'evo_sid': 586, 'evo_fm': 0,
            'level': 33, 'badge': 'SEASONAL GIFT · ROUTE 6 RESEARCH LAB · HOLDS MIRACLE SEED',
            'giver': 'Researcher · Route 6 Season Lab',
            'when': 'On arrival · matches the season',
            'headline': 'Deerling → Sawsbuck',
            'summary': 'Received at Lv 33 holding Miracle Seed—just 1 level shy of evolving into Sawsbuck (Lv 34)! With Chlorophyll or Sap Sipper, Horn Leech sustain, and Double-Edge/Jump Kick coverage, Sawsbuck is a fast, self-healing physical attacker.',
            'nature': 'Jolly (+Spe / -SpA) or Adamant (+Atk / -SpA)',
            'ability_tip': 'Sap Sipper turns Grass moves into +1 Attack boosts (great pivot against spore/leech users), while Chlorophyll doubles Speed under Sunny Day to sweep Marlon’s Rain team!',
            'matchups': 'Wrecks Marlon’s Water/Ground Swampert core (Ch. 8) and gives you a Ghost-immune fast attacker against Shauntal (Ch. 9).',
            'key_tms': ['TM53 Energy Ball', 'TM75 Swords Dance', 'TM11 Sunny Day', 'TM27 Return', 'TM93 Wild Charge', 'TM30 Shadow Ball'],
        },
    ],
    'ch-10': [
        {
            'species_id': 1069, 'form': 0, 'evo_sid': 962, 'evo_fm': 0,
            'level': 62, 'badge': 'POSTGAME CHAMPION GIFT · FLOCCESY TOWN (ALDER’S HOUSE)',
            'giver': 'Alder · Floccesy Town',
            'when': 'Postgame · after Champion Alder',
            'headline': 'Kubfu → Urshifu',
            'summary': 'Sent directly from Galar Champion Mustard once you prove yourself as Unova Champion! Raises cleanly via Edge EXP into unstoppable Unseen Fist Urshifu (Single Strike Fighting/Dark or Rapid Strike Fighting/Water—and you eventually get BOTH!).',
            'nature': 'Jolly (+Spe / -SpA) or Adamant (+Atk / -SpA)',
            'ability_tip': 'Urshifu’s Unseen Fist punches straight through Protect—wrecking stall and Double-Battle AI across Unova R2 Rematches and all 16 Johto & Mt. Silver challenges!',
            'matchups': 'Shreds Unova League R2 Rematches, Jasmine/Whitney/Pryce/Karen in Johto, and scales all the way to Trainer Red (Lv 95).',
            'key_tms': ['TM08 Bulk Up', 'TM31 Brick Break', 'TM80 Rock Slide', 'TM89 U-turn', 'TM94 Rock Smash', 'TM52 Focus Blast'],
        },
        {
            'species_id': 133, 'form': 0, 'evo_sid': 133, 'evo_fm': 0,
            'level': 64, 'badge': 'POSTGAME CHAMPION GIFT · CASTELIA CITY · HOLDS SOOTHE BELL',
            'giver': 'Amanita · Castelia Street 3F',
            'when': 'Postgame · after Hall of Fame',
            'headline': 'Amanita’s HA Eevee',
            'summary': 'Amanita’s Champion gift Eevee arrives at Lv 64 with its Hidden Ability (Cute Charm), unlocking premier HA paths like Storm Drain Vaporeon, Quick Feet Jolteon, Guts Flareon, Inner Focus Umbreon, and Sap Sipper Leafeon! *(Note: Pixilate Sylveon and Magic Bounce Espeon use Slot 1—so breed/catch a standard Eevee or use Bill’s Slot-1 Eevee for those two!)* Unlimited Tier 5 League Mart Stones let you evolve it immediately.',
            'nature': 'Modest/Timid (Vaporeon, Jolteon, Glaceon, Espeon) · Bold/Calm (Umbreon) · Adamant/Jolly (Flareon, Leafeon)',
            'ability_tip': 'Guts Flareon + Flame Orb and Storm Drain Vaporeon / Sap Sipper Leafeon shine immediately out of the box with Amanita’s Hidden Ability; using an Evolution Stone never locks you out of level-up moves, and the Summary Move Relearner can recall Eevee’s earlier moves too!',
            'matchups': 'Tailor-made postgame wildcard for Unova R2 Rematches, Ultra Space, and all three Johto Acts.',
            'key_tms': ['TM30 Shadow Ball', 'TM29 Psychic', 'TM53 Energy Ball', 'TM105 Dazzling Gleam', 'TM13 Ice Beam', 'TM35 Flamethrower'],
        },
        {
            'species_id': 490, 'form': 0, 'evo_sid': 490, 'evo_fm': 0,
            'level': 1, 'badge': 'POSTGAME MYTHICAL GIFT EGG · HUMILAU CITY',
            'giver': 'Ranger Kate · Humilau Boardwalk',
            'when': 'Postgame · after Hall of Fame',
            'headline': 'Manaphy Egg',
            'summary': 'One of the most rewarding Mythical gifts in the entire game! Manaphy boasts balanced 100/100/100/100/100/100 stats (600 BST), Hydration status immunity in Rain, AND Tail Glow (+3 Special Attack in a single turn!). Also breed Manaphy with Ditto at Route 3 Day-Care to obtain Phione!',
            'nature': 'Timid (+Spe / -Atk) or Modest (+SpA / -Atk)',
            'ability_tip': 'Pair Tail Glow + Surf/Scald + Ice Beam + Energy Ball/Dazzling Gleam to sweep entire Elite Four R2 & Johto rooms—or run Rain Dance + Rest with Hydration for instant full-HP cures!',
            'matchups': 'Obliterates Unova R2 Rematches, Ultra Space bosses, and Johto’s Jasmine, Pryce, Clair, Lance, and Red.',
            'key_tms': ['TM55 Scald', 'TM13 Ice Beam', 'TM53 Energy Ball', 'TM18 Rain Dance', 'TM105 Dazzling Gleam', 'TM29 Psychic'],
        },
        {
            'species_id': 25, 'form': 7, 'evo_sid': 25, 'evo_fm': 7,
            'level': 50, 'badge': 'POSTGAME TOURNAMENT REWARD · DRIFTVEIL PWT',
            'giver': 'Poké Fan · PWT Lobby',
            'when': 'Postgame · PWT Heroes Tournament',
            'headline': 'Cap Pikachu Collection',
            'summary': 'Collector’s Lv 50 Cap Pikachus from the PWT Heroes Tournament—like Cosplay Pikachu, they **cannot evolve into Raichu**, instead boasting **430 BST**, **120 Speed**, and **Underdog** ready for Postgame Unova and Johto challenges.',
            'nature': 'Timid (+Spe / -Atk) or Jolly (+Spe / -SpA)',
            'ability_tip': 'All 8 Cap Pikachus carry **Underdog** (boosts damage against higher-BST opponents) and pair cleanly with a **Light Ball** to double both Attack and Special Attack for Thunderbolt, Volt Tackle, Iron Tail, and Grass Knot OHKOs.',
            'matchups': 'Shines against Johto’s water routes, Falkner, Pryce, and Lance’s Gyarados/Salamence.',
            'key_tms': ['TM24 Thunderbolt', 'TM72 Volt Switch', 'TM86 Grass Knot', 'TM17 Protect', 'TM73 Thunder Wave'],
        },
        {
            'species_id': 1052, 'form': 0, 'evo_sid': 1001, 'evo_fm': 0,
            'level': 5, 'badge': 'COSMIC STORY GIFT · NUVEMA TOWN & P2 LAB',
            'giver': 'Juniper’s Lab · Nuvema Town',
            'when': 'Postgame · after Dreamyard',
            'headline': 'Cosmog → Solgaleo / Lunala',
            'summary': 'Not only does raising Cosmog unlock either Solgaleo (Psychic/Steel, Full Metal Body) or Lunala (Psychic/Ghost, Shadow Shield), completing the Giant Chasm Ultra Wormhole + P2 Laboratory storyline lets you obtain BOTH box Legendaries (one static Lv 80 at Giant Chasm, the opposite gifted Lv 80 at P2 Lab) so you can fuse Dusk Mane or Dawn Wings Necrozma!',
            'nature': 'Jolly/Adamant (Solgaleo) · Timid/Modest (Lunala)',
            'ability_tip': 'Keep Cosmog in the back with Exp. Share until Lv 43 (Cosmoem) → Lv 53; Solgaleo’s Sunsteel Strike and Lunala’s Moongeist Beam both ignore enemy defensive abilities like Sturdy, Multiscale, and Disguise!',
            'matchups': 'Anchor pieces for Ultra Space, Johto Gym Leaders, Indigo Plateau, and Trainer Red.',
            'key_tms': ['TM26 Earthquake', 'TM29 Psychic', 'TM30 Shadow Ball', 'TM13 Ice Beam', 'TM24 Thunderbolt', 'TM35 Flamethrower'],
        },
        {
            'species_id': 1041, 'form': 0, 'evo_sid': 1042, 'evo_fm': 0,
            'level': 40, 'badge': 'ULTRA BEAST GIFT · GIANT CHASM (AFTER 5 ULTRA SPACE RUNS)',
            'giver': 'Soliera · Giant Chasm Crater',
            'when': 'After 5 Ultra Wormhole runs',
            'headline': 'Poipole → Naganadel',
            'summary': 'Teach Poipole Dragon Pulse (via level-up or Move Relearner!) and level up once to evolve into Naganadel—an ultra-fast 121 Speed / 127 SpA Poison/Dragon hyper-sweeper with Nasty Plot and Beast Boost!',
            'nature': 'Timid (+Spe / -Atk) for Speed Beast Boost snowballs, or Modest (+SpA / -Atk)',
            'ability_tip': 'With Timid + 252 SpA / 252 Spe (or Speed higher than SpA), every KO boosts Naganadel’s Speed, making it virtually un-revenge-killable after one Nasty Plot.',
            'matchups': 'Shreds Fairy, Grass, and Dragon bosses across Unova R2 Rematches and Johto Acts I–III; pack Flamethrower/Fire Blast to melt Steel walls.',
            'key_tms': ['TM36 Sludge Bomb', 'TM59 Dragon Pulse', 'TM35 Flamethrower', 'TM24 Thunderbolt', 'TM89 U-turn', 'TM97 Dark Pulse'],
        },
        {
            'species_id': 443, 'form': 0, 'evo_sid': 445, 'evo_fm': 0,
            'level': 1, 'badge': 'BENGA’S REWARD GIFTS · FLOCCESY TOWN',
            'giver': 'Benga · Alder’s House',
            'when': 'After Benga atop Black Tower',
            'headline': 'Benga’s Gible & Dratini',
            'summary': 'Two 600-BST pseudo-legendary titans—BOTH capable of Mega Evolution! Garchomp dominates as a blistering Ground/Dragon Swords Dance sweeper (and Mega Garchomp in Sand), while Multiscale Dragonite sets up Dragon Dance freely against almost anything.',
            'nature': 'Jolly (+Spe / -SpA) for Garchomp · Adamant/Jolly for Dragonite',
            'ability_tip': 'Pair Gible with Exp. Share + Edge EXP for instant leveling; Rough Skin + Rocky Helmet or Scale Shot/Swords Dance makes Garchomp a premier Johto & Mt. Silver carry.',
            'matchups': 'Steamrolls Johto Acts I–III (especially Jasmine, Morty, Falkner, Whitney, and Koga/Bruno/Lance!).',
            'key_tms': ['TM26 Earthquake', 'TM75 Swords Dance', 'TM80 Rock Slide', 'TM35 Flamethrower', 'TM02 Dragon Claw', 'TM71 Stone Edge'],
        },
    ],
    'ch-12': [
        {
            'species_id': 133, 'form': 0, 'evo_sid': 197, 'evo_fm': 0,
            'level': 66, 'badge': 'JOHTO CLASSIC GIFT · GOLDENROD CITY',
            'giver': 'Bill · Goldenrod City',
            'when': 'After meeting Bill in Ecruteak',
            'headline': 'Bill’s Eevee',
            'summary': 'Missed a second Eeveelution earlier? Bill’s Eevee lets you add another tailored specialist—such as Toxic/Foul Play wall **Umbreon**, speedy **Jolteon**, bulky **Vaporeon**, or **Glaceon**—using unlimited Tier 5 League Mart Evolution Stones!',
            'nature': 'Calm/Careful (Umbreon) · Timid (Jolteon/Espeon) · Modest (Sylveon/Glaceon)',
            'ability_tip': 'With unlimited Evolution Stones from the Pokémon League Mart and the Summary Move Relearner, you can evolve Bill’s Eevee immediately and load its full move kit in 60 seconds.',
            'matchups': 'Customize to cover your exact Johto League & Mt. Silver weak spots (Umbreon walls Will/Karen; Jolteon outspeeds Lance’s Gyarados/Salamence).',
            'key_tms': ['TM30 Shadow Ball', 'TM06 Toxic', 'TM24 Thunderbolt', 'TM13 Ice Beam', 'TM105 Dazzling Gleam', 'TM17 Protect'],
        },
    ],
    'ch-13': [
        {
            'species_id': 717, 'form': 5, 'evo_sid': 717, 'evo_fm': 6, 'after_stage': '13.2', 'order': 30,
            'level': 90, 'badge': 'BELL TOWER CLIMAX GIFT · ECRUTEAK CITY',
            'giver': 'AZ · Ecruteak Courtyard',
            'when': 'After the Bell Tower Ho-Oh event',
            'headline': 'AZ’s Eternal Floette',
            'summary': 'One of Boundless Black 2’s coolest exclusive gifts! Eternal Flower Floette arrives at Lv 90 with massive 125 SpA / 128 SpD, its exclusive 140-BP Fairy signature nuke Light of Ruin, AND access to **Mega Floette (675 BST · 159 SpA / 152 SpD)**!',
            'nature': 'Timid (+Spe / -Atk) or Modest (+SpA / -Atk)',
            'ability_tip': 'Because Eternal Flower Floette cannot evolve into Florges, it can EITHER run Mega Floette (675 BST nuke!) OR hold Life Orb / Choice Specs for staggering Light of Ruin + Moonblast + Psychic + Energy Ball coverage.',
            'matchups': 'Erases Karen, Champion Lance (Lv 90), and threatens half of Trainer Red’s Lv 95 Mt. Silver team!',
            'key_tms': ['TM105 Dazzling Gleam', 'TM29 Psychic', 'TM53 Energy Ball', 'TM04 Calm Mind', 'TM17 Protect', 'TM16 Light Screen'],
        },
        {
            'species_id': 236, 'form': 0, 'evo_sid': 106, 'evo_fm': 0, 'after_stage': '13.3', 'order': 20,
            'level': 19, 'badge': 'MARTIAL ARTS GIFT · MT. MORTAR DEPTHS (REQUIRES HM07 WATERFALL)',
            'giver': 'Kiyo · Mt. Mortar',
            'when': 'After HM07 Waterfall',
            'headline': 'Kiyo’s Tyrogue',
            'summary': 'A classic Johto gift with three distinct Redux Fighting builds: Atk > Def gives Unburden/Reckless **Hitmonlee** (blistering High Jump Kick breaker), Def > Atk gives Iron Fist **Hitmonchan** (elemental punch coverage + Drain Punch), and Atk == Def gives Intimidate/Technician **Hitmontop** (Fake Out + Rapid Spin + Triple Axel support)!',
            'nature': 'Jolly/Adamant (Hitmonlee / Hitmonchan) · Impish/Adamant (Hitmontop)',
            'ability_tip': 'Use Vitamins or Tier 2+ Mart EV items before leveling once to steer Atk vs Def cleanly to your chosen Hitmon evolution—Intimidate + Fake Out Hitmontop is an S-tier Double Battle partner!',
            'matchups': 'Destroys Karen’s Dark squad (Ch. 13) and threatens Red’s Snorlax and Blastoise atop Mt. Silver.',
            'key_tms': ['TM31 Brick Break', 'TM80 Rock Slide', 'TM26 Earthquake', 'TM08 Bulk Up', 'TM71 Stone Edge', 'TM52 Focus Blast'],
        },
        {
            'species_id': 147, 'form': 0, 'evo_sid': 149, 'evo_fm': 0,
            'level': 29, 'badge': 'DRAGON MASTER’S TRIAL GIFT · DRAGON’S DEN',
            'giver': 'Dragon Elder · Dragon’s Den',
            'when': 'After beating Clair',
            'headline': 'Extreme Speed Dratini',
            'summary': 'The legendary **Extreme Speed Dratini**! With +2 priority Extreme Speed, Multiscale halving full-HP hits, Dragon Dance setup, AND **Mega Dragonite**, this gift is an unstoppable partner for Indigo Plateau and Trainer Red (Lv 95) atop Mt. Silver!',
            'nature': 'Adamant (+Atk / -SpA) or Jolly (+Spe / -SpA)',
            'ability_tip': 'Multiscale halves damage at full HP. Watch for multi-hit Ice attacks. Pair Heavy-Duty Boots (to keep Multiscale intact through Stealth Rock) or Dragoniteite with Extreme Speed + Dragon Claw/Outrage + Earthquake/Fire Punch.',
            'matchups': 'Sweeps Will, Koga, Bruno, Karen, Lance’s Dragon mirror, AND cleans up Trainer Red’s Pikachu, Venusaur, and Charizard Y with +2 priority Extreme Speed!',
            'key_tms': ['TM26 Earthquake', 'TM02 Dragon Claw', 'TM35 Flamethrower', 'TM24 Thunderbolt', 'TM13 Ice Beam', 'TM80 Rock Slide'],
        },
    ],
}


# ---------------------------------------------------------------------------
# Complete Beginner-to-Master Pokémon Fundamentals & Trainer's School HTML
# Assumes only a very high-level understanding of Pokémon ("catch, 4 moves,
# fire beats grass") and teaches every stat, Nature, IV, EV, Status, Weather,
# Terrain, Hazard, Item, Catching, Breeding, and Redux QoL mechanic cleanly.
# ---------------------------------------------------------------------------
def build_trainers_school_html(cat_logo_fn, item_img_fn, status_icon_fn=None) -> str:
    st_ico = status_icon_fn or (lambda code, title=None: f'<span class="st-badge">{code}</span>')
    phy = cat_logo_fn(1)
    spc = cat_logo_fn(2)
    sta = cat_logo_fn(0)

    # 5x5 Nature Matrix: rows = +10% (Red), cols = -10% (Blue)
    nature_grid = [
        ('Attack',  'Atk', ['Hardy (N)',  'Lonely',     'Adamant ★',  'Naughty',     'Brave ◆']),
        ('Defense', 'Def', ['Bold ★',     'Docile (N)', 'Impish ★',   'Lax',         'Relaxed ◆']),
        ('Sp. Atk', 'SpA', ['Modest ★',   'Mild',       'Bashful (N)','Rash',        'Quiet ◆']),
        ('Sp. Def', 'SpD', ['Calm ★',     'Gentle',     'Careful ★',  'Quirky (N)',  'Sassy ◆']),
        ('Speed',   'Spe', ['Timid ★',    'Hasty',      'Jolly ★',    'Naive',       'Serious (N)']),
    ]
    nat_cells = []
    for r_long, r_short, cols in nature_grid:
        nat_cells.append(
            f'<div class="nat-row-h">'
            f'<span class="nat-lbl-l">+{r_long}</span>'
            f'<span class="nat-lbl-s">+{r_short}</span>'
            f'</div>'
        )
        for c_lbl in cols:
            if '(N)' in c_lbl:
                nm = c_lbl.replace(' (N)', '')
                nat_cells.append(f'<div class="nat-cell is-neu"><span class="nat-nm">{nm}</span><span class="nat-tag">Neutral</span></div>')
            elif '★' in c_lbl:
                nm = c_lbl.replace(' ★', '')
                nat_cells.append(f'<div class="nat-cell is-best"><span class="nat-nm">{nm}</span><span class="nat-star" aria-hidden="true">★</span></div>')
            elif '◆' in c_lbl:
                nm = c_lbl.replace(' ◆', '')
                nat_cells.append(f'<div class="nat-cell is-tr"><span class="nat-nm">{nm}</span><span class="nat-tr-dot" aria-hidden="true">◆</span></div>')
            else:
                nat_cells.append(f'<div class="nat-cell"><span class="nat-nm">{c_lbl}</span></div>')

    return f'''
<section class="ts-section" id="trainers-school">
  <div class="sec-eyebrow">Volume 1 · Part I-B · No Prior Competitive Knowledge Required</div>
  <h2 style="margin:0 0 6px;font-size:23px;font-weight:900">🎓 Trainer’s School: Everything You Need to Know to Master Pokémon</h2>
  <p style="font-size:13px;color:#475569;margin:0 0 16px">
    New to Pokémon’s deeper systems or returning after years away? This plain-English manual explains <b>Stats, Physical vs. Special Moves,
    Natures, IVs, EVs, Status Effects, Stat Boosts, Weather, Terrains, Entry Hazards, Held Items, Mega Evolution, Catching, Breeding, and
    Boundless Black 2 Controls</b> from the ground up.
  </p>

  <!-- 1. STATS & DAMAGE FUNDAMENTALS -->
  <div class="ts-card" id="ts-stats">
    <div class="ts-hdr">1. Stats, Moves &amp; STAB</div>
    <div class="ts-2col">
      <div class="ts-subcard">
        <h5 class="ts-sub">What Every Stat Actually Does</h5>
        <ul class="ts-ul ts-stat-ul">
          <li><b>HP (Hit Points):</b> How much total damage a Pokémon can take before fainting.</li>
          <li><b>Attack (Atk):</b> Powers up <b>Physical</b> moves ({phy}) like Tackle, Earthquake, Crunch, and Close Combat.</li>
          <li><b>Defense (Def):</b> Reduces damage taken from enemy <b>Physical</b> moves ({phy}).</li>
          <li><b>Special Attack (SpA):</b> Powers up <b>Special</b> moves ({spc}) like Flamethrower, Surf, Thunderbolt, and Psychic.</li>
          <li><b>Special Defense (SpD):</b> Reduces damage taken from enemy <b>Special</b> moves ({spc}).</li>
          <li><b>Speed (Spe):</b> Decides who acts first! Even <b>1 extra Speed point</b> lets you strike first every turn (unless a Priority move or Trick Room is active).</li>
          <li><b>BST (Base Stat Total):</b> Sum of all 6 base stats—early-game mons sit around <code>280–350</code>, strong final evolutions sit around <code>500–545</code>, pseudo-legendaries hit <code>600</code>, and Megas/Legendaries reach <code>600–700+</code>.</li>
        </ul>
        <div class="ts-tip-note"><b>Quick Stat Check:</b> Always check whether your Pokémon’s <b>Attack</b> or <b>Sp. Atk</b> is higher before teaching TMs—building around its stronger stat is the single biggest damage upgrade in the game.</div>
      </div>
      <div class="ts-subcard">
        <h5 class="ts-sub">The 3 Move Categories &amp; Damage Multipliers</h5>
        <div class="ts-mini-grid">
          <div class="ts-pill-box"><span class="ts-pill-ico">{phy}</span><div class="ts-pill-txt"><b>Physical:</b> Uses your <b>Attack</b> vs. foe’s <b>Defense</b>. Most make direct contact (triggers Rocky Helmet / Static / Rough Skin).</div></div>
          <div class="ts-pill-box"><span class="ts-pill-ico">{spc}</span><div class="ts-pill-txt"><b>Special:</b> Uses your <b>Sp. Atk</b> vs. foe’s <b>Sp. Def</b>. Ranged beams/waves that safely avoid contact abilities!</div></div>
          <div class="ts-pill-box"><span class="ts-pill-ico">{sta}</span><div class="ts-pill-txt"><b>Status:</b> Deals no direct damage—inflicts Burn/Sleep/Paralysis, boosts stats, heals HP, or sets Weather/Hazards.</div></div>
        </div>
        <div class="ts-callout ts-dmg-rules">
          <b>Golden Rules of Damage:</b>
          <ul class="ts-ul" style="margin-top:4px">
            <li><b>Match Category to Stat:</b> An Alakazam (135 SpA / 50 Atk) hits nearly 3× harder with Special <i>Psychic</i> than Physical <i>Psycho Cut</i>!</li>
            <li><b>STAB (Same-Type Attack Bonus = 1.5×):</b> Whenever a Pokémon uses a move matching one of its own types (e.g., Fire-type using Flamethrower), it deals <b>+50% bonus damage</b> automatically!</li>
            <li><b>Type Effectiveness:</b> Super Effective = <b>2×</b> (or <b>4×</b> if weak on BOTH types!), Not Very Effective = <b>½×</b> (or <b>¼×</b>), Immune = <b>0×</b>. Boundless Black 2 displays rounded effectiveness pills right on every move button!</li>
            <li><b>Priority Moves:</b> Ignore Speed! Common tiers: <code>+1</code> Quick Attack / Aqua Jet / Bullet Punch / Ice Shard / Sucker Punch · <code>+2</code> Extreme Speed · <code>+3</code> Fake Out · <code>+4</code> Protect.</li>
          </ul>
        </div>
      </div>
    </div>
  </div>

  <!-- 2. NATURES -->
  <div class="ts-card" id="ts-natures">
    <div class="ts-hdr">2. Natures (±10% Stats)</div>
    <p class="ts-p">
      Every Pokémon has one of <b>25 Natures</b>. Twenty Natures raise one stat by <b>+10%</b> (shown in <b style="color:#dc2626">RED</b> on the
      in-game Summary screen) and lower another stat by <b>−10%</b> (shown in <b style="color:#2563eb">BLUE</b>). The other five are <b>Neutral</b>
      (no change). HP is never affected by Nature.
    </p>
    <div class="ts-callout" style="margin-bottom:10px">
      <b>The Simple Rule for Picking a Great Nature:</b> Always put the <b>−10% penalty</b> in the attacking stat your Pokémon <i>does not use</i>!
      <br>• <b>Physical Attackers</b> (don’t use Sp. Atk): look for <b>Adamant</b> (+Atk/−SpA) or <b>Jolly</b> (+Spe/−SpA).
      <br>• <b>Special Attackers</b> (don’t use Attack): look for <b>Modest</b> (+SpA/−Atk) or <b>Timid</b> (+Spe/−Atk).
      <br>• <b>Defensive Walls:</b> look for <b>Bold</b> (+Def/−Atk) / <b>Calm</b> (+SpD/−Atk) for special walls, or <b>Impish</b> (+Def/−SpA) / <b>Careful</b> (+SpD/−SpA) for physical walls.
      <br><i>Tip:</i> Don’t stress on Easy or Normal mode—any non-harmful Nature works great! On Challenge mode, avoiding a bad −Atk/−SpA/−Spe nature on your main carry makes a big difference.
    </div>
    <div class="nat-shell">
      <div class="nat-matrix" role="table" aria-label="All 25 Pokemon Natures">
        <div class="nat-corner">
          <span class="nat-ax-up">+10% ↓</span>
          <span class="nat-ax-dn">−10% →</span>
        </div>
        <div class="nat-col-h"><span class="nat-lbl-l">−Attack</span><span class="nat-lbl-s">−Atk</span></div>
        <div class="nat-col-h"><span class="nat-lbl-l">−Defense</span><span class="nat-lbl-s">−Def</span></div>
        <div class="nat-col-h"><span class="nat-lbl-l">−Sp. Atk</span><span class="nat-lbl-s">−SpA</span></div>
        <div class="nat-col-h"><span class="nat-lbl-l">−Sp. Def</span><span class="nat-lbl-s">−SpD</span></div>
        <div class="nat-col-h"><span class="nat-lbl-l">−Speed</span><span class="nat-lbl-s">−Spe</span></div>
        {"".join(nat_cells)}
      </div>
      <div class="nat-legend">
        <span class="nat-leg-item"><i class="nat-leg-swatch leg-best">★</i><span><b>Big 8 Premier</b> — boosts a key stat while lowering an unused attack stat</span></span>
        <span class="nat-leg-item"><i class="nat-leg-swatch leg-tr">◆</i><span><b>Trick Room</b> — lowers Speed for Trick Room teams</span></span>
        <span class="nat-leg-item"><i class="nat-leg-swatch leg-neu">—</i><span><b>Neutral</b> — no stat changes</span></span>
      </div>
    </div>
  </div>

  <!-- 3. IVs & EVs -->
  <div class="ts-card" id="ts-ivev">
    <div class="ts-hdr">3. IVs &amp; EVs Explained</div>
    <div class="ts-2col">
      <div class="ts-subcard">
        <h5 class="ts-sub">🧬 IVs — Individual Values (0 to 31 per Stat)</h5>
        <p class="ts-p">
          Think of <b>IVs</b> as a Pokémon’s <b>natural genetics</b>—randomly rolled from <b>0 (lowest)</b> to <b>31 (perfect)</b> in each of the 6 stats
          the moment you encounter or hatch it. At Level 100, each IV point equals <b>+1 raw stat point</b> (so a 31 Speed IV Pokémon is 31 points faster
          than a 0 Speed IV copy of the exact same species!).
        </p>
        <ul class="ts-ul">
          <li><b>How to Check Your IVs In-Game:</b> Open any Pokémon’s <b>Summary → Page 2 (Pokémon Skills)</b>! By default it displays color-coded IV letter grades beside each stat:
            <span class="iv-g" style="background:#059669">S (31)</span>
            <span class="iv-g" style="background:#16a34a">A+ (29–30)</span>
            <span class="iv-g" style="background:#22c55e">A (26–28)</span>
            <span class="iv-g" style="background:#84cc16">B+ (23–25)</span>
            <span class="iv-g" style="background:#ca8a04">B (20–22)</span>
            <span class="iv-g" style="background:#d97706">B− (17–19)</span>
            <span class="iv-g" style="background:#ea580c">C (11–16)</span>
            <span class="iv-g" style="background:#dc2626">D (0–10)</span>.
            Press <b>L</b> or <b>R</b> on that page to flip into the detailed side-by-side breakdown showing exact <b>Base Stats, EVs, and IVs</b> together.
          </li>
          <li><b>How to Get High IVs Easily:</b> Use the <b>DexNav Radar</b> (chaining guarantees 1–3 perfect <code>31</code> IVs!), catch <b>Static Legendaries</b>, or claim <b>In-Game Trades</b> (every trade in Appendix F comes with multiple <code>31</code> IVs!).</li>
        </ul>
      </div>
      <div class="ts-subcard">
        <h5 class="ts-sub">🏋️ EVs — Effort Values (0 to 252 per Stat · 510 Total)</h5>
        <p class="ts-p">
          Think of <b>EVs</b> as a Pokémon’s <b>workout training</b>. Every Pokémon starts at <b>0 EVs</b> when freshly caught. Every time it gains EXP
          from defeating a Pokémon, it earns <b>+1 to +3 EVs</b> in that defeated species’ strongest stat (e.g., beating fast Zubat/Basculin gives Speed EVs;
          beating bulky Audino gives HP EVs).
        </p>
        <ul class="ts-ul">
          <li><b>The Math:</b> Every <b>4 EVs = +1 stat point at Lv 100</b> (and +0.5 at Lv 50). Each stat caps at <b>252 EVs</b> (+63 points at Lv 100!), and a Pokémon can hold <b>510 EVs total</b>—meaning you can max out <b>two stats (252 / 252)</b> plus <b>4 EVs</b> left over!</li>
          <li><b>How to Check EVs:</b> On <b>Summary → Page 2 (Pokémon Skills)</b>, press <b>L</b> or <b>R</b> to switch from calculated stats + IV grades to the all-in-one <b>Base Stats · EVs · IVs</b> columns (press <b>L</b> or <b>R</b> again to return).</li>
          <li><b>Fast EV Training &amp; Resetting:</b>
            Use <b>Vitamins</b> ({item_img_fn('Protein')} Protein, Calcium, Carbos, HP Up, Iron, Zinc), <b>Wings</b> found on Driftveil/Marvelous Bridge,
            <b>Power Items</b> (+4 EVs per KO), or <b>EV-Reducing Berries</b> (Pomeg, Kelpsy, Qualot, Hondew, Grepa, Tamato) to erase unwanted EVs and retrain!
          </li>
          <li><b>Difficulty Note:</b> In <b>Easy Mode (Classic Rules)</b>, opponents use <b>light organic IVs (1–20) &amp; EVs (0–240)</b> with Neutral Natures (signature Natures saved for the 6 Pinnacle Aces). In <b>Normal Mode</b>, trainers scale smoothly from low early IVs/EVs into the 400s on late iconic battles (with perfect 31 IV / 508 EV saved only for at most one pinnacle Ace). In <b>Challenge Mode</b>, opponents scale higher with competitive Natures, IVs, and up to <b>508 EV</b> spreads!</li>
        </ul>
      </div>
    </div>
  </div>

  <!-- 4. STATUS CONDITIONS & STAT STAGES -->
  <div class="ts-card" id="ts-status">
    <div class="ts-hdr">4. Status &amp; Stat Stages</div>
    <h5 class="ts-sub">The 6 Major Status Conditions (And Their Hidden Effects!)</h5>
    <div class="st-grid">
      <div class="st-card st-brn">
        <div class="st-card-hdr">
          <span class="st-card-ttl">Burn</span>
          <span class="st-hud-pill">{st_ico('BRN', 'Burn')}</span>
        </div>
        <div class="st-card-body">
          <div class="st-effect">−1/16 max HP/turn · Halves Physical Attack (0.5×)</div>
          <p class="st-tip">Burning a Physical boss (Will-O-Wisp / Scald) cuts its damage in half! <i>Guts</i> flips Burn into +50% Attack.</p>
        </div>
        <div class="st-imm"><b>Immune:</b> Fire-types</div>
      </div>
      <div class="st-card st-par">
        <div class="st-card-hdr">
          <span class="st-card-ttl">Paralysis</span>
          <span class="st-hud-pill">{st_ico('PAR', 'Paralysis')}</span>
        </div>
        <div class="st-card-body">
          <div class="st-effect">25% chance to skip turn · Halves Speed (0.5×)</div>
          <p class="st-tip">The most reliable way to slow down fast sweepers so your heavy hitters move first.</p>
        </div>
        <div class="st-imm"><b>Immune:</b> Electric-types (Ground blocks Thunder Wave)</div>
      </div>
      <div class="st-card st-psn">
        <div class="st-card-hdr">
          <span class="st-card-ttl">Poison</span>
          <span class="st-hud-pill">{st_ico('PSN', 'Poison')}</span>
        </div>
        <div class="st-card-body">
          <div class="st-effect">−1/8 max HP every turn (steady chip)</div>
          <p class="st-tip">Consistent passive damage that breaks Focus Sash &amp; Sturdy and doubles Venoshock’s power.</p>
        </div>
        <div class="st-imm"><b>Immune:</b> Poison &amp; Steel-types</div>
      </div>
      <div class="st-card st-tox">
        <div class="st-card-hdr">
          <span class="st-card-ttl">Badly Poisoned</span>
          <span class="st-hud-pill">{st_ico('TOX', 'Badly Poisoned (Toxic)')}</span>
        </div>
        <div class="st-card-body">
          <div class="st-effect">Escalates: 1/16 → 2/16 → 3/16… max HP/turn</div>
          <p class="st-tip">Inflicted by Toxic or 2 layers of Toxic Spikes—melts high-HP walls that stall with Recover or Roost.</p>
        </div>
        <div class="st-imm"><b>Immune:</b> Poison &amp; Steel-types</div>
      </div>
      <div class="st-card st-slp">
        <div class="st-card-hdr">
          <span class="st-card-ttl">Sleep</span>
          <span class="st-hud-pill">{st_ico('SLP', 'Sleep')}</span>
        </div>
        <div class="st-card-body">
          <div class="st-effect">Cannot move for 1–3 turns · 2× catch-rate bonus</div>
          <p class="st-tip">Creates free setup turns and makes tough captures dramatically easier.</p>
        </div>
        <div class="st-imm"><b>Blocks Spore/Powder:</b> Grass-types &amp; {item_img_fn('Safety Goggles')} Safety Goggles</div>
      </div>
      <div class="st-card st-frz">
        <div class="st-card-hdr">
          <span class="st-card-ttl">Freeze</span>
          <span class="st-hud-pill">{st_ico('FRZ', 'Freeze')}</span>
        </div>
        <div class="st-card-body">
          <div class="st-effect">Cannot move · 20% thaw chance each turn</div>
          <p class="st-tip">Any Fire attack (or Scald) thaws the target immediately—and Freeze cannot trigger under Harsh Sun.</p>
        </div>
        <div class="st-imm"><b>Immune:</b> Ice-types</div>
      </div>
    </div>

    <div class="ts-stage-split">
      <div>
        <h5 class="ts-sub">In-Battle Stat Stages (−6 to +6)</h5>
        <p class="ts-p">
          Moves like <b>Swords Dance</b> (+2 Atk), <b>Calm Mind</b> (+1 SpA/+1 SpD), <b>Dragon Dance</b> (+1 Atk/+1 Spe), and Abilities like <b>Intimidate</b>
          (−1 foe Atk on entry) shift a Pokémon’s temporary <b>Stat Stage</b> from <b>−6 to +6</b>.
        </p>
        <div class="stage-grid">
          <div class="stage-cell stage-neg"><span>−6</span><b>0.25×</b></div>
          <div class="stage-cell stage-neg"><span>−2</span><b>0.50×</b></div>
          <div class="stage-cell stage-neg"><span>−1</span><b>0.67×</b></div>
          <div class="stage-cell stage-zero"><span>0</span><b>1.0×</b></div>
          <div class="stage-cell stage-pos"><span>+1</span><b>1.5×</b></div>
          <div class="stage-cell stage-pos"><span>+2</span><b>2.0×</b></div>
          <div class="stage-cell stage-pos"><span>+3</span><b>2.5×</b></div>
          <div class="stage-cell stage-pos"><span>+4</span><b>3.0×</b></div>
          <div class="stage-cell stage-pos stage-max"><span>+6</span><b>4.0×</b></div>
        </div>
      </div>
      <div>
        <div class="ts-callout" style="height:100%">
          <b>Crucial Stat-Stage Rules:</b>
          <ul class="ts-ul" style="margin-top:4px">
            <li><b>Switching Resets Everything:</b> Pulling your Pokémon back to the bench erases both boosts AND drops (great for clearing Intimidate or Draco Meteor −2 SpA drops!).</li>
            <li><b>Stopping Enemy Sweepers:</b> Use <b>Haze</b>, <b>Clear Smog</b>, <b>Roar/Whirlwind</b>, <b>Encore</b> (locks them into their setup move!), or an <b>Unaware</b> Pokémon (ignores all enemy stat boosts!).</li>
            <li><b>Critical Hits</b> ignore enemy Defense boosts AND your own Attack drops!</li>
          </ul>
        </div>
      </div>
    </div>
  </div>

  <!-- 5. WEATHER, TERRAINS & HAZARDS -->
  <div class="ts-card" id="ts-field">
    <div class="ts-hdr">5. Weather, Terrains &amp; Hazards</div>
    <div class="ts-3col">
      <div class="ts-subcard">
        <h5 class="ts-sub">🌦 Weather (5 Turns · 8 w/ Rock)</h5>
        <ul class="ts-ul">
          <li><b>☀️ Sun (Drought / Sunny Day):</b> Fire <b>1.5×</b>, Water <b>0.5×</b>, instant 1-turn Solar Beam, <i>Chlorophyll</i> doubles Speed.</li>
          <li><b>🌧 Rain (Drizzle / Rain Dance):</b> Water <b>1.5×</b>, Fire <b>0.5×</b>, 100% Thunder &amp; Hurricane, <i>Swift Swim</i> doubles Speed <i>(Marlon’s Gym!)</i>.</li>
          <li><b>🌪 Sandstorm (Sand Stream):</b> Chips non-Rock/Ground/Steel 1/16/turn, <b>boosts Rock Sp. Def by 1.5×</b>, <i>Sand Rush</i> doubles Speed while the ability is active.</li>
          <li><b>❄️ Hail / Snow:</b> 100% Blizzard, <i>Slush Rush</i> doubles Speed, enables <b>Aurora Veil</b> (halves all damage!) <i>(Pryce’s Gym!)</i>.</li>
        </ul>
        <div class="ts-tip-note"><b>Pro Tip:</b> Setting your own Weather immediately overwrites an enemy Gym Leader’s Weather!</div>
      </div>
      <div class="ts-subcard">
        <h5 class="ts-sub">⚡ Terrains (5 Turns · Grounded Mons)</h5>
        <ul class="ts-ul">
          <li><b>⚡ Electric Terrain:</b> Grounded Electric moves deal <b>1.3×</b> damage and grounded Pokémon <b>cannot fall asleep</b> <i>(Elesa’s Gym!)</i>.</li>
          <li><b>🌿 Grassy Terrain:</b> Grounded Grass moves deal <b>1.3×</b>, heals 1/16 HP/turn, and <b>halves Earthquake</b> damage!</li>
          <li><b>🔮 Psychic Terrain:</b> Grounded Psychic moves deal <b>1.3×</b> and <b>blocks ALL enemy Priority moves</b> (stops Fake Out &amp; Sucker Punch!).</li>
          <li><b>🌸 Misty Terrain:</b> Halves Dragon-type damage taken and <b>blocks all status conditions</b> for grounded Pokémon.</li>
        </ul>
        <div class="ts-tip-note"><b>Note:</b> Flying-types and <i>Levitate</i> Pokémon float above Terrain effects!</div>
      </div>
      <div class="ts-subcard">
        <h5 class="ts-sub">🪨 Entry Hazards &amp; Removal</h5>
        <ul class="ts-ul">
          <li><b>Stealth Rock:</b> Damages every switching Pokémon based on Rock weakness (12.5% neutral, <b>25%</b> weak, <b>50%</b> 4× weak like Charizard/Volcarona!).</li>
          <li><b>Spikes (1–3 layers):</b> Chips grounded switch-ins for 12.5% / 16.7% / 25% HP.</li>
          <li><b>Toxic Spikes (1–2 layers):</b> Poisons (1) or Badly Poisons (2) grounded switch-ins. <b>Switching in ANY grounded Poison-type absorbs &amp; deletes them!</b> <i>(Huge vs. Roxie!)</i></li>
          <li><b>Sticky Web:</b> Drops grounded switch-ins’ Speed by <b>−1 stage</b> <i>(Burgh’s Gym!)</i>.</li>
        </ul>
        <div class="ts-tip-note"><b>Counterplay:</b> Clear or ignore hazards with <b>Rapid Spin</b>, <b>Defog</b>, <b>Magic Bounce</b>, or {item_img_fn('Heavy-Duty Boots')} <b>Heavy-Duty Boots</b>!</div>
      </div>
    </div>
  </div>

  <!-- 6. ABILITIES, HELD ITEMS, MEGAS & BATTLE FORMATS -->
  <div class="ts-card" id="ts-items">
    <div class="ts-hdr">6. Abilities, Items &amp; Megas</div>
    <div class="ts-2col">
      <div>
        <h5 class="ts-sub">🎒 Essential Held Items Cheat Sheet</h5>
        <ul class="ts-ul">
          <li>{item_img_fn('Leftovers')} <b>Leftovers:</b> Restores 1/16 max HP every turn—gold standard for bulky Pokémon.</li>
          <li>{item_img_fn('Life Orb')} <b>Life Orb:</b> Boosts ALL attack damage by <b>1.3×</b> at the cost of 10% HP recoil (<i>Magic Guard</i> &amp; <i>Sheer Force</i> take ZERO recoil!).</li>
          <li>{item_img_fn('Focus Sash')} <b>Focus Sash:</b> Guarantees survival at 1 HP from any full-HP one-shot KO (once per battle; restored afterward).</li>
          <li>{item_img_fn('Choice Band')} <b>Choice Band / Specs / Scarf:</b> Boosts Attack, Sp. Atk, or Speed by <b>1.5×</b>, but locks you into the first move you pick until you switch out.</li>
          <li>{item_img_fn('Eviolite')} <b>Eviolite:</b> Boosts Defense AND Sp. Def by <b>1.5×</b> on any Pokémon that can still evolve (e.g., Porygon2, Dusclops, Scyther, Golbat, Boldore)!</li>
          <li>{item_img_fn('Assault Vest')} <b>Assault Vest:</b> Boosts Sp. Def by <b>1.5×</b>, but prevents using Status moves.</li>
          <li>{item_img_fn('Rocky Helmet')} <b>Rocky Helmet:</b> Punishes contact attackers for 1/6 of their max HP every hit.</li>
          <li>{item_img_fn('Lum Berry')} <b>Lum / Sitrus / Resist Berries:</b> Lum cures any status once; Sitrus heals 25% HP at half health; Type-Resist Berries (Yache, Chople, Shuca, etc.) halve a super-effective hit once!</li>
        </ul>
      </div>
      <div>
        <h5 class="ts-sub">💎 Abilities, Mega Evolution &amp; Multi-Battles</h5>
        <ul class="ts-ul">
          <li><b>Abilities &amp; Ability Capsules:</b> Every species has 1–2 normal Abilities plus a rare <b>Hidden Ability (HA)</b>. Buy {item_img_fn('Ability Capsule')} <b>Ability Capsules (₽10,000)</b> at Tier 2+ PokéMarts to freely toggle between a Pokémon’s two normal Abilities, and hunt <b>Hidden Grottos</b> or <b>DexNav chains</b> for Hidden Abilities!</li>
          <li><b>Mega Evolution (Unlocks at Gym #3 Burgh):</b> Give a Pokémon its matching Mega Stone (e.g., <i>Blastoisinite</i> on Blastoise) and toggle the Mega icon before choosing a move. You get <b>1 Mega per battle</b>; it adds roughly <b>+100 BST</b>, often changes Type, and activates a powerful Mega Ability (like <i>Mega Launcher</i> on Mega Blastoise!).</li>
          <li><b>Double &amp; Triple Battles:</b> Spread moves that hit multiple foes (Earthquake, Surf, Rock Slide, Dazzling Gleam) deal <b>0.75×</b> damage per target, and Earthquake/Surf/Discharge also hit your own allies unless they are immune (Flying/Levitate/Telepathy/Water Absorb)! <b>Protect</b> is the #1 move in Doubles.</li>
          <li><b>Rotation Battles:</b> Three Pokémon stand on a rotating disc—you can rotate to a fresh teammate AND attack on the exact same turn, so predicting resistances is key!</li>
        </ul>
      </div>
    </div>
  </div>

  <!-- 7. CATCHING, EVOLUTION, BREEDING & BOUNDLESS BLACK 2 CONTROLS -->
  <div class="ts-card" id="ts-qol">
    <div class="ts-hdr">7. Catching, Evolution &amp; QoL</div>
    <div class="ts-2col">
      <div>
        <h5 class="ts-sub">🎯 Catching, DexNav &amp; Breeding</h5>
        <ul class="ts-ul">
          <li><b>Maximizing Catch Odds:</b> Lower HP into the red (<b>False Swipe</b> leaves 1 HP safely!) and inflict <b>Sleep</b> (2× bonus) or <b>Paralysis</b> (1.5× bonus). In Boundless Black 2, the <b>Battle Bag displays the exact live <code>XX%</code> catch probability</b> right on every Poké Ball!</li>
          <li><b>Best Specialty Balls:</b> {item_img_fn('Quick Ball')} <b>Quick Ball</b> (5× on Turn 1), {item_img_fn('Dusk Ball')} <b>Dusk Ball</b> (3.5× in caves or at night), {item_img_fn('Net Ball')} <b>Net Ball</b> (3.5× on Water/Bug), {item_img_fn('Timer Ball')} <b>Timer Ball</b> (up to 4× in long Legendary battles).</li>
          <li><b>DexNav Radar (Bottom Screen):</b> Scan ANY species in your current area—even ones you haven’t caught yet! Chaining encounters boosts <b>Hidden Ability odds, Egg Moves, guaranteed 31 IVs, and Shiny chance</b>.</li>
          <li><b>Breeding (Route 3 Day-Care):</b> Leave a Male + Female of the same Egg Group (or ANY breedable Pokémon + <b>Ditto</b>) to hatch Eggs. Holding an <b>Everstone</b> passes down the holder’s exact Nature!</li>
        </ul>
      </div>
      <div>
        <h5 class="ts-sub">✨ Evolution, Move Relearner &amp; Redux Shortcuts</h5>
        <ul class="ts-ul">
          <li><b>No Trade-Evo Hassle:</b> Classic trade evolutions work solo using a {item_img_fn('Linking Cord')} <b>Linking Cord</b> (or by using the evolution item directly—like Metal Coat on Onix/Scyther!).</li>
          <li><b>Delayed Evolution vs. Evolution Stones:</b> Delaying a level-up evolution often lets your Pokémon learn key moves <b>2–5 levels earlier</b>. By contrast, evolving with an <b>Evolution Stone or Item</b> never slows down your level-up moves—and the built-in <b>Pokémon Summary Move Relearner</b> can recall moves from earlier evolutionary stages anytime (no trip to Mistralton required)!</li>
          <li><b>SELECT Quick Menu:</b> Press <b>SELECT</b> anywhere in the overworld for instant <b>Portable PC</b>, persistent <b>Change Season</b> (Spring/Summer/Autumn/Winter/Auto), and <b>Auto Run</b>!</li>
          <li><b>Battle HUD &amp; Level Caps:</b> Battle Type Icons stay visible at all times, Move buttons show live effectiveness pills, fleeing a wild Shiny triggers a safety warning, and <b>Edge EXP</b> prevents accidentally overleveling past the current Gym’s Level Cap!</li>
        </ul>
      </div>
    </div>
  </div>

  <!-- LESSON 8: SHINY POKEMON -->
  <div class="ts-card" id="ts-shiny">
    <div class="ts-hdr" style="background:linear-gradient(90deg,#78350f 0%,#b45309 50%,#0f172a 100%)">8. ✨ Shiny Odds &amp; Hunting</div>
    <p class="ts-p">
      A <b>Shiny Pokémon</b> is a rare, alternate-colored variant of any species, Regional Form, or Mega Evolution—from classic gold-and-red <b>Red Gyarados</b> and black <b>Mega Charizard / Rayquaza</b> to alternate Gen 9 Paradox palettes.
      When a Shiny Pokémon appears in battle (or is sent out), it bursts with a distinctive <b>glittering star animation &amp; audio chime</b>, and displays a <b>red star (★)</b> icon on its Summary screen.
      <b>Shininess is purely cosmetic:</b> Shiny Pokémon have the exact same Base Stats, Types, Abilities, and movepools as standard Pokémon—their thrill is rarity, style, and collector prestige!
      <em>(Tip: You can compare every single Pokémon’s Normal and ✨ Shiny DS sprite side-by-side inside <a href="#vol2-dex" style="color:#b45309;font-weight:800">Volume 2: National Pokédex</a>!)</em>
    </p>
    <div class="ts-2col">
      <div class="ts-subcard" style="background:#fffbeb;border-color:#fcd34d">
        <h5 class="ts-sub" style="color:#92400e">🌟 Shiny Odds &amp; Built-In Safety Features</h5>
        <ul class="ts-ul">
          <li><b>Generous Wild Shiny Odds:</b> Wild encounters roll multiple extra checks for shininess—and shimmering Overworld Shiny spots share those same boosted odds—making Shiny Pokémon exciting discoveries during a normal adventure!</li>
          <li><b>Overworld Sparkle &amp; Sound Cue:</b> Shiny wild spots sparkle brightly and chime in the overworld so you’ll never walk past a Shiny in tall grass or caves.</li>
          <li><b>Live DexNav Shiny Display (Always ON):</b> Your live chain count and exact current shiny probability appear automatically on the DexNav R-search panel whenever you scan or chain a route species.</li>
          <li><b>Wild Shiny Escape Lock:</b> Accidentally tapping <b>Run</b> against a wild Shiny triggers a built-in safety confirmation (<em>“A wild shiny Pokémon! Run away anyway?”</em>) so you can never lose one to muscle memory.</li>
          <li><b>{item_img_fn('Shiny Charm')} Shiny Charm:</b> Completing your Pokédex unlocks the Shiny Charm Key Item, stacking extra shiny rolls on top of every wild encounter, DexNav hunt, and Day-Care Egg!</li>
        </ul>
      </div>
      <div class="ts-subcard">
        <h5 class="ts-sub">🎯 All 4 Dedicated Shiny-Hunting Methods</h5>
        <ul class="ts-ul">
          <li><b>1. DexNav Chaining (Built-In Boosted Odds):</b> Open the touchscreen <b>DexNav</b> radar and chain any route species (no need to have caught it first!). Boosted chaining odds are always active automatically: <b>Search Level + Shiny Charm + 4% boost + extra rolls on every 5th, 50th, and 100th chain!</b></li>
          <li><b>2. Fast Route &amp; Overworld Hunting:</b> Rare species, regional forms, and wild starters appear reliably across Unova and Johto, making target-hunting your favorite Shiny smooth and rewarding.</li>
          <li><b>3. Masuda Method Breeding (Route 3 Day-Care):</b> Pairing two Pokémon of different language origins multiplies Egg shiny rolls—combine with an <b>Everstone</b> to lock in your target Nature!</li>
          <li><b>4. Guaranteed Shinies &amp; Soft-Resetting Statics:</b> Don’t miss guaranteed Shiny <b>Red Gyarados</b> (Lake of Rage, Lv 72), Shiny <b>Haxorus</b> (Nature Preserve), and <b>Benga’s Shiny Gible / Dratini</b> rewards—plus you can save right in front of static Legendaries &amp; Gifts to soft-reset!</li>
        </ul>
      </div>
    </div>
  </div>
</section>
'''


# ---------------------------------------------------------------------------
# Full-Page Faction, Character, Story Beat & Iconic Battle Dossiers (Ch. 1-13)
# Every battle roster listed in `trainer_ids` is decoded LIVE from the compiled
# ROM (trainers_unova.json / trainers_johto.json / a/0/9/1 + a/0/9/2)!
# ---------------------------------------------------------------------------
CHAPTER_STORY_DOSSIERS: dict[str, list[dict]] = {
    'ch-1': [
        {
            'zid': 427, 'after_stage': '1.1', 'order': 20,
            'kind': 'VERY FIRST BATTLE · ASPERTIA LOOKOUT', 'accent': '#b91c1c', 'badge': 'RIVAL BATTLE #1 · Lv 5',
            'title': 'Rival Hugh #1',
            'subtitle': 'Aspertia Lookout · First Battle',
            'portraits': ['hugh'],
            'story': (
                'The moment you receive your Starter Pokémon and Pokédex from Bianca atop Aspertia City Lookout (Map Pin ★1), your childhood friend Hugh bursts up the stairs (Map Pin E1) eager to test both of your new partners in your very first Pokémon battle! Hugh carries a burning personal grudge: five years ago, Team Plasma broke into his family’s home and stole the Purrloin his late grandfather caught for his little sister. He always picks the starter with a type advantage against yours—and this Level 5 clash opens a 5-battle rivalry spanning Aspertia (Lv 5) → Floccesy Ranch (Lv 8) → Driftveil PWT (Lv 35) → Undella (Lv 43) → Victory Road (Lv 59, Mega Scrafty!).'
            ),
            'bullets': [
                ('Starter Matchup:', 'Select your starter below to see Hugh’s exact Lv 5 counter-starter (Tepig vs. Snivy, Oshawott vs. Tepig, or Snivy vs. Oshawott).'),
                ('Opening Battle Tip:', 'Both you and Hugh start fair at Lv 5 with basic early-game moves—trade Tackle/Scratch with your stat-drop move (Tail Whip/Leer) and pop a Potion if needed!'),
            ],
            'trainer_ids': [161, 162, 163],
            'tip': 'Win or lose, Bianca heals your Pokémon afterward and invites you north onto Route 19 for her catching tutorial and DexNav briefing!',
        },
        {
            'zid': 445, 'order': 10,
            'kind': 'RIVAL SHOWDOWN #2 · FLOCCESY RANCH', 'accent': '#b91c1c', 'badge': 'FLOCCESY RANCH · Lv 8',
            'title': 'Rival Hugh #2',
            'subtitle': 'Floccesy Ranch · Scraggy Debut',
            'portraits': ['hugh'],
            'story': (
                'Stepping onto Floccesy Ranch triggers your second showdown with Hugh! Since Aspertia Lookout, he has already recruited his signature '
                'core—Scraggy (which eventually Mega Evolves into Mega Scrafty!) and Yamper (later Boltund)—alongside his Lv 8 Starter. '
                'Defeat him to join forces searching the ranch’s back woods for the missing Herdier and confronting your very first Neo Team Plasma Grunt!'
            ),
            'bullets': [('Tag-Battle Partner Ahead:', 'After this duel, Hugh also fights BESIDE you in Castelia Sewers and the Plasma Frigate—healing your party between every encounter!')],
            'trainer_ids': [166, 167, 168],
            'tip': 'Watch out for Scraggy’s Intimidate bulk early—a Fairy, Flying, or Fighting teammate from Route 20 or Floccesy Ranch (like Azurill, Rookidee, Riolu, or Machop) handles his Scraggy line cleanly!',
        },
        {
            'zid': 445, 'order': 20,
            'kind': 'FACTION DOSSIER', 'accent': '#1e293b', 'badge': 'VILLAIN SYNDICATE INTRODUCED · FLOCCESY RANCH',
            'title': 'Team Plasma',
            'subtitle': 'Old Idealists vs. Neo Conspirators',
            'portraits': ['plasma_m', 'plasma_f'],
            'story': (
                'When you corner the black-clad Grunt stealing a Herdier in the back woods of Floccesy Ranch, you are witnessing the return of '
                'Unova’s most notorious organization: Team Plasma. Two years before your journey begins, Team Plasma preached “Pokémon Liberation” '
                'across Unova under their charismatic young king, N, and his scheming adoptive father, Ghetsis—one of the Seven Sages. '
                'While N genuinely believed Pokémon suffered under Trainers, Ghetsis secretly planned to disarm the entire region so only he would command Pokémon. '
                'When Unova’s previous Champion defeated N and Ghetsis at the Pokémon League, Team Plasma shattered into two bitter factions.'
            ),
            'bullets': [
                ('Old Team Plasma (White Tunics · Led by Sage Rood & N’s Followers):', 'Genuinely repented after learning of Ghetsis’s deception. They now live peacefully in Driftveil City caring for rescued Pokémon and opposing Ghetsis.'),
                ('Neo Team Plasma (Black Tactical Uniforms):', 'Abandoned all pretense of “liberation.” Operating in coordinated raids across Unova, they now openly steal Pokémon to fund a larger plot you will uncover as your badge journey unfolds.'),
                ('Why They Matter to Your Journey:', 'From Floccesy Ranch onward, Neo Team Plasma escalates from Poison/Dark grunts into elite commanders and tactical boss encounters.'),
            ],
            'trainer_ids': [],
            'tip': 'Neo Team Plasma Grunts favor Dark, Poison, and Steel types—Fighting, Ground, and Fairy teammates cleave through their squads all game long.',
        },
    ],
    'ch-3': [
        {
            'zid': 495,
            'kind': 'TAG BATTLE · CASTELIA SEWERS', 'accent': '#0284c7', 'badge': 'MULTI BATTLE · Lv 19',
            'title': 'Sewers Tag Battle',
            'subtitle': 'You & Hugh vs. Team Plasma',
            'portraits': ['hugh', 'colress'],
            'story': (
                'Deep in Castelia Sewers, Hugh fights beside you in a Multi Battle against the two Neo Team Plasma Grunts listed below. Once they’re beaten, Gym Leader Burgh arrives—and a sharply dressed researcher with a swirling blue-and-gold lock of hair steps out of the Relic Passage stairs: Colress. Unlike Ghetsis, Colress has zero interest in ruling Unova—his sole obsession is a single scientific question: “What brings out the absolute maximum potential of a Pokémon—the bond with a Trainer, or technological control?” He aligns with Neo Team Plasma solely because they fund his Colress Machine experiments, setting up a philosophical rivalry that will test your team at key turning points across Unova!'
            ),
            'bullets': [('Tag Partner:', 'Hugh fights beside you with Scraggy, Yamper, and his Lv 20 starter, and heals your party after every Sewers battle.'), ('Foreshadowing:', 'Colress invites you north onto Route 4 so he can test your bond personally in battle.')],
            'trainer_ids': [342, 356],
            'tip': 'Grab the Safety Goggles and Fire Stone inside Castelia Sewers before leaving—both pay off immediately against Burgh’s Mega Scizor.',
        },
    ],
    'ch-4': [
        {
            'zid': 326, 'after_stage': '4.1', 'order': 50,
            'kind': 'STORY BATTLE DOSSIER', 'accent': '#0369a1', 'badge': 'MANDATORY STORY BOSS · ROUTE 4 · Lv 26',
            'title': 'Colress #1',
            'subtitle': 'Route 4 · Sleeping Crustle Test',
            'portraits': ['colress'],
            'story': (
                'Halfway up Route 4’s sandy highway, a cluster of sleeping Crustle blocks the road north. Colress arrives, activates his experimental Colress Machine '
                'to jolt them awake with artificial waves, and immediately challenges you to a 4-Pokémon Steel/Electric/Psychic test battle (Lv 26)!'
            ),
            'bullets': [
                ('Colress’s Signature Style:', 'Steel/Electric resistance cores paired with Psychic trickery (Magnemite, Elgyem, Metang, Klink). Ground and Fire moves slice straight through his entire squad!'),
                ('Before the roadblock:', 'Bring Drilbur from Relic Passage or evolve a Route 20 Lechonk. Scraggy can break screens with Brick Break. Desert Resort opens after this fight.'),
            ],
            'trainer_ids': [358],
            'tip': 'Ground-types completely shut down Magnemite, Metang, and Klink—bring a Dark or Bug attack for Elgyem and you’ll breeze past Colress.',
        },
        {
            'zid': 62, 'order': 10,
            'kind': 'ICONIC DOUBLE BATTLE · NIMBASA CITY', 'accent': '#1e3a8a', 'badge': 'GEAR STATION ENTRANCE · Lv 27',
            'title': 'Ingo & Emmet',
            'subtitle': 'Gear Station · Tag Double Battle',
            'portraits': ['ingo', 'emmet'],
            'story': (
                'Outside Nimbasa City’s Gear Station, twin Subway Masters Ingo and Emmet invite you and Rosa/Nate into a lively Multi-Battle! '
                'It is your first big taste of coordinated Double Battle tactics—watch for Accelgor/Escavalier synergy alongside Carkol, Boldore, Bellibolt, and Gurdurr.'
            ),
            'bullets': [
                ('Subway Boss Ingo (Lv 27):', 'Carkol, Accelgor, Boldore — Water and Ground obliterate his Rock/Fire pair; Fire/Flying sweeps Accelgor.'),
                ('Subway Boss Emmet (Lv 27):', 'Escavalier, Bellibolt, Gurdurr — Fire melts 4×-weak Escavalier; Ground shuts down Bellibolt.'),
            ],
            'trainer_ids': [732, 733],
            'tip': 'Focus down one side first with spread moves (Bulldoze / Rock Slide) so you turn the Multi-Battle into a 2-on-1 advantage!',
        },
    ],
    'ch-5': [
        {
            'zid': 96,
            'kind': 'FACTION CLASH & STORY BEAT', 'accent': '#475569', 'badge': 'EX-PLASMA SANCTUARY · DRIFTVEIL CITY · Lv 32',
            'title': 'Sage Rood',
            'subtitle': 'Driftveil Ex-Plasma Sanctuary',
            'portraits': ['rood'],
            'story': (
                'Sage Rood—one of the original Seven Sages, who now leads the white-robed Old Plasma veterans and protects Pokémon abandoned during the schism—waits on Driftveil’s northwest hill and challenges you to a Lv 32 test battle to see if your Pokémon truly trust you; passing earns you N’s Illusion Zorua!'
            ),
            'bullets': [
                ('Sage Rood (Lv 32):', 'Fields a Psychic/Normal control squad (Swoobat, Bronzor, Slowking, Stoutland)—Dark and Ghost attackers shred three of his four Pokémon.'),
            ],
            'trainer_ids': [346],
            'tip': 'Dark-types (Krokorok, Zorua, Scraggy) dominate Rood’s Bronzor/Swoobat/Slowking core. Bring Fighting coverage for Stoutland.',
        },
        {
            'zid': 96, 'placement': 'post_gym', 'after_stage': '5.4', 'order': 10,
            'kind': 'RIVAL MILESTONE #3 · POST-GYM 5', 'accent': '#b91c1c', 'badge': 'POKÉMON WORLD TOURNAMENT · Lv 35',
            'title': 'Rival Hugh #3',
            'subtitle': 'Driftveil PWT Knockout Semifinal',
            'portraits': ['hugh'],
            'story': (
                'Immediately after earning the Quake Badge, Clay invites you, Hugh, and Cheren to enter the Driftveil Tournament at the Pokémon World Tournament—and you cross paths with Hugh in the bracket, before a surprise Team Plasma alert pulls everyone down to the southern harbor!'
            ),
            'bullets': [('Tournament Rosters:', 'The PWT uses its own tournament teams, so Hugh’s bracket team isn’t listed here.'), ('Next Beat — Harbor Raid:', 'Winning the Driftveil Tournament sends you, Hugh, and Cheren straight onto the docked Plasma Frigate below!')],
            'trainer_ids': [],
            'tip': 'You get a free full heal between PWT rounds!', 'anchor': 'sd-hugh-pwt', 'rival_slug': 'hugh-3',
        },
    ],
    'ch-7': [
        {
            'zid': 412,
            'kind': 'RIVAL SHOWDOWN #4 · UNDELLA TOWN', 'accent': '#b91c1c', 'badge': 'UNDELLA TOWN ARRIVAL · Lv 43',
            'title': 'Rival Hugh #4',
            'subtitle': 'Undella Town · Five-Pokémon Ambush',
            'portraits': ['hugh'],
            'story': (
                'The moment you step out of Reversal Mountain’s heat into breezy coastal Undella Town, Hugh intercepts you with a team of five! '
                'He adds Unfezant, an Elemental Monkey (Simipour/Simisage/Simisear), and Bouffalant alongside Scrafty and his Lv 43 starter.'
            ),
            'bullets': [
                ('Heal Before Entering:', 'Hugh triggers right near the western entrance—visit Reversal Mountain’s Bianca heal or heal up before crossing the Undella Town border!'),
            ],
            'trainer_ids': [378, 379, 380],
            'tip': 'Bring Fighting or Fairy coverage for Scrafty/Bouffalant and Rock/Electric coverage for Unfezant.',
        },
        {
            'zid': 120, 'placement': 'post_gym', 'after_stage': '7.5', 'order': 10,
            'kind': 'OPELUCID DEEP FREEZE · BEAT 2 OF 3', 'accent': '#1d4ed8', 'badge': 'OPELUCID SQUARE · Lv 51',
            'title': 'Sage Zinzolin',
            'subtitle': 'Opelucid City · Sub-Zero Siege',
            'portraits': ['zinzolin'],
            'story': (
                'After clearing the Neo Team Plasma vanguard on the frozen plaza, Sage Zinzolin steps forward himself with a lethal Hail/Snow hyper-offense squad!'
            ),
            'bullets': [
                ('Sage Zinzolin’s Snow Core:', 'Abomasnow sets instant weather for Cryogonal, Cetitan, and fast Weavile—Fire, Fighting, and Steel types crush his entire roster.'),
            ],
            'trainer_ids': [584],
            'tip': 'Heal immediately after clearing the Plaza Grunts before engaging Zinzolin—watch for Weavile’s priority Ice Shard!',
        },
        {
            'zid': 120, 'placement': 'post_gym', 'after_stage': '7.6', 'order': 10,
            'kind': 'OPELUCID DEEP FREEZE · BEAT 3 OF 3', 'accent': '#334155', 'badge': 'DNA SPLICERS AMBUSH · Lv 50',
            'title': 'Shadow Triad',
            'subtitle': 'Opelucid · DNA Splicers Ambush',
            'portraits': ['shadow'],
            'story': (
                'Even after you defeat Sage Zinzolin in the frozen square, the battle for Opelucid isn’t over! The enigmatic Shadow Triad—three silent ninjas '
                'fiercely loyal to Ghetsis—ambush you outside Drayden’s mansion to buy time while their comrades make off with the stolen DNA Splicers, '
                'forcing you to race east through the Marine Tube toward Humilau City!'
            ),
            'bullets': [
                ('Dark/Fighting/Steel Assassins:', 'Sneasler, Bisharp, Absol, and Kingambit hit fast and hard—Fighting moves smash Bisharp, Absol, and Kingambit for 4×/2×, while Ground or Psychic stops Sneasler.'),
            ],
            'trainer_ids': [583],
            'tip': 'A bulky Ground or Fighting lead sweeps the Shadow Triad cleanly—after this clash, Cheren directs you east to Undella Bay’s Marine Tube!',
        },
    ],
    'ch-8': [
        {
            'zid': 465,
            'kind': 'GALAR CAMEO · MEGA STONE!', 'accent': '#0284c7', 'badge': 'HUMILAU BOARDWALK · Lv 50 · BLASTOISINITE G',
            'title': 'Nessa',
            'subtitle': 'Galar’s Raging Wave Water Ace',
            'portraits': ['nessa'],
            'story': (
                '“Hey there! I’m Nessa, the Water-type Gym Leader from Galar!” Humilau City’s sunlit ocean boardwalks hide an exciting cameo: Nessa is '
                'vacationing in Unova (Map Pin E1) and challenges you to a Rain-infused showdown featuring Drizzle Pelipper, Golisopod, and Water/Steel Blastoise. '
                'Defeat her to claim Blastoisinite G—and get a sharp warm-up right before Marlon’s Gym!'
            ),
            'bullets': [
                ('Rain Synergy:', 'Pelipper sets Drizzle immediately for Golisopod and Blastoise—Electric and Grass attackers shine.'),
                ('Mega Stone Reward:', 'Winning awards Blastoisinite G on the spot!'),
            ],
            'trainer_ids': [858],
            'tip': 'Grab Humilau’s In-Game Trade (Bold Rocky Helmet Regenerator Tangrowth!) right in town—keep it away from Pelipper’s Hurricane. Bring two healthy leads for Nessa’s Double Battle.',
        },
        {
            'zid': 516, 'placement': 'post_gym', 'after_stage': '8.3', 'order': 10,
            'kind': 'PLASMA FRIGATE RAID · BEAT 1 OF 2', 'accent': '#0891b2', 'badge': 'FRIGATE CONTROL ROOM · Lv 52',
            'title': 'Zinzolin Rematch',
            'subtitle': 'Plasma Frigate · Bridge Assault',
            'portraits': ['zinzolin'],
            'story': (
                'After defeating Marlon and using Colress’s Colress Machine on Route 22 to wake the sleeping Crustle inside Seaside Cave B1F, you and Hugh '
                'storm the docked Plasma Frigate! Deep inside the warship’s command bridge, Sage Zinzolin returns at full 5-Pokémon strength (Lv 52: Abomasnow, '
                'Cryogonal, Avalugg, Cetitan, Weavile) in a desperate bid to keep Kyurem’s engine online.'
            ),
            'bullets': [
                ('Expanded 5-Pokémon Snow Squad:', 'Avalugg joins Zinzolin’s core as a physical wall—special Fire and Fighting moves melt through both Avalugg and Abomasnow!'),
            ],
            'trainer_ids': [497],
            'tip': 'Hugh fights alongside you and heals your party between deck encounters—bring Special Fire/Fighting coverage to clear Zinzolin quickly!',
        },
        {
            'zid': 516, 'placement': 'post_gym', 'after_stage': '8.4', 'order': 10,
            'kind': 'PLASMA FRIGATE RAID · BEAT 2 OF 2', 'accent': '#0f172a', 'badge': 'FRIGATE UPPER DECK · Lv 52 · MALAMARITE',
            'title': 'Shadow Triad',
            'subtitle': 'Plasma Frigate · 3-Assassin Gauntlet',
            'portraits': ['shadow'],
            'story': (
                'Pushing past Zinzolin onto the Plasma Frigate’s upper deck triggers one of Unova’s most emotional story reveals: all three Shadow Triad members '
                'surround you and Hugh—and one of them releases a cold, battle-hardened Liepard that Hugh instantly recognizes as his little sister’s stolen '
                'Purrloin! Prepare for all three Shadow Triad rosters (Lv 52) listed below and claim Malamarite before the warship blasts off for Giant Chasm.'
            ),
            'bullets': [
                ('Three Distinct Ninja Squads:', 'Switch between Triad #1 (Sneasler/Accelgor/Bisharp/Malamar), Triad #2 (Ninjask/Escavalier/Bisharp/Accelgor), and Triad #3 (Ghost core: Sableye/Dusknoir/Gengar/Banette).'),
                ('Reward & Next Destination:', 'Clearing the Frigate Deck awards Malamarite and opens the final road north to Giant Chasm in Chapter 9!'),
            ],
            'trainer_ids': [348, 498, 499],
            'tip': 'Fire sweeps Triad #2’s Bug/Steel roster (Ninjask/Escavalier/Bisharp/Accelgor), while Dark/Ghost handles Triad #3’s Ghost squad!',
        },
    ],
    'ch-9': [
        {
            'zid': 594,
            'kind': 'UNOVA FINALE STORY DOSSIER · RIVAL #5', 'accent': '#7c3aed', 'badge': 'VICTORY ROAD SUMMIT · Lv 59 · SCRAFTINITE',
            'title': 'Ghetsis & Hugh #5',
            'subtitle': 'Victory Road · Final Rival Clash',
            'portraits': ['ghetsis', 'colress', 'hugh'],
            'story': (
                'Everything Unova has built toward explodes in Giant Chasm! Aboard the landed Plasma Frigate, Colress (Lv 57, Mega Metagross—full Milestone Spread above) finally concedes that true Pokémon-Trainer bonds surpass cold control and hands you the keys to stop Ghetsis. On deck, Hugh finally defeats the Shadow Triad and brings his sister’s Liepard home at last. Deep inside Giant Chasm’s icy crater, a furious Ghetsis commands Kyurem to freeze you alive—only for N to swoop down from the skies atop his Legendary Dragon to shield you! After Ghetsis forcibly fuses Kyurem into White/Black Kyurem and loses his final Mega Malamar showdown (Lv 57), Neo Team Plasma collapses forever. On Victory Road’s summit trail, Hugh meets you one final time at Lv 59—unleashing Mega Scrafty and awarding you Scraftinite before the Pokémon League!'
            ),
            'bullets': [
                ('Hugh’s Victory Road Climax #6 (Lv 59):', 'Select your starter below to inspect Hugh’s final 6-Pokémon roster led by Mega Scrafty! Defeating him awards Scraftinite and HM05 Waterfall.'),
                ('League Plaza Statue Briefings:', 'Before entering the Elite Four chambers, read the Plaza Statue outside for per-room tactical briefings on Shauntal, Grimsley, Marshal, Caitlin, and Champion Iris.'),
            ],
            'trainer_ids': [684, 685, 686],
            'tip': 'Fairy-types smash Hugh’s Mega Scrafty (4× weak to Fairy!) while Ground/Water/Electric check his Boltund and Emboar/Simisear.',
        },
    ],
    'ch-10': [
        {
            'zid': 389, 'order': 10,
            'kind': 'UNOVA POSTGAME REMATCH · NUVEMA TOWN', 'accent': '#16a34a', 'badge': 'JUNIPER’S LAB · Lv 66',
            'title': 'Bianca Rematch',
            'subtitle': 'Nuvema Town · Postgame Rematch',
            'portraits': ['bianca'],
            'story': (
                'Returning to Nuvema Town as Unova’s new Champion lets you pick up your postgame Cosmog lead at Professor Juniper’s Lab—and test your '
                'Hall of Fame squad against Bianca! Now fielding a balanced 5-Pokémon Lv 66 team (Stoutland, Chandelure, Musharna, an Elemental Monkey, and '
                'her fully evolved Unova Starter), Bianca is one of the best warm-ups before diving into the Alola and Johto postgame arcs.'
            ),
            'bullets': [
                ('Starter-Synced Roster:', 'Select your starter below to view Bianca’s matching Lv 66 final-stage starter and monkey pairing.'),
            ],
            'trainer_ids': [706, 707, 708],
            'tip': 'Dark and Ghost coverage slices through Chandelure and Musharna while Fighting cleans up Stoutland!',
        },
        {
            'zid': 319, 'order': 10,
            'kind': 'UNOVA POSTGAME REMATCH · ROUTE 5', 'accent': '#2563eb', 'badge': 'FORMER RIVAL SPARRING · Lv 58',
            'title': 'Cheren Rematch',
            'subtitle': 'Route 5 · Original Journey Squad',
            'portraits': ['cheren'],
            'story': (
                'Once you are Unova’s Champion, Cheren meets you for an all-out postgame exhibition using the team from his original journey two years ago! '
                'Switch your starter below to preview his exact Lv 58 trio (Liepard, Gigalith, and his matching Unova Starter).'
            ),
            'bullets': [
                ('Great Postgame Warm-Up:', 'Fighting and Ground moves cover Liepard and Gigalith cleanly while earning quick EXP for new postgame recruits.'),
            ],
            'trainer_ids': [709, 710, 711],
            'tip': 'Watch out for Gigalith’s Sturdy + Rock STAB—a multi-hit move or Ground sweeper ends the match in seconds.',
        },
        {
            'zid': 6, 'order': 10,
            'kind': 'UNOVA POSTGAME · STRIATON RESTAURANT', 'accent': '#0f766e', 'badge': 'STRIATON CITY · Lv 66',
            'title': 'Striaton Triplets',
            'subtitle': 'Chili, Cress & Cilan Reunited',
            'portraits': ['chili', 'cress', 'cilan'],
            'story': (
                'At Striaton City’s iconic Restaurant, former Gym Leaders Chili, Cress, and Cilan invite Unova’s new Champion for a high-powered culinary '
                'exhibition! Each brother commands an upgraded Lv 66 monotype trio anchored by their signature Elemental Monkey alongside elite partners '
                '(Arcanine/Darmanitan, Basculegion/Slowking, and Lilligant/Ferrothorn). Use the tabs below to inspect each brother’s roster individually.'
            ),
            'bullets': [
                ('Chili (Fire · Lv 66):', 'Intimidate Arcanine, Reckless Darmanitan, and Solar Power Simisear—Rock and Water sweep cleanly.'),
                ('Cress (Water · Lv 66):', 'Swift Swim Basculegion, Regenerator Slowking, and Simipour—Electric and Grass shine.'),
                ('Cilan (Grass · Lv 66):', 'Grass/Fairy Lilligant, Iron Barbs Ferrothorn, and Tough Claws Simisage—Fire and Poison tear right through.'),
            ],
            'trainer_ids': [494, 495, 496],
            'tip': 'You can challenge them daily at Striaton Restaurant for fast cash and EXP while exploring Eastern Unova!',
        },
        {
            'zid': 6, 'order': 20,
            'kind': 'ALOLA POSTGAME ARC · BEAT 1 OF 5', 'accent': '#6d28d9', 'badge': 'STRIATON CITY · Lv 64',
            'title': 'Gladion',
            'subtitle': 'Striaton · Ultra Rift Warning',
            'portraits': ['gladion'],
            'story': (
                'Entering Striaton City after the Hall of Fame kicks off a full Alola crossover storyline! Mysterious rival Gladion intercepts you at Lv 64 '
                'and warns that his mother—Aether Foundation President Lusamine—has tracked ultra-dimensional rifts into Unova in pursuit of Cosmog, '
                'while Team Skull has already occupied the neighboring Dreamyard!'
            ),
            'bullets': [
                ('Gladion’s 4-Pokémon Core:', 'Fast Crobat, Illusion Zoroark, Lucario, and Eviolite-bulky Type: Null—Fighting and Ground cover three of his four Pokémon.'),
                ('Follow the Trail East:', 'Head directly from Striaton City into Dreamyard to confront Team Skull’s Plumeria and Guzma!'),
            ],
            'trainer_ids': [837],
            'tip': 'Don’t get baited by Zoroark’s Illusion—check its move choices and smash Type: Null with strong Fighting STAB.',
        },
        {
            'zid': 113, 'order': 20,
            'kind': 'UNOVA POSTGAME · ICIRRUS CITY', 'accent': '#334155', 'badge': 'FINAL PLASMA STAND · Lv 64',
            'title': 'Shadow Triad',
            'subtitle': 'Icirrus City · Final 3-Format Stand',
            'portraits': ['shadow'],
            'story': (
                'Returning to Icirrus City in the postgame lets you face the remnants of Ghetsis’s loyal Shadow Triad one final time! Each of the three '
                'ninjas challenges you under a different battle format—Single (Absol ace), Triple (Greninja ace), and Rotation (Banette ace)—giving you '
                'a high-intensity tactical test across every Gen 5 battle style.'
            ),
            'bullets': [
                ('Three Formats in One Stop:', 'Scout all three Single, Triple, and Rotation rosters below before talking to each Triad member.'),
            ],
            'trainer_ids': [687, 688, 689],
            'tip': 'Fairy and Fighting moves rip through their heavy Dark/Steel cores across all three formats!',
        },
        {
            'zid': 206, 'order': 10,
            'kind': 'ICONIC POSTGAME LEGEND · N’S CASTLE', 'accent': '#059669', 'badge': 'N’S CASTLE → DRAGONSPIRAL TOWER · Lv 66',
            'title': 'King N (Castle)',
            'subtitle': 'Ruined Castle · Dragon Awakening',
            'portraits': ['n'],
            'story': (
                'Follow N’s Zoroark through Victory Road’s ruins into the sunken remains of N’s Castle! Waiting in his shattered throne room, King N tests '
                'your ideals at Lv 66 with Zoroark, Klinklang, Archeops, Vanilluxe, and his Legendary Dragon. Defeating him earns the Light/Dark Stone to '
                'awaken Zekrom or Reshiram atop Dragonspiral Tower—which in turn awakens Kyurem inside Giant Chasm!'
            ),
            'bullets': [
                ('Unlocks Dragonspiral Legendaries:', 'Climb Dragonspiral Tower right after this battle to capture your Box Dragon, then revisit Giant Chasm for Kyurem and the DNA Splicers!'),
            ],
            'trainer_ids': [5, 6],
            'tip': 'Use Fighting coverage against Klinklang and Vanilluxe. Hit Archeops with Rock moves. Its Sitrus Berry can heal it and power up Acrobatics.',
        },
        {
            'zid': 206, 'order': 20,
            'kind': 'SEASONAL POSTGAME REMATCH · N’S CASTLE', 'accent': '#0d9488', 'badge': '4 SEASONAL WEATHER TEAMS · Lv 66',
            'title': 'King N (Seasons)',
            'subtitle': '4 Seasonal Weather Rematches',
            'portraits': ['n'],
            'story': (
                'After conquering N’s Castle and catching your Box Dragon, King N rotates through four formidable Lv 66 Weather Teams—one for each Unova season, '
                'each anchored by a Legendary ace (Thundurus, Heatran, Landorus, or Kyurem)! Thanks to the SELECT Quick Menu’s Change Season toggle, you can '
                'challenge all four weather teams whenever you like without waiting real-world months.'
            ),
            'bullets': [
                ('4-Season Switcher Below:', 'Toggle Spring Rain (Thundurus), Summer Sun (Heatran), Autumn Sand (Landorus), and Winter Snow (Kyurem) to plan your weather counter-picks!'),
            ],
            'trainer_ids': [782, 783, 784, 785],
            'tip': 'Bring your own weather setter (Tyranitar, Pelipper, Ninetales, or Abomasnow) to steal momentum from N’s weather sweepers!',
        },
        {
            'zid': 238, 'order': 10,
            'kind': 'UNOVA POSTGAME REMATCH · P2 LABORATORY', 'accent': '#0284c7', 'badge': 'DOCKED PLASMA FRIGATE · Lv 66',
            'title': 'Colress Rematch',
            'subtitle': 'Plasma Frigate · Postgame Duel',
            'portraits': ['colress'],
            'story': (
                'Down by P2 Laboratory’s hidden island cove, Colress keeps the Plasma Frigate anchored as a peaceful research vessel—and invites Unova’s '
                'Champion aboard for a full Lv 66 Steel/Electric/Psychic rematch led by Metagross, Magnezone, Klinklang, Beheeyem, and Porygon-Z!'
            ),
            'bullets': [
                ('High-Tech Steel Core:', 'Ground and Fire sweepers tear through Magnezone, Klinklang, and Metagross; Dark/Ghost handles Beheeyem.'),
            ],
            'trainer_ids': [852],
            'tip': 'You can rematch Colress daily aboard the Frigate for huge EXP and cash while clearing P2 Lab’s Alola storyline!',
        },
        {
            'zid': 238, 'order': 20,
            'kind': 'ALOLA POSTGAME ARC · BEAT 4 OF 5', 'accent': '#9333ea', 'badge': 'P2 LABORATORY · Lv 65',
            'title': 'Lusamine',
            'subtitle': 'P2 Lab · Ultra Wormhole Brink',
            'portraits': ['lusamine'],
            'story': (
                'Following the trail from Striaton City, Dreamyard, and Nuvema Lab leads straight to P2 Laboratory, where Aether Foundation President Lusamine '
                'attempts to harness the lab’s dimensional equipment to tear open an Ultra Wormhole! Her Lv 65 team (Bewear, Lilligant, Mismagius, Milotic, '
                'Clefable) mixes deceptive bulk with hard-hitting Fairy and Ghost coverage before she flees into the Ultra Deep Sea.'
            ),
            'bullets': [
                ('Bulky Fairy/Water Core:', 'Steel and Poison moves break Clefable and Lilligant; Electric/Grass handles Milotic while Flying/Psychic answers Bewear.'),
            ],
            'trainer_ids': [848],
            'tip': 'Heal up immediately after beating Lusamine here—pursuing her through the Ultra Wormhole triggers her Lv 66 Mother Beast climax!',
        },
        {
            'zid': 238, 'order': 30,
            'kind': 'ALOLA POSTGAME ARC · FINALE (BEAT 5 OF 5)', 'accent': '#6d28d9', 'badge': 'ULTRA DEEP SEA · Lv 66 · UNLOCKS ULTRA BEASTS',
            'title': 'Mother Beast',
            'subtitle': 'Ultra Deep Sea · Nihilego Climax',
            'portraits': ['lusamine'],
            'story': (
                'Stepping through the Ultra Wormhole plunges you into the glowing crystal expanse of Ultra Deep Sea, where Lusamine has merged with '
                'Ultra Beast Nihilego at Lv 66! Defeating her upgraded squad (Bewear, Lilligant, Mismagius, Clefable, and Nihilego) shatters Nihilego’s '
                'hold—unlocking all 10 Ultra Beasts, Lv 80 Necrozma, Soliera’s Gift Poipole, and the opposite Box Legendary back at P2 Lab!'
            ),
            'bullets': [
                ('Nihilego Weakness Alert:', 'Nihilego is Rock/Poison—it takes a devastating 4× from Ground moves (Earthquake / Earth Power)!'),
                ('Massive Postgame Unlocks:', 'Clearing this fight opens Ultra Warp Ride, all Ultra Beasts, and Solgaleo/Lunala encounters.'),
            ],
            'trainer_ids': [849],
            'tip': 'A Steel/Ground core (Excadrill, Metagross, or Garchomp) dismantles BOTH Clefable and 4× Ground-weak Nihilego!',
        },
        {
            'zid': 508, 'order': 20,
            'kind': 'SINNOH MULTIVERSE CLIMAX · DISTORTION WORLD', 'accent': '#334155', 'badge': 'ANVILLE TOWN → DISTORTION WORLD · Lv 66',
            'title': 'Boss Cyrus',
            'subtitle': 'Distortion World · Red Chain Clash',
            'portraits': ['cyrus'],
            'story': (
                'After driving Team Galactic’s Grunts off Castelia Pier, ride the Battle Subway Brown Line to Anville Town and join International Police '
                'Inspector Looker inside the Distortion World! Team Galactic Boss Cyrus has forged a new Red Chain to bind Giratina and remake reality '
                'without human spirit. Shatter his ruthless Lv 66 squad (Corviknight, Sneasler, Samurott, Kingambit, Mega Baxcalibur) to break the Red Chain '
                'and unlock the Lv 80 Origin Forme Giratina encounter!'
            ),
            'bullets': [
                ('Heavy Physical Threat:', 'Watch for Kingambit, Baxcalibur, and Sneasler—Fighting, Fire, and Electric/Fairy coverage check his entire roster.'),
            ],
            'trainer_ids': [854],
            'tip': 'Bring Ultra/Dusk Balls and a False Swiper before entering—Origin Giratina awaits right after Cyrus falls!',
        },
        {
            'zid': 584, 'order': 10,
            'kind': 'UNOVA CHAMPION REMATCH · FLOCCESY TOWN', 'accent': '#b45309', 'badge': 'ALDER’S HOUSE · Lv 66',
            'title': 'Alder',
            'subtitle': 'Floccesy Town · Former Champion',
            'portraits': ['alder'],
            'story': (
                'Return to Floccesy Town after entering the Hall of Fame and visit Alder’s home—the former Unova Champion who mentored you back in Chapter 1 '
                'now challenges you with his full Lv 66 powerhouse roster (Hawlucha, Bouffalant, Kleavor, Annihilape, Pinsir, and Volcarona). Winning also '
                'introduces his fiery grandson Benga at Black Tower / White Treehollow!'
            ),
            'bullets': [
                ('Volcarona & Bug/Fighting Core:', 'Rock and Flying attacks shred Volcarona, Pinsir, Kleavor, and Hawlucha; Fairy handles Annihilape.'),
            ],
            'trainer_ids': [582],
            'tip': 'Set Stealth Rock or lead with a fast Rock/Flying attacker—half of Alder’s roster hates Rock STAB!',
        },
        {
            'zid': 584, 'order': 20,
            'kind': 'BLACK TOWER & WHITE TREEHOLLOW APEX', 'accent': '#ea580c', 'badge': 'AREA 10 BOSS · Lv 70–80 · SHINY GIBLE/DRATINI',
            'title': 'Benga',
            'subtitle': 'Black Tower & White Treehollow',
            'portraits': ['benga'],
            'story': (
                'Alder’s grandson Benga guards the summit of Black Tower and White Treehollow! Use the tabs below to compare his Area 10 Challenge '
                '(Lv 70: Latias, Dragonite, Volcarona) and Apex (Lv 80: Escavalier, Accelgor, Haxorus, Garchomp, Latios) rosters—beating him unlocks a '
                'celebratory gift Shiny-line Dragon back at Alder’s House in Floccesy Town and prepares your squad for Johto!'
            ),
            'bullets': [
                ('Dragon-Heavy Powerhouse:', 'Fairy and Ice coverage dominates Latias, Latios, Dragonite, Haxorus, and Garchomp—pack Fire for Escavalier/Accelgor.'),
            ],
            'trainer_ids': [201, 202],
            'tip': 'A fast Ice/Fairy core (Weavile, Gardevoir, Togekiss, or Mamoswine) turns Benga’s Dragon gauntlet into smooth sailing!',
        },
        {
            'zid': 635, 'order': 10,
            'kind': 'SINNOH CHAMPION CAMEO · UNDELLA VILLA', 'accent': '#1e293b', 'badge': 'UNDELLA TOWN VILLA · Lv 66',
            'title': 'Cynthia',
            'subtitle': 'Undella Villa · Sinnoh Champion',
            'portraits': ['cynthia'],
            'story': (
                'Stepping unannounced into the unassuming vacation villa in Undella Town triggers one of Pokémon’s most legendary jump-scares: Sinnoh '
                'Champion Cynthia is staying inside and immediately invites you to a full 6-Pokémon battle at Lv 66! Featuring Spiritomb, Milotic, Glaceon, '
                'Togekiss, Lucario, and her signature Garchomp, defeating Cynthia here is the ultimate Unova postgame rite of passage before boarding the '
                'ship to Johto in Chapter 11.'
            ),
            'bullets': [
                ('Classic Champion Balance:', 'No single type sweeps Cynthia—bring Fairy/Ice for Garchomp & Spiritomb, Electric/Grass for Milotic, and Fire/Ground for Lucario & Glaceon.'),
            ],
            'trainer_ids': [456],
            'tip': 'Heal and save before walking through Undella Villa’s front door—and watch for Garchomp’s blistering Speed!',
        },
    ],
    'ch-11': [
        {
            'zid': 1079, 'order': 10,
            'kind': 'ICONIC JOHTO CHARACTER · CIANWOOD CITY', 'accent': '#0369a1', 'badge': 'SUICUNE SEEKER · Lv 66',
            'title': 'Eusine',
            'subtitle': 'Pursuer of the North Wind',
            'portraits': ['eusine'],
            'story': (
                'On Cianwood City’s northern shore, the legendary Aurora Pokémon Suicune pauses to gaze at you before bounding across the waves—prompting '
                'its lifelong pursuer, Eusine, to challenge you to see whether you are worthy of Suicune’s respect! His Lv 66 trio (Electrode, Xatu, Gardevoir) '
                'hits hard and fast, tests your speed control right alongside Chuck at Act I Cap 66.'
            ),
            'bullets': [
                ('Fast Special Trio:', 'Electrode, Xatu, and Gardevoir—Steel and Dark/Ground dismantle all three.'),
            ],
            'trainer_ids': [1060],
            'tip': 'Eusine sits right at Johto Act I Cap 66 alongside Chuck—a crisp Special-offense tune-up on Cianwood’s north cape!',
        },
        {
            'zid': 1092, 'order': 10,
            'kind': 'RIVAL MILESTONE #1 · JOHTO ACT I', 'accent': '#b91c1c', 'badge': 'BURNED TOWER / ECRUTEAK · Lv 67',
            'title': 'Rival Silver #1',
            'subtitle': 'Burned Tower · Johto’s Rival',
            'portraits': ['silver', 'rocket'],
            'story': (
                'Sailing from Unova to Johto thrusts you straight into Johto’s living legends—and a resurgent Team Rocket! Exploring Ecruteak City’s '
                'charred Burned Tower introduces fierce red-haired Rival Silver (Lv 67), a once-cold trainer who learned true trust from his Feraligatr '
                'and Weavile. His full 6-Pokémon offensive squad (Weavile, Talonflame, Magnezone, Mimikyu, Alakazam, Feraligatr) is a sharp benchmark '
                'right between Chuck (Lv 66) and Jasmine/Morty (Lv 68–70)!'
            ),
            'bullets': [
                ('Full 6-Pokémon Speed Test:', 'Watch out for Weavile, Talonflame, and Mimikyu—Ground/Electric/Fighting coverage shuts down Magnezone, Weavile, and Feraligatr.'),
            ],
            'trainer_ids': [1083],
            'tip': 'Break Mimikyu’s Disguise cleanly before switching in a fragile sweeper, and keep a Rock/Electric check for Talonflame!',
        },
        {
            'zid': 1031, 'order': 10,
            'kind': 'JOHTO FRIENDLY RIVAL · NEW BARK / CHERRYGROVE', 'accent': '#db2777', 'badge': 'JOHTO ACT I · Lv 68',
            'title': 'Lyra',
            'subtitle': 'Johto Act I · Friendly Showdown',
            'portraits': ['lyra'],
            'story': (
                'As you tour eastern Johto through New Bark Town and Cherrygrove City, energetic local Trainer Lyra challenges you to a spirited Lv 68 '
                'friendly battle! Her cheerful Fairy/Grass/Water trio (Meganium, Huge Power Azumarill, and Togekiss) hits much harder than it looks.'
            ),
            'bullets': [
                ('Fairy/Grass/Water Synergy:', 'Poison and Steel attackers (like Metagross, Excadrill, or Gengar) crush all three members of Lyra’s squad!'),
            ],
            'trainer_ids': [1113],
            'tip': 'Respect Huge Power Azumarill’s Play Rough/Aqua Jet—a sturdy Grass or Steel-type takes the hit and sweeps cleanly.',
        },
    ],
    'ch-12': [
        {
            'zid': 1040, 'after_boss': 'whitney', 'order': 10,
            'kind': 'RIVAL MILESTONE #2 · GOLDENROD CITY', 'accent': '#b91c1c', 'badge': 'GOLDENROD UNDERGROUND · Lv 80',
            'title': 'Rival Silver #2',
            'subtitle': 'Goldenrod Underground · 3v3 Clash',
            'portraits': ['silver'],
            'story': (
                'Beneath Goldenrod City’s bustling streets, Rival Silver intercepts you again at Lv 80 with a razor-sharp 3-Pokémon strike team '
                '(Weavile, Magnezone, Feraligatr) to make sure you’re strong enough to handle Team Flare’s growing Johto incursion!'
            ),
            'bullets': [
                ('Compact Power Trio:', 'Fighting and Ground handle Weavile and Magnezone while Electric/Grass checks Feraligatr.'),
            ],
            'trainer_ids': [1244],
            'tip': 'Grab Goldenrod’s In-Game Trade (Adamant Guts Flame Orb Machoke→Machamp!) right in town—it sweeps both Silver #2 and Whitney!',
        },
        {
            'zid': 1051, 'order': 10,
            'kind': 'KALOS CROSSOVER · BEAT 1 OF 3', 'accent': '#be123c', 'badge': 'MAHOGANY HIDEOUT · Lv 72',
            'title': 'Admin Aliana',
            'subtitle': 'Mahogany Town · Team Flare Raid',
            'portraits': ['aliana'],
            'story': (
                'Pushing east into Mahogany Town reveals a shocking crossover: Kalos’s Team Flare has infiltrated Johto’s underground bases in search of '
                'legendary energy! Team Flare Admin Aliana confronts you first at Lv 72 with a fierce Dragon/Dark squad (Mightyena, Druddigon, Salamence).'
            ),
            'bullets': [
                ('Dragon-Heavy Trio:', 'Fairy and Ice coverage tears straight through Mightyena, Druddigon, and Salamence!'),
            ],
            'trainer_ids': [1181],
            'tip': 'An Ice Shard user or Fairy sweeper clears Aliana effortlessly before you push deeper into the base.',
        },
        {
            'zid': 1051, 'order': 20,
            'kind': 'KALOS CROSSOVER · BEAT 2 OF 3', 'accent': '#991b1b', 'badge': 'MAHOGANY HIDEOUT · Lv 72',
            'title': 'Scientist Xerosic',
            'subtitle': 'Mahogany Hideout · Chief Scientist',
            'portraits': ['xerosic'],
            'story': (
                'Deeper inside the Mahogany Hideout, Team Flare’s Lead Scientist Xerosic steps in at Lv 72 to protect Lysandre’s research data! '
                'His signature trio—Crobat, Scizor, and Malamar—tests your ability to handle fast Flying leads, Steel priority, and Contrary Superpower.'
            ),
            'bullets': [
                ('Watch Contrary Malamar:', 'Bug moves hit Malamar for 4× damage, Fire melts 4×-weak Scizor, and Electric/Rock shuts down Crobat.'),
            ],
            'trainer_ids': [1179],
            'tip': 'Pack a fast Fire move for Scizor and a Bug/Fairy attack to KO Malamar before it boosts with Contrary!',
        },
        {
            'zid': 1051, 'order': 30,
            'kind': 'KALOS CROSSOVER · BEAT 3 OF 3', 'accent': '#2563eb', 'badge': 'KALOS HERO CAMEO · Lv 72',
            'title': 'Calem',
            'subtitle': 'Kalos Ace · Johto Crossover Duel',
            'portraits': ['calem'],
            'story': (
                'Hot on Team Flare’s trail all the way from Kalos, Pokémon Trainer Calem crosses paths with you in Johto and challenges you to a crisp '
                'Lv 72 duel featuring his trademark Kalos speedsters—Talonflame and Greninja—to verify you can stand up to Lysandre’s final gambit!'
            ),
            'bullets': [
                ('Blistering Speed Duo:', 'Electric and Rock crush Talonflame; Fairy/Electric/Grass checks Greninja.'),
            ],
            'trainer_ids': [1180],
            'tip': 'A bulky Electric-type like Magnezone, Rotom-Wash, or Zapdos handles both Talonflame and Greninja cleanly!',
        },
        {
            'zid': 1053, 'order': 10,
            'kind': 'ICONIC SIDEQUEST DOSSIER · LAKE OF RAGE', 'accent': '#be123c', 'badge': 'LAKE OF RAGE & ROUTE 47 · Lv 80',
            'title': 'Proton & Zinnia',
            'subtitle': 'Lake of Rage & Embedded Tower',
            'portraits': ['proton', 'rocket'],
            'story': (
                'North of Mahogany Town at Lake of Rage, a strange high-frequency radio broadcast forces Magikarp to evolve prematurely—creating the famous '
                'Shiny Red Gyarados (Lv 72)! Confronting the remnants of Team Rocket brings you face-to-face with Executive Proton (Lv 80 Poison/Hazard '
                'specialist: Crobat, Salazzle, Glimmora). Afterward, heading west from Cianwood onto Route 47 introduces Hoenn’s Draconid Lorekeeper Zinnia, '
                'who unlocks Embedded Tower’s sky-dragon mythos for Rayquaza (Lv 76) and Deoxys (Lv 76)!'
            ),
            'bullets': [
                ('Rocket Executive Proton (Lv 80):', 'Toxic Debris Glimmora, fast Salazzle, and Crobat—Ground and Psychic sweep cleanly (watch for Glimmora’s Toxic Spikes!).'),
                ('Zinnia’s Embedded Tower Quest:', 'Bring Ice/Rock/Fairy answers for Lv 76 Rayquaza and Dark/Ghost/Bug priority for Lv 76 Deoxys on Route 47.'),
            ],
            'trainer_ids': [1207],
            'tip': 'Use Special Ground or Psychic moves against Glimmora so you don’t trigger Toxic Debris by making physical contact!',
        },
        {
            'zid': 1055, 'order': 10,
            'kind': 'JOHTO FRIENDLY REMATCH · BLACKTHORN CITY', 'accent': '#db2777', 'badge': 'LATE JOHTO BENCHMARK · Lv 80',
            'title': 'Lyra Rematch',
            'subtitle': 'Late-Johto · Pre-Clair Rematch',
            'portraits': ['lyra'],
            'story': (
                'By the time you reach mountain-ringed Blackthorn City, Lyra has raised her signature trio (Meganium, Azumarill, Togekiss) all the way to '
                'Lv 80! Clearing her rematch is a great final tuning check before challenging Dragon Master Clair and entering Chapter 13’s Radio Tower climax.'
            ),
            'bullets': [
                ('Poison & Steel Dominance:', 'Just like your first duel, Steel and Poison sweepers still check all three members of Lyra’s team.'),
            ],
            'trainer_ids': [1251],
            'tip': 'Defeat Clair right here in Blackthorn City to unlock Chapter 13’s Goldenrod Radio Tower, Bell Tower, and Indigo Plateau finale!',
        },
    ],
    'ch-13': [
        {
            'zid': 1207, 'after_stage': '13.1', 'order': 20,
            'kind': 'TEAM FLARE FINALE · RADIO TOWER SUMMIT', 'accent': '#dc2626', 'badge': 'GOLDENROD RADIO TOWER · Lv 80 · 2 PHASES',
            'title': 'Boss Lysandre',
            'subtitle': 'Radio Tower · Two-Phase Climax',
            'portraits': ['lysandre'],
            'story': (
                'With seven Johto Badges earned and Bryony defeated in Goldenrod Radio Tower, you storm the broadcast summit to stop Team Flare Boss '
                'Lysandre’s ultimate plan! Lysandre engages you in a dramatic two-phase climax at Lv 80—first unleashing Mienshao, Aegislash, and Mega Gyarados '
                '(Phase 1), followed by the awakened Destruction Pokémon Yveltal itself (Phase 2)! Plan for both back-to-back phases below.'
            ),
            'bullets': [
                ('Phase 1 (Mienshao, Aegislash, Mega Gyarados · Lv 80):', 'Electric and Fairy shred Gyarados and Mienshao; Fire or Ground breaks Aegislash.'),
                ('Phase 2 (Yveltal · Lv 80):', 'Dark/Flying legendary menace—Electric, Fairy, Ice, and Rock moves bring Yveltal down fast!'),
            ],
            'trainer_ids': [1235, 1236],
            'tip': 'A sturdy Fairy or Electric core (Tapu-tier speed, Magnezone, Togekiss, or Gardevoir) dominates both phases of Lysandre’s climax!',
        },
        {
            'zid': 1207, 'after_stage': '13.2', 'order': 20,
            'kind': 'KALOS LEGEND · BELL TOWER COURTYARD', 'accent': '#7c3aed', 'badge': 'ECRUTEAK COURTYARD · Lv 87 · ETERNAL FLOETTE + FLOETTITE',
            'title': 'Wanderer AZ',
            'subtitle': '3,000-Year Eternal Flower Duel',
            'portraits': ['az'],
            'story': (
                'Outside Ecruteak’s ancient Bell Tower courtyard stands a towering, tragic figure from Kalos: AZ, a 3,000-year-old king who built an '
                'ancient weapon to revive his fallen Floette, only for his grief to drive it away. After clearing the 5 Kimono Girls and awakening Ho-Oh, '
                'challenge AZ’s Sun-empowered Lv 87 trio (Torkoal, Ceruledge, Golurk)—your victory finally brings peace to his millennia-long search, and '
                'he entrusts his Lv 90 Eternal Flower Floette and Floettite to travel the world with you!'
            ),
            'bullets': [
                ('Drought Torkoal + Ceruledge + Golurk:', 'Water, Ground, and Rock moves sweep his entire squad (watch for Torkoal’s Drought weakening Water—override weather or hit with Earthquake!).'),
                ('One-of-a-Kind Reward:', 'Immediately unlocks the Lv 90 Eternal Flower Floette Gift & Floettite!'),
            ],
            'trainer_ids': [1262],
            'tip': 'Lead with a fast Ground attacker (Garchomp, Landorus, or Excadrill)—Earthquake hits Torkoal, Ceruledge, and Golurk hard!',
        },
        {
            'zid': 1221, 'order': 10,
            'kind': 'RIVAL MILESTONE #3 · JOHTO VICTORY ROAD 3F', 'accent': '#b91c1c', 'badge': 'RIVAL SHOWDOWN #3 · Lv 87',
            'title': 'Rival Silver #3',
            'subtitle': 'Victory Road · Final 6-Mon Test',
            'portraits': ['silver'],
            'story': (
                'Right at the exit of Johto Victory Road 3F before Indigo Plateau, Rival Silver intercepts you for his ultimate, full-power '
                '6-Pokémon test! His ace reaches Lv 87—clearing him raises your Edge EXP Cap from 87 to 90 and proves your squad is ready to challenge the Johto Elite Four and Champion Lance.'
            ),
            'bullets': [
                ('Silver’s Peak Team (Lv 87):', 'Full 6-Pokémon offensive machine (Weavile, Talonflame, Magnezone, Mimikyu, Alakazam, Feraligatr).'),
            ],
            'trainer_ids': [1260],
            'tip': 'Bring Priority or Rock/Electric/Ground coverage to check Weavile, Talonflame, and Magnezone before Mimikyu sets up!',
        },
        {
            'zid': 618, 'order': 10,
            'kind': 'ENDGAME CHAMPION EXPEDITION · SINJOH RUINS', 'accent': '#1e293b', 'badge': 'SINJOH RUINS MYSTRI STAGE · Lv 90 · AWAKENS ARCEUS',
            'title': 'Cynthia (Sinjoh)',
            'subtitle': 'Mystri Stage · Arceus Expedition',
            'portraits': ['cynthia'],
            'story': (
                'Journey from Ruins of Alph to the snowbound Sinjoh Ruins to reunite with Sinnoh Champion Cynthia at the peak of her power! '
                'Her upgraded Lv 90 Sinnoh Champion roster (Spiritomb, Roserade, Gastrodon, Lucario, Milotic, and Garchomp) stands as the ultimate test '
                'before the Mystri Stage ritual awakens Lv 100 Arceus.'
            ),
            'bullets': [
                ('Upgraded Lv 90 Champion Core:', 'Roserade and Gastrodon join Spiritomb, Lucario, Milotic, and Garchomp—pack Grass for Gastrodon, Ice/Fairy for Garchomp, and Fire for Roserade/Lucario.'),
            ],
            'trainer_ids': [1261],
            'tip': 'Watch Gastrodon’s Storm Drain before firing Water moves—Grass coverage OHKOs it cleanly!',
        },
        {
            'zid': 618, 'order': 20,
            'kind': 'GRAND FINALE LEGENDS · UNOVA’S ORIGINAL HEROES', 'accent': '#0f172a', 'badge': 'ULTIMATE ENDGAME SUPERBOSSES · Lv 95',
            'title': 'Hilda & Hilbert',
            'subtitle': 'Unova’s Original Superboss Heroes',
            'portraits': ['hilda', 'hilbert'],
            'story': (
                'Standing alongside Living Legend Trainer Red (Lv 95) atop Mt. Silver as the ultimate apex challenges of Boundless Black 2 are Unova’s '
                'legendary original heroes—Hilda and Hilbert! Their teams feature Zekrom and Reshiram respectively, Mythicals (Diancie / '
                'Genesect), Forces of Nature (Tornadus / Thundurus), and maxed Unova icons. Scout both heroes’ full 6-Pokémon lineups below.'
            ),
            'bullets': [
                ('Heroine Hilda (Lv 95):', 'Diancie, Tornadus, Iron Leaves, Baxcalibur, Zekrom and Emboar. In this Double Battle, pressure Tornadus while Diancie can Protect. Scout Baxcalibur’s Choice Scarf lock. Bring a Ground type for Bolt Strike.'),
                ('Hero Hilbert (Lv 95):', 'Genesect, Thundurus, Samurott, Dragapult, Reshiram, and Excadrill. In this Double Battle, pressure Thundurus while Genesect pivots.'),
            ],
            'trainer_ids': [1254, 1255],
            'tip': 'By Chapter 13 you have every Mega Stone, League Mart item, and Legendary available—bring speed control and priority for these Lv 95 titans!',
        },
    ],
}


# ---------------------------------------------------------------------------
# Post-Gym Story Interludes (Rendered RIGHT AFTER each Gym Milestone Spread!)
# Guarantees chronological accuracy so story beats like the Post-Gym 2
# Team Plasma Virbank Harbor Ambush, Route 20 Chase, HM01 Cut & Pokéstar
# Studios are NEVER skipped between chapters!
# ---------------------------------------------------------------------------
POST_GYM_WALKTHROUGHS: dict[str, list[tuple[str, str, str, str, str]]] = {
    'ch-2': [
        (
            '2.4', 'Pokéstar Studios', 'Post-Gym 2: Pokéstar Studios Debut, Dawn & Gift Partner Pikachu',
            '',
            'POST-GYM STUDIO + CAMEO'
        ),
        (
            '2.5', 'Virbank City Harbor', 'Team Plasma Ambush at the Docks & HM01 Cut',
            'Head back south to **Virbank Harbor** after your studio visit.',
            'POST-GYM TEAM PLASMA'
        ),
        (
            '2.6', 'Route 20 Chase & Virbank Ferry', 'Cornering Neo Team Plasma & Sailing to Castelia City',
            'Chase the fleeing Grunt north onto **Route 20**. Afterward, return to Virbank Harbor’s southern pier, where Roxie’s dad ferries you, Hugh, and Roxie across the bay to **Castelia City**.',
            'HM01 CUT + FERRY'
        ),
    ],
    'ch-5': [
        (
            '5.4', 'Pokémon World Tournament (South Driftveil)', 'Driftveil Tournament Bracket & Rival Hugh Rematch',
            'Head south from Driftveil City to the PWT arena. Winning the Driftveil Tournament also unlocks the PWT’s Battle Facility.',
            'POST-GYM TOURNAMENT'
        ),
        (
            '5.5', 'Plasma Frigate Harbor Raid #1', 'Boarding Neo Team Plasma’s Ship & Unlocking Route 6',
            'Board the docked **Plasma Frigate** in Driftveil Harbor alongside Hugh and Cheren; Sage Zinzolin waits on the bridge past the deck Grunts. Afterward, head north out of Driftveil to **Route 6**.',
            'PLASMA RAID #1'
        ),
    ],
    'ch-7': [
        (
            '7.4', 'Frozen Opelucid City', 'Kyurem’s Ice-Cannon Siege & Clearing the Frozen Plazas',
            'Fight your way across Opelucid’s frozen plazas toward the Gym courtyard.',
            'PLASMA SIEGE · BEAT 1'
        ),
        (
            '7.5', 'Opelucid Gym Courtyard', 'Confronting Sage Zinzolin in the Frozen Square',
            'Heal up before stepping into the icy square outside Opelucid Gym.',
            'PLASMA SIEGE · BEAT 2'
        ),
        (
            '7.6', 'East Opelucid Ambush', 'The Shadow Triad Strikes — Stolen DNA Splicers & Road to Humilau',
            '',
            'PLASMA SIEGE · BEAT 3'
        ),
    ],
    'ch-8': [
        (
            '8.3', 'Plasma Frigate Interior (Seaside Cave Cove)', 'Cracking the Password Barrier & Sage Zinzolin Rematch',
            'Board the moored **Plasma Frigate** and clear the cabin Grunts to learn the numeric password that drops the barrier to the control bay.',
            'PLASMA RAID #2 · BEAT 1'
        ),
        (
            '8.4', 'Plasma Frigate Upper Deck', 'Hugh’s Liepard, All Three Shadow Triad & Malamarite Climax',
            '',
            'PLASMA RAID #2 · BEAT 2'
        ),
    ],
}


# ---------------------------------------------------------------------------
# Complete Gym Interior Trainer Rosters (Rendered RIGHT ABOVE each Gym Leader!)
# All trainer IDs verified directly from compiled a/1/2/6 & a/0/5/6!
# ---------------------------------------------------------------------------
GYM_INTERIOR_TRAINERS: dict[str, dict] = {
    'cheren':  {'gym': 'Aspertia City Gym', 'tids': [171, 172]},
    'roxie':   {'gym': 'Virbank City Gym — Stage Bandmates', 'tids': [178, 179],
                'note': 'Lt. Surge’s lobby cameo (awards 3× Pecha Berry) is featured in his Mini-Boss Card right above! Step down onto Roxie’s punk stage to battle her 2 bandmates.'},
    'burgh':   {'gym': 'Castelia City Gym', 'tids': [734, 735, 736, 737]},
    'elesa':   {'gym': 'Nimbasa City Gym Runway', 'tids': [207, 208, 209]},
    'clay':    {'gym': 'Driftveil City Gym Mine', 'tids': [319, 320, 321, 322, 323, 324, 325]},
    'skyla':   {'gym': 'Mistralton City Gym Hangar', 'tids': [149, 150, 151, 152, 332]},
    'drayden': {'gym': 'Opelucid City Gym Dragon Spire', 'tids': [381, 382, 383, 384, 385],
                'note': 'Includes mandatory Triple Battle Veteran Ron and Rotation Battle Veteran Denae—prepare 3 strong leads!'},
    'marlon':  {'gym': 'Humilau City Gym Lily Pads', 'tids': [350, 351, 352, 353, 354, 355]},
    'chuck':   {'gym': 'Cianwood City Gym', 'tids': [1055, 1056, 1057, 1058]},
    'morty':   {'gym': 'Ecruteak City Gym', 'tids': [1066, 1067, 1068, 1069]},
    'falkner': {'gym': 'Violet City Gym', 'tids': [1084, 1085]},
    'bugsy':   {'gym': 'Azalea Town Gym', 'tids': [1104, 1105, 1106, 1107]},
    'whitney': {'gym': 'Goldenrod City Gym', 'tids': [1137, 1138, 1139, 1140]},
    'pryce':   {'gym': 'Mahogany Town Gym', 'tids': [1150, 1151, 1152]},
    'clair':   {'gym': 'Blackthorn City Gym', 'tids': [1208, 1209, 1210, 1211, 1212]},
}


# ---------------------------------------------------------------------------
# Complete Catalog of Boundless Black 2 Custom Scripted Encounters, Cameos &
# Major Story Mini-Bosses (100% ROM-verified via a/0/5/6 & a/0/0/3!)
# placement:
#   'area'     -> attached directly inside its parent zone spread (zid)
#   'pre_gym'  -> rendered right before the chapter's Gym Leader battle
#   'post_gym' -> rendered inside the Post-Gym Story Interlude AFTER the Gym!
# ---------------------------------------------------------------------------
SCRIPTED_ENCOUNTERS: dict[str, list[dict]] = {
    'ch-1': [
        {
            'placement': 'area', 'zid': 0, 'after_stage': '1.4', 'order': 10, 'kind': 'STORY SPARRING · RETURN TO FLOCCESY', 'accent': '#b45309',
            'title': 'Alder’s Pupils',
            'sub': 'School Kids Seymour & Cassie',
            'loc': 'Floccesy Town · Alder’s House',
            'reward': '🎁 5× Oran Berry (from Alder)',
            'desc': 'After Floccesy Ranch, Alder tests your battle fundamentals against his two young pupils inside his home — pick your starter below (or in the header) to view the exact Seymour & Cassie teams you face (Lv 7–8)!',
            'tids': [169, 170, 747, 748, 749, 750],
        },
        {
            'placement': 'area', 'zid': 0, 'after_stage': '1.5', 'order': 10, 'kind': 'KALOS CAMEO · BOUNDLESS EXCLUSIVE', 'accent': '#7c3aed',
            'title': 'Kalos Trio',
            'sub': 'Trevor, Tierno & Shauna',
            'loc': 'Aspertia Trainers’ School',
            'reward': '🎁 Lumiose Galette',
            'desc': 'Visiting Kalos friends Shauna, Tierno, and Trevor are touring Unova’s Trainers’ School! Speak with them before entering Cheren’s courtyard to battle Trevor (Lv 8), Tierno (Lv 8), and Shauna (Lv 9 with Kalos starter!) for a Lumiose Galette.',
            'tids': [821, 820, 817, 818, 819],
        },
    ],
    'ch-2': [
        {
            'placement': 'area', 'zid': 457, 'kind': 'DUNGEON SIDEQUEST (1/3)', 'accent': '#d97706',
            'title': 'Worker Isaac',
            'sub': 'Foreman’s Challenge · Worker 1 of 3',
            'loc': 'Virbank Complex Inner',
            'reward': '👷 Worker 1/3 toward TM94 Rock Smash',
            'desc': 'First of the three workers patrolling Virbank Complex Inner’s catwalks for the Foreman’s sidequest. Defeat all three and report back to the Foreman to claim TM94 Rock Smash (60 BP).',
            'tids': [203],
        },
        {
            'placement': 'area', 'zid': 457, 'kind': 'DUNGEON SIDEQUEST (2/3)', 'accent': '#d97706',
            'title': 'Worker Mitchell',
            'sub': 'Foreman’s Challenge · Worker 2 of 3',
            'loc': 'Virbank Complex Inner',
            'reward': '👷 Worker 2/3 toward TM94 Rock Smash',
            'desc': 'Second of the Foreman’s three catwalk workers inside Virbank Complex Inner. Beat Mitchell alongside Isaac and Nathan to complete the Foreman’s challenge.',
            'tids': [204],
        },
        {
            'placement': 'area', 'zid': 457, 'kind': 'DUNGEON SIDEQUEST (3/3)', 'accent': '#d97706',
            'title': 'Worker Nathan',
            'sub': 'Foreman’s Challenge · Worker 3 of 3',
            'loc': 'Virbank Complex Inner',
            'reward': '🎁 TM94 Rock Smash (60 BP) from Foreman',
            'desc': 'Third and final catwalk worker for the Foreman’s sidequest—report back to the Foreman right after defeating Nathan to earn TM94 Rock Smash, ideal Fighting/Rock-breaking coverage for Chapters 2–3.',
            'tids': [205],
        },
        {
            'placement': 'pre_gym', 'zid': 448, 'kind': 'KANTO CAMEO · BOUNDLESS EXCLUSIVE', 'accent': '#eab308',
            'title': 'Lt. Surge',
            'sub': 'Kanto’s Lightning American',
            'loc': 'Virbank Gym Lobby',
            'reward': '🎁 3× Pecha Berry',
            'desc': '“Whoa! Lights, amps, the works! The name’s Lt. Surge!” Vermilion City’s Lightning American is admiring Virbank Gym’s punk amplifiers and challenges you to a Lv 16 Electric showdown (Voltorb & Pikachu). Win to receive 3× Pecha Berry to cure Roxie’s Poison!',
            'tids': [822],
        },
        {
            'placement': 'post_gym', 'after_stage': '2.4', 'zid': 448, 'order': 10, 'kind': 'SINNOH CAMEO · BOUNDLESS EXCLUSIVE', 'accent': '#ec4899',
            'title': 'Dawn',
            'sub': 'Sinnoh Coordinator & Traveler',
            'loc': 'Pokéstar Studios Plaza',
            'reward': '🎁 Belle Costume & Rock Star Costume',
            'desc': '“Hi! I’m Dawn, from Twinleaf Town in Sinnoh!” Visit Pokéstar Studios right after Virbank Gym to battle Dawn’s Lv 21 Contest squad (Pachirisu, Quilava, Taillow) and earn the Belle & Rock Star Costumes for your Gift Partner Pikachu!',
            'tids': [867],
        },
        {
            'placement': 'post_gym', 'after_stage': '2.5', 'zid': 448, 'order': 10, 'kind': 'POST-GYM 2 · TEAM PLASMA', 'accent': '#1e293b',
            'title': 'Harbor Ambush',
            'sub': 'Neo Team Plasma Docks Raid',
            'loc': 'Virbank City Harbor',
            'reward': '🎁 HM01 Cut · Chases Team Plasma to Route 20',
            'desc': 'Neo Team Plasma Grunts ambush Virbank Harbor right after your Pokéstar Studios debut! Back up Roxie and Hugh against the docks Grunt (Lv 17: Sentret & Toedscool) to earn HM01 Cut and send them fleeing north toward Route 20.',
            'tids': [690],
        },
        {
            'placement': 'post_gym', 'after_stage': '2.6', 'zid': 448, 'order': 10, 'kind': 'POST-GYM 2 · ROUTE 20 CHASE', 'accent': '#15803d',
            'title': 'Route 20 Chase',
            'sub': 'Cornering the Fleeing Plasma Grunt',
            'loc': 'Route 20 · North of Virbank',
            'reward': '🔓 Unlocks Castelia City Ferry at Virbank Docks',
            'desc': 'Corner the fleeing Plasma Grunt on Route 20 alongside Hugh and defeat their Lv 18 Purrloin & Darumaka duo—clearing the docks so Roxie’s dad can ferry you to Castelia City!',
            'tids': [763],
        },
    ],
    'ch-3': [
        {
            'placement': 'area', 'zid': 32, 'after_stage': '3.1', 'order': 10, 'kind': 'CITY SIDEQUEST · BATTLE COMPANY', 'accent': '#0284c7',
            'title': 'Battle Company',
            'sub': '47F & 55F Floor Challengers',
            'loc': 'Castelia Battle Company',
            'reward': '🎁 Exp. Share (from CEO)',
            'desc': 'Ride the elevator up the Battle Company skyscraper and clear the three floor challengers (Clemens, Warren & Neil, Lv 20) to receive the Exp. Share from the CEO!',
            'tids': [501, 502, 503],
        },
        {
            'placement': 'area', 'zid': 32, 'after_stage': '3.1', 'order': 20, 'kind': 'CITY SIDEQUEST · GAME FREAK HQ', 'accent': '#0f766e',
            'title': 'GAME FREAK HQ',
            'sub': 'Early Sparring · Morimoto & Nishino',
            'loc': 'Castelia GAME FREAK 22F',
            'reward': '💰 Bonus EXP & Prize Money',
            'desc': 'Visit the 22nd floor of Castelia’s GAME FREAK Building for two optional Lv 21 developer warm-ups against Morimoto and Nishino before heading into Castelia Sewers!',
            'tids': [592, 357],
        },
        {
            'placement': 'post_gym', 'zid': 32, 'order': 10, 'kind': 'POST-GYM 3 · MEGA STONE CAMEO', 'accent': '#eab308',
            'title': 'Pokéfan Pippa',
            'sub': 'Pikachunite G Showdown',
            'loc': 'Castelia GAME FREAK Building',
            'reward': '💎 Pikachunite G',
            'desc': 'Once you earn the Insect Badge from Burgh, return to Castelia’s GAME FREAK Building to challenge Pokéfan Pippa’s Lv 28 Electric/Ghost trio (Drifloon, Morpeko, Pikachu) and win **Pikachunite G**!',
            'tids': [827],
        },
    ],
    'ch-4': [
        {
            'placement': 'area', 'zid': 62, 'order': 20, 'kind': 'KALOS CAMEO · MEGA STONE!', 'accent': '#db2777',
            'title': 'Valerie',
            'sub': 'Kalos’s Fairy-Type Designer',
            'loc': 'Nimbasa Old Gym',
            'reward': '💎 Mawilite + TM96 Misty Terrain',
            'desc': 'Explore Nimbasa’s Old Gym in the Amusement Park to battle visiting Kalos Fairy Leader **Valerie** (Lv 28: Oddish, Sylveon, Mawile) and win **Mawilite** plus **TM96 Misty Terrain**!',
            'tids': [823],
        },
        {
            'placement': 'area', 'zid': 62, 'order': 30, 'kind': 'HOENN CAMEO · MEGA STONE!', 'accent': '#eab308',
            'title': 'Wattson',
            'sub': 'Hoenn’s Cheerful Electric Leader',
            'loc': 'Nimbasa City Interior',
            'reward': '💎 Manectite',
            'desc': 'Mauville City’s booming Electric Leader **Wattson** is visiting Nimbasa! Bring two healthy leads for a Double Battle against his Lv 28 Electric/Psychic trio (Chingling, Elekid, Mega Manectric) to claim **Manectite** right before Elesa’s Gym!',
            'tids': [833],
        },
        {
            'placement': 'area', 'zid': 62, 'order': 40, 'kind': 'NIMBASA AMUSEMENT PARK', 'accent': '#475569',
            'title': 'Amusement Park',
            'sub': 'Neo Plasma & Ferris Wheel',
            'loc': 'Nimbasa Amusement Park',
            'reward': '💰 Extra EXP Before Elesa',
            'desc': 'Clear the roaming Neo Team Plasma Grunts (Lv 28) and challenge the Ferris Wheel trainers (Rich Boy Rolan & Lady Colette, Lv 26–27) for extra EXP before stepping onto Elesa’s runway.',
            'tids': [359, 751, 621, 148],
        },
    ],
    'ch-5': [
        {
            'placement': 'area', 'zid': 329, 'kind': 'MULTI-BATTLE SHOWCASE', 'accent': '#ea580c',
            'title': 'Heartbreaker Charles',
            'sub': 'Rotation & Triple Battle Showcase',
            'loc': 'Route 5 Asphalt Road',
            'reward': '⚔ Mandatory Multi-Battle Practice',
            'desc': 'Self-proclaimed Heartbreaker Charles intercepts you on Route 5 to showcase Gen 5’s signature Rotation and Triple Battle formats before you cross Driftveil Drawbridge!',
            'tids': [339, 340],
        },
        {
            'placement': 'post_gym', 'after_stage': '5.5', 'zid': 96, 'order': 10, 'kind': 'POST-GYM 5 · PLASMA HARBOR RAID #1', 'accent': '#1e293b',
            'title': 'Plasma Frigate Raid',
            'sub': 'Driftveil Pier Deck Grunts',
            'loc': 'Driftveil South Harbor',
            'reward': '🔓 Opens Route 6 & HM03 Surf',
            'desc': 'Immediately after the Driftveil PWT bracket, board the docked **Plasma Frigate** at the southern pier: beat the two Lv 35 deck Grunts solo, then team up with Hugh in a Multi Battle against two more Grunts before the Shadow Triad warps you ashore!',
            'tids': [372, 373, 376, 377],
        },
    ],
    'ch-6': [
        {
            'placement': 'area', 'zid': 331, 'kind': 'KALOS CAMEO · BOUNDLESS EXCLUSIVE', 'accent': '#0284c7',
            'title': 'Clemont',
            'sub': 'Lumiose City’s Electric Inventor',
            'loc': 'Route 6 · Season Research Lab',
            'reward': '🎁 Ph.D. Costume',
            'desc': '“Pardon me, I was just testing my weather sensor. I’m Clemont!” Lumiose City’s Electric inventor challenges you inside the Weather Institute (Lv 32: Emolga, Quilladin, Heliolisk) and gifts the **Ph.D. Costume**.',
            'tids': [868],
        },
        {
            'placement': 'area', 'zid': 107, 'kind': 'KALOS CAMEO · BOUNDLESS EXCLUSIVE', 'accent': '#dc2626',
            'title': 'Korrina',
            'sub': 'Shalour City’s Fighting Successor',
            'loc': 'Mistralton City Runway',
            'reward': '🎁 Libre Costume',
            'desc': 'Roller-skating Fighting Leader Korrina bumps straight into you in Mistralton City (Lv 39: Hawlucha, Pangoro, Hakamo-o) to preach the bond of Mega Evolution and award the **Libre Costume**!',
            'tids': [869],
        },
    ],
    'ch-7': [
        {
            'placement': 'area', 'zid': 412, 'kind': 'KANTO MEGA CAMEO', 'accent': '#0ea5e9',
            'title': 'Misty',
            'sub': 'Cerulean City’s Tomboyish Mermaid',
            'loc': 'Undella Town Waterfront',
            'reward': '💎 Gyaradosite',
            'desc': 'After clearing Rival Hugh’s ambush in Undella Town, challenge visiting Cerulean Gym Leader **Misty** (Lv 45: Politoed, Primarina, Gyarados) on the waterfront to win **Gyaradosite**!',
            'tids': [856],
        },
        {
            'placement': 'post_gym', 'zid': 120, 'after_stage': '7.4', 'order': 10, 'kind': 'OPELUCID DEEP FREEZE · BEAT 1 OF 3', 'accent': '#1e293b',
            'title': 'Frozen Opelucid',
            'sub': 'Neo Team Plasma Vanguard',
            'loc': 'Opelucid City Frozen Plaza',
            'reward': '🔓 Clears Path to Sage Zinzolin',
            'desc': 'The instant Kyurem’s sub-zero blast freezes Opelucid City, fight past three invading Neo Team Plasma vanguard squads (Lv 46) across the icy streets to reach Sage Zinzolin!',
            'tids': [585, 586, 587],
        },
    ],
    'ch-8': [
        {
            'placement': 'area', 'zid': 348, 'kind': 'KALOS CHAMPION CAMEO · MEGA STONE!', 'accent': '#a855f7',
            'title': 'Diantha',
            'sub': 'Kalos’s Radiant Champion',
            'loc': 'Route 9 · Shopping Mall Nine',
            'reward': '💎 Gardevoirite + Power Herb',
            'desc': 'At Shopping Mall Nine, Diantha’s Diancie can spend a Power Herb to fire Meteor Beam immediately. Use Protect on the shot, then hit back with Steel. Try the prize on Route 13’s Solrock with SolarBeam at Lv 45. Clear the rain before using it against Marlon.',
            'tids': [857],
        },
    ],
    'ch-9': [
        {
            'placement': 'pre_gym', 'zid': 120, 'kind': 'GALAR CHAMPION CAMEO · THAWED OPELUCID', 'accent': '#b91c1c',
            'title': 'Leon',
            'sub': 'Galar’s Unbeatable Champion',
            'loc': 'Thawed Opelucid City Plaza',
            'reward': '💎 Charizardite G',
            'desc': 'Once Team Plasma’s freeze on Opelucid City is lifted, fly back to Opelucid City before challenging the Pokémon League to duel visiting Galar Champion **Leon** (Lv 60: Seismitoad, Aegislash, Dragapult, Rhyperior, Charizard) and earn **Charizardite G**!',
            'tids': [859],
        },
    ],
    'ch-10': [
        {
            'placement': 'area', 'zid': 389, 'order': 20, 'kind': 'ALOLA POSTGAME ARC · BEAT 3 OF 5', 'accent': '#6d28d9',
            'title': 'Aether Intercept',
            'sub': 'Nuvema Lab Cosmog Ambush',
            'loc': 'Nuvema Town · Juniper’s Lab',
            'reward': '🌌 Points Trail to P2 Laboratory',
            'desc': 'After defeating Team Skull in Dreamyard and claiming Lv 5 Cosmog at Juniper’s Lab, two **Aether Foundation Employees** (Lv 67) arrive to seize Cosmog—clear both before pursuing Lusamine to P2 Laboratory!',
            'tids': [846, 847],
        },
        {
            'placement': 'area', 'zid': 152, 'order': 10, 'kind': 'ALOLA POSTGAME ARC · BEAT 2A OF 5', 'accent': '#9333ea',
            'title': 'Plumeria',
            'sub': 'Team Skull’s Poison Admin',
            'loc': 'Dreamyard Ruins',
            'reward': '🔓 Opens Path to Boss Guzma',
            'desc': 'Following Gladion’s warning east into Dreamyard brings you face-to-face with Team Skull’s “Big Sister” **Plumeria** (Lv 66: Muk, Toxapex, Salazzle)—pack Ground and Psychic coverage!',
            'tids': [845],
        },
        {
            'placement': 'area', 'zid': 152, 'order': 20, 'kind': 'ALOLA POSTGAME ARC · BEAT 2B OF 5', 'accent': '#475569',
            'title': 'Boss Guzma',
            'sub': 'Team Skull’s Destruction Leader',
            'loc': 'Dreamyard Central Ruins',
            'reward': '🔓 Clears Dreamyard → Claim Cosmog at Nuvema Lab',
            'desc': 'Right past Plumeria waits Team Skull Boss **Guzma** himself (Lv 66: Ariados, Masquerain, Golisopod)! Watch out for Golisopod’s First Impression priority—Rock and Electric shred his Bug core.',
            'tids': [844],
        },
        {
            'placement': 'area', 'zid': 113, 'order': 10, 'kind': 'UNOVA POSTGAME · MEGA STONE CAMEO', 'accent': '#0891b2',
            'title': 'Brycen',
            'sub': 'Former Icirrus Ice Leader',
            'loc': 'Icirrus City Gym',
            'reward': '💎 Crabominite',
            'desc': 'Step back into Icirrus City’s frozen Gym to challenge former Ice Leader **Brycen** (Lv 64: Avalugg, Cryogonal, Mamoswine, Crabominable, Beartic) and win **Crabominite**!',
            'tids': [855],
        },
        {
            'placement': 'area', 'zid': 387, 'order': 10, 'kind': 'SINNOH CAMEO · ROUTE 18', 'accent': '#0284c7',
            'title': 'Crasher Wake',
            'sub': 'Pastoria’s Masked Water Crusher',
            'loc': 'Route 18 Coastline',
            'reward': '💰 High-EXP Water Benchmark',
            'desc': 'Pastoria City’s masked Water-type Gym Leader **Crasher Wake** is training along Route 18’s surfable cliffs with a full Drizzle Rain squad (Lv 72: Pelipper, Floatzel, Ludicolo, Quagsire, Swampert)!',
            'tids': [832],
        },
        {
            'placement': 'area', 'zid': 508, 'order': 10, 'kind': 'SINNOH MULTIVERSE ARC · BEAT 1 OF 2', 'accent': '#4f46e5',
            'title': 'Team Galactic',
            'sub': 'Castelia Pier Vanguard Squad',
            'loc': 'Castelia Harbor & Subway',
            'reward': '🔓 Leads Looker to the Distortion World',
            'desc': 'Before riding the Brown Line to Anville Town’s Distortion World, sweep aside three **Team Galactic Grunts** (Lv 64–66) scouting Unova for Boss Cyrus!',
            'tids': [829, 830, 831],
        },
        {
            'placement': 'area', 'zid': 584, 'order': 5, 'kind': 'CASTELIA POSTGAME · GAME FREAK HQ', 'accent': '#0f766e',
            'title': 'Morimoto & Nishino',
            'sub': 'GAME FREAK Postgame Rematch',
            'loc': 'Castelia GAME FREAK 22F',
            'reward': '💰 Daily High-EXP Postgame Rematches',
            'desc': 'Return to Castelia’s GAME FREAK HQ after the Hall of Fame to rematch **Morimoto** and **Nishino** at full 5-Pokémon Lv 67 strength—both developer rosters are listed below!',
            'tids': [140, 591],
        },
        {
            'placement': 'area', 'zid': 64, 'order': 10, 'kind': 'PALDEA CAMEO · NIMBASA POSTGAME', 'accent': '#eab308',
            'title': 'Iono',
            'sub': 'Levincia’s Supercharged Streamer',
            'loc': 'Nimbasa City',
            'reward': '💿 TM184 Supercell Slam',
            'desc': 'Return to Nimbasa City in the postgame to battle visiting Paldea Electric Gym Leader **Iono** (Lv 64–66: Hisuian Electrode, Kilowattrel, Guts Luxray, Mismagius, Magnezone, Electromorphosis Bellibolt) and earn **TM184 Supercell Slam**!',
            'tids': [870],
        },
    ],
    'ch-11': [
        {
            'placement': 'area', 'zid': 1024, 'order': 10, 'kind': 'JOHTO ACT I · OLIVINE CITY CAMEO', 'accent': '#dc2626',
            'title': 'Charlotte',
            'sub': 'Visiting Fire & Sun Specialist',
            'loc': 'Olivine City Interior',
            'reward': '💰 High-Level Johto Warm-Up',
            'desc': 'Right after landing in Olivine City from Unova, spot visiting Fire/Grass specialist **Charlotte** (Lv 77: Bellossom, Volcarona)—wait until your team hits Lv 72+ or bring a fast Rock attacker!',
            'tids': [1044],
        },
        {
            'placement': 'area', 'zid': 1044, 'order': 10, 'kind': 'JOHTO ACT I · ECRUTEAK DANCE THEATER', 'accent': '#9333ea',
            'title': 'Rocket Intruder',
            'sub': 'Ecruteak Dance Theater Ambush',
            'loc': 'Ecruteak Dance Theater',
            'reward': '🔓 Clears Dance Theater (Return in Ch. 13 for Kimono Girls)',
            'desc': 'Drive the unruly **Team Rocket Grunt** (Lv 75: Ludicolo, Hitmontop, Weezing) off the stage of Ecruteak’s Dance Theater to restore peace until the Bell Tower ritual in Chapter 13!',
            'tids': [1073],
        },
    ],
    'ch-12': [
        {
            'placement': 'area', 'zid': 1108, 'order': 10, 'kind': 'SPROUT TOWER APEX · VIOLET CITY', 'accent': '#059669',
            'title': 'Elder Li',
            'sub': 'Master of Sprout Tower Summit',
            'loc': 'Violet City · Sprout Tower',
            'reward': '🔓 Clears Sprout Tower Challenge',
            'desc': 'Climb the swaying wooden pillar of Violet City’s Sprout Tower to earn the respect of **Elder Li** (Lv 64: Noctowl, Tangrowth, Victreebel) before challenging Falkner’s Gym!',
            'tids': [1081],
        },
        {
            'placement': 'area', 'zid': 1038, 'order': 10, 'kind': 'AZALEA TOWN · SLOWPOKE WELL', 'accent': '#be123c',
            'title': 'Scientist Mable',
            'sub': 'Team Flare’s Slowpoke Well Raid',
            'loc': 'Azalea Slowpoke Well',
            'reward': '🔓 Frees Azalea’s Slowpoke & Opens Bugsy’s Gym',
            'desc': 'Descend into Azalea Town’s Slowpoke Well to drive out Team Flare Scientist **Mable** (Lv 68: Metagross, Klefki, Houndoom)—Ground and Fighting moves clear her Steel/Dark trio cleanly!',
            'tids': [1112],
        },
        {
            'placement': 'area', 'zid': 1040, 'after_boss': 'whitney', 'order': 20, 'kind': 'GOLDENROD UNDERGROUND · TEAM FLARE', 'accent': '#991b1b',
            'title': 'Scientist Bryony',
            'sub': 'Team Flare’s Underground Plot',
            'loc': 'Goldenrod Underground',
            'reward': '🔓 Exposes Team Flare’s Radio Tower Plot',
            'desc': 'Beneath Goldenrod City, intercept Team Flare Scientist **Bryony** (Lv 69–71: Liepard, Kingambit, Manectric) before her squad seizes the Radio Tower in Chapter 13!',
            'tids': [1147],
        },
    ],
    'ch-13': [
        {
            'placement': 'area', 'zid': 1207, 'after_stage': '13.1', 'order': 10, 'kind': 'RADIO TOWER SIEGE · BEAT 1 OF 2', 'accent': '#b91c1c',
            'title': 'Bryony Rematch',
            'sub': 'Goldenrod Radio Tower Siege',
            'loc': 'Goldenrod Radio Tower',
            'reward': '🎁 HM07 Waterfall · Clears Path to Boss Lysandre',
            'desc': 'Storm Goldenrod Radio Tower after earning 7 Johto Badges and defeat **Bryony’s** upgraded Lv 78–79 squad (Liepard, Kingambit, Manectric) to claim **HM07 Waterfall** and confront Lysandre at the summit!',
            'tids': [1225],
        },
        {
            'placement': 'area', 'zid': 1207, 'after_stage': '13.2', 'order': 10, 'kind': 'BELL TOWER RITUAL · 5-STAGE GAUNTLET', 'accent': '#9333ea',
            'title': 'Kimono Girls',
            'sub': '5-Stage Eeveelution Gauntlet',
            'loc': 'Ecruteak Dance Theater',
            'reward': '🔥 Summons Ho-Oh (Lv 87) Atop Bell Tower',
            'desc': 'After clearing Radio Tower, return to Ecruteak’s Dance Theater to challenge all **five Kimono Girls** (Zuki, Naoko, Miki, Sayo & Kuni, Lv 83–88) in succession! All five Eeveelution masters are listed below.',
            'tids': [1271, 1267, 1270, 1268, 1269],
        },
        {
            'placement': 'area', 'zid': 1207, 'after_stage': '13.3', 'order': 10, 'kind': 'MT. MORTAR WATERFALL DEPTHS', 'accent': '#ea580c',
            'title': 'Karate King Kiyo',
            'sub': 'Mt. Mortar Waterfall Master',
            'loc': 'Mt. Mortar Inner Cavern',
            'reward': '🎁 Lv 19 Gift Tyrogue',
            'desc': 'With **HM07 Waterfall** in hand from Radio Tower, climb the waterfalls deep inside Mt. Mortar to challenge **Karate King Kiyo** (Lv 70–72: Hitmonlee, Gallade, Annihilape) and earn his **Lv 19 Gift Tyrogue**!',
            'tids': [1259],
        },
    ],
}


# ---------------------------------------------------------------------------
# Collector's Edition Full-Page Trainer Dossiers for All 29 Milestone Bosses
# Gives every Gym Leader, Elite Four member, Villain Leader, Champion & Red
# rich official-strategy-guide lore, character background, motto & battle profile.
# ---------------------------------------------------------------------------
MILESTONE_DOSSIERS: dict[str, dict] = {
    'cheren': {
        'epithet': 'The Strategist of the Ideal Path',
        'region': 'Unova · Aspertia City Gym',
        'specialty': ['Normal'],
        'quote': '“You can’t become truly strong just by chasing power—show me how you and your Pokémon support one another.”',
        'bio': (
            'Two years ago, Cheren journeyed across Unova alongside Hilbert/Hilda and Bianca in search of what true strength means. '
            'Now appointed as both head teacher of Aspertia’s Trainers’ School and Unova’s newest Gym Leader, he uses his disciplined Normal-type team '
            'to test whether rookie Trainers understand setup tempo, stat drops, and type fundamentals before they leave southwestern Unova.'
        ),
        'signature': 'Work Up Tempo Core — Punishes passive play with +1/+1 setup while teaching Intimidate, Fighting STAB, and defensive pivots.',
    },
    'roxie': {
        'epithet': 'Virbank’s Poison-Rock Bassist',
        'region': 'Unova · Virbank City Gym',
        'specialty': ['Poison'],
        'quote': '“Get ready! I’m gonna knock some sense outta ya with my Poison-type riffs!”',
        'bio': (
            'Frontwoman and bass guitarist of the punk trio Koffing and the Toxics, Roxie runs Virbank City’s subterranean live-house Gym while '
            'constantly sparring with her ferry-captain father over his Pokéstar Studios acting dreams. On stage, her Poison-type roster plays like a relentless '
            'punk chorus—layering Toxic Spikes and Venoshock multipliers to overwhelm unprepared teams that lack Steel or Poison answers.'
        ),
        'signature': 'Venoshock doubles against poisoned foes. Grounded Poison types absorb Toxic Spikes. Steel types ignore them, but Salandit can poison either type with Corrosion and Toxic.',
    },
    'burgh': {
        'epithet': 'Castelia’s Premier Bug Artist',
        'region': 'Unova · Castelia City Gym',
        'specialty': ['Bug'],
        'quote': '“My Bug-type Pokémon are living masterpieces—and now, let me unveil the brilliance of Mega Evolution!”',
        'bio': (
            'Eccentric, compassionate, and endlessly inspired by the natural forms of Bug-type Pokémon, Burgh splits his time between his Castelia City art studio '
            'and protecting the metropolis’s parks and sewers alongside Iris. In Boundless Black 2 Redux, Burgh marks a landmark turning point of the entire campaign: '
            'he is the VERY FIRST Gym Leader to unleash Mega Evolution on BOTH Normal and Challenge modes, rewarding Scizorite to launch your own Mega journey.'
        ),
        'signature': 'First Mega Evolution Milestone (Mega Scizor) — Pairs Sticky Web & Sleep Powder control with Technician Bullet Punch wallbreaking.',
    },
    'elesa': {
        'epithet': 'Shining Beauty of Nimbasa’s Runway',
        'region': 'Unova · Nimbasa City Gym',
        'specialty': ['Electric'],
        'quote': '“Let’s make this battle dazzle! My Electric-types will leave your head spinning!”',
        'bio': (
            'Unova’s most famous supermodel and style icon, Elesa upgraded from her old amusement-park roller coaster to a neon fashion-runway Gym in the heart of Nimbasa City. '
            'Behind her glamorous persona lies one of Unova’s sharpest tactical minds: she weaponizes Electric Terrain and Volt Switch momentum loops to dance around slow Ground types '
            'before closing with her levitating Mega Eelektross.'
        ),
        'signature': 'Electric Terrain + Volt Switch Pivot Loop — Grounds that lack secondary coverage get baited by Flying/Levitate pivots and Mega Eelektross.',
    },
    'clay': {
        'epithet': 'Driftveil’s Mining Mogul',
        'region': 'Unova · Driftveil City Gym',
        'specialty': ['Ground'],
        'quote': '“Talk’s cheap, kid! Step into my mine and show me if yer team can weather a real sandstorm!”',
        'bio': (
            'A self-made coal and mineral baron who built Driftveil City into Unova’s trading hub—and personally bankrolled the Pokémon World Tournament—Clay respects '
            'grit and preparation above all else. Deep beneath his minecart elevator maze, Clay unleashes a devastating Sandstorm offense built around Sand Stream '
            'and Mega Excadrill.'
        ),
        'signature': 'Excadrill has Sand Rush before Mega Evolution. Mega Excadrill has Piercing Drill, so contact moves can deal reduced damage through Protect.',
    },
    'skyla': {
        'epithet': 'Highflying Pilot of Mistralton',
        'region': 'Unova · Mistralton City Gym',
        'specialty': ['Flying'],
        'quote': '“Fasten your seatbelt! Once my Tailwind catches your wings, you won’t be able to keep up!”',
        'bio': (
            'Mistralton City’s cheerful Ace cargo pilot and granddaughter of the airfield’s founder, Skyla ferries supplies across Unova’s mountains when she isn’t tending '
            'injured Pokémon atop Celestial Tower. Inside her jet-engine wind tunnel, she commands blinding speed control through Tailwind and pivots cleanly into '
            'Dragon/Fairy Pixilate Mega Altaria.'
        ),
        'signature': 'Tailwind Speed Control + Pixilate Mega Altaria — Turns Normal moves into Fairy STAB nukes; Ice, Steel, and Electric pressure clip her wings.',
    },
    'drayden': {
        'epithet': 'Spartan Mayor of Opelucid',
        'region': 'Unova · Opelucid City Gym',
        'specialty': ['Dragon'],
        'quote': '“Dragons do not yield to hesitation. Climb my spires and prove your bond can endure their fury!”',
        'bio': (
            'Mayor of Opelucid City, mentor to Champion Iris, and guardian of Unova’s ancient legends of the Original Dragon and the DNA Splicers, Drayden trains '
            'by wrestling Pokémon himself to keep his spirit iron-hard. Immediately after his Gym trial atop the twin mechanical dragons, Neo Team Plasma attacks Opelucid '
            'with Kyurem’s ice cannon—making Drayden the gateway to Unova’s climactic final act.'
        ),
        'signature': 'Use Intimidate against physical Dragon Dance users. Keep a special wall for Mega Drampa.',
    },
    'marlon': {
        'epithet': 'Wave-Riding Guardian of Humilau',
        'region': 'Unova · Humilau City Gym',
        'specialty': ['Water'],
        'quote': '“Don’t overthink it, yeah? Ride the current, trust your squad, and let’s make a massive splash!”',
        'bio': (
            'Laid-back, sun-tanned, and deeply in tune with the sea, Marlon serves as Humilau City’s protector and Unova’s final Gym Leader. '
            'Don’t let his easygoing surfer demeanor fool you: once Rain hits his lily-pad arena, Pelipper’s Drizzle powers up Barraskewda and Mega Starmie '
            'and tests whether your team is truly ready to breach the Plasma Frigate and march on the Pokémon League.'
        ),
        'signature': 'Rain strengthens Water attacks. Replace it or use Storm Drain to protect your team.',
    },
    'colress': {
        'epithet': 'Scientist of Pokémon Potential',
        'region': 'Unova · Plasma Frigate Command Bridge',
        'specialty': ['Steel', 'Electric'],
        'quote': '“My sole hypothesis is how to draw out a Pokémon’s latent power—and you are my finest test subject!”',
        'bio': (
            'An eccentric researcher who joined Neo Team Plasma solely for unlimited funding to test his activation devices, Colress feels zero loyalty to Ghetsis’s conquest—only '
            'pure scientific fascination with what makes Trainers and Pokémon strong. Defeating his meticulously engineered Steel/Electric machine-core aboard the Plasma Frigate '
            'finally proves to him that trust—not forced control—unlocks true potential.'
        ),
        'signature': 'Anti-Ground Steel/Electric Tech Core — Pairs Magnet Rise, Air Balloon, and Volt Switch traps with high-defense Steel pivots.',
    },
    'ghetsis': {
        'epithet': 'Mastermind of Neo Team Plasma',
        'region': 'Unova · Giant Chasm Inner Cave',
        'specialty': ['Dark', 'Dragon'],
        'quote': '“You dare stand in the way of my destiny AGAIN?! Freeze along with the rest of Unova!”',
        'bio': (
            'Driven to cold fury after N and the previous hero shattered his first conspiracy two years ago, Ghetsis dropped all pretense of Pokémon liberation and rebuilt '
            'Neo Team Plasma as an outright military force wielding Kyurem’s glacial power. Cornered inside Giant Chasm after you defeat fused Black/White Kyurem, '
            'Ghetsis unleashes his ruthless, max-Frustration villain squad led by Contrary Mega Malamar.'
        ),
        'signature': 'Ruthless Coverage + Contrary Mega Malamar — Superpower boosts Attack & Defense every click; Bug moves (4× weak!) and Haze shut it down cold.',
    },
    'shauntal': {
        'epithet': 'Ghostly Novelist of the Elite Four',
        'region': 'Unova League · Ghost Chamber',
        'specialty': ['Ghost'],
        'quote': '“Every battle is a gripping chapter—let me record the tale of how you face my spirits!”',
        'bio': (
            'An imaginative author who weaves real Trainers’ battles into bestselling gothic novels, Shauntal greets challengers amidst floating spectral flames. '
            'Her Ghost-type squad punishes careless physical attackers with Will-O-Wisp burns, Focus Sash reversals, and blazing Special Attack from Infiltrator Mega Chandelure.'
        ),
        'signature': 'Burn & Special Wallbreaking + Infiltrator Mega Chandelure — Bypasses Reflect/Light Screen/Substitute; Dark & Water/Ground answers shine.',
    },
    'grimsley': {
        'epithet': 'Unova’s High-Stakes Gambler',
        'region': 'Unova League · Dark Chamber',
        'specialty': ['Dark'],
        'quote': '“Life is a serious battle, and you have to use the tools you’re given. Let’s see your hand!”',
        'bio': (
            'Scion of a fallen noble family who turned to high-stakes philosophy, Grimsley treats every turn of battle like a calculated wager. '
            'His Dark-type lineup stacks Knock Off item disruption, priority Sucker Punch mind games (on Challenge), and Moxie/Strong Jaw sweepers that snowball the instant you drop a slot.'
        ),
        'signature': 'Item Disruption & Priority Pressure — Fairy and Fighting tanks dominate once you play cleanly around Sucker Punch and Knock Off.',
    },
    'marshal': {
        'epithet': 'Alder’s Fighting-Type Disciple',
        'region': 'Unova League · Fighting Chamber',
        'specialty': ['Fighting'],
        'quote': '“Master Alder taught me never to hold back! Come at me with every ounce of your spirit!”',
        'bio': (
            'Hand-trained by former Champion Alder, Marshal is the physical powerhouse of the Unova Elite Four—a stoic martial artist constantly refining both body and mind. '
            'Every Pokémon on his squad carries Rock or Dark coverage specifically to ambush careless Flying and Psychic sweepers, anchored by brutal Guts and Sturdy breakers.'
        ),
        'signature': 'Sturdy & Rock-Covered Brawlers — Don’t rely solely on frail Flyers; Fairy, Ghost, and bulky Psychic walls with burn/Intimidate thrive here.',
    },
    'caitlin': {
        'epithet': 'Awakened Psychic of the Elite Four',
        'region': 'Unova League · Psychic Chamber',
        'specialty': ['Psychic'],
        'quote': '“I have mastered both my temper and my psychic power. Show me a battle worthy of my waking!”',
        'bio': (
            'Once the hot-tempered Lady of the Sinnoh/Johto Battle Castle whose emotions had to be checked by Darach, Caitlin has blossomed into a composed, regal '
            'Elite Four master. Her Mega Gardevoir punishes Dark attackers with Fairy damage. Keep a Steel switch ready, especially under Challenge’s Psychic Terrain.'
        ),
        'signature': 'Calm Mind and Mega Gardevoir punish passive play. Attack on the physical side and save Steel coverage for Gardevoir.',
    },
    'iris': {
        'epithet': 'Dragon Champion of Unova',
        'region': 'Unova League · Champion’s Throne',
        'specialty': ['Dragon'],
        'quote': '“Welcome to the very top of Unova! My Dragons and I have been waiting to battle you with all our hearts!”',
        'bio': (
            'Raised in the Village of Dragons and mentored personally by Drayden, young Iris ascended from Opelucid’s Gym prodigy to become Unova’s radiant Champion. '
            'Beneath her cheerful grin lies a ferocious Dragon championship squad combining Hydreigon, Goodra, Multiscale Dragonite, Dragon/Steel Haxorus, and a devastating Mega Salamence ace.'
        ),
        'signature': 'Championship Dragon + Coverage Core — Covers Ice/Fairy weaknesses with Steel/Fire/Rock; bring a Fairy wall, Ice priority, and hazard control.',
    },
    'chuck': {
        'epithet': 'Waterfall Brawler of Cianwood',
        'region': 'Johto · Cianwood City Gym (Act I)',
        'specialty': ['Fighting'],
        'quote': '“WAHAHAHA! I lift boulders under waterfalls every morning—let’s see if your Unova team can take a punch!”',
        'bio': (
            'The first Johto Gym Leader awaiting Unova Champions who sail across the sea to Olivine and Cianwood! A boisterous martial artist who trains under freezing cascades, '
            'Chuck kicks off Johto’s Lv 66+ postgame gauntlet with heavy-hitting Fighting brawlers, Pure Power Mega Medicham, and a Belly Drum + Sitrus Berry Water Absorb Poliwrath ace.'
        ),
        'signature': 'Johto Act I Gatekeeper (Lv 66) — High-octane Fighting physical breakers backed by anti-Flying coverage.',
    },
    'jasmine': {
        'epithet': 'Guardian of Glitter Lighthouse',
        'region': 'Johto · Olivine City Gym (Act I)',
        'specialty': ['Steel'],
        'quote': '“Thank you for saving Amphy… Now, please forgive me—I must test you with all of Steel’s unyielding resolve.”',
        'bio': (
            'Gentle and soft-spoken when nursing her beloved Lighthouse Ampharos Amphy, Jasmine becomes an immovable wall the moment she steps onto Olivine Gym’s battlefield. '
            'Her Steel fortress boasts sky-high Defense, Electric/Water support, and Sheer Force Mega Steelix—rewarding Fire, Ground, and Fighting special/physical precision.'
        ),
        'signature': 'Iron Fortress + Sheer Force Mega Steelix (Lv 68) — Huge physical Defense; special Fire/Water/Ground attackers melt her Steel core.',
    },
    'morty': {
        'epithet': 'Mystic Seer of Ecruteak’s Towers',
        'region': 'Johto · Ecruteak City Gym (Act I)',
        'specialty': ['Ghost'],
        'quote': '“I have trained my whole life to witness the rainbow bird… Show me the future your Pokémon can carve!”',
        'bio': (
            'Keeper of Ecruteak City’s sacred legends of Ho-Oh and the Burned Tower, Morty possesses quiet clairvoyance and razor-sharp Ghost tactics. '
            'Defeating his high-Speed Ghost lineup (featuring Shadow Tag / Bad Dreams Mega Gengar pressure and status traps) unlocks both non-linear Act II branches across Johto.'
        ),
        'signature': 'High-Speed Ghost Trap + Mega Gengar (Lv 70) — Fast Dark/Ghost priority, Pursuit/Sucker Punch, and Normal/Dark pivots keep him contained.',
    },
    'falkner': {
        'epithet': 'Elegant Master of Violet’s Skies',
        'region': 'Johto · Violet City Gym (Act II West)',
        'specialty': ['Flying'],
        'quote': '“People say Bird Pokémon can be clipped by a single jolt—I’ll show you the true majesty of the sky!”',
        'bio': (
            'Inheriting Violet City’s Gym from his father, Falkner prides himself on graceful, lightning-fast aerial offense. '
            'In Boundless Black 2 Redux’s Johto Act II, his squad has leveled into a full Lv 72 Sky-Dominance team spearheaded by No Guard Mega Pidgeot firing 100%-accurate Hurricanes.'
        ),
        'signature': 'No Guard Mega Pidgeot + Aerial Speed (Lv 72) — Hurricane never misses; bulky Electric, Rock, and Steel walls ground his momentum.',
    },
    'bugsy': {
        'epithet': 'Bug Encyclopedia of Azalea',
        'region': 'Johto · Azalea Town Gym (Act II West)',
        'specialty': ['Bug'],
        'quote': '“My research into Bug-types never stops—let’s test every synergy I’ve uncovered!”',
        'bio': (
            'Though still young, Azalea Town’s prodigy researcher knows every nuance of Bug-type momentum, pivot chains, and setup combos. '
            'His Choice Scarf Heracross threatens fast knockouts. Save a Fire move for Mega Scizor.'
        ),
        'signature': 'U-turn Pivot Swarm + Mega Bug Breaker (Lv 74) — Stealth Rock, Fire, Flying, and Rock pressure shatter his frail speedsters.',
    },
    'whitney': {
        'epithet': 'Goldenrod’s Terrifying Star',
        'region': 'Johto · Goldenrod City Gym (Act II West)',
        'specialty': ['Normal'],
        'quote': '“Everyone’s into Pokémon, so I got into it too! Just try stopping my unstoppable Normal-type squad!”',
        'bio': (
            'Infamous across Pokémon history for traumatizing challengers with Miltank’s Rollout and Attract, Goldenrod’s bubbly powerhouse returns at Lv 78 '
            'with a thoroughly modernized Normal-type squad—stacking Scrappy/Parental Bond wallbreaking, recovery, and bulky disruptors that hit far harder than their cute looks suggest.'
        ),
        'signature': 'Bulky Normal Offense + Mega Normal Breaker (Lv 78) — Strong Fighting STAB, Rocky Helmet/Burn, and Ghost pivots (watch Scrappy!) win the day.',
    },
    'pryce': {
        'epithet': 'Winter Teacher of Mahogany Town',
        'region': 'Johto · Mahogany Town Gym (Act II East)',
        'specialty': ['Ice'],
        'quote': '“I have lived through fifty winters alongside my Pokémon. Let the blizzard test your endurance!”',
        'bio': (
            'Known across Johto as the Teacher of Winter’s Harshness, veteran master Pryce commands freezing Snow/Hail weather with quiet dignity. '
            'His Lv 76 Mahogany squad pairs Snow Warning, Aurora Veil half-damage screens, and devastating Ice/Ground offense that punishes anyone who fails to break his weather.'
        ),
        'signature': 'Snow Warning + Aurora Veil Blizzard Core (Lv 76) — Brick Break / Psychic Fangs (shatters Veil!), Fire/Fighting/Steel, or weather flips dismantle him.',
    },
    'clair': {
        'epithet': 'Blessed User of Dragon Pokémon',
        'region': 'Johto · Blackthorn City Gym (Act II Finale)',
        'specialty': ['Dragon'],
        'quote': '“I am the world’s best Dragon master—I can hold my own against even the Pokémon League!”',
        'bio': (
            'Cousin of Champion Lance and proud heiress of Blackthorn City’s Dragon clan, Clair refuses to surrender Johto’s final Gym Badge until you prove yourself '
            'both in battle and inside the sacred Dragon’s Den. Her Lv 80 Dragon squad combines Rain-boosted Kingdra, anti-Fairy Steel/Poison coverage, and ferocious Mega Dragon power.'
        ),
        'signature': 'Blackthorn Dragon Core + Kingdra/Mega Ace (Lv 80) — Fairy + Steel defensive cores and Ice priority check her sweepers.',
    },
    'will': {
        'epithet': 'Masked Psychic of Indigo Plateau',
        'region': 'Johto League · Room #1',
        'specialty': ['Psychic'],
        'quote': '“I have trained all around the world to sharpen my Psychic craft. Losing is not an option!”',
        'bio': (
            'Opening the Johto Elite Four gauntlet at Lv 87–88, the enigmatic masked Psychic Will wields Trick Room Bronzong, Magic Bounce Xatu, '
            'Speed Boost Focus Sash Espathra, Life Orb Latios, and Mega Slowbro to punish anyone who enters Indigo Plateau without Dark or U-turn pressure.'
        ),
        'signature': 'Trick Room + Speed Boost & Mega Slowbro Core (Lv 87–88) — Dark-types, U-turn momentum, and priority checks break his rhythm.',
    },
    'koga': {
        'epithet': 'Master Ninja of Indigo Plateau',
        'region': 'Johto League · Room #2',
        'specialty': ['Poison'],
        'quote': '“Fwahahaha! Prepare to experience the despair of my Poison techniques and shadow traps!”',
        'bio': (
            'Having passed Fuchsia City’s Gym to his daughter Janine, master shinobi Koga ascended to the Indigo Elite Four with lethal Poison-type discipline. '
            'At Lv 87–88, his squad mixes Toxic/hazard pressure, blistering Speed, and brutal Steel-covered Poison attackers.'
        ),
        'signature': 'Ninja Hazard & Poison Striker Core (Lv 87–88) — Steel-types and Ground/Psychic wallbreakers neutralize his poison attrition.',
    },
    'bruno': {
        'epithet': 'Iron-Willed Brawler of Indigo',
        'region': 'Johto League · Room #3',
        'specialty': ['Fighting'],
        'quote': '“Through rigorous training, people and Pokémon can become stronger without limit! Hoo hah!”',
        'bio': (
            'A towering martial artist who trains alongside his Fighting-types in mountain wilderness, Bruno tests pure physical endurance at Lv 88–89. '
            'Every bruiser on his team hits like a freight train and packs Rock/Dark/Ice coverage to punish frail Fairy, Psychic, and Flying counters.'
        ),
        'signature': 'Relentless Physical Fighting Powerhouse (Lv 88–89) — Intimidate cycling, Will-O-Wisp burns, and bulky Fairy/Ghost walls break his stride.',
    },
    'karen': {
        'epithet': 'Dark-Type Visionary of Indigo',
        'region': 'Johto League · Room #4',
        'specialty': ['Dark'],
        'quote': '“Strong Pokémon. Weak Pokémon. That is only the selfish perception of people. Truly skilled Trainers win with their favorites.”',
        'bio': (
            'Beloved for her iconic philosophy of winning with the Pokémon you love, Karen is the final gatekeeper before Champion Lance at Lv 88–89. '
            'Her Dark-type ensemble blends nasty status disruption, priority Sucker Punch, and ferocious Mega Dark sweepers.'
        ),
        'signature': 'Wild-Hearted Dark Disruption + Mega Sweeper (Lv 88–89) — Fairy and Fighting cores with status/priority answers conquer her room.',
    },
    'lance': {
        'epithet': 'Dragon Champion of Kanto & Johto',
        'region': 'Indigo Plateau · Champion’s Hall',
        'specialty': ['Dragon', 'Flying'],
        'quote': '“There is no need for words now—we will battle to determine who is the stronger of the two of us!”',
        'bio': (
            'Born of Blackthorn’s Dragon clan, sworn protector of justice across Kanto and Johto, and victor alongside you against villain plots, Champion Lance '
            'stands at the summit of Indigo Plateau at Lv 90. His iconic Dragon armada features Gyarados, Spikes Garchomp, Baxcalibur, Choice Band Roaring Moon, Mega Salamence, and Heavy-Duty Boots Multiscale Dragonite.'
        ),
        'signature': 'Indigo Dragon Armada + Mega Salamence & Boots Dragonite (Lv 90) — Stealth Rock chips Salamence and Baxcalibur. multi-hit Ice or priority breaks Dragonite’s Multiscale through Boots.',
    },
    'red': {
        'epithet': 'Silent Legend of Mt. Silver',
        'region': 'Mt. Silver · Blizzard-Swept Peak (Final Boss)',
        'specialty': ['Champion', 'All-Type'],
        'quote': '“. . . . . .”',
        'bio': (
            'Three years after toppling Team Rocket and conquering Kanto’s Pokémon League as a ten-year-old prodigy, Red ascended the frozen summit of Mt. Silver '
            'to train in utter silence far above the world. At Lv 95—the pinnacle encounter of Boundless Black 2 Redux—his legendary Kanto dream team (Light Ball Pikachu, '
            'Mewtwo, Snorlax, Venusaur, Blastoise, and Mega Charizard Y) demands every ounce of strategy you mastered across both regions.'
        ),
        'signature': 'Ultimate Lv 95 Dual-Region Climax — Balanced Kanto Legends with Weather/Mega pressure, max IVs, and 508 Challenge EVs. Zero weak links!',
    },
}


# ---------------------------------------------------------------------------
# Contextual Key Item Field Tips (Rendered right where you obtain each item!)
# ---------------------------------------------------------------------------
KEY_ITEM_TIPS: dict[str, list[dict]] = {
    'ch-1': [
        {
            'zid': 427, 'after_stage': '1.1', 'order': 30,
            'icon': 'Town Map', 'fallback': '🗺',
            'badge': 'KEY ITEMS UNLOCKED · AFTER RIVAL BATTLE #1',
            'title': 'Running Shoes, Town Map & National Pokédex',
            'giver': 'Mom & Hugh’s Sister (Outside Aspertia Pokémon Center, after Hugh #1)',
            'points': [
                ('Running Shoes:', 'Given by Mom outside the Pokémon Center right after your battle with Hugh—hold **B** to sprint, or press **SELECT** in the overworld and flip **Auto Run: ON** so you run automatically everywhere!'),
                ('Town Map:', 'Hugh’s Sister hands you **two Town Maps** right after Mom—open yours from **Bag → Key Items** (or register to **Y**), and deliver the spare copy to Hugh at Floccesy Ranch!'),
                ('National Pokédex:', 'Unlocked alongside your Starter from Bianca with the **Habitat List**—check any route’s Habitat page to see which local species you have seen or caught.'),
            ],
        },
        {
            'zid': 437, 'after_stage': '1.2', 'order': 10,
            'icon': '', 'fallback': '📡',
            'badge': 'KEY FEATURE UNLOCKED · ROUTE 19',
            'title': 'DexNav — Radar Hunting, Hidden Abilities & Egg Moves',
            'giver': 'Bianca (Right after her Route 19 catching lesson)',
            'points': [
                ('Scan & Sneak:', 'Tap any Pokémon icon on the bottom screen to scan nearby grass, then walk slowly toward the rustling spot to trigger a special encounter!'),
                ('Rare Bonuses:', 'DexNav encounters can roll **Hidden Abilities**, rare **Egg Moves**, boosted **IVs**, and **held items**—making it your best early team-building tool.'),
                ('DexNav Shiny Chaining:', 'Every consecutive DexNav encounter increases your Shiny odds automatically—great for hunting high-IV Hidden Ability teammates!'),
            ],
        },
        {
            'zid': 0, 'after_stage': '1.4', 'order': 20,
            'icon': 'Medal Box', 'fallback': '🏅',
            'badge': 'KEY ITEM UNLOCKED · FLOCCESY TOWN (AFTER RANCH)',
            'title': 'Medal Box — Tracking Achievements Across Unova',
            'giver': 'Mr. Medal (Floccesy Town Pokémon Center, after Floccesy Ranch & Alder’s House)',
            'points': [
                ('Automatic Tracking:', 'Quietly tracks hundreds of milestones—catching streaks, type-specialist clears, exploration secrets, and battle feats.'),
                ('Claim Your Medals:', 'Whenever you see **Mr. Medal** standing inside a Pokémon Center (or visit the **Medal Office** on Castelia Street in Chapter 3), speak with him to collect every Medal you’ve earned!'),
            ],
        },
        {
            'placement': 'post_gym', 'order': 10,
            'icon': '', 'fallback': '📟',
            'badge': 'KEY ITEM UNLOCKED · AFTER CHEREN',
            'title': 'C-Gear — Bottom-Screen Hub',
            'giver': 'Bianca (Outside Aspertia Trainers’ School after Badge #1)',
            'points': [
                ('Optional Display:', 'Lives on the bottom screen for wireless status and menus—tap its **Power** icon anytime to switch it OFF if you prefer a clean bottom screen while playing.'),
            ],
        },
    ],
    'ch-3': [
        {
            'zid': 32, 'after_stage': '3.1', 'order': 5,
            'icon': 'Bicycle', 'fallback': '🚲',
            'badge': 'KEY ITEM UNLOCKED · CASTELIA WATERFRONT',
            'title': 'Bicycle — Instant 2× Speed & Fast Egg Hatching',
            'giver': 'South Waterfront Harlequin (Right as you arrive in Castelia City!)',
            'points': [
                ('Register to Y Immediately:', 'Open **Bag → Key Items**, tick **Register** on the Bicycle, and press **Y** anytime to hop on instantly—doubles travel speed and halves Egg hatch steps!'),
            ],
        },
        {
            'zid': 32, 'after_stage': '3.1', 'order': 15,
            'icon': 'Exp. Share', 'fallback': '✨',
            'badge': 'ITEM UNLOCKED · CASTELIA BATTLE COMPANY',
            'title': 'Exp. Share — Safe Team Leveling',
            'giver': 'Battle Company President (After clearing 47F & 55F above!)',
            'points': [
                ('Level New Teammates Safely:', 'Give **Exp. Share** to a newly caught or under-leveled Pokémon so it earns EXP from every battle without ever needing to switch in.'),
            ],
        },
    ],
    'ch-4': [
        {
            'zid': 326, 'after_stage': '4.1', 'order': 5,
            'icon': 'Dowsing MCHN', 'fallback': '🧭',
            'badge': 'KEY ITEM UNLOCKED · ROUTE 4 GATE',
            'title': 'Dowsing Machine — Finding Invisible Hidden Items',
            'giver': 'Bianca (Castelia → Route 4 Gate)',
            'points': [
                ('Register to Y:', 'Keep the Dowsing Machine on your **Y** quick-menu! While active on the bottom screen, glowing radar arrows point straight toward hidden treasures.'),
                ('Match the Map Pins:', 'Every **✦ Hidden Item** (blue `H` pin) on this guide’s 3D maps can now be swept—watch for hidden **Evolution Stones**, **Heart Scales**, and **Battle Items**!'),
            ],
        },
        {
            'zid': 326, 'after_stage': '4.1', 'order': 60,
            'icon': 'Scizorite', 'fallback': '💎',
            'badge': 'KEY STONE UNLOCKED · AFTER COLRESS (ROUTE 4)',
            'title': 'Mega Evolution — How to Mega Evolve in Battle',
            'giver': 'Colress (Route 4, right after defeating his Lv 26 First Test!)',
            'points': [
                ('Key Stone + Mega Stone:', 'Burgh gave you your first Mega Stone (**Scizorite**) after Badge #3, and **Colress** now hands you the **Key Stone**—officially unlocking Mega Evolution!'),
                ('Equip & Transform:', 'Give a matching **Mega Stone** to its Pokémon as a held item. In battle, tap the **Mega Evolution** icon on the Fight screen before picking your move—your Pokémon transforms mid-turn with boosted stats and a new Ability (one Mega Evolution per battle).'),
            ],
        },
    ],
    'ch-6': [
        {
            'zid': 331, 'after_stage': '6.1', 'order': 5,
            'icon': 'HM03', 'fallback': '🌊',
            'badge': 'HM UNLOCKED · ROUTE 6',
            'title': 'HM03 Surf — Water Exploration & Backtracking',
            'giver': 'Cheren (Route 6 Entrance)',
            'points': [
                ('Instant Water Access:', 'Walk up to any shoreline and press **A** to cross rivers, lakes, and coastal routes—unlocking Surf-only wild spawns like **Mudkip** right here on Route 6!'),
                ('Unlock Earlier Treasures:', 'Surf immediately opens hidden items on Routes 19, 20, Virbank, Castelia Sewers, and Relic Passage (tracked in the **Backtracking Sweep** section after Chapter 9).'),
            ],
        },
    ],
    'ch-7': [
        {
            'zid': 462, 'order': 5,
            'icon': 'Lunar Wing', 'fallback': '🌙',
            'badge': 'KEY ITEM UNLOCKED · STRANGE HOUSE',
            'title': 'Lunar Wing — Summoning Cresselia',
            'giver': 'Strange House (East of Lentimas Town)',
            'points': [
                ('Hold Onto It:', 'The Strange House puzzle rewards the **Lunar Wing**—keep it in your Key Items pocket until Postgame (Chapter 10), then walk onto **Marvelous Bridge** to encounter Static **Cresselia (Lv 75)**!'),
            ],
        },
    ],
    'ch-8': [
        {
            'zid': 474, 'after_stage': '8.2', 'order': 5,
            'icon': 'Colress MCHN', 'fallback': '⚙️',
            'badge': 'KEY ITEM UNLOCKED · ROUTE 22',
            'title': 'Colress Machine — Waking Sleeping Crustle',
            'giver': 'Colress (Route 22, right after defeating Marlon)',
            'points': [
                ('Open the Frigate Cove:', 'Bring the Colress Machine down into **Seaside Cave B1F** and use it on the sleeping **Crustle** blocking the tunnel—it clears the path straight to the moored **Plasma Frigate**!'),
            ],
        },
    ],
    'ch-10': [
        {
            'zid': 389, 'order': 5,
            'icon': 'Super Rod', 'fallback': '🎣',
            'badge': 'POSTGAME KEY ITEMS · NUVEMA TOWN',
            'title': 'Super Rod & Old Sea Map',
            'giver': 'Cedric Juniper (Juniper’s Lab) & N (Hero’s Homecoming, Nuvema Town)',
            'points': [
                ('Super Rod:', 'Register to **Y** to fish rare aquatic Pokémon across every Unova and Johto shoreline (see the **HM & Rod Backtracking Sweep**!).'),
                ('Old Sea Map:', 'Show N’s **Old Sea Map** to the sailor at **Castelia City’s Liberty Pier** to sail to **Faraway Island** and confront **Mew (Lv 100)**!'),
            ],
        },
        {
            'zid': 90427, 'order': 5,
            'icon': "Oak's Letter", 'fallback': '✉️',
            'badge': 'POSTGAME KEY ITEM · ASPERTIA LOOKOUT',
            'title': 'Oak’s Letter — Sailing to Flower Paradise (Shaymin)',
            'giver': 'Professor Oak (Aspertia City Lookout — spawns after Champion)',
            'points': [
                ('Mythical Island Pass:', 'Speak with **Professor Oak** atop Aspertia City Lookout after entering the Hall of Fame to receive **Oak’s Letter**, then show it to the **Castelia Liberty Pier** sailor to sail to **Flower Paradise** for **Shaymin (Lv 66)**!'),
            ],
        },
    ],
}




