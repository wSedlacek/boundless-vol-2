# Pokémon X & Y Legacy — Exhaustive Research Catalog

> **Source Transcript (Read in Full):**
> - Main Release (`2026-11-26`, `1:28:44`): [I Made the PERFECT Pokémon X Romhack](https://www.youtube.com/watch?v=tRPvlP5pdD0) — timestamps `[MM:SS]` or `[H:MM:SS]`

---

## 1. Stated Project Goals, Design Philosophy & Production Context

| Principle / Rule / Anti-Goal | Details & Creator Reasoning | Timestamps |
|---|---|---|
| **Fix XY's Flaws While Preserving Nostalgia ("Not ROM-Hacky")** | 10,000+ collective team hours over ~1.5 years (originally scoped as a 3-month gym fix before **cRz-Shadows / Craig** kept unlocking new 3DS breakthroughs). SmithPlays notes he took a backseat after leaving Minecraft and calls this **"Craig's Legacy game"** (with **Reggie** as Lead Balancer and **ArrowGod223** as Lead Team Builder). | `[0:00–0:43]`, `[9:25]`, `[54:35]`, `[1:21:55–1:25:54]` |
| **Advance 3DS ROM Hacking Manually (Anti-Goal: Zero generative-AI RE)** | 3DS titles lack clean disassemblies like GBA; cRz-Shadows manually reverse-engineered illegible binary data (explicitly **zero generative AI reverse-engineered coding**) to pioneer removable HMs, event editing, expanded Eevee evos, Gen 5 EXP scaling, and IV/EV viewers for the whole community. **Separate from battle AI** — see [Battle AI design synthesis](../battle_ai_design/README.md) and [XY Legacy AI notes](../battle_ai_design/xy_legacy.md). | `[3:40–4:10]`, `[9:25–10:12]`, `[1:23:14–1:24:48]` |
| **Upgraded Trainer AI (Y Nouveau import)** | Credits **Axyn’s Y Nouveau Trainer AI**. Release video: updated AI **prioritizes status moves** (pairs with Snowbelle Lum/Sitrus mart). Hard Mode still uses Legacy **player-rule** contracts rather than a documented second AI profile. | README credits; `[6:25–7:02]` |
| **No Post-Gen-6 / ORAS Mega / Custom Form Bloat (Anti-Goal)** | Never add newer-gen mons, custom Kalos Starter Megas, or **ORAS Megas** (Mega Altaria, Mega Metagross, etc.). 16 of XY's own Megas were already postgame-locked; adding ORAS Megas would overshadow XY's own roster again. | `[14:55–15:35]`, `[27:55–28:20]`, `[45:55]` |
| **Gen 6 Spotlight + Power-Creep-Aware Balancing** | Prioritize Gen 6 Pokémon first; buffs are larger/more min-maxed than Gen 1–3 Legacy due to modern stat optimization. Preserve Gen 6 baseline mechanics (e.g., Pixilate stays 1.3×). Avoid nerfs except game-warping outliers (**Korrina's gift Lucario**). | `[1:05]`, `[16:43–17:05]`, `[19:10–20:15]`, `[27:02]` |
| **Intentional EXP Share Balance** | Impossible to perfectly balance both ON and OFF simultaneously; balanced for **EXP Share ON** (65% yield + Gen 5 level scaling) while compensating **EXP Share OFF** (+20% per other party member) so all team sizes scale evenly. | `[5:25–6:25]` |
| **Hardest Legacy League, Strictly Anti-Kaizo** | Toughest gym league in Legacy history to match the player's vast tools (Megas, 721 Dex, items), yet explicitly **NOT Kaizo** — target is an average adult losing blind on attempt 1 and adapting to win on attempt 2. Avoids healing-item spam. | `[34:30]`, `[40:50–41:35]` |
| **Unified Story Arcs & *Pokémon Legends: Z-A* Continuity** | Rewrites XY's unfinished story around unified themes (preservation vs. change, bond vs. will, teamwork, illusion of choice, accepting failure) while flowing directly into ***Pokémon Legends: Z-A*** (Grisham & Griselle, Mable's redemption, Lysandre's downfall). Uses anime nods sparingly. | `[45:45]`, `[49:10–50:10]`, `[56:20]`, `[1:01:15]`, `[1:03:24]`, `[1:11:00]` |
| **2027 Future Legacy Tease** | Confirms another Legacy project is already in development, to be announced in **2027**. | `[10:13]`, `[1:28:27]` |

---

## 2. Quality of Life, Visuals, Pacing & 3DS Engine Changes (`[0:43–10:33]`)

### Version Parity & 721 Pokédex
- **Near-Identical X & Y (`[0:44–1:05]`):** Zero version-exclusive wild encounters. Only two story differences remain: Sycamore's Charizardite (X vs. Y) and story box-art legendary (Xerneas vs. Yveltal) — both opposites obtainable postgame.
- **All 721 Catchable (`[1:05–1:48]`):** Kalos Dex (with heavier Gen 6 focus) anchors main story; National Dex via Friend Safari immediately post-Champion; sub-legendaries in unlockable Safaris; box arts via static encounters w/ custom models; Mythicals via repurposed Sundial timed events / Hoopa portals; Diancie via trade; Hoopa & Volcanion via unique quests; Mew as 721 Dex reward.
- **All 3 Kalos Sub-Dexes Unlocked Immediately (`[1:48–2:05]`, `[10:35]`):** Central, Coastal, and Mountain Kalos Dexes open at once; Sina & Dexio's dialogue rewritten to foreshadow **Zygarde** in postgame.

### Visuals, Animations & HD Pack
- **Full 3D Model Palette Recoloring (`[2:05–2:38]`):** **ZuperZack** manually recolored every Pokémon and Shiny 3D model to restore vibrant Gen 4/Gen 5 2D sprite colors (fixing XY's pale, lifeless models).
- **Dozens of Custom 3D Animations (`[2:38–3:22]`):** **BlueTwo** fixed hovering/gliding flyers to flap wings (Beedrill, Fearow, Skarmory, Swellow, Tropius, Salamence, Mega Charizard X) and added custom animations: **Blastoise / Mega Blastoise** shoot from cannons; **Lucario** bounces in defensive stance / **Mega Lucario** Dragon Ball Z power-up; **Psyduck** grabs head; **Typhlosion** neck flames; **Steelix** spins body segments; **Sentret** balances on tail; **Starmie** revamped.
- **Optional 5×+ HD Texture Pack (`[3:22–3:40]`, `[1:27:25]`):** Upscales blurry emulator menus (based on Blivers' pack) + HD type icons (MetalTXUs) + crisp title screen for Azahar emulator.

### Core Mechanics, Items, Hard Mode & EXP Share
- **Removable HMs (`[3:40–4:10]`):** First-of-its-kind 3DS hack allowing HMs to be freely forgotten.
- **Upgraded Overworld Items (`[4:10–4:30]`):** Cyllage X Defense → **Light Ball**; Route 6 → **Wise Glasses**; Reflection Cave → **Light Clay**; Route 16 → **Razor Claw**; Lumiose / Frost Cavern / Terminus Cave → **3 Ability Capsules**; Routes 19 & 21 → **Toxic Orb & Flame Orb**.
- **Expanded Sky Battles + Final Sky Boss (`[4:30–4:47]`):** Broadly expanded eligibility ("if your sprite floats, you're in," e.g., Beedrill, Magnemite, Phantump) + tough **Final Sky Boss** right before Snowbelle.
- **New 3DS C-Stick Camera (`[4:52]`):** Controls Lumiose City camera while roller skating.
- **IV/EV Viewer, Early IV Judge & Hidden Power Display (`[4:59–5:12]`):** Press **R + L** on stat page for IVs/EVs; **IV Judge** available in South Lumiose from visit 1; **Hidden Power type** shown in Move Info after seeing all 28 Unown forms.
- **Hard Mode (`[5:12–5:30]`):** Forces **Set** mode, bans **bag items in battle**, enforces **next-Gym-ace level caps**, disables **Pokémon-Amie affection bonuses** (no 1-HP Sylveon survives), and disables **O-Powers** until postgame.
- **Rebalanced EXP Share + Gen 5 Level Scaling (`[5:30–6:25]`):** EXP Share gives **65%** yield + **Gen 5 level-scaled EXP formula**; turning EXP Share **OFF** grants **+20% EXP per other party member**.
- **Speedups, Healing NPCs, Berries & `$10` Repels (`[6:25–7:02]`):** Save & heal confirmation prompts removed; new **healing NPCs** (left Battle Chateau clerk, Kalos Power Plant NPC, Serena/Calem in Team Flare HQ); **Coumarine Mart** sells standard berries & **Snowbelle** sells **Sitrus/Lum** berries (crucial because upgraded AI prioritizes status moves); **`$10` Repels**. Battle-AI research synthesis: [Battle AI design synthesis](../battle_ai_design/README.md).

### Major Pacing & Event Cuts (Saves Up to 60 Minutes) (`[7:02–9:25]`)
- **Problem:** Vanilla Gym 1 → Gym 2 consumed ~25% of total playtime via ~15+ consecutive cutscenes.
- **7 Specific Cuts/Merges:**
  1. **Parfum Palace is now OPTIONAL** (Cut no longer progression-mandatory; Snorlax event doable immediately; Palace still open for EXP/items/encounters/Cut).
  2. **Route 4 Gate Sina & Dexio cutscenes combined.**
  3. **Lumiose Lab entrance/exit scenes combined** (overworld scenes kept for navigation clarity).
  4. **Mr. Bonding (O-Power guy) leaving Lumiose made optional.**
  5. **Trevor stop outside Battle Chateau removed.**
  6. **Glittering Cave Fast Travel:** Serena offers fast travel back to Ambrette Town after the Fossil event (skips return Rhyhorn ride).
  7. **First Lysandre battle in Team Flare HQ cut** (moved earlier as a friendly Café battle; fixes Lysandre Labs → Geosenge HQ back-to-back fatigue).
- **Tooling (`[11:30]`, `[1:26:01–1:28:25]`):** Dedicated new **Pokémon Legacy Website** (`pokemonlegacy.com/xy-legacy`) with searchable docs, Azahar/Folium/3DS guides, and client-side **in-browser ROM patcher**.

---

## 3. Availability, In-Game Trades, Evolutions & Mega Stones (`[10:33–16:43]`)

### Wild Relocations (`[10:35–12:50]`)
- **Sub-Dex Gating Removed:** Gen 6 lines spread across multiple routes (e.g., **Helioptile** added to **Routes 13 & 18** in addition to Route 9; Fletchling on later routes).
- **Moved Earlier:** **Dedenne** (Route 11 → **Route 4**); **Noibat** (Terminus Cave → **Connecting Cave, pre-Gym 2**); **Phantump & Pumpkaboo/Gourgeist** → **Route 6** (grass & bushes to Parfum Palace); **Hawlucha** → **Route 8 yellow flowers** (for Grant); **Goomy** → **Route 22** (start of game, ahead of Gible).
- **Delayed / Adjusted:** **Axew & Bagon** delayed so Noibat & Goomy shine; **Aerodactyl** revived at a lower level.

### Overhauled In-Game NPC Trades (`[12:50–13:55]`, `[1:17:12]`, `[1:18:29]`)
1. **Santalune City:** Bunnelby → **Bergmite** (fixes late-game Ice drought; Avalugg is now top-tier).
2. **Cyllage City:** Replaced broken early Thumper Steelix with **Klefki** (spotlights forgotten Gen 6 mon, great into Grant).
3. **Wandering Hotel Trader (1):** Onix → **Thumper the Steelix** (preserves iconic trade pre-Grant, but demands effort).
4. **Wandering Hotel Trader (2):** **Hidden Ability (Protean) Kecleon**.
5. **Snowbelle City:** Snorlax → **Hidden Ability Rotom** — all forms given **new custom Hidden Abilities**: Base (**Download**), Heat (**Flash Fire**), Wash (**Damp**), Frost (**Refrigerate**), Mow (**Motor Drive**), Fan (**Filter** — fixes redundant Levitate!).
6. **Postgame Shauna (outside player's house):** Any mon → **Torchic holding Blazikenite**.
7. **Postgame Diantha:** Replaced Ralts with **Diancie** (ties into Diantha's new team).

### Evolution Simplifications (`[13:55–14:55]`)
- **Level-Up Trade Evos:** Gengar, Alakazam, etc. @ **Lv 42**; **Item-Trade Evos** (Kingdra, etc.) → direct item use like stones.
- **Gen 6 Special Evos:** **Phantump → Trevenant** on learning **Curse @ Lv 30**; **Inkay → Malamar** via upside-down 3DS OR learning **Topsy-Turvy**.
- **Leafeon & Glaceon:** Evolve via **Leaf Stone / Ice Stone** (required cRz-Shadows expanding Eevee's binary evolution-slot cap).

### Complete Mega Stone Redistribution (20 Main Story + Postgame) (`[14:50–16:40]`, `[1:17:12]`)
- **Problem:** Vanilla locked 16 Megas to postgame. Mega Ring stays post-Gym 3, but stones are scattered across Kalos:
  1. **Pinsirite** (Santalune Forest — *intentionally placed pre-Gym 1 to teach blind players stones are scattered!*)
  2. **Kanto Starter Stones** (Sycamore's Lab)
  3. **Aerodactylite** (Ambrette Fossil Lab)
  4. **Heracronite** (Route 10)
  5. **Alakazite** (Reflection Cave B2F)
  6. **Lucarionite** (Tower of Mastery)
  7. **Ampharosite** (Azure Bay)
  8. **Aggronite** (Route 13)
  9. **Manectite** (Kalos Power Plant)
  10. **Mawilite** (Route 14 — pushed later for balance)
  11. **Gengarite** (Laverre City)
  12. **Houndoominite** (Lost Hotel)
  13. **Scizorite** (Route 16)
  14. **Abomasite** (Frost Cavern)
  15. **Gardevoirite** (Anistar City)
  16. **Kangaskhanite** (Route 18 — pushed late for balance)
  17. **Medichamite** (Route 21)
  18. **Absolite, Garchompite, Tyranitarite** (Victory Road)
  19. **Banettite** (Chamber of Emptiness)
  20. **Gyaradosite** (Couriway Town, Waterfall)
- **Postgame:** **Blazikenite** (Shauna trade); **opposite Mewtwonite + Latiasite/Latiosite** (Battle Maison); **remaining Kanto Starter Stones / opposite Charizardite** (Lumiose Stone Emporium).

---

## 4. Moves, Abilities, Species, Megas & Starters Balancing (`[16:43–34:18]`)

### Moves (`[17:05–18:25]`, `[28:30]`, `[30:08]`)
- **Fairy Fixes:** **Double Slap** → **Fairy** & **Covet** → **Fairy** (fixes Play Rough being the sole physical Fairy move); **Disarming Voice** **40 → 60 BP** (matches Aerial Ace/Shock Wave).
- **Consistency Buffs:** **Hydro Pump** → **85% acc** (matches Fire Blast); **Ice Beam** → **15 PP**; **Flash Cannon** → **90 BP**; +5 to +10 BP across **Psycho Cut, X-Scissor, Night Slash**, etc.
- **Returning Legacy Retypes:** **Cut** → Bug, **Slam** → Dragon, **Spike Cannon** → Steel, **Egg Bomb** → Grass.
- **Starter Signatures:** **Water Shuriken** → **Special**; **Mystical Fire** → **+15 BP**.

### Abilities & Weather (`[18:25–19:35]`, `[13:38]`, `[42:05]`, `[1:15:40]`)
- **Illuminate:** Works as **Keen Eye in battle** + keeps wild-encounter effect.
- **Magma Armor (Magcargo):** Water moves deal only **25% damage**.
- **Mega Launcher:** Also boosts **Cannon moves** (Flash Cannon, Hydro Cannon) by 50%.
- **Tangled Feet (for Spinda):** Grants **+1 to all stats** when Confusion is applied.
- **Weak Armor:** Gen 7 buff (-1 Def, **+2 Speed**).
- **Normalize:** Retains Normal conversion + adds **1.3× damage boost** (matches Gen 6 Pixilate).
- **Hail (Gen 9 Snow):** **+50% Defense** for Ice-types during Hail.
- **Key Ability Grants:** **Torkoal** Drought; **Diancie** Magic Bounce; **Gogoat** regular Grass Pelt; **Male Meowstic** regular Prankster; **Gourgeist line** Heatproof; **Goodra line** Gooey; **Base Banette** Prankster / **Mega Banette** Moxie; **Mega Garchomp** upgraded from Sand Force; all 6 **Rotom forms** custom HAs.

### Highlighted Non-Starter Species Changes (`[20:15–25:05]`)
- **Flabébé Line:** Earlier **Magical Leaf** + **60 BP Disarming Voice** (bridges vanilla's Fairy Wind→Gym 6 drought).
- **Aurorus:** Min-maxed — lowered Attack & Speed into **Defenses + Special Attack** + added **Power Gem**.
- **Gogoat:** **Grass Pelt** regular ability + learns **Grassy Terrain** + stats redistributed around 531 BST.
- **Gourgeist (4 Size Form Splits + Heatproof):** **Small** = very fast Special; **Average** = balanced Physical; **Large** = fairly slow Special; **Super** = super slow bulky Physical; line gets **Heatproof** to contrast specially bulky **Trevenant**.
- **Meowstic Gender Split:** **Female** = **+20 Sp. Atk** special sweeper w/ offensive learnset; **Male** = bulkier **Prankster** support.
- **Noibat / Noivern:** Evolves @ **Lv 40** (was 48); buffed **Speed (128)** & **Sp. Atk** ("Flygon of Gen 6").
- **Goomy / Sliggoo / Goodra:** Available **Route 22**; Goomy→Sliggoo @ **Lv 30** (was 40); **10 Speed moved to Sp. Atk** (80→70); **Gooey** + massive coverage revamp.
- **Other Buffs Cited:** **Bergmite/Avalugg, Croagunk, Jumpluff, Trevenant, Sylveon**.

### Mega Evolutions & Gift Lucario Nerf (`[25:05–27:55]`)
- **Mega Aggron:** Traded Speed for **100 Sp. Def**. **Absol / Mega Absol:** Speed buffs. **Mega Houndoom:** Speed → **125**.
- **Mega Garchomp:** Dropped even more Speed for **extra bulk** + upgraded ability over Sand Force (creates real Mega-timing choice).
- **Banette / Mega Banette:** Base gets **Prankster** (fixes Gen 6 turn-1 Mega speed order); Mega gets **Moxie** to snowball priority kills.
- **Korrina's Gift Lucario NERF (`[26:58]`):** Locked to **`-Attack` nature and `1` IV in every stat** so players aren't funneled away from other Megas or raising Riolu (still #1 on playtester tier lists!).

### Kalos & Kanto Starters (`[27:55–34:15]`)
- **Philosophy:** Kalos starters dominate early/midgame so total full-run value matches late-game Mega Kanto starters.
- **Greninja:** Special **Water Shuriken** + learnset tweaks. **Chesnaught:** "Swiss Army knife" coverage + **Drain Punch**. **Delphox:** Earlier Fire/Psychic learnset + **+15 BP Mystical Fire** (rivals Mega Charizard across a full run).
- **Charizard X/Y:** Weaker early stage gives Delphox early edge; Zard X peaks immediately on Mega (Tough Claws); Zard Y (Drought + 160 Sp. Atk) ramps once Flamethrower/Solar Beam arrive.
- **Venusaur:** Naturally stronger in harder game (Sleep Powder + bulk).
- **Mega Blastoise:** Moves **10 Atk → Sp. Atk**; **Mega Launcher** boosts **Flash Cannon & Hydro Cannon** (338 effective power), keeping Clawitzer as Pulse specialist.

---

## 5. Pokémon League — Gym Leaders & Elite Four (`[34:18–49:10]`)

- **Global:** Gym Guides give updated strategy hints; Megas act as "a step beyond" the leader's regular ace; all E4 have **5 mons + a Mega**.

### Gym Leaders
1. **Viola (Bug) (`[34:38]`):** Added coverage team member against Fire/Flying; Santalune Pokémon School adds helpful items & trainers.
2. **Grant (Rock) (`[34:58]`):** **Carbink lead** (Reflect + Sandstorm) supporting Amaura & Tyrunt ("Whitney of Gen 6").
3. **Korrina (Fighting) (`[35:28]`):** Regenerator **Mienfoo** (Power-Up Punch + Baton Pass) → **Sawk** (replaces Machoke), buffed **Croagunk** (anti-Fairy), **Unburden + Sitrus Berry Hawlucha**.
4. **Ramos (Grass) (`[36:18]`):** Buffed **Trevenant** (replaces Weepinbell), buffed **Jumpluff**, **Gogoat ace** (Grassy Terrain + Grass Pelt), **Mega Venusaur** (first Gym Mega; Sleep Powder).
5. **Clemont (Electric) (`[37:20]`):** **Dedenne** (replaces Emolga; Cheek Pouch + Nuzzle), **Rotom-Frost** (replaces Magneton; Levitate + Ice STAB anti-Ground), **Heliolisk ace** (Surf, Wise Glasses, Electric Terrain), **Mega Manectric** (Intimidate + coverage).
6. **Valerie (Fairy) (`[38:22]`):** **Aromatisse lead** (Trick Room; fashion-designer theme), **Azumarill & Granbull** (replaces Mr. Mime; Johto lore tie-in), **Sylveon ace**, **Mega Mawile** (Huge Power + Sucker Punch).
7. **Olympia (Psychic) (`[39:25]`):** Keeps Sigilyph, Slowking, **Meowstic** (Calm Mind + Stored Power); adds **Metagross** (anti-Dark) + **Mega Alakazam** (avoids back-to-back Huge/Pure Power Megas after Valerie).
8. **Wulfric (Ice) (`[40:15]`):** Kept semi-spoiler-free for blind runs; **Mega Abomasnow** ace boosted by +50% Defense Hail — transformed from easiest Gym in Pokémon history to a top Kalos wall.

### Elite Four (`[41:37–49:10]`)
1. **Malva (Fire — Sun/Tailwind):** Gale Wings priority Tailwind **Talonflame**, Will-O-Wisp/Hex/Energy Ball **Chandelure**, Hyper Voice/Solar Beam/Sunny Day **Pyroar**, Drought Heat Rock **Torkoal**, 125-Speed Nasty Plot **Mega Houndoom**.
2. **Wikstrom (Steel — Knights):** Prankster Thunder Wave **Klefki**, Expert Belt **Bisharp**, Occa Berry SD **Escavalier**, Leftovers **Aegislash**, 100-Sp.Def **Mega Aggron** (Scizor saved for Aliana).
3. **Drasna (Dragon — 2nd Hardest):** **Haxorus** lead, Adaptability Modest Sitrus **Dragalge** (anti-Fairy), Yawn Scope Lens Sniper **Kingdra**, 128-Speed White Herb double-Draco Meteor **Noivern**, **Mega Ampharos** ace (anime nod; avoided ORAS Altaria & double-Ice Garchomp).
4. **Siebold (Water — Rain Foil; Hardest E4):** Drizzle Damp Rock **Politoed**, classic BoltBeam **Starmie**, Focus Sash Shell Smash **Barbaracle**, Swift Swim Assault Vest **Ludicolo** (taken from Tierno), **Mega Blastoise** ace (Rain cleanup cannon).

---

## 6. Main Characters (`[49:10–56:28]`), Team Flare (`[56:28–1:05:46]`) & Champion Diantha (`[1:05:46–1:16:47]`)

### Main Characters & Rivals
- **Shauna (`[50:22]`):** "Making memories" reframed as **fear of change** (preservation theme); learns change can be good (justifies traveling abroad); gains **Sylveon**.
- **Tierno (`[51:05]`):** Loves dancing from day 1 while his Pokémon love battling; learns compromise/teamwork; final team all know dance moves (loses Ludicolo to Siebold).
- **Trevor (`[51:55]`):** Pokédex checks now genuinely hard to beat; gains courage at Abomasnow event and accepts not knowing everything (contrasts Lysandre); team of ultra-rare mons including childhood **Vespiquen**.
- **Route 19 Bridge Pacing (`[52:55]`):** Shauna & Tierno fought **back-to-back**, single heal before Trevor.
- **Calem / Serena (`[53:18]`):** Appears early in Sycamore's Lab; self-doubt persists until **Victory Road**, where they realize **bonds > will to win** and their **Absol Mega Evolves mid-climax**. Among the hardest fights: Absol from Tower of Mastery on, gender-matched **Meowstic**, added **Klefki** for a full 6-mon team.
- **Professor Sycamore (`[55:28]`):** Secretly still yearns to unlock Mega Evolution; debates **bond vs. will** with Lysandre; post-Flare battle sees him **Mega Evolve Garchomp for the first time** (Sinnoh/Rowan + anime nod).
- **AZ (`[1:04:10]`, `[1:16:50]`):** Ultimate Weapon cutscene kept untouched; post-Champion battle stays super high-level (3,000 yrs old) yet easier than Diantha; **harder Geosenge rematch** reunited with **Eternal Flower Floette**.

### Team Flare & *Legends: Z-A* Tie-Ins
- **Humanized Lysandre (`[58:30–1:01:15]`):** Evil music removed from Lab intro; speaks warmly/sympathetically about preserving beauty; debates Mega Evolution (will vs. bond) with Sycamore.
- **NEW Friendly Lysandre Battle (Lysandre Café, post-Mega Ring) (`[59:27]`):** Title **Visionary**; team mirrors dual personality: **Tailwind Murkrow** (ambitious businessman), **Aurorus** (beauty; Diantha parallel), **Florges** (beauty; AZ tie), **Pyroar** (pride), **Shiny Red Gyarados** (hard work + hidden rage).
- **Recontextualized Thefts & Genuine Twist (`[1:00:25–1:01:15]`):** Fossils, Power Plant, Poké Balls all tied to Lysandre viewing humanity as wasteful; post-Gym 7 reveal rewritten with genuine regret so it lands as a real twist.
- **Café Entry — *Legends: Z-A* Cameo (`[1:01:15]`):** Battle rookie servers **Grisham & Griselle** before entering Lysandre Labs.
- **All 5 Scientists Rewritten + Given Megas (`[1:01:28–1:04:55]`):** Lore justification: Mega Rings come from Xerneas/Yveltal fragments Team Flare controls. After beating Lab Lysandre (fully evolved team), he tells you to ask each Scientist why they joined:
  1. **Aliana (`Mega Scizor`):** Cult-like devotee believing cheap energy breeds waste.
  2. **Bryony (`Mega Banette`):** Calculating triage mindset over finite resources. *(Fought **back-to-back with Celosia with NO healing** — optional, among hardest fights in game.)*
  3. **Celosia (`Mega Aerodactyl`):** Fatalistic view of Kalos's unfairness, seizing the role Lysandre offered.
  4. **Mable (`Mega Medicham`):** Most redeemable motive (saving Pokémon habitats from human destruction — flows directly into her **Professor Mable** redemption in *Legends: Z-A*).
  5. **Xerosic (`Mega Charizard X`):** Purely evil amoral researcher funded by Lysandre. The **Red/Blue button choice** is explicitly tied into the story's **"illusion of choice"** theme.

### Champion Diantha — Ground-Up Story & Battle Rebuild (`[1:05:46–1:16:47]`)
- **Story Rewrite (`[1:05:47–1:11:46]`):** Rebuilt from scratch as **Lysandre's ideological foil**. Café & Coumarine scenes use her acting career as a metaphor (embracing growth/new roles vs. freezing beauty). **Brand-new Team Flare HQ climax:** Player arrives to find **Diantha has already defeated Lysandre**, who forces an impossible trolley-problem choice between **both** box-art legendaries powering the weapon. Rejecting his cynicism via **teamwork**, Diantha sends you & Serena left for one legendary while she goes right to stop the other. Lysandre then fights you with a **changed, angrier team** (ditching his "beautiful" mons like Aurorus) and **Mega Red Gyarados** trying to fuel the weapon via Mega energy, ultimately refusing to accept failure and letting the collapsing weapon judge him—setting up his ***Legends: Z-A*** arc.
- **Champion Diantha's Overhauled Team (Only 1 Roster Swap — `Aurorus → Diancie`) (`[1:11:46–1:16:46]`):**
  1. **Hawlucha (Lead — Korrina extension):** **Focus Sash + Unburden + Swords Dance** (punishes blind OHKO attempts by doubling Speed & Attack; routinely sweeps blind playtesters).
  2. **Goodra:** **Assault Vest + Gooey** (forces physical contact that drops attacker's Speed; mixed Draco Meteor, Sludge Wave, Power Whip, Earthquake).
  3. **Gourgeist (Super/Strongest form):** **Heatproof + Leftovers** (Will-O-Wisp, Leech Seed, Phantom Force stall).
  4. **Tyrantrum:** **Rock Head + Life Orb** (Dragon Dance, Dragon Claw, Earthquake, recoil-free 150 BP **Head Smash**).
  5. **Diancie (NEW — replaces Aurorus, given to Lysandre to discard):** **"Diamond in the rough" Fairy/Rock mirror** — 150 Def/Sp.Def, **Magic Bounce**, **Weakness Policy**, **Rock Polish**, Diamond Storm, Moonblast, Psychic. *(Creator's #1 favorite change in the hack, compared to Lance's Zapdos.)*
  6. **Mega Gardevoir (Ace):** **Pixilate Hyper Voice**, Psychic, Thunderbolt, Focus Blast.

---

## 7. Postgame Overhaul (`[1:16:47–1:21:55]`)

- **AZ & Mega Stones:** AZ post-Champion fight + harder Geosenge **Eternal Flower Floette** rematch; Shauna **Torchic + Blazikenite** trade; remaining stones split across **Battle Maison** (2nd Mewtwonite, Lati stones) and **Lumiose Stone Emporium** (other Kanto stones).
- **Friend Safari Rework (721 Dex):** All Friend Safaris **unlocked by default** (eliminates tedious 3DS friend-code system) + **unlockable sub-legendary Safaris** + **Poké Ball & Fancy/Safari Vivillon** Safari.
- **Looker Quests, Legendaries & Mythicals:** Looker fights made harder (story already good) → unlocks **opposite box-art legendary** static encounter; other box arts have custom unlock requirements & static models; **Legendary Birds** roam one at a time; **Anistar Sundial** repurposed for **Hoopa-portal static Mythicals**; **Diantha Diancie trade**; unique quests/puzzles for **Hoopa** & **Volcanion**; **Mew** as 721 National Dex completion reward.
- **True Gym Leader & Elite Four Rematches:** All 8 Gym Leaders & 4 E4 receive full postgame rematches with **National Dex** upgrades in a mix of **Singles & Doubles** (recommended first postgame step for EXP).
- **Battle Chateau Overhaul (`[1:19:02–1:20:30]`):** Fixed **Writs bug** (previously wiped custom learnsets); matches opponents closer to your rank; boosted rank points on high-tier trainers; tiered gating keeps pre-E4 grinding accessible while upgrading pre-E4 Gym fights (no more 2-mon jokes). **Postgame Chateau** features **separate, completely unique legendary/advanced-strategy rematches** for Gym Leaders, E4, and Diantha + **dev & playtester cameos** at top tiers + secret **Weebra, Craig, and SmithPlays ("Tourist" class — self-aware nod to feeling like a tourist in XY)** fights unlocked after max rank + Looker quest.
- **Battle Maison & Super Maison Overhaul (Arrow) (`[1:20:30–1:21:55]`):** Regular Chatelaines upgraded (no longer a free walk); **Super Maison** sets revamped for wider variety & less RNG, tailored Singles/Doubles/Triples utility sets, **Mega Evolutions added to enemy pool**, **every Mythical except Deoxys, Darkrai, and Arceus added**, and **Super Chatelaines** rebuilt into absolute "demons."
