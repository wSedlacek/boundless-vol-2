# Boundless Black 2 Redux — Milestones, Difficulty Modes, Boss Rosters & Gym Briefings

> Auto-generated from `trainers_unova.json` (112), `trainers_johto.json` (22), `trainers_routes.json` (1004 route/dungeon/Plasma/Johto trainers = **1,138 / 1,138 active trainers**), `curriculum.json` (17 granular Law 2 counterplay milestones), and `dialogue_hints.json` (19 Law 2 Gym Guide & League briefings).

## 1. Difficulty Mode Scaling (Easy / Normal / Challenge)

- **Easy Mode:** Level Caps **OFF** (`Hook_Difficulty_GetLevelCap` returns `0`), Shift/Set choice unlocked, **Bag items allowed in battle**, B2W2 dynamic `-1..-5` enemy level scaling, and Normal boss rosters (`0` EVs, selective held items).
- **Normal Mode:** **Edge EXP Level Caps ON**, Shift/Set choice, **Bag items allowed in battle**, brisk Law 11 route pacing (`2.53` avg mons & `9.2%` items overall — Unova `2.56`/`8.2%`, Johto `2.42`/`12.4%`, `0` 6-mon route teams), and focused Normal boss progression (`3→4→4→5→5→5→5→6` Gyms, `5`-mon E4 R1, `0` EVs across all 18 Normal counterparts incl. Normal Iris R1 `22` / R2 `25` IVs, selective tactical items).
- **Challenge Mode:** **Edge EXP Level Caps ON**, **Forced Set** (Battle Style hidden in Options), **Native No Bag Items in Trainer Battles** (BW2 native `client->noItemFlag` enabled strictly on human player clients `clientType == 0` in Trainer battles; AI clients untouched; Wild battles still allow Poké Balls), B2W2 `+1..+5` route scaling (all 18 boss headers share `aiFlags = 0x07` Basic+CheckBadMove+Expert + Cascade White AI), and all **18/18 dedicated Challenge bosses (`tr_764..781`)** upgraded with `+1` synergy slot on 11 first-clear fights (`4→5→5→6→6→6→6→6` Gyms, `6`-mon E4 R1), full competitive held items, distinct Challenge-exclusive roster/Mega threats, and strictly escalated **31 IVs + 508 effective EVs** across all 18/18 Challenge bosses (**55/55 synced Nature/IV/EV overrides in `a/0/9/2[1272..1326]`**).

## 2. Law 2 Gym Guide & League Tactical Briefings (`a/0/0/3`)

- **Aspertia City Gym (Cheren):** *"Watch out for Cheren's Work Up strategy and his ace Lillipup! / Fighting moves, Intimidate, or status will shut down his setup fast! / Tip: Every wild Pokémon in Redux has at least a 5% encounter rate!"*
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

## 3. Law 2 Verified Counterplay Curriculum (17 Milestones)

| Milestone | Split / Cap | Verified Tier 1–2 Counterplay Lines (Real Encounter Source + Moves) |
|---|---|---|
| **Cheren (Aspertia Gym)** | Split 0 / Lv 15 | **Riolu** (Floccesy Ranch (Inner) (enc_45): Counter, Quick Attack, Force Palm); **Machop** (Floccesy Ranch (Inner) (enc_45): Low Kick, Mach Punch, Karate Chop); **Rookidee** (Route 20 (enc_129): Hone Claws, Peck, Leer); **Mareep** (Floccesy Ranch (Inner) (enc_45): Thunder Wave, Growl, ThunderShock) |
| **Roxie (Virbank Gym)** | Split 1 / Lv 21 | **Magnemite** (Virbank Complex (Outer) (enc_46): Shock Wave, Spark, Thunder Wave); **Koffing** (Virbank Complex (Outer) (enc_46): Clear Smog, Sludge, Incinerate); **Growlithe** (Virbank Complex (Outer) (enc_46): Flame Wheel, Bite, Helping Hand); **Timburr** (Virbank Complex (Outer) (enc_46): Low Kick, Rock Throw, Focus Energy) |
| **Burgh (Castelia Gym)** | Split 2 / Lv 28 | **Fletchinder** (Route 19 (enc_128, catch Fletchling): Flame Charge, Peck, Quick Attack); **Growlithe** (Virbank Complex (Outer) (enc_46): Flame Wheel, Fire Fang, Reversal); **Golbat** (Castelia Sewers 1 (enc_37, catch Zubat): Wing Attack, Confuse Ray, Bite); **Boldore** (Relic Passage (Castelia Side) (enc_81): Rock Blast, Smack Down, Iron Defense) |
| **Elesa (Nimbasa Gym)** | Split 3 / Lv 34 | **Krokorok** (Desert Resort (Inner) (enc_11, catch Sandile): Bulldoze, Crunch, Sand Tomb); **Vibrava** (Relic Castle (1F) (enc_12, catch Trapinch): Earth Power, Rock Slide, Bulldoze); **Gligar** (Desert Resort (Outer) (enc_10): Acrobatics, Knock Off, U-turn); **Lilligant** (Route 16 (Main) (enc_125, catch Petilil): Giga Drain, Quiver Dance, Sleep Powder) |
| **Clay (Driftveil Gym)** | Split 4 / Lv 38 | **Azumarill** (Floccesy Ranch (Inner) (enc_45, catch Azurill): Aqua Jet, Aqua Tail, Rain Dance); **Ferroseed** (Route 5 (Main) (enc_106): Iron Defense, Gyro Ball, Leech Seed); **Roselia** (Pledge Grove (Early Forest) (enc_135, catch Budew): Giga Drain, Toxic Spikes, Sleep Powder); **Palpitoad** (Lostlorn Forest (enc_126, catch Tympole): Muddy Water, Bulldoze, Rain Dance) |
| **Skyla (Mistralton Gym)** | Split 5 / Lv 45 | **Magnezone** (Virbank Complex (Outer) (enc_46, catch Magnemite): Discharge, Flash Cannon, Thunder Wave); **Galvantula** (Chargestone Cave (1F) (enc_20, catch Joltik): Thunder, Bug Buzz, Volt Switch); **Ferrothorn** (Route 5 (Main) (enc_106, catch Ferroseed): Gyro Ball, Power Whip, Leech Seed); **Gigalith** (Relic Passage (Castelia Side) (enc_81, catch Boldore): Rock Slide, Stealth Rock, Explosion) |
| **Drayden (Opelucid Gym)** | Split 6 / Lv 53 | **Clefable** (Route 13 (enc_121, catch Clefairy): Moonblast, Encore, Moonlight); **Weavile** (Route 11 (enc_119, catch Sneasel): Ice Shard, Icicle Crash, Night Slash); **Skarmory** (Reversal Mountain (Tunnel 55) (enc_55): Roost, Steel Wing, Spikes); **Jellicent** (Virbank Complex (Outer) (enc_46, catch Frillish): Will-O-Wisp, Hex, Recover) |
| **Marlon (Humilau Gym)** | Split 7 / Lv 58 | **Gastrodon** (Castelia Sewers 1 (enc_37, catch Shellos): Earth Power, Recover, Toxic); **Amoonguss** (Lostlorn Forest (enc_126, catch Foongus): Giga Drain, Spore, Sludge Bomb); **Torkoal** (Reversal Mountain (Tunnel 55) (enc_55): Lava Plume, Earth Power, Protect); **Eelektross** (Chargestone Cave (1F) (enc_20, catch Tynamo): Thunderbolt, Giga Drain, Volt Switch) |
| **Colress (Plasma Frigate)** | Split 7 / Lv 62 | **Excadrill** (Relic Passage (Castelia Side) (enc_81, catch Drilbur): Earthquake, Rock Slide, Swords Dance); **Volcarona** (Relic Castle (1F) (enc_12, catch Larvesta): Fiery Dance, Quiver Dance, Bug Buzz); **Chandelure** (Celestial Tower (2F) (enc_112, catch Litwick): Flamethrower, Shadow Ball, Will-O-Wisp) |
| **Ghetsis (Giant Chasm)** | Split 8 / Lv 65 | **Mienshao** (Route 16 (Main) (enc_125, catch Mienfoo): Hi Jump Kick, U-turn, Fake Out); **Gardevoir** (Pledge Grove (Early Forest) (enc_135, catch Ralts): Moonblast, Psychic, Calm Mind); **Bisharp** (Route 11 (enc_119, catch Pawniard): Sucker Punch, Iron Head, Swords Dance) |
| **Elite Four Shauntal (Unova League)** | Split 8 / Lv 72 | **Weavile** (Route 11 (enc_119, catch Sneasel): Icicle Crash, Night Slash, Ice Shard); **Kingambit** (Route 11 (enc_119, catch Pawniard): Iron Head, Sucker Punch, Swords Dance); **Krookodile** (Desert Resort (Inner) (enc_11, catch Sandile): Crunch, Earthquake, Rock Slide) |
| **Elite Four Grimsley (Unova League)** | Split 8 / Lv 72 | **Mienshao** (Route 16 (Main) (enc_125, catch Mienfoo): Hi Jump Kick, U-turn, Fake Out); **Lucario** (Floccesy Ranch (Inner) (enc_45, catch Riolu): Close Combat, ExtremeSpeed, Aura Sphere); **Togekiss** (Route 14 (enc_122, catch Togetic): Moonblast, Air Slash, Roost) |
| **Elite Four Marshal (Unova League)** | Split 8 / Lv 72 | **Gardevoir** (Pledge Grove (Early Forest) (enc_135, catch Ralts): Moonblast, Psychic, Calm Mind); **Togekiss** (Route 14 (enc_122, catch Togetic): Moonblast, Air Slash, Roost); **Chandelure** (Celestial Tower (2F) (enc_112, catch Litwick): Flamethrower, Shadow Ball, Will-O-Wisp) |
| **Elite Four Caitlin (Unova League)** | Split 8 / Lv 72 | **Kingambit** (Route 11 (enc_119, catch Pawniard): Iron Head, Sucker Punch, Swords Dance); **Weavile** (Route 11 (enc_119, catch Sneasel): Icicle Crash, Night Slash, Ice Shard); **Volcarona** (Relic Castle (1F) (enc_12, catch Larvesta): Fiery Dance, Quiver Dance, Bug Buzz) |
| **Champion Iris (Unova League)** | Split 8 / Lv 74 | **Weavile** (Route 11 (enc_119, catch Sneasel): Icicle Crash, Night Slash, Ice Shard); **Clefable** (Route 13 (enc_121, catch Clefairy): Moonblast, Encore, Moonlight); **Togekiss** (Route 14 (enc_122, catch Togetic): Moonblast, Air Slash, Roost); **Ferrothorn** (Route 5 (Main) (enc_106, catch Ferroseed): Gyro Ball, Power Whip, Leech Seed) |
| **Johto Postgame Gauntlet (Chuck 82 -> Clair 93)** | Split 9 / Lv 93 | **Magnezone** (Virbank Complex (Outer) (enc_46, catch Magnemite): Thunderbolt, Flash Cannon, Volt Switch); **Garchomp** (Victory Road (Sector 1) (enc_31, catch Gabite): Earthquake, Dragon Claw, Swords Dance); **Clefable** (Route 13 (enc_121, catch Clefairy): Moonblast, Flamethrower, Protect) |
| **Johto League & Mt. Silver Red (95 -> 100)** | Split 9 / Lv 100 | **Tyranitar** (Rock Peak Chamber (enc_90): Stone Edge, Crunch, Earthquake); **Ferrothorn** (Route 5 (Main) (enc_106, catch Ferroseed): Power Whip, Gyro Ball, Leech Seed); **Dragapult** (Mt. Silver 3F (enc_140): Dragon Darts, Shadow Ball, U-turn) |

## 4. Unova Milestone & Key Trainers (112 Trainers)

### Youngster Pedro [Normal] (`tr_171`, `gym_trainer`, Split 0)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 11 | **Teddiursa** | Default | — | Scratch, Bulldoze, Lick, Fake Tears |
| 11 | **Tandemaus** | Default | — | Pound, Quick Attack, Echoed Voice, Baby-Doll Eyes |
| 12 | **Litleo** | Default | Oran Berry | Work Up, Ember, Tackle, Leer |

### Lass Serena [Normal] (`tr_172`, `gym_trainer`, Split 0)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 11 | **Buneary** | Default | — | Pound, Quick Attack, Defense Curl, Foresight |
| 11 | **Minccino** | Default | — | Pound, Tail Slap, Baby-Doll Eyes, Tickle |
| 12 | **Helioptile** | Default | Oran Berry | Quick Attack, ThunderShock, Tail Whip, Mud-Slap |

### Cheren [Normal] (`tr_156`, `gym_leader`, Split 0)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 13 | **Patrat** | Analytic | — | Work Up, Bite, Tackle, Leer |
| 14 | **Stufful** | Fluffy | — | Rock Smash, Tackle, Leer, Baby-Doll Eyes |
| 15 | **Lillipup** | Scrappy | Oran Berry | Work Up, Tackle, Bite, Quick Attack |

### Cheren [Challenge] (`tr_764`, `gym_leader`, Split 0)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 13 | **Patrat** | Analytic | Oran Berry | Work Up, Bite, Crunch, Quick Attack |
| 13 | **Aipom** | Skill Link | — | Fake Out, Fury Swipes, Sand-Attack, Astonish |
| 14 | **Stufful** | Fluffy | Oran Berry | Rock Smash, Brutal Swing, Baby-Doll Eyes, Endure |
| 15 | **Lillipup** | Intimidate | Sitrus Berry | Work Up, Retaliate, Bite, Play Rough |

### Hugh [Normal] (`tr_166`, `rival`, Split 0)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 9 | **Scraggy** | Intimidate | — | Low Kick, Leer, Headbutt, Sand-Attack |
| 9 | **Yamper** | Default | — | Nuzzle, Tackle, Tail Whip, Bite |
| 10 | **Tepig** | Intimidate | Oran Berry | Tackle, Tail Whip, Ember, Work Up |

### Hugh [Normal] (`tr_167`, `rival`, Split 0)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 9 | **Scraggy** | Intimidate | — | Low Kick, Leer, Headbutt, Sand-Attack |
| 9 | **Yamper** | Default | — | Nuzzle, Tackle, Tail Whip, Bite |
| 10 | **Oshawott** | Regenerator | Oran Berry | Tackle, Tail Whip, Water Gun, Work Up |

### Hugh [Normal] (`tr_168`, `rival`, Split 0)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 9 | **Scraggy** | Intimidate | — | Low Kick, Leer, Headbutt, Sand-Attack |
| 9 | **Yamper** | Default | — | Nuzzle, Tackle, Tail Whip, Bite |
| 10 | **Snivy** | Adaptability | Oran Berry | Tackle, Tail Whip, Vine Whip, Work Up |

### Roughneck Nicky [Normal] (`tr_178`, `gym_trainer`, Split 1)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 17 | **Grimer** | Default | — | Poison Gas, Mud-Slap, Disable, Pound |
| 17 | **Mareanie** | Default | — | Toxic Spikes, Poison Sting, Peck, Bite |
| 18 | **Stunky** | Default | Oran Berry | Acid Spray, Fury Swipes, Smokescreen, Feint |

### Guitarist Billy Jo [Normal] (`tr_179`, `gym_trainer`, Split 1)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 17 | **Venipede** | Default | — | Poison Tail, Bug Bite, Defense Curl, Rollout |
| 17 | **Koffing** | Default | — | Sludge, Incinerate, Clear Smog, Assurance |
| 18 | **Shroodle** | Default | Oran Berry | Venoshock, Poison Fang, Fury Swipes, Taunt |

### Roxie [Normal] (`tr_157`, `gym_leader`, Split 1)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 19 | **Glimmet** | Toxic Debris | — | Toxic Spikes, AncientPower, Acid Spray, Venoshock |
| 19 | **Toxel** | Default | Eviolite | Acid, Nuzzle, Growl, Tearful Look |
| 20 | **Salandit** | Corrosion | — | Venoshock, Flame Burst, Dragon Rage, Toxic |
| 21 | **Whirlipede** | Speed Boost | Sitrus Berry | Venoshock, Bug Bite, Pursuit, Protect |

### Roxie [Challenge] (`tr_765`, `gym_leader`, Split 1)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 19 | **Glimmet** | Toxic Debris | Focus Sash | Toxic Spikes, Rock Tomb, Venoshock, Mud Shot |
| 19 | **Koffing** | Levitate | Black Sludge | Sludge, Incinerate, Will-O-Wisp, Pain Split |
| 20 | **Sneasel (F1)** | Poison Touch | Expert Belt | Poison Jab, Brick Break, Quick Attack, Taunt |
| 20 | **Salandit** | Corrosion | Sitrus Berry | Venoshock, Incinerate, Nasty Plot, Toxic |
| 21 | **Whirlipede** | Speed Boost | Eviolite | Venoshock, Steamroller, Poison Tail, Protect |

### Hugh [Normal] (`tr_588`, `rival`, Split 2)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 21 | **Scraggy** | Intimidate | — | Brick Break, Payback, Headbutt, Leer |
| 21 | **Yamper** | Default | — | Spark, Bite, Charm, Play Rough |
| 22 | **Pignite** | Intimidate | Sitrus Berry | Flame Charge, Bulldoze, Arm Thrust, Work Up |

### Hugh [Normal] (`tr_589`, `rival`, Split 2)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 21 | **Scraggy** | Intimidate | — | Brick Break, Payback, Headbutt, Leer |
| 21 | **Yamper** | Default | — | Spark, Bite, Charm, Play Rough |
| 22 | **Dewott** | Sharpness | Sitrus Berry | Razor Shell, Revenge, Work Up, Quick Attack |

### Hugh [Normal] (`tr_590`, `rival`, Split 2)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 21 | **Scraggy** | Intimidate | — | Brick Break, Payback, Headbutt, Leer |
| 21 | **Yamper** | Default | — | Spark, Bite, Charm, Play Rough |
| 22 | **Servine** | Adaptability | Sitrus Berry | Leaf Tornado, DragonBreath, Work Up, Glare |

### Harlequin Jack [Normal] (`tr_735`, `gym_trainer`, Split 2)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 23 | **Surskit** | Default | — | Struggle Bug, BubbleBeam, Quick Attack, Sticky Web |
| 24 | **Swadloon** | Default | Oran Berry | Struggle Bug, Razor Leaf, Protect, String Shot |

### Harlequin Gary [Normal] (`tr_736`, `gym_trainer`, Split 2)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 23 | **Kricketune** | Technician | — | Bug Bite, Struggle Bug, Aerial Ace, Fury Cutter |
| 24 | **Dwebble** | Default | Oran Berry | Rock Tomb, Bug Bite, Stealth Rock, Protect |

### Harlequin Anders [Normal] (`tr_737`, `gym_trainer`, Split 2)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 23 | **Shelmet** | Sheer Force | — | Struggle Bug, Snarl, Giga Drain, Protect |
| 24 | **Dottler** | Default | Light Clay | Struggle Bug, Psybeam, Reflect, Light Screen |

### Burgh [Normal] (`tr_154`, `gym_leader`, Split 2)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 26 | **Ribombee** | Shield Dust | — | Sticky Web, Draining Kiss, Struggle Bug, Stun Spore |
| 26 | **Dwebble** | Sturdy | Eviolite | Stealth Rock, Rock Tomb, Bug Bite, Smack Down |
| 27 | **Scizor** | Technician | Scizorite | Bullet Punch, Bug Bite, Quick Attack, Focus Energy |
| 28 | **Leavanny** | Sharpness | Sitrus Berry | Leaf Blade, X-Scissor, Shadow Claw, Swords Dance |

### Burgh [Challenge] (`tr_766`, `gym_leader`, Split 2)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 26 | **Ribombee** | Shield Dust | Focus Sash | Sticky Web, Moonblast, Bug Buzz, Energy Ball |
| 26 | **Dwebble** | Sturdy | Eviolite | Stealth Rock, Rock Blast, X-Scissor, Shell Smash |
| 27 | **Vivillon** | Compound Eyes | Sitrus Berry | Sleep Powder, Hurricane, Bug Buzz, Energy Ball |
| 27 | **Scizor** | Technician | Scizorite | Bullet Punch, U-turn, Aerial Ace, Pursuit |
| 28 | **Leavanny** | Sharpness | Life Orb | Leaf Blade, X-Scissor, Night Slash, Swords Dance |

### Colress [Normal] (`tr_358`, `evil_boss`, Split 3)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 27 | **Magnemite** | Sturdy | Eviolite | Volt Switch, Flash Cannon, Thunder Wave, Reflect |
| 27 | **Elgyem** | Analytic | Light Clay | Psyshock, Thunderbolt, Recover, Light Screen |
| 28 | **Metang** | Default | Eviolite | Meteor Mash, Zen Headbutt, Bullet Punch, Agility |
| 29 | **Klink** | Default | Sitrus Berry | Gear Grind, Volt Switch, Shift Gear, Protect |

### Beauty Nikola [Normal] (`tr_207`, `gym_trainer`, Split 3)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 30 | **Elekid** | Motor Drive | — | Volt Switch, Low Kick, Quick Attack, Light Screen |
| 31 | **Voltorb** | Default | Sitrus Berry | Volt Switch, Mirror Shot, Electro Ball, Taunt |

### Beauty Fleming [Normal] (`tr_208`, `gym_trainer`, Split 3)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 30 | **Flaaffy** | Default | — | Volt Switch, Power Gem, Thunder Wave, Cotton Guard |
| 31 | **Kilowattrel** | Competitive | Sitrus Berry | Volt Switch, Air Slash, Roost, Tailwind |

### Lady Colette [Normal] (`tr_148`, `gym_trainer`, Split 3)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 30 | **Flaaffy** | Default | Light Clay | Discharge, Reflect, Light Screen, Signal Beam |
| 31 | **Furfrou** | Fur Coat | Sitrus Berry | Headbutt, Bite, Charm, Cotton Guard |

### Elesa [Normal] (`tr_153`, `gym_leader`, Split 3)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 32 | **Pincurchin** | Electric Surge | Terrain Extender | Volt Switch, Sludge Bomb, Scald, Spikes |
| 32 | **Emolga** | Motor Drive | — | Volt Switch, Air Slash, Encore, Roost |
| 33 | **Raichu** | Surge Surfer | — | Rising Voltage, Surf, Grass Knot, Nasty Plot |
| 33 | **Eelektross** | Levitate | Eelektrossite | Discharge, Acid Spray, Crunch, Volt Switch |
| 34 | **Zebstrika** | Motor Drive | Magnet | Volt Switch, Flame Charge, Wild Charge, Quick Attack |

### Elesa [Challenge] (`tr_767`, `gym_leader`, Split 3)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 32 | **Pincurchin** | Electric Surge | Terrain Extender | Volt Switch, Sludge Bomb, Scald, Spikes |
| 32 | **Emolga** | Motor Drive | Heavy-Duty Boots | Volt Switch, Air Slash, Encore, Roost |
| 33 | **Raichu** | Surge Surfer | Focus Sash | Rising Voltage, Surf, Grass Knot, Nasty Plot |
| 33 | **Toxtricity** | Punk Rock | Expert Belt | Overdrive, Sludge Bomb, Boomburst, Volt Switch |
| 33 | **Eelektross** | Levitate | Eelektrossite | Thunderbolt, Flamethrower, Giga Drain, Volt Switch |
| 34 | **Zebstrika** | Motor Drive | Life Orb | Volt Switch, Flare Blitz, Wild Charge, High Horsepower |

### Worker Maynard [Normal] (`tr_319`, `gym_trainer`, Split 4)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 34 | **Graveler** | Sturdy | — | Sandstorm, Rock Slide, Bulldoze, Stealth Rock |
| 35 | **Sandslash** | Sand Rush | — | Earthquake, Rock Slide, X-Scissor, Swords Dance |

### Worker Pasqual [Normal] (`tr_320`, `gym_trainer`, Split 4)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 34 | **Machoke** | Default | — | Low Sweep, Rock Slide, Knock Off, Bulk Up |
| 34 | **Marowak** | Rock Head | — | Bonemerang, Shadow Bone, Rock Slide, Brick Break |
| 35 | **Baltoy** | Default | Smooth Rock | Earth Power, Psybeam, Reflect, Sandstorm |

### Worker Tibor [Normal] (`tr_321`, `gym_trainer`, Split 4)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 34 | **Donphan** | Sturdy | — | Stealth Rock, Bulldoze, Ice Shard, Knock Off |
| 35 | **Krokorok** | Intimidate | — | Crunch, Bulldoze, Rock Tomb, Taunt |

### Worker Noel [Normal] (`tr_324`, `gym_trainer`, Split 4)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 34 | **Golett** | Default | — | Shadow Punch, Stomping Tantrum, DynamicPunch, Rock Polish |
| 35 | **Donphan** | Sturdy | Sitrus Berry | Earthquake, Rock Slide, Ice Shard, Rapid Spin |

### Clay [Normal] (`tr_158`, `gym_leader`, Split 4)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 36 | **Hippowdon** | Sand Stream | Smooth Rock | Stealth Rock, Earthquake, Body Press, Slack Off |
| 36 | **Krokorok** | Intimidate | — | Crunch, Bulldoze, Rock Slide, Taunt |
| 37 | **Seismitoad** | Water Absorb | Rindo Berry | Scald, Earth Power, Sludge Bomb, Protect |
| 37 | **Gliscor** | Poison Heal | — | Acrobatics, Earthquake, U-turn, Roost |
| 38 | **Excadrill** | Sand Rush | Excadrite | Earthquake, Iron Head, Rock Slide, Swords Dance |

### Clay [Challenge] (`tr_768`, `gym_leader`, Split 4)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 36 | **Hippowdon** | Sand Stream | Smooth Rock | Stealth Rock, Earthquake, Body Press, Slack Off |
| 36 | **Mudsdale** | Stamina | Leftovers | High Horsepower, Body Press, Heavy Slam, Rock Slide |
| 37 | **Seismitoad** | Water Absorb | Rindo Berry | Scald, Earth Power, Sludge Bomb, Knock Off |
| 37 | **Gliscor** | Poison Heal | Toxic Orb | Earthquake, Facade, U-turn, Protect |
| 37 | **Krookodile** | Intimidate | Focus Sash | Earthquake, Crunch, Rock Slide, Stealth Rock |
| 38 | **Excadrill** | Sand Rush | Excadrite | High Horsepower, Iron Head, Rock Slide, Swords Dance |

### Hugh [Normal] (`tr_368`, `rival`, Split 4)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 37 | **Scrafty** | Intimidate | Sitrus Berry | Drain Punch, Crunch, Rock Slide, Bulk Up |
| 37 | **Boltund** | Strong Jaw | Expert Belt | Wild Charge, Crunch, Play Rough, Volt Switch |
| 38 | **Emboar** | Intimidate | Life Orb | Flare Blitz, Earthquake, Brick Break, Wild Charge |

### Hugh [Normal] (`tr_369`, `rival`, Split 4)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 37 | **Scrafty** | Intimidate | Sitrus Berry | Drain Punch, Crunch, Rock Slide, Bulk Up |
| 37 | **Boltund** | Strong Jaw | Expert Belt | Wild Charge, Crunch, Play Rough, Volt Switch |
| 38 | **Samurott** | Sharpness | Life Orb | Razor Shell, Sacred Sword, Ice Beam, Flip Turn |

### Hugh [Normal] (`tr_370`, `rival`, Split 4)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 37 | **Scrafty** | Intimidate | Sitrus Berry | Drain Punch, Crunch, Rock Slide, Bulk Up |
| 37 | **Boltund** | Strong Jaw | Expert Belt | Wild Charge, Crunch, Play Rough, Volt Switch |
| 38 | **Serperior** | Adaptability | Life Orb | Giga Drain, Dragon Pulse, Aura Sphere, Glare |

### Pilot Flynn [Normal] (`tr_149`, `gym_trainer`, Split 5)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 41 | **Staraptor** | Intimidate | — | Brave Bird, Close Combat, U-turn, Quick Attack |
| 42 | **Noctowl** | Tinted Lens | — | Air Slash, Psychic, Moonblast, Roost |

### Pilot Winslow [Normal] (`tr_150`, `gym_trainer`, Split 5)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 41 | **Togekiss** | Serene Grace | Sitrus Berry | Tailwind, Air Slash, Dazzling Gleam, Roost |
| 42 | **Sigilyph** | Magic Guard | — | Air Slash, Psychic, Energy Ball, Heat Wave |

### Pilot Ewing [Normal] (`tr_151`, `gym_trainer`, Split 5)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 41 | **Pidgeot** | No Guard | — | Tailwind, Hurricane, Heat Wave, U-turn |
| 42 | **Unfezant** | Gale Wings | — | Brave Bird, Return, U-turn, Tailwind |

### Pilot Chase [Normal] (`tr_152`, `gym_trainer`, Split 5)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 41 | **Mantine** | Water Absorb | — | Scald, Air Slash, Ice Beam, Roost |
| 42 | **Gyarados** | Intimidate | — | Waterfall, Bounce, Crunch, Dragon Dance |

### Pilot Elron [Normal] (`tr_332`, `gym_trainer`, Split 5)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 41 | **Aerodactyl** | Rock Head | — | Rock Slide, Dual Wingbeat, Earthquake, Taunt |
| 42 | **Archeops** | Rock Head | — | Acrobatics, Rock Slide, U-turn, Earth Power |

### Skyla [Normal] (`tr_155`, `gym_leader`, Split 5)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 43 | **Skarmory** | Sturdy | Rocky Helmet | Stealth Rock, Brave Bird, Body Press, Roost |
| 43 | **Talonflame** | Gale Wings | — | Tailwind, Flare Blitz, Brave Bird, U-turn |
| 43 | **Kilowattrel** | Competitive | — | Volt Switch, Air Slash, Thunderbolt, Roost |
| 44 | **Altaria** | Natural Cure | Altarianite | Hyper Voice, Dragon Pulse, Flamethrower, Roost |
| 45 | **Swanna** | No Guard | Expert Belt | Hurricane, Hydro Pump, Ice Beam, Roost |

### Skyla [Challenge] (`tr_769`, `gym_leader`, Split 5)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 43 | **Skarmory** | Sturdy | Rocky Helmet | Stealth Rock, Body Press, Brave Bird, Roost |
| 43 | **Talonflame** | Gale Wings | Heavy-Duty Boots | Tailwind, Flare Blitz, Brave Bird, Will-O-Wisp |
| 44 | **Kilowattrel** | Competitive | Focus Sash | Hurricane, Thunderbolt, Volt Switch, Weather Ball |
| 44 | **Braviary** | Defiant | Choice Scarf | Brave Bird, Close Combat, Iron Head, U-turn |
| 44 | **Altaria** | Natural Cure | Altarianite | Hyper Voice, Dragon Pulse, Fire Blast, Roost |
| 45 | **Swanna** | No Guard | Life Orb | Hurricane, Hydro Pump, Ice Beam, Roost |

### Hugh [Normal] (`tr_378`, `rival`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 46 | **Unfezant** | Gale Wings | Heavy-Duty Boots | Brave Bird, Return, U-turn, Tailwind |
| 46 | **Simipour** | Competitive | Sitrus Berry | Scald, Ice Beam, Grass Knot, Acrobatics |
| 46 | **Bouffalant** | Sap Sipper | Assault Vest | Head Charge, Earthquake, Wild Charge, Megahorn |
| 46 | **Boltund** | Strong Jaw | Expert Belt | Wild Charge, Crunch, Play Rough, Volt Switch |
| 47 | **Scrafty** | Intimidate | Leftovers | Drain Punch, Crunch, Ice Punch, Dragon Dance |
| 48 | **Emboar** | Intimidate | Life Orb | Flare Blitz, Earthquake, Superpower, Wild Charge |

### Hugh [Normal] (`tr_379`, `rival`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 46 | **Unfezant** | Gale Wings | Heavy-Duty Boots | Brave Bird, Return, U-turn, Tailwind |
| 46 | **Simisage** | Tough Claws | Sitrus Berry | Giga Drain, Ice Beam, Grass Knot, Acrobatics |
| 46 | **Bouffalant** | Sap Sipper | Assault Vest | Head Charge, Earthquake, Wild Charge, Megahorn |
| 46 | **Boltund** | Strong Jaw | Expert Belt | Wild Charge, Crunch, Play Rough, Volt Switch |
| 47 | **Scrafty** | Intimidate | Leftovers | Drain Punch, Crunch, Ice Punch, Dragon Dance |
| 48 | **Samurott** | Sharpness | Life Orb | Razor Shell, Ice Beam, Sacred Sword, Protect |

### Hugh [Normal] (`tr_380`, `rival`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 46 | **Unfezant** | Gale Wings | Heavy-Duty Boots | Brave Bird, Return, U-turn, Tailwind |
| 46 | **Simisear** | Solar Power | Sitrus Berry | Flamethrower, Ice Beam, Grass Knot, Acrobatics |
| 46 | **Bouffalant** | Sap Sipper | Assault Vest | Head Charge, Earthquake, Wild Charge, Megahorn |
| 46 | **Boltund** | Strong Jaw | Expert Belt | Wild Charge, Crunch, Play Rough, Volt Switch |
| 47 | **Scrafty** | Intimidate | Leftovers | Drain Punch, Crunch, Ice Punch, Dragon Dance |
| 48 | **Serperior** | Adaptability | Life Orb | Leaf Storm, Dragon Pulse, Hidden Power, Protect |

### Veteran Lucius [Normal] (`tr_381`, `gym_trainer`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 49 | **Gabite** | Default | Eviolite | Earthquake, Dragon Claw, Rock Slide, Stealth Rock |
| 49 | **Zweilous** | Default | Eviolite | Crunch, Dragon Tail, Fire Fang, Body Slam |
| 50 | **Fraxure** | Default | Eviolite | Dragon Dance, Dragon Claw, Iron Head, X-Scissor |

### Veteran Jerry [Normal] (`tr_382`, `gym_trainer`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 50 | **Flapple** | Tough Claws | — | Grav Apple, Dragon Rush, Sucker Punch, U-turn |
| 50 | **Noivern** | Infiltrator | Heavy-Duty Boots | Draco Meteor, Hurricane, Flamethrower, U-turn |
| 51 | **Druddigon** | Rough Skin | Rocky Helmet | Dragon Claw, Fire Punch, Sucker Punch, Glare |

### Veteran Rhona [Normal] (`tr_383`, `gym_trainer`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 50 | **Appletun** | Thick Fat | Leftovers | Apple Acid, Dragon Pulse, Recover, Leech Seed |
| 50 | **Sliggoo** | Default | Eviolite | Dragon Pulse, Muddy Water, Sludge Bomb, Acid Armor |
| 51 | **Druddigon** | Rough Skin | Assault Vest | Outrage, Earthquake, Iron Head, Gunk Shot |

### Veteran Ron [Normal] (`tr_384`, `gym_trainer`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 50 | **Tatsugiri** | Storm Drain | Focus Sash | Draco Meteor, Muddy Water, Icy Wind, Nasty Plot |
| 50 | **Drakloak** | Default | Eviolite | Dragon Darts, Hex, Will-O-Wisp, U-turn |
| 51 | **Druddigon** | Rough Skin | Sitrus Berry | Dragon Claw, Superpower, Fire Punch, Stealth Rock |

### Veteran Denae [Normal] (`tr_385`, `gym_trainer`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 50 | **Cyclizar** | Regenerator | Heavy-Duty Boots | Dragon Claw, Rapid Spin, U-turn, Knock Off |
| 50 | **Duraludon** | Default | Assault Vest | Flash Cannon, Dragon Pulse, Body Press, Thunderbolt |
| 51 | **Druddigon** | Rough Skin | Life Orb | Dragon Claw, Iron Head, Earthquake, Sucker Punch |

### Drayden [Normal] (`tr_159`, `gym_leader`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 51 | **Druddigon** | Rough Skin | Rocky Helmet | Stealth Rock, Glare, Dragon Tail, Fire Punch |
| 51 | **Flygon** | Tinted Lens | — | Earthquake, Dragon Claw, U-turn, Stone Edge |
| 51 | **Goodra** | Sap Sipper | — | Draco Meteor, Surf, Sludge Bomb, Flamethrower |
| 52 | **Drampa** | Berserk | Drampanite | Hyper Voice, Dragon Pulse, Flamethrower, Roost |
| 53 | **Haxorus** | Mold Breaker | Lum Berry | Scale Shot, Iron Head, Earthquake, Dragon Dance |

### Drayden [Challenge] (`tr_770`, `gym_leader`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 51 | **Druddigon** | Rough Skin | Rocky Helmet | Stealth Rock, Glare, Dragon Tail, Gunk Shot |
| 51 | **Flygon** | Tinted Lens | Choice Scarf | Earthquake, Outrage, U-turn, Stone Edge |
| 52 | **Goodra** | Regenerator | Assault Vest | Draco Meteor, Sludge Wave, Fire Blast, Surf |
| 52 | **Kommo-o** | Bulletproof | Expert Belt | Scale Shot, Body Press, Iron Head, Dragon Dance |
| 52 | **Drampa** | Berserk | Drampanite | Hyper Voice, Draco Meteor, Fire Blast, Focus Blast |
| 53 | **Haxorus** | Mold Breaker | Focus Sash | Scale Shot, Iron Head, Earthquake, Dragon Dance |

### Zinzolin [Normal] (`tr_704`, `evil_boss`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 49 | **Abomasnow** | Snow Warning | Icy Rock | Blizzard, Giga Drain, Aurora Veil, Ice Shard |
| 49 | **Cryogonal** | Levitate | Heavy-Duty Boots | Freeze-Dry, Flash Cannon, Recover, Rapid Spin |
| 49 | **Avalugg** | Sturdy | Leftovers | Avalanche, Body Press, Recover, Iron Defense |
| 50 | **Weavile** | Technician | Life Orb | Icicle Crash, Night Slash, Ice Shard, Low Kick |

### Zinzolin [Normal] (`tr_584`, `evil_boss`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 53 | **Abomasnow** | Snow Warning | Light Clay | Blizzard, Wood Hammer, Aurora Veil, Ice Shard |
| 53 | **Cryogonal** | Levitate | Heavy-Duty Boots | Freeze-Dry, Blizzard, Flash Cannon, Recover |
| 53 | **Cetitan** | Slush Rush | Sitrus Berry | Icicle Crash, Liquidation, Earthquake, Ice Shard |
| 54 | **Weavile** | Technician | Focus Sash | Triple Axel, Knock Off, Ice Shard, Swords Dance |

### Shadow Triad [Normal] (`tr_583`, `evil_boss`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 52 | **Sneasler** | Unburden | Focus Sash | Close Combat, Dire Claw, Acrobatics, U-turn |
| 52 | **Bisharp** | Defiant | Eviolite | Iron Head, Sucker Punch, Night Slash, Swords Dance |
| 52 | **Absol** | Sharpness | Absolite | Night Slash, Play Rough, Close Combat, Swords Dance |
| 53 | **Kingambit** | Default | BlackGlasses | Kowtow Cleave, Iron Head, Sucker Punch, Low Kick |

### Swimmer Kyle [Normal] (`tr_308`, `gym_trainer`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 53 | **Pelipper** | Drizzle | Damp Rock | Scald, Hurricane, U-turn, Roost |
| 53 | **Swanna** | No Guard | — | Surf, Hurricane, Ice Beam, Roost |
| 54 | **Cramorant** | Gulp Missile | Sitrus Berry | Surf, Hurricane, Ice Beam, Roost |

### Swimmer Kaoru [Normal] (`tr_309`, `gym_trainer`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 53 | **Toxapex** | Regenerator | Black Sludge | Scald, Toxic, Recover, Baneful Bunker |
| 54 | **Clawitzer** | Mega Launcher | Expert Belt | Water Pulse, Dark Pulse, Aura Sphere, Ice Beam |

### Swimmer Harold [Normal] (`tr_310`, `gym_trainer`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 53 | **Grapploct** | Iron Fist | Leftovers | Drain Punch, Liquidation, Ice Punch, Bulk Up |
| 54 | **Octillery** | Sniper | Expert Belt | Hydro Pump, Ice Beam, Flamethrower, Energy Ball |

### Swimmer Desiree [Normal] (`tr_311`, `gym_trainer`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 53 | **Lapras** | Water Absorb | Leftovers | Surf, Dragon Pulse, Freeze-Dry, Thunderbolt |
| 54 | **Milotic** | Marvel Scale | Flame Orb | Scald, Moonblast, Ice Beam, Recover |

### Marlon [Normal] (`tr_160`, `gym_leader`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 56 | **Pelipper** | Drizzle | Damp Rock | Weather Ball, Hurricane, U-turn, Roost |
| 56 | **Barraskewda** | Swift Swim | — | Liquidation, Close Combat, Poison Jab, Flip Turn |
| 56 | **Carracosta** | Sturdy | White Herb | Shell Smash, Waterfall, Rock Slide, Aqua Jet |
| 57 | **Wailord** | Multiscale | — | Water Spout, Ice Beam, Heavy Slam, Protect |
| 57 | **Starmie** | Natural Cure | Starminite | Surf, Psychic, Ice Beam, Recover |
| 58 | **Jellicent** | Water Absorb | Sitrus Berry | Water Spout, Shadow Ball, Ice Beam, Recover |

### Marlon [Challenge] (`tr_771`, `gym_leader`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 56 | **Pelipper** | Drizzle | Damp Rock | Weather Ball, Hurricane, U-turn, Roost |
| 56 | **Barraskewda** | Swift Swim | Choice Band | Wave Crash, Close Combat, Ice Fang, Flip Turn |
| 56 | **Carracosta** | Sturdy | White Herb | Shell Smash, Liquidation, Stone Edge, Aqua Jet |
| 57 | **Kingdra** | Swift Swim | Life Orb | Hydro Pump, Dragon Pulse, Ice Beam, Hurricane |
| 57 | **Starmie** | Analytic | Starminite | Hydro Pump, Psychic, Thunder, Ice Beam |
| 58 | **Jellicent** | Water Absorb | Leftovers | Scald, Hex, Will-O-Wisp, Recover |

### Zinzolin [Normal] (`tr_497`, `evil_boss`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 60 | **Abomasnow** | Snow Warning | Light Clay | Blizzard, Giga Drain, Aurora Veil, Ice Shard |
| 60 | **Cryogonal** | Levitate | Heavy-Duty Boots | Freeze-Dry, Flash Cannon, Recover, Rapid Spin |
| 60 | **Avalugg** | Sturdy | Leftovers | Avalanche, Body Press, Recover, Iron Defense |
| 60 | **Cetitan** | Slush Rush | Sitrus Berry | Icicle Crash, Liquidation, Earthquake, Belly Drum |
| 61 | **Weavile** | Technician | Life Orb | Triple Axel, Knock Off, Ice Shard, Low Kick |

### Shadow Triad [Normal] (`tr_348`, `evil_boss`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 61 | **Sneasler** | Unburden | Focus Sash | Close Combat, Dire Claw, Acrobatics, U-turn |
| 61 | **Scizor** | Technician | Life Orb | Bullet Punch, U-turn, Close Combat, Swords Dance |
| 61 | **Kingambit** | Default | Leftovers | Kowtow Cleave, Iron Head, Sucker Punch, Swords Dance |
| 62 | **Malamar** | Contrary | Leftovers | Superpower, Night Slash, Psycho Cut, Rock Slide |

### Shadow Triad [Normal] (`tr_498`, `evil_boss`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 61 | **Ninjask** | Speed Boost | Focus Sash | U-turn, Dual Wingbeat, Protect, Swords Dance |
| 61 | **Escavalier** | Overcoat | Assault Vest | Megahorn, Iron Head, Close Combat, Knock Off |
| 61 | **Bisharp** | Defiant | Eviolite | Iron Head, Sucker Punch, Brick Break, Swords Dance |
| 62 | **Accelgor** | Sheer Force | Choice Specs | Bug Buzz, Dark Pulse, Energy Ball, U-turn |

### Shadow Triad [Normal] (`tr_499`, `evil_boss`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 61 | **Sableye** | Prankster | Leftovers | Will-O-Wisp, Knock Off, Recover, Taunt |
| 61 | **Dusknoir** | Iron Fist | Assault Vest | Shadow Sneak, Shadow Punch, Drain Punch, Earthquake |
| 61 | **Gengar** | Levitate | Focus Sash | Shadow Ball, Sludge Wave, Focus Blast, Nasty Plot |
| 62 | **Banette** | Prankster | Banettite | Shadow Claw, Double-Edge, Sucker Punch, Will-O-Wisp |

### Colress [Normal] (`tr_344`, `evil_boss`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 60 | **Magnezone** | Sturdy | Terrain Extender | Elec. Terrain, Volt Switch, Flash Cannon, Body Press |
| 60 | **Vikavolt** | Levitate | Heavy-Duty Boots | Bug Buzz, Rising Voltage, Energy Ball, Sticky Web |
| 60 | **Rotom (F2)** | Default | Leftovers | Volt Switch, Hydro Pump, Will-O-Wisp, Pain Split |
| 61 | **Beheeyem** | Analytic | Leftovers | Psychic, Rising Voltage, Energy Ball, Recover |
| 61 | **Metagross** | Clear Body | Metagrossite | Meteor Mash, Earthquake, Ice Punch, Bullet Punch |
| 62 | **Klinklang** | Clear Body | Life Orb | Shift Gear, Gear Grind, Wild Charge, Facade |

### Ghetsis [Normal] (`tr_345`, `evil_boss`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 63 | **Cofagrigus** | Mummy | Leftovers | Will-O-Wisp, Hex, Flash Cannon, Body Press |
| 63 | **Seismitoad** | Water Absorb | Rindo Berry | Stealth Rock, Scald, Earth Power, Sludge Bomb |
| 63 | **Toxicroak** | Dry Skin | Focus Sash | Drain Punch, Gunk Shot, Sucker Punch, Swords Dance |
| 64 | **Eelektross** | Levitate | Assault Vest | Volt Switch, Scald, Flamethrower, Giga Drain |
| 64 | **Malamar** | Contrary | Malamarite | Superpower, Knock Off, Psycho Cut, Rock Slide |
| 65 | **Hydreigon** | Levitate | Life Orb | Draco Meteor, Dark Pulse, Fire Blast, Flash Cannon |

### Hugh [Normal] (`tr_684`, `rival`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 68 | **Unfezant** | Gale Wings | Heavy-Duty Boots | Brave Bird, Return, U-turn, Tailwind |
| 68 | **Simipour** | Competitive | Focus Sash | Hydro Pump, Ice Beam, Grass Knot, Nasty Plot |
| 68 | **Bouffalant** | Sap Sipper | Assault Vest | Head Charge, Earthquake, Wild Charge, Close Combat |
| 68 | **Boltund** | Strong Jaw | Choice Scarf | Wild Charge, Crunch, Play Rough, Volt Switch |
| 69 | **Scrafty** | Intimidate | Scraftinite | Drain Punch, Crunch, Ice Punch, Dragon Dance |
| 70 | **Emboar** | Intimidate | Life Orb | Flare Blitz, Headlong Rush, Superpower, Wild Charge |

### Hugh [Normal] (`tr_685`, `rival`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 68 | **Unfezant** | Gale Wings | Heavy-Duty Boots | Brave Bird, Return, U-turn, Tailwind |
| 68 | **Simisage** | Tough Claws | Focus Sash | Leaf Storm, Ice Beam, Grass Knot, Nasty Plot |
| 68 | **Bouffalant** | Sap Sipper | Assault Vest | Head Charge, Earthquake, Wild Charge, Close Combat |
| 68 | **Boltund** | Strong Jaw | Choice Scarf | Wild Charge, Crunch, Play Rough, Volt Switch |
| 69 | **Scrafty** | Intimidate | Scraftinite | Drain Punch, Crunch, Ice Punch, Dragon Dance |
| 70 | **Samurott** | Sharpness | Life Orb | Liquidation, Sacred Sword, Ice Beam, Protect |

### Hugh [Normal] (`tr_686`, `rival`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 68 | **Unfezant** | Gale Wings | Heavy-Duty Boots | Brave Bird, Return, U-turn, Tailwind |
| 68 | **Simisear** | Solar Power | Focus Sash | Fire Blast, Ice Beam, Grass Knot, Nasty Plot |
| 68 | **Bouffalant** | Sap Sipper | Assault Vest | Head Charge, Earthquake, Wild Charge, Close Combat |
| 68 | **Boltund** | Strong Jaw | Choice Scarf | Wild Charge, Crunch, Play Rough, Volt Switch |
| 69 | **Scrafty** | Intimidate | Scraftinite | Drain Punch, Crunch, Ice Punch, Dragon Dance |
| 70 | **Serperior** | Adaptability | Life Orb | Leaf Storm, Dragon Pulse, Glare, Protect |

### Shauntal [Normal] (`tr_38`, `elite_four`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 70 | **Cofagrigus** | Mummy | Leftovers | Will-O-Wisp, Hex, Flash Cannon, Body Press |
| 70 | **Golurk** | No Guard | — | Earthquake, Shadow Punch, DynamicPunch, Rock Slide |
| 70 | **Drifblim** | Aftermath | — | Shadow Ball, Air Slash, Will-O-Wisp, Calm Mind |
| 71 | **Gengar** | Levitate | — | Shadow Ball, Sludge Wave, Focus Blast, Dazzling Gleam |
| 72 | **Chandelure** | Flash Fire | Chandelurite | Fire Blast, Shadow Ball, Energy Ball, Trick Room |

### Shauntal [Challenge] (`tr_772`, `elite_four`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 70 | **Cofagrigus** | Mummy | Leftovers | Will-O-Wisp, Hex, Flash Cannon, Body Press |
| 70 | **Golurk** | No Guard | Choice Band | Earthquake, Shadow Punch, DynamicPunch, Ice Punch |
| 71 | **Dragapult** | Infiltrator | Heavy-Duty Boots | Dragon Darts, Hex, Will-O-Wisp, U-turn |
| 71 | **Annihilape** | Defiant | Leftovers | Rage Fist, Drain Punch, Bulk Up, Taunt |
| 71 | **Gengar** | Levitate | Focus Sash | Shadow Ball, Sludge Wave, Focus Blast, Nasty Plot |
| 72 | **Chandelure** | Infiltrator | Chandelurite | Overheat, Shadow Ball, Energy Ball, Flame Charge |

### Grimsley [Normal] (`tr_40`, `elite_four`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 70 | **Liepard** | Prankster | Focus Sash | Fake Out, Knock Off, Encore, U-turn |
| 70 | **Krookodile** | Intimidate | — | Earthquake, Knock Off, Stone Edge, Stealth Rock |
| 70 | **Scrafty** | Intimidate | Leftovers | Drain Punch, Crunch, Ice Punch, Dragon Dance |
| 71 | **Weavile** | Technician | — | Icicle Crash, Knock Off, Ice Shard, Low Kick |
| 72 | **Absol** | Sharpness | Absolite | Night Slash, Play Rough, Close Combat, Swords Dance |

### Grimsley [Challenge] (`tr_773`, `elite_four`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 70 | **Liepard** | Prankster | Focus Sash | Fake Out, Thunder Wave, Encore, Parting Shot |
| 70 | **Krookodile** | Moxie | Choice Scarf | Earthquake, Crunch, Close Combat, Stone Edge |
| 71 | **Scrafty** | Intimidate | Sitrus Berry | Drain Punch, Knock Off, Iron Head, Dragon Dance |
| 71 | **Weavile** | Technician | Life Orb | Triple Axel, Knock Off, Ice Shard, Swords Dance |
| 71 | **Kingambit** | Supreme Overlord | Leftovers | Kowtow Cleave, Iron Head, Sucker Punch, Swords Dance |
| 72 | **Absol** | Sharpness | Absolite | Night Slash, Play Rough, Close Combat, Knock Off |

### Marshal [Normal] (`tr_39`, `elite_four`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 70 | **Throh** | Guts | Leftovers | Storm Throw, Knock Off, Earthquake, Bulk Up |
| 70 | **Sawk** | Sturdy | — | Close Combat, Stone Edge, Poison Jab, Knock Off |
| 70 | **Mienshao** | Regenerator | — | Hi Jump Kick, U-turn, Knock Off, Fake Out |
| 71 | **Lucario** | Adaptability | Lucarionite | Close Combat, Meteor Mash, Bullet Punch, Swords Dance |
| 72 | **Conkeldurr** | Guts | Flame Orb | Drain Punch, Mach Punch, Knock Off, Facade |

### Marshal [Challenge] (`tr_774`, `elite_four`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 70 | **Mienshao** | Regenerator | Focus Sash | Close Combat, U-turn, Knock Off, Fake Out |
| 70 | **Sawk** | Sturdy | Choice Scarf | Close Combat, Stone Edge, Ice Punch, Earthquake |
| 71 | **Hawlucha** | Unburden | White Herb | Acrobatics, Close Combat, Iron Head, Swords Dance |
| 71 | **Annihilape** | Defiant | Leftovers | Rage Fist, Drain Punch, Ice Punch, Bulk Up |
| 71 | **Lucario** | Adaptability | Lucarionite | Aura Sphere, Flash Cannon, Vacuum Wave, Nasty Plot |
| 72 | **Conkeldurr** | Guts | Flame Orb | Drain Punch, Mach Punch, Ice Punch, Facade |

### Caitlin [Normal] (`tr_41`, `elite_four`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 70 | **Musharna** | Synchronize | Leftovers | Psychic, Moonblast, Calm Mind, Moonlight |
| 70 | **Sigilyph** | Magic Guard | — | Air Slash, Psyshock, Heat Wave, Roost |
| 70 | **Reuniclus** | Magic Guard | Leftovers | Psyshock, Focus Blast, Shadow Ball, Recover |
| 71 | **Metagross** | Clear Body | — | Meteor Mash, Earthquake, Ice Punch, Bullet Punch |
| 72 | **Gardevoir** | Trace | Gardevoirite | Hyper Voice, Psyshock, Focus Blast, Calm Mind |

### Caitlin [Challenge] (`tr_775`, `elite_four`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 70 | **Indeedee** | Psychic Surge | Terrain Extender | Psychic, Dazzling Gleam, Mystical Fire, Hyper Voice |
| 70 | **Sigilyph** | Magic Guard | Life Orb | Psychic, Air Slash, Heat Wave, Calm Mind |
| 71 | **Reuniclus** | Magic Guard | Life Orb | Psyshock, Focus Blast, Calm Mind, Recover |
| 71 | **Gothitelle** | Competitive | Focus Sash | Psychic, Dark Pulse, Thunderbolt, Nasty Plot |
| 71 | **Metagross** | Clear Body | Assault Vest | Meteor Mash, Earthquake, ThunderPunch, Bullet Punch |
| 72 | **Gardevoir** | Trace | Gardevoirite | Hyper Voice, Psyshock, Mystical Fire, Calm Mind |

### Iris [Normal] (`tr_341`, `champion`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 72 | **Hydreigon** | Default | — | Draco Meteor, Dark Pulse, Flamethrower, Flash Cannon |
| 72 | **Druddigon** | Rough Skin | — | Stealth Rock, Dragon Tail, Fire Punch, Gunk Shot |
| 72 | **Goodra** | Sap Sipper | Assault Vest | Dragon Pulse, Surf, Sludge Bomb, Ice Beam |
| 73 | **Kommo-o** | Bulletproof | Sitrus Berry | Close Combat, Dragon Claw, Poison Jab, Dragon Dance |
| 73 | **Dragonite** | Multiscale | Heavy-Duty Boots | ExtremeSpeed, Outrage, Earthquake, Fire Punch |
| 74 | **Haxorus** | Mold Breaker | Focus Sash | Scale Shot, Iron Head, Earthquake, Dragon Dance |

### Iris [Challenge] (`tr_776`, `champion`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 72 | **Hydreigon** | Default | Choice Scarf | Draco Meteor, Dark Pulse, Fire Blast, U-turn |
| 72 | **Goodra** | Gooey | Assault Vest | Draco Meteor, Surf, Thunderbolt, Sludge Wave |
| 73 | **Kommo-o** | Bulletproof | Lum Berry | Drain Punch, Dragon Claw, Iron Head, Dragon Dance |
| 73 | **Salamence** | Intimidate | Salamencite | Double-Edge, Earthquake, Dragon Dance, Roost |
| 73 | **Dragonite** | Multiscale | Heavy-Duty Boots | ExtremeSpeed, Dragon Claw, Earthquake, Dragon Dance |
| 74 | **Haxorus** | Mold Breaker | Focus Sash | Scale Shot, Iron Head, Earthquake, Dragon Dance |

### Twins Lia & Lily [Normal] (`tr_175`, `regular`, Split 0)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 12 | **Nidoran F** | Default | — | Growl, Scratch, Tail Whip, Double Kick |
| 12 | **Nidoran M** | Default | — | Leer, Peck, Focus Energy, Double Kick |
| 13 | **Volbeat** | Prankster | — | ThunderShock, Quick Attack, Confuse Ray, Moonlight |
| 13 | **Illumise** | Prankster | — | Disarming Voice, Charm, Moonlight, Sweet Scent |

### Boss Trainer Harmon [Normal] (`tr_197`, `regular`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 96 | **Torterra** | Bulletproof | Leftovers | Wood Hammer, Earthquake, Stone Edge, Rock Polish |
| 96 | **Arcanine** | Default | Choice Band | Flare Blitz, ExtremeSpeed, Wild Charge, Close Combat |
| 96 | **Thundurus** | Prankster | Life Orb | Thunderbolt, Focus Blast, Grass Knot, Nasty Plot |
| 97 | **Venusaur** | Thick Fat | Venusaurite | Giga Drain, Sludge Bomb, Synthesis, Leech Seed |

### Infielder Connor [Normal] (`tr_232`, `regular`, Split 3)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 28 | **Staravia** | Default | — | Wing Attack, Quick Attack, Aerial Ace, Endeavor |
| 28 | **Sandile** | Default | — | Assurance, Mud-Slap, Bite, Sand Tomb |
| 30 | **Electrode** | Aftermath | — | Spark, Flash Cannon, Screech, Charge Beam |

### Hiker Teppei [Normal] (`tr_487`, `regular`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 76 | **Mawile** | Intimidate | Sitrus Berry | Play Rough, Iron Head, Sucker Punch, Swords Dance |
| 76 | **Bastiodon** | Bulletproof | Leftovers | Iron Head, Rock Slide, Stealth Rock, Iron Defense |
| 77 | **Aggron** | Rock Head | Assault Vest | Iron Head, Body Press, Earthquake, Stone Edge |

### Hiker Manuel [Normal] (`tr_488`, `regular`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 76 | **Swoobat** | Simple | Sitrus Berry | Air Slash, Psychic, Calm Mind, Roost |
| 76 | **Donphan** | Sturdy | Leftovers | Earthquake, Ice Shard, Knock Off, Rapid Spin |
| 77 | **Golem** | Rock Head | Soft Sand | Earthquake, Stone Edge, Sucker Punch, Explosion |

### Psychic Dua [Normal] (`tr_510`, `regular`, Split 2)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 26 | **Kirlia** | Default | — | Confusion, Magical Leaf, Draining Kiss, Calm Mind |
| 26 | **Mime Jr.** | Default | — | Encore, Light Screen, Reflect, Psybeam |
| 27 | **Gothita** | Default | — | Psybeam, Faint Attack, Psyshock, Fake Tears |

### Nurse Mariah [Normal] (`tr_670`, `regular`, Split 2)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 26 | **Steenee** | Default | — | Rapid Spin, Magical Leaf, DoubleSlap, Stomp |
| 26 | **Audino** | Regenerator | — | Disarming Voice, Hyper Voice, Dazzling Gleam, Wish |
| 27 | **Clefairy** | Default | — | Stored Power, Cosmic Power, Wake-Up Slap, Sing |
| 27 | **Chansey** | Default | — | DoubleSlap, Softboiled, Take Down, Refresh |

### Lass Diana [Normal] (`tr_700`, `regular`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 63 | **Hippowdon** | Sand Stream | Leftovers | Earthquake, Rock Slide, Crunch, Slack Off |
| 63 | **Stoutland** | Sand Rush | Sitrus Berry | Retaliate, Crunch, Fire Fang, Wild Charge |
| 64 | **Sandslash** | Sand Rush | Soft Sand | Earthquake, Stone Edge, X-Scissor, Swords Dance |

### Rood [Normal] (`tr_346`, `evil_boss`, Split 4)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 34 | **Swoobat** | Simple | Sitrus Berry | Air Slash, Psyshock, Calm Mind, Roost |
| 34 | **Bronzong** | Levitate | Light Clay | Extrasensory, Gyro Ball, Stealth Rock, Reflect |
| 35 | **Slowking** | Regenerator | Leftovers | Scald, Psychic, Ice Beam, Slack Off |
| 36 | **Stoutland** | Intimidate | Sitrus Berry | Return, Crunch, Play Rough, Work Up |

### Subway Boss Ingo [Normal] (`tr_732`, `rival`, Split 3)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 30 | **Carkol** | Default | Eviolite | Rock Slide, Flame Charge, Rapid Spin, Protect |
| 30 | **Accelgor** | Unburden | Focus Sash | Bug Buzz, Dark Pulse, Giga Drain, U-turn |
| 31 | **Boldore** | Sturdy | Sitrus Berry | Rock Slide, Earthquake, Heavy Slam, Protect |

### Subway Boss Emmet [Normal] (`tr_733`, `rival`, Split 3)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 30 | **Escavalier** | Overcoat | Leftovers | X-Scissor, Iron Head, Knock Off, Protect |
| 30 | **Bellibolt** | Electromorphosis | Sitrus Berry | Parabolic Charge, Volt Switch, Mud Shot, Slack Off |
| 31 | **Gurdurr** | Guts | Eviolite | Drain Punch, Mach Punch, Rock Slide, Bulk Up |

### Shauntal [Normal] (`tr_143`, `elite_four`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 80 | **Froslass** | Cursed Body | Focus Sash | Nasty Plot, Ice Beam, Shadow Ball, Destiny Bond |
| 80 | **Cofagrigus** | Purifying Salt | — | Will-O-Wisp, Hex, Flash Cannon, Body Press |
| 81 | **Dragapult** | Default | — | Dragon Darts, Shadow Ball, Flamethrower, U-turn |
| 81 | **Spectrier** | Default | Life Orb | Shadow Ball, Dark Pulse, Will-O-Wisp, Calm Mind |
| 81 | **Gengar** | Levitate | Gengarite | Shadow Ball, Sludge Wave, Focus Blast, Nasty Plot |
| 82 | **Chandelure** | Infiltrator | Focus Sash | Fire Blast, Shadow Ball, Energy Ball, Trick Room |

### Shauntal [Challenge] (`tr_777`, `elite_four`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 81 | **Froslass** | Cursed Body | Focus Sash | Nasty Plot, Blizzard, Shadow Ball, Taunt |
| 81 | **Annihilape** | Defiant | Leftovers | Rage Fist, Drain Punch, Ice Punch, Bulk Up |
| 82 | **Dragapult** | Default | Heavy-Duty Boots | Dragon Darts, Hex, Will-O-Wisp, U-turn |
| 82 | **Spectrier** | Default | Life Orb | Shadow Ball, Hex, Will-O-Wisp, Nasty Plot |
| 82 | **Gengar** | Levitate | Gengarite | Shadow Ball, Sludge Wave, Focus Blast, Dazzling Gleam |
| 83 | **Chandelure** | Infiltrator | Focus Sash | Overheat, Shadow Ball, Energy Ball, Flame Charge |

### Marshal [Normal] (`tr_144`, `elite_four`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 80 | **Throh** | Guts | Leftovers | Storm Throw, Knock Off, Earthquake, Bulk Up |
| 80 | **Machamp** | No Guard | — | DynamicPunch, Knock Off, Bullet Punch, Stone Edge |
| 81 | **Mienshao** | Regenerator | — | Close Combat, U-turn, Knock Off, Fake Out |
| 81 | **Urshifu** | Default | Choice Band | Close Combat, Sucker Punch, Iron Head, U-turn |
| 81 | **Lucario** | Adaptability | Lucarionite | Close Combat, Meteor Mash, Bullet Punch, Swords Dance |
| 82 | **Conkeldurr** | Guts | Flame Orb | Drain Punch, Mach Punch, Knock Off, Facade |

### Marshal [Challenge] (`tr_779`, `elite_four`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 81 | **Mienshao** | Regenerator | Focus Sash | Close Combat, U-turn, Knock Off, Fake Out |
| 81 | **Annihilape** | Defiant | Leftovers | Rage Fist, Drain Punch, Ice Punch, Bulk Up |
| 82 | **Iron Hands** | Default | Assault Vest | Drain Punch, Wild Charge, Ice Punch, Fake Out |
| 82 | **Urshifu** | Default | Choice Scarf | Close Combat, Sucker Punch, Poison Jab, U-turn |
| 82 | **Lucario** | Adaptability | Lucarionite | Aura Sphere, Flash Cannon, Vacuum Wave, Nasty Plot |
| 83 | **Conkeldurr** | Guts | Flame Orb | Drain Punch, Mach Punch, Ice Punch, Facade |

### Grimsley [Normal] (`tr_145`, `elite_four`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 80 | **Liepard** | Prankster | Focus Sash | Fake Out, Thunder Wave, Encore, Parting Shot |
| 80 | **Tyranitar** | Sand Stream | — | Stealth Rock, Rock Blast, Knock Off, Earthquake |
| 81 | **Houndoom** | Flash Fire | — | Fire Blast, Dark Pulse, Sludge Bomb, Nasty Plot |
| 81 | **Kingambit** | Supreme Overlord | Leftovers | Kowtow Cleave, Iron Head, Sucker Punch, Swords Dance |
| 81 | **Yveltal** | Default | Heavy-Duty Boots | Oblivion Wing, Dark Pulse, Heat Wave, Sucker Punch |
| 82 | **Absol** | Sharpness | Absolite | Night Slash, Play Rough, Close Combat, Swords Dance |

### Grimsley [Challenge] (`tr_778`, `elite_four`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 81 | **Grimmsnarl** | Prankster | Light Clay | Reflect, Light Screen, Spirit Break, Parting Shot |
| 81 | **Tyranitar** | Sand Stream | Chople Berry | Rock Blast, Knock Off, Earthquake, Dragon Dance |
| 82 | **Weavile** | Technician | Focus Sash | Triple Axel, Knock Off, Ice Shard, Swords Dance |
| 82 | **Kingambit** | Supreme Overlord | Leftovers | Kowtow Cleave, Iron Head, Sucker Punch, Swords Dance |
| 82 | **Yveltal** | Default | Life Orb | Oblivion Wing, Dark Pulse, Focus Blast, U-turn |
| 83 | **Absol** | Sharpness | Absolite | Night Slash, Play Rough, Close Combat, Knock Off |

### Caitlin [Normal] (`tr_146`, `elite_four`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 80 | **Musharna** | Magic Bounce | Leftovers | Psychic, Moonblast, Calm Mind, Moonlight |
| 80 | **Gothitelle** | Competitive | — | Psychic, Dark Pulse, Thunderbolt, Calm Mind |
| 81 | **Gallade** | Sharpness | — | Sacred Sword, Psycho Cut, Leaf Blade, Night Slash |
| 81 | **Reuniclus** | Magic Guard | Leftovers | Psyshock, Focus Blast, Shadow Ball, Recover |
| 81 | **Metagross** | Clear Body | Assault Vest | Psychic Fangs, Meteor Mash, Body Press, Bullet Punch |
| 82 | **Gardevoir** | Trace | Gardevoirite | Hyper Voice, Psyshock, Mystical Fire, Calm Mind |

### Caitlin [Challenge] (`tr_780`, `elite_four`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 81 | **Tapu Lele** | Psychic Surge | Choice Scarf | Psychic, Moonblast, Focus Blast, Energy Ball |
| 81 | **Gallade** | Sharpness | Focus Sash | Sacred Sword, Psycho Cut, Night Slash, Swords Dance |
| 82 | **Reuniclus** | Magic Guard | Life Orb | Psyshock, Focus Blast, Calm Mind, Recover |
| 82 | **Gothitelle** | Competitive | Leftovers | Psychic, Dark Pulse, Thunderbolt, Nasty Plot |
| 82 | **Metagross** | Clear Body | Assault Vest | Psychic Fangs, Meteor Mash, Body Press, Bullet Punch |
| 83 | **Gardevoir** | Trace | Gardevoirite | Hyper Voice, Psyshock, Focus Blast, Calm Mind |

### Iris [Normal] (`tr_536`, `champion`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 82 | **Druddigon** | Rough Skin | Rocky Helmet | Stealth Rock, Glare, Dragon Tail, Fire Punch |
| 82 | **Hydreigon** | Default | — | Draco Meteor, Dark Pulse, Fire Blast, Flash Cannon |
| 83 | **Salamence** | Intimidate | — | Double-Edge, Earthquake, Dragon Dance, Roost |
| 83 | **Dragonite** | Multiscale | Heavy-Duty Boots | Scale Shot, Ice Spinner, ExtremeSpeed, Dragon Dance |
| 84 | **Rayquaza** | Default | Life Orb | Dragon Ascent, ExtremeSpeed, Earthquake, Fire Blast |
| 85 | **Haxorus** | Mold Breaker | Focus Sash | Scale Shot, Iron Head, Earthquake, Dragon Dance |

### Iris [Challenge] (`tr_781`, `champion`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 83 | **Hydreigon** | Default | Choice Scarf | Draco Meteor, Dark Pulse, Fire Blast, U-turn |
| 83 | **Kommo-o** | Bulletproof | Lum Berry | Close Combat, Dragon Claw, Iron Head, Dragon Dance |
| 84 | **Salamence** | Intimidate | Salamencite | Double-Edge, Earthquake, Dragon Dance, Roost |
| 84 | **Dragonite** | Multiscale | Heavy-Duty Boots | Scale Shot, Ice Spinner, ExtremeSpeed, Dragon Dance |
| 85 | **Rayquaza** | Default | Life Orb | Dragon Ascent, ExtremeSpeed, Earthquake, Dragon Dance |
| 86 | **Haxorus** | Mold Breaker | Focus Sash | Scale Shot, Iron Head, Earthquake, Dragon Dance |

### Ace Trainer Summer [Normal] (`tr_313`, `Route Foreshadowing (Rain)`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 45 | **Pelipper** | Drizzle | Damp Rock | Weather Ball, Hurricane, U-turn, Roost |
| 45 | **Greninja** | Protean | — | Surf, Dark Pulse, Ice Beam, U-turn |
| 46 | **Starmie** | Natural Cure | — | Surf, Psychic, Thunder, Flip Turn |

### Black Belt Wesley [Normal] (`tr_730`, `Route Fighting Showcase`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 46 | **Hitmonlee** | Reckless | — | Hi Jump Kick, Knock Off, Stone Edge, Mach Punch |
| 46 | **Hitmonchan** | Iron Fist | — | Drain Punch, Ice Punch, ThunderPunch, Mach Punch |
| 47 | **Conkeldurr** | Iron Fist | Sitrus Berry | Drain Punch, Mach Punch, Ice Punch, Rock Slide |

### Ace Trainer Angi [Normal] (`tr_133`, `Route Redux Showcase (Fairy/Grass & Scrappy)`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 47 | **Florges** | Grassy Surge | — | Moonblast, Giga Drain, Synthesis, Calm Mind |
| 47 | **Lopunny** | Scrappy | — | Close Combat, Return, Fake Out, Triple Axel |
| 48 | **Chandelure** | Infiltrator | Sitrus Berry | Flamethrower, Shadow Ball, Energy Ball, Will-O-Wisp |

### Black Belt Jeriel [Normal] (`tr_300`, `Route Fighting Striker`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 48 | **Breloom** | Technician | — | Mach Punch, Bullet Seed, Rock Tomb, Spore |
| 48 | **Medicham** | Pure Power | — | Close Combat, Zen Headbutt, Bullet Punch, Fake Out |
| 49 | **Heracross** | Moxie | Sitrus Berry | Megahorn, Close Combat, Rock Slide, Night Slash |

### Team Plasma Grunt (Frigate) [Normal] (`tr_586`, `Plasma Frigate Elite Grunt`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 51 | **Bombirdier** | Rocky Payload | — | Rock Slide, Knock Off, Brave Bird, U-turn |
| 51 | **Toxtricity** | Punk Rock | — | Overdrive, Sludge Bomb, Boomburst, Volt Switch |
| 52 | **Weezing** | Levitate | Black Sludge | Sludge Bomb, Will-O-Wisp, Flamethrower, Pain Split |

### Black Belt Kenneth [Normal] (`tr_326`, `Route Crustacean Trio`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 52 | **Kingler** | Sheer Force | — | Liquidation, Iron Head, Rock Slide, Bullet Punch |
| 52 | **Crabominable** | Iron Fist | — | Ice Hammer, Drain Punch, ThunderPunch, Mach Punch |
| 53 | **Crustle** | Sturdy | Sitrus Berry | Shell Smash, X-Scissor, Rock Slide, Earthquake |

### Pokemon Ranger Johan [Normal] (`tr_473`, `Route Steel Showcase`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 52 | **Tinkaton** | Steelworker | — | Gigaton Hammer, Play Rough, Knock Off, Fake Out |
| 52 | **Steelix** | Sheer Force | — | Iron Head, Earthquake, Rock Slide, Stealth Rock |
| 53 | **Aggron** | Rock Head | Sitrus Berry | Head Smash, Iron Head, Earthquake, Body Press |

### Pokemon Ranger Mikiko [Normal] (`tr_474`, `Route Ground/Dragon Preview`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 52 | **Krookodile** | Intimidate | — | Earthquake, Knock Off, Rock Slide, Taunt |
| 52 | **Gliscor** | Tough Claws | — | Earthquake, Acrobatics, U-turn, Roost |
| 53 | **Flygon** | Tinted Lens | Sitrus Berry | Earthquake, Dragon Claw, U-turn, Rock Slide |

### Ace Trainer Jeanne [Normal] (`tr_353`, `Marlon Foreshadowing (Rain)`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 54 | **Pelipper** | Drizzle | Damp Rock | Weather Ball, Hurricane, U-turn, Roost |
| 54 | **Drednaw** | Swift Swim | — | Liquidation, Close Combat, Crunch, Swords Dance |
| 55 | **Wailord** | Multiscale | — | Water Spout, Ice Beam, Heavy Slam, Protect |

### Ace Trainer Doyle [Normal] (`tr_350`, `Route Water/Bug Synergy`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 54 | **Golisopod** | Tough Claws | — | First Impression, Leech Life, Liquidation, Close Combat |
| 54 | **Kingdra** | Sniper | — | Surf, Dragon Pulse, Ice Beam, Flip Turn |
| 55 | **Floatzel** | Technician | Sitrus Berry | Wave Crash, Aqua Jet, Ice Spinner, Brick Break |

### Ace Trainer Enzio [Normal] (`tr_352`, `Route Water Breaker Squad`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 54 | **Sharpedo** | Speed Boost | — | Liquidation, Crunch, Ice Fang, Protect |
| 54 | **Crawdaunt** | Adaptability | — | Crabhammer, Knock Off, Aqua Jet, Swords Dance |
| 55 | **Basculegion** | Adaptability | Sitrus Berry | Wave Crash, Shadow Ball, Aqua Jet, Flip Turn |

### Ace Trainer Lucca [Normal] (`tr_43`, `Victory Road Champions Gauntlet`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 59 | **Corviknight** | Mirror Armor | — | Brave Bird, Body Press, U-turn, Roost |
| 59 | **Kommo-o** | Bulletproof | — | Scale Shot, Body Press, Iron Head, Dragon Dance |
| 59 | **Excadrill** | Mold Breaker | — | High Horsepower, Iron Head, Rock Slide, Rapid Spin |
| 60 | **Arcanine** | Intimidate | Sitrus Berry | Flare Blitz, ExtremeSpeed, Wild Charge, Close Combat |


## 5. Johto Gyms, Elite Four, Champion & Legends (22 Trainers)

### Alder [Normal] (`tr_582`, `postgame_boss`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 76 | **Hawlucha** | Unburden | White Herb | Acrobatics, Close Combat, Swords Dance, Roost |
| 76 | **Bouffalant** | Sap Sipper | Assault Vest | Head Charge, Earthquake, Close Combat, Wild Charge |
| 77 | **Kleavor** | Sharpness | Focus Sash | Stone Axe, X-Scissor, Close Combat, U-turn |
| 77 | **Annihilape** | Defiant | Leftovers | Rage Fist, Drain Punch, Ice Punch, Bulk Up |
| 77 | **Pinsir** | Mold Breaker | Pinsirite | Return, Earthquake, Close Combat, Swords Dance |
| 78 | **Volcarona** | Flame Body | Heavy-Duty Boots | Quiver Dance, Fiery Dance, Bug Buzz, Giga Drain |

### Falkner [Normal] (`tr_1086`, `gym_leader`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 85 | **Corviknight** | Mirror Armor | Rocky Helmet | Brave Bird, Body Press, Iron Defense, Roost |
| 85 | **Gliscor** | Poison Heal | Toxic Orb | Earthquake, Facade, U-turn, Protect |
| 85 | **Togekiss** | Serene Grace | Leftovers | Air Slash, Dazzling Gleam, Flamethrower, Tailwind |
| 86 | **Honchkrow** | Moxie | Life Orb | Brave Bird, Sucker Punch, Superpower, Heat Wave |
| 86 | **Staraptor** | Intimidate | Choice Scarf | Brave Bird, Close Combat, U-turn, Double-Edge |
| 87 | **Pidgeot** | No Guard | Pidgeotite | Hurricane, Heat Wave, Focus Blast, Roost |

### Bugsy [Normal] (`tr_1108`, `gym_leader`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 87 | **Araquanid** | Water Bubble | Heavy-Duty Boots | Sticky Web, Liquidation, Leech Life, Mirror Coat |
| 87 | **Yanmega** | Speed Boost | Life Orb | Bug Buzz, Dragon Pulse, Giga Drain, Protect |
| 87 | **Kleavor** | Sharpness | Focus Sash | Stone Axe, X-Scissor, Close Combat, Quick Attack |
| 88 | **Golisopod** | Tough Claws | Assault Vest | First Impression, Leech Life, Liquidation, Close Combat |
| 88 | **Heracross** | Moxie | Choice Scarf | Close Combat, Megahorn, Stone Edge, Knock Off |
| 89 | **Scizor** | Technician | Scizorite | Bullet Punch, Close Combat, Dual Wingbeat, Swords Dance |

### Whitney [Normal] (`tr_1141`, `gym_leader`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 89 | **Farigiraf** | Armor Tail | Leftovers | Hyper Voice, Psychic, Nasty Plot, Trick Room |
| 89 | **Clefable** | Magic Guard | Life Orb | Moonblast, Flamethrower, Calm Mind, Moonlight |
| 89 | **Lickilicky** | Unaware | Leftovers | Play Rough, Body Slam, Knock Off, Slack Off |
| 90 | **Bewear** | Fluffy | Leftovers | Drain Punch, Double-Edge, Ice Punch, Bulk Up |
| 90 | **Lopunny** | Scrappy | Lopunnite | Close Combat, Fake Out, Triple Axel, Swords Dance |
| 91 | **Miltank** | Scrappy | Leftovers | Body Slam, Earthquake, Milk Drink, Curse |

### Silver [Normal] (`tr_1083`, `rival`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 82 | **Weavile** | Technician | Focus Sash | Triple Axel, Knock Off, Ice Shard, Low Kick |
| 82 | **Talonflame** | Gale Wings | Heavy-Duty Boots | Flare Blitz, Brave Bird, U-turn, Will-O-Wisp |
| 83 | **Magnezone** | Sturdy | Air Balloon | Thunderbolt, Flash Cannon, Volt Switch, Body Press |
| 83 | **Mimikyu** | Default | Life Orb | Play Rough, Shadow Claw, Shadow Sneak, Swords Dance |
| 83 | **Alakazam** | Magic Guard | Alakazite | Nasty Plot, Psyshock, Focus Blast, Shadow Ball |
| 84 | **Feraligatr** | Sheer Force | Life Orb | Dragon Dance, Liquidation, Ice Punch, Crunch |

### Morty [Normal] (`tr_1070`, `gym_leader`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 84 | **Drifblim** | Unburden | Sitrus Berry | Will-O-Wisp, Hex, Tailwind, Shadow Ball |
| 84 | **Spiritomb** | Infiltrator | Leftovers | Will-O-Wisp, Sucker Punch, Foul Play, Pain Split |
| 84 | **Dusknoir** | Iron Fist | Assault Vest | Shadow Sneak, Poltergeist, Drain Punch, Earthquake |
| 85 | **Golurk** | No Guard | Choice Band | Earthquake, Shadow Punch, DynamicPunch, Stone Edge |
| 85 | **Mismagius** | Levitate | Focus Sash | Shadow Ball, Moonblast, Mystical Fire, Nasty Plot |
| 86 | **Gengar** | Levitate | Gengarite | Nasty Plot, Shadow Ball, Sludge Wave, Focus Blast |

### Cynthia [Normal] (`tr_456`, `postgame_boss`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 84 | **Spiritomb** | Intimidate | Leftovers | Will-O-Wisp, Sucker Punch, Dark Pulse, Pain Split |
| 84 | **Milotic** | Marvel Scale | Flame Orb | Scald, Moonblast, Ice Beam, Recover |
| 84 | **Glaceon** | Slush Rush | Heavy-Duty Boots | Blizzard, Freeze-Dry, Shadow Ball, Ice Shard |
| 85 | **Togekiss** | Serene Grace | Leftovers | Air Slash, Dazzling Gleam, Aura Sphere, Roost |
| 85 | **Lucario** | Adaptability | Life Orb | Close Combat, Meteor Mash, ExtremeSpeed, Swords Dance |
| 86 | **Garchomp** | Rough Skin | Garchompite | Scale Shot, Earthquake, Iron Head, Swords Dance |

### Chuck [Normal] (`tr_1059`, `gym_leader`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 80 | **Hitmontop** | Intimidate | Assault Vest | Fake Out, Close Combat, Sucker Punch, Rapid Spin |
| 80 | **Annihilape** | Defiant | Leftovers | Rage Fist, Drain Punch, Ice Punch, Bulk Up |
| 81 | **Quaquaval** | Moxie | Focus Sash | Aqua Step, Close Combat, Triple Axel, Flip Turn |
| 81 | **Machamp** | No Guard | Choice Band | DynamicPunch, Knock Off, Bullet Punch, Stone Edge |
| 81 | **Medicham** | Pure Power | Medichamite | Close Combat, Zen Headbutt, Bullet Punch, Fake Out |
| 82 | **Poliwrath** | Water Absorb | Sitrus Berry | Drain Punch, Liquidation, Ice Punch, Belly Drum |

### Jasmine [Normal] (`tr_1061`, `gym_leader`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 82 | **Skarmory** | Sturdy | Rocky Helmet | Stealth Rock, Body Press, Brave Bird, Roost |
| 82 | **Magnezone** | Sturdy | Air Balloon | Volt Switch, Flash Cannon, Thunderbolt, Body Press |
| 83 | **Tinkaton** | Steelworker | Air Balloon | Gigaton Hammer, Play Rough, Knock Off, Swords Dance |
| 83 | **Kingambit** | Supreme Overlord | Leftovers | Kowtow Cleave, Iron Head, Sucker Punch, Swords Dance |
| 83 | **Gholdengo** | Good as Gold | Leftovers | Nasty Plot, Make It Rain, Shadow Ball, Recover |
| 84 | **Steelix** | Sturdy | Steelixite | Heavy Slam, Earthquake, Stone Edge, Curse |

### Pryce [Normal] (`tr_1153`, `gym_leader`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 88 | **Abomasnow** | Snow Warning | Abomasite | Aurora Veil, Blizzard, Giga Drain, Ice Shard |
| 88 | **Arctozolt** | Slush Rush | Heavy-Duty Boots | Bolt Beak, Blizzard, Freeze-Dry, Low Kick |
| 88 | **Avalugg** | Sturdy | Heavy-Duty Boots | Avalanche, Body Press, Recover, Rapid Spin |
| 89 | **Weavile** | Technician | Focus Sash | Triple Axel, Knock Off, Ice Shard, Swords Dance |
| 89 | **Glalie** | Refrigerate | Focus Sash | Double-Edge, Earthquake, Ice Shard, Explosion |
| 90 | **Mamoswine** | Thick Fat | Life Orb | High Horsepower, Icicle Crash, Ice Shard, Knock Off |

### Clair [Normal] (`tr_1213`, `gym_leader`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 91 | **Gyarados** | Intimidate | Life Orb | Waterfall, Crunch, Earthquake, Dragon Dance |
| 91 | **Druddigon** | Rough Skin | Rocky Helmet | Stealth Rock, Glare, Dragon Tail, Fire Punch |
| 91 | **Garchomp** | Rough Skin | Yache Berry | Scale Shot, Earthquake, StompingTantrum, Swords Dance |
| 92 | **Kommo-o** | Bulletproof | Lum Berry | Close Combat, Dragon Claw, Iron Head, Dragon Dance |
| 92 | **Dragalge** | Adaptability | Dragalgite | Sludge Bomb, Draco Meteor, Flip Turn, Focus Blast |
| 93 | **Kingdra** | Swift Swim | Life Orb | Hydro Pump, Draco Meteor, Ice Beam, Rain Dance |

### Silver [Normal] (`tr_1244`, `rival`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 92 | **Weavile** | Technician | Focus Sash | Triple Axel, Knock Off, Ice Shard, Low Kick |
| 92 | **Magnezone** | Magnet Pull | Air Balloon | Thunderbolt, Flash Cannon, Volt Switch, Body Press |
| 93 | **Feraligatr** | Sheer Force | Life Orb | Dragon Dance, Liquidation, Ice Punch, Crunch |

### Silver [Normal] (`tr_1260`, `rival`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 94 | **Weavile** | Technician | Focus Sash | Triple Axel, Knock Off, Ice Shard, Swords Dance |
| 94 | **Talonflame** | Gale Wings | Heavy-Duty Boots | Flare Blitz, Brave Bird, U-turn, Tailwind |
| 95 | **Magnezone** | Magnet Pull | Choice Specs | Thunderbolt, Flash Cannon, Volt Switch, Body Press |
| 95 | **Mimikyu** | Default | Life Orb | Play Rough, Shadow Claw, Shadow Sneak, Swords Dance |
| 95 | **Alakazam** | Magic Guard | Alakazite | Nasty Plot, Psyshock, Focus Blast, Shadow Ball |
| 96 | **Feraligatr** | Sheer Force | Life Orb | Dragon Dance, Liquidation, Ice Punch, Crunch |

### Cynthia [Normal] (`tr_1261`, `postgame_boss`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 94 | **Spiritomb** | Intimidate | Leftovers | Will-O-Wisp, Sucker Punch, Foul Play, Pain Split |
| 94 | **Roserade** | Technician | Focus Sash | Leaf Storm, Sludge Bomb, Hidden Power, Sleep Powder |
| 95 | **Gastrodon** | Storm Drain | Leftovers | Scald, Earth Power, Ice Beam, Recover |
| 95 | **Lucario** | Adaptability | Life Orb | Close Combat, Meteor Mash, ExtremeSpeed, Swords Dance |
| 95 | **Milotic** | Marvel Scale | Flame Orb | Scald, Moonblast, Ice Beam, Recover |
| 96 | **Garchomp** | Rough Skin | Garchompite | Scale Shot, Earthquake, Iron Head, Swords Dance |

### Will [Normal] (`tr_1237`, `elite_four`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 94 | **Bronzong** | Levitate | Leftovers | Stealth Rock, Gyro Ball, Earthquake, Trick Room |
| 94 | **Xatu** | Magic Bounce | Heavy-Duty Boots | Psychic, Air Slash, Heat Wave, U-turn |
| 94 | **Farigiraf** | Armor Tail | Sitrus Berry | Hyper Voice, Psychic, Energy Ball, Nasty Plot |
| 94 | **Espathra** | Speed Boost | Focus Sash | Psychic, Dazzling Gleam, Calm Mind, Protect |
| 95 | **Latios** | Levitate | Life Orb | Draco Meteor, Psyshock, Surf, Recover |
| 95 | **Slowbro** | Regenerator | Slowbronite | Scald, Psyshock, Ice Beam, Slack Off |

### Koga [Normal] (`tr_1238`, `elite_four`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 95 | **Glimmora** | Toxic Debris | Focus Sash | Stealth Rock, Power Gem, Sludge Wave, Earth Power |
| 95 | **Scolipede** | Speed Boost | Life Orb | Megahorn, Poison Jab, Earthquake, Protect |
| 95 | **Weezing** | Levitate | Black Sludge | Sludge Bomb, Flamethrower, Will-O-Wisp, Pain Split |
| 95 | **Pecharunt** | Default | Leftovers | Malignant Chain, Shadow Ball, Parting Shot, Recover |
| 96 | **Beedrill** | Sniper | Beedrillite | U-turn, Poison Jab, Drill Run, Protect |
| 96 | **Crobat** | Infiltrator | Choice Band | Brave Bird, Cross Poison, U-turn, Crunch |

### Bruno [Normal] (`tr_1239`, `elite_four`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 96 | **Hitmontop** | Intimidate | Assault Vest | Fake Out, Close Combat, Sucker Punch, Rapid Spin |
| 96 | **Hitmonlee** | Unburden | Focus Sash | Close Combat, Knock Off, Stone Edge, Fake Out |
| 96 | **Annihilape** | Defiant | Leftovers | Rage Fist, Drain Punch, Ice Punch, Bulk Up |
| 96 | **Iron Hands** | Default | Assault Vest | Drain Punch, Wild Charge, Ice Punch, Fake Out |
| 97 | **Buzzwole** | Default | Rocky Helmet | Close Combat, Leech Life, Ice Punch, Roost |
| 97 | **Machamp** | No Guard | Choice Band | DynamicPunch, Knock Off, Bullet Punch, Stone Edge |

### Karen [Normal] (`tr_1242`, `elite_four`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 97 | **Grimmsnarl** | Prankster | Light Clay | Reflect, Light Screen, Spirit Break, Parting Shot |
| 97 | **Weavile** | Technician | Focus Sash | Triple Axel, Knock Off, Ice Shard, Swords Dance |
| 97 | **Honchkrow** | Moxie | Life Orb | Brave Bird, Sucker Punch, Superpower, Heat Wave |
| 98 | **Darkrai** | Default | Expert Belt | Dark Pulse, Ice Beam, Focus Blast, Nasty Plot |
| 98 | **Houndoom** | Flash Fire | Houndoominite | Fire Blast, Dark Pulse, Sludge Bomb, Nasty Plot |
| 98 | **Umbreon** | Synchronize | Leftovers | Foul Play, Toxic, Moonlight, Protect |

### Lance [Normal] (`tr_1243`, `champion`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 98 | **Gyarados** | Intimidate | Heavy-Duty Boots | Waterfall, Bounce, Earthquake, Dragon Dance |
| 98 | **Garchomp** | Rough Skin | Focus Sash | Scale Shot, Earthquake, Spikes, Swords Dance |
| 98 | **Baxcalibur** | Thermal Exchange | Expert Belt | Glaive Rush, Icicle Crash, Earthquake, Ice Shard |
| 98 | **Roaring Moon** | Default | Choice Band | Knock Off, Dragon Claw, Earthquake, U-turn |
| 99 | **Salamence** | Intimidate | Salamencite | Double-Edge, Earthquake, Dragon Dance, Roost |
| 99 | **Dragonite** | Multiscale | Heavy-Duty Boots | Scale Shot, Ice Spinner, ExtremeSpeed, Dragon Dance |

### Red [Normal] (`tr_834`, `postgame_boss`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 98 | **Snorlax** | Thick Fat | Leftovers | Body Slam, Earthquake, Crunch, Curse |
| 99 | **Venusaur** | Chlorophyll | Life Orb | Giga Drain, Sludge Bomb, Earth Power, Weather Ball |
| 99 | **Blastoise** | Mega Launcher | White Herb | Shell Smash, Water Pulse, Flash Cannon, Aura Sphere |
| 99 | **Mewtwo** | Psychic Surge | Expert Belt | Psystrike, Aura Sphere, Ice Beam, Recover |
| 99 | **Pikachu** | Lightningrod | Light Ball | Volt Tackle, Fake Out, ExtremeSpeed, Grass Knot |
| 100 | **Charizard** | Solar Power | Charizardite Y | Weather Ball, Dragon Pulse, SolarBeam, Roost |

### Hilda [Normal] (`tr_1254`, `postgame_boss`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 98 | **Diancie** | Clear Body | Leftovers | Stealth Rock, Power Gem, Moonblast, Protect |
| 98 | **Tornadus** | Prankster | Life Orb | Hurricane, Heat Wave, Focus Blast, Nasty Plot |
| 99 | **Iron Leaves** | Default | Expert Belt | Swords Dance, Leaf Blade, Close Combat, Megahorn |
| 99 | **Dragapult** | Default | Choice Scarf | Draco Meteor, Shadow Ball, Flamethrower, U-turn |
| 99 | **Reshiram** | Default | Choice Specs | Blue Flare, Draco Meteor, Earth Power, Focus Blast |
| 100 | **Emboar** | Intimidate | Emboarite | Flare Blitz, Headlong Rush, Superpower, Wild Charge |

### Hilbert [Normal] (`tr_1255`, `postgame_boss`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 98 | **Genesect** | Download | Choice Scarf | Bug Buzz, Flamethrower, Thunderbolt, U-turn |
| 98 | **Thundurus** | Prankster | Life Orb | Thunderbolt, Focus Blast, Grass Knot, Nasty Plot |
| 99 | **Samurott** | Sharpness | Mystic Water | Swords Dance, Waterfall, Sacred Sword, Aqua Jet |
| 99 | **Dragapult** | Default | Focus Sash | Will-O-Wisp, Hex, Draco Meteor, U-turn |
| 99 | **Reshiram** | Default | Leftovers | Calm Mind, Blue Flare, Dragon Pulse, Earth Power |
| 100 | **Excadrill** | Sand Rush | Excadrite | Swords Dance, Earthquake, Iron Head, Rock Slide |

