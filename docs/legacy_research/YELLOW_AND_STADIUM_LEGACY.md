# Pokémon Yellow Legacy & Pokémon Stadium Legacy — Exhaustive Research Catalog

> **Source Transcripts (Read in Full):**
> - Yellow Legacy (`2024-05-04`, `45:38`): [I Made the PERFECT Pokémon Yellow Romhack!](https://www.youtube.com/watch?v=jTH2fVqHPwc) — timestamps `[MM:SS]`
> - Stadium Legacy (`2025-08-07`, `0:40`): [The PERFECT Pokemon Stadium Romhack](https://www.youtube.com/watch?v=DWyI7ghfOog) — Section 10

---

## 1. Stated Project Goals, Design Philosophy & Anti-Goals

| Principle / Rule / Anti-Goal | Details & Creator Reasoning | Timestamps |
|---|---|---|
| **Maximize Gen 1 Potential Without Breaking Nostalgia** | Bring Gen 1 to its fullest potential while staying recognizable to childhood memories (6 months, 750+ team hours on `pret` disassembly, 100+ playtest saves). | `[0:00]`, `[7:23]`, `[43:37]`, `[44:30]` |
| **Zero Future-Gen Moves Added (Anti-Goal)** | Achieve full type/species balance strictly using **Gen 1's existing move pool**—no modern moves imported. | `[8:55]` |
| **Preserve Gen 1's Mechanical Identity (Anti-Goals)** | **No Physical/Special split** (Special stays one stat); preserve speed-based crits, high-crit Razor Leaf, Toxic + Leech Seed stacking, and Gen 1 Stat Experience scaling (explaining why player finishes naturally underleveled vs. late-game trainers). Remove *only* purely detrimental bugs. | `[6:25]`, `[25:07–25:57]` |
| **Single-Use TMs for Midgame Balance** | Keep TMs single-use, compensated by making **every TM infinitely buyable** progressively across late-game/postgame shops. | `[3:56]` |
| **Moves Are the Foundation of Balance** | Fixing Gen 1's broken, lopsided move pool is prerequisite to fixing learnsets, Pokémon, teams, and the entire game. | `[7:53]` |
| **No Useless Pokémon & Break Yellow's Rigid Party Homogeneity** | Give every species at least a situational niche and level-up STAB (early/mid/late) without TM reliance. Base Yellow railroaded everyone into Pikachu + 3 Starters + Snorlax; expand early encounters to open diverse team building. | `[15:42–16:33]`, `[18:14]`, `[20:22–21:18]` |
| **Honor "Catch 'Em All" as Gen 1's True Postgame** | All 151 Pokémon obtainable for a Living Dex; postgame narrative and bosses culminate in—rather than overshadow—completing the Pokédex. | `[14:46]`, `[35:34]`, `[40:38]` |
| **No Enemy Healing / X-Item Spam** | Removed usable battle items from Misty and *all* major trainers ("just makes the game more fun"). | `[21:18]` |

---

## 2. Quality of Life, Engine & Bug Fixes (`[1:16–7:50]`, `[22:09]`)

### Visuals & Sprites
- **All 151 Back Sprites Updated (`[1:17–2:09]`):** Team artists (Zach, Aona, Carlos, Reader, Alak) redrew/touched up every back sprite (never updated after Pokémon Green, leaving mons like Charmeleon unrecognizable). Called potentially the single biggest change in the hack.
- **Playable Female Protagonist "Green" (`[2:09]`):** Selectable at New Game (sprites by Madame Frog & Ghost-MissingNo).
- **Custom Overworld & Trainer Sprites (`[2:09]`, `[39:02]`):** Custom Gym Leader overworld sprites, custom Officer Jenny & Nurse Joy sprites (Zach & Carlos), and Crystal Legacy's improved party/overworld Pokémon icons.

### Battle, Pokédex & Summary UI
- **In-Battle EXP Bar (`[2:09]`):** Added modern EXP gauge to battle HUD.
- **Caught-Species Indicator (`[3:00]`):** Icon in wild battles showing if the species is already owned.
- **Upgraded Utility Pokédex (`[3:00]`, `[14:46]`, `[15:42]`):** Displays catch/gift locations for all 151 species plus full level-up learnsets and TM compatibility for caught Pokémon.
- **In-Game DV & Stat Experience Viewer (`[3:00–3:56]`):** Hold **Start + A** on Stats to view DVs (0–15); **Select + A** to view Stat Experience.

### Overworld, Bag, Economy & HMs
- **Map & Puzzle Fixes (`[3:00]`, `[4:46]`):** Removed annoying blockade right of Fuchsia Pokémon Center; fixed Vermilion Gym trash-can RNG puzzle; sped up Rocket Hideout spin tiles.
- **Running Shoes (`[3:56]`):** Hold **B** to run.
- **60-Slot Auto-Sort Bag (`[3:56]`, `[5:35]`):** Bag tripled (20→60 slots); press **Start** to sort by relevance with TMs grouped at the bottom; abbreviated move names shown on TMs.
- **All TMs Infinitely Purchasable (`[3:56]`):** Single-use TMs progressively unlock across Celadon Dept. Store, new **Fuchsia** & **Cinnabar** TM shops, **Indigo Plateau Lobby** pre-League (reliable 100%-acc moves like Ice Beam), and a second Indigo Plateau vendor post-League (top power moves like Blizzard).
- **Shady Coin Seller (`[4:46]`):** Sells **500 Game Corner coins** at a time (slight markup) in the prize room.
- **Pacing Speedups (`[4:46]`):** Fast save, fast heal, Repel reuse prompt, **Exp. All 50-Pokémon requirement removed**.
- **Safari Zone Overhaul (`[4:46]`):** Improved catching mechanics + many more rare, exciting encounters.
- **Fishing Rod & Second Fossil Relocation (`[4:46]`):** **Old Rod** → Viridian Mart; **Good Rod** → Vermilion (old Old Rod house); **Fuchsia** (old Good Rod house) → grants your **unchosen Mt. Moon Fossil**; Super Rod unchanged.
- **HM Overhaul & Pikachu All-HM Utility (`[5:35]`):** Direct overworld HM interaction (Cut/Strength/Surf); HMs deletable anytime and non-depositable in PC (anti-softlock); **Starter Pikachu learns all 5 HMs** (nod to intro's Flying/Surfing Pikachu).

### Hard Mode (`[5:35–6:25]`, `[23:01]`)
- Forces **Set** mode, bans **bag items in battle**, enforces **next-Gym-ace level caps** (except **Lt. Surge**, whose cap is set a few levels *below* his lone Raichu to balance fighting 1 Pokémon), and intentionally **retains the 1-in-256 miss glitch**.

### Engine Mechanics, Status & Bug Fixes (`[6:25–7:23]`, `[22:09]`)
- **DoT Status Buff (`[6:25]`):** Poison, Burn, and Leech Seed deal **1/8** max HP/turn instead of 1/16 (while preserving Toxic + Leech Seed interaction).
- **Bug Fixes:** Removed 25% enemy stat-down miss bug (both modes); removed 1-in-256 miss glitch (Normal Mode only); fixed **Focus Energy** (no longer lowers crit rate); fixed dual-type effectiveness text; fixed **Fly/Dig invulnerability glitch**; fixed **Haze freeze-lock**; fixed **Ghost vs. Psychic** (0× → **2×**); fixed **AI Psywave** desync.
- **Upgraded AI + Bird-Type Status Fix (`[22:09]`):** Integrated **Kanto Expansion Project AI** and reassigned status moves to unused **Bird type** under the hood so "Good AI" stops checking type effectiveness on non-damaging moves (fixes Lance's Dragonite spamming Psychic-type Agility against Poison types).

---

## 3. Moves & Type Chart Reworks (`[7:50–14:46]`)

### Type Chart & Category Fixes
- **Ghost → Special; 2× vs. Psychic (`[7:23]`, `[12:36–13:36]`):** Fixes bug and matches Gengar's Special stat.
- **Bug No Longer 2× vs. Poison (`[12:36]`):** *Reasoning:* With buffed Bug moves, Bug hitting 13 Grass/Poison lines for 4× made Bug more broken than Water; removing Bug > Poison allowed real Bug buffs to check Psychic while passively helping Poison types.
- **Dragon → Physical (`[13:36]`):** Matches Dragonite's physical profile alongside Dragon-type Slam.

### Move-by-Move Changes
- **Ground (`[8:55]`):** **Dig** nerfed 100 → **70 BP** (lets Ground types learn early/mid STAB without giving Earthquake-strength power after Gym 2).
- **Fire (`[9:51]`, `[25:57]`):** **Flamethrower** made a **TM** (replaces Whirlwind; moved to Rocket Hideout, swapping locations with Razor Wind) so quadrupedal Fire types get reliable STAB without adding new moves.
- **Grass (`[9:51–10:43]`):** **Absorb** 20→**30 BP**; **Mega Drain** 40→**65 BP** (no Giga Drain in Gen 1); **Egg Bomb** retyped to **Grass** (for Exeggutor); **Solar Beam** 120→**180 BP** (effective 90 BP/turn without Sunny Day, still below autocrit Razor Leaf).
- **120-BP Power Move Accuracy Parity (`[10:43–11:43]`):** Standardized all 120-BP power moves to **85% accuracy**: **Blizzard** nerfed 90→**85%**, **Thunder** buffed 70→**85%**, **Hydro Pump** 80→**85%**, **Fire Blast** stays **85%**, **Mega Kick** 75→**85%**, **Sky Attack** set to **85% and 1-turn (no charge)**.
- **Flying (`[11:43]`, `[3:56]`):** **Gust** retyped Normal→**Flying**; **Wing Attack** 35→**60 BP**; **Sky Attack** 1-turn 85% acc; **Razor Wind** reworked to behave like **Hyper Beam**.
- **Fighting (`[11:43]`, `[19:07–19:55]`):** **Karate Chop** retyped Normal→**Fighting** (keeps high crit); **Submission** → **100% accuracy**; **Jump Kick** 70→**90 BP**; **High Jump Kick** 85→**120 BP** (Hitmonlee exclusive).
- **Poison (`[11:43]`):** Shifted every move up a tier — **Poison Sting** 15→**35 BP**, **Acid** 40→**65 BP**, **Sludge** 65→**90 BP** (acts as Sludge Bomb).
- **Rock (`[11:43]`):** **Rock Throw & Rock Slide** accuracy buffed.
- **Bug (`[11:43–12:36]`):** **Leech Life** 20→**50 BP**; **Twineedle** buffed; **Cut** retyped Normal→**Bug** (*without* high crit due to Gen 1 crit mechanics).
- **Ghost (`[13:36]`):** **Night Shade** converted from fixed damage to a **60 BP Special Ghost attack** (capped at 60 BP because Gengar is already oppressive).
- **Dragon (`[13:36]`):** **Slam** retyped Normal→**Dragon** (Physical).
- **Normal (`[3:56]`, `[13:36]`, `[20:22]`, `[25:57]`):** **Skull Bash** reworked like **Hyper Beam**; **Double-Edge** buffed to **120 BP**; **Constrict** doubled 20→**40 BP**; plus smaller Normal tweaks.

---

## 4. Pokémon Balancing, Learnsets & Availability (`[14:46–21:18]`)

### Global Availability & Evolution Rules
- **151 Living Dex (`[14:46]`, `[21:18]`):** Restored many Red/Blue wild locations, expanded Safari Zone, 2nd Fossil in Fuchsia, Mew in postgame.
- **Trade Evos → Level-Up (`[5:35]`, `[14:46]`):** **Machamp & Golem** @ **Lv 38**; **Alakazam & Gengar** @ **Lv 42**.
- **Pre-Brock Encounter Expansion (`[20:22–21:18]`):** Added **Vulpix, Oddish, Poliwag, and Beedrill** before Brock to break Yellow's monotonous Butterfree/Mankey/Nidoran + Pikachu/3-starters/Snorlax bottleneck.
- **Wild Raichu (`[18:14]`):** **1% Power Plant** encounter (intentionally a grueling grind for superfans since Yellow is Pikachu Edition).
- **Sleep Move Gating (`[18:14–19:07]`):** Only **Butterfree** and **Jigglypuff** get early Sleep; Grass types learn it mid-game; overpowered mons like **Gengar** only late-game.
- **Learnset Template — Rhyhorn Line (`[15:42]`):** Early Stomp, **Rock Throw (Lv 19)**, **Dig (Lv 24)**, **Rock Slide (Lv 35)**, **Earthquake (Lv 44)** — applied across the Dex for TM-free STAB.

### Specific Species Changes Highlighted
- **Starter Pikachu (`[5:35]`, `[16:33–18:14]`):** **+25 HP, +20 Def, +20 Spec** (+85 modern BST); **Badge Boosts doubled (12.5% → 25%)** (supercharging Badge Boost re-application with Thunder Wave/Double Team/Agility); learns **Thunder Punch (Lv 20)**, **Headbutt (Lv 24, replacing Slam)**, **Thunderbolt (Lv 30)**, and **all 5 HMs**. *Goal:* Creates iconic "anime moments" punching above its weight without becoming brainless.
- **Onix (`[19:55]`, `[20:22]` — Biggest Buff in Game):** **+40 HP, +35 Atk, +35 Spec, Speed 70 → 85** (+ Constrict 20→40).
- **Charmander Line (`[18:14]`):** +5 / +5 / **+10 Special** (Charizard).
- **Clefable (`[18:14]`):** **+10 Special**.
- **Wigglytuff (`[18:14]`):** **+10 Defense, +35 Special**.
- **Golbat (`[19:07]`):** **+10 Speed** (Crobat-like niche) + learnset upgrade.
- **Vileplume (`[19:07]`):** Slightly higher **HP** (tanky Absorber role).
- **Diglett Line (`[19:07]`):** **Attack buffed** to offset Dig 100→70 nerf.
- **Rapidash (`[19:07]`):** **+10 Speed** (lives up to "Rapid" as fastest Fire type).
- **Muk (`[19:07]`):** **+20 Special**.
- **Marowak (`[19:07]`):** **+30 Special** (differentiates from Sandslash via special TM pool).
- **Hitmonlee (`[19:07–19:55]`):** Stat boost + **exclusive 120 BP High Jump Kick** (carves niche vs. early Stat-Exp-boosted Primeape).
- **Hitmonchan (`[19:55]`):** **Huge Special buff** + **big Attack nerf** (powers elemental punches; newly Fighting high-crit STAB Karate Chop offsets Attack drop).
- **Other Notable Buffs (`[18:14–19:55]`):** **Arbok** & **Venomoth** (Crystal Legacy buffs), **Vulpix line**, **Lickitung, Magmar, Eevee, Porygon**.

---

## 5. Gym Leaders (`[20:20–25:07]`, `[28:15–29:27]`)

- **Dynamic Nonlinear Scaling (Badges 4–6) (`[23:50]`):** **Erika** has **3 teams** (Badges 4/5/6). **Koga & Sabrina** scale by order: **5th badge = Lv 43 cap (4 mons)**; **6th badge = Lv 50 cap (5 mons)** (fixes both being Lv 50 in vanilla).

1. **Brock (`[20:22]`):** **Geodude** gains **Rock Throw**; **Onix** uses massive stat buff + 40 BP Constrict; carefully tuned against expanded pre-Brock counters.
2. **Misty (`[21:18]`):** Swaps redundant Staryu for **Psyduck (Confusion)** to punish Grass/Poison and **Goldeen (Waterfall)**; **Starmie** runs **Confusion, Swift, BubbleBeam** (no X Defend spam) — delivers on her "all-out offense" dialogue.
3. **Lt. Surge (`[5:35]`, `[22:09–23:01]`):** Keeps iconic **lone Raichu**, running **Thunderbolt, Body Slam, Surf, Thunder Wave** (prevents Dugtrio solo-walling, forcing team chip-down; Hard Mode cap sits a few levels below Raichu).
4. **Erika (`[23:01–23:50]`):** 3 scaled teams loaded with punishing Grass offense/status (**Sleep Powder, Stun Spore, Wrap, Razor Leaf, Solar Beam**) to offset poor Grass/Poison defensive typing.
5. **Koga (`[23:01–24:43]`):** Scraps awful 3-Venonat roster for **Golbat, Tentacruel, Weezing, Venomoth** + **Muk** if fought 6th. Adds **Janine** (Gen 2 nod) as a gym trainer.
6. **Sabrina (`[23:50]`):** Keeps Abra line + adds **Mr. Mime** and **Hypno** (scaled Lv 43 vs. Lv 50).
7. **Blaine (`[24:43]`):** Adds **Charizard** and **Magmar ace** with broad coverage (**Solar Beam, Night Shade, Psychic, Thunder Punch**) to maximize Gen 1's limited Fire pool.
8. **Giovanni — Viridian Gym (`[28:15–29:27]`):** Keeps vanilla's "perfect" 5-mon roster (**Dugtrio, Nidoking, Nidoqueen, Rhydon ace, Persian**), loaded with Ice/Electric/Water TM coverage ("fat stacks" lore) and **Hyper Beam Persian** (first trainer Hyper Beam). **No postgame rematch** (storyline: Team Rocket disbanded).

---

## 6. Team Rocket & Midgame Level Curve (`[25:07–29:27]`)

- **Dungeons & Routes (`[25:07–26:39]`):** Mt. Moon largely unchanged; **Celadon Rocket Hideout**, **Cycling Road / Silence Bridge**, and **Silph Co.** receive big trainer level & roster boosts to fix vanilla's midgame lull and prep for Sabrina. Poké Doll skip still works, but Rocket Hideout rewards **TM Flamethrower** and **120 BP TM Double-Edge**.
- **Jessie & James — 4 Fights (`[26:39–27:25]`):** Mt. Moon (slight boost; hardest relative dungeon boss) → Rocket Hideout (warm-up before Giovanni) → Pokémon Tower (**Arbok, Weezing**, adds **Lickitung**) → Silph Co. (adds **Victreebel**). Relative threat intentionally declines over time like the anime.
- **Pre-Gym Giovanni (`[27:25–28:15]`):** Uses non-core Pokémon away from his gym (narratively already a veteran) with a clean Rock/Ground progression (**Onix → Golem → Rhydon**):
  - **Rocket Hideout:** Onix, Kangaskhan, Marowak, Persian.
  - **Silph Co.:** Kangaskhan, Persian, **Kingler** (anime), **Machoke** (anime), **Golem** (spotlights underrepresented Golem).

---

## 7. Elite Four (`[29:27–32:56]`) & Rival Blue (`[32:56–35:34]`)

### Elite Four
1. **Lorelei (`[29:29]`):** Same strong roster, reordered & optimized: **Slowbro lead** (EQ, Blizzard, Psychic, Amnesia), **Cloyster** (Surf, Ice Beam, Explosion, Blizzard), **Dewgong**, **Jynx** (Lovely Kiss, Psychic, Ice move, BubbleBeam), **Lapras ace** (Surf, Thunderbolt, Blizzard, Sing).
2. **Bruno (`[30:24]`):** Kept 1 buffed **Onix**, replaced 2nd Onix with **Poliwrath** (never used by any trainer in vanilla Gen 1; Ice move, Hypnosis, Amnesia, Hydro Pump), **Hitmonchan lead** (buffed Special + Ice/Thunder Punch), **Hitmonlee** (120 BP HJK), **Machamp ace** (Body Slam, EQ, Rock Slide, Karate Chop).
3. **Agatha (`[31:15]`):** Framed as "keeper of horrifying creatures" — replaced Haunter with **Marowak** (Pokémon Tower Cubone lore + physical Swords Dance/Body Slam/Rock Slide/EQ), **Lead Gengar** (Sleep/Heal: Mega Drain, Hypnosis, Dream Eater, Night Shade), buffed **Golbat & Arbok**, **Ace Gengar** (pure offense: Psychic, Mega Drain, Night Shade, Thunder).
4. **Lance (`[31:15–32:55]`):** 5-mon powerhouse: **Lead Dragonite** (competitive Wrap + Thunder Wave), **Gyarados** (Fly, Surf, Physical Dragon Slam, Hyper Beam), **Charizard** (Wing Attack, Flamethrower, EQ, Hyper Beam), **Aerodactyl** (Wing Attack, Rock Slide, EQ, Hyper Beam — scariest Gen 1 League mon with >20% crit rate), **Ace Dragonite** (Blizzard, Fire Blast, Thunder).

### Rival Blue — 3 Completely Distinct Team Paths (`[32:56–35:34]`)
- **Early Shared Progression (`[34:33]`):** Adds Bellsprout near Misty; swaps Spearow → Sandshrew before Surge; scary lead mons across fights. Diverges at **Pokémon Tower**.
1. **Vaporeon Path (Manga Team — Easiest vs. Pikachu):** Unlock by **losing** Oak's Lab fight (requires intentionally throwing). Final: **Machamp, Pidgeot, Ninetales, Alakazam, Victreebel, Vaporeon**.
2. **Flareon Path (Classic Yellow Team — Medium):** Unlock by **winning** Oak's Lab, **skipping/not winning** Route 22. Final: **Magneton, Alakazam, Sandslash, Cloyster, Flareon, Dodrio** (Dodrio replaces Exeggutor).
3. **Jolteon Path (Iconic Red/Blue Team — Hardest):** Unlock by **winning** Oak's Lab **AND winning** Route 22 before Brock (infinitely retryable). Final: **Alakazam, Rhydon, Gyarados, Arcanine, Exeggutor, Jolteon** (Jolteon replaces Pidgeot).

---

## 8. Postgame, Cameos & The Professor Oak / Mew (#151) Storyline (`[35:34–43:36]`)

- **Living World Champion Recognition (`[35:34–36:27]`):** Mom, Gym Leaders, and Kanto NPCs updated by Craig to acknowledge your Championship.
- **7 Gym Leader Rematches (`[29:06]`, `[36:27]`):** Brock through Blaine (no Giovanni) modeled closely on their Crystal Legacy teams (Gen 2 mons adapted for Gen 1).
- **Legendary Guardians & Dev Cameos (`[36:27–37:19]`):** **Weebra** (Lv 55 guarding Articuno in Seafoam Cave to block early midgame Articuno cheese); **Craig** (guarding Zapdos in Power Plant); playtesters/mods populate Victory Road; "Zesty Man" guards **Mewtwo** in Cerulean Cave.
- **Elite Four & Champion Rematches (`[37:19–38:07]`):** E4 run their **6-mon Pokémon Stadium final teams** (bringing Stadium's iconic mixed teams into definitive Gen 1); **Blue Rematch** runs his **Crystal Legacy team minus Articuno**.
- **Optional Anime Cameos (`[38:07–39:51]`):**
  - **Officer Jenny (Vermilion City):** Pidgeot (lead), Arcanine (ace), Tangela, Parasect, Gengar, Blastoise (Squirtle Squad nod).
  - **Nurse Joy (Fuchsia Poké Center):** Challenges after healing — **Chansey ace** + 6-mon stall team (2 Rest, 2 Recover, 2 Soft-Boiled users).
- **Professor Oak Fight #1 (Route 1) (`[39:51–40:38]`):** Built on unused Oak code — **Tauros (lead), Venusaur, Charizard, Blastoise, Snorlax, Nidoking (ace — intro cutscene nod)**. Reignites Oak's competitive spark.
- **Professor Oak Fight #2 (Pokémon Mansion — 150 Dex + Mewtwo) & Mew (#151) (`[40:38–43:36]`):** After 150 Dex Diploma + Mewtwo, Oak investigates Mewtwo's origins at Pokémon Mansion, reveals he was the first trainer to catch the **three Legendary Birds** (canonically ultra-rare, not unique) and hid them away fearing misuse, and battles you as the **strongest trainer** (**Tauros lead + Zapdos, Moltres, Articuno**). Defeating him draws **Mew (#151)** to the **Pokémon Mansion basement** for capture.

---

## 9. Companion Release: Pokémon Stadium Legacy (`05_stadium_legacy_release.md`)

- **Creators:** YuiLicious and Legacy team member **Aerodactyl (Aero)** (`2025-08-07`, `0:40`).
- **Core Goal:** Companion N64 ROM hack to *Pokémon Yellow Legacy* with full save/team compatibility and mechanical parity.
- **Cataloged Changes:**
  1. **Yellow Legacy Team Registration & Trading:** Register and battle with your Yellow Legacy Pokémon (docs cover patching, emulator setup, and transfer/trading).
  2. **1:1 Yellow Legacy Stats & Learnsets:** Every species matches Yellow Legacy's exact rebalanced stats and learnsets.
  3. **Rentals Rebuilt From Scratch:** Every Rental Pokémon recreated so rentals are finally genuinely usable in battles.
  4. **All Trainer Teams Rebalanced:** Rebalanced across Round 1 (and Round 2/strategy guide) for the upgraded roster and rentals.
  5. **Yellow Legacy Easter Egg Trainers:** Added surprise trainers pulled straight from Yellow Legacy.
