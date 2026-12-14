# Boundless Black 2 Redux — Milestones, Difficulty Modes, Boss Rosters & Gym Briefings

> Auto-generated from `trainers_unova.json` (116), `trainers_johto.json` (22), `trainers_routes.json` (1001 route/dungeon/Plasma/Johto trainers = **1,138 / 1,138 active trainers**), `curriculum.json` (62 granular Law 2 counterplay milestones), and `dialogue_hints.json` (19 Law 2 Gym Guide & League briefings).

## 1. Difficulty Mode Scaling (Easy / Normal / Challenge)

- **Easy Mode:** Level Caps **OFF** (`Hook_Difficulty_GetLevelCap` returns `0`), Shift/Set choice unlocked, **Bag items allowed in battle**, B2W2 dynamic `-1..-5` enemy level scaling (with recalculated stats), and Normal boss rosters (`0` EVs, selective held items).
- **Normal Mode:** Full-game **Edge EXP Level Caps ON** (Unova `13→62` through Johto `66→90` & Mt. Silver Red `95`), **Forced Set** (Battle Style hidden in Options), **Native No Bag Items in Trainer Battles** (BW2 native `client->noItemFlag` on human player clients; Wild battles allow Poké Balls), brisk Law 11 route pacing (`2.53` avg mons & `9.2%` items overall — Unova `2.57`/`8.2%`, Johto `2.42`/`12.4%`, `0` 6-mon route teams), and focused Normal boss progression (`3→4→4→5→5→5→5→6` Gyms, `5`-mon E4 R1, `0` EVs across all 18 Normal counterparts incl. Normal Iris R1 `22` / R2 `25` IVs, selective tactical items).
- **Challenge Mode:** Full-game **Edge EXP Level Caps ON** (Unova `13→62` through Johto `66→90` & Mt. Silver Red `95`), **Forced Set** (Battle Style hidden in Options), **Native No Bag Items in Trainer Battles** (BW2 native `client->noItemFlag` enabled strictly on human player clients `clientType == 0` in Trainer battles; AI clients untouched; Wild battles still allow Poké Balls), B2W2 `+1..+5` enemy level scaling with recalculated stats (all 18 boss headers share `aiFlags = 0x07` Basic+CheckBadMove+Expert + Cascade White AI), and all **18/18 dedicated Challenge bosses (`tr_764..781`)** upgraded with `+1` synergy slot on 11 first-clear fights (`4→5→5→6→6→6→6→6` Gyms, `6`-mon E4 R1), full competitive held items, distinct Challenge-exclusive roster/Mega threats, and strictly escalated **31 IVs + 508 effective EVs** across all 18/18 Challenge bosses (**57/57 synced Nature/IV/EV overrides in `a/0/9/2[1272..1328]`**).

## 2. Law 2 Gym Guide & League Tactical Briefings (`a/0/0/3`)

- **Aspertia City Gym (Cheren):** *"Watch out for Cheren's Work Up strategy and his ace Lillipup! / Fighting moves, Intimidate, or status will shut down his setup fast! / Tip: Standard wild Pokémon are 5%+, with only ultra-rares at 4%!"*
- **Virbank City Gym (Roxie):** *"The Trainers here all use Poison-type Pokémon and Toxic Spikes! / Watch out for Speed Boost Whirlipede and Poison/Fire Koffing on Challenge! / Ground, Psychic, or Poison absorbers and Pecha Berries will carry you far!"*
- **Castelia City Gym (Burgh):** *"The theme of this Gym is cocoons! Climb inside to travel up the threads! / Burgh loves Sticky Web, Mega Scizor, and his Sharpness ace Leavanny--watch for Ribombee and Vivillon on Challenge! / Fire, Flying, Rock, or priority moves will tear straight through his web!"*
- **Nimbasa City Gym (Elesa):** *"Defeat the Trainers on the catwalk to reach the main stage! / Elesa chains Volt Switch under Electric Terrain with Pincurchin, Mega Eelektross, and Electric/Fire ace Zebstrika! / Ground types, Volt Absorb, or Grass and Rock coverage can break her rhythm!"*
- **Driftveil City Gym (Clay):** *"Gym Leader Clay rules Sandstorm with Ground-type powerhouses! / His Sand Rush Mega Excadrill is blazing fast--and watch for Seismitoad! / Water, Grass, Ice, Air Balloon, or a weather change can turn the tide! / Oh, and the floor lights up where you've walked to guide your way!"*
- **Mistralton City Gym (Skyla):** *"This Gym is a wind tunnel! Hide behind a wall whenever the propellers spin! / Skyla runs Tailwind speed control, Mega Altaria, and No Guard Swanna! / Electric, Rock, Ice, Trick Room, or priority moves can ground her fleet!"*
- **Opelucid City Gym (Drayden):** *"Climb onto the dragon's head and aim for Drayden at the top! / He commands Mega Drampa, Dragon/Water Goodra, and his newly armored Dragon/Steel ace Haxorus! / Fairy alone gets punished by Iron Head --bring Ground, Fighting, or Ice too!"*
- **Humilau City Gym (Marlon):** *"Hop across the lily pads and glide across the water to reach Marlon! / He unleashes Rain offense, Swift Swim Barraskewda, Mega Starmie, and his bulky ace Jellicent! / Grass, Electric, Water absorbers, or weather control will shut him down!"*
- **Violet City Gym (Falkner):** *"Yo, Champ in the making! / Falkner commands Tailwind and sharp Fighting/Flying Staraptor offense! / Electric, Rock, and Ice moves--or Trick Room--will clip his wings!"*
- **Azalea Town Gym (Bugsy):** *"Yo, challenger! Bugsy's nest is packed with fierce Bug-type specialists! / Watch out for Bug/Dragon Yanmega and his Mega Scizor finisher! / Fire, Flying, and Rock moves will burn right through his swarm!"*
- **Goldenrod City Gym (Whitney):** *"Yo! Champ in the making! / Whitney's Normal-type squad packs Normal/Fighting Lopunny, bulky tanks, and her iconic ace Miltank! / Strong Fighting moves, Will-O-Wisp, and Knock Off will break her wall!"*
- **Ecruteak City Gym (Morty):** *"Yo! Champ in the making! / Morty commands tricky Ghost variants: Ghost/Fighting Dusknoir, Ghost/Fairy Mismagius, and Mega Gengar! / Dark coverage, Knock Off, and status protection will pierce his fog!"*
- **Cianwood City Gym (Chuck):** *"Chuck's Fighting-type brawlers hit like boulders with ruthless priority! / Fairy, Psychic, and Flying moves--or Intimidate--will break their guard. / Stop the pounding waterfall first so Chuck can hear your challenge!"*
- **Olivine City Gym (Jasmine):** *"Jasmine leads Rocky Helmet Skarmory, Magnezone, Tinkaton, Kingambit, Gholdengo, and Mega Steelix! / Fire, Fighting, and Ground coverage will crack her iron defense!"*
- **Blackthorn City Gym (Clair):** *"Yo! Champ in the making! / Clair commands mythical Dragons, including Mega Dragalge, Garchomp, and her swift ace Kingdra! / Ice, Fairy, and Dragon moves--plus speed control--will claim her Badge!"*
- **Mahogany Town Gym (Pryce):** *"Pryce commands Snow Warning Mega Abomasnow, Slush Rush Arctozolt, Weavile, and Thick Fat Mamoswine! / Brick Break, Fire, Fighting, and Steel moves--or weather control--will melt his frozen fortress!"*
- **Unova Pokémon League Lobby (Elite Four & Iris):** *"The Elite Four test four pillars: Shauntal's Ghosts, Grimsley's Dark pivots, Marshal's Fighting bruisers, and Caitlin's Psychic setup--before Champion Iris's Dragons! / Read the central plaza statue for per-room briefings, stock unlimited Evolution Stones at the Lobby Mart, and expect full 6-mon EV squads on Challenge Mode!"*
- **Unova Pokémon League Plaza Statue (Individual E4 & Iris Briefings):** *"Engraved on the League Statue: / SW - Shauntal: Hex, Will-O-Wisp, and Mega Chandelure. Bring Dark breakers! / NW - Grimsley: Knock Off & Dark pivots (Sucker Punch on Challenge). Bring Fairy/Fight! / SE - Marshal: Guts & Unburden bruisers (Hawlucha White Herb). Bring Flying! / NE - Caitlin: Psychic Terrain & Calm Mind sweepers. Bring Dark or Steel! / Summit - Champion Iris: Hydreigon, Haxorus, Dragonite & Dragon cores! Prep Fairy, Ice, and priority moves!"*

## 3. Law 2 Verified Counterplay Curriculum (62 Milestones)

| Milestone | Split / Cap | Verified Tier 1–2 Counterplay Lines (Real Encounter Source + Moves) |
|---|---|---|
| **Cheren (Aspertia Gym)** | Split 0 / Lv 13 | **Riolu** (Floccesy Ranch (Inner) (enc_45): Counter, Quick Attack, Force Palm); **Machop** (Floccesy Ranch (Inner) (enc_45): Low Kick, Mach Punch, Karate Chop); **Rookidee** (Route 20 (enc_129): Hone Claws, Peck, Leer); **Mareep** (Floccesy Ranch (Inner) (enc_45): Thunder Wave, Growl, ThunderShock) |
| **Roxie (Virbank Gym)** | Split 1 / Lv 18 | **Magnemite** (Virbank Complex (Outer) (enc_46): Shock Wave, Spark, Thunder Wave); **Koffing** (Virbank Complex (Outer) (enc_46): Clear Smog, Sludge, Incinerate); **Growlithe** (Virbank Complex (Outer) (enc_46): Flame Wheel, Bite, Helping Hand); **Timburr** (Virbank Complex (Outer) (enc_46): Low Kick, Rock Throw, Focus Energy) |
| **Burgh (Castelia Gym)** | Split 2 / Lv 24 | **Fletchinder** (Route 19 (enc_128, catch Fletchling): Flame Charge, Peck, Quick Attack); **Growlithe** (Virbank Complex (Outer) (enc_46): Flame Wheel, Fire Fang, Reversal); **Golbat** (Castelia Sewers 1 (enc_37, catch Zubat): Wing Attack, Confuse Ray, Bite); **Boldore** (Relic Passage (Castelia Side) (enc_81): Rock Blast, Smack Down, Iron Defense) |
| **Elesa (Nimbasa Gym)** | Split 3 / Lv 30 | **Krokorok** (Desert Resort (Inner) (enc_11, catch Sandile): Bulldoze, Crunch, Sand Tomb); **Vibrava** (Relic Castle (1F) (enc_12, catch Trapinch): Earth Power, Rock Slide, Bulldoze); **Gligar** (Desert Resort (Outer) (enc_10): Acrobatics, Knock Off, U-turn); **Lilligant** (Route 16 (Main) (enc_125, catch Petilil): Giga Drain, Quiver Dance, Sleep Powder) |
| **Clay (Driftveil Gym)** | Split 4 / Lv 35 | **Azumarill** (Floccesy Ranch (Inner) (enc_45, catch Azurill): Aqua Jet, Aqua Tail, Rain Dance); **Ferroseed** (Route 5 (Main) (enc_106): Iron Defense, Gyro Ball, Leech Seed); **Roselia** (Pledge Grove (Early Forest) (enc_135, catch Budew): Giga Drain, Toxic Spikes, Sleep Powder); **Palpitoad** (Lostlorn Forest (enc_126, catch Tympole): Muddy Water, Bulldoze, Rain Dance) |
| **Skyla (Mistralton Gym)** | Split 5 / Lv 41 | **Magnezone** (Virbank Complex (Outer) (enc_46, catch Magnemite): Discharge, Flash Cannon, Thunder Wave); **Galvantula** (Chargestone Cave (1F) (enc_20, catch Joltik): Thunder, Bug Buzz, Volt Switch); **Ferrothorn** (Route 5 (Main) (enc_106, catch Ferroseed): Gyro Ball, Power Whip, Leech Seed); **Gigalith** (Relic Passage (Castelia Side) (enc_81, catch Boldore): Rock Slide, Stealth Rock, Explosion) |
| **Drayden (Opelucid Gym)** | Split 6 / Lv 47 | **Clefable** (Route 13 (enc_121, catch Clefairy): Moonblast, Encore, Moonlight); **Weavile** (Route 11 (enc_119, catch Sneasel): Ice Shard, Icicle Crash, Night Slash); **Skarmory** (Reversal Mountain (Tunnel 55) (enc_55): Roost, Steel Wing, Spikes); **Jellicent** (Virbank Complex (Outer) (enc_46, catch Frillish): Will-O-Wisp, Hex, Recover) |
| **Marlon (Humilau Gym)** | Split 7 / Lv 52 | **Gastrodon** (Castelia Sewers 1 (enc_37, catch Shellos): Earth Power, Recover, Toxic); **Amoonguss** (Lostlorn Forest (enc_126, catch Foongus): Giga Drain, Spore, Sludge Bomb); **Torkoal** (Reversal Mountain (Tunnel 55) (enc_55): Lava Plume, Earth Power, Protect); **Eelektross** (Chargestone Cave (1F) (enc_20, catch Tynamo): Thunderbolt, Giga Drain, Volt Switch) |
| **Colress (Plasma Frigate)** | Split 7 / Lv 55 | **Excadrill** (Relic Passage (Castelia Side) (enc_81, catch Drilbur): Earthquake, Rock Slide, Swords Dance); **Volcarona** (Relic Castle (1F) (enc_12, catch Larvesta): Fiery Dance, Quiver Dance, Bug Buzz); **Chandelure** (Celestial Tower (2F) (enc_112, catch Litwick): Flamethrower, Shadow Ball, Will-O-Wisp) |
| **Ghetsis (Giant Chasm)** | Split 8 / Lv 57 | **Mienshao** (Route 16 (Main) (enc_125, catch Mienfoo): Hi Jump Kick, U-turn, Fake Out); **Gardevoir** (Pledge Grove (Early Forest) (enc_135, catch Ralts): Moonblast, Psychic, Calm Mind); **Bisharp** (Route 11 (enc_119, catch Pawniard): Sucker Punch, Iron Head, Swords Dance) |
| **Elite Four Shauntal (Unova League)** | Split 8 / Lv 60 | **Weavile** (Route 11 (enc_119, catch Sneasel): Icicle Crash, Night Slash, Ice Shard); **Kingambit** (Route 11 (enc_119, catch Pawniard): Iron Head, Sucker Punch, Swords Dance); **Krookodile** (Desert Resort (Inner) (enc_11, catch Sandile): Crunch, Earthquake, Rock Slide) |
| **Elite Four Grimsley (Unova League)** | Split 8 / Lv 60 | **Mienshao** (Route 16 (Main) (enc_125, catch Mienfoo): Hi Jump Kick, U-turn, Fake Out); **Lucario** (Floccesy Ranch (Inner) (enc_45, catch Riolu): Close Combat, ExtremeSpeed, Aura Sphere); **Togekiss** (Route 14 (enc_122, catch Togetic): Moonblast, Air Slash, Roost) |
| **Elite Four Marshal (Unova League)** | Split 8 / Lv 60 | **Gardevoir** (Pledge Grove (Early Forest) (enc_135, catch Ralts): Moonblast, Psychic, Calm Mind); **Togekiss** (Route 14 (enc_122, catch Togetic): Moonblast, Air Slash, Roost); **Chandelure** (Celestial Tower (2F) (enc_112, catch Litwick): Flamethrower, Shadow Ball, Will-O-Wisp) |
| **Elite Four Caitlin (Unova League)** | Split 8 / Lv 60 | **Kingambit** (Route 11 (enc_119, catch Pawniard): Iron Head, Sucker Punch, Swords Dance); **Weavile** (Route 11 (enc_119, catch Sneasel): Icicle Crash, Night Slash, Ice Shard); **Volcarona** (Relic Castle (1F) (enc_12, catch Larvesta): Fiery Dance, Quiver Dance, Bug Buzz) |
| **Champion Iris (Unova League)** | Split 8 / Lv 62 | **Weavile** (Route 11 (enc_119, catch Sneasel): Icicle Crash, Night Slash, Ice Shard); **Clefable** (Route 13 (enc_121, catch Clefairy): Moonblast, Encore, Moonlight); **Togekiss** (Route 14 (enc_122, catch Togetic): Moonblast, Air Slash, Roost); **Ferrothorn** (Route 5 (Main) (enc_106, catch Ferroseed): Gyro Ball, Power Whip, Leech Seed) |
| **Chuck (Cianwood Gym)** | Split 9 / Lv 66 | **Sigilyph** (Dreamyard (Postgame) (enc_6): Psycho Boost, Hurricane, Energy Ball); **Drifblim** (Reversal Mountain (Zone 48) (enc_48): Hurricane, Psychic, Ominous Wind); **Noivern** (Dragonspiral Tower (Exterior) (enc_27): Hurricane, Psychic, Dragon Pulse) |
| **Jasmine (Olivine Gym)** | Split 9 / Lv 68 | **Typhlosion** (Burned Tower (B1F) (enc_172): Eruption, Earth Power, Focus Blast); **Houndoom** (Zone enc_204 (enc_204): Overheat, Scorching Sands, Dark Pulse); **Zebstrika** (Zone enc_206 (enc_206): Overheat, High Horsepower, Thunderbolt) |
| **Morty (Ecruteak Gym)** | Split 9 / Lv 70 | **Banette** (Zone enc_204 (enc_204): Poltergeist, Sucker Punch, Psychic); **Obstagoon** (Zone enc_207 (enc_207): Night Slash, Shadow Ball, Seed Bomb); **Delcatty** (Zone enc_154 (enc_154): Moonblast, Shadow Ball, Ice Beam) |
| **Falkner (Violet Gym)** | Split 9 / Lv 72 | **Abomasnow** (Zone enc_137 (enc_137): Blizzard, Rock Slide, Wood Hammer); **Froslass** (Zone enc_205 (enc_205): Blizzard, Thunderbolt, Alluring Voice); **Bastiodon** (Seaside Cave B1F (enc_94): Rock Wrecker, Ice Beam, Thunderbolt) |
| **Bugsy (Azalea Gym)** | Split 9 / Lv 74 | **Bastiodon** (Seaside Cave B1F (enc_94): Rock Wrecker, Iron Head, Flamethrower); **Unfezant** (Zone enc_183 (enc_183): Sky Attack, Double-Edge, Superpower); **Mothim** (Route 12 (Main) (enc_120): Sky Attack, Skitter Smack, Psychic) |
| **Whitney (Goldenrod Gym)** | Split 9 / Lv 76 | **Dusknoir** (Burned Tower (Johto) (enc_171): Superpower, Future Sight, Ice Hammer); **Annihilape** (Zone enc_163 (enc_163): Close Combat, Outrage, Earthquake); **Blaziken** (Zone enc_155 (enc_155): Hi Jump Kick, Flare Blitz, Brave Bird) |
| **Pryce (Mahogany Gym)** | Split 9 / Lv 75 | **Sirfetch'd** (Ilex Forest (Johto) (enc_178): Meteor Assault, FirstImpression, Brave Bird); **Beartic** (Ice Path (B3F) (enc_211): Superpower, Stone Edge, Ice Hammer); **Blaziken** (Zone enc_155 (enc_155): Hi Jump Kick, Flare Blitz, Stone Edge) |
| **Clair (Blackthorn Gym)** | Split 9 / Lv 78 | **Altaria** (Zone enc_166 (enc_166): Draco Meteor, Moonblast, Ice Beam); **Haxorus** (Dragonspiral Tower (Exterior) (enc_27): Outrage, Iron Tail, Earthquake); **Sceptile** (Flower Paradise (enc_136): Draco Meteor, Leaf Storm, Air Slash) |
| **Elite Four Will (Indigo Plateau)** | Split 9 / Lv 82 | **Grimmsnarl** (Zone enc_204 (enc_204): Darkest Lariat, Play Rough, Hammer Arm); **Ariados** (Route 37 (Johto) (enc_157): Megahorn, Night Slash, Shadow Sneak); **Spiritomb** (Bell Tower (3F) (enc_190): Foul Play, Ominous Wind, Rock Tomb) |
| **Elite Four Koga (Indigo Plateau)** | Split 9 / Lv 84 | **Chimecho** (Zone enc_214 (enc_214): Synchronoise, Flash Cannon, Boomburst); **Claydol** (Zone enc_187 (enc_187): Psycho Boost, Earth Power, AncientPower); **Jynx** (Castelia Park (enc_1): Psycho Boost, Blizzard, Hyper Voice) |
| **Elite Four Bruno (Indigo Plateau)** | Split 9 / Lv 86 | **Noctowl** (Zone enc_155 (enc_155): Psycho Boost, Hurricane, Moonblast); **Drifblim** (Reversal Mountain (Zone 48) (enc_48): Hurricane, Psychic, Ominous Wind); **Staraptor** (Zone enc_97 (enc_97): Brave Bird, Superpower, Double-Edge) |
| **Elite Four Karen (Indigo Plateau)** | Split 9 / Lv 88 | **Tsareena** (Zone enc_9 (enc_9): Hi Jump Kick, Play Rough, U-turn); **Hitmonlee** (Mt. Mortar (Johto) (enc_201): Hi Jump Kick, Stone Edge, Blaze Kick); **Drednaw** (Zone enc_206 (enc_206): Superpower, Head Smash, Wave Crash) |
| **Champion Lance (Indigo Plateau)** | Split 9 / Lv 90 | **Abomasnow** (Zone enc_137 (enc_137): Blizzard, Rock Slide, Wood Hammer); **Golem** (Zone enc_204 (enc_204): Rock Wrecker, Skull Bash, Headlong Rush); **Avalugg** (Iceberg Chamber (enc_91): Mountain Gale, Stone Edge, Skull Bash) |
| **Legend Trainer Red (Mt. Silver Summit)** | Split 9 / Lv 95 | **Rampardos** (Seaside Cave B1F (enc_94): Rock Wrecker, Outrage, Earthquake); **Rhyperior** (Clay Tunnel (enc_84): Rock Wrecker, Earthquake, Hammer Arm); **Kommo-o** (Mt. Silver Foothills (enc_142): Close Combat, Outrage, Earthquake) |
| **Rival Hugh #3 (Castelia Sewers)** | Split 2 / Lv 20 | **Drilbur** (Relic Passage (Castelia Side) (enc_81): Dig, Head Smash, Metal Claw); **Oinkologne** (Route 20 (enc_129): Dig, Covet, Disarming Voice); **Cottonee** (Pledge Grove (Early Forest) (enc_135): Draining Kiss, Mega Drain, Fairy Wind) |
| **Colress (Route 4 First Test)** | Split 3 / Lv 26 | **Hippopotas** (Desert Resort (Outer) (enc_10): Dig, Bite, Take Down); **Oinkologne** (Route 20 (enc_129): Dig, Headbutt, Disarming Voice); **Arcanine** (Virbank Complex (Outer) (enc_46): Flare Blitz, Bulldoze, Crunch) |
| **Battle Subway Bosses Ingo & Emmet (Tag Battle)** | Split 3 / Lv 27 | **Tympole** (Lostlorn Forest (enc_126): Muddy Water, Mud Shot, Uproar); **Trapinch** (Route 4 (East / Waters) (enc_105): Dig, Rock Slide, Crunch); **Gurdurr** (Virbank Complex (Outer) (enc_46): Drain Punch, Rock Tomb, Chip Away) |
| **Sage Rood (Driftveil Old Plasma)** | Split 4 / Lv 32 | **Zoroark** (Lostlorn Forest (enc_126): Dark Pulse, Hex, Incinerate); **Magneton** (Desert Resort (Outer) (enc_10): Zap Cannon, Overheat, Mirror Shot); **Klang** (Virbank Complex (Outer) (enc_46): Wild Charge, Iron Head, ViceGrip) |
| **Rival Hugh #4 (PWT Driftveil)** | Split 4 / Lv 35 | **Rhydon** (Relic Castle (Chamber 1) (enc_14): Drill Run, Hammer Arm, Rock Slide); **Swanna** (Driftveil Drawbridge (Wings) (enc_96): Scald, Alluring Voice, Air Slash); **Whimsicott** (Route 16 (Main) (enc_125): Dazzling Gleam, Giga Drain, Gust) |
| **Rival Hugh #5 (Undella Town)** | Split 6 / Lv 43 | **Tsareena** (Route 6 (enc_107): Hi Jump Kick, Seed Bomb, Play Rough); **Poliwrath** (Floccesy Ranch (Pond) (enc_44): Close Combat, Liquidation, Bulldoze); **Electivire** (Mistralton Cave (2F) (enc_109): Close Combat, ThunderPunch, Bulldoze) |
| **Sage Zinzolin (Opelucid Siege)** | Split 6 / Lv 48 | **Beartic** (Route 7 (Main) (enc_111): Superpower, Rock Slide, Thrash); **Drednaw** (Route 14 (enc_122): Superpower, Rock Slide, Liquidation); **Tinkaton** (Chargestone Cave (B2F) (enc_22): Gigaton Hammer, Brick Break, Play Rough) |
| **Shadow Triad (Opelucid Ambush)** | Split 6 / Lv 47 | **Tsareena** (Route 6 (enc_107): Hi Jump Kick, Play Rough, Bounce); **Electivire** (Mistralton Cave (2F) (enc_109): Close Combat, Bulldoze, Fire Punch); **Scrafty** (Route 4 (East / Waters) (enc_105): Hi Jump Kick, Crunch, Incinerate) |
| **Sage Zinzolin (Plasma Frigate Bridge)** | Split 7 / Lv 52 | **Magmortar** (Route 7 (Main) (enc_111): Overheat, Focus Blast, Rock Slide); **Crabmnable** (Seaside Cave 1F (enc_93): Close Combat, Stone Edge, Ice Hammer); **Salazzle** (Reversal Mountain (Zone 48) (enc_48): Overheat, Sludge Wave, Dragon Pulse) |
| **Shadow Triad (Plasma Frigate Deck)** | Split 7 / Lv 52 | **Charizard** (Reversal Mountain (Interior 1) (enc_49): Overheat, Focus Blast, Draco Meteor); **Houndoom** (Virbank Complex (Outer) (enc_47): Overheat, Scorching Sands, Dark Pulse); **Salazzle** (Reversal Mountain (Zone 48) (enc_48): Overheat, Sludge Wave, Dragon Pulse) |
| **Rival Hugh #6 (Victory Road)** | Split 8 / Lv 59 | **Golurk** (Victory Road (Sector 1) (enc_31): Headlong Rush, Hammer Arm, Stone Edge); **Breloom** (Victory Road (Sector 3) (enc_72): Superpower, Power Whip, Bulldoze); **Swampert** (Chargestone Cave (B1F) (enc_21): Headlong Rush, Wave Crash, Hammer Arm) |
| **Lt. Surge (Virbank Gym Cameo)** | Split 1 / Lv 16 | **Lechonk** (Route 20 (enc_129): Mud Shot, Covet, Disarming Voice); **Sunkern** (Route 20 (enc_129): Inferno, Razor Leaf, Ember); **Sewaddle** (Route 20 (enc_129): Razor Leaf, Bug Bite, Tackle) |
| **Dawn (Pokéstar Studios Cameo)** | Split 2 / Lv 21 | **Drilbur** (Relic Passage (Castelia Side) (enc_81): Head Smash, Dig, Metal Claw); **Steelix** (Relic Passage (Castelia Side) (enc_81): Bulldoze, Rock Tomb, Thunder Fang); **Glimmet** (Virbank Complex (Outer) (enc_47): AncientPower, Acid Spray, Rock Tomb) |
| **Valerie (Old Nimbasa Gym Cameo)** | Split 3 / Lv 28 | **Arcanine** (Virbank Complex (Outer) (enc_46): Flare Blitz, Head Smash, Bulldoze); **Scovillain** (Route 16 (Main) (enc_125): Fire Fang, Zen Headbutt, Razor Leaf); **Mawile** (Relic Passage (Castelia Side) (enc_81): Snap Trap, Incinerate, Brick Break) |
| **Wattson (Nimbasa City Cameo)** | Split 3 / Lv 28 | **Hippopotas** (Desert Resort (Outer) (enc_10): Dig, Bite, Take Down); **Oinkologne** (Route 20 (enc_129): Dig, Take Down, Disarming Voice); **Gabite** (Desert Resort (Inner) (enc_11): Bulldoze, Bite, Take Down) |
| **Clemont (Route 6 Cameo)** | Split 5 / Lv 32 | **Rhyperior** (Relic Castle (Chamber 1) (enc_14): Rock Wrecker, Hammer Arm, Poison Jab); **Mamoswine** (Chargestone Cave (B1F) (enc_21): Ice Fang, Rock Slide, Bulldoze); **Sawsbuck** (Mistralton Cave (1F) (enc_108): Head Smash, Jump Kick, Megahorn) |
| **Korrina (Mistralton City Cameo)** | Split 5 / Lv 39 | **Delcatty** (Castelia Park (enc_1): Moonblast, Hyper Voice, Dazzling Gleam); **Lilligant** (Route 16 (Main) (enc_125): Alluring Voice, Energy Ball, Round); **Slurpuff** (Castelia Park (enc_1): Play Rough, Facade, Energy Ball) |
| **Misty (Undella Waterfront Cameo)** | Split 6 / Lv 45 | **Vikavolt** (Chargestone Cave (1F) (enc_20): Zap Cannon, Energy Ball, Bug Buzz); **Raichu** (Castelia Park (enc_1): Thunder, Surf, Round); **Klinklang** (Chargestone Cave (1F) (enc_20): Wild Charge, Iron Head, Facade) |
| **Nessa (Humilau Boardwalk Cameo)** | Split 7 / Lv 50 | **Porygon-Z** (Route 9 (Main) (enc_118): Zap Cannon, Tri Attack, Signal Beam); **Jolteon** (Castelia Park (enc_1): Thunder, Aura Sphere, Hyper Voice); **Lanturn** (Floccesy Ranch (Pond) (enc_44): Thunder, Scald, Signal Beam) |
| **Diantha (Shopping Mall Nine Cameo)** | Split 7 / Lv 46 | **Tinkaton** (Chargestone Cave (B2F) (enc_22): Gigaton Hammer, Play Rough, Bulldoze); **Aggron** (Mistralton Cave (1F) (enc_108): Iron Tail, Bulldoze, Stone Edge); **Heatmor** (Reversal Mountain (Interior 1) (enc_49): Iron Tail, Cross Chop, Stone Edge) |
| **Leon (Thawed Opelucid Cameo)** | Split 8 / Lv 60 | **Gyarados** (Victory Road (Sector 6) (enc_75): Wave Crash, Earthquake, Power Whip); **Bouffalant** (Route 10 (Eternatus Shrine) (enc_145): Headlong Rush, Head Charge, Stone Edge); **Garchomp** (Victory Road (Sector 1) (enc_31): Earthquake, Outrage, Crunch) |
| **Former Champion Alder (Floccesy Town)** | Split 9 / Lv 66 | **Sudowoodo** (Route 36 (Johto) (enc_156): Rock Wrecker, Wood Hammer, Hammer Arm); **Dodrio** (Zone enc_183 (enc_183): Brave Bird, Head Smash, Headlong Rush); **Squawkbily** (Route 9 (Main) (enc_118): Brave Bird, Facade, U-turn) |
| **Team Skull Boss Guzma (Dreamyard)** | Split 9 / Lv 66 | **Golem** (Zone enc_204 (enc_204): Rock Wrecker, Skull Bash, Headlong Rush); **Glalie** (Zone enc_166 (enc_166): Head Smash, Head Charge, Icicle Crash); **Carracosta** (Zone enc_212 (enc_212): Head Smash, Wave Crash, Crunch) |
| **Rival Silver #1 (Burned Tower)** | Split 9 / Lv 67 | **Bewear** (Zone enc_155 (enc_155): Superpower, Thrash, Earthquake); **Hitmonchan** (Mt. Mortar (Johto) (enc_201): Superpower, Stone Edge, ThunderPunch); **Pawmot** (Pinwheel Forest (Postgame) (enc_8): Close Combat, Double Shock, Dig) |
| **Mother Beast Lusamine (Ultra Deep Sea)** | Split 9 / Lv 73 | **Electrode** (Route 9 (Main) (enc_118): Steel Beam, Zap Cannon, Focus Blast); **Blastoise** (Cliff Cave (Johto) (enc_213): Steel Beam, Hydro Pump, Focus Blast); **Tinkaton** (Zone enc_182 (enc_182): Gigaton Hammer, Play Rough, Bulldoze) |
| **Team Galactic Boss Cyrus (Giant Chasm)** | Split 9 / Lv 72 | **Granbull** (Route 23 (enc_131): Close Combat, Play Rough, Thunder Fang); **Hitmontop** (Mt. Mortar (Johto) (enc_201): Superpower, Earthquake, Stone Edge); **Toxicroak** (Zone enc_187 (enc_187): Close Combat, Earthquake, Gunk Shot) |
| **King N (N’s Castle Dragon Showdown)** | Split 9 / Lv 73 | **Sirfetch'd** (Ilex Forest (Johto) (enc_178): Meteor Assault, FirstImpression, Brave Bird); **Samurott** (Route 46 (Johto) (enc_161): Superpower, Wave Crash, Megahorn); **Granbull** (Route 23 (enc_131): Close Combat, Play Rough, Earthquake) |
| **Sinnoh Champion Cynthia (Undella Villa)** | Split 9 / Lv 74 | **Ninetales** (Route 36 (Johto) (enc_156): Moonblast, Overheat, Energy Ball); **Milotic** (Ecruteak City (Waters) (enc_158): Moonblast, Ice Beam, Hydro Pump); **Frosmoth** (Ice Path (Johto) (enc_208): Blizzard, Bug Buzz, Round) |
| **Team Flare Boss Lysandre (Radio Tower)** | Split 9 / Lv 88 | **Lanturn** (Zone enc_204 (enc_204): Thunderbolt, Hydro Pump, Ice Beam); **Luxray** (Zone enc_206 (enc_206): Supercell Slam, Play Rough, Crunch); **Klinklang** (Zone enc_85 (enc_85): Wild Charge, Iron Head, Facade) |
| **AZ (Eternal Flower Floette)** | Split 9 / Lv 88 | **Simipour** (Zone enc_163 (enc_163): Water Spout, Crunch, Ice Beam); **Cramorant** (Route 32 (Johto) (enc_152): Hydro Pump, Ice Beam, Drill Peck); **Kabutops** (Zone enc_202 (enc_202): Wave Crash, Rock Wrecker, Night Slash) |
| **Rival Silver #3 (Johto Victory Road)** | Split 9 / Lv 90 | **Ursaluna** (Johto Victory Road (1F) (enc_198): Headlong Rush, Close Combat, Stone Edge); **Emboar** (Route 15 (Postgame) (enc_124): Headlong Rush, Rock Wrecker, Flare Blitz); **Luxray** (Zone enc_206 (enc_206): Supercell Slam, Superpower, Crunch) |
| **Unova Legend Hilda (Mt. Silver Summit)** | Split 9 / Lv 95 | **Primarina** (Lake of Rage (Johto) (enc_165): Hydro Pump, Moonblast, Ice Beam); **Omastar** (Relic Passage (Driftveil Side) (enc_82): Hydro Pump, Meteor Beam, Mud Shot); **Flygon** (Dragonspiral Tower (Exterior) (enc_27): Headlong Rush, Dragon Rush, Stone Edge) |
| **Unova Legend Hilbert (Mt. Silver Summit)** | Split 9 / Lv 95 | **Typhlosion** (Burned Tower (B1F) (enc_172): Eruption, Earth Power, Focus Blast); **Florges** (Zone enc_155 (enc_155): Moonblast, SolarBeam, Psychic); **Meganium** (Flower Paradise (enc_136): Moonblast, SolarBeam, Earth Power) |

## 4. Unova Milestone & Key Trainers (116 Trainers)

### Hugh [Normal] (`tr_161`, `rival`, Split 0)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 5 | **Tepig** | Rock Head | — | Tackle, Tail Whip |

### Hugh [Normal] (`tr_162`, `rival`, Split 0)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 5 | **Oshawott** | Regenerator | — | Tackle, Tail Whip |

### Hugh [Normal] (`tr_163`, `rival`, Split 0)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 5 | **Snivy** | Adaptability | — | Tackle, Leer |

### Youngster Pedro [Normal] (`tr_171`, `gym_trainer`, Split 0)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 9 | **Teddiursa** | Default | — | Scratch, Lick, Fury Swipes, Fake Tears |
| 9 | **Tandemaus** | Default | — | Pound, Echoed Voice, Baby-Doll Eyes, Round |
| 10 | **Litleo** | Default | Oran Berry | Work Up, Ember, Tackle, Leer |

### Lass Serena [Normal] (`tr_172`, `gym_trainer`, Split 0)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 9 | **Buneary** | Default | — | Fake Out, Defense Curl, Foresight, Endure |
| 9 | **Minccino** | Technician | — | Pound, Echoed Voice, Baby-Doll Eyes, Tickle |
| 10 | **Helioptile** | Default | Oran Berry | Pound, ThunderShock, Tail Whip, Round |

### Cheren [Normal] (`tr_156`, `gym_leader`, Split 0)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 11 | **Patrat** | Analytic | — | Work Up, Bite, Tackle, Leer |
| 12 | **Stufful** | Fluffy | — | Mach Punch, Tackle, Leer, Baby-Doll Eyes |
| 13 | **Lillipup** | Scrappy | Oran Berry | Work Up, Tackle, Bite, Baby-Doll Eyes |

### Cheren [Challenge] (`tr_764`, `gym_leader`, Split 0)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 11 | **Patrat** | Analytic | Oran Berry | Work Up, Bite, Round, Detect |
| 11 | **Aipom** | Technician | — | Fake Out, Quick Attack, Astonish, Tail Whip |
| 12 | **Stufful** | Fluffy | Oran Berry | Mach Punch, Brutal Swing, Payback, Baby-Doll Eyes |
| 13 | **Lillipup** | Intimidate | Sitrus Berry | Work Up, Retaliate, Bite, Rock Tomb |

### Hugh [Normal] (`tr_166`, `rival`, Split 0)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 7 | **Scraggy** | Intimidate | — | Leer, Smack Down, Payback, Thief |
| 7 | **Yamper** | Competitive | — | Nuzzle, Tackle, Tail Whip, Round |
| 8 | **Tepig** | Intimidate | Oran Berry | Tackle, Tail Whip, Ember, Flame Charge |

### Hugh [Normal] (`tr_167`, `rival`, Split 0)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 7 | **Scraggy** | Intimidate | — | Leer, Smack Down, Payback, Thief |
| 7 | **Yamper** | Competitive | — | Nuzzle, Tackle, Tail Whip, Round |
| 8 | **Oshawott** | Regenerator | Oran Berry | Tackle, Tail Whip, Water Pulse, False Swipe |

### Hugh [Normal] (`tr_168`, `rival`, Split 0)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 7 | **Scraggy** | Intimidate | — | Leer, Smack Down, Payback, Thief |
| 7 | **Yamper** | Competitive | — | Nuzzle, Tackle, Tail Whip, Round |
| 8 | **Snivy** | Adaptability | Oran Berry | Tackle, Leer, Mega Drain, Flash |

### Roughneck Nicky [Normal] (`tr_178`, `gym_trainer`, Split 1)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 15 | **Grimer** | Default | — | Poison Gas, Mud-Slap, Disable, Pound |
| 15 | **Mareanie** | Default | — | Toxic Spikes, Poison Sting, Peck, Bite |
| 16 | **Stunky** | Default | Oran Berry | Scratch, Poison Gas, Bite, Feint |

### Guitarist Billy Jo [Normal] (`tr_179`, `gym_trainer`, Split 1)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 15 | **Venipede** | Default | — | Venoshock, Poison Fang, Rollout, Defense Curl |
| 15 | **Koffing** | Default | — | Venoshock, Incinerate, Clear Smog, Assurance |
| 16 | **Shroodle** | Default | Oran Berry | Venoshock, Poison Fang, Fury Swipes, Taunt |

### Roxie [Normal] (`tr_157`, `gym_leader`, Split 1)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 16 | **Glimmet** | Toxic Debris | — | Acid Spray, Rock Throw, Venoshock, Rock Polish |
| 16 | **Toxel** | Default | Eviolite | Acid, Nuzzle, Growl, Tearful Look |
| 17 | **Salandit** | Corrosion | — | Venoshock, Flame Charge, Toxic, Smog |
| 18 | **Whirlipede** | Speed Boost | Sitrus Berry | Venoshock, Bug Bite, Toxic Spikes, Protect |

### Roxie [Challenge] (`tr_765`, `gym_leader`, Split 1)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 16 | **Glimmet** | Toxic Debris | Focus Sash | Acid Spray, Rock Tomb, Venoshock, Stealth Rock |
| 16 | **Koffing** | Levitate | Black Sludge | Venoshock, Clear Smog, Toxic Spikes, Pain Split |
| 17 | **Sneasel (F1)** | Poison Touch | Expert Belt | Venoshock, Brick Break, Quick Attack, Taunt |
| 17 | **Salandit** | Corrosion | Sitrus Berry | Venoshock, Flame Charge, Toxic, Taunt |
| 18 | **Whirlipede** | Speed Boost | Eviolite | Venoshock, Bug Bite, Poison Fang, Protect |

### Hugh [Normal] (`tr_588`, `rival`, Split 2)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 19 | **Scraggy** | Intimidate | — | Brick Break, Payback, Headbutt, Leer |
| 19 | **Yamper** | Default | — | Spark, Bite, Volt Switch, Nuzzle |
| 20 | **Pignite** | Intimidate | Sitrus Berry | Flame Charge, Bulldoze, Power-Up Punch, Rock Tomb |

### Hugh [Normal] (`tr_589`, `rival`, Split 2)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 19 | **Scraggy** | Intimidate | — | Brick Break, Payback, Headbutt, Leer |
| 19 | **Yamper** | Default | — | Spark, Bite, Volt Switch, Nuzzle |
| 20 | **Dewott** | Sharpness | Sitrus Berry | Razor Shell, Revenge, Aqua Jet, Aerial Ace |

### Hugh [Normal] (`tr_590`, `rival`, Split 2)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 19 | **Scraggy** | Intimidate | — | Brick Break, Payback, Headbutt, Leer |
| 19 | **Yamper** | Default | — | Spark, Bite, Volt Switch, Nuzzle |
| 20 | **Servine** | Adaptability | Sitrus Berry | Leaf Tornado, DragonBreath, Glare, Growth |

### Harlequin Jack [Normal] (`tr_735`, `gym_trainer`, Split 2)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 20 | **Surskit** | Default | — | Struggle Bug, Water Pulse, Quick Attack, Sweet Scent |
| 21 | **Swadloon** | Default | Oran Berry | Struggle Bug, Razor Leaf, Protect, String Shot |

### Harlequin Gary [Normal] (`tr_736`, `gym_trainer`, Split 2)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 20 | **Kricketune** | Technician | — | Bug Bite, Struggle Bug, Aerial Ace, Fury Cutter |
| 21 | **Dwebble** | Default | Oran Berry | Rock Tomb, Bug Bite, Stealth Rock, Protect |

### Harlequin Anders [Normal] (`tr_737`, `gym_trainer`, Split 2)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 20 | **Shelmet** | Sheer Force | — | Struggle Bug, Mega Drain, Acid, Protect |
| 21 | **Dottler** | Default | Light Clay | Struggle Bug, Psybeam, Reflect, Light Screen |

### Burgh [Normal] (`tr_154`, `gym_leader`, Split 2)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 22 | **Ribombee** | Shield Dust | — | Sticky Web, Draining Kiss, Struggle Bug, Stun Spore |
| 22 | **Dwebble** | Sturdy | Eviolite | Stealth Rock, Rock Tomb, Bug Bite, Smack Down |
| 23 | **Scizor** | Technician | Scizorite | Bullet Punch, Pounce, Quick Attack, Dual Wingbeat |
| 24 | **Leavanny** | Sharpness | Sitrus Berry | Trailblaze, Razor Leaf, Lunge, Shadow Claw |

### Burgh [Challenge] (`tr_766`, `gym_leader`, Split 2)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 22 | **Ribombee** | Shield Dust | Focus Sash | Sticky Web, Draining Kiss, Silver Wind, Calm Mind |
| 22 | **Dwebble** | Sturdy | Eviolite | Stealth Rock, Rock Blast, Skitter Smack, Rock Polish |
| 23 | **Vivillon** | Compound Eyes | Sitrus Berry | Sleep Powder, Air Slash, Struggle Bug, Psybeam |
| 23 | **Scizor** | Technician | Scizorite | Bullet Punch, Pounce, Dual Wingbeat, Pursuit |
| 24 | **Leavanny** | Sharpness | Life Orb | Trailblaze, X-Scissor, Shadow Claw, Swords Dance |

### Colress [Normal] (`tr_358`, `evil_boss`, Split 3)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 24 | **Magnemite** | Sturdy | Eviolite | Volt Switch, Flash Cannon, Thunder Wave, Reflect |
| 24 | **Elgyem** | Analytic | Light Clay | Psyshock, Thunderbolt, Calm Mind, Light Screen |
| 25 | **Metang** | Default | Eviolite | Meteor Mash, Zen Headbutt, Bullet Punch, Agility |
| 26 | **Klink** | Default | Sitrus Berry | Gear Grind, Volt Switch, Shift Gear, Protect |

### Beauty Nikola [Normal] (`tr_207`, `gym_trainer`, Split 3)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 26 | **Elekid** | Motor Drive | — | Volt Switch, Low Kick, Quick Attack, Light Screen |
| 27 | **Voltorb** | Default | Sitrus Berry | Volt Switch, Mirror Shot, Electro Ball, Taunt |

### Beauty Fleming [Normal] (`tr_208`, `gym_trainer`, Split 3)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 26 | **Flaaffy** | Default | — | Volt Switch, Power Gem, Thunder Wave, Cotton Guard |
| 27 | **Kilowattrel** | Competitive | Sitrus Berry | Volt Switch, Air Slash, Roost, Tailwind |

### Lady Colette [Normal] (`tr_148`, `gym_trainer`, Split 3)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 26 | **Flaaffy** | Default | Light Clay | Discharge, Reflect, Light Screen, Signal Beam |
| 27 | **Furfrou** | Fur Coat | Sitrus Berry | Headbutt, Bite, Charm, Cotton Guard |

### Elesa [Normal] (`tr_153`, `gym_leader`, Split 3)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 28 | **Pincurchin** | Electric Surge | Terrain Extender | Volt Switch, Sludge Bomb, Scald, Spikes |
| 28 | **Emolga** | Motor Drive | — | Volt Switch, Air Slash, Encore, Roost |
| 29 | **Raichu** | Lightningrod | — | Rising Voltage, Surf, Grass Knot, Nasty Plot |
| 29 | **Eelektross** | Levitate | Eelektrossite | Discharge, Acid Spray, Crunch, Volt Switch |
| 30 | **Zebstrika** | Motor Drive | Magnet | Volt Switch, Flame Charge, Supercell Slam, Quick Attack |

### Elesa [Challenge] (`tr_767`, `gym_leader`, Split 3)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 28 | **Pincurchin** | Electric Surge | Terrain Extender | Volt Switch, Sludge Bomb, Scald, Spikes |
| 28 | **Emolga** | Motor Drive | Heavy-Duty Boots | Volt Switch, Air Slash, Encore, Roost |
| 29 | **Raichu** | Lightningrod | Focus Sash | Rising Voltage, Surf, Grass Knot, Nasty Plot |
| 29 | **Toxtricity** | Punk Rock | Expert Belt | Overdrive, Sludge Bomb, Boomburst, Volt Switch |
| 29 | **Eelektross** | Levitate | Eelektrossite | Thunderbolt, Flamethrower, Giga Drain, Volt Switch |
| 30 | **Zebstrika** | Motor Drive | Life Orb | Volt Switch, Flare Blitz, Supercell Slam, High Horsepower |

### Worker Maynard [Normal] (`tr_319`, `gym_trainer`, Split 4)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 30 | **Graveler** | Sturdy | — | Sandstorm, Rock Slide, Bulldoze, Stealth Rock |
| 31 | **Sandslash** | Sand Rush | — | Earthquake, Rock Slide, X-Scissor, Swords Dance |

### Worker Pasqual [Normal] (`tr_320`, `gym_trainer`, Split 4)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 30 | **Machoke** | Default | — | Low Sweep, Rock Slide, Knock Off, Bulk Up |
| 30 | **Marowak** | Rock Head | — | Bonemerang, Shadow Bone, Rock Slide, Brick Break |
| 31 | **Baltoy** | Default | Smooth Rock | Earth Power, Psybeam, Reflect, Sandstorm |

### Worker Tibor [Normal] (`tr_321`, `gym_trainer`, Split 4)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 30 | **Donphan** | Sturdy | — | Stealth Rock, Bulldoze, Ice Shard, Knock Off |
| 31 | **Krokorok** | Intimidate | — | Crunch, Bulldoze, Rock Tomb, Taunt |

### Worker Noel [Normal] (`tr_324`, `gym_trainer`, Split 4)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 30 | **Golett** | Default | — | Shadow Punch, Stomping Tantrum, DynamicPunch, Rock Polish |
| 31 | **Donphan** | Sturdy | Sitrus Berry | Earthquake, Rock Slide, Ice Shard, Rapid Spin |

### Clay [Normal] (`tr_158`, `gym_leader`, Split 4)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 33 | **Hippowdon** | Sand Stream | Smooth Rock | Stealth Rock, Earthquake, Body Press, Slack Off |
| 33 | **Krokorok** | Intimidate | — | Crunch, Bulldoze, Rock Slide, Taunt |
| 34 | **Seismitoad** | Water Absorb | Rindo Berry | Scald, Earth Power, Sludge Bomb, Protect |
| 34 | **Gliscor** | Poison Heal | — | Acrobatics, Earthquake, U-turn, Roost |
| 35 | **Excadrill** | Sand Rush | Excadrite | Earthquake, Iron Head, Rock Slide, Swords Dance |

### Clay [Challenge] (`tr_768`, `gym_leader`, Split 4)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 33 | **Hippowdon** | Sand Stream | Smooth Rock | Stealth Rock, Earthquake, Body Press, Slack Off |
| 33 | **Mudsdale** | Stamina | Leftovers | High Horsepower, Body Press, Heavy Slam, Rock Slide |
| 34 | **Seismitoad** | Water Absorb | Rindo Berry | Scald, Earth Power, Sludge Bomb, Knock Off |
| 34 | **Gliscor** | Poison Heal | Toxic Orb | Earthquake, Facade, U-turn, Protect |
| 34 | **Krookodile** | Intimidate | Focus Sash | Earthquake, Crunch, Rock Slide, Stealth Rock |
| 35 | **Excadrill** | Sand Rush | Excadrite | High Horsepower, Iron Head, Rock Slide, Swords Dance |

### Hugh [Normal] (`tr_368`, `rival`, Split 4)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 34 | **Scrafty** | Intimidate | Sitrus Berry | Drain Punch, Crunch, Rock Slide, Bulk Up |
| 34 | **Boltund** | Strong Jaw | Expert Belt | Wild Charge, Crunch, Play Rough, Volt Switch |
| 35 | **Emboar** | Intimidate | Life Orb | Flare Blitz, Earthquake, Brick Break, Wild Charge |

### Hugh [Normal] (`tr_369`, `rival`, Split 4)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 34 | **Scrafty** | Intimidate | Sitrus Berry | Drain Punch, Crunch, Rock Slide, Bulk Up |
| 34 | **Boltund** | Strong Jaw | Expert Belt | Wild Charge, Crunch, Play Rough, Volt Switch |
| 35 | **Samurott** | Sharpness | Life Orb | Razor Shell, Sacred Sword, Ice Beam, Flip Turn |

### Hugh [Normal] (`tr_370`, `rival`, Split 4)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 34 | **Scrafty** | Intimidate | Sitrus Berry | Drain Punch, Crunch, Rock Slide, Bulk Up |
| 34 | **Boltund** | Strong Jaw | Expert Belt | Wild Charge, Crunch, Play Rough, Volt Switch |
| 35 | **Serperior** | Adaptability | Life Orb | Giga Drain, Dragon Pulse, Aura Sphere, Glare |

### Pilot Flynn [Normal] (`tr_149`, `gym_trainer`, Split 5)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 37 | **Staraptor** | Intimidate | — | Brave Bird, Close Combat, U-turn, Quick Attack |
| 38 | **Noctowl** | Tinted Lens | — | Air Slash, Psychic, Moonblast, Roost |

### Pilot Winslow [Normal] (`tr_150`, `gym_trainer`, Split 5)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 37 | **Togekiss** | Serene Grace | Sitrus Berry | Tailwind, Air Slash, Dazzling Gleam, Roost |
| 38 | **Sigilyph** | Magic Guard | — | Air Slash, Psychic, Energy Ball, Heat Wave |

### Pilot Ewing [Normal] (`tr_151`, `gym_trainer`, Split 5)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 37 | **Pidgeot** | No Guard | — | Tailwind, Hurricane, Heat Wave, U-turn |
| 38 | **Unfezant** | Gale Wings | — | Brave Bird, Return, U-turn, Tailwind |

### Pilot Chase [Normal] (`tr_152`, `gym_trainer`, Split 5)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 37 | **Mantine** | Water Absorb | — | Scald, Air Slash, Ice Beam, Roost |
| 38 | **Gyarados** | Intimidate | — | Waterfall, Bounce, Crunch, Dragon Dance |

### Pilot Elron [Normal] (`tr_332`, `gym_trainer`, Split 5)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 37 | **Aerodactyl** | Rock Head | — | Rock Slide, Dual Wingbeat, Earthquake, Taunt |
| 38 | **Archeops** | Rock Head | — | Acrobatics, Rock Slide, U-turn, Earth Power |

### Skyla [Normal] (`tr_155`, `gym_leader`, Split 5)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 39 | **Skarmory** | Sturdy | Rocky Helmet | Stealth Rock, Brave Bird, Body Press, Roost |
| 39 | **Talonflame** | Gale Wings | — | Tailwind, Flare Blitz, Brave Bird, U-turn |
| 39 | **Kilowattrel** | Competitive | — | Volt Switch, Air Slash, Thunderbolt, Roost |
| 40 | **Altaria** | Natural Cure | Altarianite | Hyper Voice, Dragon Pulse, Flamethrower, Roost |
| 41 | **Swanna** | No Guard | Expert Belt | Hurricane, Hydro Pump, Ice Beam, Roost |

### Skyla [Challenge] (`tr_769`, `gym_leader`, Split 5)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 39 | **Skarmory** | Sturdy | Rocky Helmet | Stealth Rock, Body Press, Brave Bird, Roost |
| 39 | **Talonflame** | Gale Wings | Heavy-Duty Boots | Tailwind, Flare Blitz, Brave Bird, Will-O-Wisp |
| 40 | **Kilowattrel** | Competitive | Focus Sash | Hurricane, Thunderbolt, Volt Switch, Weather Ball |
| 40 | **Braviary** | Defiant | Choice Scarf | Brave Bird, Close Combat, Iron Head, U-turn |
| 40 | **Altaria** | Natural Cure | Altarianite | Hyper Voice, Dragon Pulse, Fire Blast, Roost |
| 41 | **Swanna** | No Guard | Life Orb | Hurricane, Hydro Pump, Ice Beam, Roost |

### Hugh [Normal] (`tr_378`, `rival`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 41 | **Unfezant** | Gale Wings | Heavy-Duty Boots | Brave Bird, Return, U-turn, Tailwind |
| 41 | **Simipour** | Competitive | Sitrus Berry | Scald, Ice Beam, Grass Knot, Acrobatics |
| 41 | **Bouffalant** | Sap Sipper | Assault Vest | Head Charge, Earthquake, Wild Charge, Megahorn |
| 41 | **Boltund** | Strong Jaw | Expert Belt | Wild Charge, Crunch, Play Rough, Volt Switch |
| 42 | **Scrafty** | Intimidate | Leftovers | Drain Punch, Crunch, Ice Punch, Dragon Dance |
| 43 | **Emboar** | Intimidate | Life Orb | Flare Blitz, Earthquake, Superpower, Wild Charge |

### Hugh [Normal] (`tr_379`, `rival`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 41 | **Unfezant** | Gale Wings | Heavy-Duty Boots | Brave Bird, Return, U-turn, Tailwind |
| 41 | **Simisage** | Tough Claws | Sitrus Berry | Giga Drain, Ice Beam, Grass Knot, Acrobatics |
| 41 | **Bouffalant** | Sap Sipper | Assault Vest | Head Charge, Earthquake, Wild Charge, Megahorn |
| 41 | **Boltund** | Strong Jaw | Expert Belt | Wild Charge, Crunch, Play Rough, Volt Switch |
| 42 | **Scrafty** | Intimidate | Leftovers | Drain Punch, Crunch, Ice Punch, Dragon Dance |
| 43 | **Samurott** | Sharpness | Life Orb | Razor Shell, Ice Beam, Sacred Sword, Protect |

### Hugh [Normal] (`tr_380`, `rival`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 41 | **Unfezant** | Gale Wings | Heavy-Duty Boots | Brave Bird, Return, U-turn, Tailwind |
| 41 | **Simisear** | Solar Power | Sitrus Berry | Flamethrower, Ice Beam, Grass Knot, Acrobatics |
| 41 | **Bouffalant** | Sap Sipper | Assault Vest | Head Charge, Earthquake, Wild Charge, Megahorn |
| 41 | **Boltund** | Strong Jaw | Expert Belt | Wild Charge, Crunch, Play Rough, Volt Switch |
| 42 | **Scrafty** | Intimidate | Leftovers | Drain Punch, Crunch, Ice Punch, Dragon Dance |
| 43 | **Serperior** | Adaptability | Life Orb | Leaf Storm, Dragon Pulse, Hidden Power, Protect |

### Veteran Lucius [Normal] (`tr_381`, `gym_trainer`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 44 | **Gabite** | Default | Eviolite | Earthquake, Dragon Claw, Rock Slide, Stealth Rock |
| 44 | **Zweilous** | Default | Eviolite | Crunch, Dragon Tail, Fire Fang, Body Slam |
| 45 | **Fraxure** | Default | Eviolite | Dragon Dance, Dragon Claw, Iron Head, X-Scissor |

### Veteran Jerry [Normal] (`tr_382`, `gym_trainer`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 45 | **Flapple** | Tough Claws | — | Grav Apple, Dragon Rush, Sucker Punch, U-turn |
| 45 | **Noivern** | Infiltrator | Heavy-Duty Boots | Draco Meteor, Hurricane, Flamethrower, U-turn |
| 46 | **Druddigon** | Rough Skin | Rocky Helmet | Dragon Claw, Fire Punch, Sucker Punch, Glare |

### Veteran Rhona [Normal] (`tr_383`, `gym_trainer`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 45 | **Appletun** | Thick Fat | Leftovers | Apple Acid, Dragon Pulse, Recover, Leech Seed |
| 45 | **Sliggoo** | Default | Eviolite | Dragon Pulse, Muddy Water, Sludge Bomb, Acid Armor |
| 46 | **Druddigon** | Rough Skin | Assault Vest | Outrage, Earthquake, Iron Head, Gunk Shot |

### Veteran Ron [Normal] (`tr_384`, `gym_trainer`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 45 | **Tatsugiri** | Storm Drain | Focus Sash | Draco Meteor, Muddy Water, Icy Wind, Nasty Plot |
| 45 | **Drakloak** | Default | Eviolite | Dragon Pulse, Hex, Will-O-Wisp, U-turn |
| 46 | **Druddigon** | Rough Skin | Sitrus Berry | Dragon Claw, Superpower, Fire Punch, Stealth Rock |

### Veteran Denae [Normal] (`tr_385`, `gym_trainer`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 45 | **Cyclizar** | Regenerator | Heavy-Duty Boots | Dragon Claw, Rapid Spin, U-turn, Knock Off |
| 45 | **Duraludon** | Default | Assault Vest | Flash Cannon, Dragon Pulse, Body Press, Thunderbolt |
| 46 | **Druddigon** | Rough Skin | Life Orb | Dragon Claw, Iron Head, Earthquake, Sucker Punch |

### Drayden [Normal] (`tr_159`, `gym_leader`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 45 | **Druddigon** | Rough Skin | Rocky Helmet | Stealth Rock, Glare, Dragon Tail, Fire Punch |
| 45 | **Flygon** | Tinted Lens | — | Earthquake, Scale Shot, U-turn, Stone Edge |
| 45 | **Goodra** | Sap Sipper | — | Draco Meteor, Surf, Sludge Bomb, Flamethrower |
| 46 | **Drampa** | Berserk | Drampanite | Hyper Voice, Dragon Pulse, Flamethrower, Roost |
| 47 | **Haxorus** | Mold Breaker | Lum Berry | Scale Shot, Iron Head, Earthquake, Dragon Dance |

### Drayden [Challenge] (`tr_770`, `gym_leader`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 45 | **Druddigon** | Rough Skin | Rocky Helmet | Stealth Rock, Glare, Dragon Tail, Gunk Shot |
| 45 | **Flygon** | Tinted Lens | Choice Scarf | Earthquake, Outrage, U-turn, Stone Edge |
| 46 | **Goodra** | Regenerator | Assault Vest | Draco Meteor, Sludge Wave, Fire Blast, Surf |
| 46 | **Kommo-o** | Bulletproof | Expert Belt | Scale Shot, Body Press, Iron Head, Dragon Dance |
| 46 | **Drampa** | Berserk | Drampanite | Hyper Voice, Draco Meteor, Fire Blast, Focus Blast |
| 47 | **Haxorus** | Mold Breaker | Focus Sash | Scale Shot, Iron Head, Earthquake, Dragon Dance |

### Zinzolin [Normal] (`tr_704`, `evil_boss`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 43 | **Abomasnow** | Snow Warning | Icy Rock | Blizzard, Giga Drain, Aurora Veil, Ice Shard |
| 43 | **Cryogonal** | Levitate | Heavy-Duty Boots | Freeze-Dry, Flash Cannon, Recover, Rapid Spin |
| 43 | **Avalugg** | Sturdy | Leftovers | Avalanche, Body Press, Recover, Iron Defense |
| 44 | **Weavile** | Technician | Life Orb | Icicle Crash, Night Slash, Ice Shard, Low Kick |

### Zinzolin [Normal] (`tr_584`, `evil_boss`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 47 | **Abomasnow** | Snow Warning | Light Clay | Blizzard, Wood Hammer, Aurora Veil, Ice Shard |
| 47 | **Cryogonal** | Levitate | Heavy-Duty Boots | Freeze-Dry, Blizzard, Flash Cannon, Recover |
| 47 | **Cetitan** | Slush Rush | Sitrus Berry | Icicle Crash, Liquidation, Earthquake, Ice Shard |
| 48 | **Weavile** | Technician | Focus Sash | Triple Axel, Knock Off, Ice Shard, Swords Dance |

### Shadow Triad [Normal] (`tr_583`, `evil_boss`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 46 | **Sneasler** | Unburden | Focus Sash | Close Combat, Dire Claw, Acrobatics, U-turn |
| 46 | **Bisharp** | Defiant | Eviolite | Iron Head, Sucker Punch, Night Slash, Swords Dance |
| 46 | **Absol** | Sharpness | Absolite | Night Slash, Play Rough, Close Combat, Swords Dance |
| 47 | **Kingambit** | Default | BlackGlasses | Kowtow Cleave, Iron Head, Sucker Punch, Low Kick |

### Swimmer Kyle [Normal] (`tr_308`, `gym_trainer`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 47 | **Pelipper** | Drizzle | Damp Rock | Scald, Hurricane, U-turn, Roost |
| 47 | **Swanna** | No Guard | — | Surf, Hurricane, Ice Beam, Roost |
| 48 | **Cramorant** | Gulp Missile | Sitrus Berry | Surf, Hurricane, Ice Beam, Roost |

### Swimmer Kaoru [Normal] (`tr_309`, `gym_trainer`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 47 | **Toxapex** | Regenerator | Black Sludge | Scald, Toxic, Recover, Baneful Bunker |
| 48 | **Clawitzer** | Mega Launcher | Expert Belt | Water Pulse, Dark Pulse, Aura Sphere, Ice Beam |

### Swimmer Harold [Normal] (`tr_310`, `gym_trainer`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 47 | **Grapploct** | Iron Fist | Leftovers | Drain Punch, Liquidation, Ice Punch, Bulk Up |
| 48 | **Octillery** | Sniper | Expert Belt | Hydro Pump, Ice Beam, Flamethrower, Energy Ball |

### Swimmer Desiree [Normal] (`tr_311`, `gym_trainer`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 47 | **Lapras** | Water Absorb | Leftovers | Surf, Dragon Pulse, Freeze-Dry, Thunderbolt |
| 48 | **Milotic** | Marvel Scale | Flame Orb | Scald, Moonblast, Ice Beam, Recover |

### Marlon [Normal] (`tr_160`, `gym_leader`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 50 | **Pelipper** | Drizzle | Damp Rock | Weather Ball, Hurricane, U-turn, Roost |
| 50 | **Barraskewda** | Swift Swim | — | Liquidation, Close Combat, Poison Jab, Flip Turn |
| 50 | **Carracosta** | Sturdy | White Herb | Shell Smash, Waterfall, Rock Slide, Aqua Jet |
| 51 | **Wailord** | Multiscale | — | Water Spout, Ice Beam, Heavy Slam, Protect |
| 51 | **Starmie** | Natural Cure | Starminite | Surf, Psychic, Ice Beam, Recover |
| 52 | **Jellicent** | Water Absorb | Sitrus Berry | Water Spout, Shadow Ball, Ice Beam, Recover |

### Marlon [Challenge] (`tr_771`, `gym_leader`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 50 | **Pelipper** | Drizzle | Damp Rock | Weather Ball, Hurricane, U-turn, Roost |
| 50 | **Barraskewda** | Swift Swim | Choice Band | Wave Crash, Close Combat, Ice Fang, Flip Turn |
| 50 | **Carracosta** | Sturdy | White Herb | Shell Smash, Liquidation, Stone Edge, Aqua Jet |
| 51 | **Kingdra** | Swift Swim | Life Orb | Hydro Pump, Dragon Pulse, Ice Beam, Hurricane |
| 51 | **Starmie** | Analytic | Starminite | Hydro Pump, Psychic, Thunder, Ice Beam |
| 52 | **Jellicent** | Water Absorb | Leftovers | Scald, Hex, Will-O-Wisp, Recover |

### Zinzolin [Normal] (`tr_497`, `evil_boss`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 51 | **Abomasnow** | Snow Warning | Light Clay | Blizzard, Giga Drain, Aurora Veil, Ice Shard |
| 51 | **Cryogonal** | Levitate | Heavy-Duty Boots | Freeze-Dry, Flash Cannon, Recover, Rapid Spin |
| 51 | **Avalugg** | Sturdy | Leftovers | Avalanche, Body Press, Recover, Iron Defense |
| 51 | **Cetitan** | Slush Rush | Sitrus Berry | Icicle Crash, Liquidation, Earthquake, Belly Drum |
| 52 | **Weavile** | Technician | Life Orb | Triple Axel, Knock Off, Ice Shard, Low Kick |

### Shadow Triad [Normal] (`tr_348`, `evil_boss`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 51 | **Sneasler** | Unburden | Focus Sash | Close Combat, Dire Claw, Acrobatics, U-turn |
| 51 | **Scizor** | Technician | Life Orb | Bullet Punch, U-turn, Close Combat, Swords Dance |
| 51 | **Kingambit** | Default | Leftovers | Kowtow Cleave, Iron Head, Sucker Punch, Swords Dance |
| 52 | **Malamar** | Contrary | Leftovers | Superpower, Night Slash, Psycho Cut, Rock Slide |

### Shadow Triad [Normal] (`tr_498`, `evil_boss`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 51 | **Ninjask** | Speed Boost | Focus Sash | U-turn, Dual Wingbeat, Protect, Swords Dance |
| 51 | **Escavalier** | Overcoat | Assault Vest | Megahorn, Iron Head, Close Combat, Knock Off |
| 51 | **Bisharp** | Defiant | Eviolite | Iron Head, Sucker Punch, Brick Break, Swords Dance |
| 52 | **Accelgor** | Sheer Force | Choice Specs | Bug Buzz, Dark Pulse, Energy Ball, U-turn |

### Shadow Triad [Normal] (`tr_499`, `evil_boss`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 51 | **Sableye** | Prankster | Leftovers | Will-O-Wisp, Knock Off, Recover, Taunt |
| 51 | **Dusknoir** | Iron Fist | Assault Vest | Shadow Sneak, Shadow Punch, Drain Punch, Earthquake |
| 51 | **Gengar** | Levitate | Focus Sash | Shadow Ball, Sludge Wave, Focus Blast, Nasty Plot |
| 52 | **Banette** | Prankster | Banettite | Shadow Claw, Double-Edge, Sucker Punch, Will-O-Wisp |

### Colress [Normal] (`tr_344`, `evil_boss`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 53 | **Magnezone** | Sturdy | Terrain Extender | Elec. Terrain, Volt Switch, Flash Cannon, Body Press |
| 53 | **Vikavolt** | Levitate | Heavy-Duty Boots | Bug Buzz, Rising Voltage, Energy Ball, Sticky Web |
| 53 | **Rotom (F2)** | Default | Leftovers | Volt Switch, Hydro Pump, Will-O-Wisp, Pain Split |
| 54 | **Beheeyem** | Analytic | Leftovers | Psychic, Rising Voltage, Energy Ball, Recover |
| 54 | **Metagross** | Clear Body | Metagrossite | Meteor Mash, Earthquake, Ice Punch, Bullet Punch |
| 55 | **Klinklang** | Clear Body | Life Orb | Shift Gear, Gear Grind, Wild Charge, Facade |

### Ghetsis [Normal] (`tr_345`, `evil_boss`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 55 | **Cofagrigus** | Mummy | Leftovers | Will-O-Wisp, Hex, Flash Cannon, Body Press |
| 55 | **Seismitoad** | Water Absorb | Rindo Berry | Stealth Rock, Scald, Earth Power, Sludge Bomb |
| 55 | **Toxicroak** | Dry Skin | Focus Sash | Drain Punch, Gunk Shot, Sucker Punch, Swords Dance |
| 56 | **Eelektross** | Levitate | Assault Vest | Volt Switch, Scald, Flamethrower, Giga Drain |
| 56 | **Malamar** | Contrary | Malamarite | Superpower, Knock Off, Psycho Cut, Rock Slide |
| 57 | **Hydreigon** | Levitate | Life Orb | Draco Meteor, Dark Pulse, Fire Blast, Flash Cannon |

### Hugh [Normal] (`tr_684`, `rival`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 57 | **Unfezant** | Gale Wings | Heavy-Duty Boots | Brave Bird, Return, U-turn, Tailwind |
| 57 | **Simipour** | Competitive | Focus Sash | Hydro Pump, Ice Beam, Grass Knot, Nasty Plot |
| 57 | **Bouffalant** | Sap Sipper | Assault Vest | Head Charge, Earthquake, Wild Charge, Close Combat |
| 57 | **Boltund** | Strong Jaw | Choice Scarf | Wild Charge, Crunch, Play Rough, Volt Switch |
| 58 | **Scrafty** | Intimidate | Scraftinite | Drain Punch, Crunch, Ice Punch, Dragon Dance |
| 59 | **Emboar** | Intimidate | Life Orb | Flare Blitz, Headlong Rush, Superpower, Wild Charge |

### Hugh [Normal] (`tr_685`, `rival`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 57 | **Unfezant** | Gale Wings | Heavy-Duty Boots | Brave Bird, Return, U-turn, Tailwind |
| 57 | **Simisage** | Tough Claws | Focus Sash | Leaf Storm, Ice Beam, Grass Knot, Nasty Plot |
| 57 | **Bouffalant** | Sap Sipper | Assault Vest | Head Charge, Earthquake, Wild Charge, Close Combat |
| 57 | **Boltund** | Strong Jaw | Choice Scarf | Wild Charge, Crunch, Play Rough, Volt Switch |
| 58 | **Scrafty** | Intimidate | Scraftinite | Drain Punch, Crunch, Ice Punch, Dragon Dance |
| 59 | **Samurott** | Sharpness | Life Orb | Liquidation, Sacred Sword, Ice Beam, Protect |

### Hugh [Normal] (`tr_686`, `rival`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 57 | **Unfezant** | Gale Wings | Heavy-Duty Boots | Brave Bird, Return, U-turn, Tailwind |
| 57 | **Simisear** | Solar Power | Focus Sash | Fire Blast, Ice Beam, Grass Knot, Nasty Plot |
| 57 | **Bouffalant** | Sap Sipper | Assault Vest | Head Charge, Earthquake, Wild Charge, Close Combat |
| 57 | **Boltund** | Strong Jaw | Choice Scarf | Wild Charge, Crunch, Play Rough, Volt Switch |
| 58 | **Scrafty** | Intimidate | Scraftinite | Drain Punch, Crunch, Ice Punch, Dragon Dance |
| 59 | **Serperior** | Adaptability | Life Orb | Leaf Storm, Dragon Pulse, Glare, Protect |

### Shauntal [Normal] (`tr_38`, `elite_four`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 58 | **Cofagrigus** | Mummy | Leftovers | Will-O-Wisp, Hex, Flash Cannon, Body Press |
| 58 | **Golurk** | No Guard | — | Earthquake, Poltergeist, DynamicPunch, Rock Slide |
| 58 | **Drifblim** | Aftermath | — | Shadow Ball, Air Slash, Will-O-Wisp, Calm Mind |
| 59 | **Gengar** | Levitate | — | Shadow Ball, Sludge Wave, Focus Blast, Dazzling Gleam |
| 60 | **Chandelure** | Flash Fire | Chandelurite | Fire Blast, Shadow Ball, Energy Ball, Trick Room |

### Shauntal [Challenge] (`tr_772`, `elite_four`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 58 | **Cofagrigus** | Mummy | Leftovers | Will-O-Wisp, Hex, Flash Cannon, Body Press |
| 58 | **Golurk** | No Guard | Choice Band | Earthquake, Poltergeist, DynamicPunch, Ice Punch |
| 59 | **Dragapult** | Infiltrator | Heavy-Duty Boots | Dragon Darts, Hex, Will-O-Wisp, U-turn |
| 59 | **Annihilape** | Defiant | Leftovers | Rage Fist, Drain Punch, Bulk Up, Taunt |
| 59 | **Gengar** | Levitate | Focus Sash | Shadow Ball, Sludge Wave, Focus Blast, Nasty Plot |
| 60 | **Chandelure** | Infiltrator | Chandelurite | Overheat, Shadow Ball, Energy Ball, Flame Charge |

### Grimsley [Normal] (`tr_40`, `elite_four`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 58 | **Liepard** | Prankster | Focus Sash | Fake Out, Knock Off, Encore, U-turn |
| 58 | **Krookodile** | Intimidate | — | Earthquake, Knock Off, Stone Edge, Stealth Rock |
| 58 | **Scrafty** | Intimidate | Leftovers | Drain Punch, Crunch, Ice Punch, Dragon Dance |
| 59 | **Weavile** | Technician | — | Icicle Crash, Knock Off, Ice Shard, Low Kick |
| 60 | **Absol** | Sharpness | Absolite | Night Slash, Play Rough, Close Combat, Swords Dance |

### Grimsley [Challenge] (`tr_773`, `elite_four`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 58 | **Liepard** | Prankster | Focus Sash | Fake Out, Thunder Wave, Encore, Parting Shot |
| 58 | **Krookodile** | Moxie | Choice Scarf | Earthquake, Crunch, Close Combat, Stone Edge |
| 59 | **Scrafty** | Intimidate | Sitrus Berry | Drain Punch, Knock Off, Iron Head, Dragon Dance |
| 59 | **Weavile** | Technician | Life Orb | Triple Axel, Knock Off, Ice Shard, Swords Dance |
| 59 | **Kingambit** | Supreme Overlord | Leftovers | Kowtow Cleave, Iron Head, Sucker Punch, Swords Dance |
| 60 | **Absol** | Sharpness | Absolite | Night Slash, Play Rough, Close Combat, Knock Off |

### Marshal [Normal] (`tr_39`, `elite_four`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 58 | **Throh** | Guts | Leftovers | Storm Throw, Knock Off, Earthquake, Bulk Up |
| 58 | **Sawk** | Sturdy | — | Close Combat, Stone Edge, Poison Jab, Knock Off |
| 58 | **Mienshao** | Regenerator | — | Hi Jump Kick, U-turn, Knock Off, Fake Out |
| 59 | **Lucario** | Adaptability | Lucarionite | Close Combat, Meteor Mash, Bullet Punch, Swords Dance |
| 60 | **Conkeldurr** | Guts | Flame Orb | Drain Punch, Mach Punch, Knock Off, Facade |

### Marshal [Challenge] (`tr_774`, `elite_four`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 58 | **Mienshao** | Regenerator | Focus Sash | Close Combat, U-turn, Knock Off, Fake Out |
| 58 | **Sawk** | Sturdy | Choice Scarf | Close Combat, Stone Edge, Ice Punch, Earthquake |
| 59 | **Hawlucha** | Unburden | White Herb | Acrobatics, Close Combat, Iron Head, Swords Dance |
| 59 | **Annihilape** | Defiant | Leftovers | Rage Fist, Drain Punch, Ice Punch, Bulk Up |
| 59 | **Lucario** | Adaptability | Lucarionite | Aura Sphere, Flash Cannon, Vacuum Wave, Nasty Plot |
| 60 | **Conkeldurr** | Guts | Flame Orb | Drain Punch, Mach Punch, Ice Punch, Facade |

### Caitlin [Normal] (`tr_41`, `elite_four`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 58 | **Musharna** | Synchronize | Leftovers | Psychic Noise, Moonblast, Calm Mind, Moonlight |
| 58 | **Sigilyph** | Magic Guard | — | Air Slash, Psyshock, Heat Wave, Roost |
| 58 | **Reuniclus** | Magic Guard | Leftovers | Psychic Noise, Focus Blast, Shadow Ball, Recover |
| 59 | **Metagross** | Clear Body | — | Meteor Mash, Earthquake, Ice Punch, Bullet Punch |
| 60 | **Gardevoir** | Trace | Gardevoirite | Hyper Voice, Psyshock, Focus Blast, Calm Mind |

### Caitlin [Challenge] (`tr_775`, `elite_four`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 58 | **Indeedee** | Psychic Surge | Terrain Extender | Psychic, Dazzling Gleam, Mystical Fire, Hyper Voice |
| 58 | **Sigilyph** | Magic Guard | Life Orb | Psychic, Air Slash, Heat Wave, Calm Mind |
| 59 | **Reuniclus** | Magic Guard | Life Orb | Psychic Noise, Focus Blast, Calm Mind, Recover |
| 59 | **Gothitelle** | Competitive | Focus Sash | Psychic Noise, Dark Pulse, Thunderbolt, Nasty Plot |
| 59 | **Metagross** | Clear Body | Assault Vest | Meteor Mash, Earthquake, ThunderPunch, Bullet Punch |
| 60 | **Gardevoir** | Trace | Gardevoirite | Hyper Voice, Psyshock, Mystical Fire, Calm Mind |

### Iris [Normal] (`tr_341`, `champion`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 60 | **Hydreigon** | Default | — | Draco Meteor, Dark Pulse, Flamethrower, Flash Cannon |
| 60 | **Druddigon** | Rough Skin | — | Stealth Rock, Dragon Tail, Fire Punch, Gunk Shot |
| 60 | **Goodra** | Sap Sipper | Assault Vest | Dragon Pulse, Surf, Sludge Bomb, Ice Beam |
| 61 | **Kommo-o** | Bulletproof | Sitrus Berry | Close Combat, Scale Shot, Poison Jab, Dragon Dance |
| 61 | **Dragonite** | Multiscale | Heavy-Duty Boots | ExtremeSpeed, Outrage, Earthquake, Fire Punch |
| 62 | **Haxorus** | Mold Breaker | Focus Sash | Scale Shot, Iron Head, Earthquake, Dragon Dance |

### Iris [Challenge] (`tr_776`, `champion`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 60 | **Hydreigon** | Default | Choice Scarf | Draco Meteor, Dark Pulse, Fire Blast, U-turn |
| 60 | **Goodra** | Gooey | Assault Vest | Draco Meteor, Surf, Thunderbolt, Sludge Wave |
| 61 | **Kommo-o** | Bulletproof | Lum Berry | Drain Punch, Scale Shot, Iron Head, Dragon Dance |
| 61 | **Salamence** | Intimidate | Salamencite | Double-Edge, Earthquake, Dragon Dance, Roost |
| 61 | **Dragonite** | Multiscale | Heavy-Duty Boots | ExtremeSpeed, Dragon Claw, Earthquake, Dragon Dance |
| 62 | **Haxorus** | Mold Breaker | Focus Sash | Scale Shot, Iron Head, Earthquake, Dragon Dance |

### Twins Lia & Lily [Normal] (`tr_175`, `regular`, Split 0)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 10 | **Nidoran F** | Default | — | Growl, Scratch, Tail Whip, Double Kick |
| 10 | **Nidoran M** | Default | — | Leer, Peck, Focus Energy, Double Kick |
| 11 | **Volbeat** | Prankster | — | Round, Quick Attack, Confuse Ray, Thunder Wave |
| 11 | **Illumise** | Prankster | — | Covet, Disarming Voice, Charm, Sweet Scent |

### Boss Trainer Harmon [Normal] (`tr_197`, `regular`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 78 | **Torterra** | Bulletproof | Leftovers | Wood Hammer, Earthquake, Stone Edge, Rock Polish |
| 78 | **Arcanine** | Default | Choice Band | Flare Blitz, ExtremeSpeed, Wild Charge, Close Combat |
| 78 | **Thundurus** | Prankster | Life Orb | Thunderbolt, Focus Blast, Grass Knot, Nasty Plot |
| 79 | **Venusaur** | Thick Fat | Venusaurite | Giga Drain, Sludge Bomb, Synthesis, Leech Seed |

### Infielder Connor [Normal] (`tr_232`, `regular`, Split 3)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 24 | **Staravia** | Default | — | Wing Attack, Quick Attack, Aerial Ace, Endeavor |
| 24 | **Sandile** | Default | — | Assurance, Bulldoze, Bite, Sand Tomb |
| 26 | **Electrode** | Aftermath | — | Spark, Flash Cannon, Screech, Charge Beam |

### Hiker Teppei [Normal] (`tr_487`, `regular`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 65 | **Mawile** | Intimidate | Sitrus Berry | Play Rough, Iron Head, Sucker Punch, Swords Dance |
| 65 | **Bastiodon** | Bulletproof | Leftovers | Iron Head, Rock Slide, Stealth Rock, Iron Defense |
| 66 | **Aggron** | Rock Head | Assault Vest | Iron Head, Body Press, Earthquake, Stone Edge |

### Hiker Manuel [Normal] (`tr_488`, `regular`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 65 | **Swoobat** | Simple | Sitrus Berry | Air Slash, Psychic, Calm Mind, Roost |
| 65 | **Donphan** | Sturdy | Leftovers | Earthquake, Ice Shard, Knock Off, Rapid Spin |
| 66 | **Golem** | Rock Head | Soft Sand | Earthquake, Stone Edge, Sucker Punch, Explosion |

### Psychic Dua [Normal] (`tr_510`, `regular`, Split 2)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 22 | **Kirlia** | Default | — | Confusion, Magical Leaf, Draining Kiss, Calm Mind |
| 22 | **Mime Jr.** | Default | — | Encore, Light Screen, Reflect, Psybeam |
| 23 | **Gothita** | Default | — | Psybeam, Faint Attack, Psyshock, Fake Tears |

### Nurse Mariah [Normal] (`tr_670`, `regular`, Split 2)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 22 | **Steenee** | Default | — | Rapid Spin, Magical Leaf, Razor Leaf, Sweet Scent |
| 22 | **Audino** | Regenerator | — | Disarming Voice, Secret Power, Refresh, Light Screen |
| 23 | **Clefairy** | Default | — | Disarming Voice, Magical Leaf, Wish, Sing |
| 23 | **Chansey** | Default | — | Pound, DoubleSlap, Softboiled, Refresh |

### Lass Diana [Normal] (`tr_700`, `regular`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 55 | **Hippowdon** | Sand Stream | Leftovers | Earthquake, Rock Slide, Crunch, Slack Off |
| 55 | **Stoutland** | Sand Rush | Sitrus Berry | Retaliate, Crunch, Fire Fang, Wild Charge |
| 56 | **Sandslash** | Sand Rush | Soft Sand | Earthquake, Stone Edge, X-Scissor, Swords Dance |

### Rood [Normal] (`tr_346`, `evil_boss`, Split 4)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 30 | **Swoobat** | Simple | Sitrus Berry | Air Slash, Psyshock, Calm Mind, Roost |
| 30 | **Bronzong** | Levitate | Light Clay | Extrasensory, Gyro Ball, Stealth Rock, Reflect |
| 31 | **Slowking** | Regenerator | Leftovers | Scald, Psychic, Ice Beam, Slack Off |
| 32 | **Stoutland** | Intimidate | Sitrus Berry | Return, Crunch, Play Rough, Work Up |

### Subway Boss Ingo [Normal] (`tr_732`, `rival`, Split 3)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 26 | **Carkol** | Default | Eviolite | Rock Slide, Flame Charge, Rapid Spin, Protect |
| 26 | **Accelgor** | Unburden | Focus Sash | Bug Buzz, Dark Pulse, Giga Drain, U-turn |
| 27 | **Boldore** | Sturdy | Sitrus Berry | Rock Slide, Earthquake, Heavy Slam, Protect |

### Subway Boss Emmet [Normal] (`tr_733`, `rival`, Split 3)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 26 | **Escavalier** | Overcoat | Leftovers | X-Scissor, Iron Head, Knock Off, Protect |
| 26 | **Bellibolt** | Electromorphosis | Sitrus Berry | Parabolic Charge, Volt Switch, Mud Shot, Slack Off |
| 27 | **Gurdurr** | Guts | Eviolite | Drain Punch, Mach Punch, Rock Slide, Bulk Up |

### Shauntal [Normal] (`tr_143`, `elite_four`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 70 | **Froslass** | Cursed Body | Focus Sash | Nasty Plot, Ice Beam, Shadow Ball, Destiny Bond |
| 70 | **Cofagrigus** | Purifying Salt | — | Will-O-Wisp, Hex, Flash Cannon, Body Press |
| 71 | **Dragapult** | Default | — | Dragon Darts, Shadow Ball, Flamethrower, U-turn |
| 71 | **Spectrier** | Default | Life Orb | Shadow Ball, Dark Pulse, Will-O-Wisp, Calm Mind |
| 71 | **Gengar** | Levitate | Gengarite | Shadow Ball, Sludge Wave, Focus Blast, Nasty Plot |
| 72 | **Chandelure** | Infiltrator | Focus Sash | Fire Blast, Shadow Ball, Energy Ball, Trick Room |

### Shauntal [Challenge] (`tr_777`, `elite_four`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 71 | **Froslass** | Cursed Body | Focus Sash | Nasty Plot, Blizzard, Shadow Ball, Taunt |
| 71 | **Annihilape** | Defiant | Leftovers | Rage Fist, Drain Punch, Ice Punch, Bulk Up |
| 72 | **Dragapult** | Default | Heavy-Duty Boots | Dragon Darts, Hex, Will-O-Wisp, U-turn |
| 72 | **Spectrier** | Default | Life Orb | Shadow Ball, Hex, Will-O-Wisp, Nasty Plot |
| 72 | **Gengar** | Levitate | Gengarite | Shadow Ball, Sludge Wave, Focus Blast, Dazzling Gleam |
| 73 | **Chandelure** | Infiltrator | Focus Sash | Overheat, Shadow Ball, Energy Ball, Flame Charge |

### Marshal [Normal] (`tr_144`, `elite_four`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 70 | **Throh** | Guts | Leftovers | Storm Throw, Knock Off, Earthquake, Bulk Up |
| 70 | **Machamp** | No Guard | — | DynamicPunch, Knock Off, Bullet Punch, Stone Edge |
| 71 | **Mienshao** | Regenerator | — | Close Combat, U-turn, Knock Off, Fake Out |
| 71 | **Urshifu** | Default | Choice Band | Close Combat, Sucker Punch, Iron Head, U-turn |
| 71 | **Lucario** | Adaptability | Lucarionite | Close Combat, Meteor Mash, Bullet Punch, Swords Dance |
| 72 | **Conkeldurr** | Guts | Flame Orb | Drain Punch, Mach Punch, Knock Off, Facade |

### Marshal [Challenge] (`tr_779`, `elite_four`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 71 | **Mienshao** | Regenerator | Focus Sash | Close Combat, U-turn, Knock Off, Fake Out |
| 71 | **Annihilape** | Defiant | Leftovers | Rage Fist, Drain Punch, Ice Punch, Bulk Up |
| 72 | **Iron Hands** | Default | Assault Vest | Drain Punch, Supercell Slam, Ice Punch, Fake Out |
| 72 | **Urshifu** | Default | Choice Scarf | Close Combat, Sucker Punch, Poison Jab, U-turn |
| 72 | **Lucario** | Adaptability | Lucarionite | Aura Sphere, Flash Cannon, Vacuum Wave, Nasty Plot |
| 73 | **Conkeldurr** | Guts | Flame Orb | Drain Punch, Mach Punch, Ice Punch, Facade |

### Grimsley [Normal] (`tr_145`, `elite_four`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 70 | **Liepard** | Prankster | Focus Sash | Fake Out, Thunder Wave, Encore, Parting Shot |
| 70 | **Tyranitar** | Sand Stream | — | Stealth Rock, Rock Blast, Knock Off, Earthquake |
| 71 | **Houndoom** | Flash Fire | — | Fire Blast, Dark Pulse, Sludge Bomb, Nasty Plot |
| 71 | **Kingambit** | Supreme Overlord | Leftovers | Kowtow Cleave, Iron Head, Sucker Punch, Swords Dance |
| 71 | **Yveltal** | Default | Heavy-Duty Boots | Oblivion Wing, Dark Pulse, Heat Wave, Sucker Punch |
| 72 | **Absol** | Sharpness | Absolite | Night Slash, Play Rough, Close Combat, Swords Dance |

### Grimsley [Challenge] (`tr_778`, `elite_four`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 71 | **Grimmsnarl** | Prankster | Light Clay | Reflect, Light Screen, Spirit Break, Parting Shot |
| 71 | **Tyranitar** | Sand Stream | Chople Berry | Rock Blast, Knock Off, Earthquake, Dragon Dance |
| 72 | **Weavile** | Technician | Focus Sash | Triple Axel, Knock Off, Ice Shard, Swords Dance |
| 72 | **Kingambit** | Supreme Overlord | Leftovers | Kowtow Cleave, Iron Head, Sucker Punch, Swords Dance |
| 72 | **Yveltal** | Default | Life Orb | Oblivion Wing, Dark Pulse, Focus Blast, U-turn |
| 73 | **Absol** | Sharpness | Absolite | Night Slash, Play Rough, Close Combat, Knock Off |

### Caitlin [Normal] (`tr_146`, `elite_four`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 70 | **Musharna** | Magic Bounce | Leftovers | Psychic Noise, Moonblast, Calm Mind, Moonlight |
| 70 | **Gothitelle** | Competitive | — | Psychic, Dark Pulse, Thunderbolt, Calm Mind |
| 71 | **Gallade** | Sharpness | — | Sacred Sword, Psycho Cut, Leaf Blade, Night Slash |
| 71 | **Reuniclus** | Magic Guard | Leftovers | Psychic Noise, Focus Blast, Shadow Ball, Recover |
| 71 | **Metagross** | Clear Body | Assault Vest | Psychic Fangs, Meteor Mash, Body Press, Bullet Punch |
| 72 | **Gardevoir** | Trace | Gardevoirite | Hyper Voice, Psyshock, Mystical Fire, Calm Mind |

### Caitlin [Challenge] (`tr_780`, `elite_four`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 71 | **Tapu Lele** | Psychic Surge | Choice Scarf | Psychic, Moonblast, Focus Blast, Energy Ball |
| 71 | **Gallade** | Sharpness | Focus Sash | Sacred Sword, Psycho Cut, Night Slash, Swords Dance |
| 72 | **Reuniclus** | Magic Guard | Life Orb | Psychic Noise, Focus Blast, Calm Mind, Recover |
| 72 | **Gothitelle** | Competitive | Leftovers | Psychic Noise, Dark Pulse, Thunderbolt, Nasty Plot |
| 72 | **Metagross** | Clear Body | Assault Vest | Psychic Fangs, Meteor Mash, Body Press, Bullet Punch |
| 73 | **Gardevoir** | Trace | Gardevoirite | Hyper Voice, Psyshock, Focus Blast, Calm Mind |

### Iris [Normal] (`tr_536`, `champion`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 71 | **Druddigon** | Rough Skin | Rocky Helmet | Stealth Rock, Glare, Dragon Tail, Fire Punch |
| 71 | **Hydreigon** | Default | — | Draco Meteor, Dark Pulse, Fire Blast, Flash Cannon |
| 72 | **Salamence** | Intimidate | — | Double-Edge, Earthquake, Dragon Dance, Roost |
| 72 | **Dragonite** | Multiscale | Heavy-Duty Boots | Scale Shot, Ice Spinner, ExtremeSpeed, Dragon Dance |
| 73 | **Rayquaza** ✨ *(Shiny)* | Default | Life Orb | Dragon Ascent, ExtremeSpeed, Earthquake, Fire Blast |
| 74 | **Haxorus** | Mold Breaker | Focus Sash | Scale Shot, Iron Head, Earthquake, Dragon Dance |

### Iris [Challenge] (`tr_781`, `champion`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 72 | **Hydreigon** | Default | Choice Scarf | Draco Meteor, Dark Pulse, Fire Blast, U-turn |
| 72 | **Kommo-o** | Bulletproof | Lum Berry | Close Combat, Dragon Claw, Iron Head, Dragon Dance |
| 73 | **Salamence** | Intimidate | Salamencite | Double-Edge, Earthquake, Dragon Dance, Roost |
| 73 | **Dragonite** | Multiscale | Heavy-Duty Boots | Scale Shot, Ice Spinner, ExtremeSpeed, Dragon Dance |
| 74 | **Rayquaza** ✨ *(Shiny)* | Default | Life Orb | Dragon Ascent, ExtremeSpeed, Earthquake, Dragon Dance |
| 75 | **Haxorus** | Mold Breaker | Focus Sash | Scale Shot, Iron Head, Earthquake, Dragon Dance |

### Ace Trainer Summer [Normal] (`tr_313`, `Route Foreshadowing (Rain)`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 41 | **Pelipper** | Drizzle | Damp Rock | Weather Ball, Hurricane, U-turn, Roost |
| 41 | **Greninja** | Protean | — | Surf, Dark Pulse, Ice Beam, U-turn |
| 42 | **Starmie** | Natural Cure | — | Surf, Psychic, Thunder, Flip Turn |

### Black Belt Wesley [Normal] (`tr_730`, `Route Fighting Showcase`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 41 | **Hitmonlee** | Reckless | — | Hi Jump Kick, Knock Off, Stone Edge, Mach Punch |
| 41 | **Hitmonchan** | Iron Fist | — | Drain Punch, Ice Punch, ThunderPunch, Mach Punch |
| 42 | **Conkeldurr** | Iron Fist | Sitrus Berry | Drain Punch, Mach Punch, Ice Punch, Rock Slide |

### Ace Trainer Angi [Normal] (`tr_133`, `Route Redux Showcase (Fairy/Grass & Scrappy)`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 42 | **Florges** | Grassy Surge | — | Moonblast, Giga Drain, Synthesis, Calm Mind |
| 42 | **Lopunny** | Scrappy | — | Close Combat, Return, Fake Out, Triple Axel |
| 43 | **Chandelure** | Infiltrator | Sitrus Berry | Flamethrower, Shadow Ball, Energy Ball, Will-O-Wisp |

### Black Belt Jeriel [Normal] (`tr_300`, `Route Fighting Striker`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 43 | **Breloom** | Technician | — | Mach Punch, Bullet Seed, Rock Tomb, Spore |
| 43 | **Medicham** | Pure Power | — | Close Combat, Zen Headbutt, Bullet Punch, Fake Out |
| 44 | **Heracross** | Moxie | Sitrus Berry | Megahorn, Close Combat, Rock Slide, Night Slash |

### Team Plasma Grunt (Frigate) [Normal] (`tr_586`, `Plasma Frigate Elite Grunt`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 45 | **Bombirdier** | Rocky Payload | — | Rock Slide, Knock Off, Brave Bird, U-turn |
| 45 | **Toxtricity** | Punk Rock | — | Overdrive, Sludge Bomb, Boomburst, Volt Switch |
| 46 | **Weezing** | Levitate | Black Sludge | Sludge Bomb, Will-O-Wisp, Flamethrower, Pain Split |

### Black Belt Kenneth [Normal] (`tr_326`, `Route Crustacean Trio`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 46 | **Kingler** | Sheer Force | — | Liquidation, Iron Head, Rock Slide, Bullet Punch |
| 46 | **Crabominable** | Iron Fist | — | Ice Hammer, Drain Punch, ThunderPunch, Mach Punch |
| 47 | **Crustle** | Sturdy | Sitrus Berry | Shell Smash, X-Scissor, Rock Slide, Earthquake |

### Pokemon Ranger Johan [Normal] (`tr_473`, `Route Steel Showcase`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 46 | **Tinkaton** | Steelworker | — | Gigaton Hammer, Play Rough, Knock Off, Fake Out |
| 46 | **Steelix** | Sheer Force | — | Iron Head, Earthquake, Rock Slide, Stealth Rock |
| 47 | **Aggron** | Rock Head | Sitrus Berry | Head Smash, Iron Head, Earthquake, Body Press |

### Pokemon Ranger Mikiko [Normal] (`tr_474`, `Route Ground/Dragon Preview`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 46 | **Krookodile** | Intimidate | — | Earthquake, Knock Off, Rock Slide, Taunt |
| 46 | **Gliscor** | Tough Claws | — | Earthquake, Acrobatics, U-turn, Roost |
| 47 | **Flygon** | Tinted Lens | Sitrus Berry | Earthquake, Dragon Claw, U-turn, Rock Slide |

### Ace Trainer Jeanne [Normal] (`tr_353`, `Marlon Foreshadowing (Rain)`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 48 | **Pelipper** | Drizzle | Damp Rock | Weather Ball, Hurricane, U-turn, Roost |
| 48 | **Drednaw** | Swift Swim | — | Liquidation, Close Combat, Crunch, Swords Dance |
| 49 | **Wailord** | Multiscale | — | Water Spout, Ice Beam, Heavy Slam, Protect |

### Ace Trainer Doyle [Normal] (`tr_350`, `Route Water/Bug Synergy`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 48 | **Golisopod** | Tough Claws | — | First Impression, Leech Life, Liquidation, Close Combat |
| 48 | **Kingdra** | Sniper | — | Surf, Dragon Pulse, Ice Beam, Flip Turn |
| 49 | **Floatzel** | Technician | Sitrus Berry | Wave Crash, Aqua Jet, Ice Spinner, Brick Break |

### Ace Trainer Enzio [Normal] (`tr_352`, `Route Water Breaker Squad`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 48 | **Sharpedo** | Speed Boost | — | Liquidation, Crunch, Ice Fang, Protect |
| 48 | **Crawdaunt** | Adaptability | — | Crabhammer, Knock Off, Aqua Jet, Swords Dance |
| 49 | **Basculegion** | Adaptability | Sitrus Berry | Wave Crash, Shadow Ball, Aqua Jet, Flip Turn |

### Ace Trainer Lucca [Normal] (`tr_43`, `Victory Road Champions Gauntlet`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 53 | **Corviknight** | Mirror Armor | — | Brave Bird, Body Press, U-turn, Roost |
| 53 | **Kommo-o** | Bulletproof | — | Scale Shot, Body Press, Iron Head, Dragon Dance |
| 53 | **Excadrill** | Mold Breaker | — | High Horsepower, Iron Head, Rock Slide, Rapid Spin |
| 54 | **Arcanine** | Intimidate | Sitrus Berry | Flare Blitz, ExtremeSpeed, Wild Charge, Close Combat |

### Iono [Normal] (`tr_870`, `Cameo Boss`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 80 | **Electrode (F1)** | Aftermath | Focus Sash | Taunt, Thunderbolt, Energy Ball, Volt Switch |
| 80 | **Kilwattrel** | Competitive | Choice Specs | Hurricane, Thunderbolt, Volt Switch, Air Slash |
| 80 | **Luxray** | Guts | Flame Orb | Supercell Slam, Facade, Crunch, Ice Fang |
| 80 | **Mismagius** | Levitate | Life Orb | Nasty Plot, Shadow Ball, Thunderbolt, Dazzling Gleam |
| 80 | **Magnezone** | Analytic | Assault Vest | Thunderbolt, Flash Cannon, Body Press, Volt Switch |
| 82 | **Bellibolt** | Electromorphosis | Leftovers | ParabolicCharge, Muddy Water, Slack Off, Chilling Water |


## 5. Johto Gyms, Elite Four, Champion & Legends (22 Trainers)

### Alder [Normal] (`tr_582`, `postgame_boss`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 64 | **Hawlucha** | Unburden | White Herb | Acrobatics, Close Combat, Swords Dance, Roost |
| 64 | **Bouffalant** | Sap Sipper | Assault Vest | Head Charge, Earthquake, Close Combat, Wild Charge |
| 65 | **Kleavor** | Sharpness | Focus Sash | Stone Axe, X-Scissor, Close Combat, U-turn |
| 65 | **Annihilape** | Defiant | Leftovers | Rage Fist, Drain Punch, Ice Punch, Bulk Up |
| 65 | **Pinsir** | Mold Breaker | Pinsirite | Return, Earthquake, Close Combat, Swords Dance |
| 66 | **Volcarona** | Flame Body | Heavy-Duty Boots | Quiver Dance, Fiery Dance, Bug Buzz, Giga Drain |

### Falkner [Normal] (`tr_1086`, `gym_leader`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 70 | **Corviknight** | Mirror Armor | Rocky Helmet | Brave Bird, Body Press, Iron Defense, Roost |
| 70 | **Gliscor** | Poison Heal | Toxic Orb | Earthquake, Facade, U-turn, Protect |
| 70 | **Togekiss** | Serene Grace | Leftovers | Air Slash, Dazzling Gleam, Flamethrower, Tailwind |
| 71 | **Honchkrow** | Moxie | Life Orb | Brave Bird, Sucker Punch, Superpower, Heat Wave |
| 71 | **Staraptor** | Intimidate | Choice Scarf | Brave Bird, Close Combat, U-turn, Double-Edge |
| 72 | **Pidgeot** | No Guard | Pidgeotite | Hurricane, Heat Wave, Focus Blast, Roost |

### Bugsy [Normal] (`tr_1108`, `gym_leader`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 72 | **Araquanid** | Water Bubble | Heavy-Duty Boots | Sticky Web, Liquidation, Leech Life, Mirror Coat |
| 72 | **Yanmega** | Speed Boost | Life Orb | Bug Buzz, Dragon Pulse, Giga Drain, Protect |
| 72 | **Kleavor** | Sharpness | Focus Sash | Stone Axe, X-Scissor, Close Combat, Quick Attack |
| 73 | **Golisopod** | Tough Claws | Assault Vest | First Impression, Leech Life, Liquidation, Close Combat |
| 73 | **Heracross** | Moxie | Choice Scarf | Close Combat, Megahorn, Stone Edge, Knock Off |
| 74 | **Scizor** | Technician | Scizorite | Bullet Punch, Close Combat, Dual Wingbeat, Swords Dance |

### Whitney [Normal] (`tr_1141`, `gym_leader`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 74 | **Farigiraf** | Armor Tail | Leftovers | Hyper Voice, Psychic, Nasty Plot, Trick Room |
| 74 | **Clefable** | Magic Guard | Life Orb | Moonblast, Flamethrower, Calm Mind, Moonlight |
| 74 | **Lickilicky** | Unaware | Leftovers | Play Rough, Body Slam, Knock Off, Slack Off |
| 75 | **Bewear** | Fluffy | Leftovers | Drain Punch, Double-Edge, Ice Punch, Bulk Up |
| 75 | **Lopunny** | Scrappy | Lopunnite | Close Combat, Fake Out, Triple Axel, Swords Dance |
| 76 | **Miltank** | Scrappy | Leftovers | Body Slam, Earthquake, Milk Drink, Curse |

### Silver [Normal] (`tr_1083`, `rival`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 65 | **Weavile** | Technician | Focus Sash | Triple Axel, Knock Off, Ice Shard, Low Kick |
| 65 | **Talonflame** | Gale Wings | Heavy-Duty Boots | Flare Blitz, Brave Bird, U-turn, Will-O-Wisp |
| 66 | **Magnezone** | Sturdy | Air Balloon | Thunderbolt, Flash Cannon, Volt Switch, Body Press |
| 66 | **Mimikyu** | Default | Life Orb | Play Rough, Poltergeist, Shadow Sneak, Swords Dance |
| 66 | **Alakazam** | Magic Guard | Alakazite | Nasty Plot, Psychic Noise, Focus Blast, Shadow Ball |
| 67 | **Feraligatr** | Sheer Force | Life Orb | Dragon Dance, Liquidation, Ice Punch, Crunch |

### Morty [Normal] (`tr_1070`, `gym_leader`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 68 | **Drifblim** | Unburden | Sitrus Berry | Will-O-Wisp, Hex, Tailwind, Shadow Ball |
| 68 | **Spiritomb** | Infiltrator | Leftovers | Will-O-Wisp, Sucker Punch, Foul Play, Pain Split |
| 68 | **Dusknoir** | Iron Fist | Assault Vest | Shadow Sneak, Poltergeist, Drain Punch, Earthquake |
| 69 | **Golurk** | No Guard | Choice Band | Earthquake, Poltergeist, DynamicPunch, Stone Edge |
| 69 | **Mismagius** | Levitate | Focus Sash | Shadow Ball, Moonblast, Mystical Fire, Nasty Plot |
| 70 | **Gengar** | Levitate | Gengarite | Nasty Plot, Shadow Ball, Sludge Wave, Focus Blast |

### Cynthia [Normal] (`tr_456`, `postgame_boss`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 72 | **Spiritomb** ✨ *(Shiny)* | Intimidate | Leftovers | Will-O-Wisp, Sucker Punch, Dark Pulse, Pain Split |
| 72 | **Milotic** | Marvel Scale | Flame Orb | Scald, Moonblast, Ice Beam, Recover |
| 72 | **Glaceon** | Slush Rush | Heavy-Duty Boots | Blizzard, Freeze-Dry, Shadow Ball, Ice Shard |
| 73 | **Togekiss** | Serene Grace | Leftovers | Air Slash, Dazzling Gleam, Aura Sphere, Roost |
| 73 | **Lucario** | Adaptability | Life Orb | Close Combat, Meteor Mash, ExtremeSpeed, Swords Dance |
| 74 | **Garchomp** | Rough Skin | Garchompite | Scale Shot, Earthquake, Iron Head, Swords Dance |

### Chuck [Normal] (`tr_1059`, `gym_leader`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 64 | **Hitmontop** | Intimidate | Assault Vest | Fake Out, Close Combat, Sucker Punch, Rapid Spin |
| 64 | **Annihilape** | Defiant | Leftovers | Rage Fist, Drain Punch, Ice Punch, Bulk Up |
| 65 | **Quaquaval** | Moxie | Focus Sash | Aqua Step, Close Combat, Triple Axel, Flip Turn |
| 65 | **Machamp** | No Guard | Choice Band | DynamicPunch, Knock Off, Bullet Punch, Stone Edge |
| 65 | **Medicham** | Pure Power | Medichamite | Close Combat, Zen Headbutt, Bullet Punch, Fake Out |
| 66 | **Poliwrath** | Water Absorb | Sitrus Berry | Drain Punch, Liquidation, Ice Punch, Belly Drum |

### Jasmine [Normal] (`tr_1061`, `gym_leader`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 66 | **Skarmory** | Sturdy | Rocky Helmet | Stealth Rock, Body Press, Brave Bird, Roost |
| 66 | **Magnezone** | Sturdy | Air Balloon | Volt Switch, Flash Cannon, Thunderbolt, Body Press |
| 67 | **Tinkaton** | Steelworker | Air Balloon | Gigaton Hammer, Play Rough, Knock Off, Swords Dance |
| 67 | **Kingambit** | Supreme Overlord | Leftovers | Kowtow Cleave, Iron Head, Sucker Punch, Swords Dance |
| 67 | **Gholdengo** | Good as Gold | Leftovers | Nasty Plot, Make It Rain, Shadow Ball, Recover |
| 68 | **Steelix** | Sturdy | Steelixite | Heavy Slam, Earthquake, Body Press, Curse |

### Pryce [Normal] (`tr_1153`, `gym_leader`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 73 | **Abomasnow** | Snow Warning | Abomasite | Aurora Veil, Blizzard, Giga Drain, Ice Shard |
| 73 | **Arctozolt** | Slush Rush | Heavy-Duty Boots | Bolt Beak, Blizzard, Freeze-Dry, Low Kick |
| 73 | **Avalugg** | Sturdy | Heavy-Duty Boots | Mountain Gale, Body Press, Recover, Rapid Spin |
| 74 | **Weavile** | Technician | Focus Sash | Triple Axel, Knock Off, Ice Shard, Swords Dance |
| 74 | **Glalie** | Refrigerate | Focus Sash | Double-Edge, Earthquake, Ice Shard, Explosion |
| 75 | **Mamoswine** | Thick Fat | Life Orb | High Horsepower, Icicle Crash, Ice Shard, Knock Off |

### Clair [Normal] (`tr_1213`, `gym_leader`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 76 | **Gyarados** | Intimidate | Life Orb | Waterfall, Crunch, Earthquake, Dragon Dance |
| 76 | **Druddigon** | Rough Skin | Rocky Helmet | Stealth Rock, Glare, Dragon Tail, Fire Punch |
| 76 | **Garchomp** | Rough Skin | Yache Berry | Scale Shot, Earthquake, StompingTantrum, Swords Dance |
| 77 | **Kommo-o** | Bulletproof | Lum Berry | Close Combat, Scale Shot, Iron Head, Dragon Dance |
| 77 | **Dragalge** | Adaptability | Dragalgite | Sludge Bomb, Draco Meteor, Flip Turn, Focus Blast |
| 78 | **Kingdra** | Swift Swim | Life Orb | Hydro Pump, Draco Meteor, Ice Beam, Rain Dance |

### Silver [Normal] (`tr_1244`, `rival`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 79 | **Weavile** | Technician | Focus Sash | Triple Axel, Knock Off, Ice Shard, Low Kick |
| 79 | **Magnezone** | Magnet Pull | Air Balloon | Thunderbolt, Flash Cannon, Volt Switch, Body Press |
| 80 | **Feraligatr** | Sheer Force | Life Orb | Dragon Dance, Liquidation, Ice Punch, Crunch |

### Silver [Normal] (`tr_1260`, `rival`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 88 | **Weavile** | Technician | Focus Sash | Triple Axel, Knock Off, Ice Shard, Swords Dance |
| 88 | **Talonflame** | Gale Wings | Heavy-Duty Boots | Flare Blitz, Brave Bird, U-turn, Tailwind |
| 89 | **Magnezone** | Magnet Pull | Choice Specs | Thunderbolt, Flash Cannon, Volt Switch, Body Press |
| 89 | **Mimikyu** | Default | Life Orb | Play Rough, Poltergeist, Shadow Sneak, Swords Dance |
| 89 | **Alakazam** | Magic Guard | Alakazite | Nasty Plot, Psychic Noise, Focus Blast, Shadow Ball |
| 90 | **Feraligatr** | Sheer Force | Life Orb | Dragon Dance, Liquidation, Ice Punch, Crunch |

### Cynthia [Normal] (`tr_1261`, `postgame_boss`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 88 | **Spiritomb** ✨ *(Shiny)* | Intimidate | Leftovers | Will-O-Wisp, Sucker Punch, Foul Play, Pain Split |
| 88 | **Roserade** | Technician | Focus Sash | Leaf Storm, Sludge Bomb, Hidden Power, Sleep Powder |
| 89 | **Gastrodon** | Storm Drain | Leftovers | Scald, Earth Power, Ice Beam, Recover |
| 89 | **Lucario** | Adaptability | Life Orb | Close Combat, Meteor Mash, ExtremeSpeed, Swords Dance |
| 89 | **Milotic** | Marvel Scale | Flame Orb | Scald, Moonblast, Ice Beam, Recover |
| 90 | **Garchomp** | Rough Skin | Garchompite | Scale Shot, Earthquake, Iron Head, Swords Dance |

### Will [Normal] (`tr_1237`, `elite_four`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 81 | **Bronzong** | Levitate | Leftovers | Stealth Rock, Gyro Ball, Earthquake, Trick Room |
| 81 | **Xatu** | Magic Bounce | Heavy-Duty Boots | Psychic, Air Slash, Heat Wave, U-turn |
| 81 | **Farigiraf** | Armor Tail | Sitrus Berry | Hyper Voice, Psychic Noise, Energy Ball, Nasty Plot |
| 81 | **Espathra** | Speed Boost | Focus Sash | Psychic, Dazzling Gleam, Calm Mind, Protect |
| 82 | **Latios** | Levitate | Life Orb | Draco Meteor, Psyshock, Surf, Recover |
| 82 | **Slowbro** | Regenerator | Slowbronite | Scald, Psychic Noise, Ice Beam, Slack Off |

### Koga [Normal] (`tr_1238`, `elite_four`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 83 | **Glimmora** | Toxic Debris | Focus Sash | Stealth Rock, Power Gem, Sludge Wave, Earth Power |
| 83 | **Scolipede** | Speed Boost | Life Orb | Megahorn, Poison Jab, Earthquake, Protect |
| 83 | **Weezing** | Levitate | Black Sludge | Sludge Bomb, Flamethrower, Will-O-Wisp, Pain Split |
| 83 | **Pecharunt** | Default | Leftovers | Malignant Chain, Shadow Ball, Parting Shot, Recover |
| 84 | **Beedrill** | Sniper | Beedrillite | U-turn, Poison Jab, Drill Run, Protect |
| 84 | **Crobat** | Infiltrator | Choice Band | Brave Bird, Cross Poison, U-turn, Crunch |

### Bruno [Normal] (`tr_1239`, `elite_four`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 85 | **Hitmontop** | Intimidate | Assault Vest | Fake Out, Close Combat, Sucker Punch, Rapid Spin |
| 85 | **Hitmonlee** | Unburden | Focus Sash | Close Combat, Knock Off, Stone Edge, Fake Out |
| 85 | **Annihilape** | Defiant | Leftovers | Rage Fist, Drain Punch, Ice Punch, Bulk Up |
| 85 | **Iron Hands** | Default | Assault Vest | Drain Punch, Supercell Slam, Ice Punch, Fake Out |
| 86 | **Buzzwole** | Default | Rocky Helmet | Close Combat, Leech Life, Ice Punch, Roost |
| 86 | **Machamp** | No Guard | Choice Band | DynamicPunch, Knock Off, Bullet Punch, Stone Edge |

### Karen [Normal] (`tr_1242`, `elite_four`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 87 | **Grimmsnarl** | Prankster | Light Clay | Reflect, Light Screen, Spirit Break, Parting Shot |
| 87 | **Weavile** | Technician | Focus Sash | Triple Axel, Knock Off, Ice Shard, Swords Dance |
| 87 | **Honchkrow** | Moxie | Life Orb | Brave Bird, Sucker Punch, Superpower, Heat Wave |
| 88 | **Darkrai** | Default | Expert Belt | Dark Pulse, Ice Beam, Focus Blast, Nasty Plot |
| 88 | **Houndoom** | Flash Fire | Houndoominite | Fire Blast, Dark Pulse, Sludge Bomb, Nasty Plot |
| 88 | **Umbreon** | Synchronize | Leftovers | Foul Play, Toxic, Moonlight, Protect |

### Lance [Normal] (`tr_1243`, `champion`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 89 | **Gyarados** | Intimidate | Heavy-Duty Boots | Waterfall, Bounce, Earthquake, Dragon Dance |
| 89 | **Garchomp** | Rough Skin | Focus Sash | Scale Shot, Earthquake, Spikes, Swords Dance |
| 89 | **Baxcalibur** | Thermal Exchange | Expert Belt | Glaive Rush, Icicle Crash, Earthquake, Ice Shard |
| 89 | **Roaring Moon** | Default | Choice Band | Knock Off, Scale Shot, Earthquake, U-turn |
| 90 | **Salamence** | Intimidate | Salamencite | Double-Edge, Earthquake, Dragon Dance, Roost |
| 90 | **Dragonite** | Multiscale | Heavy-Duty Boots | Scale Shot, Ice Spinner, ExtremeSpeed, Dragon Dance |

### Red [Normal] (`tr_834`, `postgame_boss`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 93 | **Snorlax** | Thick Fat | Leftovers | Body Slam, Earthquake, Crunch, Curse |
| 94 | **Venusaur** | Chlorophyll | Life Orb | Giga Drain, Sludge Bomb, Earth Power, Weather Ball |
| 94 | **Blastoise** | Mega Launcher | White Herb | Shell Smash, Water Pulse, Flash Cannon, Aura Sphere |
| 94 | **Mewtwo** | Psychic Surge | Expert Belt | Psystrike, Aura Sphere, Ice Beam, Recover |
| 94 | **Pikachu (F13)** | Underdog | Light Ball | Volt Tackle, Fake Out, ExtremeSpeed, Grass Knot |
| 95 | **Charizard** ✨ *(Shiny)* | Solar Power | Charizardite Y | Weather Ball, Dragon Pulse, SolarBeam, Roost |

### Hilda [Normal] (`tr_1254`, `postgame_boss`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 93 | **Diancie** | Clear Body | Leftovers | Stealth Rock, Power Gem, Moonblast, Protect |
| 93 | **Tornadus** | Prankster | Life Orb | Hurricane, Heat Wave, Focus Blast, Nasty Plot |
| 94 | **Iron Leaves** | Default | Expert Belt | Swords Dance, Leaf Blade, Close Combat, Psyblade |
| 94 | **Dragapult** | Default | Choice Scarf | Draco Meteor, Shadow Ball, Flamethrower, U-turn |
| 94 | **Reshiram** | Default | Choice Specs | Blue Flare, Draco Meteor, Earth Power, Focus Blast |
| 95 | **Emboar** ✨ *(Shiny)* | Intimidate | Emboarite | Flare Blitz, Headlong Rush, Superpower, Wild Charge |

### Hilbert [Normal] (`tr_1255`, `postgame_boss`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 93 | **Genesect** ✨ *(Shiny)* | Download | Choice Scarf | Bug Buzz, Flamethrower, Thunderbolt, U-turn |
| 93 | **Thundurus** | Prankster | Life Orb | Thunderbolt, Focus Blast, Grass Knot, Nasty Plot |
| 94 | **Samurott** | Sharpness | Mystic Water | Swords Dance, Waterfall, Sacred Sword, Aqua Jet |
| 94 | **Dragapult** | Default | Focus Sash | Will-O-Wisp, Hex, Draco Meteor, U-turn |
| 94 | **Reshiram** | Default | Leftovers | Calm Mind, Blue Flare, Dragon Pulse, Earth Power |
| 95 | **Excadrill** | Sand Rush | Excadrite | Swords Dance, Earthquake, Iron Head, Rock Slide |

