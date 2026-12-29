# Boundless Black 2 Vol. II — Pokémon, Retype & Evolution Changes

> Auto-generated from `data/unwritten/base/balance_species.json` (1080 species/forms, 208 audited base-species retypes, 15 surgical outlier trims, 49 evolution adjustments).

## Highlights
- **Zero Dud Slot 1/2 Abilities From Lv 5:** Every playable non-legendary Pokémon, all **27 starter lines**, **389 non-starter pre-evolutions**, **all 24 regional pre-evolutions**, and **102 regional/alternate/mid-battle forms** roll meaningful, build-defining abilities in Slots 1 & 2.
- **Cascade-White-2-Scale Viability Floor:** Fully-evolved non-legendaries (`n=452`) average **`512.4` BST** (`515` median; bottom 10th percentile lifted from `425 → 482`) while preserving pseudo-legendary and Legendary prestige.
- **100% 3-Pillar Audited Retypes:** Every retype combines authentic lore/biology, competitive/defensive value, and native level-up STAB moves in `a/0/1/8` (`0` fake-STAB retypes).

## 1. Audited Retypes (208 Base Species)

| # | Pokémon | Vanilla Type | Vol. II Type | BST | Vol. II Abilities | Design Rationale |
|---:|---|---|---|---:|---|---|
| 5 | **Charmeleon** | Fire (Black 2) | **Fire/Dragon** | 405 | Solar Power / Tough Claws *(HA: Blaze)* | Fire/Dragon bridge to Fire/Dragon Charizard |
| 6 | **Charizard** | Fire/Flying (Black 2) | **Fire/Dragon** | 545 | Solar Power / Flash Fire *(HA: Blaze)* | Fire/Dragon (5-hack consensus; drops 4x Rock weakness, STAB Dragon Pulse/Claw) |
| 8 | **Wartortle** | Water (Black 2) | **Water/Steel** | 405 | Mega Launcher / Filter *(HA: Rain Dish)* | Water/Steel bridge to Blastoise |
| 9 | **Blastoise** | Water (Black 2) | **Water/Steel** | 540 | Filter / Rain Dish *(HA: Torrent)* | Water/Steel: Mega Launcher cannon vs Filter fortress |
| 21 | **Spearow** | Normal/Flying (Black 2) | **Dark/Flying** | 322 | Sniper / Technician *(HA: Keen Eye)* | Dark/Flying aggressive hawk bridge to Fearow |
| 22 | **Fearow** | Normal/Flying (Black 2) | **Dark/Flying** | 485 | Sniper / Technician *(HA: Keen Eye)* | Dark/Flying aggressive hawk (4-hack consensus; breaks Normal/Flying clutter) |
| 23 | **Ekans** | Poison (Black 2) | **Poison/Dark** | 348 | Intimidate / Strong Jaw *(HA: Shed Skin)* | Poison/Dark venomous ambush serpent (4-hack consensus, matches Arbok) |
| 24 | **Arbok** | Poison (Black 2) | **Poison/Dark** | 530 | Intimidate / Strong Jaw *(HA: Shed Skin)* | Poison/Dark venomous ambush cobra (4-hack consensus; Strong Jaw Crunch/Sucker Punch STAB) |
| 35 | **Clefairy** | Normal (Black 2) | **Fairy** | 363 | Magic Guard / Unaware *(HA: Friend Guard)* |  |
| 36 | **Clefable** | Normal (Black 2) | **Fairy** | 500 | Magic Guard / Unaware *(HA: Friend Guard)* |  |
| 37 | **Vulpix** | Fire (Black 2) | **Fire/Fairy** | 359 | Flash Fire / Drought *(HA: Serene Grace)* |  |
| 38 | **Ninetales** | Fire (Black 2) | **Fire/Fairy** | 525 | Flash Fire / Drought *(HA: Serene Grace)* | Fire/Fairy mystical Drought fox (525) |
| 39 | **Jigglypuff** | Normal (Black 2) | **Normal/Fairy** | 330 | Competitive / Fluffy *(HA: Friend Guard)* |  |
| 40 | **Wigglytuff** | Normal (Black 2) | **Normal/Fairy** | 485 | Competitive / Fluffy *(HA: Friend Guard)* | BST 435 -> 485; bulky Competitive Fairy pivot |
| 46 | **Paras** | Bug/Grass (Black 2) | **Bug/Ghost** | 345 | Dry Skin / Triage *(HA: Damp)* | Bug/Ghost cordyceps host bridge to Parasect |
| 47 | **Parasect** | Bug/Grass (Black 2) | **Bug/Ghost** | 485 | Dry Skin / Triage *(HA: Damp)* | Bug/Ghost cordyceps zombie (CW2 signature; drops 4x Fire & 4x Flying, STAB Poltergeist) |
| 48 | **Venonat** | Bug/Poison (Black 2) | **Bug/Psychic** | 345 | Tinted Lens / Shield Dust *(HA: Wonder Skin)* | Bug/Psychic bridge to Venomoth |
| 49 | **Venomoth** | Bug/Poison (Black 2) | **Bug/Psychic** | 495 | Tinted Lens / Shield Dust *(HA: Wonder Skin)* | Bug/Psychic (3-hack consensus; native Gen 1 Psychic movepool + Quiver Dance) |
| 54 | **Psyduck** | Water (Black 2) | **Water/Psychic** | 360 | Swift Swim / Cloud Nine *(HA: Damp)* |  |
| 55 | **Golduck** | Water (Black 2) | **Water/Psychic** | 525 | Swift Swim / Cloud Nine *(HA: Damp)* | Water/Psychic crisp special sweeper (525) |
| 77 | **Ponyta** | Fire (Black 2) | **Fire/Fairy** | 410 | Flash Fire / Wind Rider *(HA: Reckless)* | Flaming unicorn pre-evo (Cascade/BB2R/RR consensus) |
| 78 | **Rapidash** | Fire (Black 2) | **Fire/Fairy** | 540 | Flash Fire / Wind Rider *(HA: Reckless)* | Flaming unicorn Fire/Fairy (Cascade/BB2R/RR consensus, distinct from Galarian Psychic/Fairy) |
| 83 | **Farfetch'd** | Normal/Flying (Black 2) | **Flying/Fighting** | 485 | Sharpness / Defiant *(HA: Inner Focus)* | BST 377 -> 485; Sharpness/Defiant slicing specialist |
| 84 | **Doduo** | Normal/Flying (Black 2) | **Ground/Flying** | 350 | Rock Head / Moxie *(HA: Tangled Feet)* | Ground/Flying roadrunner bridge to Dodrio |
| 85 | **Dodrio** | Normal/Flying (Black 2) | **Ground/Flying** | 505 | Rock Head / Moxie *(HA: Tangled Feet)* | Ground/Flying flightless roadrunner (CW2/SS; Electric immunity + STAB Drill Run) |
| 96 | **Drowzee** | Psychic (Black 2) | **Psychic/Dark** | 368 | Bad Dreams / No Guard *(HA: Magic Guard)* |  |
| 97 | **Hypno** | Psychic (Black 2) | **Psychic/Dark** | 530 | Bad Dreams / No Guard *(HA: Magic Guard)* |  |
| 98 | **Krabby** | Water (Black 2) | **Water/Steel** | 365 | Sheer Force / Shell Armor *(HA: Hyper Cutter)* |  |
| 99 | **Kingler** | Water (Black 2) | **Water/Steel** | 515 | Sheer Force / Shell Armor *(HA: Hyper Cutter)* |  |
| 100 | **Voltorb** | Electric (Black 2) | **Electric/Steel** | 370 | Aftermath / Galvanize *(HA: Soundproof)* | Electric/Steel metallic ball bridge to Electrode |
| 101 | **Electrode** | Electric (Black 2) | **Electric/Steel** | 515 | Aftermath / Galvanize *(HA: Soundproof)* | Electric/Steel metallic Poké Ball (3-hack consensus; 11 resistances + Flash Cannon) |
| 105 | **Marowak** | Ground (Black 2) | **Ground/Ghost** | 475 | Rock Head / Lightningrod *(HA: Battle Armor)* | Ground/Ghost Lavender Tower spirit (CW2/SS; contrasts Alolan Fire/Ghost) |
| 109 | **Koffing** | Poison (Black 2) | **Poison/Fire** | 380 | Levitate / Neutralizing Gas *(HA: Stench)* | Poison/Fire burning smog bridge to Weezing |
| 110 | **Weezing** | Poison (Black 2) | **Poison/Fire** | 510 | Levitate / Neutralizing Gas *(HA: Stench)* | Poison/Fire burning furnace smog (CW2/SS; Levitate erases 4x Ground + Will-O-Wisp/Flamethrower) |
| 117 | **Seadra** | Water (Black 2) | **Water/Dragon** | 440 | Swift Swim / Sniper *(HA: Mega Launcher)* | Water/Dragon bridge to Kingdra |
| 119 | **Seaking** | Water (Black 2) | **Water/Electric** | 510 | Lightningrod / Swift Swim *(HA: Water Veil)* | Water/Electric physical Lightning Rod/Swift Swim horned koi breaker (Supercell Slam/Wild Charge/Waterfall/Megahorn) |
| 122 | **Mr. Mime** | Psychic (Black 2) | **Psychic/Fairy** | 500 | Filter / Technician *(HA: Soundproof)* |  |
| 125 | **Electabuzz** | Electric (Black 2) | **Electric/Fighting** | 490 | Iron Fist / Motor Drive *(HA: Vital Spirit)* |  |
| 127 | **Pinsir** | Bug (Black 2) | **Bug/Ground** | 525 | Mold Breaker / Moxie *(HA: Sheer Force)* |  |
| 131 | **Lapras** | Water/Ice (Black 2) | **Water/Dragon** | 550 | Water Absorb / Refrigerate *(HA: Hydration)* | Water/Dragon plesiosaur (3-hack consensus; drops Rock/Fighting/Steel weaknesses) |
| 137 | **Porygon** | Normal (Black 2) | **Normal/Electric** | 419 | Adaptability / Download *(HA: Analytic)* | Normal/Electric digital program bridge to Porygon2/Z |
| 153 | **Bayleef** | Grass (Black 2) | **Grass/Fairy** | 405 | Grassy Surge / Triage *(HA: Natural Cure)* | Grass/Fairy bridge to Meganium |
| 154 | **Meganium** | Grass (Black 2) | **Grass/Fairy** | 540 | Grassy Surge / Triage *(HA: Overgrow)* | Grass/Fairy: Grassy Surge anchor vs +3 Priority Triage Draining Kiss/Giga Drain |
| 156 | **Quilava** | Fire (Black 2) | **Fire/Ground** | 405 | Flash Fire / Drought *(HA: Blaze)* | Fire/Ground bridge to Typhlosion |
| 157 | **Typhlosion** | Fire (Black 2) | **Fire/Ground** | 540 | Drought / Flash Fire *(HA: Blaze)* | Fire/Ground: Self-setting Drought Eruption vs Flash Fire pivot |
| 159 | **Croconaw** | Water (Black 2) | **Water/Dark** | 405 | Sheer Force / Strong Jaw *(HA: Torrent)* |  |
| 160 | **Feraligatr** | Water (Black 2) | **Water/Dark** | 540 | Sheer Force / Strong Jaw *(HA: Torrent)* | Water/Dark: Sheer Force breaker vs Strong Jaw Crunch/Fangs |
| 163 | **Hoothoot** | Normal/Flying (Black 2) | **Psychic/Flying** | 322 | Tinted Lens / Magic Guard *(HA: Insomnia)* | Psychic/Flying bridge to Noctowl |
| 164 | **Noctowl** | Normal/Flying (Black 2) | **Psychic/Flying** | 505 | Tinted Lens / Magic Guard *(HA: Insomnia)* | Psychic/Flying Tinted Lens owl (505) |
| 165 | **Ledyba** | Bug/Flying (Black 2) | **Bug/Fighting** | 325 | Huge Power / Iron Fist *(HA: Tinted Lens)* |  |
| 166 | **Ledian** | Bug/Flying (Black 2) | **Bug/Fighting** | 460 | Huge Power / Iron Fist *(HA: Tinted Lens)* | BST 390 -> 460; Bug/Fighting Huge Power specialist (trimmed from 500) |
| 167 | **Spinarak** | Bug/Poison (Black 2) | **Bug/Dark** | 310 | Sniper / Stakeout *(HA: No Guard)* | Nocturnal ambush spider pre-evo matching Ariados (Cascade/Sterling) |
| 168 | **Ariados** | Bug/Poison (Black 2) | **Bug/Dark** | 515 | Sniper / Stakeout *(HA: No Guard)* | Nocturnal Stakeout ambush spider (Cascade/Sterling) |
| 173 | **Cleffa** | Normal (Black 2) | **Fairy** | 308 | Magic Guard / Unaware *(HA: Friend Guard)* |  |
| 174 | **Igglybuff** | Normal (Black 2) | **Normal/Fairy** | 300 | Competitive / Fluffy *(HA: Magic Bounce)* |  |
| 175 | **Togepi** | Normal (Black 2) | **Fairy** | 305 | Serene Grace / Super Luck *(HA: Friend Guard)* |  |
| 176 | **Togetic** | Normal/Flying (Black 2) | **Fairy/Flying** | 405 | Serene Grace / Super Luck *(HA: Friend Guard)* |  |
| 181 | **Ampharos** | Electric (Black 2) | **Electric/Dragon** | 545 | Mold Breaker / Electric Surge *(HA: Static)* | Electric/Dragon bulky lighthouse dragon (530) |
| 182 | **Bellossom** | Grass (Black 2) | **Grass/Fairy** | 535 | Chlorophyll / Dancer *(HA: Healer)* | Grass/Fairy Sun Stone purified tropical Dancer (Moonblast/Quiver Dance, distinct from Vileplume) |
| 183 | **Marill** | Water (Black 2) | **Water/Fairy** | 310 | Huge Power / Sap Sipper *(HA: Thick Fat)* |  |
| 184 | **Azumarill** | Water (Black 2) | **Water/Fairy** | 420 | Huge Power / Sap Sipper *(HA: Thick Fat)* |  |
| 185 | **Sudowoodo** | Rock (Black 2) | **Rock/Grass** | 490 | Sturdy / Rock Head *(HA: Rattled)* | Rock/Grass petrified bonsai mimic with recoil-free Rock Head STAB Head Smash + Wood Hammer |
| 191 | **Sunkern** | Grass (Black 2) | **Grass/Fire** | 270 | Chlorophyll / Drought *(HA: Solar Power)* |  |
| 192 | **Sunflora** | Grass (Black 2) | **Grass/Fire** | 495 | Chlorophyll / Drought *(HA: Solar Power)* | BST 425 -> 495; Grass/Fire Drought/Chlorophyll sun turret (trimmed from 535) |
| 197 | **Umbreon** | Dark (Black 2) | **Dark/Poison** | 535 | Filter / Synchronize *(HA: Inner Focus)* | Dark/Poison canonical Pokédex toxic-sweat tank (535 BST) |
| 200 | **Misdreavus** | Ghost (Black 2) | **Ghost/Fairy** | 435 | Levitate / Misty Surge *(HA: Levitate)* |  |
| 206 | **Dunsparce** | Normal (Black 2) | **Normal/Ground** | 415 | Serene Grace / Simple *(HA: Rattled)* | Normal/Ground like Dudunsparce, so Dig and Earthquake get STAB before it evolves |
| 209 | **Snubbull** | Normal (Black 2) | **Fairy/Fighting** | 340 | Intimidate / Strong Jaw *(HA: Quick Feet)* |  |
| 210 | **Granbull** | Normal (Black 2) | **Fairy/Fighting** | 515 | Intimidate / Strong Jaw *(HA: Quick Feet)* | Fairy/Fighting bulldog bruiser (500) |
| 216 | **Teddiursa** | Normal (Black 2) | **Ground/Normal** | 370 | Pickup / Quick Feet *(HA: Honey Gather)* | Ground/Normal bridge to Ursaring and Ursaluna |
| 217 | **Ursaring** | Normal (Black 2) | **Ground/Normal** | 500 | Guts / Quick Feet *(HA: Unnerve)* | Ground/Normal (4-hack consensus; seamless bridge into Ground/Normal Ursaluna) |
| 218 | **Slugma** | Fire (Black 2) | **Fire/Rock** | 310 | Simple / Solid Rock *(HA: Magma Armor)* | Fire/Rock bridge to Magcargo |
| 224 | **Octillery** | Water (Black 2) | **Water/Fire** | 540 | Sniper / Berserk *(HA: Mega Launcher)* | Removes Moody RNG; adds Berserk artillery identity |
| 233 | **Porygon2** | Normal (Black 2) | **Normal/Electric** | 515 | Adaptability / Download *(HA: Analytic)* | Normal/Electric digital program (CW2; STAB Discharge/Volt Switch/Thunderbolt) |
| 234 | **Stantler** | Normal (Black 2) | **Normal/Psychic** | 465 | Intimidate / Sap Sipper *(HA: Frisk)* | Canonical Normal/Psychic with Ghost immunity (reverted Ice/Psychic) |
| 239 | **Elekid** | Electric (Black 2) | **Electric/Fighting** | 384 | Iron Fist / Motor Drive *(HA: Vital Spirit)* |  |
| 253 | **Grovyle** | Grass (Black 2) | **Grass/Dragon** | 405 | Unburden / Sharpness *(HA: Overgrow)* | Grass/Dragon bridge to Sceptile |
| 254 | **Sceptile** | Grass (Black 2) | **Grass/Dragon** | 540 | Sharpness / Unburden *(HA: Overgrow)* | Grass/Dragon: Sharpness Leaf Blade/Sacred Sword vs Unburden speedster |
| 262 | **Mightyena** | Dark (Black 2) | **Dark/Ground** | 505 | Intimidate / Strong Jaw *(HA: Moxie)* | Dark/Ground savanna hyena breaker (breaks 1:1 Mabosstiff mono-Dark eclipse; Strong Jaw/Moxie + Stomping Tantrum/Headlong Rush) |
| 280 | **Ralts** | Psychic (Black 2) | **Psychic/Fairy** | 288 | Trace / Pixilate *(HA: Psychic Surge)* |  |
| 281 | **Kirlia** | Psychic (Black 2) | **Psychic/Fairy** | 338 | Trace / Pixilate *(HA: Psychic Surge)* |  |
| 282 | **Gardevoir** | Psychic (Black 2) | **Psychic/Fairy** | 535 | Trace / Synchronize *(HA: Psychic Surge)* |  |
| 284 | **Masquerain** | Bug/Flying (Black 2) | **Bug/Water** | 500 | Intimidate / Swift Swim *(HA: Unnerve)* | Bug/Water Intimidate Quiver Dancer (500) |
| 297 | **Hariyama** | Fighting (Black 2) | **Fighting/Ground** | 500 | Thick Fat / Guts *(HA: Sheer Force)* | Fighting/Ground sumo earthquake stomper with Thick Fat Fire/Ice resistance (distinct from Conkeldurr/Machamp) |
| 298 | **Azurill** | Normal (Black 2) | **Normal/Fairy** | 280 | Huge Power / Sap Sipper *(HA: Thick Fat)* |  |
| 300 | **Skitty** | Normal (Black 2) | **Normal/Fairy** | 320 | Pixilate / Fur Coat *(HA: Wonder Skin)* |  |
| 301 | **Delcatty** | Normal (Black 2) | **Normal/Fairy** | 475 | Pixilate / Fur Coat *(HA: Wonder Skin)* | BST 400 -> 475; agile Normal/Fairy Pixilate/Fur Coat cat (dropped forced Normalize HA) |
| 303 | **Mawile** | Steel (Black 2) | **Steel/Fairy** | 455 | Intimidate / Sheer Force *(HA: Hyper Cutter)* | BST 380 -> 455; strong pre-Mega Steel/Fairy |
| 304 | **Aron** | Steel/Rock (Black 2) | **Steel** | 370 | Rock Head / Heavy Metal *(HA: Filter)* | Pure Steel (drops 4x Ground & Fighting; matches Mega Aggron) |
| 305 | **Lairon** | Steel/Rock (Black 2) | **Steel** | 430 | Rock Head / Heavy Metal *(HA: Filter)* | Pure Steel (drops 4x Ground & Fighting; matches Mega Aggron) |
| 306 | **Aggron** | Steel/Rock (Black 2) | **Steel** | 545 | Rock Head / Heavy Metal *(HA: Filter)* | Pure Steel (RR/LumPlat consensus; drops double 4x weaknesses, mirrors Mega Aggron) |
| 311 | **Plusle** | Electric (Black 2) | **Electric/Fire** | 470 | Transistor / Lightningrod *(HA: Plus)* | Electric/Fire positive-charge twin (CW2 duo contrast with Electric/Ice Minun) |
| 312 | **Minun** | Electric (Black 2) | **Electric/Ice** | 470 | Volt Absorb / Prankster *(HA: Galvanize)* | Electric/Ice negative-charge twin (CW2 BoltBeam contrast with Electric/Fire Plusle) |
| 313 | **Volbeat** | Bug (Black 2) | **Bug/Electric** | 490 | Prankster / Transistor *(HA: Swarm)* | BST 430 -> 490; Bug/Electric Tail Glow / Prankster support |
| 314 | **Illumise** | Bug (Black 2) | **Bug/Fairy** | 495 | Prankster / Tinted Lens *(HA: Oblivious)* | BST 430 -> 495; Bug/Fairy Prankster Encore/Tinted Lens |
| 325 | **Spoink** | Psychic (Black 2) | **Psychic/Rock** | 370 | Thick Fat / Berserk *(HA: Own Tempo)* | Psychic/Rock black-pearl psychic line |
| 326 | **Grumpig** | Psychic (Black 2) | **Psychic/Rock** | 510 | Thick Fat / Berserk *(HA: Own Tempo)* | Psychic/Rock black-pearl Power Gem/Meteor Beam special tank with Berserk (breaks Psychic/Dark & Magic Bounce bloat) |
| 331 | **Cacnea** | Grass (Black 2) | **Grass/Dark** | 375 | Wind Rider / Water Absorb *(HA: Sand Rush)* | Grass/Dark bridge to Cacturne |
| 333 | **Swablu** | Normal/Flying (Black 2) | **Fairy/Flying** | 350 | Natural Cure / Fluffy *(HA: Cloud Nine)* | Fairy/Flying pre-evo bridge to Fairy/Dragon Altaria (4-hack consensus) |
| 334 | **Altaria** | Dragon/Flying (Black 2) | **Fairy/Dragon** | 550 | Natural Cure / Fluffy *(HA: Cloud Nine)* | Fluffy defensive cloud dragon (525) |
| 335 | **Zangoose** | Normal (Black 2) | **Normal/Fighting** | 525 | Toxic Boost / Tough Claws *(HA: Immunity)* | Normal/Fighting Toxic Boost/Tough Claws slayer (480 — fits Split 6 cleanly) |
| 336 | **Seviper** | Poison (Black 2) | **Poison/Dark** | 540 | Rivalry / Merciless *(HA: Shed Skin)* | Poison/Dark Strong Jaw viper (505) |
| 337 | **Lunatone** | Rock/Psychic (Black 2) | **Rock/Fairy** | 500 | Levitate / Analytic *(HA: Magic Guard)* | Rock/Fairy moon meteorite (CW2 duo with Solrock; Levitate / Analytic, HA Magic Guard) |
| 338 | **Solrock** | Rock/Psychic (Black 2) | **Rock/Fire** | 500 | Levitate / Drought *(HA: Rock Head)* | Rock/Fire sun meteorite (3-hack consensus; Levitate removes 4x Ground!) |
| 349 | **Feebas** | Water (Black 2) | **Water/Fairy** | 290 | Marvel Scale / Competitive *(HA: Cute Charm)* |  |
| 350 | **Milotic** | Water (Black 2) | **Water/Fairy** | 540 | Marvel Scale / Competitive *(HA: Cute Charm)* | Water/Fairy iconic serpentine beauty (540) |
| 353 | **Shuppet** | Ghost (Black 2) | **Ghost/Normal** | 355 | Prankster / Tough Claws *(HA: Insomnia)* | Matches Vol. II Ghost/Normal Banette (6-hack consensus) |
| 354 | **Banette** | Ghost (Black 2) | **Ghost/Normal** | 535 | Cursed Body / Tough Claws *(HA: Insomnia)* | Cursed Body/Tough Claws physical Ghost (Mega keeps exclusive Prankster) |
| 357 | **Tropius** | Grass/Flying (Black 2) | **Grass/Dragon** | 515 | Chlorophyll / Wind Rider *(HA: Harvest)* | BST 460 -> 515; Grass/Dragon Chlorophyll/Harvest bulky fruit dragon |
| 358 | **Chimecho** | Psychic (Black 2) | **Psychic/Steel** | 530 | Levitate / Magic Bounce *(HA: Soundproof)* | BST 455 -> 530; Psychic/Steel Levitate defensive chime |
| 359 | **Absol** | Dark (Black 2) | **Dark/Fairy** | 500 | Sharpness / Super Luck *(HA: Justified)* | Dark/Fairy Sharpness disaster blade (500) |
| 362 | **Glalie** | Ice (Black 2) | **Ice/Rock** | 525 | Slush Rush / Levitate *(HA: Ice Body)* | Armored rock-core ice boulder (10/10 hack consensus) |
| 367 | **Huntail** | Water (Black 2) | **Water/Dark** | 515 | Strong Jaw / Swift Swim *(HA: Moxie)* |  |
| 368 | **Gorebyss** | Water (Black 2) | **Water/Ice** | 515 | Swift Swim / Dazzling *(HA: Hydration)* | Water/Ice abyssal deep-sea cold-water sweeper (515 BST) |
| 370 | **Luvdisc** | Water (Black 2) | **Water/Fairy** | 445 | Swift Swim / Soul-Heart *(HA: Hydration)* | BST 330 -> 445; Water/Fairy heart fish fast pivot (replaces jarring Water/Ice) |
| 385 | **Jirachi** | Steel/Psychic (Black 2) | **Steel/Fairy** | 600 | Serene Grace | Steel/Fairy wishing star pixie (CW2; drops Dark/Ghost weaknesses) |
| 398 | **Staraptor** | Normal/Flying (Black 2) | **Fighting/Flying** | 510 | Intimidate / Reckless *(HA: Defiant)* | Fighting/Flying (CW2/SS consensus; Reckless/Intimidate STAB Close Combat) |
| 403 | **Shinx** | Electric (Black 2) | **Electric/Dark** | 323 | Intimidate / Strong Jaw *(HA: Guts)* |  |
| 404 | **Luxio** | Electric (Black 2) | **Electric/Dark** | 387 | Intimidate / Strong Jaw *(HA: Guts)* |  |
| 405 | **Luxray** | Electric (Black 2) | **Electric/Dark** | 535 | Intimidate / Strong Jaw *(HA: Guts)* | Electric/Dark fast Strong Jaw/Intimidate lynx (535) |
| 408 | **Cranidos** | Rock (Black 2) | **Rock/Dragon** | 374 | Mold Breaker / Rock Head *(HA: Sheer Force)* | Rock/Dragon pachycephalosaurus bridge to Rampardos |
| 409 | **Rampardos** | Rock (Black 2) | **Rock/Dragon** | 515 | Mold Breaker / Rock Head *(HA: Sheer Force)* | Rock/Dragon dinosaur (3-hack consensus; resistances + Outrage/Dragon Claw STAB) |
| 415 | **Combee** | Bug/Flying (Black 2) | **Bug/Poison** | 304 | Queenly Majesty / Stamina *(HA: Pressure)* | Bug/Poison venomous hive pre-evo parity with Vespiquen |
| 416 | **Vespiquen** | Bug/Flying (Black 2) | **Bug/Poison** | 534 | Queenly Majesty / Stamina *(HA: Pressure)* | Bug/Poison Queenly Majesty venomous hive queen (534 BST) |
| 420 | **Cherubi** | Grass (Black 2) | **Grass/Fire** | 335 | Flower Gift *(HA: Chlorophyll)* | Grass/Fire sun-blossom bridge to Cherrim |
| 421 | **Cherrim** | Grass (Black 2) | **Grass/Fire** | 505 | Flower Gift *(HA: Chlorophyll)* | Grass/Fire Sunshine blossom (CW2; Sun Weather Ball/Flamethrower + Solar Beam) |
| 428 | **Lopunny** | Normal (Black 2) | **Normal/Fighting** | 510 | Reckless / Technician *(HA: Limber)* | Normal/Fighting (9-hack consensus; Scrappy STAB Close Combat/High Jump Kick) |
| 429 | **Mismagius** | Ghost (Black 2) | **Ghost/Fairy** | 525 | Levitate / Misty Surge *(HA: Infiltrator)* | Ghost/Fairy Misty Surge enchanter (525) |
| 433 | **Chingling** | Psychic (Black 2) | **Psychic/Steel** | 345 | Levitate / Magic Bounce *(HA: Soundproof)* |  |
| 439 | **Mime Jr.** | Psychic (Black 2) | **Psychic/Fairy** | 350 | Filter / Technician *(HA: Soundproof)* |  |
| 455 | **Carnivine** | Grass (Black 2) | **Grass/Dark** | 500 | Levitate / Strong Jaw *(HA: Harvest)* | Grass/Dark Levitate + Strong Jaw ambush flytrap predator (Crunch/Knock Off/Jaw Lock/Power Whip) |
| 457 | **Lumineon** | Water (Black 2) | **Water/Fairy** | 515 | Swift Swim / Storm Drain *(HA: Dazzling)* | Water/Fairy neon butterfly fish pivot with Storm Drain/Dazzling + Moonblast/Quiver Dance/Tailwind |
| 466 | **Electivire** | Electric (Black 2) | **Electric/Fighting** | 545 | Iron Fist / Motor Drive *(HA: Vital Spirit)* | Electric/Fighting 1.3x Iron Fist powerhouse (545) |
| 468 | **Togekiss** | Normal/Flying (Black 2) | **Fairy/Flying** | 545 | Serene Grace / Super Luck *(HA: Friend Guard)* |  |
| 469 | **Yanmega** | Bug/Flying (Black 2) | **Bug/Dragon** | 525 | Speed Boost / Tinted Lens *(HA: Compoundeyes)* | Bug/Dragon dragonfly (drops 4x Rock; Tinted Lens/Speed Boost Dragon Pulse) |
| 474 | **Porygon-Z** | Normal (Black 2) | **Normal/Electric** | 535 | Adaptability / Download *(HA: Analytic)* | Normal/Electric corrupted cyber-sweeper (CW2; Adaptability/Download STAB Thunderbolt) |
| 476 | **Probopass** | Rock/Steel (Black 2) | **Rock/Electric** | 545 | Sturdy / Levitate *(HA: Magnet Pull)* | Rock/Electric compass magnet (BB2R; drops 4x Fighting + Magnet Pull Volt Switch) |
| 477 | **Dusknoir** | Ghost (Black 2) | **Ghost/Fighting** | 545 | Iron Fist / Purifying Salt *(HA: Pressure)* | Ghost/Fighting 1.3x Iron Fist reaper (545) |
| 480 | **Uxie** | Psychic (Black 2) | **Psychic/Fairy** | 580 | Levitate / Magic Bounce *(HA: Synchronize)* | Psychic/Fairy Lake Guardian pixie (4-hack consensus) |
| 481 | **Mesprit** | Psychic (Black 2) | **Psychic/Fairy** | 580 | Levitate / Psychic Surge *(HA: Synchronize)* | Psychic/Fairy Lake Guardian pixie (4-hack consensus) |
| 482 | **Azelf** | Psychic (Black 2) | **Psychic/Fairy** | 580 | Levitate / Mold Breaker *(HA: Adaptability)* | Psychic/Fairy Lake Guardian pixie (4-hack consensus) |
| 488 | **Cresselia** | Psychic (Black 2) | **Psychic/Fairy** | 580 | Levitate / Natural Cure *(HA: Magic Bounce)* | Psychic/Fairy Lunar Guardian (canonical moon-fairy counterpart to Darkrai) |
| 496 | **Servine** | Grass (Black 2) | **Grass/Dragon** | 413 | Adaptability / Contrary *(HA: Overgrow)* | Grass/Dragon bridge to Serperior |
| 497 | **Serperior** | Grass (Black 2) | **Grass/Dragon** | 540 | Adaptability / Contrary *(HA: Overgrow)* | Grass/Dragon: 2x STAB Adaptability vs Contrary Leaf Storm/Draco Meteor |
| 499 | **Pignite** | Fire/Fighting (Black 2) | **Fire/Ground** | 418 | Intimidate / Rock Head *(HA: Reckless)* | Fire/Ground bridge to Fire/Ground Emboar |
| 500 | **Emboar** | Fire/Fighting (Black 2) | **Fire/Ground** | 540 | Intimidate / Rock Head *(HA: Blaze)* | Fire/Ground (breaks 3rd Fire/Fighting starter clone; STAB Earthquake/Headlong Rush) |
| 502 | **Dewott** | Water (Black 2) | **Water/Fighting** | 413 | Sharpness / Regenerator *(HA: Torrent)* | Water/Fighting bridge to Samurott |
| 503 | **Samurott** | Water (Black 2) | **Water/Fighting** | 540 | Sharpness / Regenerator *(HA: Torrent)* | Water/Fighting: Sharpness samurai vs Regenerator pivot |
| 505 | **Watchog** | Normal (Black 2) | **Normal/Electric** | 465 | Analytic / Stakeout *(HA: Frisk)* | Normal/Electric bioluminescent lookout sentinel with Stakeout/Analytic + Zing Zap/Supercell Slam (465 BST) |
| 517 | **Munna** | Psychic (Black 2) | **Psychic/Fairy** | 352 | Psychic Surge / Magic Bounce *(HA: Synchronize)* | Psychic/Fairy dream-mist bridge to Musharna |
| 518 | **Musharna** | Psychic (Black 2) | **Psychic/Fairy** | 500 | Misty Surge / Magic Bounce *(HA: Synchronize)* | Psychic/Fairy dream tapir (CW2/BB2R consensus; bulky Trick Room Fairy) |
| 522 | **Blitzle** | Electric (Black 2) | **Electric/Fire** | 355 | Motor Drive / Reckless *(HA: Sap Sipper)* |  |
| 523 | **Zebstrika** | Electric (Black 2) | **Electric/Fire** | 510 | Motor Drive / Reckless *(HA: Sap Sipper)* | Electric/Fire Reckless Wild Charge/Flare Blitz Ace (510) |
| 531 | **Audino** | Normal (Black 2) | **Normal/Fairy** | 520 | Regenerator / Magic Bounce *(HA: Healer)* | BST 445 -> 520; bulky Regenerator Wish cleric |
| 538 | **Throh** | Fighting (Black 2) | **Fighting/Ground** | 500 | Guts / Mold Breaker *(HA: Stamina)* | Fighting/Ground earth-throwing judoka (Headlong Rush/Earthquake/Drain Punch + Stamina/Guts) |
| 539 | **Sawk** | Fighting (Black 2) | **Fighting/Rock** | 495 | Sturdy / Mold Breaker *(HA: Iron Fist)* | Fighting/Rock boulder-splitting karate master (Stone Edge/Rock Slide/Close Combat + Sturdy/Mold Breaker) |
| 546 | **Cottonee** | Grass (Black 2) | **Grass/Fairy** | 340 | Prankster / Infiltrator *(HA: Chlorophyll)* |  |
| 547 | **Whimsicott** | Grass (Black 2) | **Grass/Fairy** | 510 | Prankster / Infiltrator *(HA: Chlorophyll)* |  |
| 548 | **Petilil** | Grass (Black 2) | **Grass/Fairy** | 340 | Chlorophyll / Triage *(HA: Own Tempo)* |  |
| 549 | **Lilligant** | Grass (Black 2) | **Grass/Fairy** | 505 | Chlorophyll / Triage *(HA: Own Tempo)* |  |
| 556 | **Maractus** | Grass (Black 2) | **Grass/Ground** | 488 | Storm Drain / Chlorophyll *(HA: Grassy Surge)* | Desert cactus + Storm Drain Water immunity (Cascade W2 gem) |
| 563 | **Cofagrigus** | Ghost (Black 2) | **Ghost/Steel** | 510 | Mummy / Purifying Salt *(HA: Cursed Body)* | Ghost/Steel golden sarcophagus (5-hack consensus; 9 resistances + 3 immunities) |
| 574 | **Gothita** | Psychic (Black 2) | **Psychic/Ghost** | 350 | Competitive / Shadow Tag *(HA: Frisk)* | Psychic/Ghost gothic doom-seer line |
| 575 | **Gothorita** | Psychic (Black 2) | **Psychic/Ghost** | 414 | Competitive / Shadow Tag *(HA: Frisk)* | Psychic/Ghost gothic doom-seer line |
| 576 | **Gothitelle** | Psychic (Black 2) | **Psychic/Ghost** | 515 | Competitive / Shadow Tag *(HA: Frisk)* | Psychic/Ghost gothic funeral doom-seer (unique non-legendary typing, breaks Psychic/Dark trio) |
| 599 | **Klink** | Steel (Black 2) | **Steel/Electric** | 340 | Clear Body / Technician *(HA: Plus)* |  |
| 600 | **Klang** | Steel (Black 2) | **Steel/Electric** | 440 | Clear Body / Technician *(HA: Plus)* |  |
| 601 | **Klinklang** | Steel (Black 2) | **Steel/Electric** | 550 | Clear Body / Technician *(HA: Plus)* | Steelworker Shift Gear machine (540) |
| 602 | **Tynamo** | Electric (Black 2) | **Electric/Water** | 335 | Levitate / Strong Jaw *(HA: Volt Absorb)* | Electric/Water lamprey bridge to Eelektross |
| 603 | **Eelektrik** | Electric (Black 2) | **Electric/Water** | 405 | Levitate / Strong Jaw *(HA: Volt Absorb)* | Electric/Water lamprey bridge to Eelektross |
| 604 | **Eelektross** | Electric (Black 2) | **Electric/Water** | 520 | Levitate / Strong Jaw *(HA: Volt Absorb)* | Electric/Water electric eel (VW+; Levitate leaves only Grass weakness + STAB Scald/Flip Turn) |
| 611 | **Fraxure** | Dragon (Black 2) | **Dragon/Steel** | 410 | Mold Breaker / Rivalry *(HA: Moxie)* | Dragon/Steel axe-jaw bridge to Haxorus |
| 612 | **Haxorus** | Dragon (Black 2) | **Dragon/Steel** | 540 | Mold Breaker / Rivalry *(HA: Moxie)* | Dragon/Steel axe-blade dragon (VW+; Fairy neutrality + STAB Iron Head/Smart Strike) |
| 613 | **Cubchoo** | Ice (Black 2) | **Ice/Fighting** | 345 | Slush Rush / Tough Claws *(HA: Swift Swim)* |  |
| 614 | **Beartic** | Ice (Black 2) | **Ice/Fighting** | 525 | Slush Rush / Tough Claws *(HA: Swift Swim)* | Ice/Fighting arctic bruiser (525) |
| 616 | **Shelmet** | Bug (Black 2) | **Bug/Poison** | 345 | Unburden / Sheer Force *(HA: Infiltrator)* | Bug/Poison acid-secreting snail pre-evo parity with Accelgor |
| 617 | **Accelgor** | Bug (Black 2) | **Bug/Poison** | 520 | Unburden / Sheer Force *(HA: Infiltrator)* | Bug/Poison acid-spitting ninja speedster (520 BST) |
| 626 | **Bouffalant** | Normal (Black 2) | **Normal/Ground** | 540 | Reckless / Sap Sipper *(HA: Rock Head)* | Stamping prairie bison with Head Charge & High Horsepower (Cascade/VW+) |
| 631 | **Heatmor** | Fire (Black 2) | **Fire/Steel** | 540 | Flash Fire / Tough Claws *(HA: White Smoke)* | Metallic-vented Durant predator + Flash Fire/Well-Baked Body (Cascade W2 gem) |
| 716 | **Flabébé** | Fairy (X / Y / ORAS) | **Fairy/Grass** | 343 | Flower Veil / Grassy Surge *(HA: Natural Cure)* |  |
| 717 | **Floette** | Fairy (X / Y / ORAS) | **Fairy/Grass** | 395 | Flower Veil / Grassy Surge *(HA: Natural Cure)* |  |
| 718 | **Florges** | Fairy (X / Y / ORAS) | **Fairy/Grass** | 552 | Flower Veil / Grassy Surge *(HA: Natural Cure)* | Fairy/Grass Grassy Surge floral wall (552) |
| 744 | **Drednaw** | Water/Rock (Sword / Shield / PLA) | **Water/Fighting** | 510 | Strong Jaw / Swift Swim *(HA: Solid Rock)* | Water/Fighting snapping-turtle brawler (RR; drops 4x Grass + STAB Close Combat) |
| 751 | **Skiddo** | Grass (X / Y / ORAS) | **Grass/Ground** | 374 | Sap Sipper / Grassy Surge *(HA: Grass Pelt)* |  |
| 752 | **Gogoat** | Grass (X / Y / ORAS) | **Grass/Ground** | 540 | Sap Sipper / Grassy Surge *(HA: Grass Pelt)* | Focused physical Grassy Surge bruiser (540) |
| 760 | **Lechonk** | Normal (Scarlet / Violet) | **Normal/Ground** | 314 | Thick Fat / Lingering Aroma *(HA: Guts)* |  |
| 761 | **Oinkologne** | Normal (Scarlet / Violet) | **Normal/Ground** | 495 | Thick Fat / Lingering Aroma *(HA: Guts)* |  |
| 762 | **Tarountula** | Bug (Scarlet / Violet) | **Bug/Poison** | 300 | Stakeout / Prankster *(HA: Insomnia)* | Bug/Poison venomous trap-spider pre-evo parity with Spidops |
| 763 | **Spidops** | Bug (Scarlet / Violet) | **Bug/Poison** | 505 | Stakeout / Prankster *(HA: Insomnia)* | Bug/Poison Stakeout/Prankster venomous webber (505 BST) |
| 774 | **Boltund** | Electric (Sword / Shield / PLA) | **Electric/Fairy** | 521 | Strong Jaw / Competitive *(HA: Guard Dog)* | Electric/Fairy Split 3 physical chaser (Play Rough + Strong Jaw Fangs + Guard Dog, fixes dup Strong Jaw) |
| 775 | **Spritzee** | Fairy (X / Y / ORAS) | **Fairy/Psychic** | 381 | Magic Bounce / Regenerator *(HA: Aroma Veil)* |  |
| 776 | **Aromatisse** | Fairy (X / Y / ORAS) | **Fairy/Psychic** | 500 | Magic Bounce / Misty Surge *(HA: Aroma Veil)* |  |
| 778 | **Gumshoos** | Normal (Sun / Moon / USUM) | **Normal/Dark** | 475 | Stakeout / Strong Jaw *(HA: Adaptability)* | Normal/Dark Ghost-immune Stakeout/Strong Jaw/Adaptability switch-punisher (Crunch/Sucker Punch/Pursuit) |
| 779 | **Pyukumuku** | Water (Sun / Moon / USUM) | **Water/Poison** | 470 | Innards Out / Prankster *(HA: Unaware)* | Water/Poison venomous sea cucumber wall (470 BST) |
| 786 | **Coalossal** | Rock/Fire (Sword / Shield / PLA) | **Steel/Fire** | 535 | Steam Engine / Flash Fire *(HA: Well-Baked Body)* | Steel/Fire coal locomotive furnace (RR; drops 4x Water + 9 Steel resistances) |
| 790 | **Toucannon** | Normal/Flying (Sun / Moon / USUM) | **Fire/Flying** | 485 | Skill Link / Sheer Force *(HA: Keen Eye)* | Fire/Flying heated-beak Skill Link/Sheer Force breaker (Beak Blast/Overheat/Brave Bird/Rock Blast/Bullet Seed) |
| 825 | **Clobbopus** | Fighting (Sword / Shield / PLA) | **Fighting/Water** | 350 | Technician / Iron Fist *(HA: Limber)* |  |
| 826 | **Grapploct** | Fighting (Sword / Shield / PLA) | **Fighting/Water** | 510 | Technician / Iron Fist *(HA: Limber)* | Fighting/Water grappler octopus (510) |
| 838 | **Fomantis** | Grass (Sun / Moon / USUM) | **Grass/Bug** | 310 | Contrary / Sharpness *(HA: Leaf Guard)* | Grass/Bug reverse-mimic orchid mantis line |
| 839 | **Lurantis** | Grass (Sun / Moon / USUM) | **Grass/Bug** | 535 | Contrary / Sharpness *(HA: Leaf Guard)* | Grass/Bug Contrary/Sharpness orchid mantis with STAB First Impression/Lunge/X-Scissor + Leaf Blade/Superpower |
| 864 | **Falinks** | Fighting (Sword / Shield / PLA) | **Fighting/Steel** | 510 | Defiant / Sharpness *(HA: Battle Armor)* | Fighting/Steel phalanx legion (510) |
| 866 | **Pincurchin** | Electric (Sword / Shield / PLA) | **Electric/Poison** | 490 | Electric Surge / Lightningrod *(HA: Toxic Debris)* | Electric/Poison Electric Surge urchin (490) |
| 876 | **Goodra** | Dragon (X / Y / ORAS) | **Dragon/Water** | 600 | Sap Sipper / Regenerator *(HA: Gooey)* | Dragon/Water distinct from Hisuian Goodra (600) |
| 900 | **Tsareena** | Grass (Sun / Moon / USUM) | **Grass/Fighting** | 525 | Queenly Majesty / Reckless *(HA: Sweet Veil)* | Grass/Fighting Queenly Majesty kicker (525) |
| 990 | **Inteleon** | Water (Sword / Shield / PLA) | **Water/Ghost** | 540 | Sniper / Infiltrator *(HA: Torrent)* | Water/Ghost stealth camouflage chameleon sniper (breaks Water/Dark pileup, Fake Out immune) |
| 1023 | **Cursola** | Ghost (Sword / Shield / PLA) | **Ghost/Rock** | 525 | Magic Guard / Perish Body *(HA: Weak Armor)* | Ghost/Rock Regenerator coral specter (525) |
| 1031 | **Dudunsparce** | Normal (Scarlet / Violet) | **Normal/Ground** | 540 | Serene Grace / Simple *(HA: Rattled)* |  |
| 1068 | **Stonjourner** | Rock (Sword / Shield / PLA) | **Rock/Ghost** | 515 | Power Spot / Solid Rock *(HA: Sand Stream)* | Rock/Ghost ancient megalithic spirit monolith (Poltergeist/Shadow Sneak/Stone Edge/Body Press, Fighting/Normal immune) |

## 2. Surgical Gen 8–9 Outlier Trims (15 Species/Forms)

| Pokémon | Old BST | New BST | ΔBST | New Stats (HP/Atk/Def/SpA/SpD/Spe) | Rationale |
|---|---:|---:|---:|---|---|
| **Palafin (Form 1)** | 650 | **580** | -70 | `100/135/92/81/82/90` | Hero Form outlier trim (650->580 BST; elite breaker without out-BSTing Mewtwo) |
| **Calyrex (Form 2)** | 680 | **655** | -25 | `100/85/80/150/100/140` | Shadow Rider outlier trim (680->655 BST; pairs with Astral Barrage 110 BP) |
| **Flutter Mane** | 570 | **545** | -25 | `55/55/55/125/125/130` | Gen 9 outlier trim (570->545 BST) |
| **IronBundle** | 570 | **545** | -25 | `56/75/109/115/60/130` | Gen 9 outlier trim (570->545 BST) |
| **Archeops** | 567 | **545** | -22 | `75/130/65/100/65/110` | Replaces crippling Defeatist with Rock Head/Tough Claws (545) |
| **Regigigas** | 670 | **650** | -20 | `110/140/110/80/110/100` | Static Twist Mountain Lv 80 Legendary: Clear Body/Mold Breaker replaces crippling Slow Start with measured 650 BST |
| **Cresselia** | 600 | **580** | -20 | `120/70/110/75/120/85` | Psychic/Fairy Lunar Guardian (canonical moon-fairy counterpart to Darkrai) |
| **Chi-Yu** | 570 | **550** | -20 | `55/75/75/125/120/100` | Beads of Ruin outlier trim (570->550 BST; -25% SpD aura stays huge) |
| **Chien-Pao** | 570 | **550** | -20 | `80/112/78/82/65/133` | Sword of Ruin outlier trim (570->550 BST; -25% Def aura stays huge) |
| **Gholdengo** | 550 | **535** | -15 | `87/60/90/123/91/84` | Gen 9 outlier trim (550->535 BST; pairs with Make It Rain 95% acc) |
| **Kingambit** | 550 | **535** | -15 | `100/125/115/60/85/50` | Gen 9 outlier trim (550->535 BST; Supreme Overlord keeps elite closing power) |
| **Urshifu** | 550 | **535** | -15 | `100/120/95/63/60/97` | Gen 8 Single Strike outlier trim (550->535 BST; Unseen Fist + Wicked Blow) |
| **Urshifu (Form 1)** | 550 | **535** | -15 | `100/120/95/63/60/97` | Gen 8 Rapid Strike outlier trim (550->535 BST; Unseen Fist + Surging Strikes) |
| **Ursaluna (Form 1)** | 555 | **540** | -15 | `113/70/115/125/65/52` | Bloodmoon outlier trim (555->540 BST; pairs with Blood Moon 130 BP) |
| **Arcanine (Form 1)** | 555 | **550** | -5 | `95/115/80/90/80/90` |  |

## 3. Evolution Adjustments (49)

| Pokémon | Target | New Condition | Note |
|---|---|---:|---|
| **Snom** | Frosmoth | **Lv 28** | Replaces nighttime friendship. Winter catches on Route 20 evolve in Split 3 (Elesa cap 30). |
| **Riolu** | Lucario | **Lv 28** | Replaces daytime friendship. Gates 540 BST Lucario cleanly to Split 3 (Elesa cap 30). |
| **Larvesta** | Volcarona | **Lv 44** | 59 -> 44 (usable before Drayden/Marlon instead of postgame) |
| **Deino** | Zweilous | **Lv 38** | 50 -> 38 |
| **Zweilous** | Hydreigon | **Lv 54** | 64 -> 54 (ready right after Marlon's Lv 52 cap for Plasma Frigate & E4) |
| **Pawniard** | Bisharp | **Lv 38** | 52 -> 38 (usable for Skyla) |
| **Bisharp** | Kingambit | **Lv 56** | 64 -> 56 (usable for E4) |
| **Rufflet** | Braviary | **Lv 40** | 54 -> 40 |
| **Vullaby** | Mandibuzz | **Lv 40** | 54 -> 40 |
| **Mienfoo** | Mienshao | **Lv 38** | 50 -> 38 |
| **Golett** | Golurk | **Lv 36** | 43 -> 36 |
| **Noibat** | Noivern | **Lv 38** | 48 -> 38 |
| **Dreepy** | Drakloak | **Lv 36** | 50 -> 36 |
| **Drakloak** | Dragapult | **Lv 54** | 60 -> 54 |
| **Skrelp** | Dragalge | **Lv 38** | 48 -> 38 |
| **Fraxure** | Haxorus | **Lv 44** | 48 -> 44 |
| **Tynamo** | Eelektrik | **Lv 30** | 39 -> 30 |
| **Litwick** | Lampent | **Lv 34** | 41 -> 34 |
| **Vanillish** | Vanilluxe | **Lv 42** | 47 -> 42 |
| **Klink** | Klang | **Lv 30** | Evolve at the Normal Elesa cap so both capped modes can use Klang. |
| **Klang** | Klinklang | **Lv 44** | 49 -> 44 |
| **Elgyem** | Beheeyem | **Lv 36** | 42 -> 36 |
| **Scraggy** | Scrafty | **Lv 34** | 39 -> 34 |
| **Foongus** | Amoonguss | **Lv 34** | 39 -> 34 |
| **Ferroseed** | Ferrothorn | **Lv 36** | 40 -> 36 |
| **Frillish** | Jellicent | **Lv 36** | 40 -> 36 |
| **Ponyta** | Rapidash | **Lv 34** | 40 -> 34 |
| **Rhyhorn** | Rhydon | **Lv 36** | 42 -> 36 |
| **Wailmer** | Wailord | **Lv 36** | 40 -> 36 |
| **Trapinch** | Vibrava | **Lv 30** | 35 -> 30 (usable as Vibrava right at Elesa Lv 30 cap) |
| **Venipede** | Whirlipede | **Lv 18** | Law 5 & Law 15c-v: aligns Venipede evolution with Roxie ace Lv 18 and Split 1 pacing |
| **Cutiefly** | Ribombee | **Lv 22** | Law 5 & Law 15c-v: aligns early Bug/Fairy Ribombee with Castelia Gym Lv 22 |
| **Palpitoad** | Seismitoad | **Lv 34** | Law 5 & Law 15c-v: brings Unova Water/Ground finisher online in Driftveil Split 4 |
| **Vanillite** | Vanillish | **Lv 25** | Law 5: smooths notoriously late Lv 35 Stage-1 Ice evolution into mid-game |
| **Lechonk** | Oinkologne | **Lv 24** | Gates 495-500 BST Ground/Normal Oinkologne out of Split 1 (Roxie cap 18) to Burgh/Route 4 cap 24. |
| **Wooloo** | Dubwool | **Lv 28** | Gates Fluffy physical wall Dubwool out of Split 2 Burgh cap 24 into Split 3. |
| **Golbat** | Crobat | **Lv 32** | Replaces friendship bypass so 535 BST 130 Spe Crobat arrives in Split 4 (Clay cap 35) instead of Lv 23 before Burgh. |
| **Silcoon** | Beautifly | **Lv 16** | Gate 500 BST Beautifly past Cheren (Cap 13) into Split 1. |
| **Cascoon** | Dustox | **Lv 16** | Gate 475 BST Dustox past Cheren (Cap 13) into Split 1. |
| **Spewpa** | Vivillon | **Lv 18** | Gate 475 BST Vivillon past Cheren (Cap 13) into Split 1. |
| **Combee** | Vespiquen | **Lv 26** | Smooth 534 BST Vespiquen into mid-Split 3. |
| **Glameow** | Purugly | **Lv 30** | 38 -> 30. Purugly arrives at the Elesa cap instead of after Clay. |
| **Swinub** | Piloswine | **Lv 23** | 33 -> 23. Split 2 Swinub catches evolve before Burgh. |
| **Slugma** | Magcargo | **Lv 28** | 38 -> 28, in line with other mid-game Stage 1 lines. |
| **Chingling** | Chimecho | **Lv 24** | Replaces nighttime friendship with a plain level. |
| **Budew** | Roselia | **High Friendship** | Drops the daytime requirement. High friendship evolves it at any hour. |
| **Eevee** | Espeon | **Use Dawn Stone** | Replaces daytime friendship so every Eeveelution uses a stone. |
| **Eevee** | Umbreon | **Use Moon Stone** | Replaces nighttime friendship so every Eeveelution uses a stone. |
| **Eevee** | Sylveon | **Use Shiny Stone** | Replaces friendship with a Fairy move so every Eeveelution uses a stone. |

## 4. Complete Rebalanced Species & Forms Index (1080 Entries — vs Vanilla Black 2 / Native-Gen Base)

| # | Pokémon | Baseline | Type | BST (Δ) | Stats (HP/Atk/Def/SpA/SpD/Spe) | Abilities |
|---:|---|---|---|---:|---|---|
| 1 | Bulbasaur | Black 2 | Grass/Poison | 318 | `45/49/49/65/65/45` | Thick Fat / Chlorophyll *(HA: Overgrow)* |
| 2 | Ivysaur | Black 2 | Grass/Poison | 405 | `60/62/63/80/80/60` | Thick Fat / Chlorophyll *(HA: Overgrow)* |
| 3 | Venusaur | Black 2 | Grass/Poison | 540 (+15) | `85/72/88/105/105/85` | Thick Fat / Chlorophyll *(HA: Overgrow)* |
| 4 | Charmander | Black 2 | Fire | 309 | `39/52/43/60/50/65` | Solar Power / Tough Claws *(HA: Blaze)* |
| 5 | Charmeleon | Black 2 | **Fire/Dragon** *(was Fire)* | 405 | `58/64/58/80/65/80` | Solar Power / Tough Claws *(HA: Blaze)* |
| 6 | Charizard | Black 2 | **Fire/Dragon** *(was Fire/Flying)* | 545 (+11) | `80/90/78/112/85/100` | Solar Power / Flash Fire *(HA: Blaze)* |
| 7 | Squirtle | Black 2 | Water | 314 | `44/48/65/50/64/43` | Mega Launcher / Filter *(HA: Rain Dish)* |
| 8 | Wartortle | Black 2 | **Water/Steel** *(was Water)* | 405 | `59/63/80/65/80/58` | Mega Launcher / Filter *(HA: Rain Dish)* |
| 9 | Blastoise | Black 2 | **Water/Steel** *(was Water)* | 540 (+10) | `79/73/105/100/105/78` | Filter / Rain Dish *(HA: Torrent)* |
| 10 | Caterpie | Black 2 | Bug | 285 (+90) | `60/45/50/35/35/60` | Compoundeyes / Tinted Lens *(HA: Swarm)* |
| 11 | Metapod | Black 2 | Bug | 295 (+90) | `70/35/65/40/40/45` | Compoundeyes / Tinted Lens *(HA: Swarm)* |
| 12 | Butterfree | Black 2 | Bug/Flying | 475 (+90) | `80/45/65/105/95/85` | Compoundeyes / Tinted Lens *(HA: Swarm)* |
| 13 | Weedle | Black 2 | Bug/Poison | 285 (+90) | `55/50/45/35/35/65` | Technician / Sniper *(HA: Swarm)* |
| 14 | Kakuna | Black 2 | Bug/Poison | 295 (+90) | `65/45/55/40/40/50` | Technician / Sniper *(HA: Swarm)* |
| 15 | Beedrill | Black 2 | Bug/Poison | 440 (+55) | `80/95/55/40/90/80` | Technician / Sniper *(HA: Swarm)* |
| 16 | Pidgey | Black 2 | Normal/Flying | 311 (+60) | `50/55/50/45/45/66` | No Guard / Gale Wings *(HA: Competitive)* |
| 17 | Pidgeotto | Black 2 | Normal/Flying | 389 (+40) | `69/70/61/56/56/77` | No Guard / Gale Wings *(HA: Competitive)* |
| 18 | Pidgeot | Black 2 | Normal/Flying | 530 (+61) | `85/75/75/108/75/112` | Gale Wings / Competitive *(HA: Tangled Feet)* |
| 19 | Rattata | Black 2 | Normal | 313 (+60) | `40/66/45/35/45/82` | Guts / Strong Jaw *(HA: Hustle)* |
| 19 | Rattata (Form 1) | Base Game | Dark/Normal | 288 (+35) | `35/61/40/30/40/82` | Thick Fat / Hustle *(HA: Thick Fat)* |
| 20 | Raticate | Black 2 | Normal | 480 (+67) | `70/105/70/50/75/110` | Guts / Strong Jaw *(HA: Hustle)* |
| 20 | Raticate (Form 1) | Base Game | Dark/Normal | 480 (+67) | `85/95/80/40/90/90` | Thick Fat / Hustle *(HA: Gluttony)* |
| 21 | Spearow | Black 2 | **Dark/Flying** *(was Normal/Flying)* | 322 (+60) | `50/70/40/41/41/80` | Sniper / Technician *(HA: Keen Eye)* |
| 22 | Fearow | Black 2 | **Dark/Flying** *(was Normal/Flying)* | 485 (+43) | `75/105/70/61/65/109` | Sniper / Technician *(HA: Keen Eye)* |
| 23 | Ekans | Black 2 | **Poison/Dark** *(was Poison)* | 348 (+60) | `45/70/54/50/64/65` | Intimidate / Strong Jaw *(HA: Shed Skin)* |
| 24 | Arbok | Black 2 | **Poison/Dark** *(was Poison)* | 530 (+92) | `82/110/82/65/90/101` | Intimidate / Strong Jaw *(HA: Shed Skin)* |
| 25 | Pikachu | Black 2 | Electric | 360 (+60) | `41/65/46/56/56/96` | Lightningrod / Static *(HA: Static)* |
| 26 | Raichu | Black 2 | Electric | 525 (+50) | `68/95/60/105/82/115` | Lightningrod / Static *(HA: Galvanize)* |
| 26 | Raichu (Form 1) | Base Game | Electric/Psychic | 540 (+55) | `72/85/60/115/90/118` | Surge Surfer / Electric Surge *(HA: Levitate)* |
| 27 | Sandshrew | Black 2 | Ground | 340 (+40) | `56/85/91/26/36/46` | Sand Rush / Tough Claws *(HA: Sand Veil)* |
| 27 | Sandshrew (Form 1) | Base Game | Ice/Steel | 335 (+35) | `55/80/100/15/40/45` | Slush Rush / Tough Claws *(HA: Slush Rush)* |
| 28 | Sandslash | Black 2 | Ground | 490 (+40) | `80/110/115/45/65/75` | Sand Rush / Tough Claws *(HA: Sand Veil)* |
| 28 | Sandslash (Form 1) | Base Game | Ice/Steel | 510 (+60) | `82/112/122/35/75/84` | Slush Rush / Tough Claws *(HA: Snow Cloak)* |
| 29 | Nidoran⑮ | Black 2 | Poison | 335 (+60) | `65/57/62/50/50/51` | Sheer Force / Rivalry *(HA: Poison Point)* |
| 30 | Nidorina | Black 2 | Poison | 389 (+24) | `74/66/71/59/59/60` | Sheer Force / Rivalry *(HA: Poison Point)* |
| 31 | Nidoqueen | Black 2 | Poison/Ground | 528 (+33) | `100/72/98/102/94/62` | Sheer Force / Rivalry *(HA: Poison Point)* |
| 32 | Nidoran⑭ | Black 2 | Poison | 333 (+60) | `56/67/50/50/50/60` | Sheer Force / Rivalry *(HA: Poison Point)* |
| 33 | Nidorino | Black 2 | Poison | 389 (+24) | `65/76/61/59/59/69` | Sheer Force / Rivalry *(HA: Poison Point)* |
| 34 | Nidoking | Black 2 | Poison/Ground | 528 (+33) | `84/112/76/80/76/100` | Sheer Force / Rivalry *(HA: Poison Point)* |
| 35 | Clefairy | Black 2 | **Fairy** *(was Normal)* | 363 (+40) | `76/51/54/70/71/41` | Magic Guard / Unaware *(HA: Friend Guard)* |
| 36 | Clefable | Black 2 | **Fairy** *(was Normal)* | 500 (+27) | `98/70/78/100/94/60` | Magic Guard / Unaware *(HA: Friend Guard)* |
| 37 | Vulpix | Black 2 | **Fire/Fairy** *(was Fire)* | 359 (+60) | `48/51/50/60/75/75` | Flash Fire / Drought *(HA: Serene Grace)* |
| 37 | Vulpix (Form 1) | Base Game | Ice | 335 (+36) | `43/46/45/55/76/70` | Snow Warning / Magic Guard *(HA: Snow Warning)* |
| 38 | Ninetales | Black 2 | **Fire/Fairy** *(was Fire)* | 525 (+20) | `78/61/75/101/105/105` | Flash Fire / Drought *(HA: Serene Grace)* |
| 38 | Ninetales (Form 1) | Base Game | Ice/Fairy | 540 (+35) | `78/67/78/102/102/113` | Snow Warning / Magic Guard *(HA: Snow Cloak)* |
| 39 | Jigglypuff | Black 2 | **Normal/Fairy** *(was Normal)* | 330 (+60) | `125/55/30/55/35/30` | Competitive / Fluffy *(HA: Friend Guard)* |
| 40 | Wigglytuff | Black 2 | **Normal/Fairy** *(was Normal)* | 485 (+60) | `140/70/60/100/65/50` | Competitive / Fluffy *(HA: Friend Guard)* |
| 41 | Zubat | Black 2 | Poison/Flying | 305 (+60) | `50/55/45/40/50/65` | Infiltrator / Merciless *(HA: Corrosion)* |
| 42 | Golbat | Black 2 | Poison/Flying | 455 | `75/80/70/65/75/90` | Infiltrator / Merciless *(HA: Corrosion)* |
| 43 | Oddish | Black 2 | Grass/Poison | 360 (+40) | `51/56/61/85/71/36` | Chlorophyll / Effect Spore *(HA: Thick Fat)* |
| 44 | Gloom | Black 2 | Grass/Poison | 419 (+24) | `64/69/74/89/79/44` | Chlorophyll / Effect Spore *(HA: Thick Fat)* |
| 45 | Vileplume | Black 2 | Grass/Poison | 520 (+40) | `85/80/92/118/95/50` | Chlorophyll / Effect Spore *(HA: Thick Fat)* |
| 46 | Paras | Black 2 | **Bug/Ghost** *(was Bug/Grass)* | 345 (+60) | `45/80/65/55/65/35` | Dry Skin / Triage *(HA: Damp)* |
| 47 | Parasect | Black 2 | **Bug/Ghost** *(was Bug/Grass)* | 485 (+80) | `85/115/95/60/95/35` | Dry Skin / Triage *(HA: Damp)* |
| 48 | Venonat | Black 2 | **Bug/Psychic** *(was Bug/Poison)* | 345 (+40) | `66/65/56/46/61/51` | Tinted Lens / Shield Dust *(HA: Wonder Skin)* |
| 49 | Venomoth | Black 2 | **Bug/Psychic** *(was Bug/Poison)* | 495 (+45) | `72/65/68/105/82/103` | Tinted Lens / Shield Dust *(HA: Wonder Skin)* |
| 50 | Diglett | Black 2 | Ground | 325 (+60) | `20/65/35/45/55/105` | Arena Trap / Sand Force *(HA: Sand Veil)* |
| 50 | Diglett (Form 1) | Base Game | Ground/Steel | 305 (+40) | `15/65/35/40/50/100` | Tangling Hair / Sand Force *(HA: Sand Force)* |
| 51 | Dugtrio | Black 2 | Ground | 480 (+75) | `50/115/60/50/75/130` | Arena Trap / Sand Force *(HA: Sand Veil)* |
| 51 | Dugtrio (Form 1) | Base Game | Ground/Steel | 485 (+60) | `50/115/68/50/78/124` | Tangling Hair / Sand Force *(HA: Sand Veil)* |
| 52 | Meowth | Black 2 | Normal | 350 (+60) | `50/55/45/50/50/100` | Technician / Fur Coat *(HA: Unnerve)* |
| 52 | Meowth (Form 1) | Base Game | Dark | 330 (+40) | `45/40/40/60/45/100` | Fur Coat / Technician *(HA: Rattled)* |
| 52 | Meowth (Form 2) | Base Game | Steel | 330 (+40) | `55/75/65/45/45/45` | Tough Claws / Steely Spirit *(HA: Unnerve)* |
| 53 | Persian | Black 2 | Normal | 490 (+50) | `70/90/65/85/65/115` | Technician / Fur Coat *(HA: Unnerve)* |
| 53 | Persian (Form 1) | Base Game | Dark | 510 (+70) | `75/70/72/95/78/120` | Fur Coat / Technician *(HA: Rattled)* |
| 54 | Psyduck | Black 2 | **Water/Psychic** *(was Water)* | 360 (+40) | `56/58/54/75/56/61` | Swift Swim / Cloud Nine *(HA: Damp)* |
| 55 | Golduck | Black 2 | **Water/Psychic** *(was Water)* | 525 (+25) | `85/72/78/110/85/95` | Swift Swim / Cloud Nine *(HA: Damp)* |
| 56 | Mankey | Black 2 | Fighting | 345 (+40) | `46/90/41/41/51/76` | Defiant / Iron Fist *(HA: Vital Spirit)* |
| 57 | Primeape | Black 2 | Fighting | 455 | `65/105/60/60/70/95` | Defiant / Iron Fist *(HA: Vital Spirit)* |
| 58 | Growlithe | Black 2 | Fire | 374 (+24) | `59/74/49/74/54/64` | Intimidate / Flash Fire *(HA: Justified)* |
| 58 | Growlithe (Form 1) | Base Game | Fire/Rock | 380 (+30) | `65/80/50/70/55/60` | Rock Head / Intimidate *(HA: Rock Head)* |
| 59 | Arcanine (Form 1) | Base Game | Fire/Rock | 550 (-5) | `95/115/80/90/80/90` | Rock Head / Intimidate *(HA: Flash Fire)* |
| 60 | Poliwag | Black 2 | Water | 340 (+40) | `51/60/47/46/46/90` | Water Absorb / Swift Swim *(HA: Iron Fist)* |
| 61 | Poliwhirl | Black 2 | Water | 409 (+24) | `73/69/69/54/54/90` | Water Absorb / Swift Swim *(HA: Iron Fist)* |
| 62 | Poliwrath | Black 2 | Water/Fighting | 530 (+30) | `95/105/100/70/90/70` | Water Absorb / Swift Swim *(HA: Iron Fist)* |
| 63 | Abra | Black 2 | Psychic | 350 (+40) | `31/26/21/115/61/96` | Magic Guard / Psychic Surge *(HA: Synchronize)* |
| 64 | Kadabra | Black 2 | Psychic | 400 | `40/35/30/120/70/105` | Magic Guard / Psychic Surge *(HA: Synchronize)* |
| 65 | Alakazam | Black 2 | Psychic | 510 (+20) | `58/50/50/135/95/122` | Magic Guard / Inner Focus *(HA: Synchronize)* |
| 66 | Machop | Black 2 | Fighting | 345 (+40) | `76/90/56/41/41/41` | No Guard / Guts *(HA: Iron Fist)* |
| 67 | Machoke | Black 2 | Fighting | 405 | `80/100/70/50/60/45` | No Guard / Guts *(HA: Iron Fist)* |
| 68 | Machamp | Black 2 | Fighting | 525 (+20) | `95/135/85/65/85/60` | No Guard / Guts *(HA: Iron Fist)* |
| 69 | Bellsprout | Black 2 | Grass/Poison | 340 (+40) | `56/85/41/76/36/46` | Chlorophyll / Corrosion *(HA: Effect Spore)* |
| 70 | Weepinbell | Black 2 | Grass/Poison | 414 (+24) | `69/94/54/89/49/59` | Chlorophyll / Corrosion *(HA: Effect Spore)* |
| 71 | Victreebel | Black 2 | Grass/Poison | 520 (+40) | `82/112/70/110/72/74` | Chlorophyll / Corrosion *(HA: Effect Spore)* |
| 72 | Tentacool | Black 2 | Water/Poison | 375 (+40) | `46/46/41/60/106/76` | Clear Body / Rain Dish *(HA: Liquid Ooze)* |
| 73 | Tentacruel | Black 2 | Water/Poison | 540 (+25) | `85/70/72/92/120/101` | Clear Body / Corrosion *(HA: Liquid Ooze)* |
| 74 | Geodude | Black 2 | Rock/Ground | 340 (+40) | `46/90/106/36/36/26` | Rock Head / Bulletproof *(HA: Sturdy)* |
| 74 | Geodude (Form 1) | Base Game | Rock/Electric | 335 (+35) | `45/85/110/35/35/25` | Galvanize / Magnet Pull *(HA: Galvanize)* |
| 75 | Graveler | Black 2 | Rock/Ground | 414 (+24) | `61/100/119/45/50/39` | Rock Head / Bulletproof *(HA: Sturdy)* |
| 75 | Graveler (Form 1) | Base Game | Rock/Electric | 415 (+25) | `60/100/120/50/50/35` | Galvanize / Magnet Pull *(HA: Galvanize)* |
| 76 | Golem | Black 2 | Rock/Ground | 525 (+40) | `85/125/130/55/75/55` | Rock Head / Bulletproof *(HA: Sturdy)* |
| 76 | Golem (Form 1) | Base Game | Rock/Electric | 525 (+30) | `88/125/130/55/72/55` | Galvanize / Magnet Pull *(HA: Sturdy)* |
| 77 | Ponyta | Black 2 | **Fire/Fairy** *(was Fire)* | 410 | `50/85/55/65/65/90` | Flash Fire / Wind Rider *(HA: Reckless)* |
| 77 | Ponyta (Form 1) | Base Game | Psychic | 435 (+25) | `50/90/60/70/70/95` | Pixilate / Pastel Veil *(HA: Anticipation)* |
| 78 | Rapidash | Black 2 | **Fire/Fairy** *(was Fire)* | 540 (+40) | `78/115/78/73/85/111` | Flash Fire / Wind Rider *(HA: Reckless)* |
| 78 | Rapidash (Form 1) | Base Game | Psychic/Fairy | 540 (+40) | `70/105/70/100/85/110` | Pixilate / Pastel Veil *(HA: Magic Bounce)* |
| 79 | Slowpoke | Black 2 | Water/Psychic | 355 (+40) | `96/75/71/46/46/21` | Regenerator / Unaware *(HA: Own Tempo)* |
| 79 | Slowpoke (Form 1) | Base Game | Psychic | 350 (+35) | `98/70/70/46/46/20` | Regenerator / Quick Draw *(HA: Regenerator)* |
| 80 | Slowbro | Black 2 | Water/Psychic | 505 (+15) | `98/75/115/105/82/30` | Regenerator / Unaware *(HA: Own Tempo)* |
| 80 | Slowbro (Form 1) | Base Game | Poison/Psychic | 520 (+30) | `98/105/102/105/78/32` | Regenerator / Quick Draw *(HA: Own Tempo)* |
| 81 | Magnemite | Black 2 | Electric/Steel | 365 (+40) | `31/41/76/105/61/51` | Magnet Pull / Analytic *(HA: Sturdy)* |
| 82 | Magneton | Black 2 | Electric/Steel | 465 | `50/60/95/120/70/70` | Magnet Pull / Analytic *(HA: Sturdy)* |
| 83 | Farfetch'd | Black 2 | **Flying/Fighting** *(was Normal/Flying)* | 485 (+133) | `72/112/72/58/72/99` | Sharpness / Defiant *(HA: Inner Focus)* |
| 83 | Farfetch'd (Form 1) | Base Game | Fighting | 405 (+28) | `52/101/60/64/68/60` | Scrappy / Sharpness *(HA: Scrappy)* |
| 84 | Doduo | Black 2 | **Ground/Flying** *(was Normal/Flying)* | 350 (+40) | `41/95/51/41/41/81` | Rock Head / Moxie *(HA: Tangled Feet)* |
| 85 | Dodrio | Black 2 | **Ground/Flying** *(was Normal/Flying)* | 505 (+45) | `68/120/72/60/65/120` | Rock Head / Moxie *(HA: Tangled Feet)* |
| 86 | Seel | Black 2 | Water | 365 (+40) | `71/55/61/51/76/51` | Ice Scales / Thick Fat *(HA: Swift Swim)* |
| 87 | Dewgong | Black 2 | Water/Ice | 510 (+35) | `95/65/80/95/105/70` | Ice Scales / Thick Fat *(HA: Swift Swim)* |
| 88 | Grimer | Black 2 | Poison | 365 (+40) | `86/90/56/46/56/31` | Poison Touch / Regenerator *(HA: Sticky Hold)* |
| 88 | Grimer (Form 1) | Base Game | Poison/Dark | 360 (+35) | `90/85/55/45/55/30` | Poison Touch / Regenerator *(HA: Power of Alchemy)* |
| 89 | Muk | Black 2 | Poison | 525 (+25) | `110/112/82/65/105/51` | Poison Touch / Corrosion *(HA: Sticky Hold)* |
| 89 | Muk (Form 1) | Base Game | Poison/Dark | 530 (+30) | `110/112/82/65/106/55` | Poison Touch / Regenerator *(HA: Gluttony)* |
| 90 | Shellder | Black 2 | Water | 345 (+40) | `36/75/106/51/31/46` | Skill Link / Overcoat *(HA: Filter)* |
| 91 | Cloyster | Black 2 | Water/Ice | 540 (+15) | `55/100/180/85/50/70` | Skill Link / Overcoat *(HA: Filter)* |
| 92 | Gastly | Black 2 | Ghost/Poison | 350 (+40) | `36/41/36/110/41/86` | Levitate / Cursed Body *(HA: Infiltrator)* |
| 93 | Haunter | Black 2 | Ghost/Poison | 405 | `45/50/45/115/55/95` | Levitate / Cursed Body *(HA: Infiltrator)* |
| 94 | Gengar | Black 2 | Ghost/Poison | 515 (+15) | `62/65/62/132/78/116` | Levitate / Cursed Body *(HA: Infiltrator)* |
| 95 | Onix | Black 2 | Rock/Ground | 409 (+24) | `43/49/164/34/49/70` | Sheer Force / Sturdy *(HA: Heatproof)* |
| 96 | Drowzee | Black 2 | **Psychic/Dark** *(was Psychic)* | 368 (+40) | `66/58/51/49/96/48` | Bad Dreams / No Guard *(HA: Magic Guard)* |
| 97 | Hypno | Black 2 | **Psychic/Dark** *(was Psychic)* | 530 (+47) | `92/75/78/100/118/67` | Bad Dreams / No Guard *(HA: Magic Guard)* |
| 98 | Krabby | Black 2 | **Water/Steel** *(was Water)* | 365 (+40) | `36/115/96/31/31/56` | Sheer Force / Shell Armor *(HA: Hyper Cutter)* |
| 99 | Kingler | Black 2 | **Water/Steel** *(was Water)* | 515 (+40) | `65/135/120/50/60/85` | Sheer Force / Shell Armor *(HA: Hyper Cutter)* |
| 100 | Voltorb | Black 2 | **Electric/Steel** *(was Electric)* | 370 (+40) | `46/36/56/65/61/106` | Aftermath / Galvanize *(HA: Soundproof)* |
| 100 | Voltorb (Form 1) | Base Game | Electric/Grass | 365 (+35) | `45/35/55/60/60/110` | Chlorophyll / Aftermath *(HA: Aftermath)* |
| 101 | Electrode | Black 2 | **Electric/Steel** *(was Electric)* | 515 (+35) | `65/50/70/100/80/150` | Aftermath / Galvanize *(HA: Soundproof)* |
| 101 | Electrode (Form 1) | Base Game | Electric/Grass | 542 (+52) | `72/55/75/102/88/150` | Chlorophyll / Aftermath *(HA: Soundproof)* |
| 102 | Exeggcute | Black 2 | Grass/Psychic | 365 (+40) | `66/46/86/70/51/46` | Chlorophyll / Harvest *(HA: Psychic Surge)* |
| 103 | Exeggutor | Black 2 | Grass/Psychic | 545 (+25) | `98/95/88/128/78/58` | Chlorophyll / Harvest *(HA: Psychic Surge)* |
| 103 | Exeggutor (Form 1) | Base Game | Grass/Dragon | 545 (+15) | `100/105/90/130/75/45` | Harvest / Chlorophyll *(HA: Mold Breaker)* |
| 104 | Cubone | Black 2 | Ground | 360 (+40) | `56/60/101/46/56/41` | Rock Head / Lightningrod *(HA: Battle Armor)* |
| 105 | Marowak | Black 2 | **Ground/Ghost** *(was Ground)* | 475 (+50) | `75/95/115/50/85/55` | Rock Head / Lightningrod *(HA: Battle Armor)* |
| 105 | Marowak (Form 1) | Base Game | Fire/Ghost | 490 (+65) | `75/95/115/50/90/65` | Rock Head / Lightningrod *(HA: Cursed Body)* |
| 106 | Hitmonlee | Black 2 | Fighting | 495 (+40) | `60/125/60/35/112/103` | Reckless / Unburden *(HA: Scrappy)* |
| 107 | Hitmonchan | Black 2 | Fighting | 500 (+45) | `65/115/88/35/112/85` | Iron Fist / Technician *(HA: Inner Focus)* |
| 108 | Lickitung | Black 2 | Normal | 409 (+24) | `94/59/79/64/79/34` | Unaware / Cloud Nine *(HA: Thick Fat)* |
| 109 | Koffing | Black 2 | **Poison/Fire** *(was Poison)* | 380 (+40) | `46/75/101/66/51/41` | Levitate / Neutralizing Gas *(HA: Stench)* |
| 110 | Weezing | Black 2 | **Poison/Fire** *(was Poison)* | 510 (+20) | `75/85/125/90/75/60` | Levitate / Neutralizing Gas *(HA: Stench)* |
| 110 | Weezing (Form 1) | Base Game | Poison/Fairy | 530 (+40) | `78/90/122/95/82/63` | Neutralizing Gas / Levitate *(HA: Misty Surge)* |
| 111 | Rhyhorn | Black 2 | Ground/Rock | 385 (+40) | `86/95/101/36/36/31` | Solid Rock / Reckless *(HA: Lightningrod)* |
| 112 | Rhydon | Black 2 | Ground/Rock | 485 | `105/130/120/45/45/40` | Solid Rock / Reckless *(HA: Lightningrod)* |
| 113 | Chansey | Black 2 | Normal | 450 | `250/5/5/35/105/50` | Natural Cure / Serene Grace *(HA: Friend Guard)* |
| 114 | Tangela | Black 2 | Grass | 435 | `65/55/115/100/40/60` | Regenerator / Chlorophyll *(HA: Thick Fat)* |
| 115 | Kangaskhan | Black 2 | Normal | 520 (+30) | `108/105/85/40/85/97` | Scrappy / Guts *(HA: Inner Focus)* |
| 116 | Horsea | Black 2 | Water | 355 (+60) | `40/50/80/80/35/70` | Swift Swim / Sniper *(HA: Mega Launcher)* |
| 117 | Seadra | Black 2 | **Water/Dragon** *(was Water)* | 440 | `55/65/95/95/45/85` | Swift Swim / Sniper *(HA: Mega Launcher)* |
| 118 | Goldeen | Black 2 | Water | 360 (+40) | `51/77/66/41/56/69` | Lightningrod / Swift Swim *(HA: Water Veil)* |
| 119 | Seaking | Black 2 | **Water/Electric** *(was Water)* | 510 (+60) | `90/106/80/65/85/84` | Lightningrod / Swift Swim *(HA: Water Veil)* |
| 120 | Staryu | Black 2 | Water | 380 (+40) | `36/51/61/80/61/91` | Natural Cure / Analytic *(HA: Competitive)* |
| 121 | Starmie | Black 2 | Water/Psychic | 530 (+10) | `65/75/85/105/85/115` | Natural Cure / Analytic *(HA: Competitive)* |
| 122 | Mr. Mime | Black 2 | **Psychic/Fairy** *(was Psychic)* | 500 (+40) | `55/45/72/110/123/95` | Filter / Technician *(HA: Soundproof)* |
| 122 | Mr. Mime (Form 1) | Base Game | Ice/Psychic | 500 (+40) | `60/75/72/98/95/100` | Screen Cleaner / Technician *(HA: Ice Body)* |
| 123 | Scyther | Black 2 | Bug/Flying | 500 | `70/110/80/55/80/105` | Sharpness / Sheer Force *(HA: Mold Breaker)* |
| 124 | Jynx | Black 2 | Ice/Psychic | 495 (+40) | `70/50/45/122/100/108` | Dry Skin / Refrigerate *(HA: Tinted Lens)* |
| 125 | Electabuzz | Black 2 | **Electric/Fighting** *(was Electric)* | 490 | `65/93/57/85/85/105` | Iron Fist / Motor Drive *(HA: Vital Spirit)* |
| 126 | Magmar | Black 2 | Fire | 495 | `65/80/57/115/85/93` | Mega Launcher / Flame Body *(HA: Vital Spirit)* |
| 127 | Pinsir | Black 2 | **Bug/Ground** *(was Bug)* | 525 (+25) | `72/130/105/55/73/90` | Mold Breaker / Moxie *(HA: Sheer Force)* |
| 128 | Tauros | Black 2 | Normal | 515 (+25) | `80/110/95/40/75/115` | Intimidate / Sheer Force *(HA: Anger Point)* |
| 128 | Tauros (Form 1) | Base Game | Fighting | 515 (+25) | `80/115/105/35/75/105` | Intimidate / Sheer Force *(HA: Cud Chew)* |
| 128 | Tauros (Form 2) | Base Game | Fighting/Fire | 515 (+25) | `80/115/105/35/75/105` | Intimidate / Sheer Force *(HA: Cud Chew)* |
| 128 | Tauros (Form 3) | Base Game | Fighting/Water | 515 (+25) | `80/115/105/35/75/105` | Intimidate / Sheer Force *(HA: Cud Chew)* |
| 129 | Magikarp | Black 2 | Water | 290 (+90) | `35/39/70/30/35/81` | Intimidate / Moxie *(HA: Multiscale)* |
| 130 | Gyarados | Black 2 | Water/Flying | 540 | `95/125/79/60/100/81` | Intimidate / Moxie *(HA: Multiscale)* |
| 131 | Lapras | Black 2 | **Water/Dragon** *(was Water/Ice)* | 550 (+15) | `130/85/85/95/95/60` | Water Absorb / Refrigerate *(HA: Hydration)* |
| 132 | Ditto | Black 2 | Normal | 288 | `48/48/48/48/48/48` | Imposter *(HA: Limber)* |
| 133 | Eevee | Black 2 | Normal | 365 (+40) | `61/55/63/55/70/61` | Pixilate / Competitive *(HA: Cute Charm)* |
| 134 | Vaporeon | Black 2 | Water | 535 (+10) | `130/65/65/110/100/65` | Water Absorb / Regenerator *(HA: Storm Drain)* |
| 135 | Jolteon | Black 2 | Electric | 535 (+10) | `65/65/65/115/95/130` | Volt Absorb / Galvanize *(HA: Quick Feet)* |
| 136 | Flareon | Black 2 | Fire | 540 (+15) | `75/130/70/80/110/75` | Flash Fire / Fluffy *(HA: Guts)* |
| 137 | Porygon | Black 2 | **Normal/Electric** *(was Normal)* | 419 (+24) | `69/64/74/89/79/44` | Adaptability / Download *(HA: Analytic)* |
| 138 | Omanyte | Black 2 | Rock/Water | 379 (+24) | `39/44/104/94/59/39` | Swift Swim / Weak Armor *(HA: Shell Armor)* |
| 139 | Omastar | Black 2 | Rock/Water | 515 (+20) | `80/55/125/120/75/60` | Swift Swim / Weak Armor *(HA: Shell Armor)* |
| 140 | Kabuto | Black 2 | Rock/Water | 379 (+24) | `36/85/94/55/49/60` | Swift Swim / Sharpness *(HA: Weak Armor)* |
| 141 | Kabutops | Black 2 | Rock/Water | 520 (+25) | `70/120/105/55/75/95` | Swift Swim / Sharpness *(HA: Weak Armor)* |
| 142 | Aerodactyl | Black 2 | Rock/Flying | 530 (+15) | `82/112/68/60/78/130` | Rock Head / Moxie *(HA: Unnerve)* |
| 143 | Snorlax | Black 2 | Normal | 540 | `160/110/65/65/110/30` | Thick Fat / Immunity *(HA: Gluttony)* |
| 144 | Articuno | Black 2 | Ice/Flying | 580 | `90/85/100/95/125/85` | Snow Warning / Competitive *(HA: Snow Cloak)* |
| 145 | Zapdos | Black 2 | Electric/Flying | 580 | `90/90/85/125/90/100` | Static / Volt Absorb *(HA: Lightningrod)* |
| 146 | Moltres | Black 2 | Fire/Flying | 580 | `90/100/90/125/85/90` | Flame Body / Solar Power *(HA: Magic Guard)* |
| 147 | Dratini | Black 2 | Dragon | 340 (+40) | `47/74/51/56/56/56` | Multiscale / Inner Focus *(HA: Thick Fat)* |
| 148 | Dragonair | Black 2 | Dragon | 420 | `61/84/65/70/70/70` | Multiscale / Inner Focus *(HA: Thick Fat)* |
| 149 | Dragonite | Black 2 | Dragon/Flying | 600 | `91/134/95/100/100/80` | Multiscale / Inner Focus *(HA: Thick Fat)* |
| 150 | Mewtwo | Black 2 | Psychic | 680 | `106/110/90/154/90/130` | Pressure / Synchronize *(HA: Unnerve)* |
| 151 | Mew | Black 2 | Psychic | 600 | `100/100/100/100/100/100` | Synchronize / Magic Guard *(HA: Protean)* |
| 152 | Chikorita | Black 2 | Grass | 318 | `45/49/65/49/65/45` | Grassy Surge / Triage *(HA: Natural Cure)* |
| 153 | Bayleef | Black 2 | **Grass/Fairy** *(was Grass)* | 405 | `60/62/80/63/80/60` | Grassy Surge / Triage *(HA: Natural Cure)* |
| 154 | Meganium | Black 2 | **Grass/Fairy** *(was Grass)* | 540 (+15) | `90/70/105/95/105/75` | Grassy Surge / Triage *(HA: Overgrow)* |
| 155 | Cyndaquil | Black 2 | Fire | 309 | `39/52/43/60/50/65` | Flash Fire / Drought *(HA: Blaze)* |
| 156 | Quilava | Black 2 | **Fire/Ground** *(was Fire)* | 405 | `58/64/58/80/65/80` | Flash Fire / Drought *(HA: Blaze)* |
| 157 | Typhlosion | Black 2 | **Fire/Ground** *(was Fire)* | 540 (+6) | `80/74/80/115/85/106` | Drought / Flash Fire *(HA: Blaze)* |
| 157 | Typhlosion (Form 1) | Base Game | Fire/Ghost | 545 (+11) | `78/80/80/122/88/97` | Flash Fire / Drought *(HA: Blaze)* |
| 158 | Totodile | Black 2 | Water | 314 | `50/65/64/44/48/43` | Sheer Force / Strong Jaw *(HA: Torrent)* |
| 159 | Croconaw | Black 2 | **Water/Dark** *(was Water)* | 405 | `65/80/80/59/63/58` | Sheer Force / Strong Jaw *(HA: Torrent)* |
| 160 | Feraligatr | Black 2 | **Water/Dark** *(was Water)* | 540 (+10) | `85/115/100/69/83/88` | Sheer Force / Strong Jaw *(HA: Torrent)* |
| 161 | Sentret | Black 2 | Normal | 305 (+90) | `50/61/49/45/60/40` | Adaptability / Fur Coat *(HA: Keen Eye)* |
| 162 | Furret | Black 2 | Normal | 470 (+55) | `90/95/70/45/65/105` | Adaptability / Fur Coat *(HA: Keen Eye)* |
| 163 | Hoothoot | Black 2 | **Psychic/Flying** *(was Normal/Flying)* | 322 (+60) | `70/40/40/46/66/60` | Tinted Lens / Magic Guard *(HA: Insomnia)* |
| 164 | Noctowl | Black 2 | **Psychic/Flying** *(was Normal/Flying)* | 505 (+63) | `105/50/65/105/100/80` | Tinted Lens / Magic Guard *(HA: Insomnia)* |
| 165 | Ledyba | Black 2 | **Bug/Fighting** *(was Bug/Flying)* | 325 (+60) | `50/30/40/50/90/65` | Huge Power / Iron Fist *(HA: Tinted Lens)* |
| 166 | Ledian | Black 2 | **Bug/Fighting** *(was Bug/Flying)* | 460 (+70) | `80/45/80/55/115/85` | Huge Power / Iron Fist *(HA: Tinted Lens)* |
| 167 | Spinarak | Black 2 | **Bug/Dark** *(was Bug/Poison)* | 310 (+60) | `50/70/50/50/50/40` | Sniper / Stakeout *(HA: No Guard)* |
| 168 | Ariados | Black 2 | **Bug/Dark** *(was Bug/Poison)* | 515 (+125) | `82/110/82/65/82/94` | Sniper / Stakeout *(HA: No Guard)* |
| 169 | Crobat | Black 2 | Poison/Flying | 535 | `85/90/80/70/80/130` | Infiltrator / Merciless *(HA: Corrosion)* |
| 170 | Chinchou | Black 2 | Water/Electric | 370 (+40) | `82/44/44/66/62/72` | Volt Absorb / Water Absorb *(HA: Natural Cure)* |
| 171 | Lanturn | Black 2 | Water/Electric | 505 (+45) | `125/58/68/92/90/72` | Volt Absorb / Water Absorb *(HA: Natural Cure)* |
| 172 | Pichu | Black 2 | Electric | 295 (+90) | `35/55/30/50/50/75` | Lightningrod / Static *(HA: Static)* |
| 173 | Cleffa | Black 2 | **Fairy** *(was Normal)* | 308 (+90) | `65/40/43/60/70/30` | Magic Guard / Unaware *(HA: Friend Guard)* |
| 174 | Igglybuff | Black 2 | **Normal/Fairy** *(was Normal)* | 300 (+90) | `105/45/30/55/35/30` | Competitive / Fluffy *(HA: Magic Bounce)* |
| 175 | Togepi | Black 2 | **Fairy** *(was Normal)* | 305 (+60) | `45/30/75/50/75/30` | Serene Grace / Super Luck *(HA: Friend Guard)* |
| 176 | Togetic | Black 2 | **Fairy/Flying** *(was Normal/Flying)* | 405 | `55/40/85/80/105/40` | Serene Grace / Super Luck *(HA: Friend Guard)* |
| 177 | Natu | Black 2 | Psychic/Flying | 360 (+40) | `46/56/51/80/51/76` | Magic Bounce / Tinted Lens *(HA: Synchronize)* |
| 178 | Xatu | Black 2 | Psychic/Flying | 505 (+35) | `72/75/75/105/78/100` | Magic Bounce / Tinted Lens *(HA: Synchronize)* |
| 179 | Mareep | Black 2 | Electric | 340 (+60) | `65/50/50/75/55/45` | Mold Breaker / Electric Surge *(HA: Static)* |
| 180 | Flaaffy | Black 2 | Electric | 389 (+24) | `74/59/59/84/64/49` | Mold Breaker / Electric Surge *(HA: Static)* |
| 181 | Ampharos | Black 2 | **Electric/Dragon** *(was Electric)* | 545 (+45) | `98/75/90/125/98/59` | Mold Breaker / Electric Surge *(HA: Static)* |
| 182 | Bellossom | Black 2 | **Grass/Fairy** *(was Grass)* | 535 (+55) | `85/75/100/112/105/58` | Chlorophyll / Dancer *(HA: Healer)* |
| 183 | Marill | Black 2 | **Water/Fairy** *(was Water)* | 310 (+60) | `80/30/60/30/60/50` | Huge Power / Sap Sipper *(HA: Thick Fat)* |
| 184 | Azumarill | Black 2 | **Water/Fairy** *(was Water)* | 420 (+10) | `100/50/80/60/80/50` | Huge Power / Sap Sipper *(HA: Thick Fat)* |
| 185 | Sudowoodo | Black 2 | **Rock/Grass** *(was Rock)* | 490 (+80) | `85/120/125/35/80/45` | Sturdy / Rock Head *(HA: Rattled)* |
| 186 | Politoed | Black 2 | Water | 525 (+25) | `95/75/82/100/103/70` | Drizzle / Water Absorb *(HA: Swift Swim)* |
| 187 | Hoppip | Black 2 | Grass/Flying | 310 (+60) | `45/45/50/45/65/60` | Chlorophyll / Infiltrator *(HA: Aerilate)* |
| 188 | Skiploom | Black 2 | Grass/Flying | 380 (+40) | `61/55/56/51/71/86` | Chlorophyll / Infiltrator *(HA: Aerilate)* |
| 189 | Jumpluff | Black 2 | Grass/Flying | 505 (+55) | `80/65/75/75/95/115` | Chlorophyll / Infiltrator *(HA: Wind Rider)* |
| 190 | Aipom | Black 2 | Normal | 384 (+24) | `59/74/59/44/59/89` | Technician / Skill Link *(HA: Pickup)* |
| 191 | Sunkern | Black 2 | **Grass/Fire** *(was Grass)* | 270 (+90) | `45/45/45/45/45/45` | Chlorophyll / Drought *(HA: Solar Power)* |
| 192 | Sunflora | Black 2 | **Grass/Fire** *(was Grass)* | 495 (+70) | `80/65/75/120/90/65` | Chlorophyll / Drought *(HA: Solar Power)* |
| 193 | Yanma | Black 2 | Bug/Flying | 414 (+24) | `69/69/49/81/49/97` | Speed Boost / Tinted Lens *(HA: Compoundeyes)* |
| 194 | Wooper | Black 2 | Water/Ground | 300 (+90) | `70/60/60/40/40/30` | Unaware / Water Absorb *(HA: Thick Fat)* |
| 194 | Wooper (Form 1) | Base Game | Poison/Ground | 260 (+50) | `65/55/55/35/30/20` | Unaware / Water Absorb *(HA: Unaware)* |
| 195 | Quagsire | Black 2 | Water/Ground | 475 (+45) | `100/92/98/70/80/35` | Unaware / Water Absorb *(HA: Thick Fat)* |
| 196 | Espeon | Black 2 | Psychic | 535 (+10) | `68/65/65/132/95/110` | Magic Bounce / Psychic Surge *(HA: Synchronize)* |
| 197 | Umbreon | Black 2 | **Dark/Poison** *(was Dark)* | 535 (+10) | `100/65/115/60/130/65` | Filter / Synchronize *(HA: Inner Focus)* |
| 198 | Murkrow | Black 2 | Dark/Flying | 405 | `60/85/42/85/42/91` | Moxie / Super Luck *(HA: Prankster)* |
| 199 | Slowking | Black 2 | Water/Psychic | 505 (+15) | `98/75/82/105/115/30` | Regenerator / Unaware *(HA: Own Tempo)* |
| 199 | Slowking (Form 1) | Base Game | Poison/Psychic | 515 (+25) | `98/70/85/115/115/32` | Regenerator / Curious Medicine *(HA: Own Tempo)* |
| 200 | Misdreavus | Black 2 | **Ghost/Fairy** *(was Ghost)* | 435 | `60/55/60/90/85/85` | Levitate / Misty Surge *(HA: Levitate)* |
| 201 | Unown | Black 2 | Psychic | 480 (+144) | `70/72/70/120/70/78` | Levitate / Magic Guard *(HA: Protean)* |
| 202 | Wobbuffet | Black 2 | Psychic | 455 (+50) | `190/33/68/65/66/33` | Shadow Tag *(HA: Telepathy)* |
| 203 | Girafarig | Black 2 | Normal/Psychic | 455 | `70/80/65/90/65/85` | Armor Tail / Sap Sipper *(HA: Cud Chew)* |
| 204 | Pineco | Black 2 | Bug | 350 (+60) | `60/75/100/45/45/25` | Bulletproof / Sturdy *(HA: Overcoat)* |
| 205 | Forretress | Black 2 | Bug/Steel | 500 (+35) | `85/95/140/55/80/45` | Bulletproof / Sturdy *(HA: Overcoat)* |
| 206 | Dunsparce | Black 2 | **Normal/Ground** *(was Normal)* | 415 | `100/70/70/65/65/45` | Serene Grace / Simple *(HA: Rattled)* |
| 207 | Gligar | Black 2 | Ground/Flying | 430 | `65/75/105/35/65/85` | Poison Heal / Tough Claws *(HA: Sand Veil)* |
| 208 | Steelix | Black 2 | Steel/Ground | 530 (+20) | `80/95/200/55/70/30` | Sturdy / Heatproof *(HA: Rock Head)* |
| 209 | Snubbull | Black 2 | **Fairy/Fighting** *(was Normal)* | 340 (+40) | `66/90/56/46/46/36` | Intimidate / Strong Jaw *(HA: Quick Feet)* |
| 210 | Granbull | Black 2 | **Fairy/Fighting** *(was Normal)* | 515 (+65) | `98/128/85/60/75/69` | Intimidate / Strong Jaw *(HA: Quick Feet)* |
| 211 | Qwilfish | Black 2 | Water/Poison | 485 (+55) | `75/105/90/55/65/95` | Intimidate / Swift Swim *(HA: Toxic Debris)* |
| 211 | Qwilfish (Form 1) | Base Game | Dark/Poison | 460 (+20) | `72/102/90/55/55/86` | Intimidate / Swift Swim *(HA: Intimidate)* |
| 212 | Scizor | Black 2 | Bug/Steel | 500 | `70/130/100/55/80/65` | Technician / Tough Claws *(HA: Swarm)* |
| 213 | Shuckle | Black 2 | Bug/Rock | 505 | `20/10/230/10/230/5` | Sturdy / Contrary *(HA: Solid Rock)* |
| 214 | Heracross | Black 2 | Bug/Fighting | 515 (+15) | `82/128/78/40/95/92` | Guts / Moxie *(HA: Swarm)* |
| 215 | Sneasel | Black 2 | Dark/Ice | 430 | `55/95/55/35/75/115` | Technician / Tough Claws *(HA: Infiltrator)* |
| 215 | Sneasel (Form 1) | Base Game | Fighting/Poison | 450 (+20) | `60/100/55/35/80/120` | Unburden / Poison Touch *(HA: Pickpocket)* |
| 216 | Teddiursa | Black 2 | **Ground/Normal** *(was Normal)* | 370 (+40) | `66/90/56/56/56/46` | Pickup / Quick Feet *(HA: Honey Gather)* |
| 217 | Ursaring | Black 2 | **Ground/Normal** *(was Normal)* | 500 | `90/130/75/75/75/55` | Guts / Quick Feet *(HA: Unnerve)* |
| 218 | Slugma | Black 2 | **Fire/Rock** *(was Fire)* | 310 (+60) | `50/50/50/80/50/30` | Simple / Solid Rock *(HA: Magma Armor)* |
| 219 | Magcargo | Black 2 | Fire/Rock | 495 (+85) | `75/50/135/105/95/35` | Simple / Solid Rock *(HA: Magma Armor)* |
| 220 | Swinub | Black 2 | Ice/Ground | 310 (+60) | `65/65/50/40/40/50` | Thick Fat / Slush Rush *(HA: Snow Cloak)* |
| 221 | Piloswine | Black 2 | Ice/Ground | 450 | `100/100/80/60/60/50` | Thick Fat / Slush Rush *(HA: Snow Cloak)* |
| 222 | Corsola | Black 2 | Water/Rock | 470 (+90) | `85/55/105/80/105/40` | Natural Cure / Regenerator *(HA: Hustle)* |
| 222 | Corsola (Form 1) | Base Game | Ghost | 435 (+25) | `65/60/105/70/105/30` | Regenerator / Perish Body *(HA: Cursed Body)* |
| 223 | Remoraid | Black 2 | Water | 340 (+40) | `41/75/41/71/41/71` | Sniper / Berserk *(HA: Mega Launcher)* |
| 224 | Octillery | Black 2 | **Water/Fire** *(was Water)* | 540 (+60) | `88/105/85/120/85/57` | Sniper / Berserk *(HA: Mega Launcher)* |
| 225 | Delibird | Black 2 | Ice/Flying | 450 (+120) | `65/88/55/88/55/99` | Refrigerate / Hustle *(HA: Vital Spirit)* |
| 226 | Mantine | Black 2 | Water/Flying | 510 (+45) | `90/40/75/92/140/73` | Water Absorb / Swift Swim *(HA: Drizzle)* |
| 227 | Skarmory | Black 2 | Steel/Flying | 485 (+20) | `70/85/140/40/75/75` | Sturdy / Mirror Armor *(HA: Weak Armor)* |
| 228 | Houndour | Black 2 | Dark/Fire | 370 (+40) | `51/66/36/90/56/71` | Flash Fire / Solar Power *(HA: Unnerve)* |
| 229 | Houndoom | Black 2 | Dark/Fire | 525 (+25) | `75/75/60/120/85/110` | Flash Fire / Competitive *(HA: Unnerve)* |
| 230 | Kingdra | Black 2 | Water/Dragon | 540 | `75/70/95/115/95/90` | Swift Swim / Sniper *(HA: Mega Launcher)* |
| 231 | Phanpy | Black 2 | Ground | 370 (+40) | `95/71/66/46/46/46` | Sturdy / Technician *(HA: Battle Armor)* |
| 232 | Donphan | Black 2 | Ground | 520 (+20) | `95/125/120/60/65/55` | Sturdy / Technician *(HA: Battle Armor)* |
| 233 | Porygon2 | Black 2 | **Normal/Electric** *(was Normal)* | 515 | `85/80/90/105/95/60` | Adaptability / Download *(HA: Analytic)* |
| 234 | Stantler | Black 2 | **Normal/Psychic** *(was Normal)* | 465 | `73/105/62/75/65/85` | Intimidate / Sap Sipper *(HA: Frisk)* |
| 235 | Smeargle | Black 2 | Normal | 250 | `55/20/35/20/45/75` | Technician / Prankster *(HA: Moody)* |
| 236 | Tyrogue | Black 2 | Fighting | 300 (+90) | `50/53/50/35/62/50` | Iron Fist / Technician *(HA: Inner Focus)* |
| 237 | Hitmontop | Black 2 | Fighting | 495 (+40) | `65/102/100/35/112/81` | Intimidate / Technician *(HA: No Guard)* |
| 238 | Smoochum | Black 2 | Ice/Psychic | 345 (+40) | `51/36/21/95/71/71` | Dry Skin / Refrigerate *(HA: Tinted Lens)* |
| 239 | Elekid | Black 2 | **Electric/Fighting** *(was Electric)* | 384 (+24) | `49/67/41/69/59/99` | Iron Fist / Motor Drive *(HA: Vital Spirit)* |
| 240 | Magby | Black 2 | Fire | 389 (+24) | `49/79/41/74/59/87` | Mega Launcher / Flame Body *(HA: Vital Spirit)* |
| 241 | Miltank | Black 2 | Normal | 515 (+25) | `100/90/108/40/75/102` | Thick Fat / Scrappy *(HA: Sap Sipper)* |
| 242 | Blissey | Black 2 | Normal | 540 | `255/10/10/75/135/55` | Natural Cure / Serene Grace *(HA: Friend Guard)* |
| 243 | Raikou | Black 2 | Electric | 580 | `90/85/75/115/100/115` | Volt Absorb / Inner Focus *(HA: Pressure)* |
| 244 | Entei | Black 2 | Fire | 580 | `115/115/85/90/75/100` | Flash Fire / Inner Focus *(HA: Pressure)* |
| 245 | Suicune | Black 2 | Water | 580 | `100/75/115/90/115/85` | Water Absorb / Inner Focus *(HA: Pressure)* |
| 246 | Larvitar | Black 2 | Rock/Ground | 340 (+40) | `56/74/56/51/56/47` | Sand Stream / Solid Rock *(HA: Unnerve)* |
| 247 | Pupitar | Black 2 | Rock/Ground | 410 | `70/84/70/65/70/51` | Sand Stream / Solid Rock *(HA: Unnerve)* |
| 248 | Tyranitar | Black 2 | Rock/Dark | 600 | `100/134/110/95/100/61` | Sand Stream / Solid Rock *(HA: Unnerve)* |
| 249 | Lugia | Black 2 | Psychic/Flying | 680 | `106/90/130/90/154/110` | Multiscale / Pressure *(HA: Aerilate)* |
| 250 | Ho-Oh | Black 2 | Fire/Flying | 680 | `106/130/90/110/154/90` | Regenerator / Pressure *(HA: Magic Guard)* |
| 251 | Celebi | Black 2 | Psychic/Grass | 600 | `100/100/100/100/100/100` | Natural Cure / Triage *(HA: Grassy Surge)* |
| 252 | Treecko | Black 2 | Grass | 310 | `40/45/35/65/55/70` | Unburden / Sharpness *(HA: Overgrow)* |
| 253 | Grovyle | Black 2 | **Grass/Dragon** *(was Grass)* | 405 | `50/65/45/85/65/95` | Unburden / Sharpness *(HA: Overgrow)* |
| 254 | Sceptile | Black 2 | **Grass/Dragon** *(was Grass)* | 540 (+10) | `70/85/65/115/85/120` | Sharpness / Unburden *(HA: Overgrow)* |
| 255 | Torchic | Black 2 | Fire | 310 | `45/60/40/70/50/45` | Speed Boost / Reckless *(HA: Blaze)* |
| 256 | Combusken | Black 2 | Fire/Fighting | 405 | `60/85/60/85/60/55` | Speed Boost / Reckless *(HA: Blaze)* |
| 257 | Blaziken | Black 2 | Fire/Fighting | 540 (+10) | `80/120/70/110/70/90` | Speed Boost / Reckless *(HA: Blaze)* |
| 258 | Mudkip | Black 2 | Water | 310 | `50/70/50/50/50/40` | Swift Swim / Sheer Force *(HA: Torrent)* |
| 259 | Marshtomp | Black 2 | Water/Ground | 405 | `70/85/70/60/70/50` | Swift Swim / Sheer Force *(HA: Torrent)* |
| 260 | Swampert | Black 2 | Water/Ground | 540 (+5) | `100/115/90/85/90/60` | Sheer Force / Water Absorb *(HA: Torrent)* |
| 261 | Poochyena | Black 2 | Dark | 310 (+90) | `50/70/50/45/45/50` | Intimidate / Strong Jaw *(HA: Moxie)* |
| 262 | Mightyena | Black 2 | **Dark/Ground** *(was Dark)* | 505 (+85) | `82/112/78/60/75/98` | Intimidate / Strong Jaw *(HA: Moxie)* |
| 263 | Zigzagoon | Black 2 | Normal | 300 (+60) | `48/40/51/40/51/70` | Quick Feet / Guts *(HA: Pickup)* |
| 263 | Zigzagoon (Form 1) | Base Game | Dark/Normal | 285 (+45) | `43/35/51/35/51/70` | Guts / Defiant *(HA: Quick Feet)* |
| 264 | Linoone | Black 2 | Normal | 470 (+50) | `80/90/70/50/70/110` | Quick Feet / Technician *(HA: Guts)* |
| 264 | Linoone (Form 1) | Base Game | Dark/Normal | 445 (+25) | `85/75/66/50/66/103` | Guts / Defiant *(HA: Quick Feet)* |
| 265 | Wurmple | Black 2 | Bug | 285 (+90) | `60/60/50/35/45/35` | Serene Grace / Tinted Lens *(HA: Swarm)* |
| 266 | Silcoon | Black 2 | Bug | 295 (+90) | `65/50/70/40/40/30` | Serene Grace / Tinted Lens *(HA: Swarm)* |
| 267 | Beautifly | Black 2 | Bug/Flying | 500 (+115) | `75/65/68/115/75/102` | Serene Grace / Tinted Lens *(HA: Swarm)* |
| 268 | Cascoon | Black 2 | Bug | 295 (+90) | `65/50/70/40/40/30` | Shield Dust / Compoundeyes *(HA: Tinted Lens)* |
| 269 | Dustox | Black 2 | Bug/Poison | 475 (+90) | `80/50/85/85/105/70` | Shield Dust / Compoundeyes *(HA: Tinted Lens)* |
| 270 | Lotad | Black 2 | Water/Grass | 310 (+90) | `55/45/45/55/65/45` | Swift Swim / Rain Dish *(HA: Dancer)* |
| 271 | Lombre | Black 2 | Water/Grass | 380 (+40) | `66/56/56/70/76/56` | Swift Swim / Rain Dish *(HA: Dancer)* |
| 272 | Ludicolo | Black 2 | Water/Grass | 515 (+35) | `85/70/75/102/105/78` | Swift Swim / Rain Dish *(HA: Dancer)* |
| 273 | Seedot | Black 2 | Grass | 310 (+90) | `64/55/56/45/45/45` | Chlorophyll / Wind Rider *(HA: Infiltrator)* |
| 274 | Nuzleaf | Black 2 | Grass/Dark | 380 (+40) | `76/80/46/66/46/66` | Chlorophyll / Wind Rider *(HA: Infiltrator)* |
| 275 | Shiftry | Black 2 | Grass/Dark | 520 (+40) | `90/110/65/95/65/95` | Chlorophyll / Wind Rider *(HA: Infiltrator)* |
| 276 | Taillow | Black 2 | Normal/Flying | 330 (+60) | `50/65/40/40/40/95` | Guts / Aerilate *(HA: Scrappy)* |
| 277 | Swellow | Black 2 | Normal/Flying | 495 (+65) | `65/95/65/85/55/130` | Guts / Aerilate *(HA: Scrappy)* |
| 278 | Wingull | Black 2 | Water/Flying | 330 (+60) | `55/40/40/65/40/90` | Drizzle / Rain Dish *(HA: Natural Cure)* |
| 279 | Pelipper | Black 2 | Water/Flying | 480 (+50) | `72/50/105/103/80/70` | Drizzle / Rain Dish *(HA: Natural Cure)* |
| 280 | Ralts | Black 2 | **Psychic/Fairy** *(was Psychic)* | 288 (+90) | `43/40/40/60/50/55` | Trace / Pixilate *(HA: Psychic Surge)* |
| 281 | Kirlia | Black 2 | **Psychic/Fairy** *(was Psychic)* | 338 (+60) | `48/55/45/65/65/60` | Trace / Pixilate *(HA: Psychic Surge)* |
| 282 | Gardevoir | Black 2 | **Psychic/Fairy** *(was Psychic)* | 535 (+17) | `72/65/68/128/115/87` | Trace / Synchronize *(HA: Psychic Surge)* |
| 283 | Surskit | Black 2 | Bug/Water | 329 (+60) | `50/40/42/60/62/75` | Intimidate / Swift Swim *(HA: Unnerve)* |
| 284 | Masquerain | Black 2 | **Bug/Water** *(was Bug/Flying)* | 500 (+86) | `75/55/70/110/90/100` | Intimidate / Swift Swim *(HA: Unnerve)* |
| 285 | Shroomish | Black 2 | Grass | 355 (+60) | `65/57/70/50/68/45` | Technician / Poison Heal *(HA: Effect Spore)* |
| 286 | Breloom | Black 2 | Grass/Fighting | 490 (+30) | `65/130/85/60/68/82` | Technician / Poison Heal *(HA: Effect Spore)* |
| 287 | Slakoth | Black 2 | Normal | 340 (+60) | `70/70/70/45/45/40` | Truant |
| 288 | Vigoroth | Black 2 | Normal | 440 | `80/80/80/55/55/90` | Vital Spirit / Defiant |
| 290 | Nincada | Black 2 | Bug/Ground | 286 (+20) | `31/65/90/30/30/40` | Speed Boost / Infiltrator *(HA: Compoundeyes)* |
| 291 | Ninjask | Black 2 | Bug/Flying | 482 (+26) | `65/102/50/50/55/160` | Speed Boost / Infiltrator *(HA: Compoundeyes)* |
| 293 | Whismur | Black 2 | Normal | 300 (+60) | `74/61/33/61/33/38` | Punk Rock / Scrappy *(HA: Soundproof)* |
| 294 | Loudred | Black 2 | Normal | 384 (+24) | `88/75/47/75/47/52` | Punk Rock / Scrappy *(HA: Soundproof)* |
| 295 | Exploud | Black 2 | Normal | 520 (+40) | `104/76/73/110/78/79` | Punk Rock / Scrappy *(HA: Soundproof)* |
| 296 | Makuhita | Black 2 | Fighting | 327 (+90) | `87/75/45/35/45/40` | Thick Fat / Guts *(HA: Sheer Force)* |
| 297 | Hariyama | Black 2 | **Fighting/Ground** *(was Fighting)* | 500 (+26) | `144/125/68/40/70/53` | Thick Fat / Guts *(HA: Sheer Force)* |
| 298 | Azurill | Black 2 | **Normal/Fairy** *(was Normal)* | 280 (+90) | `70/30/55/30/55/40` | Huge Power / Sap Sipper *(HA: Thick Fat)* |
| 299 | Nosepass | Black 2 | Rock | 399 (+24) | `34/49/139/49/94/34` | Sturdy / Levitate *(HA: Magnet Pull)* |
| 300 | Skitty | Black 2 | **Normal/Fairy** *(was Normal)* | 320 (+60) | `60/55/55/45/45/60` | Pixilate / Fur Coat *(HA: Wonder Skin)* |
| 301 | Delcatty | Black 2 | **Normal/Fairy** *(was Normal)* | 475 (+95) | `75/65/70/88/75/102` | Pixilate / Fur Coat *(HA: Wonder Skin)* |
| 302 | Sableye | Black 2 | Dark/Ghost | 490 (+110) | `75/88/98/72/95/62` | Prankster / Infiltrator *(HA: Frisk)* |
| 303 | Mawile | Black 2 | **Steel/Fairy** *(was Steel)* | 455 (+75) | `65/100/100/55/75/60` | Intimidate / Sheer Force *(HA: Hyper Cutter)* |
| 304 | Aron | Black 2 | **Steel** *(was Steel/Rock)* | 370 (+40) | `56/80/106/46/46/36` | Rock Head / Heavy Metal *(HA: Filter)* |
| 305 | Lairon | Black 2 | **Steel** *(was Steel/Rock)* | 430 | `60/90/140/50/50/40` | Rock Head / Heavy Metal *(HA: Filter)* |
| 306 | Aggron | Black 2 | **Steel** *(was Steel/Rock)* | 545 (+15) | `80/120/180/50/65/50` | Rock Head / Heavy Metal *(HA: Filter)* |
| 307 | Meditite | Black 2 | Fighting/Psychic | 340 (+60) | `40/50/65/50/65/70` | Pure Power *(HA: No Guard)* |
| 308 | Medicham | Black 2 | Fighting/Psychic | 435 (+25) | `65/65/78/60/78/89` | Pure Power *(HA: No Guard)* |
| 309 | Electrike | Black 2 | Electric | 355 (+60) | `50/55/50/75/50/75` | Lightningrod / Intimidate *(HA: Minus)* |
| 310 | Manectric | Black 2 | Electric | 500 (+25) | `70/65/65/115/70/115` | Lightningrod / Competitive *(HA: Minus)* |
| 311 | Plusle | Black 2 | **Electric/Fire** *(was Electric)* | 470 (+65) | `70/50/55/100/85/110` | Transistor / Lightningrod *(HA: Plus)* |
| 312 | Minun | Black 2 | **Electric/Ice** *(was Electric)* | 470 (+65) | `70/45/65/90/95/105` | Volt Absorb / Prankster *(HA: Galvanize)* |
| 313 | Volbeat | Black 2 | **Bug/Electric** *(was Bug)* | 490 (+90) | `80/90/80/55/90/95` | Prankster / Transistor *(HA: Swarm)* |
| 314 | Illumise | Black 2 | **Bug/Fairy** *(was Bug)* | 495 (+95) | `80/55/80/95/90/95` | Prankster / Tinted Lens *(HA: Oblivious)* |
| 315 | Roselia | Black 2 | Grass/Poison | 400 | `50/60/45/100/80/65` | Natural Cure / Technician *(HA: Merciless)* |
| 316 | Gulpin | Black 2 | Poison | 342 (+40) | `76/53/59/49/59/46` | Neutralizing Gas / Regenerator *(HA: Magic Guard)* |
| 317 | Swalot | Black 2 | Poison | 503 (+36) | `110/73/90/85/90/55` | Neutralizing Gas / Regenerator *(HA: Magic Guard)* |
| 318 | Carvanha | Black 2 | Water/Dark | 345 (+40) | `51/100/26/71/26/71` | Speed Boost / Strong Jaw *(HA: Rough Skin)* |
| 319 | Sharpedo | Black 2 | Water/Dark | 490 (+30) | `72/125/45/100/45/103` | Speed Boost / Rough Skin *(HA: Infiltrator)* |
| 320 | Wailmer | Black 2 | Water | 400 | `130/55/55/70/55/35` | Thick Fat / Multiscale *(HA: Water Veil)* |
| 321 | Wailord | Black 2 | Water | 500 | `170/55/70/105/65/35` | Thick Fat / Multiscale *(HA: Water Veil)* |
| 322 | Numel | Black 2 | Fire/Ground | 345 (+40) | `66/66/46/75/51/41` | Solid Rock / Earth Eater *(HA: Anger Point)* |
| 323 | Camerupt | Black 2 | Fire/Ground | 510 (+50) | `85/100/80/115/85/45` | Solid Rock / Earth Eater *(HA: Anger Point)* |
| 324 | Torkoal | Black 2 | Fire | 495 (+25) | `75/85/142/95/78/20` | Drought / Solid Rock *(HA: White Smoke)* |
| 325 | Spoink | Black 2 | **Psychic/Rock** *(was Psychic)* | 370 (+40) | `66/31/41/80/86/66` | Thick Fat / Berserk *(HA: Own Tempo)* |
| 326 | Grumpig | Black 2 | **Psychic/Rock** *(was Psychic)* | 510 (+40) | `90/45/75/105/115/80` | Thick Fat / Berserk *(HA: Own Tempo)* |
| 327 | Spinda | Black 2 | Normal | 495 (+135) | `85/112/78/45/78/97` | Contrary / Simple *(HA: Own Tempo)* |
| 328 | Trapinch | Black 2 | Ground | 350 (+60) | `55/110/55/55/55/20` | Levitate / Tinted Lens *(HA: Sand Stream)* |
| 329 | Vibrava | Black 2 | Ground/Dragon | 380 (+40) | `56/80/56/56/56/76` | Levitate / Tinted Lens *(HA: Sand Stream)* |
| 330 | Flygon | Black 2 | Ground/Dragon | 555 (+35) | `85/110/80/100/80/100` | Levitate / Tinted Lens *(HA: Sand Stream)* |
| 331 | Cacnea | Black 2 | **Grass/Dark** *(was Grass)* | 375 (+40) | `56/95/46/91/46/41` | Wind Rider / Water Absorb *(HA: Sand Rush)* |
| 332 | Cacturne | Black 2 | Grass/Dark | 510 (+35) | `80/120/65/115/65/65` | Wind Rider / Water Absorb *(HA: Sand Rush)* |
| 333 | Swablu | Black 2 | **Fairy/Flying** *(was Normal/Flying)* | 350 (+40) | `51/50/66/46/81/56` | Natural Cure / Fluffy *(HA: Cloud Nine)* |
| 334 | Altaria | Black 2 | **Fairy/Dragon** *(was Dragon/Flying)* | 550 (+60) | `85/78/95/100/108/84` | Natural Cure / Fluffy *(HA: Cloud Nine)* |
| 335 | Zangoose | Black 2 | **Normal/Fighting** *(was Normal)* | 525 (+67) | `84/125/72/60/72/112` | Toxic Boost / Tough Claws *(HA: Immunity)* |
| 336 | Seviper | Black 2 | **Poison/Dark** *(was Poison)* | 540 (+82) | `84/112/72/112/72/88` | Rivalry / Merciless *(HA: Shed Skin)* |
| 337 | Lunatone | Black 2 | **Rock/Fairy** *(was Rock/Psychic)* | 500 (+60) | `95/50/75/110/95/75` | Levitate / Analytic *(HA: Magic Guard)* |
| 338 | Solrock | Black 2 | **Rock/Fire** *(was Rock/Psychic)* | 500 (+60) | `95/110/95/50/75/75` | Levitate / Drought *(HA: Rock Head)* |
| 339 | Barboach | Black 2 | Water/Ground | 348 (+60) | `65/69/53/50/51/60` | Water Absorb / Simple *(HA: Hydration)* |
| 340 | Whiscash | Black 2 | Water/Ground | 505 (+37) | `115/108/88/50/84/60` | Water Absorb / Simple *(HA: Hydration)* |
| 341 | Corphish | Black 2 | Water | 348 (+40) | `49/90/71/56/41/41` | Adaptability / Tough Claws *(HA: Hyper Cutter)* |
| 342 | Crawdaunt | Black 2 | Water/Dark | 495 (+27) | `68/125/88/90/60/64` | Adaptability / Tough Claws *(HA: Hyper Cutter)* |
| 343 | Baltoy | Black 2 | Ground/Psychic | 340 (+40) | `46/50/61/46/76/61` | Levitate / Purifying Salt *(HA: Levitate)* |
| 344 | Claydol | Black 2 | Ground/Psychic | 535 (+35) | `75/70/110/85/120/75` | Levitate / Purifying Salt *(HA: Levitate)* |
| 345 | Lileep | Black 2 | Rock/Grass | 379 (+24) | `70/45/81/65/91/27` | Storm Drain / Regenerator *(HA: Suction Cups)* |
| 346 | Cradily | Black 2 | Rock/Grass | 530 (+35) | `95/81/105/90/115/44` | Storm Drain / Regenerator *(HA: Suction Cups)* |
| 347 | Anorith | Black 2 | Rock/Bug | 379 (+24) | `49/99/54/44/54/79` | Tough Claws / Swift Swim *(HA: Battle Armor)* |
| 348 | Armaldo | Black 2 | Rock/Bug | 520 (+25) | `85/125/105/55/85/65` | Tough Claws / Swift Swim *(HA: Battle Armor)* |
| 349 | Feebas | Black 2 | **Water/Fairy** *(was Water)* | 290 (+90) | `35/30/35/39/70/81` | Marvel Scale / Competitive *(HA: Cute Charm)* |
| 350 | Milotic | Black 2 | **Water/Fairy** *(was Water)* | 540 | `95/55/79/105/125/81` | Marvel Scale / Competitive *(HA: Cute Charm)* |
| 351 | Castform | Black 2 | Normal | 535 (+115) | `85/75/85/110/85/95` | Forecast *(HA: Forecast)* |
| 351 | Castform (Form 1) | Black 2 | Fire | 535 (+115) | `85/75/85/110/85/95` | Forecast / Drought *(HA: Solar Power)* |
| 351 | Castform (Form 2) | Black 2 | Water | 535 (+115) | `85/75/85/110/85/95` | Forecast / Drizzle *(HA: Swift Swim)* |
| 351 | Castform (Form 3) | Black 2 | Ice | 535 (+115) | `85/75/85/110/85/95` | Forecast / Snow Warning *(HA: Slush Rush)* |
| 352 | Kecleon | Black 2 | Normal | 490 (+50) | `75/100/75/70/120/50` | Protean / Tough Claws *(HA: Color Change)* |
| 353 | Shuppet | Black 2 | **Ghost/Normal** *(was Ghost)* | 355 (+60) | `54/85/45/73/43/55` | Prankster / Tough Claws *(HA: Insomnia)* |
| 354 | Banette | Black 2 | **Ghost/Normal** *(was Ghost)* | 535 (+80) | `78/128/78/85/78/88` | Cursed Body / Tough Claws *(HA: Insomnia)* |
| 355 | Duskull | Black 2 | Ghost | 355 (+60) | `30/50/105/40/105/25` | Iron Fist / Purifying Salt *(HA: Pressure)* |
| 356 | Dusclops | Black 2 | Ghost | 455 | `40/75/130/55/130/25` | Iron Fist / Purifying Salt *(HA: Pressure)* |
| 357 | Tropius | Black 2 | **Grass/Dragon** *(was Grass/Flying)* | 515 (+55) | `104/80/90/94/90/57` | Chlorophyll / Wind Rider *(HA: Harvest)* |
| 358 | Chimecho | Black 2 | **Psychic/Steel** *(was Psychic)* | 530 (+105) | `88/50/92/115/105/80` | Levitate / Magic Bounce *(HA: Soundproof)* |
| 359 | Absol | Black 2 | **Dark/Fairy** *(was Dark)* | 500 (+35) | `70/130/65/65/65/105` | Sharpness / Super Luck *(HA: Justified)* |
| 360 | Wynaut | Black 2 | Psychic | 320 (+60) | `105/33/58/33/58/33` | Shadow Tag *(HA: Telepathy)* |
| 361 | Snorunt | Black 2 | Ice | 340 (+40) | `56/60/56/56/56/56` | Refrigerate / Slush Rush *(HA: Levitate)* |
| 362 | Glalie | Black 2 | **Ice/Rock** *(was Ice)* | 525 (+45) | `85/115/85/65/75/100` | Slush Rush / Levitate *(HA: Ice Body)* |
| 363 | Spheal | Black 2 | Ice/Water | 350 (+60) | `80/50/60/65/60/35` | Thick Fat / Slush Rush *(HA: Fur Coat)* |
| 364 | Sealeo | Black 2 | Ice/Water | 410 | `90/60/70/75/70/45` | Thick Fat / Slush Rush *(HA: Fur Coat)* |
| 365 | Walrein | Black 2 | Ice/Water | 545 (+15) | `115/75/95/100/95/65` | Thick Fat / Slush Rush *(HA: Fur Coat)* |
| 366 | Clamperl | Black 2 | Water | 385 (+40) | `41/70/91/84/61/38` | Strong Jaw / Swift Swim *(HA: Moxie)* |
| 367 | Huntail | Black 2 | **Water/Dark** *(was Water)* | 515 (+30) | `65/112/108/94/75/61` | Strong Jaw / Swift Swim *(HA: Moxie)* |
| 368 | Gorebyss | Black 2 | **Water/Ice** *(was Water)* | 515 (+30) | `65/84/105/120/80/61` | Swift Swim / Dazzling *(HA: Hydration)* |
| 369 | Relicanth | Black 2 | Water/Rock | 520 (+35) | `105/105/130/45/70/65` | Rock Head / Swift Swim *(HA: Sturdy)* |
| 370 | Luvdisc | Black 2 | **Water/Fairy** *(was Water)* | 445 (+115) | `70/30/68/95/77/105` | Swift Swim / Soul-Heart *(HA: Hydration)* |
| 371 | Bagon | Black 2 | Dragon | 340 (+40) | `51/85/72/46/36/50` | Intimidate / Moxie *(HA: Aerilate)* |
| 372 | Shelgon | Black 2 | Dragon | 420 | `65/95/100/60/50/50` | Intimidate / Moxie *(HA: Aerilate)* |
| 373 | Salamence | Black 2 | Dragon/Flying | 600 | `95/135/80/110/80/100` | Intimidate / Moxie *(HA: Rock Head)* |
| 374 | Beldum | Black 2 | Steel/Psychic | 340 (+40) | `46/65/86/41/66/36` | Clear Body / Light Metal *(HA: Analytic)* |
| 375 | Metang | Black 2 | Steel/Psychic | 420 | `60/75/100/55/80/50` | Clear Body / Light Metal *(HA: Analytic)* |
| 376 | Metagross | Black 2 | Steel/Psychic | 600 | `80/135/130/95/90/70` | Clear Body / Light Metal *(HA: Analytic)* |
| 377 | Regirock | Black 2 | Rock | 580 | `80/100/200/50/100/50` | Solid Rock / Sturdy *(HA: Clear Body)* |
| 378 | Regice | Black 2 | Ice | 580 | `80/50/100/100/200/50` | Snow Warning / Clear Body *(HA: Filter)* |
| 379 | Registeel | Black 2 | Steel | 580 | `80/75/150/75/150/50` | Filter / Clear Body *(HA: Light Metal)* |
| 380 | Latias | Black 2 | Dragon/Psychic | 600 | `80/80/90/110/130/110` | Levitate / Serene Grace *(HA: Magic Guard)* |
| 381 | Latios | Black 2 | Dragon/Psychic | 600 | `80/90/80/130/110/110` | Levitate / Tinted Lens *(HA: Serene Grace)* |
| 385 | Jirachi | Black 2 | **Steel/Fairy** *(was Steel/Psychic)* | 600 | `100/100/100/100/100/100` | Serene Grace |
| 386 | Deoxys (Form 1) | Black 2 | Psychic | 600 | `50/180/20/180/20/150` | Mold Breaker / Pressure *(HA: No Guard)* |
| 386 | Deoxys (Form 2) | Black 2 | Psychic | 600 | `50/70/160/70/160/90` | Regenerator / Pressure *(HA: Filter)* |
| 386 | Deoxys (Form 3) | Black 2 | Psychic | 600 | `50/95/90/95/90/180` | Infiltrator / Pressure *(HA: Speed Boost)* |
| 387 | Turtwig | Black 2 | Grass | 318 | `55/68/64/45/55/31` | Bulletproof / Rock Head *(HA: Overgrow)* |
| 388 | Grotle | Black 2 | Grass | 405 | `75/89/85/55/65/36` | Bulletproof / Rock Head *(HA: Overgrow)* |
| 389 | Torterra | Black 2 | Grass/Ground | 540 (+15) | `100/115/110/65/90/60` | Bulletproof / Rock Head *(HA: Shell Armor)* |
| 390 | Chimchar | Black 2 | Fire | 309 | `44/58/44/58/44/61` | Iron Fist / Technician *(HA: Blaze)* |
| 391 | Monferno | Black 2 | Fire/Fighting | 405 | `64/78/52/78/52/81` | Iron Fist / Technician *(HA: Blaze)* |
| 392 | Infernape | Black 2 | Fire/Fighting | 545 (+11) | `76/108/71/108/71/111` | Iron Fist / Technician *(HA: Blaze)* |
| 393 | Piplup | Black 2 | Water | 314 | `53/51/53/61/56/40` | Competitive / Defiant *(HA: Torrent)* |
| 394 | Prinplup | Black 2 | Water | 405 | `64/66/68/81/76/50` | Competitive / Defiant *(HA: Torrent)* |
| 395 | Empoleon | Black 2 | Water/Steel | 540 (+10) | `88/76/92/115/105/64` | Competitive / Slush Rush *(HA: Torrent)* |
| 396 | Starly | Black 2 | Normal/Flying | 305 (+60) | `50/65/40/40/40/70` | Intimidate / Reckless *(HA: Defiant)* |
| 397 | Staravia | Black 2 | Normal/Flying | 380 (+40) | `61/85/56/46/46/86` | Intimidate / Reckless *(HA: Defiant)* |
| 398 | Staraptor | Black 2 | **Fighting/Flying** *(was Normal/Flying)* | 510 (+35) | `90/125/72/50/65/108` | Intimidate / Reckless *(HA: Defiant)* |
| 399 | Bidoof | Black 2 | Normal | 310 (+60) | `69/55/50/45/50/41` | Simple / Unaware *(HA: Moody)* |
| 400 | Bibarel | Black 2 | Normal/Water | 470 (+60) | `85/95/75/60/75/80` | Simple / Unaware *(HA: Moody)* |
| 401 | Kricketot | Black 2 | Bug | 284 (+90) | `52/40/56/40/56/40` | Technician / Soundproof *(HA: Swarm)* |
| 402 | Kricketune | Black 2 | Bug | 505 (+121) | `88/120/75/50/75/97` | Technician / Soundproof *(HA: Swarm)* |
| 403 | Shinx | Black 2 | **Electric/Dark** *(was Electric)* | 323 (+60) | `55/75/44/50/44/55` | Intimidate / Strong Jaw *(HA: Guts)* |
| 404 | Luxio | Black 2 | **Electric/Dark** *(was Electric)* | 387 (+24) | `64/89/53/64/53/64` | Intimidate / Strong Jaw *(HA: Guts)* |
| 405 | Luxray | Black 2 | **Electric/Dark** *(was Electric)* | 535 (+12) | `80/125/79/75/79/97` | Intimidate / Strong Jaw *(HA: Guts)* |
| 406 | Budew | Black 2 | Grass/Poison | 340 (+60) | `50/40/45/60/80/65` | Natural Cure / Technician *(HA: Merciless)* |
| 407 | Roserade | Black 2 | Grass/Poison | 530 (+25) | `65/70/68/128/105/94` | Natural Cure / Technician *(HA: Merciless)* |
| 408 | Cranidos | Black 2 | **Rock/Dragon** *(was Rock)* | 374 (+24) | `71/129/44/34/34/62` | Mold Breaker / Rock Head *(HA: Sheer Force)* |
| 409 | Rampardos | Black 2 | **Rock/Dragon** *(was Rock)* | 515 (+20) | `97/165/60/55/60/78` | Mold Breaker / Rock Head *(HA: Sheer Force)* |
| 410 | Shieldon | Black 2 | Rock/Steel | 374 (+24) | `34/46/124/46/94/30` | Bulletproof / Sturdy *(HA: Soundproof)* |
| 411 | Bastiodon | Black 2 | Rock/Steel | 520 (+25) | `75/62/168/47/138/30` | Bulletproof / Sturdy *(HA: Heavy Metal)* |
| 412 | Burmy | Black 2 | Bug | 314 (+90) | `55/44/60/45/65/45` | Overcoat / Grassy Surge *(HA: Filter)* |
| 413 | Wormadam | Black 2 | Bug/Grass | 485 (+61) | `75/60/95/95/115/45` | Overcoat / Grassy Surge *(HA: Filter)* |
| 413 | Wormadam (Form 1) | Black 2 | Bug/Ground | 490 (+66) | `78/95/115/59/95/48` | Overcoat / Sand Force *(HA: Filter)* |
| 413 | Wormadam (Form 2) | Black 2 | Bug/Steel | 490 (+66) | `78/75/108/75/108/46` | Overcoat / Filter *(HA: Sturdy)* |
| 414 | Mothim | Black 2 | Bug/Flying | 485 (+61) | `75/54/60/125/70/101` | Tinted Lens / Compoundeyes *(HA: Swarm)* |
| 415 | Combee | Black 2 | **Bug/Poison** *(was Bug/Flying)* | 304 (+60) | `40/40/52/40/52/80` | Queenly Majesty / Stamina *(HA: Pressure)* |
| 416 | Vespiquen | Black 2 | **Bug/Poison** *(was Bug/Flying)* | 534 (+60) | `80/90/112/90/112/50` | Queenly Majesty / Stamina *(HA: Pressure)* |
| 417 | Pachirisu | Black 2 | Electric | 490 (+85) | `75/50/85/75/100/105` | Volt Absorb / Fur Coat *(HA: Prankster)* |
| 418 | Buizel | Black 2 | Water | 370 (+40) | `61/75/41/66/36/91` | Swift Swim / Technician *(HA: Water Veil)* |
| 419 | Floatzel | Black 2 | Water | 510 (+15) | `85/110/60/75/60/120` | Swift Swim / Technician *(HA: Water Veil)* |
| 420 | Cherubi | Black 2 | **Grass/Fire** *(was Grass)* | 335 (+60) | `55/45/55/72/63/45` | Flower Gift *(HA: Chlorophyll)* |
| 421 | Cherrim | Black 2 | **Grass/Fire** *(was Grass)* | 505 (+55) | `75/75/75/100/85/95` | Flower Gift *(HA: Chlorophyll)* |
| 422 | Shellos | Black 2 | Water | 365 (+40) | `82/54/54/67/68/40` | Storm Drain / Regenerator *(HA: Sand Force)* |
| 423 | Gastrodon | Black 2 | Water/Ground | 500 (+25) | `115/60/82/108/94/41` | Storm Drain / Regenerator *(HA: Sand Force)* |
| 424 | Ambipom | Black 2 | Normal | 505 (+23) | `78/108/70/60/70/119` | Technician / Skill Link *(HA: Pickup)* |
| 425 | Drifloon | Black 2 | Ghost/Flying | 388 (+40) | `96/56/40/70/50/76` | Unburden / Aftermath *(HA: Flare Boost)* |
| 426 | Drifblim | Black 2 | Ghost/Flying | 520 (+22) | `150/65/54/100/64/87` | Unburden / Wind Rider *(HA: Flare Boost)* |
| 427 | Buneary | Black 2 | Normal | 374 (+24) | `59/70/48/48/60/89` | Scrappy / Reckless *(HA: Limber)* |
| 428 | Lopunny | Black 2 | **Normal/Fighting** *(was Normal)* | 510 (+30) | `75/95/84/54/96/106` | Reckless / Technician *(HA: Limber)* |
| 429 | Mismagius | Black 2 | **Ghost/Fairy** *(was Ghost)* | 525 (+30) | `70/55/65/115/110/110` | Levitate / Misty Surge *(HA: Infiltrator)* |
| 430 | Honchkrow | Black 2 | Dark/Flying | 530 (+25) | `102/128/58/105/58/79` | Moxie / Super Luck *(HA: Prankster)* |
| 431 | Glameow | Black 2 | Normal | 350 (+40) | `55/65/48/48/43/91` | Thick Fat / Defiant *(HA: Own Tempo)* |
| 432 | Purugly | Black 2 | Normal | 490 (+38) | `80/97/69/64/64/116` | Thick Fat / Defiant *(HA: Own Tempo)* |
| 433 | Chingling | Black 2 | **Psychic/Steel** *(was Psychic)* | 345 (+60) | `55/40/60/75/60/55` | Levitate / Magic Bounce *(HA: Soundproof)* |
| 434 | Stunky | Black 2 | Poison/Dark | 369 (+40) | `69/73/53/47/47/80` | Neutralizing Gas / Aftermath *(HA: Stench)* |
| 435 | Skuntank | Black 2 | Poison/Dark | 505 (+26) | `103/103/72/71/68/88` | Neutralizing Gas / Aftermath *(HA: Stench)* |
| 436 | Bronzor | Black 2 | Steel/Psychic | 340 (+40) | `63/34/92/30/92/29` | Levitate / Heatproof *(HA: Heavy Metal)* |
| 437 | Bronzong | Black 2 | Steel/Psychic | 520 (+20) | `72/92/120/82/120/34` | Levitate / Heatproof *(HA: Heavy Metal)* |
| 438 | Bonsly | Black 2 | Rock | 350 (+60) | `60/90/105/20/55/20` | Sturdy / Rock Head *(HA: Rattled)* |
| 439 | Mime Jr. | Black 2 | **Psychic/Fairy** *(was Psychic)* | 350 (+40) | `26/31/51/80/96/66` | Filter / Technician *(HA: Soundproof)* |
| 440 | Happiny | Black 2 | Normal | 310 (+90) | `145/5/5/30/80/45` | Natural Cure / Serene Grace *(HA: Friend Guard)* |
| 441 | Chatot | Black 2 | Normal/Flying | 485 (+74) | `85/65/65/105/60/105` | Punk Rock / Scrappy *(HA: Tangled Feet)* |
| 442 | Spiritomb | Black 2 | Ghost/Dark | 515 (+30) | `65/95/110/95/110/40` | Intimidate / Infiltrator *(HA: Pressure)* |
| 443 | Gible | Black 2 | Dragon/Ground | 340 (+40) | `64/80/51/46/51/48` | Rough Skin / Sand Force *(HA: Sand Veil)* |
| 444 | Gabite | Black 2 | Dragon/Ground | 410 | `68/90/65/50/55/82` | Rough Skin / Sand Force *(HA: Sand Veil)* |
| 445 | Garchomp | Black 2 | Dragon/Ground | 600 | `108/130/95/80/85/102` | Rough Skin / Sand Force *(HA: Sand Veil)* |
| 446 | Munchlax | Black 2 | Normal | 414 (+24) | `139/89/44/44/89/9` | Thick Fat / Immunity *(HA: Gluttony)* |
| 447 | Riolu | Black 2 | Fighting | 345 (+60) | `50/80/50/45/50/70` | Adaptability / Justified *(HA: Inner Focus)* |
| 448 | Lucario | Black 2 | Fighting/Steel | 540 (+15) | `72/115/70/118/70/95` | Inner Focus / Mega Launcher *(HA: Justified)* |
| 449 | Hippopotas | Black 2 | Ground | 370 (+40) | `74/82/84/44/48/38` | Sand Stream / Sand Force *(HA: Solid Rock)* |
| 450 | Hippowdon | Black 2 | Ground | 525 | `108/112/118/68/72/47` | Sand Stream / Sand Force *(HA: Solid Rock)* |
| 451 | Skorupi | Black 2 | Poison/Bug | 370 (+40) | `46/60/96/36/61/71` | Sniper / Tough Claws *(HA: Battle Armor)* |
| 452 | Drapion | Black 2 | Poison/Dark | 520 (+20) | `75/105/110/55/80/95` | Sniper / Tough Claws *(HA: Battle Armor)* |
| 453 | Croagunk | Black 2 | Poison/Fighting | 340 (+40) | `54/71/46/67/46/56` | Dry Skin / Tough Claws *(HA: Poison Touch)* |
| 454 | Toxicroak | Black 2 | Poison/Fighting | 515 (+25) | `85/112/70/86/70/92` | Dry Skin / Tough Claws *(HA: Poison Touch)* |
| 455 | Carnivine | Black 2 | **Grass/Dark** *(was Grass)* | 500 (+46) | `88/114/90/80/82/46` | Levitate / Strong Jaw *(HA: Harvest)* |
| 456 | Finneon | Black 2 | Water | 370 (+40) | `55/59/62/55/67/72` | Swift Swim / Storm Drain *(HA: Dazzling)* |
| 457 | Lumineon | Black 2 | **Water/Fairy** *(was Water)* | 515 (+55) | `84/64/84/98/90/95` | Swift Swim / Storm Drain *(HA: Dazzling)* |
| 458 | Mantyke | Black 2 | Water/Flying | 385 (+40) | `51/26/56/70/126/56` | Water Absorb / Swift Swim *(HA: Drizzle)* |
| 459 | Snover | Black 2 | Grass/Ice | 374 (+40) | `66/72/56/68/66/46` | Snow Warning / Slush Rush *(HA: Soundproof)* |
| 460 | Abomasnow | Black 2 | Grass/Ice | 530 (+36) | `95/102/80/102/90/61` | Snow Warning / Slush Rush *(HA: Soundproof)* |
| 461 | Weavile | Black 2 | Dark/Ice | 520 (+10) | `72/122/68/45/88/125` | Technician / Tough Claws *(HA: Infiltrator)* |
| 462 | Magnezone | Black 2 | Electric/Steel | 535 | `70/70/115/130/90/60` | Magnet Pull / Analytic *(HA: Sturdy)* |
| 463 | Lickilicky | Black 2 | Normal | 545 (+30) | `115/95/100/85/100/50` | Unaware / Cloud Nine *(HA: Thick Fat)* |
| 464 | Rhyperior | Black 2 | Ground/Rock | 535 | `115/140/130/55/55/40` | Solid Rock / Reckless *(HA: Lightningrod)* |
| 465 | Tangrowth | Black 2 | Grass | 535 | `100/100/125/110/50/50` | Regenerator / Chlorophyll *(HA: Thick Fat)* |
| 466 | Electivire | Black 2 | **Electric/Fighting** *(was Electric)* | 545 (+5) | `75/128/70/85/85/102` | Iron Fist / Motor Drive *(HA: Vital Spirit)* |
| 467 | Magmortar | Black 2 | Fire | 545 (+5) | `75/80/72/130/95/93` | Mega Launcher / Flame Body *(HA: Vital Spirit)* |
| 468 | Togekiss | Black 2 | **Fairy/Flying** *(was Normal/Flying)* | 545 | `85/50/95/120/115/80` | Serene Grace / Super Luck *(HA: Friend Guard)* |
| 469 | Yanmega | Black 2 | **Bug/Dragon** *(was Bug/Flying)* | 525 (+10) | `86/76/86/120/60/97` | Speed Boost / Tinted Lens *(HA: Compoundeyes)* |
| 470 | Leafeon | Black 2 | Grass | 540 (+15) | `70/115/130/55/70/100` | Chlorophyll / Sharpness *(HA: Sap Sipper)* |
| 471 | Glaceon | Black 2 | Ice | 545 (+20) | `75/60/110/130/95/75` | Slush Rush / Ice Scales *(HA: Ice Body)* |
| 472 | Gliscor | Black 2 | Ground/Flying | 525 (+15) | `78/100/125/45/80/97` | Poison Heal / Tough Claws *(HA: Sand Veil)* |
| 473 | Mamoswine | Black 2 | Ice/Ground | 530 | `110/130/80/70/60/80` | Thick Fat / Slush Rush *(HA: Snow Cloak)* |
| 474 | Porygon-Z | Black 2 | **Normal/Electric** *(was Normal)* | 535 | `85/80/70/135/75/90` | Adaptability / Download *(HA: Analytic)* |
| 475 | Gallade | Black 2 | Psychic/Fighting | 535 (+17) | `72/128/68/65/115/87` | Sharpness / Justified *(HA: Inner Focus)* |
| 476 | Probopass | Black 2 | **Rock/Electric** *(was Rock/Steel)* | 545 (+20) | `70/55/145/85/150/40` | Sturdy / Levitate *(HA: Magnet Pull)* |
| 477 | Dusknoir | Black 2 | **Ghost/Fighting** *(was Ghost)* | 545 (+20) | `65/110/135/55/135/45` | Iron Fist / Purifying Salt *(HA: Pressure)* |
| 478 | Froslass | Black 2 | Ice/Ghost | 505 (+25) | `75/70/70/100/75/115` | Infiltrator / Cursed Body *(HA: Snow Cloak)* |
| 479 | Rotom | Black 2 | Electric/Ghost | 485 (+45) | `60/50/85/105/85/100` | Levitate *(HA: Prankster)* |
| 479 | Rotom (Form 1) | Black 2 | Electric/Fire | 535 (+15) | `58/65/107/110/107/88` | Levitate *(HA: Flash Fire)* |
| 479 | Rotom (Form 2) | Black 2 | Electric/Water | 535 (+15) | `58/65/107/110/107/88` | Levitate *(HA: Water Absorb)* |
| 479 | Rotom (Form 3) | Black 2 | Electric/Ice | 535 (+15) | `58/65/107/110/107/88` | Levitate *(HA: Snow Warning)* |
| 479 | Rotom (Form 4) | Black 2 | Electric/Flying | 535 (+15) | `58/65/107/110/107/88` | Motor Drive / Aerilate *(HA: Levitate)* |
| 479 | Rotom (Form 5) | Black 2 | Electric/Grass | 535 (+15) | `58/65/107/110/107/88` | Levitate *(HA: Grassy Surge)* |
| 480 | Uxie | Black 2 | **Psychic/Fairy** *(was Psychic)* | 580 | `75/75/130/75/130/95` | Levitate / Magic Bounce *(HA: Synchronize)* |
| 481 | Mesprit | Black 2 | **Psychic/Fairy** *(was Psychic)* | 580 | `80/105/105/105/105/80` | Levitate / Psychic Surge *(HA: Synchronize)* |
| 482 | Azelf | Black 2 | **Psychic/Fairy** *(was Psychic)* | 580 | `75/125/70/125/70/115` | Levitate / Mold Breaker *(HA: Adaptability)* |
| 483 | Dialga | Black 2 | Steel/Dragon | 680 | `100/120/120/150/100/90` | Filter / Telepathy *(HA: Pressure)* |
| 483 | Dialga (Form 1) | Base Game | Steel/Dragon | 680 | `100/100/120/150/120/90` | Telepathy / Filter *(HA: Pressure)* |
| 484 | Palkia | Black 2 | Water/Dragon | 680 | `90/120/100/150/120/100` | Super Luck / Telepathy *(HA: Pressure)* |
| 484 | Palkia (Form 1) | Base Game | Water/Dragon | 680 | `90/100/100/150/120/120` | Telepathy / Regenerator *(HA: Pressure)* |
| 485 | Heatran | Black 2 | Fire/Steel | 600 | `91/90/106/130/106/77` | Flash Fire / Flame Body *(HA: Filter)* |
| 486 | Regigigas | Black 2 | Normal | 650 (-20) | `110/140/110/80/110/100` | Clear Body / Mold Breaker *(HA: Slow Start)* |
| 488 | Cresselia | Black 2 | **Psychic/Fairy** *(was Psychic)* | 580 (-20) | `120/70/110/75/120/85` | Levitate / Natural Cure *(HA: Magic Bounce)* |
| 489 | Phione | Black 2 | Water | 550 (+70) | `90/90/90/95/95/90` | Hydration / Drizzle *(HA: Natural Cure)* |
| 490 | Manaphy | Black 2 | Water | 600 | `100/100/100/100/100/100` | Hydration / Drizzle *(HA: Regenerator)* |
| 492 | Shaymin | Black 2 | Grass | 600 | `100/100/100/100/100/100` | Natural Cure / Serene Grace *(HA: Regenerator)* |
| 495 | Snivy | Black 2 | Grass | 308 | `45/45/55/45/55/63` | Adaptability / Contrary *(HA: Overgrow)* |
| 496 | Servine | Black 2 | **Grass/Dragon** *(was Grass)* | 413 | `60/60/75/60/75/83` | Adaptability / Contrary *(HA: Overgrow)* |
| 497 | Serperior | Black 2 | **Grass/Dragon** *(was Grass)* | 540 (+12) | `75/65/95/95/95/115` | Adaptability / Contrary *(HA: Overgrow)* |
| 498 | Tepig | Black 2 | Fire | 308 | `65/63/45/45/45/45` | Intimidate / Rock Head *(HA: Reckless)* |
| 499 | Pignite | Black 2 | **Fire/Ground** *(was Fire/Fighting)* | 418 | `90/93/55/70/55/55` | Intimidate / Rock Head *(HA: Reckless)* |
| 500 | Emboar | Black 2 | **Fire/Ground** *(was Fire/Fighting)* | 540 (+12) | `110/128/75/80/75/72` | Intimidate / Rock Head *(HA: Blaze)* |
| 501 | Oshawott | Black 2 | Water | 308 | `55/55/45/63/45/45` | Sharpness / Regenerator *(HA: Torrent)* |
| 502 | Dewott | Black 2 | **Water/Fighting** *(was Water)* | 413 | `75/75/60/83/60/60` | Sharpness / Regenerator *(HA: Torrent)* |
| 503 | Samurott | Black 2 | **Water/Fighting** *(was Water)* | 540 (+12) | `95/115/85/85/75/85` | Sharpness / Regenerator *(HA: Torrent)* |
| 503 | Samurott (Form 1) | Base Game | Water/Dark | 545 (+17) | `92/115/82/100/70/86` | Sharpness / Regenerator *(HA: Torrent)* |
| 504 | Patrat | Black 2 | Normal | 315 (+60) | `55/68/49/42/49/52` | Analytic / Stakeout *(HA: Frisk)* |
| 505 | Watchog | Black 2 | **Normal/Electric** *(was Normal)* | 465 (+45) | `75/108/72/42/72/96` | Analytic / Stakeout *(HA: Frisk)* |
| 506 | Lillipup | Black 2 | Normal | 335 (+60) | `56/70/55/35/55/64` | Intimidate / Sand Rush *(HA: Scrappy)* |
| 507 | Herdier | Black 2 | Normal | 394 (+24) | `69/84/69/39/69/64` | Intimidate / Sand Rush *(HA: Scrappy)* |
| 508 | Stoutland | Black 2 | Normal | 520 (+30) | `90/115/95/45/90/85` | Intimidate / Sand Rush *(HA: Scrappy)* |
| 509 | Purrloin | Black 2 | Dark | 341 (+60) | `51/60/47/60/47/76` | Prankster / Unburden *(HA: Stakeout)* |
| 510 | Liepard | Black 2 | Dark | 486 (+40) | `70/98/55/98/55/110` | Prankster / Unburden *(HA: Stakeout)* |
| 511 | Pansage | Black 2 | Grass | 356 (+40) | `56/63/54/59/54/70` | Tough Claws / Technician *(HA: Sap Sipper)* |
| 512 | Simisage | Black 2 | Grass | 510 (+12) | `75/110/63/92/63/107` | Tough Claws / Technician *(HA: Sap Sipper)* |
| 513 | Pansear | Black 2 | Fire | 356 (+40) | `56/63/54/59/54/70` | Solar Power / Sheer Force *(HA: Flash Fire)* |
| 514 | Simisear | Black 2 | Fire | 510 (+12) | `75/92/63/110/63/107` | Solar Power / Sheer Force *(HA: Flash Fire)* |
| 515 | Panpour | Black 2 | Water | 356 (+40) | `56/63/54/59/54/70` | Competitive / Swift Swim *(HA: Water Absorb)* |
| 516 | Simipour | Black 2 | Water | 510 (+12) | `75/92/63/110/63/107` | Competitive / Swift Swim *(HA: Water Absorb)* |
| 517 | Munna | Black 2 | **Psychic/Fairy** *(was Psychic)* | 352 (+60) | `86/35/56/78/65/32` | Psychic Surge / Magic Bounce *(HA: Synchronize)* |
| 518 | Musharna | Black 2 | **Psychic/Fairy** *(was Psychic)* | 500 (+13) | `116/50/90/112/100/32` | Misty Surge / Magic Bounce *(HA: Synchronize)* |
| 519 | Pidove | Black 2 | Normal/Flying | 324 (+60) | `60/65/60/46/40/53` | Gale Wings / Super Luck *(HA: Sniper)* |
| 520 | Tranquill | Black 2 | Normal/Flying | 382 (+24) | `66/81/66/54/46/69` | Gale Wings / Super Luck *(HA: Sniper)* |
| 521 | Unfezant | Black 2 | Normal/Flying | 508 (+30) | `85/115/80/65/60/103` | Gale Wings / Super Luck *(HA: Sniper)* |
| 522 | Blitzle | Black 2 | **Electric/Fire** *(was Electric)* | 355 (+60) | `55/70/42/60/42/86` | Motor Drive / Reckless *(HA: Sap Sipper)* |
| 523 | Zebstrika | Black 2 | **Electric/Fire** *(was Electric)* | 510 (+13) | `75/110/63/75/63/124` | Motor Drive / Reckless *(HA: Sap Sipper)* |
| 524 | Roggenrola | Black 2 | Rock | 340 (+60) | `65/86/95/35/35/24` | Sand Stream / Sturdy *(HA: Solid Rock)* |
| 525 | Boldore | Black 2 | Rock | 414 (+24) | `74/109/109/54/44/24` | Sand Stream / Sturdy *(HA: Solid Rock)* |
| 526 | Gigalith | Black 2 | Rock | 525 (+20) | `90/135/130/60/85/25` | Sand Stream / Sturdy *(HA: Heatproof)* |
| 527 | Woobat | Black 2 | Psychic/Flying | 363 (+50) | `71/51/49/65/49/78` | Simple / Unaware *(HA: Tinted Lens)* |
| 528 | Swoobat | Black 2 | Psychic/Flying | 470 (+45) | `75/57/65/92/65/116` | Simple / Unaware *(HA: Tinted Lens)* |
| 529 | Drilbur | Black 2 | Ground | 368 (+40) | `66/95/46/36/51/74` | Sand Rush / Mold Breaker *(HA: Sand Force)* |
| 530 | Excadrill | Black 2 | Ground/Steel | 508 | `110/135/60/50/65/88` | Sand Rush / Mold Breaker *(HA: Sand Force)* |
| 531 | Audino | Black 2 | **Normal/Fairy** *(was Normal)* | 520 (+75) | `112/60/98/90/98/62` | Regenerator / Magic Bounce *(HA: Healer)* |
| 532 | Timburr | Black 2 | Fighting | 345 (+40) | `81/90/62/31/41/40` | Guts / Iron Fist *(HA: Sheer Force)* |
| 533 | Gurdurr | Black 2 | Fighting | 405 | `85/105/85/40/50/40` | Guts / Iron Fist *(HA: Sheer Force)* |
| 534 | Conkeldurr | Black 2 | Fighting | 515 (+10) | `108/140/95/55/72/45` | Guts / Iron Fist *(HA: Sheer Force)* |
| 535 | Tympole | Black 2 | Water | 354 (+60) | `61/60/50/60/50/73` | Swift Swim / Water Absorb *(HA: Poison Touch)* |
| 536 | Palpitoad | Black 2 | Water/Ground | 408 (+24) | `79/69/59/69/59/73` | Swift Swim / Water Absorb *(HA: Poison Touch)* |
| 537 | Seismitoad | Black 2 | Water/Ground | 535 (+36) | `108/112/85/70/80/80` | Swift Swim / Water Absorb *(HA: Poison Touch)* |
| 538 | Throh | Black 2 | **Fighting/Ground** *(was Fighting)* | 500 (+35) | `125/108/92/30/92/53` | Guts / Mold Breaker *(HA: Stamina)* |
| 539 | Sawk | Black 2 | **Fighting/Rock** *(was Fighting)* | 495 (+30) | `80/130/78/30/78/99` | Sturdy / Mold Breaker *(HA: Iron Fist)* |
| 540 | Sewaddle | Black 2 | Bug/Grass | 350 (+40) | `51/63/77/46/67/46` | Sharpness / Chlorophyll *(HA: Swarm)* |
| 541 | Swadloon | Black 2 | Bug/Grass | 404 (+24) | `63/67/90/54/80/50` | Sharpness / Chlorophyll *(HA: Swarm)* |
| 542 | Leavanny | Black 2 | Bug/Grass | 515 (+25) | `75/110/80/65/80/105` | Sharpness / Chlorophyll *(HA: Swarm)* |
| 543 | Venipede | Black 2 | Bug/Poison | 320 (+60) | `44/57/69/40/49/61` | Speed Boost / Merciless *(HA: Swarm)* |
| 544 | Whirlipede | Black 2 | Bug/Poison | 384 (+24) | `48/59/100/44/82/51` | Speed Boost / Merciless *(HA: Swarm)* |
| 545 | Scolipede | Black 2 | Bug/Poison | 510 (+35) | `68/110/90/55/72/115` | Speed Boost / Merciless *(HA: Swarm)* |
| 546 | Cottonee | Black 2 | **Grass/Fairy** *(was Grass)* | 340 (+60) | `50/37/70/47/60/76` | Prankster / Infiltrator *(HA: Chlorophyll)* |
| 547 | Whimsicott | Black 2 | **Grass/Fairy** *(was Grass)* | 510 (+30) | `68/67/88/88/80/119` | Prankster / Infiltrator *(HA: Chlorophyll)* |
| 548 | Petilil | Black 2 | **Grass/Fairy** *(was Grass)* | 340 (+60) | `55/45/60/80/60/40` | Chlorophyll / Triage *(HA: Own Tempo)* |
| 549 | Lilligant | Black 2 | **Grass/Fairy** *(was Grass)* | 505 (+25) | `75/60/78/115/80/97` | Chlorophyll / Triage *(HA: Own Tempo)* |
| 549 | Lilligant (Form 1) | Base Game | Grass/Fighting | 515 (+35) | `75/112/78/60/78/112` | Chlorophyll / Sharpness *(HA: Hustle)* |
| 550 | Basculin | Black 2 | Water | 515 (+55) | `78/112/70/80/65/110` | Adaptability / Rock Head *(HA: Mold Breaker)* |
| 550 | Basculin (Form 1) | Black 2 | **Water/Ghost** *(was Water)* | 515 (+55) | `78/112/70/80/65/110` | Rock Head / Adaptability *(HA: Mold Breaker)* |
| 550 | Basculin (Form 2) | Base Game | **Water/Ghost** *(was Water)* | 515 (+55) | `92/112/68/80/65/98` | Adaptability / Rock Head *(HA: Mold Breaker)* |
| 551 | Sandile | Black 2 | Ground/Dark | 352 (+60) | `60/82/45/45/45/75` | Intimidate / Moxie *(HA: Strong Jaw)* |
| 552 | Krokorok | Black 2 | Ground/Dark | 375 (+24) | `64/86/49/49/49/78` | Intimidate / Moxie *(HA: Strong Jaw)* |
| 553 | Krookodile | Black 2 | Ground/Dark | 530 (+21) | `95/122/80/65/72/96` | Intimidate / Moxie *(HA: Strong Jaw)* |
| 554 | Darumaka | Black 2 | Fire | 355 (+40) | `76/100/51/21/51/56` | Sheer Force / Reckless *(HA: Inner Focus)* |
| 554 | Darumaka (Form 1) | Base Game | Ice | 350 (+35) | `75/100/50/20/50/55` | Hustle / Inner Focus *(HA: Inner Focus)* |
| 555 | Darmanitan | Black 2 | Fire | 500 (+20) | `105/140/60/35/60/100` | Sheer Force / Reckless *(HA: Zen Mode)* |
| 555 | Darmanitan (Form 1) | Black 2 | Fire/Psychic | 550 (+10) | `105/30/105/145/105/60` | Sheer Force / Zen Mode *(HA: Magic Guard)* |
| 555 | Darmanitan (Form 2) | Base Game | Ice | 480 | `105/125/60/30/60/100` | Gorilla Tactics / Zen Mode *(HA: Slush Rush)* |
| 555 | Darmanitan (Form 3) | Base Game | Ice/Fire | 550 (+10) | `105/160/60/30/60/135` | Zen Mode *(HA: Slush Rush)* |
| 556 | Maractus | Black 2 | **Grass/Ground** *(was Grass)* | 488 (+27) | `80/82/75/108/75/68` | Storm Drain / Chlorophyll *(HA: Grassy Surge)* |
| 557 | Dwebble | Black 2 | Bug/Rock | 365 (+40) | `57/75/91/41/41/60` | Sturdy / Weak Armor *(HA: Solid Rock)* |
| 558 | Crustle | Black 2 | Bug/Rock | 515 (+40) | `78/112/128/65/82/50` | Sturdy / Weak Armor *(HA: Solid Rock)* |
| 559 | Scraggy | Black 2 | Dark/Fighting | 388 (+40) | `56/85/76/41/76/54` | Intimidate / Moxie *(HA: Shed Skin)* |
| 560 | Scrafty | Black 2 | Dark/Fighting | 510 (+22) | `72/100/115/45/115/63` | Intimidate / Moxie *(HA: Shed Skin)* |
| 561 | Sigilyph | Black 2 | Psychic/Flying | 515 (+25) | `78/58/85/110/85/99` | Magic Guard / Tinted Lens *(HA: Wonder Skin)* |
| 562 | Yamask | Black 2 | Ghost | 343 (+40) | `44/36/93/65/71/34` | Mummy / Purifying Salt *(HA: Cursed Body)* |
| 562 | Yamask (Form 1) | Base Game | Ground/Ghost | 340 (+37) | `43/60/96/35/71/35` | Iron Barbs / Wandering Spirit *(HA: Wandering Spirit)* |
| 563 | Cofagrigus | Black 2 | **Ghost/Steel** *(was Ghost)* | 510 (+27) | `68/50/145/105/108/34` | Mummy / Purifying Salt *(HA: Cursed Body)* |
| 564 | Tirtouga | Black 2 | Water/Rock | 379 (+24) | `58/82/107/57/49/26` | Solid Rock / Swift Swim *(HA: Sturdy)* |
| 565 | Carracosta | Black 2 | Water/Rock | 525 (+30) | `80/115/135/85/72/38` | Solid Rock / Swift Swim *(HA: Sturdy)* |
| 566 | Archen | Black 2 | Rock/Flying | 401 | `55/112/45/74/45/70` | Rock Head / Tough Claws *(HA: Early Bird)* |
| 567 | Archeops | Black 2 | Rock/Flying | 545 (-22) | `75/130/65/100/65/110` | Rock Head / Tough Claws *(HA: Early Bird)* |
| 568 | Trubbish | Black 2 | Poison | 369 (+40) | `56/60/68/46/68/71` | Toxic Debris / Aftermath *(HA: Weak Armor)* |
| 569 | Garbodor | Black 2 | Poison | 535 (+61) | `95/112/98/60/95/75` | Toxic Debris / Aftermath *(HA: Neutralizing Gas)* |
| 570 | Zorua | Black 2 | Dark | 370 (+40) | `46/71/46/90/46/71` | Illusion *(HA: Illusion)* |
| 570 | Zorua (Form 1) | Base Game | Normal/Ghost | 360 (+30) | `40/65/45/90/45/75` | Illusion *(HA: Illusion)* |
| 571 | Zoroark | Black 2 | Dark | 535 (+25) | `65/105/65/125/65/110` | Illusion *(HA: Illusion)* |
| 571 | Zoroark (Form 1) | Base Game | Normal/Ghost | 540 (+30) | `65/105/65/128/65/112` | Illusion *(HA: Illusion)* |
| 572 | Minccino | Black 2 | Normal | 340 (+40) | `61/60/46/46/46/81` | Skill Link / Technician *(HA: Cute Charm)* |
| 573 | Cinccino | Black 2 | Normal | 495 (+25) | `78/102/65/65/65/120` | Skill Link / Technician *(HA: Cute Charm)* |
| 574 | Gothita | Black 2 | **Psychic/Ghost** *(was Psychic)* | 350 (+60) | `55/40/60/65/75/55` | Competitive / Shadow Tag *(HA: Frisk)* |
| 575 | Gothorita | Black 2 | **Psychic/Ghost** *(was Psychic)* | 414 (+24) | `64/49/74/79/89/59` | Competitive / Shadow Tag *(HA: Frisk)* |
| 576 | Gothitelle | Black 2 | **Psychic/Ghost** *(was Psychic)* | 515 (+25) | `80/50/95/105/115/70` | Competitive / Shadow Tag *(HA: Frisk)* |
| 577 | Solosis | Black 2 | Psychic | 350 (+60) | `55/40/50/115/60/30` | Magic Guard / Regenerator *(HA: Overcoat)* |
| 578 | Duosion | Black 2 | Psychic | 394 (+24) | `70/44/54/128/64/34` | Magic Guard / Regenerator *(HA: Overcoat)* |
| 579 | Reuniclus | Black 2 | Psychic | 510 (+20) | `112/65/80/128/90/35` | Magic Guard / Regenerator *(HA: Overcoat)* |
| 580 | Ducklett | Black 2 | Water/Flying | 345 (+40) | `68/54/56/50/56/61` | No Guard / Drizzle *(HA: Serene Grace)* |
| 581 | Swanna | Black 2 | Water/Flying | 500 (+27) | `80/77/68/102/68/105` | No Guard / Drizzle *(HA: Serene Grace)* |
| 582 | Vanillite | Black 2 | Ice | 345 (+40) | `42/56/56/75/66/50` | Snow Warning / Weak Armor *(HA: Ice Scales)* |
| 583 | Vanillish | Black 2 | Ice | 419 (+24) | `55/69/69/84/79/63` | Snow Warning / Weak Armor *(HA: Ice Scales)* |
| 584 | Vanilluxe | Black 2 | Ice | 545 (+10) | `75/95/85/115/95/80` | Snow Warning / Weak Armor *(HA: Ice Scales)* |
| 585 | Deerling | Black 2 | Normal/Grass | 375 (+40) | `66/70/56/46/56/81` | Chlorophyll / Sap Sipper *(HA: Reckless)* |
| 586 | Sawsbuck | Black 2 | Normal/Grass | 505 (+30) | `85/110/75/55/75/105` | Chlorophyll / Sap Sipper *(HA: Reckless)* |
| 587 | Emolga | Black 2 | Electric/Flying | 483 (+55) | `65/85/65/90/65/113` | Motor Drive / Gale Wings *(HA: Static)* |
| 588 | Karrablast | Black 2 | Bug | 355 (+40) | `56/85/51/46/51/66` | Overcoat / Filter *(HA: Swarm)* |
| 589 | Escavalier | Black 2 | Bug/Steel | 520 (+25) | `78/138/108/60/108/28` | Overcoat / Filter *(HA: Swarm)* |
| 590 | Foongus | Black 2 | Grass/Poison | 354 (+60) | `79/65/55/65/65/25` | Regenerator / Effect Spore *(HA: Toxic Debris)* |
| 591 | Amoonguss | Black 2 | Grass/Poison | 490 (+26) | `114/85/78/90/88/35` | Regenerator / Effect Spore *(HA: Toxic Debris)* |
| 592 | Frillish | Black 2 | Water/Ghost | 375 (+40) | `61/46/56/75/91/46` | Water Absorb / Cursed Body *(HA: Filter)* |
| 593 | Jellicent | Black 2 | Water/Ghost | 510 (+30) | `105/60/78/95/110/62` | Water Absorb / Cursed Body *(HA: Filter)* |
| 594 | Alomomola | Black 2 | Water | 505 (+35) | `165/75/88/50/62/65` | Regenerator / Thick Fat *(HA: Hydration)* |
| 595 | Joltik | Black 2 | Bug/Electric | 359 (+40) | `56/53/56/67/56/71` | Compoundeyes / Tinted Lens *(HA: Static)* |
| 596 | Galvantula | Black 2 | Bug/Electric | 505 (+33) | `72/77/65/108/68/115` | Compoundeyes / Tinted Lens *(HA: Static)* |
| 597 | Ferroseed | Black 2 | Grass/Steel | 345 (+40) | `50/60/97/30/92/16` | Iron Barbs / Bulletproof *(HA: Filter)* |
| 598 | Ferrothorn | Black 2 | Grass/Steel | 500 (+11) | `78/98/131/54/116/23` | Iron Barbs / Bulletproof *(HA: Filter)* |
| 599 | Klink | Black 2 | **Steel/Electric** *(was Steel)* | 340 (+40) | `46/65/76/51/66/36` | Clear Body / Technician *(HA: Plus)* |
| 600 | Klang | Black 2 | **Steel/Electric** *(was Steel)* | 440 | `60/80/95/70/85/50` | Clear Body / Technician *(HA: Plus)* |
| 601 | Klinklang | Black 2 | **Steel/Electric** *(was Steel)* | 550 (+30) | `65/110/120/70/85/100` | Clear Body / Technician *(HA: Plus)* |
| 602 | Tynamo | Black 2 | **Electric/Water** *(was Electric)* | 335 (+60) | `55/65/50/55/50/60` | Levitate / Strong Jaw *(HA: Volt Absorb)* |
| 603 | Eelektrik | Black 2 | **Electric/Water** *(was Electric)* | 405 | `65/85/70/75/70/40` | Levitate / Strong Jaw *(HA: Volt Absorb)* |
| 604 | Eelektross | Black 2 | **Electric/Water** *(was Electric)* | 520 (+5) | `85/115/80/110/80/50` | Levitate / Strong Jaw *(HA: Volt Absorb)* |
| 605 | Elgyem | Black 2 | Psychic | 375 (+40) | `61/61/61/95/61/36` | Analytic / Psychic Surge *(HA: Telepathy)* |
| 606 | Beheeyem | Black 2 | Psychic | 535 (+50) | `88/65/85/135/105/57` | Analytic / Psychic Surge *(HA: Telepathy)* |
| 607 | Litwick | Black 2 | Ghost/Fire | 335 (+60) | `60/40/64/75/64/32` | Flash Fire / Infiltrator *(HA: Flame Body)* |
| 608 | Lampent | Black 2 | Ghost/Fire | 394 (+24) | `64/44/64/99/64/59` | Flash Fire / Infiltrator *(HA: Flame Body)* |
| 609 | Chandelure | Black 2 | Ghost/Fire | 530 (+10) | `65/55/90/145/90/85` | Flash Fire / Infiltrator *(HA: Flame Body)* |
| 610 | Axew | Black 2 | Dragon | 360 (+40) | `52/97/66/36/46/63` | Mold Breaker / Rivalry *(HA: Moxie)* |
| 611 | Fraxure | Black 2 | **Dragon/Steel** *(was Dragon)* | 410 | `66/117/70/40/50/67` | Mold Breaker / Rivalry *(HA: Moxie)* |
| 612 | Haxorus | Black 2 | **Dragon/Steel** *(was Dragon)* | 540 | `76/147/90/60/70/97` | Mold Breaker / Rivalry *(HA: Moxie)* |
| 613 | Cubchoo | Black 2 | **Ice/Fighting** *(was Ice)* | 345 (+40) | `61/86/46/60/46/46` | Slush Rush / Tough Claws *(HA: Swift Swim)* |
| 614 | Beartic | Black 2 | **Ice/Fighting** *(was Ice)* | 525 (+40) | `95/130/85/60/85/70` | Slush Rush / Tough Claws *(HA: Swift Swim)* |
| 615 | Cryogonal | Black 2 | Ice | 535 (+50) | `85/45/60/105/135/105` | Levitate / Filter *(HA: Berserk)* |
| 616 | Shelmet | Black 2 | **Bug/Poison** *(was Bug)* | 345 (+40) | `57/50/90/46/71/31` | Unburden / Sheer Force *(HA: Infiltrator)* |
| 617 | Accelgor | Black 2 | **Bug/Poison** *(was Bug)* | 520 (+25) | `80/70/45/112/68/145` | Unburden / Sheer Force *(HA: Infiltrator)* |
| 618 | Stunfisk | Black 2 | Ground/Electric | 505 (+34) | `112/66/92/95/105/35` | Static / Storm Drain *(HA: Sand Veil)* |
| 618 | Stunfisk (Form 1) | Base Game | Ground/Steel | 505 (+34) | `112/92/105/66/95/35` | Filter / Storm Drain *(HA: Mimicry)* |
| 619 | Mienfoo | Black 2 | Fighting | 374 (+24) | `49/89/54/59/54/69` | Regenerator / Reckless *(HA: Inner Focus)* |
| 620 | Mienshao | Black 2 | Fighting | 525 (+15) | `68/125/65/95/65/107` | Regenerator / Reckless *(HA: Inner Focus)* |
| 621 | Druddigon | Black 2 | Dragon | 515 (+30) | `87/125/95/55/95/58` | Rough Skin / Sheer Force *(HA: Rivalry)* |
| 622 | Golett | Black 2 | Ground/Ghost | 343 (+40) | `65/84/56/41/56/41` | Iron Fist / No Guard *(HA: Sand Force)* |
| 623 | Golurk | Black 2 | Ground/Ghost | 515 (+32) | `95/128/85/55/85/67` | Iron Fist / No Guard *(HA: Sand Force)* |
| 624 | Pawniard | Black 2 | Dark/Steel | 380 (+40) | `51/95/76/46/46/66` | Defiant / Inner Focus *(HA: Pressure)* |
| 626 | Bouffalant | Black 2 | **Normal/Ground** *(was Normal)* | 540 (+50) | `105/125/102/40/98/70` | Reckless / Sap Sipper *(HA: Rock Head)* |
| 627 | Rufflet | Black 2 | Normal/Flying | 374 (+24) | `74/87/54/41/54/64` | Sheer Force / Defiant *(HA: Keen Eye)* |
| 628 | Braviary | Black 2 | Normal/Flying | 530 (+20) | `102/125/78/57/78/90` | Sheer Force / Defiant *(HA: Keen Eye)* |
| 628 | Braviary (Form 1) | Base Game | Psychic/Flying | 545 (+35) | `112/88/75/118/75/77` | Tinted Lens / Sheer Force *(HA: Competitive)* |
| 629 | Vullaby | Black 2 | Dark/Flying | 394 (+24) | `74/59/79/49/69/64` | Overcoat / Regenerator *(HA: Weak Armor)* |
| 630 | Mandibuzz | Black 2 | Dark/Flying | 525 (+15) | `112/65/108/55/100/85` | Overcoat / Regenerator *(HA: Weak Armor)* |
| 631 | Heatmor | Black 2 | **Fire/Steel** *(was Fire)* | 540 (+56) | `92/100/78/115/78/77` | Flash Fire / Tough Claws *(HA: White Smoke)* |
| 632 | Durant | Black 2 | Bug/Steel | 510 (+26) | `64/115/115/48/54/114` | Hustle / Tough Claws *(HA: Swarm)* |
| 633 | Deino | Black 2 | Dark/Dragon | 340 (+40) | `58/75/56/51/56/44` | Hustle |
| 634 | Zweilous | Black 2 | Dark/Dragon | 420 | `72/85/70/65/70/58` | Hustle / Levitate |
| 636 | Larvesta | Black 2 | Bug/Fire | 384 (+24) | `63/85/59/54/59/64` | Flame Body / Shield Dust *(HA: Swarm)* |
| 637 | Volcarona | Black 2 | Bug/Fire | 550 | `85/60/65/135/105/100` | Flame Body / Shield Dust *(HA: Swarm)* |
| 638 | Cobalion | Black 2 | Steel/Fighting | 580 | `91/90/129/90/72/108` | Justified / Filter *(HA: Stamina)* |
| 639 | Terrakion | Black 2 | Rock/Fighting | 580 | `91/129/90/72/90/108` | Justified / Solid Rock *(HA: Sand Force)* |
| 640 | Virizion | Black 2 | Grass/Fighting | 580 | `91/90/72/90/129/108` | Justified / Natural Cure *(HA: Grassy Surge)* |
| 641 | Tornadus | Black 2 | Flying | 580 | `79/115/70/125/80/111` | Prankster / Defiant *(HA: Competitive)* |
| 642 | Thundurus | Black 2 | Electric/Flying | 580 | `79/115/70/125/80/111` | Prankster / Competitive *(HA: Volt Absorb)* |
| 645 | Landorus | Black 2 | Ground/Flying | 600 | `89/125/90/115/80/101` | Sheer Force / Sand Force *(HA: Sand Rush)* |
| 646 | Kyurem | Black 2 | Dragon/Ice | 660 | `125/130/90/130/90/95` | Pressure *(HA: Refrigerate)* |
| 647 | Keldeo | Black 2 | Water/Fighting | 580 | `91/72/90/129/90/108` | Justified / Competitive *(HA: Swift Swim)* |
| 647 | Keldeo (Form 1) | Black 2 | Water/Fighting | 580 | `91/72/90/129/90/108` | Justified / Sharpness *(HA: Swift Swim)* |
| 648 | Meloetta | Black 2 | Normal/Psychic | 600 | `100/77/77/128/128/90` | Serene Grace / Punk Rock *(HA: Dancer)* |
| 648 | Meloetta (Form 1) | Black 2 | Normal/Fighting | 600 | `100/128/90/77/77/128` | Serene Grace / Punk Rock *(HA: Dancer)* |
| 649 | Genesect | Black 2 | Bug/Steel | 600 | `71/120/95/120/95/99` | Download / Analytic *(HA: Tinted Lens)* |
| 710 | Froakie | X / Y / ORAS | Water | 314 | `41/56/40/62/44/71` | Protean / Technician *(HA: Torrent)* |
| 711 | Frogadier | X / Y / ORAS | Water | 405 | `54/63/52/83/56/97` | Protean / Technician *(HA: Torrent)* |
| 712 | Greninja | X / Y / ORAS | Water/Dark | 535 (+5) | `72/95/67/108/71/122` | Protean / Technician *(HA: Torrent)* |
| 712 | Greninja (Form 2) | Base Game | Water/Dark | 530 | `72/95/67/103/71/122` | Battle Bond *(HA: Battle Bond)* |
| 713 | Fletchling | X / Y / ORAS | Normal/Flying | 338 (+60) | `55/60/53/50/48/72` | Gale Wings / Flame Body *(HA: Reckless)* |
| 714 | Fletchinder | X / Y / ORAS | Fire/Flying | 413 (+31) | `68/77/64/60/56/88` | Gale Wings / Flame Body *(HA: Reckless)* |
| 715 | Talonflame | X / Y / ORAS | Fire/Flying | 515 (+16) | `82/90/72/74/71/126` | Gale Wings / Flame Body *(HA: Reckless)* |
| 716 | Flabébé | X / Y / ORAS | **Fairy/Grass** *(was Fairy)* | 343 (+40) | `50/44/45/71/85/48` | Flower Veil / Grassy Surge *(HA: Natural Cure)* |
| 716 | Flabébé (Form 1) | Base Game | **Fairy/Grass** *(was Fairy)* | 343 (+40) | `50/44/45/71/85/48` | Flower Veil / Grassy Surge *(HA: Symbiosis)* |
| 716 | Flabébé (Form 2) | Base Game | **Fairy/Grass** *(was Fairy)* | 343 (+40) | `50/44/45/71/85/48` | Flower Veil / Grassy Surge *(HA: Symbiosis)* |
| 716 | Flabébé (Form 3) | Base Game | **Fairy/Grass** *(was Fairy)* | 343 (+40) | `50/44/45/71/85/48` | Flower Veil / Grassy Surge *(HA: Symbiosis)* |
| 716 | Flabébé (Form 4) | Base Game | **Fairy/Grass** *(was Fairy)* | 343 (+40) | `50/44/45/71/85/48` | Flower Veil / Grassy Surge *(HA: Symbiosis)* |
| 717 | Floette | X / Y / ORAS | **Fairy/Grass** *(was Fairy)* | 395 (+24) | `58/49/51/79/102/56` | Flower Veil / Grassy Surge *(HA: Natural Cure)* |
| 717 | Floette (Form 1) | Base Game | **Fairy/Grass** *(was Fairy)* | 395 (+24) | `58/49/51/79/102/56` | Flower Veil / Grassy Surge *(HA: Symbiosis)* |
| 717 | Floette (Form 2) | Base Game | **Fairy/Grass** *(was Fairy)* | 395 (+24) | `58/49/51/79/102/56` | Flower Veil / Grassy Surge *(HA: Symbiosis)* |
| 717 | Floette (Form 3) | Base Game | **Fairy/Grass** *(was Fairy)* | 395 (+24) | `58/49/51/79/102/56` | Flower Veil / Grassy Surge *(HA: Symbiosis)* |
| 717 | Floette (Form 4) | Base Game | **Fairy/Grass** *(was Fairy)* | 395 (+24) | `58/49/51/79/102/56` | Flower Veil / Grassy Surge *(HA: Symbiosis)* |
| 718 | Florges | X / Y / ORAS | **Fairy/Grass** *(was Fairy)* | 552 | `78/65/68/112/154/75` | Flower Veil / Grassy Surge *(HA: Natural Cure)* |
| 718 | Florges (Form 1) | Base Game | **Fairy/Grass** *(was Fairy)* | 552 | `78/65/68/112/154/75` | Flower Veil / Grassy Surge *(HA: Natural Cure)* |
| 718 | Florges (Form 2) | Base Game | **Fairy/Grass** *(was Fairy)* | 552 | `78/65/68/112/154/75` | Flower Veil / Grassy Surge *(HA: Natural Cure)* |
| 718 | Florges (Form 3) | Base Game | **Fairy/Grass** *(was Fairy)* | 552 | `78/65/68/112/154/75` | Flower Veil / Grassy Surge *(HA: Natural Cure)* |
| 718 | Florges (Form 4) | Base Game | **Fairy/Grass** *(was Fairy)* | 552 | `78/65/68/112/154/75` | Flower Veil / Grassy Surge *(HA: Natural Cure)* |
| 719 | Pancham | X / Y / ORAS | Fighting | 388 (+40) | `73/92/68/52/54/49` | Iron Fist / Scrappy *(HA: Mold Breaker)* |
| 720 | Pangoro | X / Y / ORAS | Fighting/Dark | 510 (+15) | `95/128/82/59/76/70` | Iron Fist / Scrappy *(HA: Mold Breaker)* |
| 721 | Cutiefly | Sun / Moon / USUM | Bug/Fairy | 344 (+40) | `46/51/46/65/46/90` | Shield Dust / Tinted Lens *(HA: Dazzling)* |
| 722 | Ribombee | Sun / Moon / USUM | Bug/Fairy | 495 (+31) | `65/55/65/105/78/127` | Shield Dust / Tinted Lens *(HA: Dazzling)* |
| 723 | Rockruff | Sun / Moon / USUM | Rock | 340 (+60) | `55/75/50/40/50/70` | Sand Rush / Tough Claws *(HA: No Guard)* |
| 724 | Lycanroc | Sun / Moon / USUM | Rock | 505 (+18) | `78/120/68/55/68/116` | Sand Rush / Tough Claws *(HA: No Guard)* |
| 724 | Lycanroc (Form 1) | Base Game | **Rock/Dark** *(was Rock)* | 515 (+28) | `90/122/80/55/80/88` | No Guard / Tough Claws *(HA: Vital Spirit)* |
| 724 | Lycanroc (Form 2) | Base Game | Rock | 505 (+18) | `78/122/68/55/68/114` | Tough Claws / Sand Rush *(HA: No Guard)* |
| 725 | Skwovet | Sword / Shield / PLA | Normal | 335 (+60) | `85/65/65/45/45/30` | Cheek Pouch / Thick Fat *(HA: Gluttony)* |
| 726 | Greedent | Sword / Shield / PLA | Normal | 490 (+30) | `125/100/100/55/85/25` | Cheek Pouch / Thick Fat *(HA: Gluttony)* |
| 727 | Obstagoon | Sword / Shield / PLA | Dark/Normal | 535 (+15) | `95/100/101/60/81/98` | Guts / Defiant *(HA: Reckless)* |
| 728 | Nymble | Scarlet / Violet | Bug | 300 (+90) | `48/61/55/36/40/60` | Tinted Lens / Tough Claws *(HA: Swarm)* |
| 729 | Lokix | Scarlet / Violet | Bug/Dark | 475 (+25) | `75/110/80/52/60/98` | Tinted Lens / Tough Claws *(HA: Swarm)* |
| 730 | Pawmi | Scarlet / Violet | Electric | 300 (+60) | `55/60/30/50/35/70` | Iron Fist / Volt Absorb *(HA: Natural Cure)* |
| 731 | Pawmo | Scarlet / Violet | Electric/Fighting | 374 (+24) | `64/79/44/54/44/89` | Iron Fist / Volt Absorb *(HA: Natural Cure)* |
| 732 | Pawmot | Scarlet / Violet | Electric/Fighting | 520 (+30) | `78/120/72/70/68/112` | Iron Fist / Volt Absorb *(HA: Natural Cure)* |
| 733 | Smoliv | Scarlet / Violet | Grass/Normal | 320 (+60) | `51/45/55/68/64/37` | Seed Sower / Harvest *(HA: Grassy Surge)* |
| 734 | Dolliv | Scarlet / Violet | Grass/Normal | 378 (+24) | `56/57/64/82/82/37` | Seed Sower / Harvest *(HA: Grassy Surge)* |
| 735 | Arboliva | Scarlet / Violet | Grass/Normal | 525 (+15) | `85/65/95/125/110/45` | Seed Sower / Harvest *(HA: Grassy Surge)* |
| 736 | Clodsire | Scarlet / Violet | Poison/Ground | 480 (+50) | `130/85/72/50/115/28` | Unaware / Water Absorb *(HA: Poison Point)* |
| 737 | Skrelp | X / Y / ORAS | Poison/Water | 360 (+40) | `56/70/66/66/66/36` | Adaptability / Merciless *(HA: Poison Touch)* |
| 738 | Dragalge | X / Y / ORAS | Poison/Dragon | 520 (+26) | `72/75/92/108/125/48` | Adaptability / Merciless *(HA: Poison Touch)* |
| 739 | Dewpider | Sun / Moon / USUM | Water/Bug | 329 (+60) | `48/50/62/50/82/37` | Water Bubble / Water Absorb *(HA: Filter)* |
| 740 | Araquanid | Sun / Moon / USUM | Water/Bug | 480 (+26) | `75/75/95/55/135/45` | Water Bubble / Water Absorb *(HA: Filter)* |
| 741 | Wimpod | Sun / Moon / USUM | Bug/Water | 320 (+90) | `45/55/60/35/45/80` | Tough Claws / Filter *(HA: Wimp Out)* |
| 742 | Golisopod | Sun / Moon / USUM | Bug/Water | 530 | `75/125/140/60/90/40` | Tough Claws / Filter *(HA: Emergency Exit)* |
| 743 | Chewtle | Sword / Shield / PLA | Water | 344 (+60) | `60/74/60/48/48/54` | Strong Jaw / Swift Swim *(HA: Solid Rock)* |
| 744 | Drednaw | Sword / Shield / PLA | **Water/Fighting** *(was Water/Rock)* | 510 (+25) | `92/120/95/48/72/83` | Strong Jaw / Swift Swim *(HA: Solid Rock)* |
| 745 | Arrokuda | Sword / Shield / PLA | Water | 340 (+60) | `51/73/50/50/40/76` | Swift Swim / Propeller Tail *(HA: Adaptability)* |
| 746 | Barraskewda | Sword / Shield / PLA | Water | 506 (+16) | `65/128/62/60/55/136` | Swift Swim / Propeller Tail *(HA: Adaptability)* |
| 747 | Tadbulb | Scarlet / Violet | Electric | 332 (+60) | `72/41/55/70/49/45` | Electromorphosis / Regenerator *(HA: Static)* |
| 748 | Bellibolt | Scarlet / Violet | Electric | 515 (+20) | `112/64/95/110/89/45` | Electromorphosis / Regenerator *(HA: Static)* |
| 749 | Wiglett | Scarlet / Violet | Water | 305 (+60) | `20/65/35/45/35/105` | Skill Link / Gooey *(HA: Rattled)* |
| 750 | Wugtrio | Scarlet / Violet | Water | 475 (+50) | `55/110/60/50/75/125` | Skill Link / Gooey *(HA: Rattled)* |
| 751 | Skiddo | X / Y / ORAS | **Grass/Ground** *(was Grass)* | 374 (+24) | `70/69/52/66/61/56` | Sap Sipper / Grassy Surge *(HA: Grass Pelt)* |
| 752 | Gogoat | X / Y / ORAS | **Grass/Ground** *(was Grass)* | 540 (+9) | `125/112/75/72/88/68` | Sap Sipper / Grassy Surge *(HA: Grass Pelt)* |
| 753 | Mudbray | Sun / Moon / USUM | Ground | 409 (+24) | `76/104/74/49/59/47` | Stamina / Thick Fat *(HA: Inner Focus)* |
| 754 | Mudsdale | Sun / Moon / USUM | Ground | 520 (+20) | `105/128/105/55/90/37` | Stamina / Thick Fat *(HA: Inner Focus)* |
| 755 | Rookidee | Sword / Shield / PLA | Flying | 305 (+60) | `48/57/45/43/45/67` | Mirror Armor / Stamina *(HA: Pressure)* |
| 756 | Corvisquire | Sword / Shield / PLA | Flying | 389 (+24) | `72/71/59/47/59/81` | Mirror Armor / Stamina *(HA: Pressure)* |
| 757 | Corviknight | Sword / Shield / PLA | Flying/Steel | 515 (+20) | `100/92/108/53/90/72` | Mirror Armor / Stamina *(HA: Pressure)* |
| 758 | Nickit | Sword / Shield / PLA | Dark | 305 (+60) | `50/38/38/57/62/60` | Stakeout / Unburden *(HA: Run Away)* |
| 759 | Thievul | Sword / Shield / PLA | Dark | 525 (+70) | `78/58/68/112/98/111` | Stakeout / Unburden *(HA: Run Away)* |
| 760 | Lechonk | Scarlet / Violet | **Normal/Ground** *(was Normal)* | 314 (+60) | `64/55/50/45/55/45` | Thick Fat / Lingering Aroma *(HA: Guts)* |
| 761 | Oinkologne | Scarlet / Violet | **Normal/Ground** *(was Normal)* | 495 (+6) | `110/102/80/55/83/65` | Thick Fat / Lingering Aroma *(HA: Guts)* |
| 761 | Oinkologne (Form 1) | Base Game | **Normal/Ground** *(was Normal)* | 500 (+11) | `113/90/80/60/92/65` | Thick Fat / Aroma Veil *(HA: Gluttony)* |
| 762 | Tarountula | Scarlet / Violet | **Bug/Poison** *(was Bug)* | 300 (+90) | `50/56/60/44/55/35` | Stakeout / Prankster *(HA: Insomnia)* |
| 763 | Spidops | Scarlet / Violet | **Bug/Poison** *(was Bug)* | 505 (+101) | `82/105/102/52/96/68` | Stakeout / Prankster *(HA: Insomnia)* |
| 764 | Fidough | Scarlet / Violet | Fairy | 352 (+40) | `43/65/76/36/61/71` | Well-Baked Body *(HA: Aroma Veil)* |
| 765 | Dachsbun | Scarlet / Violet | Fairy | 520 (+43) | `72/95/120/50/85/98` | Well-Baked Body / Guard Dog *(HA: Aroma Veil)* |
| 766 | Wattrel | Scarlet / Violet | Electric/Flying | 340 (+60) | `50/50/45/65/50/80` | Competitive / Volt Absorb *(HA: Wind Power)* |
| 767 | Kilowattrel | Scarlet / Violet | Electric/Flying | 510 (+20) | `72/70/65/112/66/125` | Competitive / Volt Absorb *(HA: Wind Power)* |
| 768 | Dhelmise | Sun / Moon / USUM | Ghost/Grass | 530 (+13) | `78/132/102/86/92/40` | Steelworker / Mold Breaker *(HA: Overcoat)* |
| 769 | Bunnelby | X / Y / ORAS | Normal | 327 (+90) | `53/51/53/47/51/72` | Huge Power *(HA: Guts)* |
| 770 | Diggersby | X / Y / ORAS | Normal/Ground | 440 (+17) | `88/58/80/50/80/84` | Huge Power *(HA: Guts)* |
| 771 | Wooloo | Sword / Shield / PLA | Normal | 330 (+60) | `52/50/65/50/55/58` | Fluffy / Bulletproof *(HA: Scrappy)* |
| 772 | Dubwool | Sword / Shield / PLA | Normal | 495 (+5) | `80/85/100/55/90/85` | Fluffy / Bulletproof *(HA: Scrappy)* |
| 773 | Yamper | Sword / Shield / PLA | Electric | 330 (+60) | `69/55/60/50/60/36` | Strong Jaw / Competitive *(HA: Guard Dog)* |
| 774 | Boltund | Sword / Shield / PLA | **Electric/Fairy** *(was Electric)* | 521 (+31) | `75/105/65/90/65/121` | Strong Jaw / Competitive *(HA: Guard Dog)* |
| 775 | Spritzee | X / Y / ORAS | **Fairy/Psychic** *(was Fairy)* | 381 (+40) | `84/58/66/73/71/29` | Magic Bounce / Regenerator *(HA: Aroma Veil)* |
| 776 | Aromatisse | X / Y / ORAS | **Fairy/Psychic** *(was Fairy)* | 500 (+38) | `108/72/82/108/98/32` | Magic Bounce / Misty Surge *(HA: Aroma Veil)* |
| 777 | Yungoos | Sun / Moon / USUM | Normal | 313 (+60) | `58/80/40/40/40/55` | Stakeout / Strong Jaw *(HA: Adaptability)* |
| 778 | Gumshoos | Sun / Moon / USUM | **Normal/Dark** *(was Normal)* | 475 (+57) | `95/120/75/55/75/55` | Stakeout / Strong Jaw *(HA: Adaptability)* |
| 779 | Pyukumuku | Sun / Moon / USUM | **Water/Poison** *(was Water)* | 470 (+60) | `165/105/55/25/55/65` | Innards Out / Prankster *(HA: Unaware)* |
| 780 | Varoom | Scarlet / Violet | Steel/Poison | 340 (+40) | `51/80/69/36/51/53` | Filter / Speed Boost *(HA: Overcoat)* |
| 781 | Revavroom | Scarlet / Violet | Steel/Poison | 520 (+20) | `85/122/95/54/72/92` | Filter / Speed Boost *(HA: Overcoat)* |
| 782 | Swirlix | X / Y / ORAS | Fairy | 385 (+44) | `68/62/72/65/63/55` | Unburden / Sheer Force *(HA: Sweet Veil)* |
| 783 | Slurpuff | X / Y / ORAS | Fairy | 515 (+35) | `85/108/88/65/80/89` | Unburden / Sheer Force *(HA: Sweet Veil)* |
| 784 | Rolycoly | Sword / Shield / PLA | Rock | 300 (+60) | `40/50/60/50/60/40` | Steam Engine / Flash Fire *(HA: Flame Body)* |
| 785 | Carkol | Sword / Shield / PLA | Rock/Fire | 410 | `80/60/90/60/70/50` | Steam Engine / Flash Fire *(HA: Flame Body)* |
| 786 | Coalossal | Sword / Shield / PLA | **Steel/Fire** *(was Rock/Fire)* | 535 (+25) | `112/85/122/90/92/34` | Steam Engine / Flash Fire *(HA: Well-Baked Body)* |
| 787 | Dedenne | X / Y / ORAS | Electric/Fairy | 485 (+54) | `75/60/67/98/77/108` | Volt Absorb / Cheek Pouch *(HA: Electric Surge)* |
| 788 | Pikipek | Sun / Moon / USUM | Normal/Flying | 325 (+60) | `45/85/40/40/40/75` | Skill Link / Sheer Force *(HA: Keen Eye)* |
| 789 | Trumbeak | Sun / Moon / USUM | Normal/Flying | 379 (+24) | `63/89/54/44/54/75` | Skill Link / Sheer Force *(HA: Keen Eye)* |
| 790 | Toucannon | Sun / Moon / USUM | **Fire/Flying** *(was Normal/Flying)* | 485 | `80/120/75/75/75/60` | Skill Link / Sheer Force *(HA: Keen Eye)* |
| 791 | Grubbin | Sun / Moon / USUM | Bug | 340 (+40) | `57/74/57/55/51/46` | Levitate / Compoundeyes *(HA: Swarm)* |
| 792 | Charjabug | Sun / Moon / USUM | Bug/Electric | 400 | `57/82/95/55/75/36` | Levitate / Compoundeyes *(HA: Battery)* |
| 793 | Vikavolt | Sun / Moon / USUM | Bug/Electric | 540 (+40) | `77/70/90/145/80/78` | Levitate / Compoundeyes *(HA: Swarm)* |
| 794 | Silicobra | Sword / Shield / PLA | Ground | 355 (+40) | `58/67/81/41/56/52` | Sand Spit / Solid Rock *(HA: Sand Veil)* |
| 795 | Sandaconda | Sword / Shield / PLA | Ground | 535 (+25) | `78/112/128/65/78/74` | Sand Spit / Earth Eater *(HA: Sand Veil)* |
| 796 | Snom | Sword / Shield / PLA | Ice/Bug | 275 (+90) | `45/40/50/60/45/35` | Ice Scales / Shield Dust *(HA: Snow Warning)* |
| 797 | Frosmoth | Sword / Shield / PLA | Ice/Bug | 510 (+35) | `75/65/68/128/95/79` | Ice Scales / Shield Dust *(HA: Snow Warning)* |
| 798 | Nacli | Scarlet / Violet | Rock | 340 (+60) | `64/64/87/39/51/35` | Purifying Salt / Sturdy *(HA: Clear Body)* |
| 799 | Naclstack | Scarlet / Violet | Rock | 379 (+24) | `66/66/104/39/69/35` | Purifying Salt / Sturdy *(HA: Clear Body)* |
| 800 | Garganacl | Scarlet / Violet | Rock | 506 (+6) | `102/102/130/45/92/35` | Purifying Salt / Sturdy *(HA: Clear Body)* |
| 801 | Litleo | X / Y / ORAS | Fire/Normal | 393 (+24) | `66/54/62/77/58/76` | Competitive / Punk Rock *(HA: Moxie)* |
| 802 | Pyroar | X / Y / ORAS | Fire/Normal | 515 (+8) | `86/58/72/115/72/112` | Competitive / Punk Rock *(HA: Rivalry)* |
| 803 | Helioptile | X / Y / ORAS | Electric/Normal | 349 (+60) | `54/48/43/71/53/80` | Dry Skin / Solar Power *(HA: Sand Veil)* |
| 804 | Heliolisk | X / Y / ORAS | Electric/Normal | 510 (+29) | `70/55/60/115/98/112` | Dry Skin / Solar Power *(HA: Sand Veil)* |
| 805 | Tandemaus | Scarlet / Violet | Normal | 345 (+40) | `56/60/51/46/51/81` | Technician / Friend Guard *(HA: Scrappy)* |
| 806 | Maushold | Scarlet / Violet | Normal | 495 (+25) | `78/85/72/65/78/117` | Technician / Friend Guard *(HA: Scrappy)* |
| 807 | Stufful | Sun / Moon / USUM | Normal/Fighting | 380 (+40) | `76/85/56/51/56/56` | Fluffy / Scrappy *(HA: Guts)* |
| 808 | Bewear | Sun / Moon / USUM | Normal/Fighting | 520 (+20) | `120/128/85/55/68/64` | Fluffy / Scrappy *(HA: Guts)* |
| 809 | Chespin | X / Y / ORAS | Grass | 313 | `56/61/65/48/45/38` | Bulletproof / Iron Barbs *(HA: Overgrow)* |
| 810 | Quilladin | X / Y / ORAS | Grass | 405 | `61/78/95/56/58/57` | Bulletproof / Iron Barbs *(HA: Overgrow)* |
| 811 | Chesnaught | X / Y / ORAS | Grass/Fighting | 540 (+10) | `95/112/125/64/80/64` | Bulletproof / Iron Barbs *(HA: Overgrow)* |
| 812 | Fennekin | X / Y / ORAS | Fire | 307 | `40/45/40/62/60/60` | Magic Guard / Competitive *(HA: Blaze)* |
| 813 | Braixen | X / Y / ORAS | Fire | 409 | `59/59/58/90/70/73` | Magic Guard / Competitive *(HA: Blaze)* |
| 814 | Delphox | X / Y / ORAS | Fire/Psychic | 540 (+6) | `75/59/72/120/105/109` | Magic Guard / Psychic Surge *(HA: Blaze)* |
| 815 | Inkay | X / Y / ORAS | Dark/Psychic | 348 (+60) | `63/64/63/47/56/55` | Contrary / Infiltrator *(HA: Suction Cups)* |
| 816 | Malamar | X / Y / ORAS | Dark/Psychic | 515 (+33) | `90/102/92/68/82/81` | Contrary / Infiltrator *(HA: Suction Cups)* |
| 817 | Klawf | Scarlet / Violet | Rock | 488 (+38) | `78/108/118/40/64/80` | Anger Shell / Regenerator *(HA: Shell Armor)* |
| 818 | Comfey | Sun / Moon / USUM | Fairy | 510 (+25) | `62/52/92/92/112/100` | Triage / Natural Cure *(HA: Flower Veil)* |
| 819 | Salandit | Sun / Moon / USUM | Poison/Fire | 360 (+40) | `54/50/46/81/46/83` | Corrosion / Merciless *(HA: Infiltrator)* |
| 820 | Salazzle | Sun / Moon / USUM | Poison/Fire | 510 (+30) | `72/64/65/118/68/123` | Corrosion / Merciless *(HA: Infiltrator)* |
| 821 | Mareanie | Sun / Moon / USUM | Poison/Water | 345 (+40) | `55/63/69/55/58/45` | Regenerator / Merciless *(HA: Iron Barbs)* |
| 822 | Toxapex | Sun / Moon / USUM | Poison/Water | 505 (+10) | `55/63/152/58/142/35` | Regenerator / Merciless *(HA: Iron Barbs)* |
| 823 | Bruxish | Sun / Moon / USUM | Water/Psychic | 505 (+30) | `75/112/75/70/75/98` | Strong Jaw / Dazzling *(HA: Mold Breaker)* |
| 824 | Perrserker | Sword / Shield / PLA | Steel | 480 (+40) | `80/115/105/50/70/60` | Tough Claws / Steely Spirit *(HA: Light Metal)* |
| 825 | Clobbopus | Sword / Shield / PLA | **Fighting/Water** *(was Fighting)* | 350 (+40) | `56/78/66/56/56/38` | Technician / Iron Fist *(HA: Limber)* |
| 826 | Grapploct | Sword / Shield / PLA | **Fighting/Water** *(was Fighting)* | 510 (+30) | `85/122/95/60/85/63` | Technician / Iron Fist *(HA: Limber)* |
| 827 | Cufant | Sword / Shield / PLA | Steel | 370 (+40) | `78/90/55/46/55/46` | Sheer Force / Heavy Metal *(HA: Sheer Force)* |
| 828 | Copperajah | Sword / Shield / PLA | Steel | 520 (+20) | `122/130/80/70/80/38` | Stamina / Heavy Metal *(HA: Rock Head)* |
| 829 | Toxel | Sword / Shield / PLA | Electric/Poison | 302 (+60) | `50/48/45/64/45/50` | Punk Rock / Technician *(HA: Galvanize)* |
| 830 | Toxtricity | Sword / Shield / PLA | Electric/Poison | 525 (+23) | `78/102/72/118/72/83` | Punk Rock / Technician *(HA: Galvanize)* |
| 830 | Toxtricity (Form 1) | Base Game | Electric/Poison | 525 (+23) | `78/102/72/118/72/83` | Punk Rock / Technician *(HA: Galvanize)* |
| 831 | Charcadet | Scarlet / Violet | Fire | 315 (+60) | `50/60/50/60/50/45` | Flash Fire / Mega Launcher *(HA: Weak Armor)* |
| 832 | Armarouge | Scarlet / Violet | Fire/Psychic | 535 (+10) | `88/60/102/128/82/75` | Flash Fire / Mega Launcher *(HA: Weak Armor)* |
| 833 | Ceruledge | Scarlet / Violet | Fire/Ghost | 535 (+10) | `78/128/82/60/102/85` | Flash Fire / Sharpness *(HA: Weak Armor)* |
| 834 | Tinkatink | Scarlet / Violet | Fairy/Steel | 357 (+60) | `60/55/55/45/74/68` | Mold Breaker / Steelworker *(HA: Own Tempo)* |
| 835 | Tinkatuff | Scarlet / Violet | Fairy/Steel | 404 (+24) | `69/59/59/49/86/82` | Mold Breaker / Steelworker *(HA: Own Tempo)* |
| 836 | Tinkaton | Scarlet / Violet | Fairy/Steel | 550 (+44) | `92/102/82/65/108/101` | Mold Breaker / Steelworker *(HA: Own Tempo)* |
| 837 | Overqwil | Sword / Shield / PLA | Dark/Poison | 525 (+15) | `88/118/98/65/70/86` | Intimidate / Swift Swim *(HA: Merciless)* |
| 838 | Fomantis | Sun / Moon / USUM | **Grass/Bug** *(was Grass)* | 310 (+60) | `50/65/45/60/45/45` | Contrary / Sharpness *(HA: Leaf Guard)* |
| 839 | Lurantis | Sun / Moon / USUM | **Grass/Bug** *(was Grass)* | 535 (+55) | `85/118/95/80/95/62` | Contrary / Sharpness *(HA: Leaf Guard)* |
| 840 | Hatenna | Sword / Shield / PLA | Psychic | 325 (+60) | `52/40/55/66/63/49` | Magic Bounce / Regenerator *(HA: Triage)* |
| 841 | Hattrem | Sword / Shield / PLA | Psychic | 394 (+24) | `62/47/69/90/77/49` | Magic Bounce / Regenerator *(HA: Triage)* |
| 842 | Hatterene | Sword / Shield / PLA | Psychic/Fairy | 525 (+15) | `62/90/98/138/108/29` | Magic Bounce / Regenerator *(HA: Triage)* |
| 843 | Noibat | X / Y / ORAS | Flying/Dragon | 305 (+60) | `50/40/45/55/50/65` | Infiltrator / Punk Rock *(HA: Aerilate)* |
| 844 | Noivern | X / Y / ORAS | Flying/Dragon | 545 (+10) | `85/70/80/105/80/125` | Infiltrator / Punk Rock *(HA: Aerilate)* |
| 845 | Sizzlipede | Sword / Shield / PLA | Fire/Bug | 345 (+40) | `56/75/51/56/56/51` | Flash Fire / Tough Claws *(HA: Flame Body)* |
| 846 | Centiskorch | Sword / Shield / PLA | Fire/Bug | 540 (+15) | `102/120/70/90/92/66` | Flash Fire / Shed Skin *(HA: Flame Body)* |
| 847 | Klefki | X / Y / ORAS | Steel/Fairy | 500 (+30) | `78/55/106/92/99/70` | Prankster / Magic Bounce *(HA: Filter)* |
| 848 | Togedemaru | Sun / Moon / USUM | Electric/Steel | 480 (+45) | `75/108/73/40/78/106` | Iron Barbs / Lightningrod *(HA: Sturdy)* |
| 849 | Shroodle | Scarlet / Violet | Poison/Normal | 350 (+60) | `50/75/45/50/45/85` | Prankster / Unburden *(HA: Poison Touch)* |
| 850 | Grafaiai | Scarlet / Violet | Poison/Normal | 515 (+30) | `70/105/70/80/75/115` | Prankster / Unburden *(HA: Poison Touch)* |
| 851 | Glimmet | Scarlet / Violet | Rock/Poison | 374 (+24) | `52/39/46/109/64/64` | Toxic Debris / Corrosion *(HA: Levitate)* |
| 852 | Glimmora | Scarlet / Violet | Rock/Poison | 525 | `83/55/90/130/81/86` | Toxic Debris / Corrosion *(HA: Levitate)* |
| 853 | Sneasler | Sword / Shield / PLA | Fighting/Poison | 510 | `82/122/62/40/82/122` | Unburden / Poison Touch *(HA: Infiltrator)* |
| 854 | Impidimp | Sword / Shield / PLA | Dark/Fairy | 325 (+60) | `55/55/40/65/50/60` | Prankster / Intimidate *(HA: Tough Claws)* |
| 855 | Morgrem | Sword / Shield / PLA | Dark/Fairy | 394 (+24) | `73/64/49/79/59/70` | Prankster / Intimidate *(HA: Tough Claws)* |
| 856 | Grimmsnarl | Sword / Shield / PLA | Dark/Fairy | 525 (+15) | `98/122/70/95/80/60` | Prankster / Intimidate *(HA: Pickpocket)* |
| 857 | Bombirdier | Scarlet / Violet | Flying/Dark | 515 (+30) | `75/112/88/60/88/92` | Rocky Payload / Moxie *(HA: Wind Rider)* |
| 858 | Toedscool | Scarlet / Violet | Ground/Grass | 375 (+40) | `46/46/41/60/106/76` | Mycelium Might / Natural Cure *(HA: Mold Breaker)* |
| 859 | Toedscruel | Scarlet / Violet | Ground/Grass | 535 (+20) | `85/70/70/90/120/100` | Mycelium Might / Natural Cure *(HA: Mold Breaker)* |
| 860 | Clauncher | X / Y / ORAS | Water | 370 (+40) | `56/59/68/68/69/50` | Mega Launcher / Filter *(HA: Sniper)* |
| 861 | Clawitzer | X / Y / ORAS | Water | 525 (+25) | `76/73/92/125/92/67` | Mega Launcher / Filter *(HA: Sniper)* |
| 862 | Gossifleur | Sword / Shield / PLA | Grass | 310 (+60) | `50/50/70/50/70/20` | Cotton Down / Regenerator *(HA: Effect Spore)* |
| 863 | Eldegoss | Sword / Shield / PLA | Grass | 500 (+40) | `75/50/95/90/125/65` | Cotton Down / Regenerator *(HA: Wind Rider)* |
| 864 | Falinks | Sword / Shield / PLA | **Fighting/Steel** *(was Fighting)* | 510 (+40) | `75/110/105/60/70/90` | Defiant / Sharpness *(HA: Battle Armor)* |
| 865 | Cramorant | Sword / Shield / PLA | Flying/Water | 525 (+50) | `82/60/75/112/98/98` | Gulp Missile / Swift Swim *(HA: Drizzle)* |
| 865 | Cramorant (Form 1) | Base Game | **Flying/Water** *(was Water/Flying)* | 525 (+50) | `82/60/75/112/98/98` | Gulp Missile / Swift Swim *(HA: Drizzle)* |
| 865 | Cramorant (Form 2) | Base Game | **Flying/Water** *(was Water/Flying)* | 525 (+50) | `82/60/75/112/98/98` | Gulp Missile / Swift Swim *(HA: Drizzle)* |
| 866 | Pincurchin | Sword / Shield / PLA | **Electric/Poison** *(was Electric)* | 490 (+55) | `85/65/108/114/100/18` | Electric Surge / Lightningrod *(HA: Toxic Debris)* |
| 867 | Espurr | X / Y / ORAS | Psychic | 379 (+24) | `66/50/58/67/64/74` | Prankster / Competitive *(HA: Infiltrator)* |
| 868 | Meowstic | X / Y / ORAS | Psychic | 500 (+34) | `78/50/80/98/86/108` | Prankster / Competitive *(HA: Infiltrator)* |
| 868 | Meowstic (Form 1) | Base Game | Psychic | 500 (+34) | `78/50/78/102/84/108` | Competitive / Prankster *(HA: Infiltrator)* |
| 869 | Maschiff | Scarlet / Violet | Dark | 380 (+40) | `66/88/66/46/57/57` | Intimidate / Strong Jaw *(HA: Stakeout)* |
| 870 | Mabosstiff | Scarlet / Violet | Dark | 520 (+15) | `85/125/90/55/75/90` | Intimidate / Strong Jaw *(HA: Stakeout)* |
| 871 | Morelull | Sun / Moon / USUM | Grass/Fairy | 345 (+60) | `50/45/65/75/85/25` | Triage / Regenerator *(HA: Effect Spore)* |
| 872 | Shiinotic | Sun / Moon / USUM | Grass/Fairy | 510 (+105) | `95/45/95/115/115/45` | Triage / Regenerator *(HA: Effect Spore)* |
| 874 | Goomy | X / Y / ORAS | Dragon | 340 (+40) | `51/56/41/65/81/46` | Sap Sipper / Regenerator *(HA: Gooey)* |
| 875 | Sliggoo | X / Y / ORAS | Dragon | 452 | `68/75/53/83/113/60` | Sap Sipper / Regenerator *(HA: Gooey)* |
| 875 | Sliggoo (Form 1) | Base Game | Steel/Dragon | 476 (+24) | `58/75/89/89/119/46` | Sap Sipper / Regenerator *(HA: Gooey)* |
| 876 | Goodra | X / Y / ORAS | **Dragon/Water** *(was Dragon)* | 600 | `90/90/80/115/150/75` | Sap Sipper / Regenerator *(HA: Gooey)* |
| 876 | Goodra (Form 1) | Base Game | Steel/Dragon | 600 | `80/100/100/110/150/60` | Sap Sipper / Regenerator *(HA: Gooey)* |
| 877 | Indeedee | Sword / Shield / PLA | Psychic/Normal | 510 (+35) | `70/65/65/112/100/98` | Psychic Surge / Synchronize *(HA: Magic Guard)* |
| 877 | Indeedee (Form 1) | Base Game | Psychic/Normal | 510 (+35) | `75/55/72/102/112/94` | Psychic Surge / Synchronize *(HA: Magic Guard)* |
| 878 | Orthworm | Scarlet / Violet | Steel | 515 (+35) | `80/95/148/60/67/65` | Earth Eater / Filter *(HA: Sand Veil)* |
| 879 | Carbink | X / Y / ORAS | Rock/Fairy | 530 (+30) | `60/55/150/65/150/50` | Sturdy / Magic Bounce *(HA: Solid Rock)* |
| 880 | Sandygast | Sun / Moon / USUM | Ghost/Ground | 360 (+40) | `61/61/86/80/51/21` | Water Compaction / Sand Stream *(HA: Sand Veil)* |
| 881 | Bramblin | Scarlet / Violet | Grass/Ghost | 335 (+60) | `50/75/40/55/45/70` | Wind Rider / Infiltrator *(HA: Prankster)* |
| 882 | Applin | Sword / Shield / PLA | Grass/Dragon | 320 (+60) | `50/58/82/50/50/30` | Tough Claws / Hustle *(HA: Ripen)* |
| 883 | Scatterbug | X / Y / ORAS | Bug | 290 (+90) | `53/50/55/42/40/50` | Compoundeyes / Shield Dust *(HA: Friend Guard)* |
| 884 | Spewpa | X / Y / ORAS | Bug | 303 (+90) | `67/37/68/42/45/44` | Compoundeyes / Shield Dust *(HA: Friend Guard)* |
| 885 | Vivillon | X / Y / ORAS | Bug/Flying | 475 (+64) | `85/52/68/102/70/98` | Compoundeyes / Shield Dust *(HA: Friend Guard)* |
| 885 | Vivillon (Form 1) | Base Game | Bug/Flying | 450 (+39) | `80/52/58/102/60/98` | Compoundeyes / Shield Dust *(HA: Friend Guard)* |
| 885 | Vivillon (Form 2) | Base Game | Bug/Flying | 450 (+39) | `80/52/58/102/60/98` | Compoundeyes / Shield Dust *(HA: Friend Guard)* |
| 885 | Vivillon (Form 3) | Base Game | Bug/Flying | 450 (+39) | `80/52/58/102/60/98` | Compoundeyes / Shield Dust *(HA: Friend Guard)* |
| 885 | Vivillon (Form 4) | Base Game | Bug/Flying | 450 (+39) | `80/52/58/102/60/98` | Compoundeyes / Shield Dust *(HA: Friend Guard)* |
| 885 | Vivillon (Form 5) | Base Game | Bug/Flying | 450 (+39) | `80/52/58/102/60/98` | Compoundeyes / Shield Dust *(HA: Friend Guard)* |
| 885 | Vivillon (Form 6) | Base Game | Bug/Flying | 450 (+39) | `80/52/58/102/60/98` | Compoundeyes / Shield Dust *(HA: Friend Guard)* |
| 885 | Vivillon (Form 7) | Base Game | Bug/Flying | 450 (+39) | `80/52/58/102/60/98` | Compoundeyes / Shield Dust *(HA: Friend Guard)* |
| 885 | Vivillon (Form 8) | Base Game | Bug/Flying | 450 (+39) | `80/52/58/102/60/98` | Compoundeyes / Shield Dust *(HA: Friend Guard)* |
| 885 | Vivillon (Form 9) | Base Game | Bug/Flying | 450 (+39) | `80/52/58/102/60/98` | Compoundeyes / Shield Dust *(HA: Friend Guard)* |
| 885 | Vivillon (Form 10) | Base Game | Bug/Flying | 450 (+39) | `80/52/58/102/60/98` | Compoundeyes / Shield Dust *(HA: Friend Guard)* |
| 885 | Vivillon (Form 11) | Base Game | Bug/Flying | 450 (+39) | `80/52/58/102/60/98` | Compoundeyes / Shield Dust *(HA: Friend Guard)* |
| 885 | Vivillon (Form 12) | Base Game | Bug/Flying | 450 (+39) | `80/52/58/102/60/98` | Compoundeyes / Shield Dust *(HA: Friend Guard)* |
| 885 | Vivillon (Form 13) | Base Game | Bug/Flying | 450 (+39) | `80/52/58/102/60/98` | Compoundeyes / Shield Dust *(HA: Friend Guard)* |
| 885 | Vivillon (Form 14) | Base Game | Bug/Flying | 450 (+39) | `80/52/58/102/60/98` | Compoundeyes / Shield Dust *(HA: Friend Guard)* |
| 885 | Vivillon (Form 15) | Base Game | Bug/Flying | 450 (+39) | `80/52/58/102/60/98` | Compoundeyes / Shield Dust *(HA: Friend Guard)* |
| 885 | Vivillon (Form 16) | Base Game | Bug/Flying | 450 (+39) | `80/52/58/102/60/98` | Compoundeyes / Shield Dust *(HA: Friend Guard)* |
| 885 | Vivillon (Form 17) | Base Game | Bug/Flying | 450 (+39) | `80/52/58/102/60/98` | Compoundeyes / Shield Dust *(HA: Friend Guard)* |
| 885 | Vivillon (Form 18) | Base Game | Bug/Flying | 450 (+39) | `80/52/58/102/60/98` | Compoundeyes / Shield Dust *(HA: Friend Guard)* |
| 885 | Vivillon (Form 19) | Base Game | Bug/Flying | 450 (+39) | `80/52/58/102/60/98` | Compoundeyes / Shield Dust *(HA: Friend Guard)* |
| 886 | Rellor | Scarlet / Violet | Bug | 330 (+60) | `51/50/70/51/68/40` | Magic Bounce / Regenerator *(HA: Synchronize)* |
| 887 | Blipbug | Sword / Shield / PLA | Bug | 270 (+90) | `49/35/35/40/60/51` | Psychic Surge / Magic Bounce *(HA: Telepathy)* |
| 888 | Dottler | Sword / Shield / PLA | Bug/Psychic | 375 (+40) | `56/41/86/60/96/36` | Psychic Surge / Magic Bounce *(HA: Telepathy)* |
| 889 | Orbeetle | Sword / Shield / PLA | Bug/Psychic | 540 (+35) | `72/45/112/95/122/94` | Magic Bounce / Compoundeyes *(HA: Telepathy)* |
| 890 | Morpeko | Sword / Shield / PLA | Electric/Dark | 481 (+45) | `68/105/63/75/63/107` | Hunger Switch *(HA: Hunger Switch)* |
| 890 | Morpeko (Form 1) | Base Game | Electric/Dark | 481 (+45) | `68/105/63/75/63/107` | Hunger Switch *(HA: Hunger Switch)* |
| 891 | Flittle | Scarlet / Violet | Psychic | 315 (+60) | `40/45/40/65/40/85` | Speed Boost / Opportunist *(HA: Dazzling)* |
| 892 | Espathra | Scarlet / Violet | Psychic | 490 (+9) | `95/60/65/98/67/105` | Speed Boost / Opportunist *(HA: Dazzling)* |
| 893 | Cyclizar | Scarlet / Violet | Dragon/Normal | 530 (+29) | `75/102/70/90/70/123` | Regenerator / Adaptability *(HA: Shed Skin)* |
| 894 | Tyrunt | X / Y / ORAS | Rock/Dragon | 386 (+24) | `62/93/81/49/49/52` | Strong Jaw / Rock Head *(HA: Moxie)* |
| 895 | Tyrantrum | X / Y / ORAS | Rock/Dragon | 540 (+19) | `85/125/120/69/62/79` | Strong Jaw / Rock Head *(HA: Moxie)* |
| 896 | Sinistea | Sword / Shield / PLA | Ghost | 348 (+40) | `46/51/51/84/60/56` | Weak Armor / Cursed Body *(HA: Filter)* |
| 897 | Polteageist | Sword / Shield / PLA | Ghost | 520 (+12) | `65/65/68/134/114/74` | Weak Armor / Cursed Body *(HA: Filter)* |
| 898 | Bounsweet | Sun / Moon / USUM | Grass | 300 (+90) | `57/45/53/45/53/47` | Queenly Majesty / Reckless *(HA: Sweet Veil)* |
| 899 | Steenee | Sun / Moon / USUM | Grass | 350 (+60) | `62/50/58/50/58/72` | Queenly Majesty / Reckless *(HA: Sweet Veil)* |
| 900 | Tsareena | Sun / Moon / USUM | **Grass/Fighting** *(was Grass)* | 525 (+15) | `77/125/98/50/98/77` | Queenly Majesty / Reckless *(HA: Sweet Veil)* |
| 901 | Honedge | X / Y / ORAS | Steel/Ghost | 365 (+40) | `51/90/106/41/43/34` | No Guard *(HA: No Guard)* |
| 904 | Gimmighoul | Scarlet / Violet | Ghost | 340 (+40) | `51/36/76/85/76/16` | Rattled *(HA: Rattled)* |
| 905 | Gholdengo | Scarlet / Violet | Steel/Ghost | 535 (-15) | `87/60/90/123/91/84` | Good as Gold *(HA: Good as Gold)* |
| 906 | Rabsca | Scarlet / Violet | Bug/Psychic | 500 (+30) | `80/50/90/120/105/55` | Magic Bounce / Regenerator *(HA: Synchronize)* |
| 907 | Crabrawler | Sun / Moon / USUM | Fighting | 378 (+40) | `53/92/63/48/53/69` | Iron Fist / Thick Fat *(HA: Anger Point)* |
| 908 | Crabominable | Sun / Moon / USUM | Fighting/Ice | 515 (+37) | `100/135/88/62/80/50` | Iron Fist / Thick Fat *(HA: Anger Point)* |
| 909 | Passimian | Sun / Moon / USUM | Fighting | 520 (+30) | `102/125/95/40/68/90` | Defiant / Scrappy *(HA: Receiver)* |
| 910 | Scorbunny | Sword / Shield / PLA | Fire | 310 | `50/71/40/40/40/69` | Libero / Reckless *(HA: Blaze)* |
| 911 | Raboot | Sword / Shield / PLA | Fire | 420 | `65/86/60/55/60/94` | Libero / Reckless *(HA: Blaze)* |
| 912 | Cinderace | Sword / Shield / PLA | Fire | 530 | `80/116/75/65/75/119` | Libero / Reckless *(HA: Blaze)* |
| 913 | Milcery | Sword / Shield / PLA | Fairy | 330 (+60) | `55/50/50/60/71/44` | Triage / Aroma Veil *(HA: Natural Cure)* |
| 914 | Alcremie | Sword / Shield / PLA | Fairy | 520 (+25) | `75/60/82/115/123/65` | Triage / Aroma Veil *(HA: Natural Cure)* |
| 915 | Furfrou | X / Y / ORAS | Normal | 505 (+33) | `82/90/68/65/95/105` | Fur Coat / Intimidate *(HA: Scrappy)* |
| 916 | Pumpkaboo | X / Y / ORAS | Ghost/Grass | 375 (+40) | `55/76/76/50/61/57` | Flash Fire / Prankster *(HA: Harvest)* |
| 917 | Gourgeist | X / Y / ORAS | Ghost/Grass | 530 (+36) | `75/100/122/65/82/86` | Flash Fire / Prankster *(HA: Harvest)* |
| 918 | Phantump | X / Y / ORAS | Ghost/Grass | 349 (+40) | `49/80/54/56/66/44` | Harvest / Natural Cure *(HA: Grassy Surge)* |
| 919 | Trevenant | X / Y / ORAS | Ghost/Grass | 515 (+41) | `92/118/85/65/90/65` | Harvest / Natural Cure *(HA: Grassy Surge)* |
| 920 | Capsakid | Scarlet / Violet | Grass | 344 (+40) | `56/72/46/68/46/56` | Drought / Chlorophyll *(HA: Insomnia)* |
| 921 | Scovillain | Scarlet / Violet | Grass/Fire | 515 (+29) | `75/95/70/115/70/90` | Drought / Chlorophyll *(HA: Insomnia)* |
| 922 | Hawlucha | X / Y / ORAS | Fighting/Flying | 520 (+20) | `80/100/78/74/68/120` | Unburden / Mold Breaker *(HA: Scrappy)* |
| 923 | Sylveon | X / Y / ORAS | Fairy | 535 (+10) | `95/65/68/112/130/65` | Pixilate / Competitive *(HA: Cute Charm)* |
| 924 | Farigiraf | Scarlet / Violet | Normal/Psychic | 535 (+15) | `120/90/75/115/75/60` | Armor Tail / Sap Sipper *(HA: Cud Chew)* |
| 925 | Flamigo | Scarlet / Violet | Flying/Fighting | 520 (+20) | `85/120/76/75/68/96` | Scrappy / Moxie *(HA: Costar)* |
| 926 | Greavard | Scarlet / Violet | Ghost | 350 (+60) | `60/71/70/40/65/44` | Fluffy / Sand Rush *(HA: Cursed Body)* |
| 927 | Houndstone | Scarlet / Violet | Ghost | 520 (+32) | `80/110/105/50/100/75` | Fluffy / Sand Rush *(HA: Cursed Body)* |
| 928 | Minior | Sun / Moon / USUM | Rock/Flying | 440 | `60/60/100/60/100/60` | Shields Down *(HA: Shields Down)* |
| 929 | Oricorio | Sun / Moon / USUM | Fire/Flying | 510 (+34) | `80/70/75/108/78/99` | Dancer *(HA: Serene Grace)* |
| 929 | Oricorio (Form 1) | Base Game | Electric/Flying | 510 (+34) | `80/70/75/108/78/99` | Dancer *(HA: Serene Grace)* |
| 929 | Oricorio (Form 2) | Base Game | Psychic/Flying | 510 (+34) | `80/70/75/108/78/99` | Dancer *(HA: Serene Grace)* |
| 929 | Oricorio (Form 3) | Base Game | Ghost/Flying | 510 (+34) | `80/70/75/108/78/99` | Dancer *(HA: Serene Grace)* |
| 930 | Squawkabilly | Scarlet / Violet | Normal/Flying | 480 (+63) | `85/108/65/50/65/107` | Intimidate / Guts *(HA: Hustle)* |
| 930 | Squawkabilly (Form 1) | Base Game | Normal/Flying | 480 (+63) | `85/108/65/50/65/107` | Intimidate / Guts *(HA: Hustle)* |
| 930 | Squawkabilly (Form 2) | Base Game | Normal/Flying | 480 (+63) | `85/108/65/50/65/107` | Intimidate / Sheer Force *(HA: Hustle)* |
| 930 | Squawkabilly (Form 3) | Base Game | Normal/Flying | 480 (+63) | `85/108/65/50/65/107` | Intimidate / Sheer Force *(HA: Hustle)* |
| 931 | Turtonator | Sun / Moon / USUM | Fire/Dragon | 515 (+30) | `75/73/135/100/90/42` | Well-Baked Body / Bulletproof *(HA: Shell Armor)* |
| 933 | Komala | Sun / Moon / USUM | Normal | 515 (+35) | `75/120/75/75/100/70` | Comatose *(HA: Thick Fat)* |
| 934 | Dreepy | Sword / Shield / PLA | Dragon/Ghost | 330 (+60) | `38/70/40/50/40/92` | Clear Body / Infiltrator *(HA: Cursed Body)* |
| 935 | Drakloak | Sword / Shield / PLA | Dragon/Ghost | 410 | `68/80/50/60/50/102` | Clear Body / Infiltrator *(HA: Cursed Body)* |
| 936 | Dragapult | Sword / Shield / PLA | Dragon/Ghost | 600 | `88/120/75/100/75/142` | Clear Body / Infiltrator *(HA: Cursed Body)* |
| 937 | Finizen | Scarlet / Violet | Water | 355 (+40) | `76/55/46/51/46/81` | Water Veil *(HA: Water Veil)* |
| 938 | Palafin | Scarlet / Violet | Water | 457 | `100/70/72/53/62/100` | Zero to Hero *(HA: Zero to Hero)* |
| 938 | Palafin (Form 1) | Base Game | Water | 580 (-70) | `100/135/92/81/82/90` | Zero to Hero *(HA: Zero to Hero)* |
| 940 | Dondozo | Scarlet / Violet | Water | 540 (+10) | `150/105/115/65/70/35` | Unaware / Thick Fat *(HA: Water Veil)* |
| 941 | Tatsugiri | Scarlet / Violet | Dragon/Water | 505 (+30) | `72/50/68/125/100/90` | Storm Drain / Swift Swim *(HA: Adaptability)* |
| 941 | Tatsugiri (Form 1) | Base Game | Dragon/Water | 505 (+30) | `72/50/68/125/100/90` | Storm Drain / Swift Swim *(HA: Adaptability)* |
| 941 | Tatsugiri (Form 2) | Base Game | Dragon/Water | 505 (+30) | `72/50/68/125/100/90` | Storm Drain / Swift Swim *(HA: Adaptability)* |
| 942 | Jangmo-o | Sun / Moon / USUM | Dragon | 340 (+40) | `51/65/71/51/51/51` | Bulletproof / Soundproof *(HA: Overcoat)* |
| 945 | Eiscue | Sword / Shield / PLA | Ice | 505 (+35) | `82/95/110/65/95/58` | Ice Face *(HA: Slush Rush)* |
| 945 | Eiscue (Form 1) | Base Game | Ice | 505 (+35) | `82/98/75/65/55/130` | Ice Face *(HA: Ice Face)* |
| 946 | Drampa | Sun / Moon / USUM | Normal/Dragon | 515 (+30) | `88/60/90/138/98/41` | Berserk / Cloud Nine *(HA: Sap Sipper)* |
| 947 | Binacle | X / Y / ORAS | Rock/Water | 346 (+40) | `48/62/73/45/62/56` | Tough Claws / Sniper *(HA: Pickpocket)* |
| 948 | Barbaracle | X / Y / ORAS | Rock/Water | 520 (+20) | `76/112/115/54/88/75` | Tough Claws / Sniper *(HA: Pickpocket)* |
| 949 | Veluza | Scarlet / Violet | Water/Psychic | 505 (+27) | `90/115/73/68/65/94` | Sharpness / Mold Breaker *(HA: Sharpness)* |
| 950 | Bergmite | X / Y / ORAS | Ice | 344 (+40) | `61/79/97/38/41/28` | Sturdy / Ice Scales *(HA: Ice Body)* |
| 951 | Avalugg | X / Y / ORAS | Ice | 533 (+19) | `95/120/184/44/62/28` | Sturdy / Ice Scales *(HA: Ice Body)* |
| 951 | Avalugg (Form 1) | Base Game | Ice/Rock | 550 (+36) | `98/130/184/38/62/38` | Strong Jaw / Solid Rock *(HA: Sturdy)* |
| 952 | Flapple | Sword / Shield / PLA | Grass/Dragon | 520 (+35) | `75/118/82/95/65/85` | Tough Claws / Hustle *(HA: Ripen)* |
| 953 | Appletun | Sword / Shield / PLA | Grass/Dragon | 520 (+35) | `115/85/90/110/90/30` | Thick Fat / Grassy Surge *(HA: Ripen)* |
| 954 | Kingambit | Scarlet / Violet | Dark/Steel | 535 (-15) | `100/125/115/60/85/50` | Defiant / Supreme Overlord *(HA: Pressure)* |
| 955 | Cetitan | Scarlet / Violet | Ice | 540 (+19) | `170/118/70/45/60/77` | Thick Fat / Slush Rush *(HA: Sheer Force)* |
| 956 | Arctovish | Sword / Shield / PLA | Water/Ice | 525 (+20) | `95/112/102/55/92/69` | Slush Rush / Water Absorb *(HA: Strong Jaw)* |
| 957 | Dracovish | Sword / Shield / PLA | Water/Dragon | 515 (+10) | `92/95/100/70/82/76` | Strong Jaw / Water Absorb *(HA: Sand Rush)* |
| 958 | Basculegion | Sword / Shield / PLA | Water/Ghost | 545 (+15) | `120/115/68/85/77/80` | Adaptability / Swift Swim *(HA: Mold Breaker)* |
| 958 | Basculegion (Form 1) | Base Game | Water/Ghost | 547 (+17) | `120/92/68/110/77/80` | Adaptability / Swift Swim *(HA: Mold Breaker)* |
| 962 | Urshifu | Sword / Shield / PLA | Fighting/Dark | 535 (-15) | `100/120/95/63/60/97` | Unseen Fist *(HA: Unseen Fist)* |
| 962 | Urshifu (Form 1) | Base Game | Fighting/Water | 535 (-15) | `100/120/95/63/60/97` | Unseen Fist *(HA: Unseen Fist)* |
| 963 | Amaura | X / Y / ORAS | Rock/Ice | 386 (+24) | `81/63/54/71/67/50` | Refrigerate / Snow Warning *(HA: Filter)* |
| 964 | Aurorus | X / Y / ORAS | Rock/Ice | 545 (+24) | `125/77/78/108/95/62` | Refrigerate / Snow Warning *(HA: Filter)* |
| 967 | Diancie | X / Y / ORAS | Rock/Fairy | 600 | `50/100/150/100/150/50` | Clear Body / Solid Rock *(HA: Sturdy)* |
| 971 | Marshadow | Sun / Moon / USUM | Fighting/Ghost | 600 | `90/125/80/90/90/125` | Technician / Iron Fist *(HA: Scrappy)* |
| 973 | Kleavor | Sword / Shield / PLA | Bug/Rock | 520 (+20) | `75/135/98/45/75/92` | Sharpness / Sheer Force *(HA: Mold Breaker)* |
| 975 | Decidueye | Sun / Moon / USUM | Grass/Ghost | 540 (+10) | `80/112/75/90/98/85` | Tinted Lens / Sniper *(HA: Long Reach)* |
| 975 | Decidueye (Form 1) | Base Game | Grass/Fighting | 545 (+15) | `92/118/85/95/95/60` | Scrappy / Sharpness *(HA: Overgrow)* |
| 976 | Palossand | Sun / Moon / USUM | Ghost/Ground | 515 (+35) | `92/75/115/110/88/35` | Water Compaction / Sand Stream *(HA: Sand Veil)* |
| 977 | Rowlet | Sun / Moon / USUM | Grass/Flying | 320 | `68/55/55/50/50/42` | Long Reach / Tinted Lens *(HA: Overgrow)* |
| 978 | Dartrix | Sun / Moon / USUM | Grass/Flying | 420 | `78/75/75/70/70/52` | Long Reach / Tinted Lens *(HA: Overgrow)* |
| 979 | Litten | Sun / Moon / USUM | Fire | 320 | `45/65/40/60/40/70` | Intimidate / Reckless *(HA: Blaze)* |
| 980 | Torracat | Sun / Moon / USUM | Fire | 420 | `65/85/50/80/50/90` | Intimidate / Reckless *(HA: Blaze)* |
| 981 | Incineroar | Sun / Moon / USUM | Fire/Dark | 540 (+10) | `95/115/90/80/90/70` | Intimidate / Reckless *(HA: Blaze)* |
| 982 | Popplio | Sun / Moon / USUM | Water | 320 | `50/54/54/66/56/40` | Liquid Voice / Pixilate *(HA: Torrent)* |
| 983 | Brionne | Sun / Moon / USUM | Water | 420 | `60/69/69/91/81/50` | Liquid Voice / Pixilate *(HA: Torrent)* |
| 984 | Primarina | Sun / Moon / USUM | Water/Fairy | 540 (+10) | `85/69/74/126/116/70` | Liquid Voice / Pixilate *(HA: Torrent)* |
| 985 | Grookey | Sword / Shield / PLA | Grass | 310 | `50/65/50/40/40/65` | Grassy Surge / Iron Fist *(HA: Overgrow)* |
| 986 | Thwackey | Sword / Shield / PLA | Grass | 420 | `70/85/70/55/60/80` | Grassy Surge / Iron Fist *(HA: Overgrow)* |
| 987 | Rillaboom | Sword / Shield / PLA | Grass | 540 (+10) | `100/125/90/60/75/90` | Grassy Surge / Iron Fist *(HA: Overgrow)* |
| 988 | Sobble | Sword / Shield / PLA | Water | 310 | `50/40/40/70/40/70` | Sniper / Infiltrator *(HA: Torrent)* |
| 989 | Drizzile | Sword / Shield / PLA | Water | 420 | `65/60/55/95/55/90` | Sniper / Infiltrator *(HA: Torrent)* |
| 990 | Inteleon | Sword / Shield / PLA | **Water/Ghost** *(was Water)* | 540 (+10) | `70/75/65/130/75/125` | Sniper / Infiltrator *(HA: Torrent)* |
| 991 | Sprigatito | Scarlet / Violet | Grass | 310 | `40/61/54/45/45/65` | Protean / Technician *(HA: Overgrow)* |
| 992 | Floragato | Scarlet / Violet | Grass | 410 | `61/80/63/60/63/83` | Protean / Technician *(HA: Overgrow)* |
| 993 | Meowscarada | Scarlet / Violet | Grass/Dark | 540 (+10) | `76/115/70/81/75/123` | Protean / Technician *(HA: Overgrow)* |
| 994 | Fuecoco | Scarlet / Violet | Fire | 310 | `67/45/59/63/40/36` | Unaware / Punk Rock *(HA: Blaze)* |
| 995 | Crocalor | Scarlet / Violet | Fire | 411 | `81/55/78/90/58/49` | Unaware / Punk Rock *(HA: Blaze)* |
| 996 | Skeledirge | Scarlet / Violet | Fire/Ghost | 540 (+10) | `106/75/102/116/75/66` | Unaware / Punk Rock *(HA: Blaze)* |
| 997 | Quaxly | Scarlet / Violet | Water | 310 | `55/65/45/50/45/50` | Moxie / Technician *(HA: Torrent)* |
| 998 | Quaxwell | Scarlet / Violet | Water | 410 | `70/85/65/65/60/65` | Moxie / Technician *(HA: Torrent)* |
| 999 | Quaquaval | Scarlet / Violet | Water/Fighting | 540 (+10) | `85/122/82/85/76/90` | Moxie / Technician *(HA: Torrent)* |
| 1003 | Zacian | Sword / Shield / PLA | Fairy | 660 | `92/120/115/80/115/138` | Intrepid Sword / Defiant *(HA: Justified)* |
| 1004 | Zamazenta | Sword / Shield / PLA | Fighting | 660 | `92/120/115/80/115/138` | Dauntless Shield / Stamina *(HA: Filter)* |
| 1005 | Baxcalibur | Scarlet / Violet | Dragon/Ice | 600 | `115/145/92/75/86/87` | Thermal Exchange / Slush Rush *(HA: Ice Body)* |
| 1009 | Wyrdeer | Sword / Shield / PLA | Normal/Psychic | 545 (+20) | `105/122/88/75/85/70` | Intimidate / Sap Sipper *(HA: Frisk)* |
| 1010 | Annihilape | Scarlet / Violet | Fighting/Ghost | 540 (+5) | `110/118/82/50/90/90` | Defiant / Iron Fist *(HA: Vital Spirit)* |
| 1011 | Ursaluna (Form 1) | Base Game | Ground/Normal | 540 (-15) | `113/70/115/125/65/52` | Mind's Eye *(HA: Mind's Eye)* |
| 1016 | Chi-Yu | Scarlet / Violet | Dark/Fire | 550 (-20) | `55/75/75/125/120/100` | Beads of Ruin *(HA: Beads of Ruin)* |
| 1019 | Sirfetch'd | Sword / Shield / PLA | Fighting | 530 (+23) | `72/135/95/68/85/75` | Scrappy / Sharpness *(HA: Super Luck)* |
| 1020 | Archaludon | Scarlet / Violet | Steel/Dragon | 600 | `90/105/130/125/65/85` | Stamina / Sturdy *(HA: Stalwart)* |
| 1021 | Volcanion | X / Y / ORAS | Fire/Water | 600 | `80/110/120/130/90/70` | Water Absorb / Mega Launcher *(HA: Flame Body)* |
| 1022 | Oranguru | Sun / Moon / USUM | Normal/Psychic | 520 (+30) | `95/60/88/102/115/60` | Analytic / Magic Bounce *(HA: Telepathy)* |
| 1023 | Cursola | Sword / Shield / PLA | **Ghost/Rock** *(was Ghost)* | 525 (+15) | `75/75/65/145/130/35` | Magic Guard / Perish Body *(HA: Weak Armor)* |
| 1024 | Mr. Rime | Sword / Shield / PLA | Ice/Psychic | 540 (+20) | `85/85/78/115/102/75` | Screen Cleaner / Technician *(HA: Refrigerate)* |
| 1025 | Dracozolt | Sword / Shield / PLA | Electric/Dragon | 525 (+20) | `92/105/92/80/75/81` | Volt Absorb / Sand Rush *(HA: Hustle)* |
| 1026 | Arctozolt | Sword / Shield / PLA | Electric/Ice | 530 (+25) | `92/105/92/95/82/64` | Slush Rush / Volt Absorb *(HA: Refrigerate)* |
| 1027 | Frigibax | Scarlet / Violet | Dragon/Ice | 360 (+40) | `71/85/51/41/51/61` | Thermal Exchange / Tough Claws *(HA: Slush Rush)* |
| 1028 | Arctibax | Scarlet / Violet | Dragon/Ice | 423 | `90/95/66/45/65/62` | Thermal Exchange / Tough Claws *(HA: Slush Rush)* |
| 1030 | Enamorus | Sword / Shield / PLA | Fairy/Flying | 580 | `74/115/70/135/80/106` | Contrary / Serene Grace *(HA: Overcoat)* |
| 1031 | Dudunsparce | Scarlet / Violet | **Normal/Ground** *(was Normal)* | 540 (+20) | `125/105/85/90/80/55` | Serene Grace / Simple *(HA: Rattled)* |
| 1032 | Zeraora | Sun / Moon / USUM | Electric | 600 | `88/112/75/102/80/143` | Volt Absorb / Quick Feet *(HA: Iron Fist)* |
| 1033 | Cetoddle | Scarlet / Violet | Ice | 374 (+40) | `114/78/51/36/46/49` | Thick Fat / Slush Rush *(HA: Sheer Force)* |
| 1034 | Dipplin | Scarlet / Violet | Grass/Dragon | 485 | `80/80/110/95/80/40` | Regenerator / Supersweet Syrup *(HA: Thick Fat)* |
| 1035 | Sinistcha | Scarlet / Violet | Grass/Ghost | 525 (+17) | `75/60/108/122/85/75` | Heatproof / Hospitality *(HA: Natural Cure)* |
| 1036 | Hydrapple | Scarlet / Violet | Grass/Dragon | 550 (+10) | `108/80/112/122/82/46` | Regenerator / Supersweet Syrup *(HA: Thick Fat)* |
| 1045 | Meltan | Sun / Moon / USUM | Steel | 340 (+40) | `58/75/71/61/41/34` | Magnet Pull *(HA: Magnet Pull)* |
| 1047 | Zarude | Sword / Shield / PLA | Dark/Grass | 600 | `105/120/105/70/95/105` | Grassy Surge / Defiant *(HA: Leaf Guard)* |
| 1048 | Calyrex | Sword / Shield / PLA | Psychic/Grass | 530 (+30) | `100/80/85/95/85/85` | Magic Guard / Psychic Surge *(HA: Unnerve)* |
| 1048 | Calyrex (Form 2) | Base Game | Psychic/Ghost | 655 (-25) | `100/85/80/150/100/140` | As One *(HA: As One)* |
| 1049 | Brambleghast | Scarlet / Violet | Grass/Ghost | 520 (+40) | `68/120/75/80/78/99` | Wind Rider / Infiltrator *(HA: Prankster)* |
| 1050 | Poltchageist | Scarlet / Violet | Grass/Ghost | 348 (+40) | `46/51/51/84/60/56` | Heatproof / Hospitality *(HA: Regenerator)* |
| 1052 | Cosmog | Sun / Moon / USUM | Psychic | 230 (+30) | `43/29/46/29/46/37` | Unaware *(HA: Unaware)* |
| 1055 | Great Tusk | Scarlet / Violet | Ground/Fighting | 570 | `115/131/131/53/53/87` | Protosynthesis *(HA: Protosynthesis)* |
| 1058 | Flutter Mane | Scarlet / Violet | Ghost/Fairy | 545 (-25) | `55/55/55/125/125/130` | Protosynthesis *(HA: Protosynthesis)* |
| 1061 | Roaring Moon | Scarlet / Violet | Dragon/Dark | 590 | `105/139/71/55/101/119` | Protosynthesis *(HA: Protosynthesis)* |
| 1065 | Hoopa | X / Y / ORAS | Psychic/Ghost | 600 | `80/110/60/150/130/70` | Magician / Infiltrator *(HA: Psychic Surge)* |
| 1066 | Type: Null | Sun / Moon / USUM | Normal | 534 | `95/95/95/95/95/59` | Battle Armor *(HA: Battle Armor)* |
| 1067 | Runerigus | Sword / Shield / PLA | Ground/Ghost | 515 (+32) | `78/100/145/50/105/37` | Iron Barbs / Wandering Spirit *(HA: Wandering Spirit)* |
| 1068 | Stonjourner | Sword / Shield / PLA | **Rock/Ghost** *(was Rock)* | 515 (+45) | `102/128/135/20/55/75` | Power Spot / Solid Rock *(HA: Sand Stream)* |
| 1069 | Kubfu | Sword / Shield / PLA | Fighting | 409 (+24) | `64/94/64/57/54/76` | Inner Focus *(HA: Inner Focus)* |
| 1073 | IronBundle | Scarlet / Violet | Ice/Water | 545 (-25) | `56/75/109/115/60/130` | Quark Drive *(HA: Quark Drive)* |
| 1075 | Iron Jugulis | Scarlet / Violet | Dark/Flying | 570 | `94/80/86/122/80/108` | Quark Drive *(HA: Quark Drive)* |
| 1076 | Iron Moth | Scarlet / Violet | Fire/Poison | 570 | `80/70/60/140/110/110` | Quark Drive *(HA: Quark Drive)* |
| 1077 | IronThorns | Scarlet / Violet | Rock/Electric | 570 | `100/134/110/70/84/72` | Quark Drive *(HA: Quark Drive)* |
| 1078 | Chien-Pao | Scarlet / Violet | Dark/Ice | 550 (-20) | `80/112/78/82/65/133` | Sword of Ruin *(HA: Sword of Ruin)* |
| 1079 | Iron Valiant | Scarlet / Violet | Fairy/Fighting | 590 | `74/130/90/120/60/116` | Quark Drive *(HA: Quark Drive)* |
