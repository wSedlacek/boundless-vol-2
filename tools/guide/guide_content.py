"""Comprehensive Official Story Walkthroughs (Chapters 1-13) and
Full-Page Upcoming Gift Pokémon Spotlight Specifications for
Boundless Black 2 Redux Strategy Guide.

All Pokémon stats, abilities, types, level-up moves, evolutions, Megas, and
TM compatibility are pulled LIVE from build/nds/bb2_enhanced_redux.nds by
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
                '1.1', 'Aspertia City', 'Choose your starter at Aspertia Lookout',
                (
                    'Two years after Team Plasma fractured Unova, your own morning starts on the quiet stone steps of Aspertia '
                    'City. Meet Hugh outside your front door—sharp-tongued, impatient, and already half a step ahead of '
                    'you—then climb north of the Pokémon Center to **Aspertia Lookout** (Map Pin ★1). Bianca waits at the '
                    'railing with Professor Juniper’s gift: Snivy, Tepig, or Oshawott. Hugh tests your new partner right away, '
                    'and Bianca walks you through the Pokémon Center before you set out east.'
                ),
                'STORY + GIFT'
            ),
            (
                '1.2', 'Route 19 & Floccesy Town', 'Catch your first wild Pokémon',
                (
                    'Pick up a few Poké Balls (₽100 each) before Bianca’s lesson on Route 19. Repels cost ₽10 if you’d rather '
                    'skip the tall grass on the way back. Purrloin learns Snarl at Lv 11 to weaken special attackers and Bite at Lv 12. '
                    'Follow the road east to Floccesy Town.'
                ),
                'STORY'
            ),
            (
                '1.3', 'Route 20 & Floccesy Ranch', 'Find Hugh and search the ranch',
                (
                    'Follow the leaf-strewn paths of Route 20 into **Floccesy Ranch**, where Alder’s quiet valley opens into '
                    'pastures and wooden fences. Hugh challenges you near the entrance to see how quickly your team is coming '
                    'together, then rushes off when the ranch owners realize one of their Herdier has vanished. Search the '
                    'trail past the pond and the Youngsters to the northeast clearing (Map Pins E2–E4). Cornered in the trees '
                    'stands a stranger in a black uniform—your first brush with Neo Team Plasma, and the spark that sends '
                    'Hugh’s temper flaring. Before heading back to town, look for Riolu, Machop, or Rookidee in the ranch '
                    'grass to round out your squad for Cheren.'
                ),
                'VILLAIN EVENT'
            ),
            (
                '1.4', 'Floccesy Town — Alder’s House', 'Stop at Alder’s house',
                (
                    'Back in Floccesy Town, take the north road to **Alder’s House** and battle his two pupils. '
                    'Once you’ve beaten both pupils, you can enter **Pledge Grove**. Catch Riolu or Shroomish there before '
                    'returning to Aspertia via Route 19.'
                ),
                'STORY SPARRING'
            ),
            (
                '1.5', 'Aspertia Trainers’ School', 'Challenge Cheren at the Trainers’ School',
                (
                    'The Kalos trio in **Aspertia City’s Trainers’ School** is optional. Bring a team ready for three fights '
                    'at about Lv 10 on Normal or 11 on Challenge. Take the Fresh Water from the Gym '
                    'Guide at the door. Beat both courtyard Trainers, then face Cheren at Lv 13 on Normal or 14 on Challenge. Once you’ve won the '
                    'Basic Badge, meet Bianca outside for **TM27 Return**.'
                ),
                'GYM #1'
            ),
        ],
        'secrets': [
            ('Opening supplies', 'Collect three Poké Balls on Route 19. The Aspertia specialty counter sells berries. Keep a Pecha Berry for Roxie and a Cheri Berry for paralysis. Janitor Orville at the Ranch awards a Potion for field healing.'),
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
                'Both yards share one Nuzlocke encounter. In ordinary grass, choose the outer yard for Magnemite (25% vs 20%) or the inner yard for regular Growlithe (20% vs 10%). Either yard can give you Koffing or Timburr. If you caught Wooper in Route 20’s shimmering grass, Mud Bomb at Lv 18 hits Glimmet without triggering Toxic Debris. Daya’s Noibat can use U-turn to bring in Abra. Win a Cheri Berry here. Magnemite ignores Toxic Spikes, but Corrosion lets Salandit poison it with Toxic. A grounded Koffing with Neutralizing Gas absorbs Toxic Spikes on entry. Look for Glimmet in the inner yard.',
                'DUNGEON + ITEM'
            ),
            (
                '2.3', 'Virbank Gym (Lobby & Underground Stage)', 'Take the stage with Roxie',
                (
                    'Follow the neon stairs down to the club. Pick up Fresh Water from the Gym Guide, then beat Roughneck Nicky '
                    'and Guitarist Billy Jo onstage. Now you can challenge Roxie.'
                ),
                'GYM #2 + CAMEO'
            ),
        ],
        'secrets': [
            ('Daily Great Ball Swap', (
                'Take the east stairs down in the outer yard of Virbank Complex. Once a day, the Roughneck will give you a '
                'Great Ball for a Poké Ball. Look behind him for a Silk Scarf.'
            )),
        ],
    },
    'ch-3': {
        'stages': [
            (
                '3.1', 'Castelia City Harbor & Streets', 'Find Burgh in Castelia City',
                (
                    'Start at Central Plaza. From west to east, the four avenues are Gym Street, Narrow Street, Mode Street and '
                    'Castelia Street. Head toward the Gym to meet Iris. Burgh’s gone after Team Plasma in the sewers. Before you '
                    'follow him, check the building opposite the Gym for the Medal Office (2F) and Amanita’s Lab (3F). North '
                    'Boulevard has the Name Rater and Eviolite. The map also marks the Massage Girl and the clowns for the '
                    'Harlequin Hunt.'
                ),
                'CITY + STORY'
            ),
            (
                '3.2', 'Castelia Sewers & Castelia Park', 'Explore the sewers with Hugh',
                (
                    'Take the stairs down from the eastern pier. Hugh heals your party after every Double Battle, so this is a '
                    'good spot to train. In **autumn and winter**, the canals drain. Walk the lower floor for a Lum Berry, Pearl, '
                    'Black Sludge, TM41 Torment and hidden items. In **spring and summer**, you can Surf and fish here. Preview '
                    'the layout with Map Variant or use SELECT → Change Season in the game. Pick up the Fire Stone and Safety '
                    'Goggles. The goggles block Vivillon’s Sleep Powder on Challenge.'
                ),
                'DUNGEON + STORY'
            ),
            (
                '3.3', 'Relic Passage & Castelia Gym', 'Ride the cocoons to Burgh',
                (
                    'If you want a Drilbur, Woobat or Roggenrola with Sturdy, take the north arch in the sewers to the southern '
                    'chamber of Relic Passage. Otherwise, head back to Castelia Gym. Ride the silk cocoons up to Burgh’s studio '
                    'and save a Fire attack for Mega Scizor. A Flying type can switch in without losing Speed to Sticky Web.'
                ),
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
                '4.1', 'Route 4 & Colress’s First Test', 'Cross Route 4',
                (
                    'Leave Castelia through the north gate. At the fork on Route 4, turn west for Desert Resort or stay on the '
                    'main road for Join Avenue and Nimbasa City.'
                ),
                'STORY + BOSS'
            ),
            (
                '4.2', 'Desert Resort & Relic Castle', 'Find a Ground type and a fossil',
                (
                    'The sandstorm never lets up at Desert Resort. Visit the Doctor in the northern rest house whenever you need '
                    'healing. For Elesa, look for Sandile with Intimidate, Gligar or Trapinch, which evolves into Vibrava at Lv '
                    '30. You can also find Maractus, TM39 Rock Tomb and Soft Sand here. In Relic Castle, **walk** around the '
                    'edges of the quicksand on 1F and B1F. Running can drop you through the floor. Choose a Cover or Plume Fossil '
                    'from the Backpacker and keep it for Nacrene Museum. In a Nuzlocke, compare the deeper rooms before using your one Relic Castle encounter.'
                ),
                'DUNGEON'
            ),
            (
                '4.3', 'Join Avenue, Nimbasa City & Elesa’s Runway', 'Find Elesa’s new Gym',
                (
                    'Follow Join Avenue into Nimbasa City. The Tier 2 PokéMart sells Ability Capsules for ₽10,000, all four '
                    'colors of Shards for ₽200 each and TM78 Bulldoze. Looking for Elesa? Leave the old roller coaster and head '
                    'next door to the runway. A Ground type can stop Volt Switch, but check for coverage first. '
                    'Klink evolves at Lv 30. Route 4’s Litleo learns Fire Fang at Lv 23 and Flame Burst at Lv 24.'
                ),
                'GYM #4 + MEGA'
            ),
        ],
        'secrets': [
            ('Early Lostlorn Forest', (
                'The Infielder at Nimbasa’s east gate gives you a Macho Brace. Follow Route 16 into Lostlorn Forest for a '
                'Hidden Grotto and more Trainers. Talk to the Backpacker in the northwest for TM95 Snarl. Watch what happens '
                'when you do.'
            )),
            ('Desert Heals & Anville', (
                'Rest at the Route 4 Rest House or beat Nurse Mariah in southeast Desert Resort for free healing on return '
                'visits. In Nimbasa, collect TM49 Echoed Voice at the Musical Theater. Take the Brown Line from Gear Station '
                'to Anville Town for a Rare Candy from the Lost & Found Depot Agent. Check back after a Battle Subway streak.'
            )),
            ('Nimbasa Sports Domes', 'Need money or experience? The Trainers in Big Stadium and Small Court will battle you again each day.'),
            ('Ability Capsule Unlock', (
                'Tier 2 PokéMarts sell Ability Capsules for ₽10,000. Use one to give Sandile Intimidate or switch Magnemite '
                'between Analytic and Sturdy.'
            )),
            ('Lopunnite & Garbodorite G', (
                'Find the Theater boy’s lost Buneary in Lostlorn Forest for Lopunnite. For Garbodorite G, check the trash can '
                'in the Amusement Park.'
            )),
        ],
    },
    'ch-5': {
        'stages': [
            (
                '5.1', 'Route 5 & Charles the Heartbreaker', 'Check the dark grass on Route 5',
                (
                    'Leave Nimbasa through the west gate. Before crossing the bridge, look for Bulbasaur, Scyther and Ferroseed '
                    'with Iron Barbs in the dark grass on Route 5.'
                ),
                'STORY + GROTTO'
            ),
            (
                '5.2', 'Driftveil Drawbridge & Driftveil City', 'Cross Driftveil Drawbridge',
                (
                    'Step into the moving shadows on the bridge for a chance to pick up Wings that raise EVs. In town, Driftveil '
                    'Market sells inexpensive MooMoo Milk, Herbs, Incenses and battle items. The Pokémon World Tournament is '
                    'south of town.'
                ),
                'STORY + BOSS'
            ),
            (
                '5.3', 'Driftveil Gym', 'Reach Clay’s platform',
                (
                    'Ride the conveyor belts and minecarts down through Driftveil Gym. There are seven Lv 31 Workers along the '
                    'way. Change the weather or use priority against Sand Rush. After Mega Evolution, Excadrill trades '
                    'Sand Rush for Piercing Drill.'
                ),
                'GYM #5'
            ),
        ],
        'secrets': [
            ('Driftveil · Plasma Frigate', (
                'After Clay and the PWT, prepare around Lv 35. The new ceiling is Lv 41 on Normal or 44 on Challenge. '
                'Clear the solo Grunts before the partner fights. Check your ally before using Earthquake, Surf or Discharge. '
                'Alongside Hugh, focus Pangoro with a Fairy or Flying attack. Drill Run targets Seviper without hitting your partner.'
            )),
            ('Relic Passage via Driftveil', (
                'Enter Relic Passage south of the PWT. The tunnel goes all the way back to Castelia Sewers. Bring Strength to '
                'reach the hidden room in Relic Castle where Volcarona waits at Lv 35.'
            )),
            ('Move Tutor in Driftveil', (
                'The tutor beside Chateau Hotel teaches Ice Punch and Dual Chop for Red Shards (₽200 each). Once you’ve seen '
                '70 Pokémon, visit Grand Hotel 1F for a Shell Bell. Luxury Suites has a daily Heart Scale on 1F and an '
                'Everstone on 23F. Check Continental Hotel 25F for Big Root. On Route 5, the Hungry Maid in the trailer pays '
                'extra for Casteliacones and other rare foods.'
            )),
            ('PWT Tutors & HP Checker', (
                'Outside the PWT, you can check Hidden Power’s type, relearn a move or delete one. Two tutors here teach the '
                'three Pledge moves and the starter moves Frenzy Plant, Blast Burn and Hydro Cannon.'
            )),
            ('✨ Shiny Hisuian Zorua', (
                'Show N’s Zorua or Zoroark to Anthea in Rood’s house. Then have Zorua follow you and speak to the disguised '
                'Ace Trainer in Driftveil.'
            )),
            ('Competitive Vendors', (
                'Have Espurr or Meowstic follow you to the Market Breeder for Meowsticite. The Kalos Veteran sells '
                'Chesnaughtite, Delphoxite and Greninjite. At the PWT, the Veteran sells 36 battle items for ₽4,000 each, '
                'including Assault Vest, Heavy-Duty Boots, Weakness Policy and Booster Energy. Ask the Reminder Girl for '
                'Mints, Bottle Caps and the Ability Patch.'
            )),
        ],
    },
    'ch-6': {
        'stages': [
            (
                '6.1', 'Route 6 & Season Research Lab', 'Search both banks of Route 6',
                (
                    'Take Route 6 north from Driftveil. The Season Research Lab is about halfway along the road. Look for two '
                    'Hidden Grottos by the river to the north. You’ll need Surf to search the eastern bank and reach Mistralton '
                    'Cave.'
                ),
                'STORY + GIFT'
            ),
            (
                '6.2', 'Chargestone Cave (1F, B1F, B2F)', 'Evolve Pokémon in Chargestone Cave',
                (
                    'Bring Magneton, Nosepass or Charjabug along. Each evolves when it gains a level anywhere in the cave. Push '
                    'the floating stones aside to get through all three floors. The Doctor on B1F heals your team for free. Check '
                    'the maps for the Thunder Stone, Metal Coat and TMs before you leave for Mistralton.'
                ),
                'DUNGEON'
            ),
            (
                '6.3', 'Mistralton City, Route 7 & Celestial Tower', 'Ring the bell before challenging Skyla',
                (
                    'Skyla’s at Celestial Tower. Head north along Route 7 and watch out for the two fake Poké Balls hiding '
                    'Foongus and Amoonguss. Get the Lucky Egg from Juniper on 2F, then climb to the top of the five-story tower '
                    'and ring the bell with Skyla. Back in Mistralton, you can buy Heavy-Duty Boots at the Tier 3 PokéMart. In '
                    'the Gym, get behind a steel wall before the wind countdown reaches zero. Klang learns Discharge at Lv 41. '
                    'Challenge also allows Klinklang at Lv 44. Check Route 7’s seasonal tables before using your encounter. '
                    'Electabuzz is twice as common in spring grass as in summer.'
                ),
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
                '7.1', 'Lentimas Town, Strange House & Reversal Mountain', 'Fly to Lentimas and cross Reversal Mountain',
                (
                    'Take Skyla’s cargo plane from Mistralton Airport to Lentimas Town. If you stop at the Strange House for the '
                    'Lunar Wing, watch the furniture when you return to the main hall. It moves. Follow the girl’s clues through '
                    'the basement. In Reversal Mountain, Bianca joins you for Double Battles and heals your team after each '
                    'fight. Look for Charmander on the way to Undella Town.'
                ),
                'DUNGEON + STORY'
            ),
            (
                '7.2', 'Undella Town, Route 13, Route 12 & Village Bridge', 'Follow the coast to Opelucid',
                (
                    'Swim north from Undella Town into Undella Bay for the Lv 40 Jellicent. Make a note of the Marine Tube '
                    'entrance for later. Take Route 13 north to Lacunosa Town, then head west onto Route 12. Cross Village Bridge and follow Route '
                    '11 to Opelucid City.'
                ),
                'STORY + STATIC'
            ),
            (
                '7.3', 'Opelucid Gym', 'Drayden’s Dragon Statues & Mega Drampa (Cap Lv 47)',
                'Inside Opelucid Gym, climb the giant mechanical dragon statues—defeating each of the 5 Dragon Veterans (including a Triple and a Rotation Battle) rotates the dragon’s head to bridge the gap to the next platform. Keep a Fairy switch for Dragon attacks. Stop Dragon Dance before Haxorus gets ahead.',
                'GYM #7'
            ),
        ],
        'secrets': [
            ('Route 9 & Shopping Mall 9', (
                'Check the Hidden Grotto outside Shopping Mall Nine, west of Opelucid. Inside, visit the ground-floor '
                'Waitress in the evening for discounts. Bring the Lady on the same floor a Hyper Potion that day and she’ll '
                'give you an Energy Root.'
            )),
            ('Strange House Maze', (
                'Take the left stairs down to B1F for the Spell Tag. Go up the east stairs, cross the upper floor and loop '
                'back to the lower west room. Take the east stairs again for a Rare Candy. The middle staircase now leads to '
                'the Lunar Wing. Bring it to Marvelous Bridge after the League for Cresselia.'
            )),
            ('Shard Tutor & Free Items', (
                'The Blue Shard tutor in Lentimas teaches Icy Wind and Dragon Pulse for Drayden’s Gym. Check Route 13’s west '
                'beach daily for Flutes and evolution items from the Treasure Hunter. Visit the northeast house in Lacunosa '
                'at night for Lum and Leppa Berries. At Village Bridge, heal at the east Rest Stop and talk to the singer '
                'under the west bridge for a Lum Berry.'
            )),
            ('Cobalion and Virizion', (
                'You can catch Cobalion on Route 13 and Virizion on Route 11 right now. Both are Lv 50. If you knock one out, '
                'it returns at Lv 65 after you enter the Hall of Fame.'
            )),
        ],
    },
    'ch-8': {
        'stages': [
            (
                '8.1', 'Undella Bay, Marine Tube & Humilau City', 'Ride the lily pads to Marlon',
                (
                    'Take the Marine Tube from Undella Town to Humilau City. Before the Gym, check the Tier 4 PokéMart for '
                    'coverage moves and weather TMs. Sunny Day, Sandstorm and Hail cost ₽10,000 each. Inside the Gym, step onto '
                    'the lily pads to cross the pools and reach Marlon. Overwrite Pelipper’s rain to strip Swift Swim from '
                    'Barraskewda (and Challenge-mode Kingdra), and stay ready for Mega Starmie and his Lv 52 Water Absorb Jellicent.'
                ),
                'GYM #8 + CAMEO'
            ),
            (
                '8.2', 'Route 22, Terrakion & Seaside Cave', 'Find the Plasma Frigate',
                (
                    'Take Route 22 west from Humilau. You can catch Piplup in the grass here. Bring a Pokémon with Strength to '
                    'move the boulders on 1F and B1F of Seaside Cave. The far exit leads to the cove where the Plasma Frigate is '
                    'docked.'
                ),
                'DUNGEON + STORY'
            ),
        ],
        'secrets': [
            ('Humilau Tutor & Mienfoo', (
                'For Giga Drain or Synthesis before Marlon, take Yellow Shards to the southeast house just north of the '
                'Marine Tube. In the northwest house, walk the Socialite’s Mienfoo once a day for a Pearl.'
            )),
            ('Frigate Bed & Deck Switches', (
                'Rest in the northeast cabin whenever you need to heal. To reach the Command Center, flip all four deck '
                'switches. If you find a password barrier instead, get the Plasma Card from the northern Grunt and ask the '
                'others for clues.'
            )),
        ],
    },
    'ch-9': {
        'stages': [
            (
                '9.1', 'Giant Chasm & Plasma Frigate Finale', 'Get past the frigate’s laser barrier',
                (
                    'Enter Giant Chasm from Route 22 and cross the entrance cave. The frigate’s in the crater forest, where '
                    'Treecko appears in the grass. On board, read the terminals or battle the cabin Grunts for the numeric '
                    'password. Use it to shut off the lasers, then go through the engine room to the bridge. When you leave the '
                    'ship, head north to the Inner Cave.'
                ),
                'VILLAIN CLIMAX'
            ),
            (
                '9.2', 'Giant Chasm Inner Cave', 'Defeat Kyurem and Ghetsis',
                (
                    'Deep inside the crater’s ice cavern, Ghetsis drops his last pretense and orders Kyurem to freeze you solid. '
                    'Before the blast can land, N drops from above on Reshiram or Zekrom to shield you—only for Ghetsis to raise '
                    'the stolen DNA Splicers and tear N’s dragon straight into Kyurem’s hollow shell. Truth and Ideals collide '
                    'in that forced Absofusion, leaving you facing a Lv 70 Black or White Kyurem while Ghetsis watches for you '
                    'to break. Save your Poké Balls here: fused Kyurem cannot be caught in this battle. Bring it down, then '
                    'defeat Ghetsis’s Lv 57 squad to break Neo Team Plasma for good and open Route 23 toward Victory Road.'
                ),
                'FINAL VILLAIN'
            ),
            (
                '9.3', 'Route 23 & Unova Victory Road', 'Final Gauntlet, Hugh’s Climax & Tier 5 League Mart',
                'Pass the Badge Check Gates and march up Route 23 (high-tier veterans, a Hidden Grotto, and strong TM pickups) into Unova Victory Road. Each sector (Outer Cliffs, Ruin Grove, Main Cavern, Summit Trail) has its own wild pool. Wild encounters reach Lv 62 before Iris and Lv 65 with the postgame Super Rod. A Doctor near the grove heals for free. At the Pokémon League courtyard, the **Tier 5 League Mart** stocks unlimited Evolution Stones, Linking Cords, and competitive items, and the **League Plaza Statue** gives Redux briefings on every Elite Four member and Champion Iris.',
                'FINAL DUNGEON'
            ),
            (
                '9.4', 'Unova Pokémon League', 'Challenge the Elite Four and Iris',
                (
                    'Pick whichever of the four rooms suits your team first. Once you’ve beaten all four Lv 60 opponents, ride '
                    'the central platform up to Champion Iris (Lv 62). Entering the Hall of Fame opens eastern Unova, Ultra '
                    'Space, the Distortion World and the ferry to Johto.'
                ),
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
                '10.1', 'Eastern Unova Tour & Nuvema Town', 'Follow the trail to Ultra Space',
                (
                    'Start in Striaton City and visit the Dreamyard, where **Latias and Latios** await. Follow the Alola story to '
                    'Professor Juniper’s Lab in Nuvema Town, then to P2 Laboratory. Look for **Genesect** there. The Ultra '
                    'Wormhole in Giant Chasm takes you to the worlds where you can catch all 10 Ultra Beasts and Necrozma.'
                ),
                'ULTRA SPACE + GIFTS'
            ),
            (
                '10.2', 'Anville Town, Distortion World & Castelia Pier Expeditions', 'Choose your next legendary hunt',
                (
                    'For Team Galactic and the Distortion World, take the Battle Subway’s Brown Line to **Anville Town**. For '
                    'Victini, sail from **Liberty Pier** in Castelia to **Liberty Garden**. Bring Oak’s Letter for **Flower '
                    'Paradise** (Shaymin) or the Old Sea Map for **Faraway Island** (Mew). Back on the mainland, these encounters '
                    'match the **Lv 66** cap. Look for **Mewtwo** in Wellspring Cave, **Kyogre** in Abyssal Ruins and **Groudon** '
                    'in Clay Tunnel. The Underground Ruins hold **Regirock, Regice and Registeel**. **Regigigas** is in Twist '
                    'Mountain. Reversal Mountain has **Dialga and Heatran**, and Seaside Cave has **Palkia**. Visit Dragonspiral '
                    'Tower for **Reshiram and Zekrom**, Giant Chasm for **Kyurem**, Route 10 for **Eternatus** and Unova Victory '
                    'Road for **Ogerpon and Diancie**. Take the Lunar Wing to Marvelous Bridge for **Cresselia**.'
                ),
                'LEGENDARY HUNT'
            ),
            (
                '10.3', 'Unova Champion Return Gifts, Black Tower & League Round 2 Rematches', 'Revisit Unova before sailing to Johto',
                (
                    'Your Hall of Fame entry unlocks the gifts and rematches listed below. Pick up the **Happiny Egg** at Nacrene '
                    'Gate and **Magikarp** on Marvelous Bridge. In the **Unova League** rematch, the Elite Four use Lv 64–65 '
                    'teams and Iris’s ace reaches Lv 66. Your cap starts at **Lv 66** and rises to **Lv 80** as you earn Johto '
                    'Badges. Come back as it rises for Crasher Wake (Lv 72), Black Tower Areas 4–10 (Lv 67–80) and Benga (Lv 80).'
                ),
                'POSTGAME + GIFTS'
            ),
        ],
        'secrets': [
            ('Shiny Haxorus', (
                'Once you’ve seen every Pokémon in the Unova Pokédex, fly from Mistralton to the Nature Preserve. The Lv 60 '
                'Haxorus there is always Shiny.'
            )),
            ('Regigigas, Fossils & Dive', (
                'On Twist Mountain B1F, push the west boulder right, the middle one south and the east one left to reach '
                'Regigigas. The nearby Worker gives you a Fossil each day. Nacrene Museum revives Fossils and offers a Cover '
                'or Plume Fossil and a Green Shard tutor. For HM06 Dive, meet Hugh at Undella’s gate. You have 500 steps in '
                'Abyssal Ruins. The Billionaire in Undella can pay over ₽500,000 for your finds.'
            )),
            ('Icirrus Ores & Magma Stone', (
                'The Gentleman in Icirrus Pokémon Center pays double for Nuggets, Comet Shards and Pearl Strings. Show the '
                'Fan Club Chairman a well-trained Pokémon for an Exp. Share, Cleanse Tag or King’s Rock. To wake Heatran (Lv '
                '66) in Reversal Mountain, bring the Magma Stone from Route 18.'
            )),
            ('✨ Musharna & White Key', (
                'Visit the Dreamyard on a Friday after driving out Team Skull for a Shiny Lv 66 Musharna. Once you’ve cleared '
                'all 10 Black Tower areas, ask the lobby researcher for the White Key. Activate it under Unova Link → Keys to '
                'change Black City and Black Tower into White Forest and White Treehollow.'
            )),
            ('Lillie’s Necrozma Fusers', (
                'Catch Necrozma in a Grade 4 Ultra Wormhole. Have it follow you into Juniper’s Lab in Nuvema Town and talk to '
                'Lillie for the N-Solarizer and N-Lunarizer.'
            )),
        ],
    },
    'ch-11': {
        'stages': [
            (
                '11.1', 'Olivine City Landing & Cianwood Island', 'Fetch medicine for Amphy',
                (
                    'Climb Olivine’s **Glitter Lighthouse** and talk to Jasmine. Her Ampharos, Amphy, needs medicine from '
                    '**Cianwood City**. Surf southwest across Routes 40 and 41. You’ll come back to the Whirl Islands for Lugia '
                    'later. In Cianwood, push the Gym boulders aside to reach Chuck, then pick up the SecretPotion at the '
                    'pharmacy. You can also find **Raging Bolt** (Lv 72) in town.'
                ),
                'GYM #9 + STORY'
            ),
            (
                '11.2', 'Olivine City Gym', 'Bring Jasmine the SecretPotion',
                (
                    'Return to the top of Glitter Lighthouse with the SecretPotion. Once Amphy feels better, Jasmine heads back '
                    'to Olivine Gym. Meet her there for your next badge.'
                ),
                'GYM #10'
            ),
            (
                '11.3', 'Routes 38–39, Ecruteak City & Burned Tower', 'Meet Bill before you face Morty',
                (
                    'Head north through Routes 39 and 38 to **Ecruteak City**. Watch for **Gouging Fire** (Lv 70) on Route 39. '
                    'Talk to **Bill** in the Pokémon Center so you can collect Eevee in Goldenrod later. Stop at the **Burned '
                    'Tower** for **Volcanion** (Lv 70), then cross the shadow floor in Ecruteak Gym to reach Morty.'
                ),
                'GYM #11 + STORY'
            ),
            (
                '11.4', 'Johto’s Peaceful Starter Countryside & Ruins of Alph', 'Explore southern Johto and the Sinjoh Ruins',
                (
                    'Wild Pokémon on Routes 29–31 are only Lv 8–15, and Youngster Joey still has his Lv 12 Rattata. Keep a strong '
                    'team with you anyway. Johto’s veteran Trainers range from Lv 64 to 88. Follow Route 31 toward Violet City. '
                    'For **Arceus** (Lv 100), take the warp from the **Ruins of '
                    'Alph** to the **Sinjoh Ruins** and follow Cynthia to the Mystri Stage.'
                ),
                'STORY + ARCEUS'
            ),
        ],
        'secrets': [
            ('✨ Shiny Johto Starter', (
                'Check the device beside Professor Elm in his New Bark Town lab. You get one choice of Shiny starter, so '
                'decide between Chikorita, Cyndaquil and Totodile before you use it.'
            )),
        ],
    },
    'ch-12': {
        'stages': [
            (
                '12.1', 'Non-Linear West Branch — Violet, Azalea & Goldenrod', 'Take the Violet, Azalea and Goldenrod route',
                (
                    'After Morty, you can take either branch first. In **Violet City**, collect the Mareep Egg and climb Sprout Tower before challenging '
                    '**Falkner** for the Zephyr Badge. Route 32 leads south through Union Cave to **Azalea Town**. Visit Slowpoke '
                    'Well for **Pecharunt** (Lv 74) and defeat Mable to reopen the Gym. Beat **Bugsy** for the Hive Badge. Cross Ilex Forest and take Route 34 to **Goldenrod City** for '
                    '**Whitney** and the Plain Badge. Look for **Iron Crown** in Goldenrod and **Fezandipiti** in National Park '
                    '(both Lv 74). **Sudowoodo** is on Route 36 at Lv 70.'
                ),
                'WEST GYMS #12–14'
            ),
            (
                '12.2', 'Non-Linear East Branch — Lake of Rage, Mahogany & Blackthorn', 'Take the Mahogany and Blackthorn route',
                (
                    'Leave Ecruteak to the east. Route 42 has **Zygarde 10%** (Lv 74). Cross the outer cave of **Mt. Mortar** to '
                    '**Mahogany Town** and save the waterfalls for Chapter 13. Route 43 leads north to the **Lake of Rage**, home '
                    'to **Yveltal** (Lv 74) and **Walking Wake** (Lv 72). Slide across Mahogany Gym to face Pryce. Then take '
                    '**Ice Path** to **Blackthorn City** and cross the lava platforms in Clair’s Gym. Look for **Galarian '
                    'Articuno** on Ice Path and **Iron Boulder** in Blackthorn, both at Lv 72.'
                ),
                'EAST GYMS #15–16'
            ),
            (
                '12.3', 'Route 47 & Embedded Tower Sidequest', 'Search the cliffs west of Cianwood',
                (
                    'Follow the cliffs west from Cianwood onto **Routes 47 and 48**. Head down to the **Embedded Tower** for '
                    '**Rayquaza** or stay on the sea cliffs to find **Deoxys**. Both are Lv 76.'
                ),
                'SIDEQUEST'
            ),
        ],
        'secrets': [
            ('Where to find the beasts', 'You can walk right up to Raikou in Violet City and Entei on Route 32 (both Lv 72). Suicune waits on Route 45 at Lv 70.'),
            ('Union Cave Friday Lapras', 'On Fridays, look for Lapras (Lv 70) in the pool deep in Union Cave’s basement.'),
            ('Ilex Forest', 'Look for Munkidori (Lv 74) in the forest. Return for Xerneas when Calem calls during the Radio Tower takeover.'),
            ('Dark Cave South', 'Search the lower chambers of Dark Cave for Okidogi (Lv 74). Check the side paths for items as you go.'),
        ],
    },
    'ch-13': {
        'stages': [
            (
                '13.1', 'Goldenrod Radio Tower — Team Flare Climax', 'Take back Goldenrod Radio Tower',
                (
                    'Once you have seven Johto Badges, return to **Goldenrod Radio Tower**. Your cap is **Lv 80**. Look for '
                    'Scientist Bryony and HM07 Waterfall before you face Lysandre and Yveltal.'
                ),
                'TEAM FLARE FINALE'
            ),
            (
                '13.2', 'Ecruteak Dance Theater & Bell Tower Summit', 'Wake Ho-Oh at Bell Tower',
                (
                    'After you free the Radio Tower, return to **Ecruteak City’s Dance Theater** and beat all five Kimono Girls. '
                    '**Ho-Oh** (Lv 87) wakes at the top of **Bell Tower**. Look for AZ in Ecruteak Courtyard afterward.'
                ),
                'BELL TOWER CLIMAX'
            ),
            (
                '13.3', 'Mt. Mortar Waterfall Depths & Dragon’s Den', 'Where to use Waterfall',
                (
                    'With **HM07 Waterfall**, climb deeper into Mt. Mortar to find Karate King Kiyo and **Galarian Moltres**. '
                    'Behind Blackthorn Gym, **Dragon’s Den** leads to the Dragon Shrine and **Zygarde 50%**. For **Lugia**, sail '
                    'back to the **Whirl Islands**. All three encounters are Lv 87.'
                ),
                'WATERFALL SECRETS'
            ),
            (
                '13.4', 'Route 27, Tohjo Falls, Route 26 & Johto Victory Road', 'Miraidon, Iron Leaves, Koraidon & Galarian Zapdos',
                'Surf east from New Bark Town onto **Route 27** (Static **Iron Leaves Lv 72**), climb the waterfall inside **Tohjo Falls** (Static **Miraidon Lv 87**), and hike north up Route 26 into **Johto Victory Road**. '
                'Wild levels rise from 59–62 on Johto Victory Road 1F to 60–64 on 2F and 62–65 on 3F. A 1F Tyranitar can help against Silver’s Crobat and Will’s Xatu. Look for Static **Koraidon (Lv 87)** on 2F and **Galarian Zapdos (Lv 87)** on 3F—before stepping onto the snow-dusted steps of Indigo Plateau!',
                'FINAL GAUNTLET'
            ),
            (
                '13.5', 'Indigo Plateau & Mt. Silver Summit', 'Beat Lance and find Red',
                (
                    'With all eight Johto Badges, your cap rises to **Lv 87**. At **Indigo Plateau**, fight Will and Koga (Lv '
                    '87–88), then Bruno and Karen (Lv 88–89). **Champion Lance** is next at **Lv 90**. Win to open Route 28 and '
                    '**Mt. Silver**. Look for **Chien-Pao** on the slopes and **Terapagos** in Chamber A, both at Lv 95. Follow '
                    'Chamber B to the summit for the last battle against **Red** (Lv 95).'
                ),
                'GRAND FINALE'
            ),
        ],
        'secrets': [
            ('✨ Shiny Tyranitar', (
                'Set your held items, TMs and Mega Stones at the Pokémon Center at the foot of Mt. Silver. The Lv 95 '
                'Tyranitar on 1F is always Shiny.'
            )),
            ('Finishing your collection', (
                'If you’re still missing a catch, start with Appendix E for legendary encounters. Check G for Mega Stones and '
                'form items, H for secrets and Ultra Space, and the Volume 2 Pokédex for alternate forms.'
            )),
        ],
    },
}

# ---------------------------------------------------------------------------
# Full-Page "Upcoming Gift Pokémon" Spotlight Spreads (Embedded inside Chapters!)
# Stats, types, abilities, evolutions, Mega forms, level-up moves, and TMs are
# dynamically compiled from build/nds/bb2_enhanced_redux.nds at guide build time!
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
            'summary': 'Serperior gains Dragon as a second type in Redux. With Contrary, its two strongest attacks also set up the next hit.',
            'nature': 'Timid (+Spe / -Atk) or Modest (+SpA / -Atk)',
            'ability_tip': (
                'Leaf Storm and Draco Meteor usually lower Special Attack. Contrary raises it by two stages instead. Overgrow '
                'will do fine until you can change abilities.'
            ),
            'matchups': (
                'Bring Magnemite or Growlithe along for Roxie and Burgh. Serperior comes into its own against Clay and '
                'Marlon, and can help against Chuck, Clair and Lance later.'
            ),
            'key_tms': ['TM53 Energy Ball', 'TM20 Safeguard', 'TM16 Light Screen', 'TM33 Reflect', 'TM59 Dragon Pulse', 'TM105 Dazzling Gleam'],
        },
        {
            'after_stage': '1.1', 'order': 10,
            'species_id': 498, 'form': 0, 'evo_sid': 500, 'evo_fm': 0,
            'level': 5, 'badge': 'STARTER CHOICE #2 · ASPERTIA LOOKOUT',
            'giver': 'Bianca · Aspertia Lookout',
            'when': 'Start of Chapter 1',
            'headline': 'Tepig → Emboar',
            'summary': 'Emboar and Mega Emboar are Fire/Ground in Redux. Earthquake and Headlong Rush get the same type bonus as Flare Blitz.',
            'nature': 'Adamant (+Atk / -SpA) or Jolly (+Spe / -SpA)',
            'ability_tip': 'Reckless boosts Flare Blitz, Wild Charge and Head Smash. Keep an eye on your HP if you’re using several recoil moves in a row.',
            'matchups': (
                'Save a Fire attack for Burgh’s Mega Scizor. Emboar also helps against Elesa, Colress and Grimsley. Bring a '
                'Grass or Water type to cover Clay and Marlon.'
            ),
            'key_tms': ['TM26 Earthquake', 'TM78 Bulldoze', 'TM31 Brick Break', 'TM80 Rock Slide', 'TM93 Wild Charge', 'TM08 Bulk Up'],
        },
        {
            'after_stage': '1.1', 'order': 10,
            'species_id': 501, 'form': 0, 'evo_sid': 503, 'evo_fm': 0,
            'level': 5, 'badge': 'STARTER CHOICE #3 · ASPERTIA LOOKOUT',
            'giver': 'Bianca · Aspertia Lookout',
            'when': 'Start of Chapter 1',
            'headline': 'Oshawott → Samurott',
            'summary': 'Samurott’s Water/Fighting typing gives both Razor Shell and Sacred Sword a same-type bonus. Sharpness boosts them again.',
            'nature': 'Jolly (+Spe / -SpA) or Adamant (+Atk / -SpA)',
            'ability_tip': (
                'Sharpness adds 50% to slicing attacks, including X-Scissor, Air Slash and Night Slash. Keep Aqua Jet for '
                'faster opponents with a sliver of HP left.'
            ),
            'matchups': (
                'Try Samurott against Clay’s Excadrill and Grimsley’s Dark types. Give it an Ice move before Drayden and keep '
                'Sacred Sword for Iris’s Rock, Ice and Dark types.'
            ),
            'key_tms': ['TM55 Scald', 'TM13 Ice Beam', 'TM31 Brick Break', 'TM81 X-Scissor', 'TM75 Swords Dance', 'TM94 Rock Smash'],
        },
    ],
    'ch-2': [
        {
            'placement': 'post_gym', 'after_stage': '2.4', 'order': 10,
            'species_id': 25, 'form': 1, 'evo_sid': 25, 'evo_fm': 1,
            'level': 20, 'badge': 'STUDIO REWARD GIFT · POKÉSTAR STUDIOS',
            'giver': 'Stu Deeoh · Pokéstar Studios',
            'when': 'After Roxie & your first film',
            'headline': 'Partner Pikachu',
            'summary': (
                'You get Partner Pikachu at Lv 20, four levels below Burgh’s cap. It **can’t evolve into Raichu**. Instead, '
                'it has **120 base Speed**, a base stat total of 430 and five costumes that change its type and Ability.'
            ),
            'nature': 'Timid (+Spe / -Atk) for Pop Star / Ph.D. special sets · Jolly (+Spe / -SpA) for Libre / Rock Star · Hasty/Naive for mixed Light Ball sets',
            'ability_tip': (
                'Give Pikachu a **Light Ball** to double both attacking stats. Without a costume, Costar copies a partner’s '
                'stat changes in Double and Triple Battles. **Rock Star** adds Steel and Punk Rock, **Belle** adds Ice and '
                'Ice Scales, **Pop Star** adds Fairy and Pixilate, **Ph.D.** adds Psychic and Electric Surge, and **Libre** '
                'adds Fighting and Tough Claws.'
            ),
            'matchups': (
                'Dawn unlocks Rock Star and Belle at Pokéstar Studios. Look for Pop Star in Nimbasa and Libre in Mistralton. '
                'Try Pikachu against Skyla and Marlon, but switch out if you expect a Ground move.'
            ),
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
            'summary': (
                'Deerling arrives at Lv 33 holding a Miracle Seed. One more level and you’ll have Sawsbuck. Horn Leech helps '
                'recover HP after Double-Edge, and Jump Kick gives you another option against Steel types.'
            ),
            'nature': 'Jolly (+Spe / -SpA) or Adamant (+Atk / -SpA)',
            'ability_tip': (
                'Switch into a Grass move with Sap Sipper to gain a stage of Attack. If you plan to replace Marlon’s rain '
                'with Sunny Day, Chlorophyll doubles Sawsbuck’s Speed in the sun.'
            ),
            'matchups': 'Use Horn Leech against Marlon’s Carracosta, Barraskewda, Mega Starmie, and Jellicent. Later, Sawsbuck’s Normal typing lets you switch into Shauntal’s Ghost attacks.',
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
            'summary': (
                'Once you’re Unova Champion, Mustard sends you Kubfu. Single Strike Urshifu is Fighting/Dark and Rapid Strike '
                'is Fighting/Water. You can eventually get both forms.'
            ),
            'nature': 'Jolly (+Spe / -SpA) or Adamant (+Atk / -SpA)',
            'ability_tip': 'Edge EXP helps Kubfu catch up with your party. Once it evolves, Unseen Fist lets contact moves hit through Protect.',
            'matchups': 'Try Urshifu in the League rematches and against Jasmine, Whitney, Pryce and Karen. Keep it in mind for Red’s Lv 95 team, too.',
            'key_tms': ['TM08 Bulk Up', 'TM31 Brick Break', 'TM80 Rock Slide', 'TM89 U-turn', 'TM94 Rock Smash', 'TM52 Focus Blast'],
        },
        {
            'species_id': 133, 'form': 0, 'evo_sid': 133, 'evo_fm': 0,
            'level': 64, 'badge': 'POSTGAME CHAMPION GIFT · CASTELIA CITY · HOLDS SOOTHE BELL',
            'giver': 'Amanita · Castelia Street 3F',
            'when': 'Postgame · after Hall of Fame',
            'headline': 'Amanita’s HA Eevee',
            'summary': (
                'Amanita gives you a Lv 64 Eevee with Cute Charm, its Hidden Ability. Evolving it can give you Storm Drain '
                'Vaporeon, Quick Feet Jolteon, Guts Flareon, Inner Focus Umbreon or Sap Sipper Leafeon.'
            ),
            'nature': 'Modest/Timid (Vaporeon, Jolteon, Glaceon, Espeon) · Bold/Calm (Umbreon) · Adamant/Jolly (Flareon, Leafeon)',
            'ability_tip': (
                'Want Pixilate Sylveon or Magic Bounce Espeon? Both use the first Ability slot. Save Bill’s Eevee for those. '
                'If you use a stone now, the Summary screen still lets you relearn Eevee’s earlier moves.'
            ),
            'matchups': (
                'For the League rematches, Ultra Space or Johto, pick an evolution that can switch into an attack your team '
                'struggles with. Vaporeon handles Water moves and Leafeon handles Grass.'
            ),
            'key_tms': ['TM30 Shadow Ball', 'TM29 Psychic', 'TM53 Energy Ball', 'TM105 Dazzling Gleam', 'TM13 Ice Beam', 'TM35 Flamethrower'],
        },
        {
            'species_id': 490, 'form': 0, 'evo_sid': 490, 'evo_fm': 0,
            'level': 1, 'badge': 'POSTGAME MYTHICAL GIFT EGG · HUMILAU CITY',
            'giver': 'Ranger Kate · Humilau Boardwalk',
            'when': 'Postgame · after Hall of Fame',
            'headline': 'Manaphy Egg',
            'summary': (
                'Manaphy has a base stat of 100 across the board, for a total of 600. One Tail Glow raises Special Attack by '
                'three stages. To get Phione, leave Manaphy with Ditto at the Route 3 Day-Care.'
            ),
            'nature': 'Timid (+Spe / -Atk) or Modest (+SpA / -Atk)',
            'ability_tip': (
                'Try Tail Glow, Surf or Scald, Ice Beam and either Energy Ball or Dazzling Gleam. For a defensive set, use '
                'Rest in rain so Hydration wakes Manaphy at the end of the turn.'
            ),
            'matchups': (
                'Ice Beam is useful against Clair and Lance. A Water move covers Jasmine’s Steel/Ground types, and the same '
                'set can help in Ultra Space, the Unova rematches and the fight with Red.'
            ),
            'key_tms': ['TM55 Scald', 'TM13 Ice Beam', 'TM53 Energy Ball', 'TM18 Rain Dance', 'TM105 Dazzling Gleam', 'TM29 Psychic'],
        },
        {
            'species_id': 25, 'form': 7, 'evo_sid': 25, 'evo_fm': 7,
            'level': 50, 'badge': 'POSTGAME TOURNAMENT REWARD · DRIFTVEIL PWT',
            'giver': 'Poké Fan · PWT Lobby',
            'when': 'Postgame · PWT Heroes Tournament',
            'headline': 'Cap Pikachu Collection',
            'summary': (
                'The PWT Heroes Tournament offers eight Lv 50 Pikachu in different caps. Each has 120 base Speed and a base '
                'stat total of 430. None can evolve into Raichu.'
            ),
            'nature': 'Timid (+Spe / -Atk) or Jolly (+Spe / -SpA)',
            'ability_tip': (
                'Underdog boosts damage against opponents with a higher base stat total. A Light Ball doubles Attack and '
                'Special Attack, so you can mix Thunderbolt and Grass Knot with Volt Tackle or Iron Tail.'
            ),
            'matchups': 'Try Pikachu on Johto’s water routes, against Falkner and Pryce, or when Lance sends out Gyarados. Watch for Ground moves.',
            'key_tms': ['TM24 Thunderbolt', 'TM72 Volt Switch', 'TM86 Grass Knot', 'TM17 Protect', 'TM73 Thunder Wave'],
        },
        {
            'species_id': 1052, 'form': 0, 'evo_sid': 1001, 'evo_fm': 0,
            'level': 5, 'badge': 'COSMIC STORY GIFT · NUVEMA TOWN & P2 LAB',
            'giver': 'Juniper’s Lab · Nuvema Town',
            'when': 'Postgame · after Dreamyard',
            'headline': 'Cosmog → Solgaleo / Lunala',
            'summary': (
                'Cosmog can become Solgaleo (Psychic/Steel, Full Metal Body) or Lunala (Psychic/Ghost, Shadow Shield). You '
                'can get both at Lv 80 through the Ultra Wormhole story. Find one in Giant Chasm and collect the other at P2 '
                'Laboratory.'
            ),
            'nature': 'Jolly/Adamant (Solgaleo) · Timid/Modest (Lunala)',
            'ability_tip': 'Sunsteel Strike and Moongeist Beam ignore defensive Abilities such as Sturdy, Multiscale and Disguise.',
            'matchups': (
                'Bring either one to Ultra Space, Indigo Plateau or Mt. Silver. If you’ve caught Necrozma, you can also try '
                'its Dusk Mane and Dawn Wings forms.'
            ),
            'key_tms': ['TM26 Earthquake', 'TM29 Psychic', 'TM30 Shadow Ball', 'TM13 Ice Beam', 'TM24 Thunderbolt', 'TM35 Flamethrower'],
        },
        {
            'species_id': 1041, 'form': 0, 'evo_sid': 1042, 'evo_fm': 0,
            'level': 40, 'badge': 'ULTRA BEAST GIFT · GIANT CHASM (AFTER 5 ULTRA SPACE RUNS)',
            'giver': 'Soliera · Giant Chasm Crater',
            'when': 'After 5 Ultra Wormhole runs',
            'headline': 'Poipole → Naganadel',
            'summary': (
                'Teach Poipole Dragon Pulse by leveling up or relearning it, then gain one more level. Naganadel is '
                'Poison/Dragon with 121 base Speed and 127 base Special Attack.'
            ),
            'nature': 'Timid (+Spe / -Atk) for Speed Beast Boost snowballs, or Modest (+SpA / -Atk)',
            'ability_tip': (
                'If you want Beast Boost to raise Speed after a knockout, make sure Speed is its highest stat. Try a Timid '
                'nature with 252 EVs each in Speed and Special Attack, then check the numbers.'
            ),
            'matchups': (
                'Poison and Dragon attacks cover Fairy, Grass and Dragon types in the rematches and Johto. Add Flamethrower '
                'or Fire Blast for Steel types.'
            ),
            'key_tms': ['TM36 Sludge Bomb', 'TM59 Dragon Pulse', 'TM35 Flamethrower', 'TM24 Thunderbolt', 'TM89 U-turn', 'TM97 Dark Pulse'],
        },
        {
            'species_id': 443, 'form': 0, 'evo_sid': 445, 'evo_fm': 0,
            'level': 1, 'shiny': True, 'badge': 'BENGA’S REWARD GIFTS · FLOCCESY TOWN',
            'giver': 'Benga · Alder’s House',
            'when': 'After Benga atop Black Tower',
            'headline': 'Benga’s Gible & Dratini',
            'summary': (
                'Gible and Dratini both grow into Pokémon with a base stat total of 600 and a Mega Evolution. Garchomp can '
                'use Swords Dance, while Dragonite has Multiscale to help it find a turn for Dragon Dance.'
            ),
            'nature': 'Jolly (+Spe / -SpA) for Garchomp · Adamant/Jolly for Dragonite',
            'ability_tip': (
                'Train Gible with Exp. Share and Edge EXP. Pair Rough Skin with Rocky Helmet to punish contact moves, or try '
                'Scale Shot with Swords Dance. Mega Garchomp works well in sand.'
            ),
            'matchups': (
                'Garchomp’s Ground attacks are handy against Jasmine and Koga. For Bruno, try Dragonite. Be careful of '
                'opposing Dragon moves when you reach Lance.'
            ),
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
            'summary': (
                'Bill’s Eevee gives you another choice of evolution. If you already raised Amanita’s Eevee, check which '
                'Ability you want before deciding what to do with this one.'
            ),
            'nature': 'Calm/Careful (Umbreon) · Timid (Jolteon/Espeon) · Modest (Sylveon/Glaceon)',
            'ability_tip': (
                'The League Mart sells as many Evolution Stones as you need. After evolving Eevee, open its Summary to '
                'relearn any moves you missed.'
            ),
            'matchups': (
                'Umbreon can use Toxic and Foul Play against Will’s team. Jolteon can outspeed Lance’s Gyarados and '
                'Salamence. Consider Vaporeon or Glaceon if you need Water or Ice attacks for Mt. Silver.'
            ),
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
            'summary': (
                'AZ’s Eternal Flower Floette arrives at Lv 90. Its signature Fairy move, Light of Ruin, has 140 base power. '
                'Floette has 125 base Special Attack and 128 base Special Defense.'
            ),
            'nature': 'Timid (+Spe / -Atk) or Modest (+SpA / -Atk)',
            'ability_tip': (
                'This Floette can’t evolve into Florges. Mega Evolution raises its base stat total to 675, with 159 Special '
                'Attack and 152 Special Defense. If you’re using a different Mega, try Life Orb or Choice Specs.'
            ),
            'matchups': (
                'Fairy attacks help against Karen and Lance. Take Moonblast if you want to avoid recoil from Light of Ruin. '
                'Psychic and Energy Ball give you more options against Red.'
            ),
            'key_tms': ['TM105 Dazzling Gleam', 'TM29 Psychic', 'TM53 Energy Ball', 'TM04 Calm Mind', 'TM17 Protect', 'TM16 Light Screen'],
        },
        {
            'species_id': 236, 'form': 0, 'evo_sid': 106, 'evo_fm': 0, 'after_stage': '13.3', 'order': 20,
            'level': 19, 'badge': 'MARTIAL ARTS GIFT · MT. MORTAR DEPTHS (REQUIRES HM07 WATERFALL)',
            'giver': 'Kiyo · Mt. Mortar',
            'when': 'After HM07 Waterfall',
            'headline': 'Kiyo’s Tyrogue',
            'summary': (
                'Check Tyrogue’s Attack and Defense before it levels up. Higher Attack gives you **Hitmonlee**, higher '
                'Defense gives you **Hitmonchan**, and equal stats give you **Hitmontop**.'
            ),
            'nature': 'Jolly/Adamant (Hitmonlee / Hitmonchan) · Impish/Adamant (Hitmontop)',
            'ability_tip': (
                'Use vitamins or EV items from Tier 2 PokéMarts to adjust the two stats. Hitmonlee can use Reckless with High '
                'Jump Kick. Hitmonchan has Iron Fist for Drain Punch and the elemental punches. Hitmontop can pair Intimidate '
                'with Fake Out in Double Battles.'
            ),
            'matchups': 'Save a Fighting attack for Karen’s Dark types and Red’s Snorlax. If you chose Hitmonchan, consider Thunder Punch for Blastoise.',
            'key_tms': ['TM31 Brick Break', 'TM80 Rock Slide', 'TM26 Earthquake', 'TM08 Bulk Up', 'TM71 Stone Edge', 'TM52 Focus Blast'],
        },
        {
            'species_id': 147, 'form': 0, 'evo_sid': 149, 'evo_fm': 0,
            'level': 29, 'badge': 'DRAGON MASTER’S TRIAL GIFT · DRAGON’S DEN',
            'giver': 'Dragon Elder · Dragon’s Den',
            'when': 'After beating Clair',
            'headline': 'Extreme Speed Dratini',
            'summary': (
                'This Dratini already knows **Extreme Speed**. Its +2 priority lets Dragonite finish off faster opponents, '
                'even when they use most other priority moves.'
            ),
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
          <li><b>4. Guaranteed Shinies &amp; Soft-Resetting Statics:</b> Don’t miss guaranteed Shiny <b>Red Gyarados</b> (Lake of Rage, Lv 74), Shiny <b>Haxorus</b> (Nature Preserve), and <b>Benga’s Shiny Gible / Dratini</b> rewards—plus you can save right in front of static Legendaries &amp; Gifts to soft-reset!</li>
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
                (
                    'As soon as Bianca hands you your starter and Pokédex at Aspertia Lookout (Map Pin ★1), Hugh comes up the '
                    'stairs (E1) for a battle. He’s been training for a reason. Five years ago, Team Plasma stole the Purrloin '
                    'his grandfather had caught for his little sister. Hugh picks the starter with a type advantage over yours. '
                    'This first fight is at Lv 5. You’ll meet him again at Floccesy Ranch (Lv 8), the PWT (Lv 35), Undella (Lv '
                    '43) and Victory Road (Lv 59).'
                )
            ),
            'bullets': [
                ('Starter Matchup:', 'Select your starter below to see Hugh’s exact Lv 5 counter-starter (Tepig vs. Snivy, Oshawott vs. Tepig, or Snivy vs. Oshawott).'),
                ('Opening Battle Tip:', 'Both you and Hugh start fair at Lv 5 with basic early-game moves—trade Tackle/Scratch with your stat-drop move (Tail Whip/Leer) and pop a Potion if needed!'),
            ],
            'trainer_ids': [161, 162, 163],
            'tip': 'Bianca heals your starter whether you win or lose. Meet her on Route 19 to learn how to catch Pokémon and use DexNav.',
        },
        {
            'zid': 445, 'order': 10,
            'kind': 'RIVAL SHOWDOWN #2 · FLOCCESY RANCH', 'accent': '#b91c1c', 'badge': 'FLOCCESY RANCH · Lv 11',
            'title': 'Rival Hugh #2',
            'subtitle': 'Floccesy Ranch · Scraggy Debut',
            'portraits': ['hugh'],
            'story': (
                (
                    'Hugh’s added Scraggy and Yamper since you last saw him. His starter is now Lv 11. Beat him here and he’ll '
                    'help you search the woods behind the ranch for the missing Herdier. Remember Scraggy. By Victory Road, it’ll '
                    'be a Mega Scrafty.'
                )
            ),
            'bullets': [('Tag-Battle Partner Ahead:', 'After this duel, Hugh also fights BESIDE you in Castelia Sewers and the Plasma Frigate—healing your party between every encounter!')],
            'trainer_ids': [166, 167, 168],
            'tip': (
                'Scraggy’s Intimidate lowers your lead’s Attack. Try a Fairy, Flying or Fighting move. Look on Route 20 and '
                'at the ranch for Azurill, Rookidee, Riolu or Machop.'
            ),
        },
        {
            'zid': 445, 'order': 20,
            'kind': 'FACTION DOSSIER', 'accent': '#1e293b', 'badge': 'VILLAIN SYNDICATE INTRODUCED · FLOCCESY RANCH',
            'title': 'Team Plasma',
            'subtitle': 'A Black-Clad Return in the Woods',
            'portraits': ['plasma_m', 'plasma_f'],
            'story': (
                (
                    'The stranger cornered with the ranch’s Herdier wears black, not the white knight’s tunic Unova remembers '
                    'from two years ago. Back then, Team Plasma marched through town squares preaching “Pokémon Liberation” '
                    'behind their mysterious king, N—until Ghetsis’s bid to rule Unova collapsed at the Pokémon League. '
                    'Everyone hoped they were finished. Now they’re back in the shadows, snatching Pokémon without even '
                    'pretending to give a speech, and Hugh’s fury at the sight of that crest tells you his grudge runs far '
                    'deeper than one missing Herdier.'
                )
            ),
            'bullets': [
                ('Two Years Ago:', 'Team Plasma once claimed they wanted to free Pokémon from Trainers. After their defeat at the League, N vanished and the syndicate scattered.'),
                ('A Harder Face:', 'The grunts resurfacing in black uniforms don’t bother with sermons anymore. From Floccesy Ranch onward, their raids grow bolder and better organized.'),
                ('Hugh’s Promise:', 'Five years ago, Team Plasma took his little sister’s Purrloin. Every crest he spots brings him closer to taking it back.'),
            ],
            'trainer_ids': [],
            'tip': (
                'Expect plenty of Dark, Poison and Steel types from here on. Fighting and Ground attacks cover most of them. '
                'A Fairy move helps against Dark types too.'
            ),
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
                (
                    'Hugh joins you against two Grunts in the sewers. After the fight, Burgh arrives and Colress steps out of '
                    'Relic Passage. Colress has a question. “What brings out the absolute maximum potential of a Pokémon—the bond '
                    'with a Trainer, or technological control?” Team Plasma is funding his experiments with the Colress Machine. '
                    'You’ll see what it can do on Route 4.'
                )
            ),
            'bullets': [('Tag Partner:', 'Hugh fights beside you with Scraggy, Yamper, and his Lv 20 starter, and heals your party after every Sewers battle.'), ('Foreshadowing:', 'Colress invites you north onto Route 4 so he can test your bond personally in battle.')],
            'trainer_ids': [342, 356],
            'tip': (
                'Pick up the Safety Goggles and Fire Stone before leaving the sewers. The goggles help with Sleep Powder, and '
                'a Fire attack is especially useful against Mega Scizor.'
            ),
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
                (
                    'A group of sleeping Crustle blocks the road north. Colress wakes them with his machine and then asks to '
                    'battle. He has four Pokémon, with Steel, Electric and Psychic types up to Lv 26.'
                )
            ),
            'bullets': [
                ('Colress’s Signature Style:', 'Steel/Electric resistance cores paired with Psychic trickery (Magnemite, Elgyem, Metang, Klink). Ground and Fire moves slice straight through his entire squad!'),
                ('Before the roadblock:', 'Bring Drilbur from Relic Passage or evolve a Route 20 Lechonk. Scraggy can break screens with Brick Break. Desert Resort opens after this fight.'),
            ],
            'trainer_ids': [358],
            'tip': 'Use Ground moves against Magnemite, Metang and Klink. Switch to Dark or Bug attacks for Elgyem.',
        },
        {
            'zid': 62, 'order': 10,
            'kind': 'ICONIC DOUBLE BATTLE · NIMBASA CITY', 'accent': '#1e3a8a', 'badge': 'GEAR STATION ENTRANCE · Lv 27',
            'title': 'Ingo & Emmet',
            'subtitle': 'Gear Station · Tag Double Battle',
            'portraits': ['ingo', 'emmet'],
            'story': (
                (
                    'Meet Ingo and Emmet outside Gear Station. Rosa or Nate joins you for this Multi Battle, so check your '
                    'partner’s moves before picking a target. In particular, watch what Accelgor and Escavalier can do together.'
                )
            ),
            'bullets': [
                ('Subway Boss Ingo (Lv 27):', 'Carkol, Accelgor, Boldore — Water and Ground obliterate his Rock/Fire pair; Fire/Flying sweeps Accelgor.'),
                ('Subway Boss Emmet (Lv 27):', 'Escavalier, Bellibolt, Gurdurr — Fire melts 4×-weak Escavalier; Ground shuts down Bellibolt.'),
            ],
            'trainer_ids': [732, 733],
            'tip': (
                'Concentrate on one Trainer’s team first. Once that side runs out of Pokémon, you and your partner can attack '
                'the remaining opponent together. Rock Slide can hit both foes along the way.'
            ),
        },
    ],
    'ch-5': [
        {
            'zid': 96,
            'kind': 'FACTION CLASH & STORY BEAT', 'accent': '#475569', 'badge': 'EX-PLASMA SANCTUARY · DRIFTVEIL CITY · Lv 32',
            'title': 'Sage Rood',
            'subtitle': 'Driftveil Sanctuary · The Split Revealed',
            'portraits': ['rood'],
            'story': (
                (
                    'Up on the hill northwest of Driftveil City stands a quiet house full of white-clad former Team Plasma '
                    'members—the other half of the group that shattered two years ago. Sage Rood and his followers stayed '
                    'behind after learning Ghetsis had used them, caring for abandoned Pokémon while Neo Team Plasma raids '
                    'Unova in black uniforms. When Hugh walks through the door, the distinction means nothing to him. Old '
                    'Plasma or new, they wore the same emblem when his sister lost her Purrloin, and he refuses to forgive '
                    'any of them. Rood asks to test the bond you share with your party; win this Lv 32 battle and he entrusts '
                    'you with N’s own Zorua.'
                )
            ),
            'bullets': [
                ('Two Plasmas:', 'Here in Driftveil you finally learn Team Plasma split after the League—Rood’s white-tunic faction trying to atone, and Ghetsis’s black-clad Neo Plasma escalating its raids.'),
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
                (
                    'After the Quake Badge, Clay invites you, Hugh and Cheren to the Driftveil Tournament. Hugh is in your '
                    'bracket. Stick around after the match for news of Team Plasma at the harbor south of the arena.'
                )
            ),
            'bullets': [('Tournament Rosters:', 'The PWT uses its own tournament teams, so Hugh’s bracket team isn’t listed here.'), ('Next Beat — Harbor Raid:', 'Winning the Driftveil Tournament sends you, Hugh, and Cheren straight onto the docked Plasma Frigate below!')],
            'trainer_ids': [],
            'tip': 'Your team gets a full heal between tournament rounds. You can afford to finish a close fight on low HP.', 'anchor': 'sd-hugh-pwt', 'rival_slug': 'hugh-3',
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
            'tip': (
                'Use a Fighting move for Bouffalant or Scrafty and a Rock or Electric move for Unfezant. Fairy attacks are '
                'especially good against Scrafty.'
            ),
        },
        {
            'zid': 120, 'placement': 'post_gym', 'after_stage': '7.5', 'order': 10,
            'kind': 'OPELUCID DEEP FREEZE · BEAT 2 OF 3', 'accent': '#1d4ed8', 'badge': 'OPELUCID SQUARE · Lv 51',
            'title': 'Sage Zinzolin',
            'subtitle': 'Opelucid City · Sub-Zero Siege',
            'portraits': ['zinzolin'],
            'story': (
                (
                    'Once you’ve beaten the Grunts in the frozen plaza, heal before moving on. Zinzolin is next, and his Ice '
                    'types make good use of the weather.'
                )
            ),
            'bullets': [
                ('Sage Zinzolin’s Snow Core:', 'Abomasnow sets instant weather for Cryogonal, Cetitan, and fast Weavile—Fire, Fighting, and Steel types crush his entire roster.'),
            ],
            'trainer_ids': [584],
            'tip': 'Heal after the plaza fights. Weavile can pick off a weakened Pokémon with Ice Shard before it gets a turn.',
        },
        {
            'zid': 120, 'placement': 'post_gym', 'after_stage': '7.6', 'order': 10,
            'kind': 'OPELUCID DEEP FREEZE · BEAT 3 OF 3', 'accent': '#334155', 'badge': 'DNA SPLICERS AMBUSH · Lv 50',
            'title': 'Shadow Triad',
            'subtitle': 'Opelucid · DNA Splicers Ambush',
            'portraits': ['shadow'],
            'story': (
                (
                    'After Zinzolin, the Shadow Triad ambushes you outside Drayden’s mansion. The fight buys them time to escape '
                    'with the DNA Splicers. Go back to Undella and take the Marine Tube to Humilau.'
                )
            ),
            'bullets': [
                ('Dark/Fighting/Steel Assassins:', 'Sneasler, Bisharp, Absol, and Kingambit hit fast and hard—Fighting moves smash Bisharp, Absol, and Kingambit for 4×/2×, while Ground or Psychic stops Sneasler.'),
            ],
            'trainer_ids': [583],
            'tip': 'Try a sturdy Ground or Fighting type in front. After the battle, follow Cheren’s directions to the Marine Tube in Undella.',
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
                (
                    '“Hey there! I’m Nessa, the Water-type Gym Leader from Galar!” You’ll find Nessa on the Humilau boardwalk '
                    '(Map Pin E1). Her Pelipper sets rain for Golisopod and Water/Steel Blastoise. Beat her for Blastoisinite G '
                    'and you’ll get a chance to try your rain strategy before Marlon.'
                )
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
                (
                    'After Marlon, use the Colress Machine from Route 22 to wake the Crustle on Seaside Cave B1F. Join Hugh '
                    'aboard the frigate. Zinzolin guards the bridge with five Pokémon up to Lv 52, including Abomasnow and '
                    'Weavile.'
                )
            ),
            'bullets': [
                ('Expanded 5-Pokémon Snow Squad:', 'Avalugg joins Zinzolin’s core as a physical wall—special Fire and Fighting moves melt through both Avalugg and Abomasnow!'),
            ],
            'trainer_ids': [497],
            'tip': 'Hugh heals your party between fights on deck. Save a special Fire or Fighting move for Zinzolin’s Ice types.',
        },
        {
            'zid': 516, 'placement': 'post_gym', 'after_stage': '8.4', 'order': 10,
            'kind': 'PLASMA FRIGATE RAID · BEAT 2 OF 2', 'accent': '#0f172a', 'badge': 'FRIGATE UPPER DECK · Lv 52 · MALAMARITE',
            'title': 'Shadow Triad',
            'subtitle': 'Plasma Frigate · 3-Assassin Gauntlet',
            'portraits': ['shadow'],
            'story': (
                (
                    'Out on the steel upper deck, one of the Shadow Triad tosses a Poké Ball and a sleek Liepard lands between '
                    'you. Hugh freezes. Five years of chasing grunts across Unova, and the Purrloin stolen from his sister is '
                    'standing right in front of him—grown, sharp-eyed, and trained by Plasma to answer someone else’s voice. '
                    'Before Hugh can close the distance, all three Triad members step into formation to cover the frigate’s '
                    'launch. Check all three Lv 52 squads below before the ship tears free for Giant Chasm.'
                )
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
                (
                    'After you beat Colress and his Mega Metagross, he gives you the keys. Hugh gets his sister’s Liepard back on '
                    'deck. Inside the crater, N’s dragon shields you from Kyurem, but Ghetsis forces the two Pokémon to fuse. '
                    'Once you’ve beaten Kyurem and Ghetsis’s Lv 57 team, there’s one last fight with Hugh on Victory Road. His '
                    'Scrafty can now Mega Evolve. Win and he’ll give you Scraftinite.'
                )
            ),
            'bullets': [
                ('Hugh’s Victory Road Climax #5 (Lv 59):', 'Select your starter below to inspect Hugh’s final 6-Pokémon roster led by Mega Scrafty! Defeating him awards Scraftinite. (N gifts HM05 Waterfall earlier, at the Victory Road Gate.)'),
                ('League Plaza Statue Briefings:', 'Before entering the Elite Four chambers, read the Plaza Statue outside for per-room tactical briefings on Shauntal, Grimsley, Marshal, Caitlin, and Champion Iris.'),
            ],
            'trainer_ids': [684, 685, 686],
            'tip': 'A Fairy move deals four times the usual damage to Mega Scrafty. Use Ground against Boltund and Water against Emboar or Simisear.',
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
                (
                    'Visit Professor Juniper’s Lab in Nuvema Town for a lead on Cosmog and a rematch with Bianca. Her team '
                    'reaches Lv 66. Check which elemental monkey and fully evolved starter she brings alongside Stoutland, '
                    'Chandelure and Musharna.'
                )
            ),
            'bullets': [
                ('Starter-Synced Roster:', 'Select your starter below to view Bianca’s matching Lv 66 final-stage starter and monkey pairing.'),
            ],
            'trainer_ids': [706, 707, 708],
            'tip': 'Dark and Ghost attacks cover both Chandelure and Musharna. Keep a Fighting move for Stoutland.',
        },
        {
            'zid': 319, 'order': 10,
            'kind': 'UNOVA POSTGAME REMATCH · ROUTE 5', 'accent': '#2563eb', 'badge': 'FORMER RIVAL SPARRING · Lv 58',
            'title': 'Cheren Rematch',
            'subtitle': 'Route 5 · Original Journey Squad',
            'portraits': ['cheren'],
            'story': (
                (
                    'Cheren brings back the team he traveled with two years ago. Pick your starter below to see which Pokémon '
                    'joins Liepard and Gigalith for this Lv 58 rematch.'
                )
            ),
            'bullets': [
                ('Great Postgame Warm-Up:', 'Fighting and Ground moves cover Liepard and Gigalith cleanly while earning quick EXP for new postgame recruits.'),
            ],
            'trainer_ids': [709, 710, 711],
            'tip': 'Sturdy lets Gigalith survive a single hit at full HP. Chip away at it first or use a multi-hit attack.',
        },
        {
            'zid': 6, 'order': 10,
            'kind': 'UNOVA POSTGAME · STRIATON RESTAURANT', 'accent': '#0f766e', 'badge': 'STRIATON CITY · Lv 66',
            'title': 'Striaton Triplets',
            'subtitle': 'Chili, Cress & Cilan Reunited',
            'portraits': ['chili', 'cress', 'cilan'],
            'story': (
                (
                    'At Striaton Restaurant, each brother has a team of three up to Lv 66. Chili pairs his monkey with Arcanine '
                    'and Darmanitan, Cress brings Basculegion and Slowking, and Cilan brings Lilligant and Ferrothorn. Choose a '
                    'tab to see each team.'
                )
            ),
            'bullets': [
                ('Chili (Fire · Lv 66):', 'Intimidate Arcanine, Reckless Darmanitan, and Solar Power Simisear—Rock and Water sweep cleanly.'),
                ('Cress (Water · Lv 66):', 'Swift Swim Basculegion, Regenerator Slowking, and Simipour—Electric and Grass shine.'),
                ('Cilan (Grass · Lv 66):', 'Grass/Fairy Lilligant, Iron Barbs Ferrothorn, and Tough Claws Simisage—Fire and Poison tear right through.'),
            ],
            'trainer_ids': [494, 495, 496],
            'tip': (
                'The brothers will battle you once a day. Stop by the restaurant for prize money and experience when you’re '
                'passing through Striaton.'
            ),
        },
        {
            'zid': 6, 'order': 20,
            'kind': 'ALOLA POSTGAME ARC · BEAT 1 OF 5', 'accent': '#6d28d9', 'badge': 'STRIATON CITY · Lv 64',
            'title': 'Gladion',
            'subtitle': 'Striaton · Ultra Rift Warning',
            'portraits': ['gladion'],
            'story': (
                (
                    'Your first visit to Striaton after the Hall of Fame starts the Alola story. Gladion challenges you at Lv 64 '
                    'and warns that his mother, Lusamine, is following Cosmog through rifts in Unova. Team Skull has already '
                    'taken over the Dreamyard next door.'
                )
            ),
            'bullets': [
                ('Gladion’s 4-Pokémon Core:', 'Fast Crobat, Illusion Zoroark, Lucario, and Eviolite-bulky Type: Null—Fighting and Ground cover three of his four Pokémon.'),
                ('Follow the Trail East:', 'Head directly from Striaton City into Dreamyard to confront Team Skull’s Plumeria and Guzma!'),
            ],
            'trainer_ids': [837],
            'tip': 'If a Pokémon uses a move you didn’t expect, it may be Zoroark in disguise. Save a Fighting move for Type: Null.',
        },
        {
            'zid': 113, 'order': 20,
            'kind': 'UNOVA POSTGAME · ICIRRUS CITY', 'accent': '#334155', 'badge': 'FINAL PLASMA STAND · Lv 64',
            'title': 'Shadow Triad',
            'subtitle': 'Icirrus City · Final 3-Format Stand',
            'portraits': ['shadow'],
            'story': (
                (
                    'In Icirrus City, the Shadow Triad changes the rules between fights. Expect Absol in the Single Battle, '
                    'Greninja in the Triple Battle and Banette in the Rotation Battle. Check your party order before each one.'
                )
            ),
            'bullets': [
                ('Three Formats in One Stop:', 'Scout all three Single, Triple, and Rotation rosters below before talking to each Triad member.'),
            ],
            'trainer_ids': [687, 688, 689],
            'tip': (
                'Fighting moves cover the Dark and Steel types you’ll meet across all three battles. A Fairy move gives you '
                'another option against Dark types.'
            ),
        },
        {
            'zid': 206, 'order': 10,
            'kind': 'ICONIC POSTGAME LEGEND · N’S CASTLE', 'accent': '#059669', 'badge': 'N’S CASTLE → DRAGONSPIRAL TOWER · Lv 66',
            'title': 'King N (Castle)',
            'subtitle': 'Ruined Castle · Dragon Awakening',
            'portraits': ['n'],
            'story': (
                (
                    'Follow Zoroark through the ruins on Victory Road to N’s Castle. N waits in the throne room with his dragon '
                    'and a team up to Lv 66. Win the Light or Dark Stone and take it to Dragonspiral Tower to wake Reshiram or '
                    'Zekrom. That also wakes Kyurem in Giant Chasm.'
                )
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
                (
                    'After you catch the dragon from Dragonspiral Tower, N changes his Lv 66 team with the seasons. You’ll face '
                    'Thundurus, Heatran, Landorus or Kyurem depending on the weather team. Use SELECT → Change Season to try '
                    'another fight right away.'
                )
            ),
            'bullets': [
                ('4-Season Switcher Below:', 'Toggle Spring Rain (Thundurus), Summer Sun (Heatran), Autumn Sand (Landorus), and Winter Snow (Kyurem) to plan your weather counter-picks!'),
            ],
            'trainer_ids': [782, 783, 784, 785],
            'tip': (
                'Change the weather when N’s team starts to benefit from it. Tyranitar, Pelipper, Ninetales and Abomasnow can '
                'do that just by switching in.'
            ),
        },
        {
            'zid': 238, 'order': 10,
            'kind': 'UNOVA POSTGAME REMATCH · P2 LABORATORY', 'accent': '#0284c7', 'badge': 'DOCKED PLASMA FRIGATE · Lv 66',
            'title': 'Colress Rematch',
            'subtitle': 'Plasma Frigate · Postgame Duel',
            'portraits': ['colress'],
            'story': (
                (
                    'Look for the Plasma Frigate in the cove near P2 Laboratory. Colress now uses the ship for research. His '
                    'rematch team reaches Lv 66, with Metagross, Magnezone and Klinklang backed by Beheeyem and Porygon-Z.'
                )
            ),
            'bullets': [
                ('High-Tech Steel Core:', 'Ground and Fire sweepers tear through Magnezone, Klinklang, and Metagross; Dark/Ghost handles Beheeyem.'),
            ],
            'trainer_ids': [852],
            'tip': 'You can battle Colress once a day on the frigate. Stop in when you’re visiting P2 Laboratory for the Alola story.',
        },
        {
            'zid': 238, 'order': 20,
            'kind': 'ALOLA POSTGAME ARC · BEAT 4 OF 5', 'accent': '#9333ea', 'badge': 'P2 LABORATORY · Lv 65',
            'title': 'Lusamine',
            'subtitle': 'P2 Lab · Ultra Wormhole Brink',
            'portraits': ['lusamine'],
            'story': (
                (
                    'Follow the clues from Striaton, the Dreamyard and Juniper’s Lab to P2 Laboratory. Lusamine is using the '
                    'equipment there to open an Ultra Wormhole. Her five Pokémon reach Lv 65. After the fight, follow her into '
                    'the Ultra Deep Sea.'
                )
            ),
            'bullets': [
                ('Bulky Fairy/Water Core:', 'Steel and Poison moves break Clefable and Lilligant; Electric/Grass handles Milotic while Flying/Psychic answers Bewear.'),
            ],
            'trainer_ids': [848],
            'tip': 'Heal before you follow Lusamine through the Ultra Wormhole. Her next team reaches Lv 66.',
        },
        {
            'zid': 238, 'order': 30,
            'kind': 'ALOLA POSTGAME ARC · FINALE (BEAT 5 OF 5)', 'accent': '#6d28d9', 'badge': 'ULTRA DEEP SEA · Lv 66 · UNLOCKS ULTRA BEASTS',
            'title': 'Mother Beast',
            'subtitle': 'Ultra Deep Sea · Nihilego Climax',
            'portraits': ['lusamine'],
            'story': (
                (
                    'Lusamine has fused with Nihilego. In this Lv 66 rematch, Nihilego takes Milotic’s place alongside Bewear, '
                    'Lilligant, Mismagius and Clefable. Win to free Lusamine and open the hunt for the ten Ultra Beasts and Lv 80 '
                    'Necrozma. Talk to Soliera for Poipole and return to P2 Laboratory for the other legendary Pokémon.'
                )
            ),
            'bullets': [
                ('Nihilego Weakness Alert:', 'Nihilego is Rock/Poison—it takes a devastating 4× from Ground moves (Earthquake / Earth Power)!'),
                ('Massive Postgame Unlocks:', 'Clearing this fight opens Ultra Warp Ride, all Ultra Beasts, and Solgaleo/Lunala encounters.'),
            ],
            'trainer_ids': [849],
            'tip': 'Hit Clefable with Steel and Nihilego with Ground. Nihilego takes quadruple damage from Ground attacks.',
        },
        {
            'zid': 508, 'order': 20,
            'kind': 'SINNOH MULTIVERSE CLIMAX · DISTORTION WORLD', 'accent': '#334155', 'badge': 'ANVILLE TOWN → DISTORTION WORLD · Lv 66',
            'title': 'Boss Cyrus',
            'subtitle': 'Distortion World · Red Chain Clash',
            'portraits': ['cyrus'],
            'story': (
                (
                    'Drive Team Galactic off Castelia Pier and take the Brown Line to Anville Town. Help Looker track Cyrus into '
                    'the Distortion World. Cyrus has made another Red Chain to bind Giratina. Beat his Lv 66 team, including Mega '
                    'Baxcalibur, to break the chain and face Origin Forme Giratina at Lv 80.'
                )
            ),
            'bullets': [
                ('Heavy Physical Threat:', 'Watch for Kingambit, Baxcalibur, and Sneasler—Fighting, Fire, and Electric/Fairy coverage check his entire roster.'),
            ],
            'trainer_ids': [854],
            'tip': 'Origin Forme Giratina appears right after Cyrus falls. Pack Ultra Balls or Dusk Balls before you go in.',
        },
        {
            'zid': 584, 'order': 10,
            'kind': 'UNOVA CHAMPION REMATCH · FLOCCESY TOWN', 'accent': '#b45309', 'badge': 'ALDER’S HOUSE · Lv 66',
            'title': 'Alder',
            'subtitle': 'Floccesy Town · Former Champion',
            'portraits': ['alder'],
            'story': (
                (
                    'Remember the practice battles at Alder’s house? Come back after the Hall of Fame and he’ll use all six of '
                    'his Pokémon, up to Lv 66. Beat him to meet his grandson Benga, who’s waiting at Black Tower or White '
                    'Treehollow.'
                )
            ),
            'bullets': [
                ('Volcarona & Bug/Fighting Core:', 'Rock and Flying attacks shred Volcarona, Pinsir, Kleavor, and Hawlucha; Fairy handles Annihilape.'),
            ],
            'trainer_ids': [582],
            'tip': 'Set Stealth Rock early to catch Alder’s team on the switch. A fast Rock attacker is particularly useful against Volcarona.',
        },
        {
            'zid': 584, 'order': 20,
            'kind': 'BLACK TOWER & WHITE TREEHOLLOW APEX', 'accent': '#ea580c', 'badge': 'AREA 10 BOSS · Lv 70–80 · SHINY GIBLE/DRATINI',
            'title': 'Benga',
            'subtitle': 'Black Tower & White Treehollow',
            'portraits': ['benga'],
            'story': (
                (
                    'Benga’s Area 10 team has three Pokémon at Lv 70. His Lv 80 team has five. Compare the two before the climb, '
                    'then visit Alder’s house in Floccesy Town after you win to collect your Shiny gift.'
                )
            ),
            'bullets': [
                ('Dragon-Heavy Powerhouse:', 'Fairy and Ice coverage dominates Latias, Latios, Dragonite, Haxorus, and Garchomp—pack Fire for Escavalier/Accelgor.'),
            ],
            'trainer_ids': [201, 202],
            'tip': 'Take an Ice attacker such as Weavile or Mamoswine for the Dragons. Gardevoir and Togekiss can switch into Dragon moves safely.',
        },
        {
            'zid': 635, 'order': 10,
            'kind': 'SINNOH CHAMPION CAMEO · UNDELLA VILLA', 'accent': '#1e293b', 'badge': 'UNDELLA TOWN VILLA · Lv 66',
            'title': 'Cynthia',
            'subtitle': 'Undella Villa · Sinnoh Champion',
            'portraits': ['cynthia'],
            'story': (
                (
                    'Heal before you walk into the vacation villa in Undella Town. Cynthia is staying there, and she’ll ask to '
                    'battle as soon as you arrive. She’s brought six Pokémon up to Lv 66, including her Garchomp.'
                )
            ),
            'bullets': [
                ('Classic Champion Balance:', 'No single type sweeps Cynthia—bring Fairy/Ice for Garchomp & Spiritomb, Electric/Grass for Milotic, and Fire/Ground for Lucario & Glaceon.'),
            ],
            'trainer_ids': [456],
            'tip': 'Save outside the villa. Check your answer to Garchomp before you walk in, especially whether it can move first or survive a hit.',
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
                (
                    'Watch the north shore of Cianwood City for Suicune. After it runs across the water, Eusine challenges you '
                    'with Electrode, Xatu and Gardevoir. His team reaches Lv 66, the same cap as Chuck.'
                )
            ),
            'bullets': [
                ('Fast Special Trio:', 'Electrode, Xatu, and Gardevoir—Steel and Dark/Ground dismantle all three.'),
            ],
            'trainer_ids': [1060],
            'tip': (
                'Eusine relies on special attacks. If you’re training for Chuck, check your Special Defense '
                'before taking this detour to the north shore.'
            ),
        },
        {
            'zid': 1092, 'order': 10,
            'kind': 'RIVAL MILESTONE #1 · JOHTO ACT I', 'accent': '#b91c1c', 'badge': 'BURNED TOWER / ECRUTEAK · Lv 67',
            'title': 'Rival Silver #1',
            'subtitle': 'Burned Tower · Johto’s Rival',
            'portraits': ['silver', 'rocket'],
            'story': (
                (
                    'You’ll meet Silver in Ecruteak’s Burned Tower. He’s already traveling with six Pokémon, including Weavile '
                    'and Feraligatr. His team reaches Lv 67, a step up from Chuck’s fight in Cianwood.'
                )
            ),
            'bullets': [
                ('Full 6-Pokémon Speed Test:', 'Watch out for Weavile, Talonflame, and Mimikyu—Ground/Electric/Fighting coverage shuts down Magnezone, Weavile, and Feraligatr.'),
            ],
            'trainer_ids': [1083],
            'tip': 'Break Mimikyu’s Disguise before sending in a fragile attacker. Keep a Rock or Electric move for Talonflame.',
        },
        {
            'zid': 1031, 'order': 10,
            'kind': 'JOHTO FRIENDLY RIVAL · NEW BARK / CHERRYGROVE', 'accent': '#db2777', 'badge': 'JOHTO ACT I · Lv 68',
            'title': 'Lyra',
            'subtitle': 'Johto Act I · Friendly Showdown',
            'portraits': ['lyra'],
            'story': (
                (
                    'Between New Bark Town and Cherrygrove City, Lyra challenges you with Meganium, Azumarill and Togekiss. Her '
                    'team reaches Lv 68. Watch out for Huge Power on Azumarill.'
                )
            ),
            'bullets': [
                ('Fairy/Grass/Water Synergy:', 'Poison and Steel attackers (like Metagross, Excadrill, or Gengar) crush all three members of Lyra’s squad!'),
            ],
            'trainer_ids': [1113],
            'tip': (
                'Huge Power boosts Azumarill’s Play Rough and Aqua Jet. A Grass type can take Aqua Jet, while a Steel type '
                'can switch into Play Rough.'
            ),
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
                (
                    'Silver catches you below Goldenrod City. He’s brought just three Pokémon this time, but Weavile, Magnezone '
                    'and Feraligatr now reach Lv 80. Check your lead before heading underground.'
                )
            ),
            'bullets': [
                ('Compact Power Trio:', 'Fighting and Ground handle Weavile and Magnezone while Electric/Grass checks Feraligatr.'),
            ],
            'trainer_ids': [1244],
            'tip': (
                'Look for the Machoke trade in Goldenrod. You’ll get an Adamant Machamp with Guts and a Flame Orb. It’s '
                'useful here and against Whitney.'
            ),
        },
        {
            'zid': 1051, 'order': 10,
            'kind': 'KALOS CROSSOVER · BEAT 1 OF 3', 'accent': '#be123c', 'badge': 'MAHOGANY HIDEOUT · Lv 74',
            'title': 'Admin Aliana',
            'subtitle': 'Mahogany Town · Team Flare Raid',
            'portraits': ['aliana'],
            'story': (
                (
                    'Team Flare has taken over the hideout beneath Mahogany Town. Aliana is the first Admin you’ll face. She has '
                    'Mightyena and two Dragons, Druddigon and Salamence, up to Lv 72.'
                )
            ),
            'bullets': [
                ('Dragon-Heavy Trio:', 'Fairy and Ice coverage tears straight through Mightyena, Druddigon, and Salamence!'),
            ],
            'trainer_ids': [1181],
            'tip': 'Use Ice Shard to get ahead of Salamence. Fairy moves also hit all three members of Aliana’s team for extra damage.',
        },
        {
            'zid': 1051, 'order': 20,
            'kind': 'KALOS CROSSOVER · BEAT 2 OF 3', 'accent': '#991b1b', 'badge': 'MAHOGANY HIDEOUT · Lv 74',
            'title': 'Scientist Xerosic',
            'subtitle': 'Mahogany Hideout · Chief Scientist',
            'portraits': ['xerosic'],
            'story': (
                (
                    'Xerosic is guarding Lysandre’s research deeper in the hideout. Prepare for Crobat’s Speed, Scizor’s priority '
                    'attacks and a Malamar that gets stronger each time it uses Superpower. His team reaches Lv 72.'
                )
            ),
            'bullets': [
                ('Watch Contrary Malamar:', 'Bug moves hit Malamar for 4× damage, Fire melts 4×-weak Scizor, and Electric/Rock shuts down Crobat.'),
            ],
            'trainer_ids': [1179],
            'tip': 'Keep a fast Fire attack for Scizor. Hit Malamar with a Bug or Fairy move before Contrary lets it build up boosts.',
        },
        {
            'zid': 1051, 'order': 30,
            'kind': 'KALOS CROSSOVER · BEAT 3 OF 3', 'accent': '#2563eb', 'badge': 'KALOS HERO CAMEO · Lv 74',
            'title': 'Calem',
            'subtitle': 'Kalos Ace · Johto Crossover Duel',
            'portraits': ['calem'],
            'story': (
                (
                    'Calem followed Team Flare here from Kalos. Before you go after Lysandre, he wants a battle. Both Talonflame '
                    'and Greninja are fast, so check your lead for this Lv 72 fight.'
                )
            ),
            'bullets': [
                ('Blistering Speed Duo:', 'Electric and Rock crush Talonflame; Fairy/Electric/Grass checks Greninja.'),
            ],
            'trainer_ids': [1180],
            'tip': 'A bulky Electric type can threaten both Talonflame and Greninja. Try Rotom-Wash, Zapdos or Magnezone.',
        },
        {
            'zid': 1053, 'order': 10,
            'kind': 'ICONIC SIDEQUEST DOSSIER · LAKE OF RAGE', 'accent': '#be123c', 'badge': 'LAKE OF RAGE & ROUTE 47 · Lv 80',
            'title': 'Proton & Zinnia',
            'subtitle': 'Lake of Rage & Embedded Tower',
            'portraits': ['proton', 'rocket'],
            'story': (
                (
                    'The radio signal at the Lake of Rage forces Magikarp to evolve early. That’s how the Shiny Red Gyarados (Lv '
                    '74) got here. Watch for Proton’s Lv 80 Poison team and entry hazards. Later, take Route 47 west from '
                    'Cianwood to meet Zinnia and learn where to find Rayquaza and Deoxys (both Lv 76).'
                )
            ),
            'bullets': [
                ('Rocket Executive Proton (Lv 80):', 'Toxic Debris Glimmora, fast Salazzle, and Crobat—Ground and Psychic sweep cleanly (watch for Glimmora’s Toxic Spikes!).'),
                ('Zinnia’s Embedded Tower Quest:', 'Bring Ice/Rock/Fairy answers for Lv 76 Rayquaza and Dark/Ghost/Bug priority for Lv 76 Deoxys on Route 47.'),
            ],
            'trainer_ids': [1207],
            'tip': 'Use a special Ground or Psychic attack against Glimmora. Physical hits can scatter Toxic Spikes through Toxic Debris.',
        },
        {
            'zid': 1055, 'order': 10,
            'kind': 'JOHTO FRIENDLY REMATCH · BLACKTHORN CITY', 'accent': '#db2777', 'badge': 'LATE JOHTO BENCHMARK · Lv 80',
            'title': 'Lyra Rematch',
            'subtitle': 'Late-Johto · Pre-Clair Rematch',
            'portraits': ['lyra'],
            'story': (
                (
                    'In Blackthorn City, Lyra wants a rematch. It’s the same Meganium, Azumarill and Togekiss you met earlier, '
                    'now at Lv 80. Try the team you plan to take into Clair’s Gym.'
                )
            ),
            'bullets': [
                ('Poison & Steel Dominance:', 'Just like your first duel, Steel and Poison sweepers still check all three members of Lyra’s team.'),
            ],
            'trainer_ids': [1251],
            'tip': 'If you’re using this fight to prepare for Clair, check how your team handles Azumarill’s priority before you head into the Gym.',
        },
    ],
    'ch-13': [
        {
            'zid': 1207, 'after_stage': '13.1', 'order': 20,
            'kind': 'TEAM FLARE FINALE · RADIO TOWER SUMMIT', 'accent': '#dc2626', 'badge': 'GOLDENROD RADIO TOWER · Lv 81 · 2 PHASES',
            'title': 'Boss Lysandre',
            'subtitle': 'Radio Tower · Two-Phase Climax',
            'portraits': ['lysandre'],
            'story': (
                (
                    'With seven Johto Badges, beat Bryony and climb to the top of Goldenrod Radio Tower. You’ll fight twice in a '
                    'row at Lv 80. Keep something in reserve for Yveltal after you get past Mienshao, Aegislash and Mega '
                    'Gyarados.'
                )
            ),
            'bullets': [
                ('Phase 1 (Mienshao, Aegislash, Mega Gyarados · Lv 78–81):', 'Electric and Fairy shred Gyarados and Mienshao; Fire or Ground breaks Aegislash.'),
                ('Phase 2 (Yveltal · Lv 81):', 'Dark/Flying legendary menace—Electric, Fairy, Ice, and Rock moves bring Yveltal down fast!'),
            ],
            'trainer_ids': [1235, 1236],
            'tip': (
                'Save an Electric attack for Yveltal. A Fairy type such as Togekiss or Gardevoir can help with both Mienshao '
                'and Mega Gyarados in the first fight.'
            ),
        },
        {
            'zid': 1207, 'after_stage': '13.2', 'order': 20,
            'kind': 'KALOS LEGEND · BELL TOWER COURTYARD', 'accent': '#7c3aed', 'badge': 'ECRUTEAK COURTYARD · Lv 87 · ETERNAL FLOETTE + FLOETTITE',
            'title': 'Wanderer AZ',
            'subtitle': '3,000-Year Eternal Flower Duel',
            'portraits': ['az'],
            'story': (
                (
                    'After the five Kimono Girls and Ho-Oh, look for AZ in the courtyard outside Bell Tower. He’s spent 3,000 '
                    'years searching for the Floette he brought back to life. Beat his Lv 87 sun team of Torkoal, Ceruledge and '
                    'Golurk to receive Eternal Flower Floette at Lv 90 along with Floettite.'
                )
            ),
            'bullets': [
                ('Drought Torkoal + Ceruledge + Golurk:', 'Water, Ground, and Rock moves sweep his entire squad (watch for Torkoal’s Drought weakening Water—override weather or hit with Earthquake!).'),
                ('One-of-a-Kind Reward:', 'Immediately unlocks the Lv 90 Eternal Flower Floette Gift & Floettite!'),
            ],
            'trainer_ids': [1262],
            'tip': (
                'Try leading with Garchomp, Landorus or Excadrill. Earthquake hits Torkoal and Ceruledge for extra damage and '
                'still works against Golurk.'
            ),
        },
        {
            'zid': 1221, 'order': 10,
            'kind': 'RIVAL MILESTONE #3 · JOHTO VICTORY ROAD 3F', 'accent': '#b91c1c', 'badge': 'RIVAL SHOWDOWN #3 · Lv 88',
            'title': 'Rival Silver #3',
            'subtitle': 'Victory Road · Final 6-Mon Test',
            'portraits': ['silver'],
            'story': (
                (
                    'Silver waits by the exit on 3F of Johto Victory Road with all six Pokémon. His ace is Lv 88 (one above your Lv 87 cap). Beat him and '
                    'your Edge EXP cap rises from 87 to 90 for the League.'
                )
            ),
            'bullets': [
                ('Silver’s Peak Team (Lv 85–88):', 'Full 6-Pokémon offensive machine (Weavile, Crobat, Magnezone, Gengar, Tyranitar, Feraligatr).'),
            ],
            'trainer_ids': [1260],
            'tip': (
                'Use priority against Weavile, Electric or Rock attacks against Crobat, Ground against Magnezone, and Fighting against Tyranitar. '
                'Watch out for Gengar’s coverage and keep Electric or Grass ready for Feraligatr.'
            ),
        },
        {
            'zid': 618, 'order': 10,
            'kind': 'ENDGAME CHAMPION EXPEDITION · SINJOH RUINS', 'accent': '#1e293b', 'badge': 'SINJOH RUINS MYSTRI STAGE · Lv 90 · AWAKENS ARCEUS',
            'title': 'Cynthia (Sinjoh)',
            'subtitle': 'Mystri Stage · Arceus Expedition',
            'portraits': ['cynthia'],
            'story': (
                (
                    'Take the warp from the Ruins of Alph to the Sinjoh Ruins. Cynthia’s team reaches Lv 90 here. Once you get '
                    'past Garchomp and the rest of her team, follow her to the Mystri Stage for the Arceus ritual.'
                )
            ),
            'bullets': [
                ('Upgraded Lv 90 Champion Core:', 'Roserade and Gastrodon join Spiritomb, Lucario, Milotic, and Garchomp—pack Grass for Gastrodon, Ice/Fairy for Garchomp, and Fire for Roserade/Lucario.'),
            ],
            'trainer_ids': [1261],
            'tip': 'Storm Drain turns Water attacks into a Special Attack boost for Gastrodon. A Grass move deals four times the usual damage instead.',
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
            'tip': (
                'At Lv 95, a single turn can decide the fight. Check which opponents outspeed your lead and keep a priority '
                'move for the ones you can’t outrun.'
            ),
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
            '2.4', 'Pokéstar Studios', 'Meet Dawn at Pokéstar Studios',
            'Visit Pokéstar Studios after the Gym for your film debut and a chance to pick up Partner Pikachu.',
            'POST-GYM STUDIO + CAMEO'
        ),
        (
            '2.5', 'Virbank City Harbor', 'Stop Team Plasma at the docks',
            'Once you’ve finished at the studio, go south to **Virbank Harbor**. You’ll run into Team Plasma at the docks.',
            'POST-GYM TEAM PLASMA'
        ),
        (
            '2.6', 'Route 20 Chase & Virbank Ferry', 'Catch the Grunt on Route 20',
            (
                'Follow the fleeing Grunt north onto **Route 20**, then double back to the southern pier in Virbank Harbor. '
                'Roxie’s dad will ferry you, Hugh and Roxie to **Castelia City**.'
            ),
            'HM01 CUT + FERRY'
        ),
    ],
    'ch-5': [
        (
            '5.4', 'Pokémon World Tournament (South Driftveil)', 'Enter the Driftveil Tournament',
            (
                'Walk south from Driftveil to the PWT arena. You’ll face Hugh again in the tournament. Win the bracket to '
                'unlock the PWT’s Battle Facility.'
            ),
            'POST-GYM TOURNAMENT'
        ),
        (
            '5.5', 'Plasma Frigate Harbor Raid #1', 'Board the Plasma Frigate',
            (
                'Join Hugh and Cheren aboard the **Plasma Frigate** in Driftveil Harbor. Get past the Grunts on deck to reach '
                'Sage Zinzolin on the bridge. Back on land, take the north exit from Driftveil to **Route 6**.'
            ),
            'PLASMA RAID #1'
        ),
    ],
    'ch-7': [
        (
            '7.4', 'Frozen Opelucid City', 'Cross the frozen plazas',
            'Kyurem’s ice blocks the streets of Opelucid. Work your way across the plazas toward the Gym courtyard.',
            'PLASMA SIEGE · BEAT 1'
        ),
        (
            '7.5', 'Opelucid Gym Courtyard', 'Face Zinzolin outside the Gym',
            'Heal your team before you step into the frozen square outside Opelucid Gym. Zinzolin is waiting there.',
            'PLASMA SIEGE · BEAT 2'
        ),
        (
            '7.6', 'East Opelucid Ambush', 'Follow the Shadow Triad',
            'The Shadow Triad has the DNA Splicers. After the chase, return to Undella Town to take the Marine Tube to Humilau.',
            'PLASMA SIEGE · BEAT 3'
        ),
    ],
    'ch-8': [
        (
            '8.3', 'Plasma Frigate Interior (Seaside Cave Cove)', 'Lower the frigate’s barrier',
            (
                'Board the **Plasma Frigate** and battle the Grunts in the cabins for the numeric password. Enter it to lower '
                'the barrier to the control bay. Be ready for a rematch with Zinzolin.'
            ),
            'PLASMA RAID #2 · BEAT 1'
        ),
        (
            '8.4', 'Plasma Frigate Upper Deck', 'Take on all three members of the Shadow Triad',
            (
                'On the upper deck, the Shadow Triad sends out a Liepard that stops Hugh in his tracks—his sister’s stolen '
                'Purrloin, evolved and conditioned after five years in Plasma’s hands. You’ll have to cut through all three '
                'Triad members while the frigate prepares to lift off for Giant Chasm.'
            ),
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
                'note': 'Battle both bandmates on the stage before challenging Roxie. Save Lt. Surge’s Pecha Berries for poison.'},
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
    'pryce':   {'gym': 'Mahogany Town Gym', 'tids': [1148, 1149, 1150, 1151, 1152]},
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
            'desc': (
                'Stop at Alder’s house after visiting Floccesy Ranch. He’ll pair you with his pupils Seymour and Cassie (Lv '
                '7–8). Set your starter here or in the header to see their teams.'
            ),
            'tids': [169, 170, 747, 748, 749, 750],
        },
        {
            'placement': 'area', 'zid': 0, 'after_stage': '1.5', 'order': 10, 'kind': 'KALOS CAMEO · BOUNDLESS EXCLUSIVE', 'accent': '#7c3aed',
            'title': 'Kalos Trio', 'gym_floor': 436,
            'sub': 'Trevor, Tierno & Shauna',
            'loc': 'Aspertia Trainers’ School',
            'reward': '🎁 Lumiose Galette and Oran Berry',
            'desc': (
                'Trevor’s Inkay uses Reflect. Try a special attack. Purrloin gets Snarl at Lv 11, one level above the Normal training suggestion. Watch which move Tierno’s Spinda can copy. '
                'Shauna’s starter depends on yours. Save a healthy answer for the last fight to earn the Oran Berry and Lumiose Galette.'
            ),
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
            'desc': (
                'Look for three Workers on the catwalks in the inner yard of Virbank Complex. Once you’ve beaten all three, '
                'the Foreman gives you TM94 Rock Smash (60 BP).'
            ),
            'tids': [203],
        },
        {
            'placement': 'area', 'zid': 457, 'kind': 'DUNGEON SIDEQUEST (2/3)', 'accent': '#d97706',
            'title': 'Worker Mitchell',
            'sub': 'Foreman’s Challenge · Worker 2 of 3',
            'loc': 'Virbank Complex Inner',
            'reward': '👷 Worker 2/3 toward TM94 Rock Smash',
            'desc': (
                'Mitchell patrols the catwalks in the inner yard. If the Foreman still won’t give you the TM after this '
                'fight, check whether you’ve beaten Isaac and Nathan.'
            ),
            'tids': [204],
        },
        {
            'placement': 'area', 'zid': 457, 'kind': 'DUNGEON SIDEQUEST (3/3)', 'accent': '#d97706',
            'title': 'Worker Nathan',
            'sub': 'Foreman’s Challenge · Worker 3 of 3',
            'loc': 'Virbank Complex Inner',
            'reward': '🎁 TM94 Rock Smash (60 BP) from Foreman',
            'desc': (
                'If Nathan was your last Worker, go back to the Foreman for TM94 Rock Smash. It gives you a Fighting attack '
                'for the next stretch of the game.'
            ),
            'tids': [205],
        },
        {
            'placement': 'pre_gym', 'zid': 448, 'kind': 'KANTO CAMEO · BOUNDLESS EXCLUSIVE', 'accent': '#eab308',
            'title': 'Lt. Surge', 'gym_floor': 455,
            'sub': 'Kanto’s Lightning American',
            'loc': 'Virbank Gym Lobby',
            'reward': '🎁 3× Pecha Berry',
            'desc': (
                '“Whoa! Lights, amps, the works! The name’s Lt. Surge!” Look by the amps in Virbank Gym. Beat Lt. Surge’s '
                'Voltorb and Pikachu (Lv 16) for three Pecha Berries. Save them for poison in Roxie’s Gym.'
            ),
            'tids': [822],
        },
        {
            'placement': 'post_gym', 'after_stage': '2.4', 'zid': 448, 'order': 20, 'kind': 'SINNOH CAMEO · BOUNDLESS EXCLUSIVE', 'accent': '#ec4899',
            'title': 'Dawn',
            'sub': 'Sinnoh Coordinator & Traveler',
            'loc': 'Pokéstar Studios Plaza',
            'reward': '🎁 Belle Costume & Rock Star Costume',
            'desc': (
                '“Hi! I’m Dawn, from Twinleaf Town in Sinnoh!” After Virbank Gym, meet Dawn at Pokéstar Studios. Beat her Lv '
                '21 team of Pachirisu, Quilava and Taillow to unlock the Belle and Rock Star costumes for Partner Pikachu.'
            ),
            'tids': [867],
        },
        {
            'placement': 'post_gym', 'after_stage': '2.5', 'zid': 448, 'order': 10, 'kind': 'POST-GYM 2 · TEAM PLASMA', 'accent': '#1e293b',
            'title': 'Harbor Ambush',
            'sub': 'Neo Team Plasma Docks Raid',
            'loc': 'Virbank City Harbor',
            'reward': '🎁 HM01 Cut · Chases Team Plasma to Route 20',
            'desc': (
                'Go back to Virbank Harbor after filming. Help Roxie and Hugh fight off the Grunt with Sentret and Toedscool '
                '(Lv 17). You’ll get HM01 Cut before the chase continues on Route 20.'
            ),
            'tids': [690],
        },
        {
            'placement': 'post_gym', 'after_stage': '2.6', 'zid': 448, 'order': 10, 'kind': 'POST-GYM 2 · ROUTE 20 CHASE', 'accent': '#15803d',
            'title': 'Route 20 Chase',
            'sub': 'Cornering the Fleeing Plasma Grunt',
            'loc': 'Route 20 · North of Virbank',
            'reward': '🔓 Unlocks Castelia City Ferry at Virbank Docks',
            'desc': (
                'Hugh helps you corner the Grunt on Route 20. After you beat Purrloin and Darumaka (Lv 18), head back to the '
                'docks for the ferry to Castelia.'
            ),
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
            'desc': (
                'Take the elevator up inside Battle Company. Beat Clemens, Warren and Neil (Lv 20) on the upper floors, then '
                'collect the Exp. Share from the CEO.'
            ),
            'tids': [501, 502, 503],
        },
        {
            'placement': 'area', 'zid': 32, 'after_stage': '3.1', 'order': 20, 'kind': 'CITY SIDEQUEST · GAME FREAK HQ', 'accent': '#0f766e',
            'title': 'GAME FREAK HQ',
            'sub': 'Early Sparring · Morimoto & Nishino',
            'loc': 'Castelia GAME FREAK 22F',
            'reward': '💰 Bonus EXP & Prize Money',
            'desc': (
                'For two optional fights before the sewers, take the elevator to 22F of Castelia’s GAME FREAK Building. '
                'Morimoto and Nishino both have Lv 21 teams.'
            ),
            'tids': [592, 357],
        },
        {
            'placement': 'post_gym', 'zid': 32, 'order': 10, 'kind': 'POST-GYM 3 · MEGA STONE CAMEO', 'accent': '#eab308',
            'title': 'Pokéfan Pippa',
            'sub': 'Pikachunite G Showdown',
            'loc': 'Castelia GAME FREAK Building',
            'reward': '💎 Pikachunite G',
            'desc': (
                'Return to the GAME FREAK Building with the Insect Badge. Beat Pokéfan Pippa’s Drifloon, Morpeko and Pikachu '
                '(Lv 28) for **Pikachunite G**.'
            ),
            'tids': [827],
        },
    ],
    'ch-4': [
        {
            'placement': 'area', 'zid': 585, 'order': 20, 'kind': 'KALOS CAMEO · MEGA STONE!', 'accent': '#db2777',
            'title': 'Valerie',
            'sub': 'Kalos’s Fairy-Type Designer',
            'loc': 'Nimbasa Old Gym',
            'reward': '💎 Mawilite + TM96 Misty Terrain',
            'desc': (
                '**Valerie** is visiting the old Gym in Nimbasa’s Amusement Park. Her Lv 28 team includes Oddish, Sylveon and '
                'Mawile. You’ll get **Mawilite** and **TM96 Misty Terrain** for winning.'
            ),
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
            'placement': 'area', 'zid': 64, 'order': 40, 'kind': 'NIMBASA AMUSEMENT PARK', 'accent': '#475569',
            'title': 'Amusement Park',
            'sub': 'Neo Plasma & Ferris Wheel',
            'loc': 'Nimbasa Amusement Park',
            'reward': '💰 Extra EXP Before Elesa',
            'desc': (
                'For some practice before Elesa, head to the Ferris Wheel. Rich Boy Rolan and Lady Colette have Lv 26–27 '
                'teams. The nearby Plasma Grunts are a little stronger at Lv 28.'
            ),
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
            'desc': 'Before you cross Driftveil Drawbridge, look for Charles on Route 5. He’ll introduce you to Rotation and Triple Battles.',
            'tids': [339, 340],
        },
        {
            'placement': 'post_gym', 'after_stage': '5.5', 'zid': 96, 'order': 10, 'kind': 'POST-GYM 5 · PLASMA HARBOR RAID #1', 'accent': '#1e293b',
            'title': 'Plasma Frigate Raid',
            'sub': 'Driftveil Pier Deck Grunts',
            'loc': 'Driftveil South Harbor',
            'reward': '🔓 Opens Route 6 & HM03 Surf',
            'desc': (
                'After the PWT, go to the south pier and board the **Plasma Frigate**. Fight the first two Lv 35 Grunts on '
                'your own. Hugh joins you against the next pair, then the Shadow Triad sends you back to shore.'
            ),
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
            'desc': (
                '“Pardon me, I was just testing my weather sensor. I’m Clemont!” Beat Clemont at the Weather Institute to get '
                'the **Ph.D. Costume**. His Lv 35 team includes Emolga, Quilladin and Heliolisk.'
            ),
            'tids': [868],
        },
        {
            'placement': 'area', 'zid': 107, 'kind': 'KALOS CAMEO · BOUNDLESS EXCLUSIVE', 'accent': '#dc2626',
            'title': 'Korrina',
            'sub': 'Shalour City’s Fighting Successor',
            'loc': 'Mistralton City Runway',
            'reward': '🎁 Libre Costume',
            'desc': (
                'Look for Korrina on roller skates in Mistralton City. Win against Hawlucha, Pangoro and Hakamo-o (Lv 39) for '
                'the **Libre Costume**.'
            ),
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
            'desc': (
                'After the fight with Hugh, walk down to the Undella waterfront. **Misty** gives you **Gyaradosite** if you '
                'beat her Politoed, Primarina and Gyarados (Lv 45).'
            ),
            'tids': [856],
        },
        {
            'placement': 'post_gym', 'zid': 120, 'after_stage': '7.4', 'order': 10, 'kind': 'OPELUCID DEEP FREEZE · BEAT 1 OF 3', 'accent': '#1e293b',
            'title': 'Frozen Opelucid',
            'sub': 'Neo Team Plasma Vanguard',
            'loc': 'Opelucid City Frozen Plaza',
            'reward': '🔓 Clears Path to Sage Zinzolin',
            'desc': (
                'Once Kyurem freezes Opelucid, three groups of Plasma Grunts block the way to Zinzolin. Expect Lv 47–48 '
                'opponents as you cross the ice.'
            ),
            'tids': [585, 586, 587],
        },
    ],
    'ch-8': [
        {
            'placement': 'area', 'zid': 350, 'kind': 'KALOS CHAMPION CAMEO · MEGA STONE!', 'accent': '#a855f7',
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
            'desc': (
                'When the ice melts, fly back to Opelucid before the League. **Leon** has five Pokémon up to Lv 60, including '
                'Dragapult and Charizard. Win for **Charizardite G**.'
            ),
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
            'desc': (
                'Once you’ve cleared the Dreamyard and picked up Lv 5 Cosmog at Juniper’s Lab, two **Aether Foundation '
                'Employees** arrive to take it. Beat both Lv 67 teams before you follow Lusamine to P2 Laboratory.'
            ),
            'tids': [846, 847],
        },
        {
            'placement': 'area', 'zid': 152, 'order': 10, 'kind': 'ALOLA POSTGAME ARC · BEAT 2A OF 5', 'accent': '#9333ea',
            'title': 'Plumeria',
            'sub': 'Team Skull’s Poison Admin',
            'loc': 'Dreamyard Ruins',
            'reward': '🔓 Opens Path to Boss Guzma',
            'desc': (
                'Follow Gladion’s lead east to the Dreamyard. Team Skull’s “Big Sister” **Plumeria** has Muk, Toxapex and '
                'Salazzle at Lv 66. Bring Ground and Psychic moves.'
            ),
            'tids': [845],
        },
        {
            'placement': 'area', 'zid': 152, 'order': 20, 'kind': 'ALOLA POSTGAME ARC · BEAT 2B OF 5', 'accent': '#475569',
            'title': 'Boss Guzma',
            'sub': 'Team Skull’s Destruction Leader',
            'loc': 'Dreamyard Central Ruins',
            'reward': '🔓 Clears Dreamyard → Claim Cosmog at Nuvema Lab',
            'desc': (
                '**Guzma** is just past Plumeria with Ariados, Masquerain and Golisopod (Lv 66). Watch for First Impression '
                'on the turn Golisopod comes in. Rock attacks work well against all three.'
            ),
            'tids': [844],
        },
        {
            'placement': 'area', 'zid': 113, 'order': 10, 'kind': 'UNOVA POSTGAME · MEGA STONE CAMEO', 'accent': '#0891b2',
            'title': 'Brycen',
            'sub': 'Former Icirrus Ice Leader',
            'loc': 'Icirrus City Gym',
            'reward': '💎 Crabominite',
            'desc': (
                'Return to the old Gym in Icirrus City for **Crabominite**. You’ll need to beat **Brycen** and his Lv 64 Ice '
                'team of Avalugg, Cryogonal, Mamoswine, Crabominable and Beartic.'
            ),
            'tids': [855],
        },
        {
            'placement': 'area', 'zid': 387, 'order': 10, 'kind': 'SINNOH CAMEO · ROUTE 18', 'accent': '#0284c7',
            'title': 'Crasher Wake',
            'sub': 'Pastoria’s Masked Water Crusher',
            'loc': 'Route 18 Coastline',
            'reward': '💰 High-EXP Water Benchmark',
            'desc': (
                'Surf along the cliffs on Route 18 to find **Crasher Wake**. His Pelipper starts the rain for Floatzel, '
                'Ludicolo, Quagsire and Swampert. His team reaches Lv 72.'
            ),
            'tids': [832],
        },
        {
            'placement': 'area', 'zid': 508, 'order': 10, 'kind': 'SINNOH MULTIVERSE ARC · BEAT 1 OF 2', 'accent': '#4f46e5',
            'title': 'Team Galactic',
            'sub': 'Castelia Pier Vanguard Squad',
            'loc': 'Castelia Harbor & Subway',
            'reward': '🔓 Leads Looker to the Distortion World',
            'desc': (
                'Deal with the three **Team Galactic Grunts** scouting for Cyrus (Lv 64–66) before taking the Brown Line to '
                'Anville Town for the Distortion World.'
            ),
            'tids': [829, 830, 831],
        },
        {
            'placement': 'area', 'zid': 584, 'order': 5, 'kind': 'CASTELIA POSTGAME · GAME FREAK HQ', 'accent': '#0f766e',
            'title': 'Morimoto & Nishino',
            'sub': 'GAME FREAK Postgame Rematch',
            'loc': 'Castelia GAME FREAK 22F',
            'reward': '💰 Daily High-EXP Postgame Rematches',
            'desc': (
                'After the Hall of Fame, take the elevator back up to GAME FREAK in Castelia. **Morimoto** and **Nishino** '
                'now bring five Pokémon each, up to Lv 67.'
            ),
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
            'desc': (
                'You can meet **Charlotte** as soon as you land in Olivine, but her Bellossom and Volcarona are Lv 77. Come '
                'back around Lv 72 or bring a fast Rock attacker for Volcarona.'
            ),
            'tids': [1044],
        },
        {
            'placement': 'area', 'zid': 1044, 'order': 10, 'kind': 'JOHTO ACT I · ECRUTEAK DANCE THEATER', 'accent': '#9333ea',
            'title': 'Rocket Intruder',
            'sub': 'Ecruteak Dance Theater Ambush',
            'loc': 'Ecruteak Dance Theater',
            'reward': '🔓 Clears Dance Theater (Return in Ch. 13 for Kimono Girls)',
            'desc': (
                'At Ecruteak’s Dance Theater, a **Team Rocket Grunt** has taken the stage with Ludicolo, Hitmontop and '
                'Weezing (Lv 75). Once you’ve cleared the stage, you can leave the Bell Tower ritual for Chapter 13.'
            ),
            'tids': [1073],
        },
    ],
    'ch-12': [
        {
            'placement': 'area', 'zid': 1109, 'order': 20, 'kind': 'SPROUT TOWER APEX · VIOLET CITY', 'accent': '#059669',
            'title': 'Elder Li',
            'sub': 'Master of Sprout Tower Summit',
            'loc': 'Violet City · Sprout Tower',
            'reward': '🔓 Clears Sprout Tower Challenge',
            'desc': (
                'Climb Sprout Tower in Violet City before you visit Falkner’s Gym. At the top, **Elder Li** battles you with '
                'Noctowl, Tangrowth and Victreebel (Lv 64).'
            ),
            'tids': [1081],
        },
        {
            'placement': 'area', 'zid': 1123, 'order': 10, 'kind': 'AZALEA TOWN · SLOWPOKE WELL', 'accent': '#be123c',
            'title': 'Scientist Mable',
            'sub': 'Team Flare’s Slowpoke Well Raid',
            'loc': 'Azalea Slowpoke Well',
            'reward': '🔓 Frees Azalea’s Slowpoke & Opens Bugsy’s Gym',
            'desc': (
                'Head down Slowpoke Well in Azalea Town to find **Mable**. Bring Ground moves for Metagross and Klefki and a '
                'Fighting move for Houndoom. Her team reaches Lv 68.'
            ),
            'tids': [1112],
        },
        {
            'placement': 'area', 'zid': 1040, 'after_boss': 'whitney', 'order': 20, 'kind': 'GOLDENROD UNDERGROUND · TEAM FLARE', 'accent': '#991b1b',
            'title': 'Scientist Bryony',
            'sub': 'Team Flare’s Underground Plot',
            'loc': 'Goldenrod Underground',
            'reward': '🔓 Exposes Team Flare’s Radio Tower Plot',
            'desc': (
                'Look for **Bryony** underground in Goldenrod. She has Liepard, Kingambit and Manectric (Lv 69–71). Remember '
                'the lineup for your rematch at the Radio Tower.'
            ),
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
            'desc': (
                'Once you have seven Johto Badges, climb Goldenrod Radio Tower. **Bryony** has trained Liepard, Kingambit and '
                'Manectric to Lv 78–79. Collect **HM07 Waterfall** after the fight and keep climbing to reach Lysandre.'
            ),
            'tids': [1225],
        },
        {
            'placement': 'area', 'zid': 1207, 'after_stage': '13.2', 'order': 10, 'kind': 'BELL TOWER RITUAL · 5-STAGE GAUNTLET', 'accent': '#9333ea',
            'title': 'Kimono Girls',
            'sub': '5-Stage Eeveelution Gauntlet',
            'loc': 'Ecruteak Dance Theater',
            'reward': '🔥 Summons Ho-Oh (Lv 87) Atop Bell Tower',
            'desc': (
                'Go back to Ecruteak’s Dance Theater after the Radio Tower. You’ll face **five Kimono Girls** in a row. Check '
                'the teams for Zuki, Naoko, Miki, Sayo and Kuni before you start. Their Pokémon range from Lv 83 to 88.'
            ),
            'tids': [1271, 1267, 1270, 1268, 1269],
        },
        {
            'placement': 'area', 'zid': 1207, 'meta_zid': 1224, 'after_stage': '13.3', 'order': 10, 'kind': 'MT. MORTAR WATERFALL DEPTHS', 'accent': '#ea580c',
            'title': 'Karate King Kiyo',
            'sub': 'Mt. Mortar Waterfall Master',
            'loc': 'Mt. Mortar Inner Cavern',
            'reward': '🎁 Lv 19 Gift Tyrogue',
            'desc': (
                'Use **HM07 Waterfall** from the Radio Tower to reach **Karate King Kiyo** deep in Mt. Mortar. Beat '
                'Hitmonlee, Gallade and Annihilape (Lv 70–72) for a **Lv 19 Tyrogue**.'
            ),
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
        'signature': (
            'Each Work Up raises both attacking stats by one stage. Put pressure on Cheren early with a Fighting move. '
            'On Challenge, keep a special attacker for Stufful’s Fluffy and plan for Lillipup’s Retaliate after a knockout.'
        ),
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
        'signature': (
            'Sticky Web slows your team and Sleep Powder can cost you another turn. Give your lead Safety Goggles. When '
            'Mega Scizor comes out, remember that Technician boosts Bullet Punch and its priority lets it strike first.'
        ),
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
        'signature': (
            'A Ground type can stop Volt Switch, even on Electric Terrain. Have a second move ready for Flying types and '
            'Mega Eelektross. Levitate lets it dodge Ground attacks.'
        ),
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
        'signature': (
            'On Challenge, both Talonflame and Kilowattrel can set Tailwind. Avoid Intimidate against Competitive '
            'Kilowattrel and Defiant Braviary. Count down Tailwind and save Ice or Steel for '
            'Mega Altaria. Pixilate turns its Normal moves into Fairy attacks.'
        ),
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
            'Don’t let his easygoing surfer demeanor fool you: once Rain hits his lily-pad arena, Pelipper’s Drizzle powers up Swift Swim Barraskewda '
            '(joined by Kingdra on Challenge), Mega Starmie, and his Lv 52 Water Absorb Jellicent—testing whether your team is ready to board the '
            'Plasma Frigate and march on the Pokémon League.'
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
        'signature': (
            'Check for an Air Balloon before using Earthquake. A damaging move will pop it, but Magnet Rise can still '
            'keep a Steel type off the ground. Watch for Volt Switch as you change attackers.'
        ),
    },
    'ghetsis': {
        'epithet': 'Mastermind of Neo Team Plasma',
        'region': 'Unova · Giant Chasm Inner Cave',
        'specialty': ['Dark', 'Dragon'],
        'quote': '“You dare stand in the way of my destiny AGAIN?! Freeze along with the rest of Unova!”',
        'bio': (
            'Driven to cold fury after N and the previous hero shattered his first conspiracy two years ago, Ghetsis dropped all pretense of Pokémon liberation and rebuilt '
            'Neo Team Plasma as an outright military force wielding Kyurem’s glacial power. Cornered inside Giant Chasm after you defeat fused Black/White Kyurem, '
            'Ghetsis unleashes his ruthless villain squad led by Contrary Mega Malamar.'
        ),
        'signature': (
            'Contrary raises Mega Malamar’s Attack and Defense each time it uses Superpower. A Bug attack hits for four '
            'times the usual damage. If Malamar has already built up boosts, use Haze.'
        ),
    },
    'shauntal': {
        'epithet': 'Ghostly Novelist of the Elite Four',
        'region': 'Unova League · Ghost Chamber',
        'specialty': ['Ghost'],
        'quote': '“Every battle is a gripping chapter—let me record the tale of how you face my spirits!”',
        'bio': (
            'An imaginative author who weaves real Trainers’ battles into bestselling gothic novels, Shauntal greets challengers amidst floating spectral flames. '
            'Her Ghost-type squad punishes careless physical attackers with Will-O-Wisp burns, Focus Sash reversals, and blazing Special Attack from Sheer Force Mega Chandelure.'
        ),
        'signature': (
            'Mega Chandelure’s Sheer Force boosts Fire Blast, Shadow Ball and Energy Ball by 30%. Switch to a Dark, '
            'Water or Ground attacker if you can. A special attacker won’t lose power to a burn.'
        ),
    },
    'grimsley': {
        'epithet': 'Unova’s High-Stakes Gambler',
        'region': 'Unova League · Dark Chamber',
        'specialty': ['Dark'],
        'quote': '“Life is a serious battle, and you have to use the tools you’re given. Let’s see your hand!”',
        'bio': (
            'Scion of a fallen noble family who turned to high-stakes philosophy, Grimsley treats every turn of battle like a calculated wager. '
            'His Dark-type lineup stacks Knock Off item disruption, priority Sucker Punch mind games (on Challenge), and Moxie / Supreme Overlord sweepers that snowball the instant you drop a slot.'
        ),
        'signature': (
            'Knock Off can strip the item from your switch-in. Send in a Fighting or Fairy type that can manage without '
            'it. If you expect Sucker Punch, use a status move and let it miss.'
        ),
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
        'signature': (
            'Marshal carries Rock moves for Flying types. A bulky Psychic or Fairy type is a safer switch, and a Ghost '
            'can come in on Fighting moves. Break Sturdy with a little damage before you go for the knockout.'
        ),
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
        'signature': (
            'Iris has Steel, Fire and Rock coverage for the Pokémon you’d usually bring against Dragons. Check the moves '
            'before switching in a Fairy type. Keep an Ice priority move and a way to clear hazards in reserve.'
        ),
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
        'signature': (
            'Chuck’s Lv 66 team hits hard on the physical side. Check for coverage against Flying types before switching '
            'one into a Fighting move.'
        ),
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
        'signature': (
            'Mega Steelix has enormous Defense at Lv 69. Try a special Fire, Water or Ground attack before it can hit '
            'back with a Sheer Force boost.'
        ),
    },
    'morty': {
        'epithet': 'Mystic Seer of Ecruteak’s Towers',
        'region': 'Johto · Ecruteak City Gym (Act I)',
        'specialty': ['Ghost'],
        'quote': '“I have trained my whole life to witness the rainbow bird… Show me the future your Pokémon can carve!”',
        'bio': (
            'Keeper of Ecruteak City’s sacred legends of Ho-Oh and the Burned Tower, Morty possesses quiet clairvoyance and razor-sharp Ghost tactics. '
            'Defeating his high-Speed Ghost lineup (featuring Shadow Tag Mega Gengar pressure and status traps) unlocks both non-linear Act II branches across Johto.'
        ),
        'signature': (
            'Morty’s Mega Gengar is fast even at the Lv 70 cap. Try Sucker Punch if you expect an attack or Pursuit if '
            'you expect a switch. A Normal type can come in on Ghost moves.'
        ),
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
        'signature': (
            'No Guard means Mega Pidgeot’s Hurricane won’t miss. A sturdy Electric, Rock or Steel type can take the hit '
            'and give you a chance to respond.'
        ),
    },
    'bugsy': {
        'epithet': 'Bug Encyclopedia of Azalea',
        'region': 'Johto · Azalea Town Gym (Act II West)',
        'specialty': ['Bug'],
        'quote': '“My research into Bug-types never stops—let’s test every synergy I’ve uncovered!”',
        'bio': (
            'Though still young, Azalea Town’s prodigy researcher knows every nuance of Bug-type momentum, pivot chains, and setup combos. '
            'His Mega Heracross punishes slow switch-ins with Skill Link multi-hits. Save a Fire move for Choice Band Scizor.'
        ),
        'signature': (
            'Use Stealth Rock early. Every time Bugsy uses U-turn, the Pokémon coming in takes damage. Fire, Flying and '
            'Rock attacks work well against most of his team.'
        ),
    },
    'whitney': {
        'epithet': 'Goldenrod’s Terrifying Star',
        'region': 'Johto · Goldenrod City Gym (Act II West)',
        'specialty': ['Normal'],
        'quote': '“Everyone’s into Pokémon, so I got into it too! Just try stopping my unstoppable Normal-type squad!”',
        'bio': (
            'Infamous across Pokémon history for traumatizing challengers with Miltank’s Rollout and Attract, Goldenrod’s bubbly powerhouse returns at Lv 78 '
            'with a thoroughly modernized Normal-type squad—stacking Scrappy Mega Lopunny wallbreaking, recovery, and bulky disruptors that hit far harder than their cute looks suggest.'
        ),
        'signature': (
            'Try a Fighting attack or let a Rocky Helmet wear down Whitney’s contact attackers. Check for Scrappy before '
            'switching in a Ghost. It lets Normal and Fighting moves hit you.'
        ),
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
        'signature': (
            'Change the weather before Pryce sets Aurora Veil. If the veil is already up, Brick Break or Psychic Fangs '
            'will remove it. Follow up with Fire, Fighting or Steel attacks.'
        ),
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
        'signature': (
            'A Fairy type can switch into a Dragon move for free. Keep a Steel type nearby to cover it, and save Ice '
            'priority for a faster Dragon. Kingdra takes neutral damage from Ice.'
        ),
    },
    'will': {
        'epithet': 'Masked Psychic of Indigo Plateau',
        'region': 'Johto League · Room #1',
        'specialty': ['Psychic'],
        'quote': '“I have trained all around the world to sharpen my Psychic craft. Losing is not an option!”',
        'bio': (
            'Opening the Johto Elite Four gauntlet at Lv 87–89, the enigmatic masked Psychic Will wields Stealth Rock Reflect Bronzong, Magic Bounce Xatu, '
            'Speed Boost Focus Sash Espathra, Life Orb Latios, and Mega Slowbro to punish anyone who enters Indigo Plateau without Dark or U-turn pressure.'
        ),
        'signature': (
            'Bronzong sets Stealth Rock and Reflect for Speed Boost Espathra and Life Orb Latios. A Dark type gives '
            'you a safe switch into Psychic moves, and U-turn lets you pick a better matchup against Mega Slowbro.'
        ),
    },
    'koga': {
        'epithet': 'Master Ninja of Indigo Plateau',
        'region': 'Johto League · Room #2',
        'specialty': ['Poison'],
        'quote': '“Fwahahaha! Prepare to experience the despair of my Poison techniques and shadow traps!”',
        'bio': (
            'Having passed Fuchsia City’s Gym to his daughter Janine, master shinobi Koga ascended to the Indigo Elite Four with lethal Poison-type discipline. '
            'At Lv 87–89, his squad mixes Toxic/hazard pressure, blistering Speed, and brutal Steel-covered Poison attackers.'
        ),
        'signature': (
            'Koga’s team wears you down with poison and entry hazards. Bring a Steel type to take Poison attacks and keep '
            'a Ground or Psychic move ready for his attackers.'
        ),
    },
    'bruno': {
        'epithet': 'Iron-Willed Brawler of Indigo',
        'region': 'Johto League · Room #3',
        'specialty': ['Fighting'],
        'quote': '“Through rigorous training, people and Pokémon can become stronger without limit! Hoo hah!”',
        'bio': (
            'A towering martial artist who trains alongside his Fighting-types in mountain wilderness, Bruno tests pure physical endurance at Lv 88–90. '
            'Every bruiser on his team hits like a freight train and packs Rock/Dark/Ice coverage to punish frail Fairy, Psychic, and Flying counters.'
        ),
        'signature': (
            'Bruno relies on physical attacks. Use Intimidate or Will-O-Wisp early. A bulky Fairy type can stay in '
            'against Fighting moves, while a Ghost can switch into one without taking damage.'
        ),
    },
    'karen': {
        'epithet': 'Dark-Type Visionary of Indigo',
        'region': 'Johto League · Room #4',
        'specialty': ['Dark'],
        'quote': '“Strong Pokémon. Weak Pokémon. That is only the selfish perception of people. Truly skilled Trainers win with their favorites.”',
        'bio': (
            'Beloved for her iconic philosophy of winning with the Pokémon you love, Karen is the final gatekeeper before Champion Lance at Lv 88–90. '
            'Her Dark-type ensemble blends nasty status disruption, priority Sucker Punch, and ferocious Mega Dark sweepers.'
        ),
        'signature': (
            'Use Fairy and Fighting moves against Karen’s Dark types. Keep enough HP to survive a priority hit and a way '
            'to handle status before her Mega comes out.'
        ),
    },
    'lance': {
        'epithet': 'Dragon Champion of Kanto & Johto',
        'region': 'Indigo Plateau · Champion’s Hall',
        'specialty': ['Dragon', 'Flying'],
        'quote': '“There is no need for words now—we will battle to determine who is the stronger of the two of us!”',
        'bio': (
            'Born of Blackthorn’s Dragon clan, sworn protector of justice across Kanto and Johto, and victor alongside you against villain plots, Champion Lance '
            'stands at the summit of Indigo Plateau at up to Lv 91. His iconic Dragon armada features Mega Gyarados, Spikes Garchomp, Baxcalibur, Choice Band Roaring Moon, Salamence, and Heavy-Duty Boots Multiscale Dragonite.'
        ),
        'signature': 'Indigo Dragon Armada + Mega Gyarados & Boots Dragonite (Lv 91) — Stealth Rock chips Mega Gyarados and Baxcalibur; multi-hit Ice or priority breaks Dragonite’s Multiscale through Boots.',
    },
    'red': {
        'epithet': 'Silent Legend of Mt. Silver',
        'region': 'Mt. Silver · Blizzard-Swept Peak (Final Boss)',
        'specialty': ['Champion', 'All-Type'],
        'quote': '“. . . . . .”',
        'bio': (
            'Three years after toppling Team Rocket and conquering Kanto’s Pokémon League as a ten-year-old prodigy, Red ascended the frozen summit of Mt. Silver '
            'to train in utter silence far above the world. At up to Lv 96—the pinnacle encounter of Boundless Black 2 Redux—his legendary Kanto dream team (Light Ball Pikachu, '
            'Mewtwo, Snorlax, Venusaur, Blastoise, and Mega Charizard Y) demands every ounce of strategy you mastered across both regions.'
        ),
        'signature': (
            'Red’s ace reaches Lv 96 under the Lv 95 cap. Check which Pokémon can switch into Mega Charizard Y after it brings out the sun. '
            'On Challenge, plan around max IVs and 508 EVs per Pokémon.'
        ),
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
            'zid': 90427, 'after_stage': '10.3', 'order': 5,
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




