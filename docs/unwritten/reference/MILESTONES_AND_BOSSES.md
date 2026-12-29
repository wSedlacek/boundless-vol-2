# Pokémon Unwritten base — Milestones, Difficulty Modes, Boss Rosters & Gym Briefings

> Auto-generated from `trainers_unova.json` (116), `trainers_johto.json` (24), `trainers_routes.json` (999 route/dungeon/Plasma/Johto records = **1,139 / 1,139 curated trainers**, excl. 8 unused Lv 1 placeholders from pacing averages), `curriculum.json` (62 granular Law 13 counterplay milestones), and `dialogue_hints.json` (34 Law 13 Gym Guide, Cameo & League briefings).

## 1. Difficulty Mode Scaling & Postgame Flow

- **Choosing Difficulty (New Game):** Difficulty (**Easy**, **Normal**, or **Challenge**) is chosen when starting a **New Game** and stays locked to that save file (changing difficulty requires starting a New Game; starting a New Game without saving never modifies an existing save's difficulty). **Memory Link** is enabled in the base build.
- **Easy Mode (Classic Rules):** Level Caps **OFF** (`Hook_Difficulty_GetLevelCap` returns `0`), Shift/Set choice unlocked, **Bag items allowed in battle**, B2W2 dynamic `-1..-5` enemy level scaling (with recalculated stats), and Normal boss rosters with **light organic IVs (`1–20`) & EVs (`0–240`)** strictly below Normal Mode (`Law 3b`; Neutral Natures everywhere except the 6 Pinnacle Aces, and Bianca kept at `<= 6` IV / `<= 16` scattered EVs).
- **Normal Mode:** Full-game **Edge EXP Level Caps ON** (Unova `13→62`, Johto Gyms `66→80` [+2/badge with dynamic badge scaling], Johto Victory Road `87`, Indigo Plateau `90`, and Mt. Silver Red `95`; **every major capped boss Ace sits `+1` above your cap** — `14→53`, `58`, `63`, Johto `67→81`, `88`, `91`, Red `96`), **Forced Set** (Battle Style hidden in Options), **Native No Bag Items in Trainer Battles** (BW2 native `client->noItemFlag` on human player clients; Wild battles allow Poké Balls), brisk Law 17 route pacing (`2.59` avg mons & `7.9%` items overall — Unova `2.63`/`6.9%`, Johto `2.47`/`11.0%`, `0` 6-mon route teams), and organic middle-tier `TR3D` IV/EV progression (`4–16` IV / `0–88` EV early ramping into `384–468` EVs on late iconic bosses, with `31 IV / 508 EV` strictly reserved for at most one Pinnacle Ace on Iris, Cynthia, Lance, Hilda, Hilbert & Red; Bianca kept at `<= 12` IV / `<= 40` scattered EVs).
- **Challenge Mode:** Shares the **exact same Edge EXP Level Cap table as Normal** (`13→62` Unova, `66→80→87→90` Johto, `95` Mt. Silver Red) so B2W2's native `+1..+4` zone bonus levels (`+1/+1/+2/+2/+3/+3/+4/+4` Unova, `+4` Johto & postgame, zero Unova `+5` leaks) stay **active above your cap** (boss Aces reach `+1..+4` above your cap, up to **Lv 99** Mt. Silver Red), **Forced Set** (Battle Style hidden in Options), **Native No Bag Items in Trainer Battles** (BW2 native `client->noItemFlag` enabled strictly on human player clients `clientType == 0` in Trainer battles; AI clients untouched; Wild battles still allow Poké Balls), B2W2 `+1..+4` native zone enemy level scaling with recalculated stats (all 18 boss headers share `aiFlags = 0x07` Basic+CheckBadMove+Expert + native BW2 AI), all **18/18 dedicated Unova Challenge boss pairs (`tr_764..781`)** upgraded with `+1` synergy slot on 11 first-clear fights (`4→5→5→6→6→6→6→6` Gyms, `6`-mon E4 R1), **19 inline Challenge boss rosters (`tr_931..949`)** covering Unova climax/postgame & Johto Gyms/E4/Lance/Red/Silver/Lysandre, **60 curated Challenge route sets (`tr_871..930`)**, full competitive held items, distinct Challenge-exclusive roster/Mega threats, and strictly escalated competitive Natures, IVs & **508 effective EVs** from Split 7 (`Lv >= 44`) through Mt. Silver Red (**`TR3D` @ `a/0/9/2[1329]` + 57/57 synced boss overrides in `a/0/9/2[1272..1328]`**).
- **Postgame & Black Tower Progressive Curve:** After Champion Iris (player cap `62`), all Unova postgame bosses (`Alder`, `Guzma`, `Lusamine`, `Cyrus`, `King N`, `Undella Cynthia`, `Iono`, `Unova E4/Iris Rematches`) sit cleanly at **Cap 66** before sailing to Johto (`66→80→87 [Victory Road]→90 [Indigo Plateau]→95 [Red]`). Optional **Black Tower Areas 1–10 (`tr_183–202`, `504`: `Lv 62–80`, with Areas 4–10 `Lv 67–80` scaling in parallel with Johto Badges 1–8 `Cap 66→80`)** remain available throughout.

## 2. Law 13 Gym Guide & League Tactical Briefings (`a/0/0/3`)

- **Aspertia City Gym (Cheren):** *"Cheren uses Work Up to hit harder. His first boost also restores HP! / Each partner gets that heal once. Try boosting after taking a hit. / Try Floccesy Ranch if you need a new partner."*
- **Virbank City Gym (Roxie):** *"Roxie leaves Toxic Spikes at your feet. Poison makes Venoshock sting twice as much! / Field - Live Amplifiers: sound moves deal 20% more damage for both sides! / Send in a grounded Poison type to soak up the spikes. A Pecha Berry cures poison once."*
- **Castelia City Gym (Burgh):** *"Climb through the cocoons to reach Burgh. Sticky Web slows newcomers. / Field - Silk Canopy: targets with lowered Speed take 20% more damage! / Clear the web or send in a flier. Save a Fire attack for Mega Scizor!"*
- **Nimbasa City Gym (Elesa):** *"Follow the catwalk to Elesa. / Field - Catwalk Spotlight: pivoting attacks hit 30% harder for both sides! / Volt Switch lets her hit you and slip away. A Ground type can break the chain. Watch for coverage!"*
- **Driftveil City Gym (Clay):** *"Clay's Gym opens in a Sandstorm. His ace gets faster in the sand! / Change the weather or bring a Water attack that strikes first."*
- **Mistralton City Gym (Skyla):** *"Hide behind the walls when the wind picks up. Skyla uses Tailwind to race ahead. / Field - Wind Tunnel: Flying-type moves deal 20% more damage for both sides! / Slow her team down or stall out the wind. Rock attacks help too!"*
- **Opelucid City Gym (Drayden):** *"Ride the dragon's head up to Drayden. His Haxorus can build speed and power. / Field - Counterweight: taking a hit first boosts your attack by 20%! / Keep the pressure on. Save an Ice attack or a Fairy type for the climb."*
- **Humilau City Gym (Marlon):** *"Hop across the lily pads to Marlon. This arena opens in steady Rain! / Rain speeds up his swimmers and powers up Water attacks for both sides. / Change the weather or bring a sturdy Grass type. Keep an eye out for Ice attacks!"*
- **Violet City Gym (Falkner):** *"Flying above the ground gives you 20% more Speed in this Gym! / Falkner can add Tailwind on top. Try priority moves to beat him."*
- **Azalea Town Gym (Bugsy):** *"After a knockout, the next partner brings two turns of double Speed! / Bugsy can send in Scizor next. Try waiting out that burst."*
- **Goldenrod City Gym (Whitney):** *"Keep landing the same attack to add 10% each turn, up to 40%! / Watch Whitney and Miltank. Block a hit to break the streak."*
- **Ecruteak City Gym (Morty):** *"Here, a burn or other status wears off after two turns on the field. / Morty can strike while it lasts. Watch out for Gengar!"*
- **Cianwood City Gym (Chuck):** *"The first time you land a contact hit each turn, you recover some HP. / Chuck loves close-range Fighting moves. Try a Rocky Helmet!"*
- **Olivine City Gym (Jasmine):** *"Jasmine's Magnezone floats on an Air Balloon. / Survive a super-effective hit and Defense rises once per partner! / Pop the balloon with a hit first. Save a special Water attack for Steelix."*
- **Blackthorn City Gym (Clair):** *"Below half HP, your opponent can't lower your stats in this Gym. / Weaken Clair's Kingdra early. You can still slow it with status."*
- **Mahogany Town Gym (Pryce):** *"Pryce's rink opens in Snow, backed by Abomasnow. His team races ahead in it. / Change the weather early. Keep a Fire or Steel attack ready."*
- **Unova Pokémon League Lobby (Elite Four & Iris):** *"The Elite Four test four pillars: Shauntal's Ghosts, Grimsley's Dark pivots, Marshal's Fighting bruisers, and Caitlin's Psychic setup--before Champion Iris's Dragons! / Read the central plaza statue for per-room briefings, stock unlimited Evo Stones and Ether at the Lobby Mart, and note post-Champ Unova rematches scale to Lv 65-66 before Johto!"*
- **Unova Pokémon League Plaza Statue (Individual E4 & Iris Briefings):** *"Engraved on the League Statue: / SW - Shauntal (Cliffhanger: <=1/3 HP +30%): Will-O-Wisp, Hex, Mega Chandelure. Bring Dark breakers! / NW - Grimsley (All In: <100% acc +20%): Knock Off, Dark pivots, Mega Absol. Bring Fairy or Fighting! / SE - Marshal (Iron Dojo: contact +20%): Guts Conkeldurr, Mega Lucario. Flying! / NE - Caitlin (Astral Chamber: her type +20%): Calm Mind sweepers, Metagross, Mega Gardevoir. Bring Dark! / Summit - Champion Iris: clean rules! Hydreigon, Mega Salamence, Haxorus! Prep Fairy, Ice, and priority moves!"*
- **Cianwood Gym Leader Intro (Chuck - Unova Champ Reactivity):** *"Chuck: Ooomph! Stopping my waterfall just as I hit my stride?! / Hold on--that posture! You're the new Unova Champion who crossed the sea! / Wahahah! Then I won't hold back a single ounce of power! Let's battle!"*
- **Olivine Gym Leader Intro (Jasmine - Unova Champ Reactivity):** *"Jasmine: Thank you again for helping Amphy at the Lighthouse, Champion... / Word of your Unova League triumph already sailed into Olivine Harbor. / I am Jasmine, master of the...clang! Steel type! Please, show me the bond that carried you across Unova!"*
- **Ecruteak Gym Leader Intro (Morty - Unova Champ Reactivity):** *"Morty: Welcome to Ecruteak, Champion of Unova. I foresaw a traveler from across the sea walking through our fog. / Here, we train to stand worthy before the rainbow-hued guardian of the skies. / Show me the strength that conquered Unova's League--let our spirits clash!"*
- **Violet Gym Leader Intro (Falkner - Unova Champ Reactivity):** *"Falkner: So you're the Unova Champion everyone in Violet City talks about! / I'm Falkner! My father's cherished bird Pokémon have trained for a clash like this--no matter how many Johto Badges you hold, we'll meet you at full height!"*
- **Azalea Gym Leader Intro (Bugsy - Unova Champ Reactivity):** *"Bugsy: Whoa--Unova's Champion right here in Azalea Town! Burgh told me all about your Castelia Gym battle! / I'm Bugsy, the walking encyclopedia of Bug-type Pokémon! Let me test my latest research against a real Champion!"*
- **Goldenrod Gym Leader Intro (Whitney - Unova Champ Reactivity):** *"Whitney: Ooh! You're that super-famous Champion from Unova, aren't you?! / Hi, I'm Whitney! My Pokémon are totally cute AND totally tough--I've been dying to test them against a Champion! I'm warning you--I'm really good!"*
- **Mahogany Gym Leader Intro (Pryce - Unova Champ Reactivity):** *"Pryce: So the young Champion of Unova has braved Johto's winter chill. / I have trained Pokémon for fifty years through storms fiercer than any title. / I, Pryce--the Teacher of Winter's Harshness--shall test your resolve!"*
- **Blackthorn Gym Leader Intro (Clair - Unova Champ Reactivity):** *"Clair: So Unova's Champion finally faces Blackthorn's Dragon Master. / Drayden and Iris may boast of Unova's dragons, but Johto's Dragon Clan bows to no one--not even the Elite Four! / Come! I will meet you at full power!"*
- **Nimbasa Cameo Intro (Valerie - Mega Mawile Showcase):** *"Oh! Do forgive me... I nearly fluttered right into you. Oh, if it / isn't a young Trainer... Have you come to challenge Elesa? I am / Valerie. I lead the Gym in Laverre City, far away in Kalos. I design / dresses, too. I came all this way to see Elesa's runway. Her Gym is a / stage of spotlights, and the very air crackles there. Every step on it / feels... electric. So captivating... ... ... ... ... ... ... Ah... Do / forgive me. I was picturing my dresses beneath those lights. Before / you walk out onto her stage, may I see how you carry yourself against / my Mega Mawile? The elusive Fairy may appear frail as a breeze... But / it is strong. Shall we begin?"*
- **Nimbasa Cameo Intro (Wattson - Mega Manectric Showcase):** *"Wahahahah! I'm Wattson, Gym Leader of Mauville City, way over in Hoenn! / I came to see Elesa's show, but these games have me all fired up! / You look like you've got some spark--let's see how you handle my / Mega Manectric! How about a battle?"*
- **Undella Cameo Intro (Misty - Mega Gyarados Showcase):** *"Hey! You there! You look like a Trainer with guts! I'm Misty, the / Gym Leader of Cerulean City in Kanto! I came to Unova for the World / Tournament, but this beach... Undella's water is perfect for my / Pokémon! So how about a battle against my Mega Gyarados? Don't / expect me to go easy--my policy is an all-out offensive with Water-type / Pokémon!"*
- **Humilau Cameo Intro (Nessa - Mega Blastoise G Showcase):** *"Hey there! I'm Nessa, the Water-type Gym Leader from Galar. Humilau's sea / is amazing! I just had to come see it for myself. You look like you can / handle a real battle--let's see if you can weather my Mega Blastoise! / My Water types and I will sink you like a stone!"*
- **Shopping Mall Nine Cameo Intro (Diantha - Mega Gardevoir Showcase):** *"I'm Diantha, Champion of Kalos. Care for a battle? / My Diancie has a Power Herb. Meteor Beam can fire at once! Can you shield yourself in time? / Win and I'll share a Power Herb. My Mega Gardevoir is ready!"*
- **Opelucid Cameo Intro (Leon - Mega Charizard G Showcase):** *"Hey there! I'm Leon, the Champion of the Galar region! I heard Opelucid / got frozen over, so I came to lend a hand. Looks like you beat me to it! / Now I've just got to battle you. Mega Charizard and I are ready. / Let's have a champion time!"*
- **Goldenrod Radio Tower Briefing (Calem - Lysandre & Yveltal Warning):** *"Calem: This is it--the final battle to save Johto! Lysandre leads with / brutal physical pressure and Mega Gyarados before unleashing Yveltal's / Dark Aura. Bring Fairy, Electric, or Rock coverage--are you ready?"*

## 3. Law 13 Verified Counterplay Curriculum (62 Milestones)

Targets are suggested training levels. Easy has no cap. Normal and Challenge limits depend on badges and story flags. Use SELECT to change seasons. Each first-encounter note treats linked maps as one area.

| Milestone | Split / Target | Normal / Challenge ceilings | Tier 1–2 preparation options |
|---|---|---|---|
| **Cheren (Aspertia Gym)** | Split 0 / Lv 13 | 13 / 13 | **Riolu** (Floccesy Ranch (Inner) (enc_45), Counter, Quick Attack, Force Palm)<br>Use Force Palm against Patrat. Keep Riolu healthy for Counter after a survivable Quick Attack. Fake Out flinches on entry.<br>**Machop** (Floccesy Ranch (Inner) (enc_45), Low Kick, Mach Punch, Karate Chop)<br>Bulky early Fighting STAB that shrugs off early Normal hits. Use Karate Chop against Patrat.<br>**Rookidee** (Route 20 (enc_129), Taunt, Peck, Hone Claws)<br>**Mareep** (Floccesy Ranch (Inner) (enc_45), Thunder Wave, Growl, ThunderShock)<br>**First encounter** — Keep Route 20 and Pledge Grove available if the Ranch roll misses. Riolu also appears in Pledge Grove. Machop can use Low Kick with either ability. Stamina helps Rookidee take hits, but either ability lets it use Taunt. |
| **Roxie (Virbank Gym)** | Split 1 / Lv 18 | 18 / 18 | **Magnemite** (Virbank Complex (Outer) (enc_46), Magnet Bomb, Spark, Light Screen)<br>Magnemite ignores Toxic Spikes. Salandit can still poison it with Corrosion and Toxic, and Ember hits hard. Use Magnet Bomb against Glimmet.<br>**Koffing** (Virbank Complex (Outer) (enc_46), Clear Smog, Sludge, Incinerate, optional TM12)<br>Neutralizing Gas lets grounded Koffing absorb Toxic Spikes. Levitate prevents this. Clear Smog removes boosts. Use Incinerate against Whirlipede.<br>**Growlithe** (Virbank Complex (Outer) (enc_46), Flame Wheel, Leer)<br>Use Fire attacks against Whirlipede. Intimidate helps against physical attacks, but Flash Fire also works. Use Flame Wheel against Whirlipede.<br>**Timburr** (Virbank Complex (Outer) (enc_46), Low Kick, Rock Throw, Drain Punch, optional TM12)<br>Guts raises Attack when poisoned. With Iron Fist, keep Timburr healthy and use Drain Punch. Use Rock Throw against Whirlipede.<br>**Psyduck** (Floccesy Ranch (Inner) (enc_45), Water Pulse, Confusion, Disable)<br>At Lv 16, use Water Pulse against Salandit. Special hits also avoid activating Toxic Debris on Glimmet.<br>**Lechonk** (Route 20 (enc_129), Mud Shot, Covet, Disarming Voice)<br>Use Mud Shot against Glimmet. It hits both weaknesses without triggering Toxic Debris. Avoid Brick Break from Sneasel on Challenge.<br>**First encounter** — The four Virbank Complex options share one roll. Route 20 Lechonk can use Mud Shot against Glimmet. Floccesy Ranch gives a separate chance at Psyduck. Save the hidden Ability Capsule in Virbank Complex for Levitate Koffing if you need to remove Toxic Spikes. |
| **Burgh (Castelia Gym)** | Split 2 / Lv 24 | 24 / 24 | **Fletchinder** (Castelia Park (enc_1), Flame Charge, Incinerate, Wing Attack, Acrobatics, optional TM17)<br>Fire/Flying is immune to Sticky Web & 4x resists Bug/Grass. Use Incinerate against Scizor.<br>**Growlithe** (Virbank Complex (Outer) (enc_46), Flame Wheel, Fire Fang, Reversal)<br>Use Fire Fang against Mega Scizor. Chip Dwebble first. Use Flame Wheel against Scizor.<br>**Golbat** (Castelia Sewers 1 (enc_37, catch Zubat), Wing Attack, Confuse Ray, Bite, optional TM12)<br>Poison/Flying 4x resists Bug & Grass and is immune to Sticky Web, switching safely into Leavanny and Ribombee. Use Wing Attack against Leavanny.<br>**Roggenrola** (Relic Passage (Castelia Side) (enc_81), Rock Blast, Smack Down, Iron Defense, optional TM39)<br>Challenge Ribombee holds a Focus Sash. Rock Blast can break it and hit again. Rock Tomb alone leaves it alive from full HP. Avoid Bullet Punch. Use Smack Down against Ribombee.<br>**Drilbur** (Relic Passage (Castelia Side) (enc_81), Rapid Spin, Rock Tomb, Dig)<br>25% Dust Cloud catch providing Rapid Spin Sticky Web removal plus Rock coverage for Ribombee. Use Rock Tomb against Ribombee.<br>**Koffing** (Castelia Sewers 2 (enc_38), Incinerate, Clear Smog, Sludge)<br>Poison/Fire retype whose Neutralizing Gas suppresses opposing abilities while it stays in battle. Use Incinerate against Scizor.<br>Pidgeotto from Castelia Park learns Defog at Lv 24. Vigoroth with Vital Spirit can switch into Sleep Powder in Challenge mode. |
| **Elesa (Nimbasa Gym)** | Split 3 / Lv 30 | 30 / 30 | **Krokorok** (Desert Resort (Inner) (enc_11, catch Sandile), Bulldoze, Crunch, Sand Tomb)<br>Ground immunity hard-stops Volt Switch chains + Intimidate checks Zebstrika. Use Bulldoze against Zebstrika.<br>**Vibrava** (Relic Castle (1F) (enc_12, catch Trapinch), Earth Power, Rock Slide, Bulldoze)<br>Ground/Dragon resists Fire & Electric, stops Volt Switch cold. Use Earth Power against Zebstrika.<br>**Gligar** (Desert Resort (Outer) (enc_10), Acrobatics, U-turn)<br>**Lilligant** (Route 16 (Main) (enc_125, catch Petilil), Giga Drain, Quiver Dance, Stun Spore) |
| **Clay (Driftveil Gym)** | Split 4 / Lv 35 | 35 / 35 | **Azumarill** (Floccesy Ranch (Inner) (enc_45, catch Azurill), Aqua Jet, Aqua Tail, Rain Dance)<br>Use Aqua Jet for priority against Excadrill. Rain Dance clears sand and boosts Water moves. Use Aqua Tail against Excadrill.<br>**Ferroseed** (Route 5 (Main) (enc_106), Iron Defense, Gyro Ball, Leech Seed)<br>**Roselia** (Pledge Grove (Early Forest) (enc_135, catch Budew), Giga Drain, Toxic Spikes, Sleep Powder)<br>Use Giga Drain against Seismitoad.<br>**Palpitoad** (Lostlorn Forest (enc_126, catch Tympole), Muddy Water, Bulldoze, Rain Dance)<br>Water/Ground resists Rock/Steel and overwrites Sand with level-up Rain Dance. Use Muddy Water against Hippowdon. |
| **Skyla (Mistralton Gym)** | Split 5 / Lv 41 | 41 / 41 | **Magnezone** (Virbank Complex (Outer) (enc_46, catch Magnemite), Discharge, Flash Cannon, Thunder Wave)<br>4x resists Flying STAB & Volt Switches cleanly around Tailwind. Use Discharge against Swanna.<br>**Galvantula** (Chargestone Cave (1F) (enc_20, catch Joltik), Thunder, Bug Buzz, Volt Switch)<br>Fast Electric STAB threatens Skyla's entire Flying core. Use Thunder against Swanna.<br>**Ferrothorn** (Route 5 (Main) (enc_106, catch Ferroseed), Gyro Ball, Power Whip, Leech Seed)<br>Walls physical Flying attackers & stalls out Tailwind turns with Protect. Use Gyro Ball against Altaria.<br>**Gigalith** (Relic Passage (Castelia Side) (enc_81, catch Roggenrola), Rock Slide, Stealth Rock, Explosion)<br>Stealth Rock punishes Skyla's pivots & Rock Slide cleans Flying threats. Use Rock Slide against Talonflame. |
| **Drayden (Opelucid Gym)** | Split 6 / Lv 47 | 47 / 47 | **Clefable** (Route 13 (enc_121, catch Clefairy), Moonblast, Encore, Moonlight)<br>Fairy immunity stops Outrage/Dragon Claw cold. Use Moonblast against Goodra.<br>**Weavile** (Route 11 (enc_119, catch Sneasel), Ice Shard, Icicle Crash, Night Slash)<br>Priority Ice Shard stops +1 Dragon Dance Haxorus & Flygon. Use Icicle Crash against Flygon.<br>**Skarmory** (Reversal Mountain (Caldera 1) (enc_48), Roost, Steel Wing, Spikes)<br>**Jellicent** (Virbank Complex (Outer) (enc_46, catch Frillish), Will-O-Wisp, Hex, Recover) |
| **Marlon (Humilau Gym)** | Split 7 / Lv 52 | 52 / 52 | **Gastrodon** (Castelia Sewers 1 (enc_37, catch Shellos), Earth Power, Recover, Toxic)<br>Storm Drain completely walls Water STAB & gains +1 Sp.Atk. Use Earth Power against Carracosta.<br>**Amoonguss** (Lostlorn Forest (enc_126, catch Foongus), Giga Drain, Spore, Sludge Bomb)<br>Resists Water/Electric/Fighting & puts Swift Swim sweepers to sleep. Use Giga Drain against Carracosta.<br>**Torkoal** (Reversal Mountain (Caldera 1) (enc_48), Lava Plume, Earth Power, Protect)<br>Drought overwrites Drizzle immediately, cutting Swift Swim speed in half. Use Earth Power against Carracosta.<br>**Eelektross** (Chargestone Cave (1F) (enc_20, catch Tynamo), Thunderbolt, Giga Drain, Volt Switch)<br>Zero weaknesses + Electric/Grass coverage melts Marlon's Rain core. Use Thunderbolt against Pelipper. |
| **Colress (Plasma Frigate)** | Split 8 / Lv 57 | 57 / 57 | **Excadrill** (Relic Passage (Castelia Side) (enc_81, catch Drilbur), Earthquake, Rock Slide, Swords Dance)<br>Mold Breaker Earthquake bypasses Rotom/Vikavolt Levitate & Magnezone Sturdy<br>**Volcarona** (Relic Castle (1F) (enc_12, catch Larvesta), Fiery Dance, Quiver Dance, Bug Buzz)<br>Fire STAB sweeps Steel/Electric squad once hazards are controlled. Use Bug Buzz against Beheeyem.<br>**Chandelure** (Celestial Tower (2F) (enc_112, catch Litwick), Flamethrower, Shadow Ball, Will-O-Wisp)<br>Special Fire/Ghost wallbreaker shreds Metagross/Beheeyem/Klinklang. Use Flamethrower against Metagross.<br>Like Avalugg, Magnezone can hit hard with Body Press even after an Attack drop. Use special Ground damage. |
| **Ghetsis (Giant Chasm)** | Split 8 / Lv 57 | 57 / 57 | **Mienshao** (Route 16 (Main) (enc_125, catch Mienfoo), High Jump Kick, U-turn, Fake Out)<br>High Jump Kick threatens Hydreigon but misses against Cofagrigus. Use U-turn to pivot. Use U-turn against Malamar.<br>**Gardevoir** (Pledge Grove (Early Forest) (enc_135, catch Ralts), Moonblast, Psychic, Calm Mind)<br>Fairy/Psychic breaks Hydreigon, Toxicroak, and Malamar cleanly. Use Moonblast against Hydreigon.<br>**Bisharp** (Route 11 (enc_119, catch Pawniard), Sucker Punch, Iron Head, Swords Dance)<br>Use Defog against hazards while Cofagrigus can block Rapid Spin. Castelia Park Pidgeotto learns Defog at Lv 24.<br>**First encounter** — Look for Mienfoo in Route 16 dark grass or Ralts in Pledge Grove. Pawniard is a separate Route 11 roll. |
| **Elite Four Shauntal (Unova League)** | Split 8 / Lv 60 | 62 / 62 | **Weavile** (Route 11 (enc_119, catch Sneasel), Icicle Crash, Night Slash, Ice Shard)<br>Use Night Slash against Chandelure.<br>**Kingambit** (Route 11 (enc_119, catch Pawniard), Iron Head, Sucker Punch, Swords Dance)<br>Use Sucker Punch against Chandelure when you expect an attack. It fails against status moves.<br>**Krookodile** (Desert Resort (Inner) (enc_11, catch Sandile), Crunch, Earthquake, Rock Slide)<br>Use Earthquake against Cofagrigus.<br>Train one party before entry. Bring Weavile and Kingambit for Shauntal and Caitlin, Mienshao for Grimsley, Togekiss and Chandelure for Marshal, and Clefable for Iris. Keep Weavile and Togekiss healthy for the champion. Level 60 is a training target. Normal Edge allows level 62.<br>**First encounter** — Take one Route 11 roll for Sneasel or Pawniard. Look for the Krookodile line in Desert Resort. |
| **Elite Four Grimsley (Unova League)** | Split 8 / Lv 60 | 62 / 62 | **Mienshao** (Route 16 (Main) (enc_125, catch Mienfoo), High Jump Kick, U-turn, Fake Out)<br>Use High Jump Kick against Krookodile.<br>**Lucario** (Floccesy Ranch (Inner) (enc_45, catch Riolu), Close Combat, Extreme Speed, Aura Sphere)<br>Use Close Combat against Scrafty.<br>**Togekiss** (Route 14 (enc_122, catch Togetic), Moonblast, Air Slash, Roost)<br>Use Moonblast against Scrafty.<br>**First encounter** — Try the Ranch for Riolu or Route 16 dark grass for Mienfoo. Save a separate encounter for Togetic. |
| **Elite Four Marshal (Unova League)** | Split 8 / Lv 60 | 62 / 62 | **Gardevoir** (Pledge Grove (Early Forest) (enc_135, catch Ralts), Moonblast, Psychic, Calm Mind)<br>Use Moonblast against Sawk.<br>**Togekiss** (Route 14 (enc_122, catch Togetic), Moonblast, Air Slash, Roost)<br>Use Moonblast against Sawk.<br>**Chandelure** (Celestial Tower (2F) (enc_112, catch Litwick), Flamethrower, Shadow Ball, Will-O-Wisp)<br>Use Flamethrower against Lucario. |
| **Elite Four Caitlin (Unova League)** | Split 8 / Lv 60 | 62 / 62 | **Kingambit** (Route 11 (enc_119, catch Pawniard), Iron Head, Sucker Punch, Swords Dance)<br>Use Sucker Punch against Sigilyph when it attacks. Watch for status moves.<br>**Weavile** (Route 11 (enc_119, catch Sneasel), Icicle Crash, Night Slash, Ice Shard)<br>Use Night Slash against Sigilyph.<br>**Volcarona** (Relic Castle (1F) (enc_12, catch Larvesta), Fiery Dance, Quiver Dance, Bug Buzz)<br>Use Bug Buzz against Reuniclus.<br>Like Colress’s Metagross, Caitlin’s can finish a weakened opponent with Bullet Punch. Psychic Terrain blocks priority against grounded targets while it lasts.<br>**First encounter** — Use Route 11 for Sneasel or Pawniard. Relic Castle offers a separate Larvesta roll. |
| **Champion Iris (Unova League)** | Split 8 / Lv 62 | 62 / 62 | **Weavile** (Route 11 (enc_119, catch Sneasel), Icicle Crash, Night Slash, Ice Shard)<br>Use Icicle Crash against Salamence.<br>**Clefable** (Route 13 (enc_121, catch Clefairy), Moonblast, Encore, Moonlight)<br>Use Moonblast against Hydreigon.<br>**Togekiss** (Route 14 (enc_122, catch Togetic), Moonblast, Air Slash, Roost)<br>Use Moonblast against Hydreigon.<br>**Ferrothorn** (Route 5 (Main) (enc_106, catch Ferroseed), Gyro Ball, Power Whip, Leech Seed)<br>Drayden’s Haxorus demonstrates Dragon Dance. Save priority for Iris. Expect Stealth Rock from Druddigon on Normal or Kommo-o on Challenge. |
| **Chuck (Cianwood Gym)** | Split 9 / Lv 66 | 66 / 66 | **Sigilyph** (Dreamyard (Postgame) (enc_6), Psycho Boost, Hurricane, Energy Ball, Whirlwind)<br>Keep Sigilyph healthy for Poliwrath. Use Energy Ball immediately to deny a free Belly Drum. Avoid switching into Ice Punch. Whirlwind removes a boosted opponent if you can survive the hit and it has a teammate left.<br>**Drifblim** (Reversal Mountain (Caldera 1) (enc_48), Hurricane, Psychic, Ominous Wind)<br>Switch into a predicted Close Combat from Mega Medicham. Hurricane can miss, so keep a backup.<br>**Noivern** (Dragonspiral Tower (Exterior) (enc_27), Hurricane, Psychic, Dragon Pulse)<br>Use Psychic against Annihilape. Avoid weak hits that build Rage Fist.<br> Use SELECT on the Summary moves screen to relearn Hurricane and Ominous Wind for free on Drifblim. |
| **Jasmine (Olivine Gym)** | Split 9 / Lv 68 | 68 / 68 | **Chandelure** (Celestial Tower (2F) (enc_112, catch Litwick), Flamethrower, Shadow Ball, Energy Ball)<br>Fire/Ghost wallbreaker torching Skarmory, Tinkaton, Kingambit & Mega Steelix. Use Flamethrower against Tinkaton.<br>**Houndoom** (Virbank Complex (Inner) (enc_47, catch Houndour), Overheat, Scorching Sands, Dark Pulse, Roar)<br>Use Overheat against Gholdengo. Roar forces out a Swords Dance user if you can take a hit and another foe remains.<br>**Zebstrika** (Route 3 (Unova) (enc_101), Overheat, High Horsepower, Thunderbolt)<br>Use Overheat against Magnezone to break its Air Balloon and Sturdy. Only use High Horsepower after the balloon pops.<br>Iris uses Stealth Rock on Normal. Clear it before Skarmory forces repeated switches with Whirlwind. |
| **Morty (Ecruteak Gym)** | Split 9 / Lv 70 | 70 / 70 | **Banette** (Strange House (1F) (enc_61), Poltergeist, Sucker Punch, Psychic)<br>Use Poltergeist against Drifblim. Strike before the target consumes its held item.<br>**Obstagoon** (Route 9 (Main) (enc_118), Night Slash, Shadow Ball, Seed Bomb, Taunt)<br>Use Night Slash against Drifblim. Use Taunt to stop Drifblim from setting up.<br>**Delcatty** (Castelia Park (enc_1, catch Skitty), Moonblast, Shadow Ball, Ice Beam)<br>Use Moonblast against Dusknoir. |
| **Falkner (Violet Gym)** | Split 9 / Lv 72 | 72–80 / 72–80 | **Abomasnow** (Giant Chasm (Crater 2) (enc_34), Blizzard, Rock Slide, Wood Hammer)<br>Use Blizzard against Gliscor. Avoid switching into U-turn.<br>**Froslass** (Giant Chasm (Entrance Cave) (enc_33), Blizzard, Thunderbolt, Alluring Voice, Will-O-Wisp)<br>Use Blizzard against Staraptor. Will-O-Wisp cuts Staraptor’s physical damage if it lands.<br>**Bastiodon** (Seaside Cave B1F (enc_94), Rock Wrecker, Ice Beam, Thunderbolt)<br>Use Rock Wrecker against Togekiss. Plan for a recharge turn after a hit.<br>**First encounter** — Giant Chasm gives one roll. Keep Seaside Cave available for Bastiodon. |
| **Bugsy (Azalea Gym)** | Split 9 / Lv 74 | 72–80 / 72–80 | **Bastiodon** (Seaside Cave B1F (enc_94), Rock Wrecker, Iron Head, Flamethrower)<br>Use Rock Wrecker against Yanmega. Plan for a recharge turn after a hit.<br>**Unfezant** (Route 47 (Johto) (enc_183), Sky Attack, Double-Edge, Superpower, Tailwind)<br>Use Sky Attack against Araquanid. Allow a turn to charge or equip Power Herb. Use Tailwind to give your Fire attacker a Speed advantage.<br>**Mothim** (Route 12 (Main) (enc_120), Sky Attack, Skitter Smack, Psychic)<br>Use Sky Attack against Golisopod. Allow a turn to charge or equip Power Herb.<br>As in Chuck’s Gym, punish Close Combat on the following turn while both defenses are lower. |
| **Whitney (Goldenrod Gym)** | Split 9 / Lv 78 | 72–80 / 72–80 | **Lucario** (Victory Road (Sector 2) (enc_71), Aura Sphere, Meteor Mash, Extreme Speed)<br>Aura Sphere bypasses Fluffy on Bewear. Meteor Mash threatens Clefable, but avoid switching into Flamethrower.<br>**Annihilape** (Route 42 (Johto) (enc_163), Close Combat, Outrage, Earthquake)<br>Use Close Combat against Miltank before it stacks Curse. Scrappy lets Body Slam hit Ghost types.<br>**Primarina** (Lake of Rage (Johto) (enc_165), Hydro Pump, Moonblast, Ice Beam, Encore)<br>Use Moonblast on Mega Lopunny after a safe entry. Special damage also avoids Rocky Helmet on Bewear. Use Encore after Calm Mind to create a switch opportunity.<br>For a late replacement, Victory Road Lucario starts at Lv 56–58. The League shop sells Rare Candies for ₽1,200 each. On the Summary moves screen, press SELECT to relearn Aura Sphere and Extreme Speed for free. |
| **Pryce (Mahogany Gym)** | Split 9 / Lv 76 | 72–80 / 72–80 | **Sirfetch'd** (Ilex Forest (Johto) (enc_178), Meteor Assault, First Impression, Brave Bird, Defog)<br>Use Meteor Assault against Glalie. Plan for a recharge turn after a hit. Sunny Day ends snow and stops Slush Rush. Use Defog to remove Aurora Veil. Watch for Ice coverage.<br>**Beartic** (Ice Path (B3F) (enc_211), Superpower, Stone Edge, Ice Hammer)<br>Use Superpower against Weavile.<br>**Blaziken** (Route 35 (Johto) (enc_155), High Jump Kick, Flare Blitz, Stone Edge)<br>Use Flare Blitz against Abomasnow.<br>Watch Vanilluxe set Aurora Veil. Change the weather before the screen goes up or use Brick Break afterward. |
| **Clair (Blackthorn Gym)** | Split 9 / Lv 80 | 72–80 / 72–80 | **Altaria** (Route 44 (Johto) (enc_166), Draco Meteor, Moonblast, Ice Beam)<br>Use Ice Beam against Garchomp.<br>**Haxorus** (Dragonspiral Tower (2F) (enc_29), Outrage, Iron Tail, Earthquake, Taunt)<br>Use Outrage against Druddigon. Taunt stops further Dragon Dance attempts.<br>**Sceptile** (Flower Paradise (enc_136), Draco Meteor, Leaf Storm, Air Slash)<br>Use Draco Meteor against Dragalge. Avoid switching into Sludge Bomb. |
| **Elite Four Will (Indigo Plateau)** | Split 9 / Lv 88 | 90 / 90 | **Grimmsnarl** (Dark Cave (South) (enc_204), Darkest Lariat, Play Rough, Hammer Arm, Thunder Wave)<br>Use Darkest Lariat against Farigiraf. Use Thunder Wave to slow Latios. Avoid Magic Bounce.<br>**Ariados** (Route 37 (Johto) (enc_157), Megahorn, Night Slash, Shadow Sneak)<br>Use Megahorn against Latios.<br>**Spiritomb** (Bell Tower (3F) (enc_190), Foul Play, Ominous Wind, Rock Tomb)<br>Use Foul Play against Bronzong.<br>**Tyranitar** (Johto Victory Road (1F) (enc_198), Crunch, Stone Edge, Rock Slide)<br>Use Crunch against Xatu. Psychic cannot hit Tyranitar, but U-turn can punish a switch. Sand also chips teammates.<br>Clefable at Whitney’s Gym demonstrates Calm Mind setup. Bring Haze, Taunt, or physical Dark breakers. One team for all five battles is Tyranitar for Will, Chimecho and Claydol for Koga, Drifblim for Bruno, Lucario for Karen and Abomasnow for Lance. Catch Tyranitar at Lv 77–81 on Johto Victory Road 1F. Train all six before entering. |
| **Elite Four Koga (Indigo Plateau)** | Split 9 / Lv 88 | 90 / 90 | **Chimecho** (Whirl Islands (B1F) (enc_216), Extrasensory, Flash Cannon, Recover)<br>Use Extrasensory against Crobat and Mega Beedrill. Flash Cannon hits Glimmora without activating Toxic Debris. Use Recover on a safe turn to stay healthy for Crobat.<br>**Claydol** (Tohjo Falls (enc_187), Psycho Boost, Earth Power, AncientPower)<br>Use Earth Power against Glimmora.<br>**Sigilyph** (Dreamyard (Postgame) (enc_6), Psycho Boost, Hurricane, Energy Ball, Whirlwind)<br>Reuse Sigilyph from Chuck. Psycho Boost hits Crobat. Switch out to reset the Special Attack drop.<br>**Jynx** (Castelia Park (enc_1), Psychic, Blizzard, Hyper Voice)<br>Use Blizzard against Crobat. Avoid switching into U-turn.<br>Clair’s Druddigon shows how Stealth Rock punishes switching. Hit Glimmora on the special side to avoid adding Toxic Spikes. Claydol starts at Lv 58–62. Train it before entering the League if you want Earth Power for Glimmora. Chimecho starts at Lv 58–62 in Whirl Islands B1F. In summer, catch Jynx at Lv 68–72 on Ice Path B2F instead of raising Smoochum. |
| **Elite Four Bruno (Indigo Plateau)** | Split 9 / Lv 89 | 90 / 90 | **Noctowl** (Route 35 (Johto) (enc_155), Psychic, Hurricane, Moonblast)<br>Use Hurricane against Buzzwole. Avoid switching into Ice Punch.<br>**Drifblim** (Reversal Mountain (Caldera 1) (enc_48), Hurricane, Psychic, Ominous Wind, Strength Sap)<br>Use Hurricane against Annihilape. Avoid switching into Rage Fist. Use Haze to reset Bulk Up. Strength Sap lowers physical Attack and restores HP. Avoid Defiant.<br>**Staraptor** (Village Bridge (enc_97), Brave Bird, Superpower, Double-Edge)<br>Use Brave Bird against Hitmontop.<br>After Mega Lopunny’s Close Combat in Goldenrod, look for the same Defense drop on Hitmontop. |
| **Elite Four Karen (Indigo Plateau)** | Split 9 / Lv 89 | 90 / 90 | **Tsareena** (Pinwheel Forest (Waters) (enc_9), High Jump Kick, Play Rough, U-turn, Aromatherapy)<br>Use High Jump Kick against Weavile. Avoid switching into Triple Axel. Use Aromatherapy to clear poison from the party.<br>**Hitmonlee** (Mt. Mortar (Johto) (enc_201, spring grass, use SELECT to change season or train Route 33 Tyrogue with Attack above Defense at Lv 20), High Jump Kick, Stone Edge, Blaze Kick)<br>Use High Jump Kick against Darkrai.<br>**Drednaw** (Cherrygrove City (enc_206), Superpower, Head Smash, Wave Crash)<br>Use Wave Crash against Houndoom. Leave room for recoil.<br>**Lucario** (Victory Road (Sector 2) (enc_71), Close Combat, Extreme Speed, Aura Sphere)<br>Use Fighting STAB against Dark types and Extreme Speed against weakened foes. Use Close Combat against Weavile.<br>**First encounter** — Save the Ranch roll for Riolu or use a Fighting attack from your existing team against Dark types. |
| **Champion Lance (Indigo Plateau)** | Split 9 / Lv 90 | 90 / 90 | **Abomasnow** (Giant Chasm (Crater 2) (enc_34), Blizzard, Rock Slide, Wood Hammer)<br>Use Blizzard against Dragonite.<br>**Golem** (Dark Cave (South) (enc_204), Rock Wrecker, Skull Bash, Headlong Rush, Stealth Rock)<br>Use Rock Wrecker against Salamence. Plan for a recharge turn after a hit. Stealth Rock breaks Garchomp’s Focus Sash on entry. Dragonite ignores it with Heavy-Duty Boots.<br>**Avalugg** (Iceberg Chamber (enc_91), Mountain Gale, Stone Edge, Skull Bash)<br>Use Mountain Gale against Garchomp. |
| **Legend Trainer Red (Mt. Silver Summit)** | Split 9 / Lv 95 | 95 / 95 | **Rampardos** (Seaside Cave B1F (enc_94), Rock Wrecker, Outrage, Earthquake)<br>Bring Rampardos in safely against Mega Charizard and use Rock Wrecker. Watch for Dragon Pulse and the recharge turn.<br>**Lanturn** (Dark Cave (South) (enc_204), Thunderbolt, Hydro Pump, Ice Beam, Eerie Impulse)<br>Use Thunderbolt against Blastoise from a safe position. Expect Blastoise to move first and allow for Shell Smash. Volt Absorb blocks Pikachu’s Volt Tackle, but watch for Grass Knot. Use Rain Dance to replace sun and slow Venusaur. Eerie Impulse cuts special damage after Shell Smash.<br>**Kommo-o** (Mt. Silver Foothills (enc_142), Close Combat, Outrage, Earthquake)<br>Use Close Combat against Snorlax. Curse raises its Defense, so apply pressure early. Avoid Mewtwo and its Ice Beam.<br>**Bastiodon** (Seaside Cave B1F (enc_94), Rock Wrecker, Ice Beam, Thunderbolt)<br>Reuse Bastiodon from Falkner for Rock Wrecker against Mega Charizard. Avoid switching into sun-boosted Weather Ball. Allow for recharge.<br>**Zebstrika** (Route 3 (Unova) (enc_101), Overheat, High Horsepower, Thunderbolt)<br>Reuse Zebstrika from Jasmine. Use Thunderbolt against Blastoise on safe entry. Do not assume you can outrun a boosted target.<br>**Annihilape** (Route 42 (Johto) (enc_163), Close Combat, Outrage, Earthquake)<br>Reuse Annihilape from Whitney. Switch into Body Slam and hit Snorlax with Close Combat. Watch for Crunch.<br>Lance’s Dragonite demonstrates Extreme Speed. Pikachu can also move before ordinary priority. Keep a Ghost switch available. To save training, reuse Bastiodon, Zebstrika and Annihilape. Starting at Lv 72, 68 and 72, they need 73 more levels combined to reach Lv 95.<br>**First encounter** — If you miss Lanturn, keep an Electric attacker for Blastoise. Bring a Rock move for Charizard and a Fighting move for Snorlax. |
| **Sewers Tag Battle (Castelia Sewers)** | Split 2 / Lv 19 | 24 / 24 | **Magnemite** (Virbank Complex (Outer) (enc_46), Magnet Bomb, Spark, Light Screen)<br>Electric/Steel answer (Spark, Magnet Bomb) that drops Wingull and walls Snubbull<br>**Koffing** (Castelia Sewers 2 (enc_38), Sludge, Clear Smog, Incinerate)<br>Poison/Fire answer with Sludge against Snubbull. Switch out before Sandile uses Bulldoze.<br>**Cottonee** (Pledge Grove (Early Forest) (enc_135), Draining Kiss, Mega Drain, Fairy Wind)<br>Use Draining Kiss against Sandile.<br>**Drilbur** (Relic Passage (Castelia Side) (enc_81), Metal Claw, Dig, Rapid Spin)<br>Ground answer with Steel coverage from Metal Claw against Snubbull. Avoid switching into Wingull. |
| **Colress (Route 4 First Test)** | Split 3 / Lv 26 | 30 / 30 | **Drilbur** (Relic Passage (Castelia Side) (enc_81), Metal Claw, Dig, Rapid Spin)<br>Dig threatens Magnemite, Metang and Klink. Switch out against a boosted Elgyem.<br>**Oinkologne** (Route 20 (enc_129), Dig, Headbutt, Disarming Voice)<br>Use Dig against Klink.<br>**Arcanine** (Virbank Complex (Outer) (enc_46), Flame Wheel, Fire Fang, Reversal)<br>Intimidate softens Metang and Klink. Use Fire Fang against Steel types. Use Flame Wheel against Metang.<br>The listed sets work by Lv 24 before the roadblock. Let Growlithe learn Fire Fang at Lv 21 before using the Fire Stone. |
| **Battle Subway Bosses Ingo & Emmet (Tag Battle)** | Split 3 / Lv 27 | 30 / 30 | **Tympole** (Lostlorn Forest (enc_126), Muddy Water, Mud Shot, Uproar)<br>Use Muddy Water against Carkol.<br>**Trapinch** (Route 4 (enc_104), Dig, Rock Slide, Crunch)<br>Use Dig against Bellibolt.<br>**Gurdurr** (Virbank Complex (Outer) (enc_46), Drain Punch, Rock Tomb, Chip Away)<br>Use Drain Punch against Boldore. |
| **Sage Rood (Driftveil Old Plasma)** | Split 4 / Lv 32 | 35 / 35 | **Zoroark** (Lostlorn Forest (enc_126), Dark Pulse, Hex, Incinerate)<br>Use Dark Pulse against Bronzor.<br>**Magneton** (Desert Resort (Outer) (enc_10), Zap Cannon, Flash Cannon, Mirror Shot, Thunder Wave)<br>Use Zap Cannon against Slowking. Its low accuracy makes this a risky play. Use Thunder Wave to slow a fast attacker.<br>**Klang** (Virbank Complex (Outer) (enc_46), Wild Charge, Iron Head, ViceGrip)<br>Use Wild Charge against Swoobat. |
| **Plasma Frigate Tag Battle (Driftveil Harbor)** | Split 4 / Lv 35 | 41 / 41 | **Rhydon** (Relic Castle (Chamber 1) (enc_14), Drill Run, Hammer Arm, Rock Slide)<br>Use Drill Run against Seviper.<br>**Swanna** (Driftveil Drawbridge (Wings) (enc_96), Scald, Alluring Voice, Air Slash)<br>Use Alluring Voice against Pangoro.<br>**Whimsicott** (Route 16 (Main) (enc_125), Dazzling Gleam, Giga Drain, Gust)<br>Use Dazzling Gleam against Pangoro for 4× damage. |
| **Rival Hugh #4 (Undella Town)** | Split 6 / Lv 43 | 47 / 47 | **Tsareena** (Route 6 (enc_107), High Jump Kick, Seed Bomb, Play Rough)<br>Use High Jump Kick against Bouffalant.<br>**Poliwrath** (Floccesy Ranch (Pond) (enc_44), Drain Punch, Liquidation, Bulldoze)<br>Use Drain Punch against Scrafty.<br>**Electivire** (Mistralton Cave (2F) (enc_109), Close Combat, ThunderPunch, Bulldoze)<br>Use ThunderPunch against Unfezant on all three teams. |
| **Sage Zinzolin (Opelucid Siege)** | Split 7 / Lv 51 | 52 / 52 | **Beartic** (Route 7 (Main) (enc_111, winter shimmering grass — Cubchoo), Superpower, Rock Slide, Thrash)<br>Use Superpower against Weavile.<br>**Drednaw** (Route 14 (enc_122), Superpower, Rock Slide, Liquidation)<br>Use Superpower against Cetitan.<br>**Tinkaton** (Chargestone Cave (B2F) (enc_22), Gigaton Hammer, Brick Break, Play Rough)<br>Use Gigaton Hammer against Abomasnow.<br>**Lucario** (Floccesy Ranch (Inner) (enc_45, catch Riolu), Close Combat, Extreme Speed, Aura Sphere)<br>Close Combat pressures Ice types. Use Extreme Speed after breaking a Focus Sash. Use Close Combat against Weavile.<br>**First encounter** — Outside winter, look for the Tinkaton line in Chargestone Cave or the Lucario line at the Ranch. |
| **Shadow Triad (Opelucid Ambush)** | Split 7 / Lv 50 | 52 / 52 | **Tsareena** (Route 6 (enc_107), High Jump Kick, Play Rough, Bounce)<br>Use High Jump Kick against Bisharp.<br>**Electivire** (Mistralton Cave (2F) (enc_109), Close Combat, Bulldoze, Fire Punch)<br>Use Close Combat against Weavile.<br>**Scrafty** (Route 4 (enc_104), High Jump Kick, Crunch, Incinerate)<br>Use High Jump Kick against Zoroark. |
| **Sage Zinzolin (Plasma Frigate Bridge)** | Split 7 / Lv 52 | 57 / 57 | **Magmortar** (Reversal Mountain (Interior 1) (enc_49, shimmering grass — Magmar), Overheat, Focus Blast, Rock Slide)<br>Use Overheat against Abomasnow.<br>**Crabominable** (Seaside Cave 1F (enc_93), Close Combat, Stone Edge, Ice Hammer)<br>Use Close Combat against Cetitan.<br>**Salazzle** (Reversal Mountain (Caldera 1) (enc_48), Flamethrower, Sludge Bomb, Encore)<br>Use level-up Flamethrower against Abomasnow and Avalugg. Encore punishes a support turn.<br>**Magnezone** (Virbank Complex (Outer) (enc_46, catch Magnemite), Discharge, Flash Cannon, Thunder Wave)<br>Use Steel attacks on the Ice types. Beware of Ground coverage. Use Flash Cannon against Weavile.<br>**First encounter** — A Magnemite from Virbank can supply Steel damage if the Reversal Mountain roll misses. |
| **Shadow Triad (Plasma Frigate Deck)** | Split 7 / Lv 52 | 57 / 57 | **Charizard** (Reversal Mountain (Interior 1) (enc_49), Overheat, Focus Blast, Draco Meteor)<br>In the first two battles, use Focus Blast against Bisharp.<br>**Houndoom** (Virbank Complex (Inner) (enc_47), Overheat, Scorching Sands, Dark Pulse)<br>Save Dark Pulse for Gengar in the third battle.<br>**Salazzle** (Reversal Mountain (Caldera 1) (enc_48), Overheat, Sludge Wave, Dragon Pulse)<br>In the first two battles, use Overheat against Accelgor.<br>**Arcanine** (Virbank Complex (Outer) (enc_46), Flame Wheel, Fire Fang, Reversal)<br>Use Fire Fang against Escavalier in the second battle.<br>**First encounter** — Houndour and Growlithe share the Virbank roll. Save a separate Reversal Mountain encounter for a Fire attacker. |
| **Rival Hugh #5 (Victory Road)** | Split 8 / Lv 59 | 62 / 62 | **Golurk** (Victory Road (Sector 1) (enc_31), Headlong Rush, Hammer Arm, Stone Edge)<br>Use Stone Edge against Unfezant. A miss can leave Golurk exposed.<br>**Breloom** (Victory Road (Sector 3) (enc_72), Superpower, Power Whip, Bulldoze)<br>Use Superpower against Bouffalant. Sap Sipper absorbs Power Whip and raises its Attack.<br>**Swampert** (Chargestone Cave (B1F) (enc_21), Headlong Rush, Wave Crash, Hammer Arm, Protect)<br>Use Headlong Rush against Boltund. Use Protect to scout a Choice lock.<br>**First encounter** — Treat Victory Road as one roll. Keep the Chargestone Cave Swampert line in reserve. |
| **Lt. Surge (Virbank Gym Cameo)** | Split 1 / Lv 16 | 18 / 18 | **Lechonk** (Route 20 (enc_129), Mud Shot, Covet, Disarming Voice)<br>Use Mud Shot against Voltorb. Switch Lechonk out against Pikachu to avoid Grass Knot and Brick Break.<br>**Sunkern** (Route 20 (enc_129), Mega Drain, Leech Seed, Ember)<br>Seed Voltorb and recover with Mega Drain while resisting Electric attacks. Use Ember against Voltorb.<br>**Sewaddle** (Route 20 (enc_129), Razor Leaf, Bug Bite, Tackle)<br>**Budew** (Pledge Grove (Early Forest) (enc_135), Mega Drain, Acid, Growth)<br>**First encounter** — Route 20 gives one roll. Budew in Pledge Grove gives you a separate chance to resist both of Pikachu’s coverage moves. |
| **Dawn (Pokéstar Studios Cameo)** | Split 2 / Lv 21 | 24 / 24 | **Lechonk** (Route 20 (enc_129), Mud Shot, Covet, Disarming Voice)<br>Ground typing blocks Nuzzle. Mud Shot hits Pachirisu and Quilava.<br>**Magnemite** (Virbank Complex (Outer) (enc_46), Magnet Bomb, Spark, Light Screen)<br>Resist Taillow’s attacks and answer with Spark. Avoid Quilava.<br>**Glimmet** (Virbank Complex (Inner) (enc_47), AncientPower, Acid Spray, Rock Tomb)<br>Rock/Poison answer (AncientPower, Acid Spray) that punishes Taillow<br>**Mareep** (Floccesy Ranch (Inner) (enc_45), Thunder Wave, Growl, ThunderShock)<br>Use Electric damage against Taillow. Avoid giving it a status boost. Use ThunderShock against Taillow.<br>The listed sets work at Lv 18 after Roxie. Lechonk has its listed moves by Lv 16.<br>**First encounter** — Take one Virbank roll for Magnemite or Glimmet. Route 20 Lechonk and Floccesy Ranch Mareep give separate chances. |
| **Valerie (Old Nimbasa Gym Cameo)** | Split 3 / Lv 28 | 30 / 30 | **Arcanine** (Virbank Complex (Outer) (enc_46), Fire Fang, Flame Wheel, Bulldoze)<br>Use Fire Fang against Mawile.<br>**Scovillain** (Route 16 (Main) (enc_125), Flamethrower, Zen Headbutt, Bullet Seed)<br>Use Flamethrower against Mawile.<br>**Mawile** (Relic Passage (Castelia Side) (enc_81), Metal Claw, Incinerate, optional TM31)<br>Use Metal Claw against Sylveon. |
| **Wattson (Nimbasa City Cameo)** | Split 3 / Lv 28 | 30 / 30 | **Hippopotas** (Desert Resort (Outer) (enc_10), Dig, Take Down)<br>Use Dig against Elekid. Watch for Ice Punch on the turn you surface.<br>**Oinkologne** (Route 20 (enc_129), Dig, Take Down, Disarming Voice)<br>Use Dig against Manectric. Thick Fat softens Ice Punch and Flamethrower.<br>**Sandile** (Desert Resort (Inner) (enc_11), Bulldoze, Crunch, Sand Tomb)<br>Crunch threatens Chingling. Reflect reduces the damage. Intimidate weakens Elekid, but beware Brick Break. Bulldoze also hits your partner.<br>**Double Battle** — Chingling sets screens while Elekid attacks. Sandile learns Crunch at Lv 28. Protect it from Brick Break and Ice Punch.<br>**First encounter** — Pick one Desert Resort line and keep the Route 20 option in reserve. |
| **Clemont (Route 6 Cameo)** | Split 5 / Lv 35 | 41 / 41 | **Arcanine** (Virbank Complex (Outer) (enc_46), Flame Wheel, Fire Fang, Reversal)<br>Fire Fang hits Quilladin. Expect Iron Barbs damage and avoid Heliolisk’s Surf.<br>**Mamoswine** (Chargestone Cave (B1F) (enc_21), Ice Fang, Rock Slide, Bulldoze)<br>Use Ice Fang against Emolga. Avoid switching into Energy Ball.<br>**Sawsbuck** (Mistralton Cave (1F) (enc_108), Horn Leech, Jump Kick, Megahorn)<br>Use Jump Kick against Heliolisk. |
| **Korrina (Mistralton City Cameo)** | Split 5 / Lv 39 | 41 / 41 | **Delcatty** (Castelia Park (enc_1), Moonblast, Hyper Voice, Dazzling Gleam)<br>Use Moonblast against Hakamo-o.<br>**Lilligant** (Route 16 (Main) (enc_125), Alluring Voice, Energy Ball, Round)<br>Use Alluring Voice against Pangoro. Bullet Punch has priority.<br>**Magnezone** (Virbank Complex (Outer) (enc_46, catch Magnemite), Discharge, Flash Cannon, Thunder Wave)<br>Resist Acrobatics and use Discharge against Hawlucha. Avoid Close Combat and watch for Unburden if its berry activates.<br>**First encounter** — Castelia Park gives one roll. Keep Pledge Grove or Route 16 available for the Lilligant line. |
| **Misty (Undella Waterfront Cameo)** | Split 6 / Lv 45 | 47 / 47 | **Vikavolt** (Chargestone Cave (1F) (enc_20), Zap Cannon, Energy Ball, Bug Buzz)<br>Use Zap Cannon against Gyarados. Its low accuracy makes this a risky play.<br>**Raichu** (Castelia Park (enc_1), Thunder, Surf, Round)<br>Use Thunder against Primarina.<br>**Klinklang** (Chargestone Cave (1F) (enc_20), Wild Charge, Iron Head, Facade)<br>Use Wild Charge against Gyarados.<br>**First encounter** — Count Chargestone Cave once. Look for the Klink line at Virbank Complex instead. |
| **Nessa (Humilau Boardwalk Cameo)** | Split 7 / Lv 50 | 52 / 52 | **Porygon-Z** (Route 9 (Main) (enc_118), Thunderbolt, Tri Attack, Signal Beam)<br>Use Thunderbolt against Pelipper even if the rain ends.<br>**Jolteon** (Lostlorn Forest (enc_126, catch Eevee), Thunder, Aura Sphere, Hyper Voice)<br>While rain lasts, use Thunder against Blastoise.<br>**Lanturn** (Floccesy Ranch (Pond) (enc_44), Thunder, Scald, Signal Beam)<br>While rain lasts, use Thunder against Golisopod.<br>**Double Battle** — Pelipper supplies rain for Golisopod. Protect the target of First Impression and pressure Pelipper with Electric attacks. |
| **Diantha (Shopping Mall Nine Cameo)** | Split 7 / Lv 47 | 52 / 52 | **Tinkaton** (Chargestone Cave (B2F) (enc_22), Gigaton Hammer, Play Rough, Bulldoze, Encore)<br>Use Gigaton Hammer against Diancie. Avoid switching into Earth Power. Use Encore after a setup move.<br>**Aggron** (Mistralton Cave (1F) (enc_108), Iron Tail, Bulldoze, Stone Edge)<br>Use Iron Tail against Gardevoir. Avoid switching into Mystical Fire.<br>**Heatmor** (Reversal Mountain (Interior 1) (enc_49), Iron Tail, Cross Chop, Stone Edge)<br>Use Iron Tail against Gardevoir. Avoid switching into Focus Blast.<br>Diantha warns you about Power Herb before you accept the battle. Protect blocks damage but Meteor Beam still raises Special Attack. |
| **Leon (Thawed Opelucid Cameo)** | Split 8 / Lv 60 | 62 / 62 | **Gyarados** (Victory Road (Sector 6) (enc_75), Wave Crash, Earthquake, Power Whip)<br>Use Power Whip against Seismitoad.<br>**Bouffalant** (Route 10 (Eternatus Shrine) (enc_145), Headlong Rush, Head Charge, Stone Edge)<br>Use Headlong Rush against Aegislash. Avoid switching into Sacred Sword.<br>**Garchomp** (Victory Road (Sector 1) (enc_31), Earthquake, Outrage, Crunch)<br>Use Earthquake against Aegislash.<br>**First encounter** — Count Victory Road once. Keep Route 10 available for Bouffalant. |
| **Former Champion Alder (Floccesy Town)** | Split 9 / Lv 66 | 66–95 / 66–95 | **Talonflame** (Route 19 (enc_128, catch Fletchling), Brave Bird, Flare Blitz, Roost)<br>Fire/Flying priority breaker shredding Hawlucha, Mega Pinsir, and Kleavor cleanly. Use Flare Blitz against Pinsir.<br>**Tyranitar** (Clay Tunnel (enc_84), Stone Edge, Crunch, Earthquake)<br>Bulky Rock/Dark wall crushing Volcarona, Mega Pinsir, and Kleavor. Use Stone Edge against Volcarona.<br>**Squawkabilly** (Route 9 (Main) (enc_118), Brave Bird, Facade, U-turn)<br>Intimidate Flying pivot softening Hawlucha/Bouffalant and chunking Bug/Fighting threats. Use Brave Bird against Hawlucha. |
| **Team Skull Boss Guzma (Dreamyard)** | Split 9 / Lv 66 | 66–95 / 66–95 | **Talonflame** (Route 19 (enc_128, catch Fletchling), Brave Bird, Flare Blitz, Roost)<br>Resist First Impression and pressure Ariados with Brave Bird. Expect Focus Sash and watch for Intimidate from Masquerain.<br>**Magnezone** (Virbank Complex (Outer) (enc_46, catch Magnemite), Thunderbolt, Flash Cannon, Volt Switch)<br>Use Thunderbolt to pressure Masquerain and Golisopod without losing damage to Intimidate.<br>**Tyranitar** (Clay Tunnel (enc_84), Stone Edge, Crunch, Earthquake)<br>Use Stone Edge against Masquerain. Watch for a miss. |
| **Rival Silver #1 (Burned Tower)** | Split 9 / Lv 67 | 70 / 70 | **Bewear** (Village Bridge (enc_97), Superpower, Thrash, Earthquake)<br>Use Superpower against Feraligatr.<br>**Mienshao** (Route 14 (enc_122), Close Combat, U-turn, Knock Off)<br>Fast Fighting breaker pressuring Weavile, Magnezone & Alakazam. Use Close Combat against Weavile.<br>**Pawmot** (Pinwheel Forest (Postgame) (enc_8), Close Combat, Double Shock, Dig, Thunder Wave)<br>Use Close Combat against Weavile. Use Thunder Wave to help slower teammates. |
| **Mother Beast Lusamine (Ultra Deep Sea)** | Split 9 / Lv 66 | 66–95 / 66–95 | **Electrode** (Route 9 (Main) (enc_118), Steel Beam, Zap Cannon, Focus Blast)<br>Fast Electric/Steel breaker pressuring Clefable and Nihilego. Use Steel Beam against Nihilego.<br>**Excadrill** (Victory Road (Sector 1) (enc_31), Earthquake, Iron Head, Rock Slide)<br>Use Ground coverage on Nihilego and Steel coverage on Clefable. Use Earthquake against Nihilego.<br>**Tinkaton** (Chargestone Cave (1F) (enc_20, catch Tinkatink), Gigaton Hammer, Play Rough, Bulldoze, Stealth Rock)<br>Use Gigaton Hammer against Clefable. Set Stealth Rock to chip incoming foes. |
| **Team Galactic Boss Cyrus (Giant Chasm)** | Split 9 / Lv 66 | 66–95 / 66–95 | **Granbull** (Route 23 (enc_131), Close Combat, Play Rough, Thunder Fang)<br>Intimidate Fairy/Fighting breaker checking Mega Baxcalibur and Kingambit. Use Close Combat against Kingambit.<br>**Magnezone** (Virbank Complex (Outer) (enc_46, catch Magnemite), Thunderbolt, Flash Cannon, Volt Switch)<br>Shuts down Corviknight and Samurott while resisting Mega Baxcalibur Ice/Dragon STAB. Use Thunderbolt against Samurott.<br>**Lucario** (Victory Road (Sector 2) (enc_71), Close Combat, Meteor Mash, Extreme Speed)<br>Fast Fighting/Steel priority breaker demolishing Kingambit and Mega Baxcalibur. Use Close Combat against Kingambit. |
| **King N (N’s Castle Dragon Showdown)** | Split 9 / Lv 66 | 66–95 / 66–95 | **Granbull** (Route 23 (enc_131), Close Combat, Play Rough, Earthquake)<br>Intimidate Fairy/Fighting wall handling Zoroark and Zekrom. Use Close Combat against Zoroark.<br>**Excadrill** (Victory Road (Sector 1) (enc_31), Earthquake, Iron Head, Rock Slide)<br>Use Rock Slide on Archeops. Break Klinklang’s Air Balloon before trying Earthquake. Avoid switching into Earthquake from Archeops. Use Iron Head against Archeops.<br>**Lucario** (Victory Road (Sector 2) (enc_71), Close Combat, Meteor Mash, Extreme Speed)<br>Fast Fighting/Steel breaker punishing Zoroark, Klinklang, and Vanilluxe. Use Close Combat against Zoroark.<br>**First encounter** — Count Victory Road once. Lucario can also evolve from a Ranch Riolu. |
| **Sinnoh Champion Cynthia (Undella Villa)** | Split 9 / Lv 66 | 66–95 / 66–95 | **Clefable** (Giant Chasm (Crater 1) (enc_32), Moonblast, Flamethrower, Moonlight)<br>Fairy wall checking Spiritomb and Mega Garchomp while roasting Lucario with Flamethrower. Use Moonblast against Spiritomb.<br>**Mamoswine** (Giant Chasm (Crater 1) (enc_32), Ice Shard, Icicle Crash, Earthquake)<br>Priority Ice Shard + Ground STAB revenge-killing Mega Garchomp and pressuring Togekiss/Lucario. Use Icicle Crash against Garchomp.<br>**Magnezone** (Virbank Complex (Outer) (enc_46, catch Magnemite), Thunderbolt, Flash Cannon, Volt Switch)<br>Walls Glaceon and Togekiss while frying Flame Orb Milotic with Thunderbolt<br>**First encounter** — Keep Virbank Complex available for Magnemite and use a separate ice cave for the Mamoswine line. |
| **Team Flare Boss Lysandre (Radio Tower)** | Split 9 / Lv 80 | 80 / 80 | **Lanturn** (Dark Cave (South) (enc_204), Thunderbolt, Hydro Pump, Ice Beam)<br>In the first battle, use Thunderbolt against Gyarados. Avoid switching into Earthquake.<br>**Luxray** (Cherrygrove City (enc_206), Supercell Slam, Play Rough, Crunch)<br>In the first battle, use Play Rough against Mienshao. Avoid switching into U-turn.<br>**Klinklang** (Clay Tunnel (North) (enc_85), Wild Charge, Iron Head, Facade)<br>Against the second team, use Wild Charge against Yveltal. Avoid switching into Focus Blast.<br>Morty’s Golurk demonstrates Earthquake. A Flying switch can dodge it, but scout the next attack. |
| **AZ (Eternal Flower Floette)** | Split 9 / Lv 87 | 87 / 87 | **Simipour** (Route 42 (Johto) (enc_163), Water Spout, Crunch, Ice Beam)<br>Use Water Spout against Ceruledge.<br>**Cramorant** (Cianwood City (Beach) (enc_169), Hydro Pump, Ice Beam, Air Slash)<br>Use Hydro Pump against Torkoal.<br>**Kabutops** (Mt. Mortar (1F) (enc_202), Wave Crash, Rock Wrecker, Night Slash)<br>Use Wave Crash against Golurk. Avoid switching into Earthquake.<br>**Gigalith** (Relic Passage (Castelia Side) (enc_81, catch Roggenrola), Rock Slide, Stealth Rock, Explosion)<br>Sturdy can buy a turn at full health. Use Rock Slide against Torkoal while sun weakens Water moves.<br>**Azumarill** (Floccesy Ranch (Inner) (enc_45, catch Azurill), Aqua Jet, Aqua Tail, Rain Dance)<br>Use Water attacks against Ceruledge and Golurk after the sun fades. Use Aqua Tail against Golurk.<br>As against Clair’s Druddigon, prepare for Stealth Rock. Hit Torkoal early to weaken Eruption too. Look for Cramorant at Lv 36–40 by surfing at Cianwood City Beach.<br>**First encounter** — Try surfing for Simipour. If you miss, use Rain Dance on the Azumarill line to replace sun. |
| **Rival Silver #3 (Johto Victory Road)** | Split 9 / Lv 87 | 87 / 87 | **Machamp** (Tohjo Falls (enc_187), Close Combat, Bullet Punch, Knock Off)<br>Use Close Combat on Tyranitar or Magnezone. Punish Heavy-Duty Boots Weavile cleanly with Bullet Punch.<br>**Emboar** (Route 15 (Postgame) (enc_124), Headlong Rush, Rock Wrecker, Flare Blitz)<br>Use Headlong Rush against Magnezone.<br>**Luxray** (Village Bridge (enc_97), Supercell Slam, Superpower, Crunch)<br>Use Superpower against Weavile.<br>**Tyranitar** (Johto Victory Road (1F) (enc_198), Crunch, Stone Edge, Rock Slide)<br>Use Rock Slide against Crobat. U-turn hits Tyranitar for super-effective damage, so avoid switching in at low HP.<br>Try Victory Road preparation with Tohjo Falls Machamp at Lv 36–40 and Village Bridge Luxray at Lv 45–46. Reuse a trained Emboar if you have one. Catch Tyranitar on Johto Victory Road 1F at Lv 59–62 and keep it for Will. |
| **Unova Legend Hilda (Mt. Silver Summit)** | Split 9 / Lv 95 | 95 / 95 | **Primarina** (Lake of Rage (Johto) (enc_165), Hydro Pump, Moonblast, Ice Beam)<br>Switch into a locked Glaive Rush and use Moonblast. Save Hydro Pump for Emboar and avoid Bolt Strike.<br>**Mamoswine** (Giant Chasm (Crater 1) (enc_32), Ice Shard, Icicle Crash, Earthquake)<br>Switch into Bolt Strike and use Ground damage against Zekrom. Avoid a direct fight with Emboar. Use Earthquake against Zekrom.<br>**Ferrothorn** (Route 5 (Main) (enc_106, catch Ferroseed), Gyro Ball, Power Whip, Leech Seed)<br>Resist Icicle Crash after Baxcalibur locks in. Switch out against Emboar. Use Gyro Ball against Diancie.<br>**Magnezone** (Virbank Complex (Outer) (enc_46, catch Magnemite), Discharge, Flash Cannon, Thunder Wave)<br>Use Steel coverage on Diancie and Electric coverage on Tornadus. Avoid Earthquake and Focus Blast. Use Flash Cannon against Diancie.<br>**Double Battle** — Diancie can Protect while Tornadus uses Nasty Plot. Pressure Tornadus first and keep Steel coverage for Diancie.<br>Lance’s Baxcalibur demonstrates Glaive Rush. Switch a Fairy into the repeat if the Choice Scarf locks it in.<br>**First encounter** — Save a Virbank Magnemite for Diancie or seek Mamoswine in Giant Chasm dark grass for Zekrom. |
| **Unova Legend Hilbert (Mt. Silver Summit)** | Split 9 / Lv 95 | 95 / 95 | **Typhlosion** (Burned Tower (B1F) (enc_172, spring Typhlosion or evolve year-round Cyndaquil), Eruption, Earth Power, Focus Blast)<br>Use Eruption against Genesect.<br>**Florges** (Route 35 (Johto) (enc_155), Moonblast, SolarBeam, Psychic, Safeguard)<br>Use SolarBeam against Samurott. Allow a turn to charge or equip Power Herb. Use Safeguard to protect both allies from status.<br>**Meganium** (Flower Paradise (enc_136), Moonblast, SolarBeam, Earth Power)<br>Use Moonblast against Dragapult.<br>**Primarina** (Lake of Rage (Johto) (enc_165), Hydro Pump, Moonblast, Ice Beam)<br>Use Water STAB against Fire types and Moonblast against Dragons. Use Hydro Pump against Excadrill.<br>**Double Battle** — Genesect can use U-turn while Thundurus sets up. Focus Thundurus before it boosts and watch which Pokémon comes in.<br>Lance’s Roaring Moon shows how U-turn escapes a bad matchup. Keep pressure on the other slot if Genesect pivots. |

### Route checkpoints through Route 7

| Area | Trainers | Access | Format | Battle prize | Tactic |
|---|---|---|---|---|---|
| Floccesy Ranch | Lass Molly | Optional | Single | Oran Berry | Switch to clear Leech Seed. Keep pressure on Spritzee before Echoed Voice builds up. |
| Aspertia Trainers’ School | Pokémon Trainer Trevor, Pokémon Trainer Tierno, Pokémon Trainer Shauna | Optional | Single | Oran Berry | Use special attacks against Inkay’s Reflect. Watch what you use before Spinda copies it. Shauna’s Swirlix can stall a turn with Protect. |
| Aspertia Gym | Youngster Pedro, Lass Serena | Required | Single | — | Stop Litleo from setting up and expect Fake Out from Buneary. Cheren uses Work Up on Normal and Challenge. Only his Challenge team has Aipom with Fake Out. |
| Virbank Complex | Lass Daya | Optional | Single | Cheri Berry | Noibat can bring Abra in with U-turn. Try a special attack if Abra puts up Reflect. Save the Cheri Berry for paralysis. |
| Route 4 | Twins Tara & Val | Optional | Double | Pecha Berry | Focus on Cleffa to remove Friend Guard. Petilil can recover HP with priority Giga Drain. |
| Route 7 | Lass Flo | Optional | Triple | — | Altaria can reach the far side with Air Slash. Keep a Flying weakness away from the field until you can handle it. |
| Route 7 | Youngster Cody | Optional | Rotation | — | All three opponents are weak to Fighting. Watch for Cinccino rotating in with Skill Link and Bullet Seed before you commit a Rock type. |

### Challenge teams in Unova and Johto

The levels below are base levels. Challenge adds the local level adjustment. Each prize is separate from the items the opposing team holds.

Minibosses are the toughest route battles in each stretch, while other tough trainers run a focused tactic. The three early minibosses use their signature tactics on Easy and Normal too. Gym names group nearby battles, and Johto lets you tackle branches in your preferred order. Listed battles are optional detours, though trainer sight lines and story flags can still pull you into a fight if you walk past carelessly.

| Stretch | Minibosses | Other tough trainers |
|---|---|---|
| Cheren | Lass Molly | — |
| Roxie | Lass Daya | — |
| Burgh | Scientist Clarke | Backpacker Kendall |
| Elesa | Twins Tara & Val | Backers Stu & Art, Backpacker Walt |
| Clay | Backers Ava & Aya | Pokémon Ranger Lois |
| Skyla | Twins Sola & Ana | Parasol Lady Nicole, Guitarist Anna, Pokéfan Jude, Hiker Jebediah |
| Drayden | Ace Trainer Miguel | Backers Cleo & Rio, Swimmer ⑭ Matt, Youngster Karl, Cyclist Adelaide |
| Marlon | Black Belt Drago | Ace Trainer Shel, Biker Zeke, Fisherman Kenzo |
| Unova League | Ace Trainer Billy | Ace Trainer Juliet |
| Unova return | Veteran Murphy, School Kid William | Youngster Jaye, School Kid Keston |
| Unova east | Lass Shannon | Worker Cliff, Youngster Astor |
| Unova deep | Hiker Zaiem | Worker Leo |
| Johto coast | — | Young Couple Duff & Eda, Double Team Thom & Kae |
| Chuck | Swimmer♂ Charlie | Swimmer♂ Simon |
| Jasmine | — | Beauty Valerie, Pokéfan Ruth |
| Morty | Firebreather Richard | Twins Tori & Til |
| Falkner | Veteran Odette | Bug Catcher Don, Psychic Nathan |
| Bugsy | Team Flare Grunt | Hiker Anthony, Hiker Daniel, Twins Amy & Mimi |
| Whitney | Pokéfan Beverly | Policeman Dirk, Psychic Mark |
| Pryce | Poké Maniac Shane | Fisherman Andre, Poké Maniac Harrison |
| Clair | Psychic Phil | Hiker Erik |
| Indigo Plateau | Ace Trainer Megan, Twins Clea & Gil | Fisherman Scott |

On Route 5 and Route 47, check HP and status before facing the second team. Veteran Murphy in Lostlorn Forest is a level 58 return visit.

#### Miniboss · Lass Molly · Floccesy Ranch · Single

**Seed and switch.** Cottonee can use Leech Seed and protect itself. Spritzee builds up Echoed Voice. Switch out to shed the seed. Grass types ignore Leech Seed. Pressure Spritzee early.

Optional battle · Heal up at Floccesy Town · Victory prize · Oran Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 7 | Cottonee | Infiltrator | — | Absorb · Fairy Wind · Leech Seed · Protect |
| 7 | Spritzee | Regenerator | — | Fairy Wind · Echoed Voice · Sweet Scent · Wish |

#### Miniboss · Lass Daya · Virbank Complex · Single

**Pivot into Reflect.** Noibat can bring Abra in with U-turn. Reflect buys time against physical attackers. Use a Dark attack on Abra before it sets both screens. Use a Ground type against Shock Wave and watch for Hidden Power.

Optional battle · Heal up at Virbank City · Victory prize · Cheri Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 16 | Noibat | Infiltrator | — | Wing Attack · DragonBreath · U-turn · Roost |
| 16 | Abra | Magic Guard | Oran Berry | Hidden Power · Reflect · Shock Wave · Light Screen |

#### Miniboss · Scientist Clarke · Castelia Sewers · Single

**Slow retaliation.** Magnemite can set Light Screen. Both attackers get Analytic when they move last. Use a physical Ground attack on Magnemite. Finish Elgyem with a faster Dark attack.

Optional battle · Heal up at Castelia City · Victory prize · Cheri Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 18 | Magnemite | Analytic | — | Shock Wave · Flash Cannon · Thunder Wave · Light Screen |
| 19 | Elgyem | Analytic | Oran Berry | Psybeam · Headbutt · Miracle Eye · Reflect |

#### Tough · Backpacker Kendall · Relic Passage · Single

**Echo into Retaliate.** Hoothoot builds power with Echoed Voice. Herdier threatens Retaliate after a knockout. Interrupt the echoes early. Send a Ghost type into Retaliate.

Optional battle · Heal up at Castelia City · Victory prize · Pecha Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 19 | Hoothoot | Magic Guard | — | Psybeam · Wing Attack · Tackle · Echoed Voice |
| 20 | Herdier | Intimidate | Oran Berry | Retaliate · Bite · Rock Smash · Yawn |

#### Miniboss · Twins Tara & Val · Route 4 · Double

**Protect the healer.** Friend Guard supports Petilil while Triage gives Giga Drain and Draining Kiss priority. Concentrate attacks on Cleffa. Use a Poison attack on Petilil before it can keep healing.

Optional battle · Heal up at Castelia City · Victory prize · Pecha Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 30 | Cleffa | Friend Guard | Life Orb | Fire Blast · Thunderbolt · Charm · Protect |
| 30 | Petilil | Triage | Focus Sash | Giga Drain · Draining Kiss · Leaf Storm · Synthesis |

#### Tough · Backers Stu & Art · Route 16 · Double

**Protect the striker.** Shieldon slows targets so Zangoose can land its coverage punches first. Focus on Zangoose. Use Fighting moves against Shieldon.

Optional battle · Heal up at Nimbasa City · Victory prize · Chople Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 25 | Zangoose | Tough Claws | — | Feint · Brick Break · Fire Punch · Ice Punch |
| 26 | Shieldon | Bulletproof | Oran Berry | Iron Head · AncientPower · Rock Tomb · Protect |

#### Tough · Backpacker Walt · Desert Resort · Single

**Sand and speed drops.** Sandile lowers Attack and Speed before Hippopotas brings sand. Lead with a special attacker. Use a Grass type against both Ground types.

Optional battle · Heal up at Nimbasa City · Victory prize · Soft Sand

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 22 | Sandile | Intimidate | Passho Berry | Bulldoze · Bite · Thunder Fang · Fire Fang |
| 23 | Hippopotas | Sand Stream | — | Bulldoze · Rock Slide · Bite · Tackle |

#### Miniboss · Backers Ava & Aya · Route 5 · Double

**Cover fire.** Swablu can boost Minccino’s five-hit Tail Slap with Helping Hand. Use Protect to waste a boosted attack. Target Minccino with Fighting damage first.

Optional battle · Heal up at Nimbasa City · Victory prize · Sitrus Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 25 | Minccino | Skill Link | — | Tail Slap · Wake-Up Slap · U-turn · Knock Off |
| 26 | Swablu | Fluffy | — | Disarming Voice · Dual Wingbeat · Icy Wind · Helping Hand |

#### Tough · Pokémon Ranger Lois · Route 5 · Single

**Seed and drain.** Pumpkaboo can seed a target. Roselia can use Toxic to double Venoshock’s power. Switch to clear the seed. Save a Flying attack for Roselia.

Optional battle · Heal up at Nimbasa City · Victory prize · Cheri Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 25 | Pumpkaboo | Flash Fire | — | Shadow Ball · Magical Leaf · Leech Seed · Shadow Sneak |
| 26 | Roselia | Technician | Pecha Berry | Mega Drain · Venoshock · Toxic · Extrasensory |

#### Tough · Parasol Lady Nicole · Route 6 · Single

**Rain relay.** Castform sets rain to strengthen Water moves. Brionne can use Flip Turn to return to Castform. Replace the rain or stall it out. Resist Water and hit Brionne with an Electric move.

Optional battle · Heal up at Driftveil City · Victory prize · Mystic Water

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 28 | Castform | Forecast | Damp Rock | Rain Dance · Hydro Pump · Fire Blast · Blizzard |
| 29 | Brionne | Torrent | — | BubbleBeam · Flip Turn · Hyper Voice · Toxic |

#### Miniboss · Twins Sola & Ana · Route 7 · Double

**Poison pressure.** Gumshoos can poison a target for Seviper’s Merciless and Venoshock. Switching risks Stakeout. Keep a Steel type in front. Use a Pecha Berry or remove Seviper first.

Optional battle · Heal up at Mistralton City · Victory prize · Pecha Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 37 | Gumshoos | Stakeout | — | Toxic · Stomping Tantrum · Seed Bomb · Zen Headbutt |
| 38 | Seviper | Merciless | Black Sludge | Poison Jab · Venoshock · Stomping Tantrum · Knock Off |

#### Tough · Guitarist Anna · Chargestone Cave · Single

**Paralysis and flinches.** Phantump drains HP. Emolga can follow Thunder Wave with Air Slash. Use an Electric immunity against Thunder Wave. Save an Ice attack for Emolga.

Optional battle · Heal up at Driftveil City · Victory prize · Cheri Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 28 | Phantump | Natural Cure | — | Shadow Claw · Horn Leech · Hex · Will-O-Wisp |
| 29 | Emolga | Gale Wings | Charti Berry | Charge Beam · Air Slash · Signal Beam · Thunder Wave |

#### Tough · Pokéfan Jude · Celestial Tower · Single

**Deny setup.** Intimidate weakens physical leads and Unaware limits offensive boosts against Clefable. Lead with special damage. Use direct Steel damage against Clefable.

Optional battle · Heal up at Mistralton City · Victory prize · Lum Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 38 | Furfrou | Intimidate | — | Take Down · Wild Charge · Zen Headbutt · U-turn |
| 38 | Clefable | Unaware | Babiri Berry | Moonblast · Flamethrower · Ice Beam · Thunder Wave |

#### Tough · Hiker Jebediah · Mistralton Cave · Single

**Recoil-free impact.** Rock Head lets Tyrantrum fire off Head Smash without losing HP. Use a Steel type against Rock attacks. Hit Onix with a special Water move.

Optional battle · Heal up at Driftveil City · Victory prize · Hard Stone

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 36 | Tyrantrum | Rock Head | Chople Berry | Head Smash · Outrage · Close Combat · Stealth Rock |
| 37 | Onix | Sturdy | — | Head Smash · Earthquake · Iron Head · Rock Slide |

#### Miniboss · Ace Trainer Miguel · Route 13 · Single

**Two electric threats.** Dry Skin deters Water attacks and Levitate keeps Eelektross safe from Ground moves. Use Ground damage on Heliolisk. Use strong neutral attacks on Eelektross.

Optional battle · Heal up at Undella Town · Victory prize · Magnet

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 42 | Heliolisk | Dry Skin | — | Thunderbolt · Hyper Voice · Dragon Pulse · Volt Switch |
| 42 | Delcatty | Pixilate | — | Double-Edge · Moonblast · Wild Charge · Fake Out |
| 43 | Eelektross | Levitate | Expert Belt | Wild Charge · Aqua Tail · Close Combat · Thrash |

#### Tough · Backers Cleo & Rio · Route 12 · Double

**Speed control.** Plusle can slow a threat while Roserade poisons a target for Venoshock. Lightningrod draws single-target Electric moves. Stop Plusle with a Ground attack. Hit Roserade with a Flying move before it can use Toxic.

Optional battle · Heal up at Lacunosa Town · Victory prize · Cheri Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 43 | Plusle | Lightningrod | Shuca Berry | Thunderbolt · Helping Hand · Thunder Wave · Signal Beam |
| 44 | Roserade | Natural Cure | Life Orb | Energy Ball · Aura Sphere · Venoshock · Toxic |

#### Tough · Swimmer ⑭ Matt · Undella Bay · Single

**Break the screen.** Psychic Fangs breaks screens. Mantine can absorb Water attacks. Hit Bruxish with Dark damage. Use Electric damage against Mantine.

Optional battle · Heal up at Undella Town · Victory prize · Wacan Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 40 | Bruxish | Strong Jaw | — | Wave Crash · Psychic Fangs · Crunch · Ice Fang |
| 41 | Mantine | Water Absorb | Wacan Berry | Surf · Air Slash · Ice Beam · Roost |

#### Tough · Youngster Karl · Village Bridge · Single

**Rocks and revenge.** Rhydon taxes switches with rocks before Sandslash covers Flying types. Use special Water attacks. Remove hazards before rotating your team.

Optional battle · Heal up at Lacunosa Town · Victory prize · Rindo Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 43 | Rhydon | Solid Rock | Rindo Berry | High Horsepower · Stone Edge · Brick Break · Stealth Rock |
| 44 | Sandslash | Tough Claws | — | Earthquake · Rock Slide · Rapid Spin · X-Scissor |

#### Tough · Cyclist Adelaide · Reversal Mountain · Single

**Scout and finish.** Cyclizar can pivot out of a bad matchup. Unfezant can pick off a weakened target with priority. Resist Normal attacks with Steel. Keep an Electric move for Unfezant.

Optional battle · Heal up at Undella Town · Victory prize · Sharp Beak

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 39 | Cyclizar | Adaptability | — | Outrage · Double-Edge · Iron Head · U-turn |
| 40 | Unfezant | Super Luck | Sharp Beak | Slash · Dual Wingbeat · Night Slash · Quick Attack |

#### Tough · Ace Trainer Shel · Route 22 · Single

**Hazard pressure.** Glimmora can lay Stealth Rock and punish physical hits with Toxic Debris. Starmie pressures switches. Pop the Air Balloon before using a Ground attack. Clear hazards or absorb Toxic Spikes with a grounded Poison type.

Optional battle · Heal up at Humilau City · Victory prize · Shuca Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 48 | Glimmora | Toxic Debris | Air Balloon | Power Gem · Sludge Wave · Energy Ball · Stealth Rock |
| 48 | Starmie | Analytic | — | Surf · Psychic · Power Gem · Rapid Spin |
| 49 | Drapion | Sniper | Sitrus Berry | Poison Jab · Night Slash · Toxic Spikes · Knock Off |

#### Tough · Biker Zeke · Route 9 · Single

**Accelerating steel.** Revavroom gains Speed behind an Air Balloon. Bisharp turns a physical attacker’s strength against it. Break the balloon before using Ground moves. Use special Fire damage.

Optional battle · Heal up at Opelucid City · Victory prize · Shuca Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 45 | Revavroom | Speed Boost | Air Balloon | Iron Head · Gunk Shot · Zen Headbutt · Protect |
| 46 | Bisharp | Inner Focus | — | Foul Play · Iron Head · Poison Jab · Thunder Wave |

#### Tough · Fisherman Kenzo · Route 21 · Single

**Cut and flood.** Sharpness powers Veluza’s cuts. A healthy Jellicent hits hard with Water Spout. Chip Jellicent before it moves. Use Grass attacks against both.

Optional battle · Heal up at Humilau City · Victory prize · Mystic Water

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 46 | Veluza | Sharpness | — | Aqua Cutter · Psycho Cut · Night Slash · Flip Turn |
| 47 | Jellicent | Cursed Body | Mystic Water | Water Spout · Ominous Wind · Energy Ball · Sludge Wave |

#### Miniboss · Black Belt Drago · Seaside Cave · Single

**Punish stat drops.** Defiant punishes Intimidate leads. Scrafty lowers Attack when it enters. Open with special damage. Keep Fairy coverage for Scrafty.

Optional battle · Heal up at Humilau City · Victory prize · Chople Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 46 | Obstagoon | Defiant | — | Night Slash · Double-Edge · Close Combat · Knock Off |
| 47 | Scrafty | Intimidate | Chople Berry | Foul Play · High Jump Kick · Outrage · Crunch |

#### Tough · Ace Trainer Juliet · Route 23 · Single

**Rain and Thunder.** Swanna brings rain with Drizzle and can use U-turn to bring in Galvantula for Thunder. Replace rain before facing Galvantula. Switch a Ground type into Thunder and watch for Energy Ball.

Optional battle · Heal up at Giant Chasm entrance · Victory prize · Wacan Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 56 | Sylveon | Competitive | — | Moonblast · Light Screen · Psyshock · Shadow Ball |
| 56 | Swanna | Drizzle | Damp Rock | Surf · Air Slash · Ice Beam · U-turn |
| 56 | Galvantula | Compoundeyes | Lum Berry | Bug Buzz · Thunder · Energy Ball · Volt Switch |

#### Miniboss · Ace Trainer Billy · Victory Road · Single

**Delayed pressure.** Bronzong can line up Future Sight with the next attacker. Golurk threatens item holders. Bring a Dark type for the delayed hit. Use an itemless switch against Poltergeist.

Optional battle · Heal up at Victory Road entrance · Victory prize · Kasib Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 58 | Aegislash | Stance Change | — | Flash Cannon · Poltergeist · Close Combat · King's Shield |
| 58 | Bronzong | Heatproof | Leftovers | Iron Head · Future Sight · Stomping Tantrum · Signal Beam |
| 58 | Sigilyph | Magic Guard | — | Future Sight · Air Slash · Energy Ball · Thunder Wave |
| 58 | Golurk | No Guard | Leftovers | Headlong Rush · Poltergeist · Close Combat · Protect |

#### Miniboss · Veteran Murphy · Lostlorn Forest · Single

**Web and blades.** Return around level 58. Leavanny can lay Sticky Web before Scolipede and Volcarona attack. Keep a Rock attack ready for Volcarona. Use Flying moves on Leavanny.

Optional battle · Heal up at Nimbasa City · Victory prize · Heracronite

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 57 | Leavanny | Sharpness | Occa Berry | X-Scissor · Leaf Blade · Sacred Sword · Sticky Web |
| 57 | Scolipede | Merciless | — | Megahorn · Poison Jab · Iron Head · Superpower |
| 58 | Volcarona | Shield Dust | Leftovers | Bug Buzz · Overheat · Roost · Giga Drain |

#### Tough · Youngster Jaye · Abundant Shrine · Single

**Finish with Speed Boost.** Galvantula pressures Flying types before Scolipede starts gaining Speed. Use Fire damage on Escavalier. Save priority for Scolipede.

Optional battle · Heal up at Undella Town · Victory prize · Charti Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 57 | Escavalier | Filter | — | Megahorn · Iron Head · Double-Edge · Poison Jab |
| 57 | Galvantula | Tinted Lens | Charti Berry | Bug Buzz · Thunderbolt · Energy Ball · Volt Switch |
| 57 | Scolipede | Speed Boost | — | Megahorn · Poison Jab · Iron Head · Superpower |

#### Tough · School Kid Keston · Pinwheel Forest · Single

**Grounded switch tax.** Venomoth lays Toxic Spikes and Vikavolt punishes Flying types. Send in a grounded Poison type to absorb the spikes. Use Fire damage against the bugs.

Optional battle · Heal up at Nacrene City · Victory prize · Pecha Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 59 | Venomoth | Shield Dust | Charti Berry | Bug Buzz · Psychic · Energy Ball · Toxic Spikes |
| 59 | Yanmega | Speed Boost | — | Bug Buzz · Air Slash · Detect · Psychic |
| 59 | Vikavolt | Levitate | — | Bug Buzz · Thunderbolt · Energy Ball · Volt Switch |

#### Miniboss · School Kid William · Dreamyard · Single

**Poison Heal opener.** Breloom heals once its Toxic Orb activates. Amoonguss can punish contact. Attack Breloom immediately. Use special Flying moves to avoid contact.

Optional battle · Heal up at Striaton City · Victory prize · Black Sludge

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 63 | Breloom | Poison Heal | Toxic Orb | Seed Bomb · Superpower · Protect · ThunderPunch |
| 63 | Tangrowth | Regenerator | — | Leaf Storm · Stomping Tantrum · Poison Jab · Sludge Bomb |
| 63 | Amoonguss | Effect Spore | — | Energy Ball · Sludge Bomb · Foul Play · Synthesis |

#### Miniboss · Lass Shannon · Route 3 · Single

**Drought relay.** Ninetales brings sun for Flareon. Delphox can block priority with Psychic Terrain. Change the weather before using Water attacks. Use Ground damage against Flareon.

Optional battle · Heal up at Striaton City · Victory prize · Charcoal

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 56 | Ninetales | Drought | — | Flamethrower · Energy Ball · Moonblast · Will-O-Wisp |
| 56 | Flareon | Flash Fire | — | Flare Blitz · Iron Tail · Superpower · Protect |
| 56 | Delphox | Psychic Surge | — | Mystical Fire · Future Sight · Shadow Ball · Scorching Sands |

#### Tough · Worker Cliff · Twist Mountain · Single

**Contact punishment.** Future Sight pressures switches. Runerigus adds Rocky Helmet damage to Iron Barbs. Avoid contact against Runerigus. Use Dark moves against the Ghost types.

Optional battle · Heal up at Icirrus City · Victory prize · Spell Tag

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 59 | Sigilyph | Magic Guard | — | Future Sight · Air Slash · Energy Ball · Dark Pulse |
| 59 | Golurk | No Guard | — | Headlong Rush · Poltergeist · Superpower · Stone Edge |
| 60 | Runerigus | Iron Barbs | Rocky Helmet | Earthquake · Shadow Claw · Zen Headbutt · Will-O-Wisp |

#### Tough · Youngster Astor · Route 8 · Single

**Water immunity chain.** Every opponent can absorb Water attacks. Vaporeon covers Grass types with Ice Beam. Use Grass against Seismitoad. Keep Psychic damage for Toxicroak.

Optional battle · Heal up at Icirrus City · Victory prize · Rindo Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 59 | Seismitoad | Water Absorb | — | Wave Crash · Earthquake · Sludge Wave · Rain Dance |
| 59 | Toxicroak | Dry Skin | Black Sludge | Gunk Shot · Close Combat · Earthquake · Sludge Wave |
| 59 | Clodsire | Water Absorb | — | Gunk Shot · Earthquake · Megahorn · Zen Headbutt |
| 60 | Vaporeon | Water Absorb | — | Hydro Pump · Hyper Voice · Ice Beam · Signal Beam |

#### Tough · Worker Leo · Clay Tunnel · Single

**Sturdy anchor.** Rock Head removes recoil from Golem. Sturdy lets Garganacl survive a single hit from full health. Use special Water damage. Chip Garganacl before committing a heavy attack.

Optional battle · Heal up at Driftveil City · Victory prize · Passho Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 64 | Golem | Rock Head | Passho Berry | Head Smash · Headlong Rush · Double-Edge · Steamroller |
| 64 | Garganacl | Sturdy | — | Stone Edge · Stomping Tantrum · Hammer Arm · Zen Headbutt |
| 66 | Steelix | Sturdy | — | Iron Head · Earthquake · Double-Edge · Stealth Rock |

#### Miniboss · Hiker Zaiem · Wellspring Cave · Single

**Sand endurance.** Hippowdon extends sand for Rhyperior. Marowak avoids Head Smash recoil. Replace the weather. Use Grass attacks on Rhyperior.

Optional battle · Heal up at Striaton City · Victory prize · Soft Sand

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 61 | Hippowdon | Sand Stream | Smooth Rock | Earthquake · Superpower · Double-Edge · Stealth Rock |
| 61 | Rhyperior | Reckless | — | High Horsepower · Stone Edge · Brick Break · Double-Edge |
| 61 | Marowak | Rock Head | — | Stomping Tantrum · Poltergeist · Double-Edge · Head Smash |

#### Tough · Young Couple Duff & Eda · Route 47 · Double

**Tailwind and Rock Slide.** Altaria can set Tailwind so Steelix can move earlier with Rock Slide. High Horsepower targets one opponent without hitting Altaria. Use Wide Guard against Rock Slide. Remove Altaria before it sets Tailwind.

Optional battle · Heal up at Cianwood City · Victory prize · Yache Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 69 | Steelix | Sturdy | — | Iron Head · High Horsepower · Rock Slide · Wide Guard |
| 70 | Altaria | Fluffy | — | Dazzling Gleam · Dragon Pulse · Tailwind · Protect |
| 66 | Mantine | Water Absorb | — | Bubblebeam · Helping Hand · Tailwind · Protect |
| 71 | Alomomola | Regenerator | — | Liquidation · Knock Off · Helping Hand · Protect |

#### Tough · Double Team Thom & Kae · Route 47 · Double

**Protect the pivot.** Electivire can set Light Screen or Protect while Excadrill uses Rock Slide. Follow Me can redirect a single-target attack after a knockout. Use a physical Ground attack on Electivire. Use Wide Guard or target Excadrill with a Water move.

Optional battle · Heal up at Cianwood City · Victory prize · Shuca Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 67 | Electivire | Iron Fist | — | Thunder Punch · Fire Punch · Light Screen · Protect |
| 68 | Excadrill | Mold Breaker | — | Drill Run · Metal Claw · Protect · Rock Slide |
| 64 | Minun | Volt Absorb | — | Helping Hand · Encore · Thunderbolt · Protect |
| 71 | Togekiss | Super Luck | — | Dazzling Gleam · Air Slash · Follow Me · Protect |

#### Tough · Swimmer♂ Simon · Route 40 · Single

**Poisoned shoreline.** Tentacruel punishes repeated switches before Dragalge fires off Adaptability attacks. Use a grounded Poison type to absorb spikes. Attack with Psychic moves.

Optional battle · Heal up at Olivine City · Victory prize · Pecha Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 64 | Tentacruel | Clear Body | Shuca Berry | Hydro Pump · Sludge Wave · Ice Beam · Toxic Spikes |
| 65 | Dragalge | Adaptability | — | Sludge Wave · Draco Meteor · Scald · Focus Blast |

#### Miniboss · Swimmer♂ Charlie · Route 41 · Single

**Charge and cover.** Power Herb speeds up Meteor Beam. Pincurchin can absorb Electric attacks. Use Grass damage against Omastar. Use Ground damage against Pincurchin.

Optional battle · Heal up at Cianwood City · Victory prize · Power Herb

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 64 | Omastar | Weak Armor | Power Herb | Meteor Beam · Surf · Earth Power · Stealth Rock |
| 64 | Toxapex | Regenerator | — | Gunk Shot · Liquidation · Ice Beam · Toxic |
| 65 | Pincurchin | Lightningrod | — | Thunderbolt · Poison Jab · Scald · Sucker Punch |

#### Tough · Beauty Valerie · Route 38 · Single

**Deny recovery.** Comfey disrupts support moves and Jumpluff can bypass screens. Attack directly against Taunt. Use Ice attacks against Jumpluff.

Optional battle · Heal up at Olivine City · Victory prize · Miracle Seed

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 65 | Comfey | Natural Cure | — | Draining Kiss · Petal Dance · Sparkly Swirl · Taunt |
| 65 | Altaria | Natural Cure | — | Moonblast · Draco Meteor · Roost · Flamethrower |
| 66 | Jumpluff | Infiltrator | Coba Berry | Energy Ball · Aerial Ace · Double-Edge · U-turn |

#### Tough · Pokéfan Ruth · Route 39 · Single

**Absorb and pivot.** Snorlax invites Fighting attacks. Hitmontop can weaken a physical attacker with Intimidate. Use special damage after Intimidate. Keep a Steel type ready for Togekiss.

Optional battle · Heal up at Olivine City · Victory prize · Chople Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 66 | Snorlax | Thick Fat | Chople Berry | Double-Edge · Iron Head · Superpower · Body Slam |
| 67 | Hitmontop | Intimidate | — | Close Combat · Drill Run · Spin Out · Fake Out |
| 68 | Togekiss | Super Luck | — | Moonblast · Air Slash · Roost · Draining Kiss |

#### Miniboss · Firebreather Richard · Burned Tower · Single

**Turn up the heat.** Coalossal can gain Speed from Fire or Water hits. Magmortar covers Water types with Energy Ball. Use Ground damage on Coalossal. Save a Rock move for Magmortar.

Optional battle · Heal up at Ecruteak City · Victory prize · Passho Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 66 | Centiskorch | Flash Fire | — | Burn Up · X-Scissor · Crunch · Coil |
| 67 | Coalossal | Steam Engine | Shuca Berry | Flash Cannon · Burn Up · High Horsepower · Flame Charge |
| 68 | Magmortar | Flame Body | Leftovers | Overheat · Focus Blast · Dragon Pulse · Energy Ball |

#### Tough · Twins Tori & Til · Route 37 · Double

**Thunder Wave and screens.** Plusle can slow an opponent while Solrock sets Light Screen. Lunatone carries a Power Herb for Meteor Beam. Remove the screen with Brick Break. Target Lunatone as soon as it enters.

Optional battle · Heal up at Ecruteak City · Victory prize · Sitrus Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 63 | Plusle | Transistor | Shuca Berry | Thunderbolt · Flamethrower · Thunder Wave · Helping Hand |
| 64 | Solrock | Levitate | — | Stone Edge · Flare Blitz · Zen Headbutt · Light Screen |
| 64 | Minun | Volt Absorb | — | Thunderbolt · Ice Beam · Helping Hand · Protect |
| 65 | Lunatone | Levitate | Power Herb | Meteor Beam · Moonblast · Future Sight · Earth Power |

#### Tough · Bug Catcher Don · Route 30 · Single

**First Impression.** Butterfree threatens flinches. Golisopod hits hardest on its first turn. Protect when Golisopod enters. Use Rock attacks against Butterfree.

Optional battle · Heal up at Cherrygrove City · Victory prize · Coba Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 62 | Butterfree | Compoundeyes | Sharp Beak | Bug Buzz · Air Slash · Energy Ball · Stun Spore |
| 64 | Golisopod | Tough Claws | — | First Impression · Liquidation · Close Combat · Pin Missile |

#### Tough · Psychic Nathan · Ruins of Alph · Single

**Delayed hits.** Sigilyph can set up delayed damage. Farigiraf pressures substitutes with Hyper Voice. Catch Future Sight with a Dark type. Use Ice coverage on Claydol.

Optional battle · Heal up at Violet City · Victory prize · TwistedSpoon

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 65 | Sigilyph | Tinted Lens | — | Future Sight · Air Slash · Energy Ball · Dark Pulse |
| 65 | Claydol | Levitate | — | Earth Power · Psychic · Ice Beam · Signal Beam |
| 66 | Farigiraf | Sap Sipper | Silk Scarf | Hyper Voice · Future Sight · Energy Ball · Trick Room |

#### Miniboss · Veteran Odette · Route 29 · Single

**Mirror Armor lead.** Skarmory reflects stat drops. Goodra can absorb Grass moves aimed at Ursaluna. Use special Fire attacks on Skarmory. Keep Fighting damage for Ursaluna.

Optional battle · Heal up at Cherrygrove City · Victory prize · Metal Coat

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 63 | Skarmory | Mirror Armor | Wacan Berry | Iron Head · Brave Bird · Spikes · Night Slash |
| 64 | Goodra | Sap Sipper | — | Draco Meteor · Hydro Pump · Sludge Wave · Focus Blast |
| 65 | Ursaluna | Bulletproof | Leftovers | Headlong Rush · Stone Edge · Close Combat · Double-Edge |

#### Tough · Hiker Anthony · Route 33 · Single

**Scrappy opening.** Scrappy lets Bewear hit Ghost types. Copperajah covers Fairy switches. Use special Psychic attacks against Bewear. Bring Water coverage for Golem.

Optional battle · Heal up at Azalea Town · Victory prize · Black Belt

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 68 | Bewear | Scrappy | Chople Berry | Thrash · Close Combat · High Horsepower · Rock Slide |
| 69 | Copperajah | Stamina | — | Iron Head · Brick Break · Outrage · High Horsepower |
| 70 | Golem | Bulletproof | — | Head Smash · Headlong Rush · Superpower · Double-Edge |

#### Tough · Hiker Daniel · Union Cave · Single

**Earth Eater reserve.** Steelix sets rocks. Orthworm can recover HP from Ground attacks. Use a special Fire move. Keep Fighting coverage for Orthworm.

Optional battle · Heal up at Violet City · Victory prize · Occa Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 68 | Steelix | Sturdy | Occa Berry | Iron Head · High Horsepower · Dragon Tail · Stealth Rock |
| 70 | Orthworm | Earth Eater | Life Orb | Iron Head · Earthquake · Body Press · Brick Break |

#### Tough · Twins Amy & Mimi · Azalea Town · Double

**Break the switch.** Volbeat can cut Special Attack with Struggle Bug. Spidops threatens switches with Stakeout. Use physical Flying moves. Focus on Spidops before switching.

Optional battle · Heal up at Azalea Town · Victory prize · Charti Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 69 | Volbeat | Transistor | — | Lunge · Encore · Struggle Bug · Supercell Slam |
| 70 | Spidops | Stakeout | Charti Berry | First Impression · Throat Chop · Poison Jab · Rock Tomb |
| 70 | Illumise | Tinted Lens | — | Bug Buzz · Moonblast · Encore · Protect |
| 71 | Ribombee | Shield Dust | — | Bug Buzz · Moonblast · Energy Ball · Stun Spore |

#### Miniboss · Team Flare Grunt · Slowpoke Well · Single

**Moxie into Contrary.** Scrafty snowballs after a knockout. Contrary turns Malamar’s defensive drops into boosts. Use Fairy damage on Scrafty. Hit Malamar with Bug moves before it builds defenses.

Optional battle · Heal up at Azalea Town · Victory prize · Lum Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 68 | Scrafty | Moxie | — | Foul Play · High Jump Kick · Fake Out · Crunch |
| 69 | Malamar | Contrary | Colbur Berry | Foul Play · Psycho Cut · Close Combat · Knock Off |
| 70 | Pyroar | Punk Rock | — | Overheat · Hyper Voice · Dark Pulse · Fire Blast |

#### Tough · Policeman Dirk · Route 35 · Single

**Contact deterrent.** Intimidate softens physical leads. Houndstone carries Rocky Helmet to punish contact. Use special Dark attacks against Houndstone. Avoid Fire moves when Arcanine comes in.

Optional battle · Heal up at Goldenrod City · Victory prize · Rawst Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 69 | Stoutland | Intimidate | — | Facade · Play Rough · Thunder Wave · Superpower |
| 69 | Houndstone | Fluffy | Rocky Helmet | Shadow Claw · Double-Edge · Play Rough · Body Press |
| 70 | Arcanine | Flash Fire | — | Flare Blitz · Extreme Speed · Crunch · Close Combat |

#### Tough · Psychic Mark · Route 36 · Single

**Race Speed Boost.** Espathra gains Speed each turn. Alakazam covers Dark types with Aura Sphere. Attack quickly with Bug damage. Keep priority for Alakazam.

Optional battle · Heal up at Violet City · Victory prize · Colbur Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 69 | Espathra | Speed Boost | — | Psychic · Energy Ball · Flash Cannon · Protect |
| 70 | Alakazam | Magic Guard | — | Psyshock · Energy Ball · Aura Sphere · Shadow Ball |

#### Miniboss · Pokéfan Beverly · National Park · Single

**Fairy coverage.** Alcremie attacks physical Defense with Psyshock. Slurpuff carries Fire coverage for Steel types. Use Steel damage on Alcremie. Save a Poison move for Slurpuff.

Optional battle · Heal up at Goldenrod City · Victory prize · Babiri Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 70 | Alcremie | Aroma Veil | — | Moonblast · Energy Ball · Psychic · Psyshock |
| 71 | Slurpuff | Sheer Force | Babiri Berry | Play Rough · Energy Ball · Flamethrower · Thunderbolt |
| 72 | Granbull | Strong Jaw | — | Play Rough · Jaw Lock · Fire Fang · Crunch |

#### Tough · Fisherman Andre · Lake of Rage · Single

**Rain and Hurricane.** Politoed sets rain for Gyarados to use Hurricane reliably. Change the weather. Target Gyarados with an Electric move. Life Orb costs it HP when it deals damage.

Optional battle · Heal up at Mahogany Town · Victory prize · Damp Rock

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 70 | Politoed | Drizzle | — | Hydro Pump · Earth Power · Hyper Voice · Ice Beam |
| 72 | Gyarados | Intimidate | Life Orb | Dragon Dance · Hurricane · Power Whip · Wave Crash |

#### Miniboss · Poké Maniac Shane · Route 42 · Single

**Slow special attacker.** Delcatty can paralyze a target for Drampa. Berserk punishes leaving Drampa just below half health. Use a Ground type to avoid Thunder Wave. Finish Drampa in a single strong hit.

Optional battle · Heal up at Ecruteak City · Victory prize · Kasib Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 71 | Delcatty | Fur Coat | — | Double-Edge · Moonblast · Thunder Wave · Hyper Voice |
| 73 | Drampa | Berserk | Sitrus Berry | Hyper Voice · Draco Meteor · Energy Ball · Roost |
| 74 | Mimikyu | Disguise | Leftovers | Shadow Claw · Play Rough · Wood Hammer · Shadow Sneak |

#### Tough · Poké Maniac Harrison · Mt. Mortar · Single

**Scrappy cleanup.** Nidoking sets rocks and Kangaskhan can hit Ghost types with Normal moves. Pressure Nidoking with Water moves. Use Fighting damage on Kangaskhan.

Optional battle · Heal up at Ecruteak City · Victory prize · Silk Scarf

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 72 | Nidoking | Sheer Force | — | Sludge Wave · Earthquake · Brick Break · Stealth Rock |
| 74 | Kangaskhan | Scrappy | Silk Scarf | Double-Edge · Fake Out · Earthquake · Hammer Arm |

#### Miniboss · Psychic Phil · Route 44 · Single

**Screens and delayed hits.** Xatu and Espeon reflect status moves. Future Sight can land behind a screen. Time a Dark switch for Future Sight. Use Brick Break to clear the screens.

Optional battle · Heal up at Mahogany Town · Victory prize · Light Clay

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 76 | Xatu | Magic Bounce | Light Clay | Future Sight · Air Slash · Heat Wave · Reflect |
| 78 | Espeon | Magic Bounce | — | Future Sight · Aura Sphere · Power Gem · Light Screen |

#### Tough · Hiker Erik · Route 45 · Single

**Punish burns.** Machamp activates Guts with a Flame Orb. Rhyperior covers Flying types. Use special Psychic damage on Machamp. Save special Water moves for Rhyperior.

Optional battle · Heal up at Blackthorn City · Victory prize · Rawst Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 71 | Machamp | Guts | Flame Orb | Close Combat · High Horsepower · Poison Jab · Protect |
| 73 | Rhyperior | Solid Rock | — | High Horsepower · Stone Edge · Brick Break · Outrage |
| 74 | Coalossal | Flash Fire | Leftovers | Flash Cannon · Burn Up · High Horsepower · Flame Charge |

#### Miniboss · Ace Trainer Megan · Route 27 · Single

**Grassy recovery.** Meganium sets Grassy Terrain for Torterra’s recoil-free Wood Hammer. Lead with Flying damage. Save Ice attacks for Torterra.

Optional battle · Heal up at New Bark Town · Victory prize · Miracle Seed

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 81 | Venusaur | Thick Fat | — | Energy Ball · Sludge Bomb · Earth Power · Synthesis |
| 81 | Meganium | Grassy Surge | — | Energy Ball · Moonblast · Earth Power · Reflect |
| 82 | Torterra | Rock Head | Yache Berry | Wood Hammer · Earthquake · Crunch · Synthesis |

#### Tough · Fisherman Scott · Route 26 · Single

**Lure Electric attacks.** Seaking absorbs Electric damage and threatens Electric types with Drill Run. Use Grass attacks on Seaking. Use Ground damage on Overqwil.

Optional battle · Heal up at New Bark Town · Victory prize · Magnet

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 82 | Overqwil | Intimidate | — | Throat Chop · Poison Jab · Aqua Tail · Toxic Spikes |
| 82 | Seaking | Lightningrod | — | Aqua Tail · Megahorn · Poison Jab · Drill Run |
| 83 | Clawitzer | Filter | Expert Belt | Water Pulse · Dragon Pulse · Sludge Wave · Aura Sphere |

#### Miniboss · Twins Clea & Gil · Dragon's Den · Double

**Dragon crossfire.** Dragonite can Protect while Goodra spreads paralysis with Dragon Breath. Tyrantrum threatens both opponents with Rock Slide. Focus Goodra before sending in a Fairy type. Watch for Sludge Bomb. Use Wide Guard against Rock Slide.

Optional battle · Heal up at Blackthorn City · Victory prize · Yache Berry

| Base Lv | Pokémon | Ability | Held item | Moves |
|---:|---|---|---|---|
| 84 | Dragonite | Inner Focus | — | Dragon Claw · Dual Wingbeat · Thunder Wave · Protect |
| 84 | Goodra | Regenerator | — | Muddy Water · Protect · Sludge Bomb · DragonBreath |
| 79 | Altaria | Natural Cure | — | DragonBreath · Tailwind · Helping Hand · Protect |
| 85 | Tyrantrum | Rock Head | — | Crunch · Head Smash · Protect · Rock Slide |

### Specialist lessons

| Trainer | Pokémon | Lesson | Move or ability |
|---|---|---|---|
| Veteran Shaun | Gyarados | Speed control | Thunder Wave |
| Striker Tony | Kecleon | Entry damage | Stealth Rock |
| Backers Hawk & Dar | Darmanitan | Pivoting | U-turn |
| Preschooler Lin | Spewpa | Paralysis | Stun Spore |
| Janitor Orville | Mareep | Speed control | Thunder Wave |
| Backpacker Clifford | Vigoroth | Forced switches | Yawn |
| Pokéfan Norbert | Sandslash | Hazard removal | Rapid Spin |
| Artist Horton | Smeargle | Paralysis | Stun Spore |
| Dancer Brian | Scraggy | Escalating poison | Toxic |
| Cyclist Hector | Ninjask | Pivoting | U-turn |
| Cyclist Krissa | Whirlipede | Escalating poison | Toxic |
| School Kid Alvin | Ninjask | Opening priority | First Impression |
| Lass Flo | Altaria | Recovery | Roost |
| Preschooler Chrissy | Darmanitan | Burns | Will-O-Wisp |
| Gentleman Sheldon | Delcatty | Opening flinch | Fake Out |
| Black Belt Jay | Gigalith | Speed control | Rock Tomb |
| Pokémon Ranger Daryl | Magnezone | Pivoting | Volt Switch |
| Pokémon Ranger Dianne | Excadrill | Physical setup | Swords Dance |
| Pokémon Ranger Serenity | Weepinbell | Conditional priority | Sucker Punch |
| Pokémon Breeder Magnolia | Altaria | Burns | Will-O-Wisp |
| Pokémon Ranger Crofton | Gastrodon | Entry damage | Stealth Rock |
| Backpacker Lowell | Glalie | Speed control | Icy Wind |
| Swimmer ⑭ Bart | Basculin | Escalating poison | Toxic |
| Swimmer ⑮ Arissa | Alomomola | Item removal | Knock Off |
| Doctor Braid | Alomomola | Escalating poison | Toxic |
| Hooligans Jim & Cas | Drapion | Item removal | Knock Off |
| Roughneck Chance | Grimmsnarl | Attack control | Intimidate |
| Pokémon Breeder Addison | Camerupt | Burns | Will-O-Wisp |
| Artist Gough | Smeargle | Opening flinch | Fake Out |
| Ace Trainer Melina | Alomomola | Item removal | Knock Off |
| Pokémon Ranger Leaf | Anorith | Speed control | Rock Tomb |
| Preschooler Buster | Ledian | Opening priority | First Impression |
| Fisherman Mack | Gyarados | Speed and Attack | Dragon Dance |
| Lass Mali | Staraptor | Attack control | Intimidate |
| Veteran Oriana | Wormadam | Conditional priority | Sucker Punch |
| Backpacker Shane | Kabutops | Entry damage | Stealth Rock |
| Ace Trainer Sean | Honchkrow | Speed control | Thunder Wave |
| Swimmer ⑭ Jeffery | Tentacruel | Poison hazards | Toxic Spikes |
| Swimmer ⑮ Dara | Tatsugiri | Speed control | Icy Wind |
| Hiker Stephen | Crustle | Speed control | Rock Tomb |
| Battle Girl Wendy | Oricorio | Speed control | Icy Wind |
| Team Plasma Grunt | Heracross | Opening priority | First Impression |
| Team Plasma Grunt | Venomoth | Poison hazards | Toxic Spikes |
| Janitor Felix | Lillipup | Forced switches | Yawn |
| Worker Zack | Drilbur | Hazard removal | Rapid Spin |
| Cyclist Jeremiah | Revavroom | Poison hazards | Toxic Spikes |
| Hiker Doug | Coalossal | Entry damage | Stealth Rock |
| Ace Trainer Grant | Dragapult | Conditional priority | Sucker Punch |
| Worker Brand | Gigalith | Speed control | Rock Tomb |
| Psychic Low | Kadabra | Physical screen | Reflect |
| Black Belt Corey | Hariyama | Opening flinch | Fake Out |
| Worker Victor | Glalie | Speed control | Icy Wind |
| Veteran Carter | Dracozolt | Speed control | Thunder Wave |
| Ace Trainer Vicki | Granbull | Attack control | Intimidate |
| Lass Lurleen | Ninetales | Burns | Will-O-Wisp |
| Twins Rae & Ula | Altaria | Recovery | Roost |
| Backpacker Annie | Aipom | Opening flinch | Fake Out |
| Lass Mai | Accelgor | Poison hazards | Toxic Spikes |
| Parasol Lady Ingrid | Castform | Sun | Sunny Day |
| Pokémon Ranger Parker | Drapion | Item removal | Knock Off |
| Ace Trainer Chandra | Victreebel | Conditional priority | Sucker Punch |
| Psychic Future | Munna | Forced switches | Yawn |
| Clerk ⑭ Gilligan | Pidove | Recovery | Roost |
| Hoopster Derrick | Jolteon | Pivoting | Volt Switch |
| Youngster Masahiro | Bounsweet | Hazard removal | Rapid Spin |
| Pokémon Breeder April | Minccino | Pivoting | U-turn |
| Youngster Mikey | Pidgeot | Pivoting | U-turn |
| Youngster Albert | Crobat | Recovery | Roost |
| Youngster Ian | Sandslash | Hazard removal | Rapid Spin |
| Youngster Joey | Raticate | Scouting | Protect |


## 4. Unova Milestone & Key Trainers (116 Trainers + 2 Inline Challenge Rosters)

### Hugh [Normal] (`tr_161`, `rival`, Split 0)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 5 | **Tepig** | Rock Head | — | Tackle, Tail Whip |

### Hugh [Normal] (`tr_162`, `rival`, Split 0)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 5 | **Oshawott** | Torrent | — | Tackle, Tail Whip |

### Hugh [Normal] (`tr_163`, `rival`, Split 0)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 5 | **Snivy** | Overgrow | — | Tackle, Leer |

### Youngster Pedro [Normal] (`tr_171`, `gym_trainer`, Split 0)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 10 | **Teddiursa** | Pickup | — | Scratch, Lick, Work Up, Fake Tears |
| 10 | **Tandemaus** | Technician | — | Pound, Echoed Voice, Bite, Baby-Doll Eyes |
| 11 | **Litleo** | Competitive | Oran Berry | Work Up, Ember, Headbutt, Leer |

### Lass Serena [Normal] (`tr_172`, `gym_trainer`, Split 0)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 10 | **Buneary** | Scrappy | — | Fake Out, Pound, Quick Attack, Baby-Doll Eyes |
| 10 | **Minccino** | Technician | — | Pound, Echoed Voice, Baby-Doll Eyes, Tickle |
| 11 | **Helioptile** | Dry Skin | Oran Berry | ThunderShock, Mud-Slap, Quick Attack, Charge |

### Cheren [Normal] (`tr_156`, `gym_leader`, Split 0)

> **Field Effect — First Lesson:** Each Pokémon heals 1/8 max HP on its first stat boost.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 11 | **Patrat** | Analytic | — | Work Up, Tackle, Bite, Revenge |
| 12 | **Stufful** | Fluffy | Occa Berry | Force Palm, Brutal Swing, Stomp, Mach Punch |
| 14 | **Lillipup** | Scrappy | Oran Berry | Work Up, Headbutt, Bite, Covet |

### Cheren [Challenge] (`tr_764`, `gym_leader`, Split 0)

> **Field Effect — First Lesson:** Each Pokémon heals 1/8 max HP on its first stat boost.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 10 | **Patrat** | Analytic | — | Work Up, Tackle, Bite, Revenge |
| 11 | **Aipom** | Technician | Silk Scarf | Fake Out, Quick Attack, Astonish, Tail Whip |
| 12 | **Stufful** | Fluffy | Cheri Berry | Mach Punch, Brutal Swing, Force Palm, Baby-Doll Eyes |
| 13 | **Lillipup** | Intimidate | Sitrus Berry | Work Up, Retaliate, Bite, Rock Tomb |

### Hugh [Normal] (`tr_166`, `rival`, Split 0)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 10 | **Scraggy** | Intimidate | Cheri Berry | Low Sweep, Knock Off, Headbutt, Power-Up Punch |
| 10 | **Yamper** | Strong Jaw | — | Nuzzle, Bite, Flame Charge, Tackle |
| 11 | **Tepig** | Intimidate | Oran Berry | Flame Charge, Covet, Ember, Defense Curl |

### Hugh [Normal] (`tr_167`, `rival`, Split 0)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 10 | **Scraggy** | Intimidate | Cheri Berry | Low Sweep, Knock Off, Headbutt, Power-Up Punch |
| 10 | **Yamper** | Strong Jaw | — | Nuzzle, Bite, Flame Charge, Tackle |
| 11 | **Oshawott** | Regenerator | Oran Berry | Water Pulse, Aqua Jet, Knock Off, Focus Energy |

### Hugh [Normal] (`tr_168`, `rival`, Split 0)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 10 | **Scraggy** | Intimidate | Cheri Berry | Low Sweep, Knock Off, Headbutt, Power-Up Punch |
| 10 | **Yamper** | Strong Jaw | — | Nuzzle, Bite, Flame Charge, Tackle |
| 11 | **Snivy** | Adaptability | Oran Berry | Mega Drain, Vine Whip, Glare, Growth |

### Roughneck Nicky [Normal] (`tr_178`, `gym_trainer`, Split 1)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 16 | **Grimer** | Poison Touch | — | Poison Fang, Knock Off, Rock Tomb, Shadow Sneak |
| 17 | **Mareanie** | Regenerator | — | Venoshock, Acid Spray, Round, Toxic Spikes |
| 17 | **Stunky** | Neutralizing Gas | Oran Berry | Bite, Fury Swipes, Feint, Poison Gas |

### Guitarist Billy Jo [Normal] (`tr_179`, `gym_trainer`, Split 1)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 16 | **Venipede** | Speed Boost | — | Venoshock, Poison Fang, Rollout, Defense Curl |
| 17 | **Koffing** | Levitate | — | Venoshock, Round, Clear Smog, Toxic Spikes |
| 17 | **Shroodle** | Prankster | Oran Berry | Venoshock, Poison Fang, Round, Taunt |

### Roxie [Normal] (`tr_157`, `gym_leader`, Split 1)

> **Field Effect — Live Amplifiers:** Damaging sound moves deal 20% more damage for both sides.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 16 | **Glimmet** | Toxic Debris | Oran Berry | Acid Spray, Rock Tomb, Venoshock, Round |
| 16 | **Qwilfish** | Intimidate | Black Sludge | Flip Turn, Barb Barrage, Toxic Spikes, Haze |
| 17 | **Salandit** | Corrosion | — | Venoshock, Ember, Toxic, Round |
| 19 | **Whirlipede** | Speed Boost | Sitrus Berry | Poison Fang, Bug Bite, Rollout, Protect |

### Roxie [Challenge] (`tr_765`, `gym_leader`, Split 1)

> **Field Effect — Live Amplifiers:** Damaging sound moves deal 20% more damage for both sides.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 16 | **Glimmet** | Toxic Debris | Focus Sash | Acid Spray, Rock Tomb, Venoshock, Round |
| 16 | **Koffing** | Levitate | Black Sludge | Venoshock, Clear Smog, Toxic Spikes, Pain Split |
| 17 | **Sneasel (F1)** | Poison Touch | Expert Belt | Aerial Ace, Brick Break, Quick Attack, Taunt |
| 17 | **Salandit** | Corrosion | Sitrus Berry | Venoshock, Ember, Toxic, Round |
| 18 | **Whirlipede** | Speed Boost | Eviolite | Poison Fang, Bug Bite, Rollout, Protect |

### Hugh [Normal] (`tr_588`, `rival`, Split 2)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 20 | **Scraggy** | Intimidate | Eviolite | Brick Break, Payback, Headbutt, Rock Tomb |
| 20 | **Yamper** | Strong Jaw | — | Spark, Bite, Volt Switch, Nuzzle |
| 21 | **Pignite** | Intimidate | Sitrus Berry | Flame Charge, Bulldoze, Power-Up Punch, Rock Tomb |

### Hugh [Normal] (`tr_589`, `rival`, Split 2)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 20 | **Scraggy** | Intimidate | Eviolite | Brick Break, Payback, Headbutt, Rock Tomb |
| 20 | **Yamper** | Strong Jaw | — | Spark, Bite, Volt Switch, Nuzzle |
| 21 | **Dewott** | Sharpness | Sitrus Berry | Razor Shell, Revenge, Aqua Jet, Aerial Ace |

### Hugh [Normal] (`tr_590`, `rival`, Split 2)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 20 | **Scraggy** | Intimidate | Eviolite | Brick Break, Payback, Headbutt, Rock Tomb |
| 20 | **Yamper** | Strong Jaw | — | Spark, Bite, Volt Switch, Nuzzle |
| 21 | **Servine** | Adaptability | Sitrus Berry | Leaf Tornado, DragonBreath, Glare, Growth |

### Harlequin Jack [Normal] (`tr_735`, `gym_trainer`, Split 2)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 21 | **Tarountula** | Insomnia | — | Sticky Web, Struggle Bug, Assurance, Bug Bite |
| 22 | **Swadloon** | Sharpness | Oran Berry | Struggle Bug, Razor Leaf, Protect, Pounce |

### Harlequin Gary [Normal] (`tr_736`, `gym_trainer`, Split 2)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 21 | **Volbeat** | Prankster | — | Taunt, U-turn, Brick Break, Struggle Bug |
| 21 | **Kricketune** | Technician | — | Fury Cutter, Struggle Bug, Pounce, Aerial Ace |
| 22 | **Dwebble** | Sturdy | Oran Berry | Rock Tomb, Bug Bite, Stealth Rock, Protect |

### Harlequin Anders [Normal] (`tr_737`, `gym_trainer`, Split 2)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 21 | **Shelmet** | Infiltrator | — | Spikes, Encore, Struggle Bug, Mega Drain |
| 21 | **Scyther** | Sharpness | — | Quick Attack, Aerial Ace, Fury Cutter, Pounce |
| 22 | **Dottler** | Psychic Surge | Light Clay | Struggle Bug, Psybeam, Reflect, Light Screen |

### Burgh [Normal] (`tr_154`, `gym_leader`, Split 2)

> **Field Effect — Silk Canopy:** Attacks deal 20% more damage to targets with lowered Speed.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 22 | **Ribombee** | Shield Dust | SilverPowder | Sticky Web, Draining Kiss, Struggle Bug, Stun Spore |
| 22 | **Dwebble** | Sturdy | Eviolite | Stealth Rock, Rock Tomb, Bug Bite, Rock Polish |
| 23 | **Scizor** | Technician | Scizorite | Bullet Punch, Pounce, U-turn, Dual Wingbeat |
| 25 | **Leavanny** | Sharpness | Sitrus Berry | Razor Leaf, X-Scissor, Shadow Claw, Swords Dance |

### Burgh [Challenge] (`tr_766`, `gym_leader`, Split 2)

> **Field Effect — Silk Canopy:** Attacks deal 20% more damage to targets with lowered Speed.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 22 | **Ribombee** | Shield Dust | Focus Sash | Sticky Web, Draining Kiss, Struggle Bug, Calm Mind |
| 22 | **Dwebble** | Sturdy | Eviolite | Protect, Rock Blast, Skitter Smack, Rock Polish |
| 23 | **Vivillon** | Compoundeyes | Sitrus Berry | Sleep Powder, Air Slash, Struggle Bug, Psybeam |
| 23 | **Scizor** | Technician | Scizorite | Bullet Punch, Pounce, Dual Wingbeat, U-turn |
| 24 | **Leavanny** | Sharpness | Life Orb | Razor Leaf, X-Scissor, Shadow Claw, Swords Dance |

### Colress [Normal] (`tr_358`, `evil_boss`, Split 3)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 24 | **Magnemite** | Sturdy | Eviolite | Volt Switch, Flash Cannon, Thunder Wave, Reflect |
| 24 | **Elgyem** | Analytic | Light Clay | Psyshock, Thunderbolt, Calm Mind, Light Screen |
| 25 | **Metang** | Clear Body | Metal Coat | Meteor Mash, Zen Headbutt, Bullet Punch, Agility |
| 26 | **Klink** | Clear Body | Sitrus Berry | Gear Grind, Volt Switch, Shift Gear, Protect |

### Beauty Nikola [Normal] (`tr_207`, `gym_trainer`, Split 3)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 27 | **Elekid** | Motor Drive | — | Volt Switch, Low Kick, Quick Attack, Light Screen |
| 28 | **Voltorb** | Aftermath | Sitrus Berry | Volt Switch, Elec. Terrain, Electro Ball, Taunt |

### Beauty Fleming [Normal] (`tr_208`, `gym_trainer`, Split 3)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 27 | **Helioptile** | Dry Skin | — | Volt Switch, Parabolic Charge, Grass Knot, Quick Attack |
| 28 | **Kilowattrel** | Competitive | Sitrus Berry | Volt Switch, Air Slash, Roost, Tailwind |

### Lady Colette [Normal] (`tr_148`, `gym_trainer`, Split 3)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 27 | **Flaaffy** | Mold Breaker | Light Clay | Volt Switch, Reflect, Light Screen, Elec. Terrain |
| 28 | **Furfrou** | Fur Coat | Sitrus Berry | Headbutt, Bite, Charm, Cotton Guard |

### Elesa [Normal] (`tr_153`, `gym_leader`, Split 3)

> **Field Effect — Catwalk Spotlight:** U-turn, Volt Switch, and Flip Turn deal 30% more damage.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 28 | **Pincurchin** | Electric Surge | Terrain Extender | Volt Switch, Sludge Bomb, Scald, Spikes |
| 28 | **Emolga** | Motor Drive | Charti Berry | Volt Switch, Air Slash, Encore, Roost |
| 29 | **Raichu** | Lightningrod | Shuca Berry | Rising Voltage, Surf, Grass Knot, Nasty Plot |
| 29 | **Eelektross** | Levitate | Eelektrossite | Discharge, Scald, Acid Spray, Volt Switch |
| 31 | **Zebstrika** | Motor Drive | Magnet | Volt Switch, Flame Charge, Supercell Slam, Quick Attack |

### Elesa [Challenge] (`tr_767`, `gym_leader`, Split 3)

> **Field Effect — Catwalk Spotlight:** U-turn, Volt Switch, and Flip Turn deal 30% more damage.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 28 | **Pincurchin** | Electric Surge | Terrain Extender | Volt Switch, Sludge Bomb, Scald, Spikes |
| 28 | **Emolga** | Motor Drive | Heavy-Duty Boots | Volt Switch, Air Slash, Encore, Roost |
| 29 | **Raichu** | Lightningrod | Focus Sash | Rising Voltage, Surf, Grass Knot, Nasty Plot |
| 29 | **Toxtricity** | Punk Rock | Expert Belt | Overdrive, Sludge Bomb, Boomburst, Volt Switch |
| 29 | **Eelektross** | Levitate | Eelektrossite | Rising Voltage, Scald, Flamethrower, Volt Switch |
| 30 | **Zebstrika** | Motor Drive | Life Orb | Volt Switch, Flare Blitz, Supercell Slam, High Horsepower |

### Worker Maynard [Normal] (`tr_319`, `gym_trainer`, Split 4)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 32 | **Graveler** | Sturdy | — | Stealth Rock, Rock Slide, Bulldoze, Explosion |
| 33 | **Krokorok** | Intimidate | — | Earthquake, Crunch, Rock Slide, Taunt |

### Worker Pasqual [Normal] (`tr_320`, `gym_trainer`, Split 4)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 32 | **Baltoy** | Levitate | Smooth Rock | Sandstorm, Earth Power, Psybeam, Reflect |
| 32 | **Drilbur** | Sand Rush | — | Earthquake, Rock Slide, Rapid Spin, Swords Dance |
| 33 | **Marowak** | Battle Armor | — | Bonemerang, Shadow Bone, Rock Slide, Brick Break |

### Worker Tibor [Normal] (`tr_321`, `gym_trainer`, Split 4)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 32 | **Hippopotas** | Sand Stream | — | Stealth Rock, Bulldoze, Slack Off, Yawn |
| 33 | **Krokorok** | Intimidate | — | Crunch, Bulldoze, Rock Tomb, Taunt |

### Worker Noel [Normal] (`tr_324`, `gym_trainer`, Split 4)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 32 | **Donphan** | Sturdy | — | Rapid Spin, Earthquake, Ice Shard, Knock Off |
| 33 | **Gastrodon** | Storm Drain | Sitrus Berry | Earth Power, Scald, Ice Beam, Recover |

### Clay [Normal] (`tr_158`, `gym_leader`, Split 4)

> **Field Effect — Mine Dust:** Battle opens in a Sandstorm until either side changes weather.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 34 | **Hippowdon** | Sand Stream | Smooth Rock | Stealth Rock, Earthquake, Roar, Slack Off |
| 33 | **Sandslash** | Sand Rush | Soft Sand | Earthquake, Rock Slide, X-Scissor, Rapid Spin |
| 34 | **Seismitoad** | Water Absorb | Rindo Berry | Liquidation, Bulldoze, Drain Punch, Protect |
| 34 | **Gliscor** | Tough Claws | Yache Berry | Earthquake, Knock Off, U-turn, Roost |
| 36 | **Excadrill** | Sand Rush | Excadrite | Earthquake, Iron Head, Rock Slide, Swords Dance |

### Clay [Challenge] (`tr_768`, `gym_leader`, Split 4)

> **Field Effect — Mine Dust:** Battle opens in a Sandstorm until either side changes weather.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 34 | **Hippowdon** | Sand Stream | Smooth Rock | Stealth Rock, Earthquake, Body Press, Slack Off |
| 33 | **Mudsdale** | Stamina | Leftovers | High Horsepower, Body Press, Heavy Slam, Rock Slide |
| 34 | **Seismitoad** | Water Absorb | Rindo Berry | Liquidation, Earthquake, Poison Jab, Knock Off |
| 34 | **Gliscor** | Poison Heal | Toxic Orb | Earthquake, Facade, Swords Dance, Protect |
| 34 | **Golem** | Sturdy | Passho Berry | Rock Polish, Earthquake, Rock Slide, Sucker Punch |
| 35 | **Excadrill** | Sand Rush | Excadrite | High Horsepower, Iron Head, Rock Slide, Swords Dance |

### Hugh [Normal] (`tr_368`, `rival`, Split 4)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 34 | **Scrafty** | Intimidate | Sitrus Berry | Drain Punch, Crunch, Rock Slide, Bulk Up |
| 34 | **Boltund** | Strong Jaw | Expert Belt | Thunder Fang, Bite, Play Rough, Volt Switch |
| 35 | **Pignite** | Intimidate | Eviolite | Fire Punch, Earthquake, Bulk Up, Brick Break |

### Hugh [Normal] (`tr_369`, `rival`, Split 4)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 34 | **Scrafty** | Intimidate | Sitrus Berry | Drain Punch, Crunch, Rock Slide, Bulk Up |
| 34 | **Boltund** | Strong Jaw | Expert Belt | Thunder Fang, Bite, Play Rough, Volt Switch |
| 35 | **Dewott** | Sharpness | Eviolite | Scald, Sacred Sword, Air Slash, Knock Off |

### Hugh [Normal] (`tr_370`, `rival`, Split 4)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 34 | **Scrafty** | Intimidate | Sitrus Berry | Drain Punch, Crunch, Rock Slide, Bulk Up |
| 34 | **Boltund** | Strong Jaw | Expert Belt | Thunder Fang, Bite, Play Rough, Volt Switch |
| 35 | **Servine** | Adaptability | Eviolite | Leaf Blade, Dragon Pulse, Knock Off, Leech Seed |

### Pilot Flynn [Normal] (`tr_149`, `gym_trainer`, Split 5)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 38 | **Staraptor** | Intimidate | — | Brave Bird, Close Combat, U-turn, Quick Attack |
| 39 | **Noctowl** | Tinted Lens | — | Calm Mind, Air Slash, Moonblast, Roost |

### Pilot Winslow [Normal] (`tr_150`, `gym_trainer`, Split 5)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 38 | **Togekiss** | Super Luck | Sitrus Berry | Tailwind, Air Slash, Dazzling Gleam, Roost |
| 39 | **Sigilyph** | Magic Guard | — | Air Slash, Psychic, Energy Ball, Heat Wave |

### Pilot Ewing [Normal] (`tr_151`, `gym_trainer`, Split 5)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 38 | **Pidgeot** | Gale Wings | — | Tailwind, Hurricane, Heat Wave, U-turn |
| 39 | **Unfezant** | Gale Wings | — | Brave Bird, Return, Taunt, Quick Attack |

### Pilot Chase [Normal] (`tr_152`, `gym_trainer`, Split 5)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 38 | **Mantine** | Water Absorb | — | Roost, Scald, Air Slash, Haze |
| 39 | **Gyarados** | Intimidate | — | Waterfall, Bounce, Crunch, Dragon Dance |

### Pilot Elron [Normal] (`tr_332`, `gym_trainer`, Split 5)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 38 | **Aerodactyl** | Moxie | — | Stealth Rock, Rock Slide, Dual Wingbeat, Tailwind |
| 39 | **Archeops** | Tough Claws | — | Acrobatics, Rock Slide, U-turn, Earth Power |

### Skyla [Normal] (`tr_155`, `gym_leader`, Split 5)

> **Field Effect — Wind Tunnel:** Flying-type moves deal 20% more damage for both sides.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 39 | **Skarmory** | Sturdy | Rocky Helmet | Stealth Rock, Tailwind, Brave Bird, Roost |
| 39 | **Talonflame** | Gale Wings | Sharp Beak | Tailwind, Flare Blitz, Brave Bird, U-turn |
| 39 | **Kilowattrel** | Competitive | Magnet | Volt Switch, Air Slash, Thunderbolt, Roost |
| 40 | **Altaria** | Natural Cure | Altarianite | Hyper Voice, Dragon Pulse, Calm Mind, Roost |
| 42 | **Swanna** | No Guard | Expert Belt | Hurricane, Hydro Pump, Ice Beam, Roost |

### Skyla [Challenge] (`tr_769`, `gym_leader`, Split 5)

> **Field Effect — Wind Tunnel:** Flying-type moves deal 20% more damage for both sides.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 39 | **Skarmory** | Sturdy | Rocky Helmet | Iron Defense, Body Press, Brave Bird, Roost |
| 39 | **Talonflame** | Gale Wings | Heavy-Duty Boots | Tailwind, Flare Blitz, Brave Bird, Will-O-Wisp |
| 40 | **Kilowattrel** | Competitive | Focus Sash | Hurricane, Thunderbolt, Volt Switch, Tailwind |
| 40 | **Braviary** | Defiant | Choice Scarf | Brave Bird, Close Combat, Iron Head, U-turn |
| 40 | **Altaria** | Natural Cure | Altarianite | Hyper Voice, Dragon Pulse, Calm Mind, Roost |
| 41 | **Swanna** | No Guard | Life Orb | Hurricane, Hydro Pump, Ice Beam, Roost |

### Hugh [Normal] (`tr_378`, `rival`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 41 | **Unfezant** | Gale Wings | Heavy-Duty Boots | Brave Bird, Return, U-turn, Tailwind |
| 41 | **Simipour** | Competitive | Sitrus Berry | Scald, Ice Beam, Grass Knot, Acrobatics |
| 41 | **Bouffalant** | Sap Sipper | Assault Vest | Head Charge, Earthquake, Wild Charge, Megahorn |
| 42 | **Scrafty** | Intimidate | Leftovers | Drain Punch, Crunch, Ice Punch, Dragon Dance |
| 43 | **Emboar** | Intimidate | Life Orb | Flare Blitz, Earthquake, Superpower, Wild Charge |

### Hugh [Normal] (`tr_379`, `rival`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 41 | **Unfezant** | Gale Wings | Heavy-Duty Boots | Brave Bird, Return, U-turn, Tailwind |
| 41 | **Simisage** | Tough Claws | Sitrus Berry | Giga Drain, Focus Blast, Rock Slide, Acrobatics |
| 41 | **Bouffalant** | Sap Sipper | Assault Vest | Head Charge, Earthquake, Wild Charge, Megahorn |
| 42 | **Scrafty** | Intimidate | Leftovers | Drain Punch, Crunch, Ice Punch, Dragon Dance |
| 43 | **Samurott** | Sharpness | Life Orb | Razor Shell, Ice Beam, Sacred Sword, Protect |

### Hugh [Normal] (`tr_380`, `rival`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 41 | **Unfezant** | Gale Wings | Heavy-Duty Boots | Brave Bird, Return, U-turn, Tailwind |
| 41 | **Simisear** | Sheer Force | Sitrus Berry | Flamethrower, Focus Blast, Grass Knot, Acrobatics |
| 41 | **Bouffalant** | Sap Sipper | Assault Vest | Head Charge, Earthquake, Wild Charge, Megahorn |
| 42 | **Scrafty** | Intimidate | Leftovers | Drain Punch, Crunch, Ice Punch, Dragon Dance |
| 43 | **Serperior** | Adaptability | Life Orb | Leaf Storm, Dragon Pulse, Hidden Power, Protect |

### Veteran Lucius [Normal] (`tr_381`, `gym_trainer`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 44 | **Gabite** | Rough Skin | Rocky Helmet | Earthquake, Dragon Claw, Rock Slide, Stealth Rock |
| 44 | **Zweilous** | Hustle | Sitrus Berry | Crunch, Dragon Tail, Fire Fang, Body Slam |
| 45 | **Fraxure** | Mold Breaker | Eviolite | Dragon Dance, Dragon Claw, Iron Head, X-Scissor |

### Veteran Jerry [Normal] (`tr_382`, `gym_trainer`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 45 | **Flapple** | Tough Claws | — | Dragon Dance, Grav Apple, Dragon Rush, U-turn |
| 45 | **Noivern** | Infiltrator | Heavy-Duty Boots | Draco Meteor, Hurricane, Flamethrower, U-turn |
| 46 | **Druddigon** | Rough Skin | Rocky Helmet | Dragon Claw, Fire Punch, Sucker Punch, Glare |

### Veteran Rhona [Normal] (`tr_383`, `gym_trainer`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 45 | **Appletun** | Thick Fat | Leftovers | Apple Acid, Dragon Pulse, Recover, Leech Seed |
| 45 | **Sliggoo** | Sap Sipper | Eviolite | Dragon Pulse, Muddy Water, Sludge Bomb, Acid Armor |
| 46 | **Dragalge** | Adaptability | Black Sludge | Sludge Bomb, Dragon Pulse, Focus Blast, Flip Turn |

### Veteran Ron [Normal] (`tr_384`, `gym_trainer`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 45 | **Tatsugiri** | Storm Drain | Focus Sash | Draco Meteor, Muddy Water, Icy Wind, Nasty Plot |
| 45 | **Drakloak** | Clear Body | Eviolite | Dragon Pulse, Hex, Will-O-Wisp, U-turn |
| 46 | **Turtonator** | Shell Armor | White Herb | Shell Smash, Flamethrower, Dragon Pulse, Flash Cannon |

### Veteran Denae [Normal] (`tr_385`, `gym_trainer`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 45 | **Cyclizar** | Regenerator | Heavy-Duty Boots | Shift Gear, Dragon Claw, Rapid Spin, U-turn |
| 45 | **Duraludon** | Light Metal | Assault Vest | Flash Cannon, Dragon Pulse, Body Press, Thunderbolt |
| 46 | **Tyrantrum** | Rock Head | Sitrus Berry | Head Smash, Dragon Claw, Earthquake, Dragon Dance |

### Drayden [Normal] (`tr_159`, `gym_leader`, Split 6)

> **Field Effect — Counterweight:** Taking damage earlier in the turn boosts your attack by 20%.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 45 | **Druddigon** | Rough Skin | Rocky Helmet | Stealth Rock, Glare, Dragon Tail, Fire Punch |
| 45 | **Flygon** | Tinted Lens | Soft Sand | Earthquake, Scale Shot, U-turn, Dragon Dance |
| 45 | **Goodra** | Sap Sipper | Leftovers | Draco Meteor, Surf, Sludge Bomb, Flamethrower |
| 46 | **Drampa** | Berserk | Drampanite | Hyper Voice, Dragon Pulse, Flamethrower, Roost |
| 48 | **Haxorus** | Mold Breaker | Lum Berry | Scale Shot, Iron Head, Earthquake, Dragon Dance |

### Drayden [Challenge] (`tr_770`, `gym_leader`, Split 6)

> **Field Effect — Counterweight:** Taking damage earlier in the turn boosts your attack by 20%.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 45 | **Druddigon** | Rough Skin | Rocky Helmet | Stealth Rock, Glare, Dragon Tail, Gunk Shot |
| 45 | **Flygon** | Tinted Lens | Choice Scarf | Earthquake, Scale Shot, U-turn, Stone Edge |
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
| 50 | **Abomasnow** | Snow Warning | Light Clay | Blizzard, Wood Hammer, Aurora Veil, Ice Shard |
| 50 | **Cryogonal** | Levitate | Heavy-Duty Boots | Freeze-Dry, Blizzard, Flash Cannon, Recover |
| 50 | **Cetitan** | Slush Rush | Sitrus Berry | Icicle Crash, Liquidation, Earthquake, Ice Shard |
| 51 | **Weavile** | Technician | Focus Sash | Triple Axel, Knock Off, Ice Shard, Swords Dance |

### Shadow Triad [Normal] (`tr_583`, `evil_boss`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 49 | **Sneasler** | Unburden | White Herb | Close Combat, Dire Claw, Acrobatics, U-turn |
| 49 | **Bisharp** | Defiant | Eviolite | Iron Head, Sucker Punch, Night Slash, Swords Dance |
| 49 | **Zoroark** | Illusion | Focus Sash | Dark Pulse, Flamethrower, Sludge Bomb, Nasty Plot |
| 50 | **Weavile** | Technician | Expert Belt | Triple Axel, Knock Off, Ice Shard, Low Kick |

### Swimmer Kyle [Normal] (`tr_308`, `gym_trainer`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 49 | **Lumineon** | Storm Drain | Damp Rock | Rain Dance, Surf, Ice Beam, U-turn |
| 49 | **Swanna** | No Guard | — | Surf, Hurricane, Ice Beam, Roost |
| 50 | **Cramorant** | Gulp Missile | Sitrus Berry | Surf, Air Slash, Ice Beam, Roost |

### Swimmer Kaoru [Normal] (`tr_309`, `gym_trainer`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 49 | **Toxapex** | Regenerator | Black Sludge | Toxic Spikes, Scald, Toxic, Recover |
| 50 | **Clawitzer** | Mega Launcher | Expert Belt | Water Pulse, Dark Pulse, Aura Sphere, Ice Beam |

### Swimmer Harold [Normal] (`tr_310`, `gym_trainer`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 49 | **Grapploct** | Iron Fist | Leftovers | Drain Punch, Liquidation, Ice Punch, Bulk Up |
| 50 | **Floatzel** | Swift Swim | Expert Belt | Rain Dance, Liquidation, Ice Fang, Flip Turn |

### Swimmer Desiree [Normal] (`tr_311`, `gym_trainer`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 49 | **Lapras** | Water Absorb | Leftovers | Freeze-Dry, Surf, Thunderbolt, Ice Shard |
| 50 | **Milotic** | Marvel Scale | Flame Orb | Scald, Moonblast, Ice Beam, Recover |

### Marlon [Normal] (`tr_160`, `gym_leader`, Split 7)

> **Field Effect — High Tide:** Battle opens in Rain until either side changes weather.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 50 | **Pelipper** | Drizzle | Damp Rock | Weather Ball, Hurricane, U-turn, Roost |
| 50 | **Barraskewda** | Swift Swim | Mystic Water | Liquidation, Close Combat, Poison Jab, Flip Turn |
| 50 | **Carracosta** | Sturdy | White Herb | Shell Smash, Waterfall, Rock Slide, Aqua Jet |
| 51 | **Ludicolo** | Swift Swim | — | Weather Ball, Giga Drain, Ice Beam, Rain Dance |
| 51 | **Starmie** | Natural Cure | Starminite | Liquidation, Psycho Cut, Ice Spinner, Recover |
| 53 | **Jellicent** | Water Absorb | Sitrus Berry | Water Spout, Shadow Ball, Taunt, Recover |

### Marlon [Challenge] (`tr_771`, `gym_leader`, Split 7)

> **Field Effect — High Tide:** Battle opens in Rain until either side changes weather.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 50 | **Pelipper** | Drizzle | Damp Rock | Weather Ball, Hurricane, U-turn, Roost |
| 50 | **Barraskewda** | Swift Swim | Choice Band | Wave Crash, Close Combat, Ice Fang, Flip Turn |
| 50 | **Carracosta** | Sturdy | White Herb | Shell Smash, Liquidation, Stone Edge, Aqua Jet |
| 51 | **Kingdra** | Swift Swim | Life Orb | Hydro Pump, Dragon Pulse, Ice Beam, Hurricane |
| 51 | **Starmie** | Analytic | Starminite | Liquidation, Psycho Cut, Ice Spinner, Flip Turn |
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
| 51 | **Accelgor** | Sheer Force | Life Orb | Bug Buzz, Sludge Bomb, Focus Blast, Energy Ball |
| 51 | **Bisharp** | Defiant | Eviolite | Night Slash, Iron Head, Sucker Punch, Swords Dance |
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
| 51 | **Dusknoir** | Iron Fist | Assault Vest | Shadow Sneak, Poltergeist, Drain Punch, Earthquake |
| 51 | **Gengar** | Levitate | Focus Sash | Shadow Ball, Sludge Wave, Focus Blast, Nasty Plot |
| 52 | **Banette** | Tough Claws | Banettite | Shadow Claw, Double-Edge, Sucker Punch, Will-O-Wisp |

### Colress [Normal] (`tr_344`, `evil_boss`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 55 | **Magnezone** | Sturdy | Terrain Extender | Elec. Terrain, Volt Switch, Flash Cannon, Body Press |
| 55 | **Vikavolt** | Levitate | Heavy-Duty Boots | Bug Buzz, Rising Voltage, Energy Ball, Sticky Web |
| 55 | **Rotom (F2)** | Levitate | Sitrus Berry | Volt Switch, Hydro Pump, Will-O-Wisp, Pain Split |
| 56 | **Beheeyem** | Analytic | Leftovers | Psychic, Rising Voltage, Energy Ball, Recover |
| 56 | **Metagross** | Clear Body | Metagrossite | Meteor Mash, Earthquake, Ice Punch, Bullet Punch |
| 58 | **Klinklang** | Clear Body | Life Orb | Shift Gear, Gear Grind, Wild Charge, Facade |

### Colress [Challenge] (`tr_931`, `evil_boss`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 54 | **Magnezone** | Sturdy | Air Balloon | Elec. Terrain, Volt Switch, Flash Cannon, Body Press |
| 54 | **Vikavolt** | Levitate | Heavy-Duty Boots | Bug Buzz, Rising Voltage, Energy Ball, Sticky Web |
| 54 | **Rotom (F2)** | Levitate | Leftovers | Volt Switch, Hydro Pump, Will-O-Wisp, Thunderbolt |
| 55 | **Beheeyem** | Analytic | Assault Vest | Psychic, Rising Voltage, Energy Ball, Signal Beam |
| 55 | **Metagross** | Clear Body | Metagrossite | Meteor Mash, Earthquake, Ice Punch, Bullet Punch |
| 57 | **Klinklang** | Clear Body | Life Orb | Shift Gear, Gear Grind, Wild Charge, Magnet Rise |

### Ghetsis [Normal] (`tr_345`, `evil_boss`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 55 | **Cofagrigus** | Mummy | Leftovers | Will-O-Wisp, Hex, Flash Cannon, Body Press |
| 55 | **Seismitoad** | Water Absorb | Rindo Berry | Stealth Rock, Liquidation, Earthquake, Poison Jab |
| 55 | **Toxicroak** | Dry Skin | Focus Sash | Drain Punch, Gunk Shot, Sucker Punch, Toxic |
| 56 | **Eelektross** | Levitate | Assault Vest | Volt Switch, Scald, Flamethrower, Giga Drain |
| 56 | **Malamar** | Contrary | Malamarite | Superpower, Knock Off, Psycho Cut, Rock Slide |
| 58 | **Hydreigon** | Levitate | Life Orb | Draco Meteor, Dark Pulse, Fire Blast, Flash Cannon |

### Ghetsis [Challenge] (`tr_932`, `evil_boss`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 54 | **Cofagrigus** | Mummy | Colbur Berry | Will-O-Wisp, Hex, Shadow Ball, Body Press |
| 54 | **Seismitoad** | Water Absorb | Leftovers | Stealth Rock, Liquidation, Earthquake, Toxic |
| 54 | **Toxicroak** | Dry Skin | Focus Sash | Drain Punch, Gunk Shot, Sucker Punch, Swords Dance |
| 55 | **Eelektross** | Levitate | Assault Vest | Volt Switch, Scald, Flamethrower, Giga Drain |
| 55 | **Malamar** | Contrary | Malamarite | Superpower, Knock Off, Psycho Cut, Rock Slide |
| 57 | **Hydreigon** | Levitate | Life Orb | Draco Meteor, Dark Pulse, Fire Blast, Earth Power |

### Hugh [Normal] (`tr_684`, `rival`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 57 | **Unfezant** | Gale Wings | Heavy-Duty Boots | Brave Bird, Return, U-turn, Tailwind |
| 57 | **Simipour** | Competitive | Focus Sash | Hydro Pump, Ice Beam, Grass Knot, Nasty Plot |
| 57 | **Bouffalant** | Sap Sipper | Assault Vest | Head Charge, Earthquake, Wild Charge, Close Combat |
| 57 | **Boltund** | Strong Jaw | Choice Scarf | Supercell Slam, Crunch, Play Rough, Volt Switch |
| 58 | **Scrafty** | Intimidate | Scraftinite | Drain Punch, Crunch, Ice Punch, Dragon Dance |
| 59 | **Emboar** | Intimidate | Life Orb | Flare Blitz, Headlong Rush, Superpower, Wild Charge |

### Hugh [Normal] (`tr_685`, `rival`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 57 | **Unfezant** | Gale Wings | Heavy-Duty Boots | Brave Bird, Return, U-turn, Tailwind |
| 57 | **Simisage** | Sap Sipper | Focus Sash | Leaf Storm, Focus Blast, Rock Slide, Nasty Plot |
| 57 | **Bouffalant** | Sap Sipper | Assault Vest | Head Charge, Earthquake, Wild Charge, Close Combat |
| 57 | **Boltund** | Strong Jaw | Choice Scarf | Supercell Slam, Crunch, Play Rough, Volt Switch |
| 58 | **Scrafty** | Intimidate | Scraftinite | Drain Punch, Crunch, Ice Punch, Dragon Dance |
| 59 | **Samurott** | Sharpness | Life Orb | Liquidation, Sacred Sword, Ice Beam, Protect |

### Hugh [Normal] (`tr_686`, `rival`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 57 | **Unfezant** | Gale Wings | Heavy-Duty Boots | Brave Bird, Return, U-turn, Tailwind |
| 57 | **Simisear** | Sheer Force | Focus Sash | Fire Blast, Focus Blast, Grass Knot, Nasty Plot |
| 57 | **Bouffalant** | Sap Sipper | Assault Vest | Head Charge, Earthquake, Wild Charge, Close Combat |
| 57 | **Boltund** | Strong Jaw | Choice Scarf | Supercell Slam, Crunch, Play Rough, Volt Switch |
| 58 | **Scrafty** | Intimidate | Scraftinite | Drain Punch, Crunch, Ice Punch, Dragon Dance |
| 59 | **Serperior** | Adaptability | Life Orb | Leaf Storm, Dragon Pulse, Glare, Protect |

### Shauntal [Normal] (`tr_38`, `elite_four`, Split 8)

> **Field Effect — Cliffhanger:** Pokémon at or below 1/3 HP deal 30% more damage.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 58 | **Cofagrigus** | Mummy | Leftovers | Will-O-Wisp, Hex, Flash Cannon, Body Press |
| 58 | **Golurk** | No Guard | Soft Sand | Earthquake, Poltergeist, Drain Punch, Rock Slide |
| 58 | **Drifblim** | Unburden | Sitrus Berry | Shadow Ball, Air Slash, Will-O-Wisp, Calm Mind |
| 59 | **Gengar** | Levitate | Expert Belt | Shadow Ball, Sludge Wave, Focus Blast, Dazzling Gleam |
| 61 | **Chandelure** | Flash Fire | Chandelurite | Fire Blast, Shadow Ball, Energy Ball, Trick Room |

### Shauntal [Challenge] (`tr_772`, `elite_four`, Split 8)

> **Field Effect — Cliffhanger:** Pokémon at or below 1/3 HP deal 30% more damage.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 58 | **Cofagrigus** | Mummy | Leftovers | Will-O-Wisp, Hex, Flash Cannon, Body Press |
| 58 | **Golurk** | No Guard | Choice Band | Earthquake, Poltergeist, Superpower, Ice Punch |
| 59 | **Dragapult** | Infiltrator | Heavy-Duty Boots | Dragon Darts, Hex, Will-O-Wisp, U-turn |
| 59 | **Annihilape** | Defiant | Rocky Helmet | Rage Fist, Drain Punch, Bulk Up, Taunt |
| 59 | **Gengar** | Levitate | Focus Sash | Shadow Ball, Sludge Wave, Focus Blast, Nasty Plot |
| 60 | **Chandelure** | Infiltrator | Chandelurite | Overheat, Shadow Ball, Energy Ball, Flame Charge |

### Grimsley [Normal] (`tr_40`, `elite_four`, Split 8)

> **Field Effect — All In:** Moves with under 100% accuracy deal 20% more damage.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 58 | **Liepard** | Prankster | Focus Sash | Fake Out, Knock Off, Encore, U-turn |
| 58 | **Krookodile** | Intimidate | Soft Sand | Earthquake, Knock Off, Stone Edge, Stealth Rock |
| 58 | **Scrafty** | Intimidate | Leftovers | Drain Punch, Crunch, Ice Punch, Dragon Dance |
| 59 | **Houndoom** | Flash Fire | Life Orb | Dark Pulse, Flamethrower, Sludge Bomb, Nasty Plot |
| 61 | **Absol** | Sharpness | Absolite | Night Slash, Play Rough, Close Combat, Swords Dance |

### Grimsley [Challenge] (`tr_773`, `elite_four`, Split 8)

> **Field Effect — All In:** Moves with under 100% accuracy deal 20% more damage.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 58 | **Liepard** | Prankster | Focus Sash | Fake Out, Taunt, Encore, Parting Shot |
| 58 | **Krookodile** | Moxie | Choice Scarf | Earthquake, Crunch, Close Combat, Stone Edge |
| 59 | **Scrafty** | Intimidate | Sitrus Berry | Drain Punch, Knock Off, Iron Head, Dragon Dance |
| 59 | **Weavile** | Technician | Life Orb | Triple Axel, Knock Off, Ice Shard, Swords Dance |
| 59 | **Kingambit** | Supreme Overlord | Leftovers | Kowtow Cleave, Iron Head, Sucker Punch, Swords Dance |
| 60 | **Absol** | Sharpness | Absolite | Night Slash, Play Rough, Close Combat, Knock Off |

### Marshal [Normal] (`tr_39`, `elite_four`, Split 8)

> **Field Effect — Iron Dojo:** Contact moves deal 20% more damage for both sides.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 58 | **Throh** | Guts | Leftovers | Storm Throw, Knock Off, Earthquake, Bulk Up |
| 58 | **Sawk** | Sturdy | Black Belt | Close Combat, Stone Edge, Poison Jab, Knock Off |
| 58 | **Mienshao** | Regenerator | Expert Belt | High Jump Kick, U-turn, Knock Off, Fake Out |
| 59 | **Lucario** | Inner Focus | Lucarionite | Aura Sphere, Flash Cannon, Dark Pulse, Vacuum Wave |
| 61 | **Conkeldurr** | Guts | Flame Orb | Drain Punch, Mach Punch, Knock Off, Facade |

### Marshal [Challenge] (`tr_774`, `elite_four`, Split 8)

> **Field Effect — Iron Dojo:** Contact moves deal 20% more damage for both sides.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 58 | **Mienshao** | Regenerator | Focus Sash | Close Combat, U-turn, Knock Off, Fake Out |
| 58 | **Sawk** | Sturdy | Choice Scarf | Close Combat, Stone Edge, Ice Punch, Earthquake |
| 59 | **Hawlucha** | Unburden | White Herb | Acrobatics, Close Combat, Iron Head, Swords Dance |
| 59 | **Annihilape** | Defiant | Leftovers | Rage Fist, Drain Punch, Ice Punch, Bulk Up |
| 59 | **Lucario** | Inner Focus | Lucarionite | Aura Sphere, Flash Cannon, Vacuum Wave, Nasty Plot |
| 60 | **Conkeldurr** | Guts | Flame Orb | Drain Punch, Mach Punch, Ice Punch, Facade |

### Caitlin [Normal] (`tr_41`, `elite_four`, Split 8)

> **Field Effect — Astral Chamber:** Psychic-type moves deal 20% more damage for both sides.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 58 | **Musharna** | Synchronize | Leftovers | Psychic Noise, Moonblast, Calm Mind, Moonlight |
| 58 | **Sigilyph** | Magic Guard | Sitrus Berry | Air Slash, Psyshock, Heat Wave, Roost |
| 58 | **Reuniclus** | Magic Guard | Life Orb | Psychic Noise, Focus Blast, Shadow Ball, Recover |
| 59 | **Metagross** | Clear Body | Metal Coat | Meteor Mash, Earthquake, Ice Punch, Bullet Punch |
| 61 | **Gardevoir** | Trace | Gardevoirite | Hyper Voice, Psyshock, Focus Blast, Calm Mind |

### Caitlin [Challenge] (`tr_775`, `elite_four`, Split 8)

> **Field Effect — Astral Chamber:** Psychic-type moves deal 20% more damage for both sides.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 58 | **Indeedee** | Psychic Surge | Terrain Extender | Psychic, Dazzling Gleam, Mystical Fire, Hyper Voice |
| 58 | **Sigilyph** | Magic Guard | Life Orb | Psychic, Air Slash, Heat Wave, Calm Mind |
| 59 | **Reuniclus** | Magic Guard | Leftovers | Psychic Noise, Focus Blast, Calm Mind, Recover |
| 59 | **Gothitelle** | Competitive | Focus Sash | Psychic Noise, Shadow Ball, Thunderbolt, Nasty Plot |
| 59 | **Metagross** | Clear Body | Assault Vest | Meteor Mash, Earthquake, ThunderPunch, Ice Punch |
| 60 | **Gardevoir** | Trace | Gardevoirite | Hyper Voice, Psyshock, Mystical Fire, Calm Mind |

### Iris [Normal] (`tr_341`, `champion`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 60 | **Hydreigon** | Levitate | Expert Belt | Draco Meteor, Dark Pulse, Flamethrower, Flash Cannon |
| 60 | **Druddigon** | Rough Skin | — | Stealth Rock, Dragon Tail, Fire Punch, Gunk Shot |
| 60 | **Goodra** | Sap Sipper | Assault Vest | Dragon Pulse, Surf, Sludge Bomb, Ice Beam |
| 61 | **Salamence** | Intimidate | Salamencite | Double-Edge, Earthquake, Flamethrower, Roost |
| 61 | **Dragonite** | Multiscale | Heavy-Duty Boots | Extreme Speed, Outrage, Earthquake, Fire Punch |
| 63 | **Haxorus** | Mold Breaker | Focus Sash | Scale Shot, Iron Head, Earthquake, Dragon Dance |

### Iris [Challenge] (`tr_776`, `champion`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 60 | **Hydreigon** | Levitate | Choice Scarf | Draco Meteor, Dark Pulse, Fire Blast, U-turn |
| 60 | **Goodra** | Gooey | Assault Vest | Draco Meteor, Surf, Thunderbolt, Sludge Wave |
| 61 | **Kommo-o** | Bulletproof | Lum Berry | Drain Punch, Scale Shot, Iron Head, Stealth Rock |
| 61 | **Salamence** | Intimidate | Salamencite | Double-Edge, Earthquake, Dragon Dance, Roost |
| 61 | **Dragonite** | Multiscale | Heavy-Duty Boots | Extreme Speed, Dragon Claw, Earthquake, Roost |
| 62 | **Haxorus** | Mold Breaker | Focus Sash | Scale Shot, Iron Head, Earthquake, Dragon Dance |

### Twins Lia & Lily [Normal] (`tr_175`, `regular`, Split 1)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 14 | **Nidoran F** | Poison Point | — | Growl, Scratch, Tail Whip, Double Kick |
| 14 | **Nidoran M** | Poison Point | — | Leer, Peck, Sucker Punch, Double Kick |
| 15 | **Volbeat** | Prankster | — | Round, Quick Attack, Struggle Bug, Thunder Wave |
| 15 | **Illumise** | Prankster | — | Covet, Disarming Voice, Charm, Protect |

### Boss Trainer Harmon [Normal] (`tr_197`, `regular`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 78 | **Torterra** | Bulletproof | Leftovers | Wood Hammer, Earthquake, Stone Edge, Rock Polish |
| 78 | **Arcanine** | Intimidate | Choice Band | Flare Blitz, Extreme Speed, Wild Charge, Close Combat |
| 78 | **Thundurus** | Prankster | Life Orb | Thunderbolt, Focus Blast, Grass Knot, Nasty Plot |
| 79 | **Venusaur** | Thick Fat | Venusaurite | Giga Drain, Sludge Bomb, Synthesis, Leech Seed |

### Infielder Connor [Normal] (`tr_232`, `regular`, Split 3)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 24 | **Staravia** | Intimidate | — | Wing Attack, Quick Attack, U-turn, Endeavor |
| 24 | **Sandile** | Intimidate | — | Bite, Bulldoze, Rock Tomb, Taunt |
| 26 | **Voltorb** | Aftermath | — | Spark, Electro Ball, Light Screen, Swift |

### Hiker Teppei [Normal] (`tr_487`, `regular`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 65 | **Mawile** | Intimidate | Sitrus Berry | Play Rough, Iron Head, Sucker Punch, Swords Dance |
| 65 | **Bastiodon** | Bulletproof | Leftovers | Iron Head, Rock Slide, Stealth Rock, Iron Defense |
| 66 | **Aggron** | Filter | Assault Vest | Iron Head, Body Press, Earthquake, Stone Edge |

### Hiker Manuel [Normal] (`tr_488`, `regular`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 65 | **Swoobat** | Simple | Sitrus Berry | Air Slash, Psychic, Calm Mind, Roost |
| 65 | **Donphan** | Sturdy | Leftovers | Earthquake, Ice Shard, Knock Off, Rapid Spin |
| 66 | **Golem** | Sturdy | Soft Sand | Earthquake, Stone Edge, Sucker Punch, Explosion |

### Psychic Dua [Normal] (`tr_510`, `regular`, Split 2)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 22 | **Kirlia** | Trace | — | Confusion, Thunder Wave, Draining Kiss, Calm Mind |
| 22 | **Mime Jr.** | Filter | — | Encore, Light Screen, Reflect, Psybeam |
| 23 | **Gothita** | Competitive | — | Psybeam, Faint Attack, Psyshock, Fake Tears |

### Nurse Mariah [Normal] (`tr_670`, `regular`, Split 2)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 22 | **Steenee** | Queenly Majesty | — | Rapid Spin, Magical Leaf, Razor Leaf, Sweet Scent |
| 22 | **Audino** | Regenerator | — | Disarming Voice, Secret Power, Refresh, Light Screen |
| 23 | **Clefairy** | Magic Guard | — | Disarming Voice, Magical Leaf, Wish, Encore |
| 23 | **Chansey** | Natural Cure | — | Seismic Toss, Dazzling Gleam, Softboiled, Refresh |

### Lass Diana [Normal] (`tr_700`, `regular`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 55 | **Hippowdon** | Sand Stream | Leftovers | Earthquake, Rock Slide, Crunch, Slack Off |
| 55 | **Stoutland** | Sand Rush | Sitrus Berry | Return, Crunch, Fire Fang, Wild Charge |
| 56 | **Sandslash** | Sand Rush | Soft Sand | Earthquake, Stone Edge, X-Scissor, Swords Dance |

### Rood [Normal] (`tr_346`, `evil_boss`, Split 4)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 30 | **Swoobat** | Simple | Sitrus Berry | Air Slash, Psyshock, Calm Mind, Roost |
| 30 | **Bronzor** | Levitate | Eviolite | Gyro Ball, Psybeam, Reflect, Light Screen |
| 31 | **Slowking** | Regenerator | Leftovers | Scald, Psychic, Ice Beam, Slack Off |
| 32 | **Stoutland** | Intimidate | Silk Scarf | Return, Crunch, Play Rough, Work Up |

### Subway Boss Ingo [Normal] (`tr_732`, `rival`, Split 3)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 26 | **Carkol** | Steam Engine | Eviolite | Rock Slide, Flame Charge, Rapid Spin, Protect |
| 26 | **Accelgor** | Unburden | Focus Sash | Bug Buzz, Dark Pulse, Giga Drain, U-turn |
| 27 | **Boldore** | Sturdy | Sitrus Berry | Rock Slide, Stomping Tantrum, Heavy Slam, Protect |

### Subway Boss Emmet [Normal] (`tr_733`, `rival`, Split 3)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 26 | **Escavalier** | Overcoat | Leftovers | X-Scissor, Iron Head, Knock Off, Protect |
| 26 | **Bellibolt** | Electromorphosis | Sitrus Berry | Thunderbolt, Volt Switch, Mud Shot, Slack Off |
| 27 | **Gurdurr** | Guts | Eviolite | Drain Punch, Mach Punch, Rock Slide, Bulk Up |

### Shauntal [Normal] (`tr_143`, `elite_four`, Split 9)

> **Field Effect — Cliffhanger:** Pokémon at or below 1/3 HP deal 30% more damage.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 64 | **Froslass** | Cursed Body | Focus Sash | Nasty Plot, Ice Beam, Shadow Ball, Destiny Bond |
| 64 | **Cofagrigus** | Purifying Salt | — | Will-O-Wisp, Hex, Flash Cannon, Body Press |
| 64 | **Dragapult** | Clear Body | — | Dragon Darts, Shadow Ball, Flamethrower, U-turn |
| 65 | **Spectrier** | Grim Neigh | Life Orb | Shadow Ball, Dark Pulse, Will-O-Wisp, Calm Mind |
| 65 | **Gengar** | Levitate | Gengarite | Shadow Ball, Sludge Wave, Focus Blast, Nasty Plot |
| 65 | **Chandelure** | Infiltrator | Spell Tag | Fire Blast, Shadow Ball, Energy Ball, Calm Mind |

### Shauntal [Challenge] (`tr_777`, `elite_four`, Split 9)

> **Field Effect — Cliffhanger:** Pokémon at or below 1/3 HP deal 30% more damage.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 64 | **Froslass** | Cursed Body | Focus Sash | Nasty Plot, Blizzard, Shadow Ball, Taunt |
| 64 | **Annihilape** | Defiant | Leftovers | Rage Fist, Drain Punch, Ice Punch, Bulk Up |
| 64 | **Dragapult** | Clear Body | Heavy-Duty Boots | Dragon Darts, Hex, Will-O-Wisp, U-turn |
| 65 | **Spectrier** | Grim Neigh | Life Orb | Shadow Ball, Hex, Will-O-Wisp, Nasty Plot |
| 65 | **Gengar** | Levitate | Gengarite | Shadow Ball, Sludge Wave, Focus Blast, Dazzling Gleam |
| 65 | **Chandelure** | Infiltrator | Spell Tag | Overheat, Shadow Ball, Energy Ball, Flame Charge |

### Marshal [Normal] (`tr_144`, `elite_four`, Split 9)

> **Field Effect — Iron Dojo:** Contact moves deal 20% more damage for both sides.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 64 | **Throh** | Guts | Leftovers | Storm Throw, Knock Off, Earthquake, Bulk Up |
| 64 | **Machamp** | No Guard | — | Close Combat, Knock Off, Bullet Punch, Stone Edge |
| 64 | **Mienshao** | Regenerator | — | Close Combat, U-turn, Knock Off, Fake Out |
| 65 | **Urshifu** | Unseen Fist | Choice Band | Close Combat, Sucker Punch, Iron Head, U-turn |
| 65 | **Lucario** | Inner Focus | Lucarionite | Aura Sphere, Flash Cannon, Dark Pulse, Vacuum Wave |
| 65 | **Conkeldurr** | Guts | Flame Orb | Drain Punch, Mach Punch, Knock Off, Facade |

### Marshal [Challenge] (`tr_779`, `elite_four`, Split 9)

> **Field Effect — Iron Dojo:** Contact moves deal 20% more damage for both sides.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 64 | **Mienshao** | Regenerator | Focus Sash | Close Combat, U-turn, Knock Off, Fake Out |
| 64 | **Annihilape** | Defiant | Leftovers | Rage Fist, Drain Punch, Ice Punch, Bulk Up |
| 64 | **Iron Hands** | Quark Drive | Assault Vest | Drain Punch, Supercell Slam, Ice Punch, Fake Out |
| 65 | **Urshifu** | Unseen Fist | Choice Scarf | Close Combat, Sucker Punch, Poison Jab, U-turn |
| 65 | **Lucario** | Inner Focus | Lucarionite | Aura Sphere, Flash Cannon, Vacuum Wave, Nasty Plot |
| 65 | **Conkeldurr** | Guts | Flame Orb | Drain Punch, Mach Punch, Ice Punch, Facade |

### Grimsley [Normal] (`tr_145`, `elite_four`, Split 9)

> **Field Effect — All In:** Moves with under 100% accuracy deal 20% more damage.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 64 | **Liepard** | Prankster | Eject Button | Fake Out, Taunt, Encore, Parting Shot |
| 64 | **Tyranitar** | Sand Stream | — | Stealth Rock, Rock Blast, Knock Off, Earthquake |
| 64 | **Houndoom** | Flash Fire | — | Fire Blast, Dark Pulse, Sludge Bomb, Nasty Plot |
| 65 | **Kingambit** | Supreme Overlord | Leftovers | Kowtow Cleave, Iron Head, Sucker Punch, Swords Dance |
| 65 | **Roaring Moon** | Protosynthesis | Heavy-Duty Boots | Night Slash, Dragon Claw, Zen Headbutt, Dragon Dance |
| 65 | **Absol** | Sharpness | Absolite | Night Slash, Play Rough, Close Combat, Swords Dance |

### Grimsley [Challenge] (`tr_778`, `elite_four`, Split 9)

> **Field Effect — All In:** Moves with under 100% accuracy deal 20% more damage.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 64 | **Grimmsnarl** | Prankster | Light Clay | Reflect, Light Screen, Spirit Break, Parting Shot |
| 64 | **Tyranitar** | Sand Stream | Chople Berry | Rock Blast, Knock Off, Earthquake, Dragon Dance |
| 64 | **Weavile** | Technician | Heavy-Duty Boots | Triple Axel, Knock Off, Ice Shard, Swords Dance |
| 65 | **Kingambit** | Supreme Overlord | Leftovers | Kowtow Cleave, Iron Head, Sucker Punch, Swords Dance |
| 65 | **Roaring Moon** | Protosynthesis | Booster Energy | Night Slash, Dragon Claw, Zen Headbutt, Dragon Dance |
| 65 | **Absol** | Sharpness | Absolite | Night Slash, Play Rough, Close Combat, Knock Off |

### Caitlin [Normal] (`tr_146`, `elite_four`, Split 9)

> **Field Effect — Astral Chamber:** Psychic-type moves deal 20% more damage for both sides.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 64 | **Musharna** | Magic Bounce | Leftovers | Psychic Noise, Moonblast, Calm Mind, Moonlight |
| 64 | **Gothitelle** | Competitive | — | Psychic, Shadow Ball, Thunderbolt, Calm Mind |
| 64 | **Gallade** | Sharpness | — | Sacred Sword, Psycho Cut, Leaf Blade, Night Slash |
| 65 | **Reuniclus** | Magic Guard | Life Orb | Psychic Noise, Focus Blast, Shadow Ball, Recover |
| 65 | **Metagross** | Clear Body | Assault Vest | Psychic Fangs, Meteor Mash, Body Press, Bullet Punch |
| 65 | **Gardevoir** | Trace | Gardevoirite | Hyper Voice, Psyshock, Mystical Fire, Calm Mind |

### Caitlin [Challenge] (`tr_780`, `elite_four`, Split 9)

> **Field Effect — Astral Chamber:** Psychic-type moves deal 20% more damage for both sides.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 64 | **Tapu Lele** | Psychic Surge | Choice Scarf | Psychic, Moonblast, Focus Blast, Energy Ball |
| 64 | **Gallade** | Sharpness | Focus Sash | Sacred Sword, Psycho Cut, Night Slash, Swords Dance |
| 64 | **Reuniclus** | Magic Guard | Life Orb | Psychic Noise, Focus Blast, Calm Mind, Recover |
| 65 | **Gothitelle** | Competitive | Leftovers | Psychic Noise, Shadow Ball, Thunderbolt, Nasty Plot |
| 65 | **Metagross** | Clear Body | Assault Vest | Psychic Fangs, Meteor Mash, Body Press, Earthquake |
| 65 | **Gardevoir** | Trace | Gardevoirite | Hyper Voice, Psyshock, Focus Blast, Calm Mind |

### Iris [Normal] (`tr_536`, `champion`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 64 | **Baxcalibur** | Thermal Exchange | Heavy-Duty Boots | Icicle Crash, Scale Shot, Freeze-Dry, Crunch |
| 64 | **Dragapult** | Infiltrator | — | Phantom Force, Will-O-Wisp, U-turn, Sucker Punch |
| 65 | **Archaludon** | Stamina | Assault Vest | Flash Cannon, Dragon Pulse, Body Press, Thunderbolt |
| 65 | **Salamence** | Intimidate | Salamencite | Double-Edge, Earthquake, Dragon Dance, Roost |
| 65 | **Garchomp** | Rough Skin | Rocky Helmet | Earthquake, Scale Shot, Stone Edge, Spikes |
| 66 | **Haxorus** ✨ *(Shiny)* | Mold Breaker | Focus Sash | Scale Shot, Iron Head, Earthquake, Dragon Dance |

### Iris [Challenge] (`tr_781`, `champion`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 64 | **Baxcalibur** | Thermal Exchange | Heavy-Duty Boots | Icicle Crash, Scale Shot, Freeze-Dry, Crunch |
| 64 | **Kommo-o** | Bulletproof | Leftovers | Close Combat, Scale Shot, Clangorous Soul, Iron Head |
| 65 | **Archaludon** | Stamina | Assault Vest | Flash Cannon, Dragon Pulse, Body Press, Thunderbolt |
| 65 | **Salamence** | Intimidate | Salamencite | Double-Edge, Earthquake, Dragon Dance, Roost |
| 65 | **Dragapult** | Infiltrator | Life Orb | Phantom Force, Will-O-Wisp, U-turn, Sucker Punch |
| 66 | **Haxorus** ✨ *(Shiny)* | Mold Breaker | Focus Sash | Scale Shot, Iron Head, Earthquake, Dragon Dance |

### Ace Trainer Summer [Normal] (`tr_313`, `specialist_route`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 41 | **Pelipper** | Drizzle | Damp Rock | Weather Ball, Hurricane, U-turn, Roost |
| 41 | **Greninja** | Protean | — | Surf, Dark Pulse, Ice Beam, U-turn |
| 42 | **Starmie** | Natural Cure | — | Surf, Psychic, Thunder, Flip Turn |

### Black Belt Wesley [Normal] (`tr_730`, `specialist_route`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 41 | **Hitmonlee** | Reckless | — | High Jump Kick, Knock Off, Stone Edge, Mach Punch |
| 41 | **Hitmonchan** | Iron Fist | — | Drain Punch, Ice Punch, ThunderPunch, Mach Punch |
| 42 | **Conkeldurr** | Iron Fist | Sitrus Berry | Drain Punch, Mach Punch, Ice Punch, Rock Slide |

### Ace Trainer Angi [Normal] (`tr_133`, `specialist_route`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 42 | **Florges** | Grassy Surge | — | Moonblast, Giga Drain, Synthesis, Calm Mind |
| 42 | **Lopunny** | Technician | — | Close Combat, Return, Fake Out, Triple Axel |
| 43 | **Chandelure** | Infiltrator | Sitrus Berry | Flamethrower, Shadow Ball, Energy Ball, Will-O-Wisp |

### Black Belt Jeriel [Normal] (`tr_300`, `specialist_route`, Split 6)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 43 | **Breloom** | Technician | — | Mach Punch, Bullet Seed, Rock Tomb, Spore |
| 43 | **Medicham** | Pure Power | — | Close Combat, Zen Headbutt, Bullet Punch, Fake Out |
| 44 | **Heracross** | Moxie | Sitrus Berry | Megahorn, Close Combat, Rock Slide, Night Slash |

### Team Plasma Grunt (Frigate) [Normal] (`tr_586`, `elite_route`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 47 | **Bombirdier** | Rocky Payload | — | Rock Slide, Knock Off, Brave Bird, U-turn |
| 47 | **Toxtricity** | Punk Rock | — | Overdrive, Sludge Bomb, Boomburst, Volt Switch |
| 48 | **Weezing** | Levitate | Black Sludge | Sludge Bomb, Will-O-Wisp, Flamethrower, Pain Split |

### Black Belt Kenneth [Normal] (`tr_326`, `specialist_route`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 46 | **Kingler** | Sheer Force | — | Liquidation, Iron Head, Rock Slide, Bullet Punch |
| 46 | **Crabominable** | Iron Fist | — | Ice Hammer, Drain Punch, ThunderPunch, Mach Punch |
| 47 | **Crustle** | Sturdy | Sitrus Berry | Shell Smash, X-Scissor, Rock Slide, Earthquake |

### Pokemon Ranger Johan [Normal] (`tr_473`, `specialist_route`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 46 | **Tinkaton** | Steelworker | — | Gigaton Hammer, Play Rough, Thunder Wave, Fake Out |
| 46 | **Steelix** | Sturdy | — | Iron Head, Earthquake, Rock Slide, Stealth Rock |
| 47 | **Aggron** | Rock Head | Sitrus Berry | Head Smash, Iron Head, Earthquake, Body Press |

### Pokemon Ranger Mikiko [Normal] (`tr_474`, `specialist_route`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 46 | **Krookodile** | Intimidate | — | Earthquake, Knock Off, Rock Slide, Taunt |
| 46 | **Gliscor** | Tough Claws | — | Earthquake, Acrobatics, U-turn, Roost |
| 47 | **Flygon** | Tinted Lens | Sitrus Berry | Earthquake, Dragon Claw, U-turn, Rock Slide |

### Ace Trainer Jeanne [Normal] (`tr_353`, `specialist_route`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 48 | **Pelipper** | Drizzle | Damp Rock | Weather Ball, Hurricane, U-turn, Roost |
| 48 | **Drednaw** | Swift Swim | — | Liquidation, Close Combat, Crunch, Swords Dance |
| 49 | **Wailord** | Multiscale | — | Water Spout, Ice Beam, Heavy Slam, Protect |

### Ace Trainer Doyle [Normal] (`tr_350`, `specialist_route`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 48 | **Golisopod** | Tough Claws | — | First Impression, Leech Life, Liquidation, Close Combat |
| 48 | **Kingdra** | Sniper | Scope Lens | Surf, Dragon Pulse, Ice Beam, Focus Energy |
| 49 | **Floatzel** | Technician | Sitrus Berry | Wave Crash, Aqua Jet, Ice Spinner, Flip Turn |

### Ace Trainer Enzio [Normal] (`tr_352`, `elite_route`, Split 7)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 48 | **Sharpedo** | Speed Boost | — | Liquidation, Crunch, Ice Fang, Protect |
| 48 | **Crawdaunt** | Adaptability | — | Crabhammer, Knock Off, Aqua Jet, Swords Dance |
| 49 | **Basculegion** | Adaptability | Sitrus Berry | Wave Crash, Shadow Ball, Aqua Jet, Flip Turn |

### Ace Trainer Lucca [Normal] (`tr_43`, `elite_route`, Split 8)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 53 | **Corviknight** | Mirror Armor | — | Brave Bird, Body Press, U-turn, Roost |
| 53 | **Kommo-o** | Bulletproof | — | Scale Shot, Body Press, Iron Head, Dragon Dance |
| 53 | **Excadrill** | Mold Breaker | — | High Horsepower, Iron Head, Rock Slide, Rapid Spin |
| 54 | **Arcanine** | Intimidate | Sitrus Berry | Flare Blitz, Extreme Speed, Wild Charge, Close Combat |

### Iono [Normal] (`tr_870`, `cameo_boss`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 64 | **Electrode (F1)** | Aftermath | Focus Sash | Taunt, Thunderbolt, Energy Ball, Volt Switch |
| 64 | **Kilowattrel** | Competitive | Choice Specs | Hurricane, Thunderbolt, Volt Switch, U-turn |
| 64 | **Luxray** | Guts | Flame Orb | Supercell Slam, Facade, Crunch, Ice Fang |
| 65 | **Mismagius** | Levitate | Life Orb | Nasty Plot, Shadow Ball, Thunderbolt, Dazzling Gleam |
| 65 | **Magnezone** | Analytic | Assault Vest | Thunderbolt, Flash Cannon, Body Press, Volt Switch |
| 66 | **Bellibolt** | Electromorphosis | Leftovers | ParabolicCharge, Muddy Water, Slack Off, Acid Spray |


## 5. Johto Gyms, Elite Four, Champion & Legends (24 Trainers + 17 Inline Challenge Rosters)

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

> **Field Effect — High Altitude:** Airborne Pokémon gain 20% Speed.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 70 | **Corviknight** | Mirror Armor | Rocky Helmet | Tailwind, Brave Bird, U-turn, Roost |
| 70 | **Gliscor** | Poison Heal | Toxic Orb | Earthquake, Facade, U-turn, Protect |
| 70 | **Togekiss** | Super Luck | Leftovers | Air Slash, Dazzling Gleam, Flamethrower, Tailwind |
| 71 | **Honchkrow** | Moxie | Life Orb | Brave Bird, Sucker Punch, Superpower, Haze |
| 71 | **Staraptor** | Intimidate | Choice Scarf | Brave Bird, Close Combat, U-turn, Double-Edge |
| 73 | **Pidgeot** | Gale Wings | Pidgeotite | Hurricane, Heat Wave, Focus Blast, Roost |

### Falkner [Challenge] (`tr_936`, `gym_leader`, Split 9)

> **Field Effect — High Altitude:** Airborne Pokémon gain 20% Speed.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 69 | **Corviknight** | Mirror Armor | Rocky Helmet | Tailwind, Brave Bird, Taunt, Roost |
| 69 | **Gliscor** | Poison Heal | Toxic Orb | Earthquake, Facade, U-turn, Protect |
| 69 | **Togekiss** | Super Luck | Heavy-Duty Boots | Air Slash, Dazzling Gleam, Flamethrower, Nasty Plot |
| 70 | **Honchkrow** | Moxie | Life Orb | Brave Bird, Sucker Punch, Superpower, Heat Wave |
| 70 | **Staraptor** | Intimidate | Choice Scarf | Brave Bird, Close Combat, U-turn, Double-Edge |
| 72 | **Pidgeot** | Gale Wings | Pidgeotite | Hurricane, Heat Wave, Focus Blast, Roost |

### Bugsy [Normal] (`tr_1108`, `gym_leader`, Split 9)

> **Field Effect — Swarm Relay:** A replacement after a knockout grants its side two turns of double Speed.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 72 | **Araquanid** | Water Bubble | Heavy-Duty Boots | Sticky Web, Liquidation, Leech Life, Mirror Coat |
| 72 | **Yanmega** | Speed Boost | Life Orb | Bug Buzz, Dragon Pulse, Giga Drain, Protect |
| 72 | **Kleavor** | Sharpness | Focus Sash | Stone Axe, U-turn, Close Combat, Aerial Ace |
| 73 | **Golisopod** | Tough Claws | Assault Vest | First Impression, U-turn, Liquidation, Close Combat |
| 73 | **Heracross** | Moxie | Heracronite | Megahorn, Close Combat, Rock Blast, Bullet Seed |
| 75 | **Scizor** | Technician | Choice Band | Bullet Punch, U-turn, Dual Wingbeat, Close Combat |

### Bugsy [Challenge] (`tr_937`, `gym_leader`, Split 9)

> **Field Effect — Swarm Relay:** A replacement after a knockout grants its side two turns of double Speed.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 71 | **Araquanid** | Water Bubble | Custap Berry | Sticky Web, Liquidation, Leech Life, Mirror Coat |
| 71 | **Yanmega** | Speed Boost | Life Orb | Bug Buzz, Dragon Pulse, Giga Drain, Protect |
| 71 | **Kleavor** | Sharpness | Focus Sash | Stone Axe, U-turn, Close Combat, Aerial Ace |
| 72 | **Golisopod** | Tough Claws | Assault Vest | First Impression, U-turn, Liquidation, Close Combat |
| 72 | **Heracross** | Moxie | Heracronite | Megahorn, Close Combat, Rock Blast, Bullet Seed |
| 74 | **Scizor** | Technician | Choice Band | Bullet Punch, U-turn, Dual Wingbeat, Close Combat |

### Whitney [Normal] (`tr_1141`, `gym_leader`, Split 9)

> **Field Effect — Rolling Momentum:** Repeat successful hits for 10% more damage per turn, up to 40%.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 76 | **Farigiraf** | Armor Tail | Sitrus Berry | Hyper Voice, Psychic, Nasty Plot, Energy Ball |
| 76 | **Clefable** | Magic Guard | Life Orb | Moonblast, Flamethrower, Calm Mind, Moonlight |
| 77 | **Lickilicky** | Unaware | Chople Berry | Play Rough, Body Slam, Knock Off, Slack Off |
| 77 | **Bewear** | Fluffy | Rocky Helmet | Drain Punch, Double-Edge, Ice Punch, Bulk Up |
| 77 | **Lopunny** | Technician | Lopunnite | Close Combat, Fake Out, Triple Axel, Swords Dance |
| 79 | **Miltank** | Scrappy | Leftovers | Body Slam, Earthquake, Milk Drink, Curse |

### Whitney [Challenge] (`tr_939`, `gym_leader`, Split 9)

> **Field Effect — Rolling Momentum:** Repeat successful hits for 10% more damage per turn, up to 40%.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 75 | **Farigiraf** | Armor Tail | Expert Belt | Hyper Voice, Psychic, Nasty Plot, Energy Ball |
| 75 | **Clefable** | Magic Guard | Life Orb | Moonblast, Flamethrower, Calm Mind, Psychic |
| 76 | **Lickilicky** | Unaware | Sitrus Berry | Play Rough, Body Slam, Knock Off, Slack Off |
| 76 | **Bewear** | Fluffy | Assault Vest | Drain Punch, Double-Edge, Ice Punch, Payback |
| 76 | **Lopunny** | Technician | Lopunnite | Close Combat, Fake Out, Triple Axel, Swords Dance |
| 78 | **Miltank** | Scrappy | Leftovers | Body Slam, Earthquake, Milk Drink, Stealth Rock |

### Silver [Normal] (`tr_1083`, `rival`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 65 | **Weavile** | Technician | Focus Sash | Triple Axel, Knock Off, Ice Shard, Low Kick |
| 65 | **Talonflame** | Gale Wings | Heavy-Duty Boots | Flare Blitz, Brave Bird, U-turn, Will-O-Wisp |
| 66 | **Magnezone** | Sturdy | Air Balloon | Thunderbolt, Flash Cannon, Volt Switch, Body Press |
| 66 | **Mimikyu** | Disguise | Spell Tag | Play Rough, Poltergeist, Shadow Sneak, Swords Dance |
| 66 | **Alakazam** | Magic Guard | Alakazite | Nasty Plot, Psychic Noise, Focus Blast, Shadow Ball |
| 67 | **Feraligatr** | Sheer Force | Life Orb | Dragon Dance, Liquidation, Ice Punch, Crunch |

### Morty [Normal] (`tr_1070`, `gym_leader`, Split 9)

> **Field Effect — Haunted Floor:** Major status wears off after two active turns.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 68 | **Drifblim** | Unburden | Sitrus Berry | Will-O-Wisp, Hex, Tailwind, Shadow Ball |
| 68 | **Spiritomb** | Infiltrator | Leftovers | Will-O-Wisp, Hex, Foul Play, Taunt |
| 68 | **Dusknoir** | Iron Fist | Assault Vest | Shadow Sneak, Poltergeist, Drain Punch, Earthquake |
| 69 | **Golurk** | No Guard | Spell Tag | Earthquake, Poltergeist, Superpower, Stone Edge |
| 69 | **Mismagius** | Levitate | Focus Sash | Shadow Ball, Moonblast, Mystical Fire, Nasty Plot |
| 71 | **Gengar** | Levitate | Gengarite | Nasty Plot, Shadow Ball, Sludge Wave, Focus Blast |

### Morty [Challenge] (`tr_935`, `gym_leader`, Split 9)

> **Field Effect — Haunted Floor:** Major status wears off after two active turns.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 67 | **Drifblim** | Unburden | Sitrus Berry | Will-O-Wisp, Hex, Tailwind, Shadow Ball |
| 67 | **Spiritomb** | Infiltrator | Leftovers | Will-O-Wisp, Hex, Sucker Punch, Taunt |
| 67 | **Dusknoir** | Iron Fist | Assault Vest | Shadow Sneak, Poltergeist, Drain Punch, Earthquake |
| 68 | **Golurk** | No Guard | Choice Band | Earthquake, Poltergeist, Superpower, Stone Edge |
| 68 | **Mismagius** | Levitate | Focus Sash | Shadow Ball, Moonblast, Energy Ball, Nasty Plot |
| 70 | **Gengar** | Levitate | Gengarite | Nasty Plot, Shadow Ball, Sludge Wave, Focus Blast |

### Cynthia [Normal] (`tr_456`, `postgame_boss`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 64 | **Spiritomb** ✨ *(Shiny)* | Intimidate | Rocky Helmet | Will-O-Wisp, Sucker Punch, Dark Pulse, Pain Split |
| 64 | **Milotic** | Marvel Scale | Flame Orb | Scald, Moonblast, Ice Beam, Recover |
| 65 | **Glaceon** | Ice Scales | Heavy-Duty Boots | Blizzard, Freeze-Dry, Shadow Ball, Ice Shard |
| 65 | **Togekiss** | Super Luck | Leftovers | Air Slash, Dazzling Gleam, Aura Sphere, Roost |
| 65 | **Lucario** | Inner Focus | Life Orb | Close Combat, Meteor Mash, Extreme Speed, Swords Dance |
| 66 | **Garchomp** | Rough Skin | Garchompite | Scale Shot, Earthquake, Iron Head, Swords Dance |

### Chuck [Normal] (`tr_1059`, `gym_leader`, Split 9)

> **Field Effect — Second Wind:** The first contact hit each turn restores 1/16 max HP to the attacker.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 64 | **Lucario** | Inner Focus | Wise Glasses | Aura Sphere, Flash Cannon, Dark Pulse, Vacuum Wave |
| 64 | **Annihilape** | Defiant | Leftovers | Rage Fist, Drain Punch, Taunt, Bulk Up |
| 65 | **Quaquaval** | Moxie | Focus Sash | Aqua Step, Close Combat, Triple Axel, Flip Turn |
| 65 | **Machamp** | No Guard | Black Belt | Close Combat, Knock Off, Bullet Punch, Stone Edge |
| 65 | **Medicham** | Pure Power | Medichamite | Close Combat, Zen Headbutt, Bullet Punch, Fake Out |
| 67 | **Poliwrath** | Water Absorb | Sitrus Berry | Drain Punch, Liquidation, Ice Punch, Belly Drum |

### Chuck [Challenge] (`tr_933`, `gym_leader`, Split 9)

> **Field Effect — Second Wind:** The first contact hit each turn restores 1/16 max HP to the attacker.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 63 | **Lucario** | Inner Focus | Life Orb | Aura Sphere, Flash Cannon, Vacuum Wave, Nasty Plot |
| 63 | **Annihilape** | Defiant | Leftovers | Rage Fist, Drain Punch, Taunt, Bulk Up |
| 64 | **Quaquaval** | Moxie | Focus Sash | Aqua Step, Close Combat, Triple Axel, Flip Turn |
| 64 | **Machamp** | No Guard | Choice Band | Close Combat, Knock Off, Bullet Punch, Stone Edge |
| 64 | **Medicham** | Pure Power | Medichamite | Close Combat, Zen Headbutt, Bullet Punch, Fake Out |
| 66 | **Poliwrath** | Water Absorb | Sitrus Berry | Drain Punch, Liquidation, Ice Punch, Belly Drum |

### Jasmine [Normal] (`tr_1061`, `gym_leader`, Split 9)

> **Field Effect — Lighthouse Forge:** Once per Pokémon, surviving a super-effective hit raises Defense.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 66 | **Skarmory** | Sturdy | Rocky Helmet | Stealth Rock, Whirlwind, Brave Bird, Roost |
| 66 | **Magnezone** | Sturdy | Air Balloon | Volt Switch, Flash Cannon, Thunderbolt, Body Press |
| 67 | **Tinkaton** | Steelworker | Sitrus Berry | Gigaton Hammer, Play Rough, Knock Off, Swords Dance |
| 67 | **Kingambit** | Supreme Overlord | BlackGlasses | Kowtow Cleave, Iron Head, Sucker Punch, Swords Dance |
| 67 | **Gholdengo** | Good as Gold | Wise Glasses | Nasty Plot, Make It Rain, Shadow Ball, Recover |
| 69 | **Steelix** | Sturdy | Steelixite | Iron Head, Earthquake, Rock Slide, Curse |

### Jasmine [Challenge] (`tr_934`, `gym_leader`, Split 9)

> **Field Effect — Lighthouse Forge:** Once per Pokémon, surviving a super-effective hit raises Defense.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 65 | **Skarmory** | Sturdy | Rocky Helmet | Stealth Rock, Whirlwind, Brave Bird, Roost |
| 65 | **Magnezone** | Sturdy | Choice Specs | Volt Switch, Flash Cannon, Thunderbolt, Tri Attack |
| 66 | **Tinkaton** | Steelworker | Sitrus Berry | Gigaton Hammer, Play Rough, Knock Off, Swords Dance |
| 66 | **Kingambit** | Supreme Overlord | Life Orb | Kowtow Cleave, Iron Head, Sucker Punch, Swords Dance |
| 66 | **Gholdengo** | Good as Gold | Air Balloon | Nasty Plot, Make It Rain, Shadow Ball, Recover |
| 68 | **Steelix** | Sturdy | Steelixite | Iron Head, Earthquake, Rock Slide, Curse |

### Pryce [Normal] (`tr_1153`, `gym_leader`, Split 9)

> **Field Effect — Glacier Rink:** Battle opens in Snow until either side changes weather.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 74 | **Abomasnow** | Snow Warning | Abomasite | Aurora Veil, Blizzard, Giga Drain, Ice Shard |
| 74 | **Arctozolt** | Slush Rush | Heavy-Duty Boots | Bolt Beak, Blizzard, Freeze-Dry, Low Kick |
| 75 | **Avalugg** | Sturdy | Rocky Helmet | Mountain Gale, Body Press, Recover, Hail |
| 75 | **Weavile** | Technician | Focus Sash | Triple Axel, Knock Off, Ice Shard, Swords Dance |
| 75 | **Glalie** | Slush Rush | NeverMeltIce | Double-Edge, Earthquake, Ice Shard, Explosion |
| 77 | **Mamoswine** | Thick Fat | Life Orb | High Horsepower, Icicle Crash, Ice Shard, Knock Off |

### Pryce [Challenge] (`tr_938`, `gym_leader`, Split 9)

> **Field Effect — Glacier Rink:** Battle opens in Snow until either side changes weather.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 73 | **Abomasnow** | Snow Warning | Abomasite | Aurora Veil, Blizzard, Giga Drain, Ice Shard |
| 73 | **Arctozolt** | Slush Rush | Expert Belt | Bolt Beak, Blizzard, Freeze-Dry, Low Kick |
| 74 | **Avalugg** | Sturdy | Rocky Helmet | Mountain Gale, Body Press, Recover, Hail |
| 74 | **Weavile** | Technician | Focus Sash | Triple Axel, Knock Off, Ice Shard, Swords Dance |
| 74 | **Glalie** | Slush Rush | NeverMeltIce | Icicle Crash, Earthquake, Freeze-Dry, Ice Shard |
| 76 | **Mamoswine** | Thick Fat | Life Orb | High Horsepower, Icicle Crash, Ice Shard, Knock Off |

### Clair [Normal] (`tr_1213`, `gym_leader`, Split 9)

> **Field Effect — Dragon's Den:** Below half HP, opposing stat drops fail.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 78 | **Gyarados** | Intimidate | Leftovers | Waterfall, Crunch, Earthquake, Dragon Dance |
| 78 | **Druddigon** | Rough Skin | Rocky Helmet | Stealth Rock, Glare, Dragon Tail, Iron Head |
| 79 | **Garchomp** | Rough Skin | Yache Berry | Scale Shot, Earthquake, Iron Head, Swords Dance |
| 79 | **Kommo-o** | Bulletproof | Lum Berry | Close Combat, Scale Shot, Iron Head, Dragon Dance |
| 79 | **Dragalge** | Adaptability | Dragalgite | Sludge Bomb, Draco Meteor, Flip Turn, Focus Blast |
| 81 | **Kingdra** | Swift Swim | Life Orb | Hydro Pump, Draco Meteor, Ice Beam, Rain Dance |

### Clair [Challenge] (`tr_940`, `gym_leader`, Split 9)

> **Field Effect — Dragon's Den:** Below half HP, opposing stat drops fail.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 77 | **Gyarados** | Intimidate | Wacan Berry | Waterfall, Crunch, Earthquake, Dragon Dance |
| 77 | **Druddigon** | Rough Skin | Rocky Helmet | Stealth Rock, Glare, Dragon Tail, Iron Head |
| 78 | **Garchomp** | Rough Skin | Yache Berry | Scale Shot, Earthquake, Iron Head, Swords Dance |
| 78 | **Kommo-o** | Bulletproof | Lum Berry | Close Combat, Scale Shot, Iron Head, Dragon Dance |
| 78 | **Dragalge** | Adaptability | Dragalgite | Sludge Bomb, Draco Meteor, Flip Turn, Focus Blast |
| 80 | **Kingdra** | Swift Swim | Life Orb | Hydro Pump, Draco Meteor, Ice Beam, Rain Dance |

### Silver [Normal] (`tr_1244`, `rival`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 79 | **Weavile** | Technician | Focus Sash | Triple Axel, Knock Off, Ice Shard, Low Kick |
| 79 | **Magnezone** | Magnet Pull | Air Balloon | Thunderbolt, Flash Cannon, Volt Switch, Body Press |
| 80 | **Feraligatr** | Sheer Force | Life Orb | Dragon Dance, Liquidation, Ice Punch, Crunch |

### Silver [Normal] (`tr_1260`, `rival`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 85 | **Weavile** | Technician | Heavy-Duty Boots | Triple Axel, Knock Off, Ice Shard, Swords Dance |
| 85 | **Crobat** | Infiltrator | Black Sludge | Brave Bird, Gunk Shot, U-turn, Haze |
| 86 | **Magnezone** | Magnet Pull | Choice Specs | Thunderbolt, Flash Cannon, Volt Switch, Tri Attack |
| 86 | **Gengar** | Levitate | Spell Tag | Shadow Ball, Sludge Bomb, Focus Blast, Nasty Plot |
| 86 | **Tyranitar** | Sand Stream | Assault Vest | Crunch, Stone Edge, Earthquake, Superpower |
| 88 | **Feraligatr** | Sheer Force | Life Orb | Dragon Dance, Liquidation, Ice Punch, Crunch |

### Silver [Challenge] (`tr_942`, `rival`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 84 | **Weavile** | Technician | Heavy-Duty Boots | Triple Axel, Knock Off, Ice Shard, Swords Dance |
| 84 | **Crobat** | Infiltrator | Choice Band | Brave Bird, Gunk Shot, U-turn, Crunch |
| 85 | **Magnezone** | Magnet Pull | Choice Specs | Thunderbolt, Flash Cannon, Volt Switch, Tri Attack |
| 85 | **Gengar** | Levitate | Focus Sash | Shadow Ball, Sludge Bomb, Focus Blast, Nasty Plot |
| 85 | **Tyranitar** | Sand Stream | Assault Vest | Crunch, Stone Edge, Earthquake, Superpower |
| 87 | **Feraligatr** | Sheer Force | Life Orb | Dragon Dance, Liquidation, Ice Punch, Crunch |

### Cynthia [Normal] (`tr_1261`, `postgame_boss`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 88 | **Spiritomb** ✨ *(Shiny)* | Intimidate | Rocky Helmet | Will-O-Wisp, Sucker Punch, Foul Play, Pain Split |
| 88 | **Roserade** | Technician | Focus Sash | Leaf Storm, Sludge Bomb, Hidden Power, Sleep Powder |
| 89 | **Kommo-o** | Bulletproof | Leftovers | Close Combat, Scale Shot, Clangorous Soul, Iron Head |
| 89 | **Porygon-Z** | Adaptability | Choice Scarf | Tri Attack, Thunderbolt, Ice Beam, Volt Switch |
| 89 | **Milotic** | Marvel Scale | Flame Orb | Scald, Moonblast, Ice Beam, Recover |
| 90 | **Garchomp** | Rough Skin | Garchompite | Scale Shot, Earthquake, Iron Head, Swords Dance |

### Will [Normal] (`tr_1237`, `elite_four`, Split 9)

> **Field Effect — Hall of Mirrors:** Attacks deal 20% more damage to targets with any raised stat.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 87 | **Bronzong** | Levitate | Leftovers | Stealth Rock, Gyro Ball, Earthquake, Reflect |
| 87 | **Xatu** | Magic Bounce | Heavy-Duty Boots | Psychic, Air Slash, Heat Wave, U-turn |
| 87 | **Farigiraf** | Armor Tail | Sitrus Berry | Hyper Voice, Psychic Noise, Energy Ball, Nasty Plot |
| 87 | **Espathra** | Speed Boost | Focus Sash | Psychic, Dazzling Gleam, Calm Mind, Protect |
| 88 | **Latios** | Levitate | Life Orb | Draco Meteor, Psyshock, Surf, Recover |
| 89 | **Slowbro** | Regenerator | Slowbronite | Scald, Psychic Noise, Ice Beam, Slack Off |

### Will [Challenge] (`tr_943`, `elite_four`, Split 9)

> **Field Effect — Hall of Mirrors:** Attacks deal 20% more damage to targets with any raised stat.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 86 | **Bronzong** | Levitate | Light Clay | Stealth Rock, Reflect, Light Screen, Gyro Ball |
| 86 | **Xatu** | Magic Bounce | Heavy-Duty Boots | Psychic, Air Slash, Heat Wave, U-turn |
| 86 | **Farigiraf** | Armor Tail | Leftovers | Hyper Voice, Psychic Noise, Energy Ball, Nasty Plot |
| 86 | **Espathra** | Speed Boost | Focus Sash | Psychic, Dazzling Gleam, Calm Mind, Protect |
| 87 | **Latios** | Levitate | Life Orb | Draco Meteor, Psyshock, Surf, Recover |
| 88 | **Slowbro** | Regenerator | Slowbronite | Scald, Psychic Noise, Ice Beam, Slack Off |

### Koga [Normal] (`tr_1238`, `elite_four`, Split 9)

> **Field Effect — Poison Mist:** Attacks deal 30% more damage to poisoned targets.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 87 | **Glimmora** | Toxic Debris | Focus Sash | Stealth Rock, Power Gem, Sludge Wave, Earth Power |
| 87 | **Scolipede** | Speed Boost | Life Orb | Megahorn, Poison Jab, Earthquake, Protect |
| 87 | **Weezing** | Levitate | Black Sludge | Sludge Bomb, Flamethrower, Will-O-Wisp, Pain Split |
| 88 | **Pecharunt** | Poison Puppeteer | Leftovers | Malignant Chain, Shadow Ball, Parting Shot, Recover |
| 88 | **Beedrill** | Sniper | Beedrillite | U-turn, Poison Jab, Drill Run, Protect |
| 89 | **Crobat** | Infiltrator | Choice Band | Brave Bird, Cross Poison, U-turn, Crunch |

### Koga [Challenge] (`tr_944`, `elite_four`, Split 9)

> **Field Effect — Poison Mist:** Attacks deal 30% more damage to poisoned targets.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 86 | **Glimmora** | Toxic Debris | Focus Sash | Toxic Spikes, Sludge Wave, Power Gem, Earth Power |
| 86 | **Scolipede** | Speed Boost | Life Orb | Megahorn, Poison Jab, Earthquake, Swords Dance |
| 86 | **Weezing** | Levitate | Black Sludge | Sludge Bomb, Flamethrower, Toxic Spikes, Pain Split |
| 87 | **Pecharunt** | Poison Puppeteer | Leftovers | Malignant Chain, Shadow Ball, Parting Shot, Recover |
| 87 | **Beedrill** | Sniper | Beedrillite | U-turn, Poison Jab, Drill Run, Protect |
| 88 | **Crobat** | Infiltrator | Choice Band | Brave Bird, Cross Poison, U-turn, Crunch |

### Bruno [Normal] (`tr_1239`, `elite_four`, Split 9)

> **Field Effect — Iron Ring:** Punching moves deal 20% more damage for both sides.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 88 | **Hitmontop** | Intimidate | Sitrus Berry | Fake Out, Close Combat, Sucker Punch, Rapid Spin |
| 88 | **Lucario** | Inner Focus | Lucarionite | Aura Sphere, Flash Cannon, Vacuum Wave, Nasty Plot |
| 88 | **Annihilape** | Defiant | Leftovers | Rage Fist, Drain Punch, Ice Punch, Bulk Up |
| 88 | **Iron Hands** | Quark Drive | Assault Vest | Drain Punch, Supercell Slam, Ice Punch, Fake Out |
| 89 | **Buzzwole** | Beast Boost | Rocky Helmet | Close Combat, Leech Life, Ice Punch, Roost |
| 90 | **Machamp** | No Guard | Choice Band | Close Combat, Knock Off, Bullet Punch, Stone Edge |

### Bruno [Challenge] (`tr_945`, `elite_four`, Split 9)

> **Field Effect — Iron Ring:** Punching moves deal 20% more damage for both sides.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 87 | **Hitmontop** | Intimidate | Eject Button | Fake Out, Close Combat, Sucker Punch, Rapid Spin |
| 87 | **Lucario** | Inner Focus | Lucarionite | Aura Sphere, Flash Cannon, Vacuum Wave, Nasty Plot |
| 87 | **Annihilape** | Defiant | Leftovers | Rage Fist, Drain Punch, Ice Punch, Bulk Up |
| 87 | **Iron Hands** | Quark Drive | Assault Vest | Drain Punch, Supercell Slam, Ice Punch, Fake Out |
| 88 | **Buzzwole** | Beast Boost | Life Orb | Close Combat, Leech Life, Ice Punch, Earthquake |
| 89 | **Machamp** | No Guard | Choice Band | Close Combat, Knock Off, Bullet Punch, Stone Edge |

### Karen [Normal] (`tr_1242`, `elite_four`, Split 9)

> **Field Effect — Favorites:** Pokémon at full HP take 20% less damage from attacks.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 88 | **Grimmsnarl** | Prankster | Light Clay | Reflect, Light Screen, Spirit Break, Parting Shot |
| 88 | **Weavile** | Technician | Focus Sash | Triple Axel, Knock Off, Ice Shard, Swords Dance |
| 88 | **Honchkrow** | Moxie | Life Orb | Brave Bird, Sucker Punch, Superpower, Heat Wave |
| 89 | **Darkrai** | Bad Dreams | Expert Belt | Dark Void, Dark Pulse, Ice Beam, Nasty Plot |
| 89 | **Houndoom** | Flash Fire | Houndoominite | Sunny Day, Fire Blast, Dark Pulse, Nasty Plot |
| 90 | **Umbreon** | Synchronize | Leftovers | Foul Play, Toxic, Moonlight, Protect |

### Karen [Challenge] (`tr_946`, `elite_four`, Split 9)

> **Field Effect — Favorites:** Pokémon at full HP take 20% less damage from attacks.

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 87 | **Grimmsnarl** | Prankster | Light Clay | Reflect, Light Screen, Taunt, Spirit Break |
| 87 | **Weavile** | Technician | Heavy-Duty Boots | Triple Axel, Knock Off, Ice Shard, Swords Dance |
| 87 | **Honchkrow** | Moxie | Life Orb | Brave Bird, Sucker Punch, Superpower, Heat Wave |
| 88 | **Darkrai** | Bad Dreams | Focus Sash | Dark Void, Dark Pulse, Sludge Bomb, Nasty Plot |
| 88 | **Houndoom** | Flash Fire | Houndoominite | Sunny Day, Fire Blast, Dark Pulse, SolarBeam |
| 89 | **Umbreon** | Synchronize | Leftovers | Foul Play, Toxic, Moonlight, Snarl |

### Lance [Normal] (`tr_1243`, `champion`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 89 | **Gyarados** | Intimidate | Gyaradosite | Waterfall, Crunch, Earthquake, Dragon Dance |
| 89 | **Garchomp** | Rough Skin | Focus Sash | Scale Shot, Earthquake, Spikes, Swords Dance |
| 89 | **Baxcalibur** | Thermal Exchange | Expert Belt | Glaive Rush, Icicle Crash, Earthquake, Ice Shard |
| 89 | **Roaring Moon** | Protosynthesis | Choice Band | Knock Off, Outrage, Earthquake, U-turn |
| 90 | **Salamence** | Intimidate | Leftovers | Hurricane, Draco Meteor, Fire Blast, Roost |
| 91 | **Dragonite** | Multiscale | Heavy-Duty Boots | Scale Shot, Ice Spinner, Extreme Speed, Dragon Dance |

### Lance [Challenge] (`tr_947`, `champion`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 88 | **Gyarados** | Intimidate | Gyaradosite | Waterfall, Crunch, Earthquake, Dragon Dance |
| 88 | **Garchomp** | Rough Skin | Focus Sash | Scale Shot, Earthquake, Spikes, Swords Dance |
| 88 | **Baxcalibur** | Thermal Exchange | Expert Belt | Glaive Rush, Icicle Crash, Earthquake, Dragon Dance |
| 88 | **Roaring Moon** | Protosynthesis | Choice Band | Knock Off, Outrage, Earthquake, U-turn |
| 89 | **Salamence** | Intimidate | Life Orb | Hurricane, Draco Meteor, Fire Blast, Hydro Pump |
| 90 | **Dragonite** | Multiscale | Heavy-Duty Boots | Scale Shot, Fire Punch, Extreme Speed, Dragon Dance |

### Red [Normal] (`tr_834`, `postgame_boss`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 93 | **Snorlax** | Thick Fat | Leftovers | Body Slam, Earthquake, Crunch, Curse |
| 94 | **Venusaur** | Chlorophyll | Life Orb | Giga Drain, Sludge Bomb, Sunny Day, Weather Ball |
| 94 | **Blastoise** | Filter | White Herb | Shell Smash, Surf, Ice Beam, Aura Sphere |
| 94 | **Mewtwo** | Pressure | Expert Belt | Psystrike, Aura Sphere, Ice Beam, Recover |
| 94 | **Pikachu (F13)** | Underdog | Light Ball | Volt Tackle, Fake Out, Extreme Speed, Grass Knot |
| 96 | **Charizard** ✨ *(Shiny)* | Solar Power | Charizardite Y | Weather Ball, Dragon Pulse, SolarBeam, Roost |

### Red [Challenge] (`tr_948`, `postgame_boss`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 92 | **Snorlax** | Thick Fat | Leftovers | Body Slam, Earthquake, Crunch, Curse |
| 93 | **Venusaur** | Chlorophyll | Expert Belt | Giga Drain, Sludge Bomb, Earth Power, Weather Ball |
| 93 | **Blastoise** | Filter | White Herb | Shell Smash, Surf, Ice Beam, Aura Sphere |
| 93 | **Mewtwo** | Pressure | Life Orb | Psystrike, Aura Sphere, Ice Beam, Nasty Plot |
| 93 | **Pikachu (F13)** | Underdog | Light Ball | Volt Tackle, Fake Out, Extreme Speed, Surf |
| 95 | **Charizard** ✨ *(Shiny)* | Solar Power | Charizardite Y | Weather Ball, Dragon Pulse, SolarBeam, Roost |

### Hilda [Normal] (`tr_1254`, `postgame_boss`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 93 | **Diancie** | Clear Body | Focus Sash | Stealth Rock, Power Gem, Moonblast, Protect |
| 93 | **Tornadus** | Prankster | Life Orb | Hurricane, Heat Wave, Focus Blast, Tailwind |
| 94 | **Iron Leaves** | Quark Drive | Expert Belt | Swords Dance, Leaf Blade, Close Combat, Psyblade |
| 94 | **Baxcalibur** | Thermal Exchange | Choice Scarf | Glaive Rush, Icicle Crash, Rock Slide, Crunch |
| 94 | **Zekrom** | Teravolt | Leftovers | Bolt Strike, Dragon Claw, Hone Claws, Roost |
| 95 | **Emboar** ✨ *(Shiny)* | Intimidate | Emboarite | Flare Blitz, Headlong Rush, Superpower, Wild Charge |

### Hilbert [Normal] (`tr_1255`, `postgame_boss`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 93 | **Genesect** ✨ *(Shiny)* | Download | Choice Scarf | Bug Buzz, Flamethrower, Thunderbolt, U-turn |
| 93 | **Thundurus** | Prankster | Life Orb | Thunderbolt, Focus Blast, Grass Knot, Protect |
| 94 | **Samurott** | Sharpness | Mystic Water | Swords Dance, Waterfall, Sacred Sword, Aqua Jet |
| 94 | **Dragapult** | Clear Body | Focus Sash | Will-O-Wisp, Hex, Draco Meteor, U-turn |
| 94 | **Reshiram** | Turboblaze | Leftovers | Calm Mind, Blue Flare, Dragon Pulse, Earth Power |
| 95 | **Excadrill** | Sand Rush | Excadrite | Swords Dance, Drill Run, Iron Head, Rock Slide |

### Team Flare Boss Lysandre [Normal] (`tr_1235`, `evil_boss`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 78 | **Mienshao** | Reckless | Focus Sash | High Jump Kick, U-turn, Knock Off, Stone Edge |
| 79 | **Aegislash** | Stance Change | Leftovers | King's Shield, Shadow Ball, Flash Cannon, Sacred Sword |
| 81 | **Gyarados** | Intimidate | Gyaradosite | Waterfall, Crunch, Earthquake, Dragon Dance |

### Team Flare Boss Lysandre [Challenge] (`tr_941`, `evil_boss`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 77 | **Mienshao** | Reckless | Life Orb | High Jump Kick, U-turn, Knock Off, Stone Edge |
| 78 | **Aegislash** | Stance Change | Weakness Policy | King's Shield, Shadow Ball, Flash Cannon, Sacred Sword |
| 80 | **Gyarados** | Intimidate | Gyaradosite | Waterfall, Crunch, Ice Fang, Dragon Dance |

### Team Flare Boss Lysandre [Normal] (`tr_1236`, `evil_boss`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 81 | **Yveltal** | Dark Aura | Life Orb | Oblivion Wing, Dark Pulse, Sucker Punch, Focus Blast |

### Team Flare Boss Lysandre [Challenge] (`tr_949`, `evil_boss`, Split 9)

| Lv | Pokémon | Ability | Held Item | Moveset |
|---:|---|---|---|---|
| 80 | **Yveltal** | Dark Aura | Heavy-Duty Boots | Oblivion Wing, Dark Pulse, Heat Wave, Roost |

