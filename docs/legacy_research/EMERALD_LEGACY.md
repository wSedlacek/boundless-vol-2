# Pokémon Emerald Legacy — Exhaustive Research Catalog

> **Source Transcript (Read in Full):**
> - Main Release (`2024-12-12`, `1:07:05`): [I Made the PERFECT Pokémon Emerald Romhack!](https://www.youtube.com/watch?v=jUHGejDvuNM) — timestamps `[MM:SS]` or `[H:MM:SS]`

---

## 1. Stated Project Goals, Design Philosophy & Preservation Rules

| Principle / Rule / Anti-Goal | Details & Creator Reasoning | Timestamps |
|---|---|---|
| **Optimize Emerald While Preserving Vanilla Gen 3 Feel** | 5,000+ team hours over ~1.5 years on `pokeemerald`; optimize everything possible while keeping it feeling like an authentic mainline Gen 3 game rather than an unrecognizable modern fangame. | `[0:00]`, `[24:09]`, `[1:04:53]` |
| **No Reusable TMs (Anti-Goal)** | TMs stay single-use to preserve midgame scarcity/strategy; solved via progressive late-game & Frontier TM shops. | `[3:55]` |
| **No Full Physical/Special Split — Only Dark/Ghost Flip** | Keeps Gen 3 type-based split except **Dark → Physical** and **Ghost → Special** (matching Crystal/Yellow Legacy). | `[22:50]` |
| **Zero Pokémon Retyping & No Fairy Type (Anti-Goal)** | Explicitly "out of line for the course of this ROM hack to change a Pokémon's type" (e.g., keeping Masquerain Bug/Flying rather than Bug/Water; Mawile stays pure Steel). | `[27:29]`, `[38:45]` |
| **Celebrate Hoenn Dex — National Dex Locked to Postgame** | All 386 catchable, with National Dex strictly postgame except **exactly 5 surgical additions** (Ponyta, Houndoom, Sneasel, Swinub/Piloswine, Murkrow) fixing severe Fire/Ice/Dark type holes without Kanto overexposure (explicitly rejected Jynx, Gengar, Misdreavus, Gyarados on Drake). | `[0:50]`, `[7:47]`, `[9:28]` |
| **Preserve Species Identity & Starter Evo Levels** | Never alter starter evolution levels; rarely lower evolution levels (only worst late-bloomers); lift weak Pokémon without erasing identity or making everything top-tier. | `[18:21]`, `[20:51]`, `[23:50]` |
| **Eliminate Late-Game Water Saturation & Restore Steven** | Restoring Steven as Champion (and moving Wallace to Gym 8 + Postgame Title Defense) fixes Emerald's repetitive Ocean → Aqua → Juan → Glacia → Wallace Water fatigue and ties Steven/Wallace into the Earth-vs-Water story theme. | `[27:29]`, `[45:02–47:34]`, `[1:00:37]` |
| **Preserve Classic Design Spice & Glitch Heritage** | Keeps iconic spice (Sheer Cold Walrein, Double Team Kingdra, Feebas hunting untouched, Frontier Brains' themes) and deliberately preserves Seedot/Plusle trades at the Battle Frontier for Pomeg/Glitzer Popping glitch runners. | `[10:19]`, `[11:14]`, `[27:29]`, `[42:35]`, `[50:10]`, `[56:13]` |
| **Keep Contests Untouched Directly — Fix Everything Adjacent** | Leaves core Contest gameplay untouched while overhauling berries, growth speed, smoothness, Sheen Cap, and Blend Master. | `[50:10]`, `[52:34]` |
| **Fair Parity + Optional Hard / Hardcore Modes** | Normal mode preserves vanilla Switch/items/no-cap play; major trainers lose healing items; Hard & Hardcore layer clean challenge rules on top without forcing them on casual players. | `[4:58–6:40]` |

---

## 2. Quality of Life, Engine & Mechanics (`[0:48–7:46]`)

### Pokédex, Summary & Battle UI
- **Revamped Utility Pokédex (`[0:50]`):** Displays every Pokémon's level-up learnset, TM/HM/Egg moves, evolution level/method, catch locations, and base stats.
- **Nature Color Coding + IV/EV Viewer (`[0:50–1:26]`):** Red/blue nature stat highlights; press **A** on summary screen to toggle IVs, press **A** again to toggle EVs.
- **In-Battle Move Description Submenu (`[1:26]`):** Press **Start** during battle to inspect move effects/power/accuracy.

### HMs, Dungeons & Traversal
- **Unlearn HMs Anytime (`[1:26]`):** Overwrite HM moves freely without Move Deleter.
- **Permanent Cut Trees & Rock Smash Rocks (`[1:26]`):** Cleared Cut trees and smashable rocks north of Mauville stay gone permanently.
- **Removed Mandatory Rock Smash in Seafloor Cavern & Victory Road (`[1:26]`):** Progression-blocking rocks removed (optional shortcut/item rocks kept).
- **Pre-Lit Victory Road (`[1:26–2:17]`):** Darkness atmosphere kept, but Flash-mandatory sections pre-lit by a Cooltrainer.
- **Massively Expanded HM Learnsets (`[2:17]`):** Broadly expanded wherever loosely justified — e.g., **Mantine/Linoone** learns Waterfall, **Tentacruel** learns **Flash** ("two jelly things on its head"), **Gyarados** learns **Fly** (already learns Bounce → "ultimate HM companion").
- **Running Indoors (`[2:17]`):** Running Shoes work inside buildings.
- **Postgame Dual-Mode Bike (`[3:06]`):** Rydel upgrades your bike postgame to toggle between Mach and Acro Bike anywhere.
- **Optional Backtracking Fast Travel (`[2:17–3:06]`):** Optional fast-travel prompts: (1) after first Meteor Falls event → Fallarbor Town; (2) after beating Flannery → Petalburg City; (3) after beating Norman & getting Surf → Mauville City.

### Pacing, Bag, Clock, PokéNav & Economy
- **Global Speedups (`[2:17–3:06]`):** Fast save, faster text, fast Poké Center heal, faster egg hatching, fast Surf (hold **B**), faster battle pace mod (press A/B to advance battle text; shorter faint-cry delay), streamlined 1-round fishing (no multi-dot "... ...").
- **Pacifidlog Anti-Softlock NPC (`[3:06]`):** Fishing NPC in Pacifidlog Town hands out Old Rod and/or Poké Balls ("Sorry, Pikasprey").
- **Bag, Berry & Clock QoL (`[3:06–3:55]`):** Repeated field Potion usage without exiting; unusable Key Items hide Use/Register; Berry Bag default option moved off "Check"; faster berry growth + minimal plant/pick text; full-bag pickups auto-send to PC; editable in-game clock (**Start** on clock screen); shortened PokéNav registration text & **skippable Rustboro Match Call tutorial**.
- **Marts, Repels, Shards & TMs (`[3:55]`):** More Shards across Hoenn for evolution stones; **Ethers buyable in Fallarbor**; upgraded marts & cheaper items; **`$10` Repels** + Repel reuse prompt; single-use TMs progressively buyable — **Lilycove Dept.** adds **Solar Beam**, **Sootopolis** sells low-tier TMs, **Ever Grande** sells sought-after TMs, **Battle Frontier** sells top-tier TMs (e.g., **Earthquake**); free **Flamethrower TM pickup** added to **Magma Hideout**.
- **Berry Shops & Pinch Berry Buff (`[3:55–4:58]`):** **Pretty Petal Flower Shop** sells Oran, Pecha, Cheri, Rawst, Aspear, Leppa, Persim, Chesto (+ **Sitrus & Lum** after Norman); **Berry Master** always present with expanded stock; **Battle Frontier** sells competitive berries; confusion **Pinch Berries** (Figy/Wiki/Mago/Aguav/Iapapa) buffed **1/8 → 1/4 max HP**.

### Difficulty Modes & Hall of Fame (`[4:58–6:40]`)
- **Normal:** Classic mechanics (Switch/Set, battle items, no caps) + all Emerald Legacy upgrades.
- **Hard Mode:** Forces **Set** mode, bans **bag items in battle** (parity with major trainers, who lost healing items), enforces **strict next-Gym-ace level caps**.
- **Hardcore Mode:** All Hard Mode rules **plus Fire Emblem (GBA)-style permadeath** (fainted mons cannot be revived; soft-resetting allowed; whiting out returns to last save).
- **Hall of Fame Card:** Records which difficulty mode was cleared.

---

## 3. Pokémon Availability, Trades, Evolutions & National Dex (`[7:46–15:51]`)

### The 5 Pre-Postgame Hoenn Dex Additions (`[7:47–9:28]`)
1. **Ponyta** (**Route 110**): Fixes Hoenn's tiny, slow Fire pool (only 5 vanilla lines); brings fast Rapidash.
2. **Houndoom** (**Victory Road**): Added specifically to fix Team Magma/Maxie's diversity without stealing early Hoenn Fire spotlight.
3. **Sneasel** (**Route 113**, ninja route): Patches Hoenn's 3-species Ice drought (Walrein/Glalie/Regice).
4. **Swinub & Piloswine** (**Shoal Cave**): Brings regional Ice options to 4 (+ Castform) without another Water/Ice or Kanto Jynx.
5. **Murkrow** (**just before Lilycove**): Fixes Dark teams (Sidney, Magma) getting solo-swept by Fighting types.

### Updated In-Game Trades & Contest Gifts (`[7:47]`, `[8:45]`, `[10:19–11:14]`)
- **Rustboro Trade:** **Shroomish → Numel** (early Fire access).
- **Mauville Trade:** **Whismur → Snorunt** (early Ice access so Glalie has a playthrough niche).
- **Fortree Trade:** **Kecleon → Loudred** (easier Exploud + gives Kecleon story beat payoff).
- **Pacifidlog Trade:** **Relicanth → Bagon** (replaces terrible vanilla Bagon→Horsea trade).
- **Battle Frontier (Glitch Preservation):** Original **Seedot** & **Plusle** trades moved here intact for corruption-glitch runners.
- **Master Rank Contest Prizes:** Cute = **Delcatty**, Smart = **Gardevoir**, Tough = **Aggron**, Cool = **Slaking**, Beauty = **Milotic** (clean alternative to unchanged Feebas hunting).

### Key Wild, Fishing, Fossil & Level Curve Upgrades (`[11:14–12:40]`)
- **Route 103:** Seedot, Surskit. **Route 106:** Horsea (Old Rod). **Route 109:** Corphish (fishing). **Slateport:** Corsola (Old Rod).
- **Route 110:** Ponyta; boosted Plusle & Minun rates. **Route 112:** Phanpy, Numel, Meditite. **Route 113:** Sneasel.
- **Route 114:** 5% Zangoose. **Route 115:** Stronger, more frequent Zangoose.
- **Route 116:** **Vulpix** (moved from late Mt. Pyre), **Spoink** (replaces Abra, making Granite Cave Abra's debut), **Volbeat**.
- **Rusturf Tunnel:** Geodude, Jigglypuff.
- **Granite Cave:** Sableye → Rock Smash; Nosepass → normal walking; **Beldum** added in Steven's room at **1%** (keeps catch rate 3 since Metang is top-tier).
- **Route 117:** Boosted Volbeat & Illumise. **Route 118:** Staryu (Good Rod). **Route 111 Desert:** 2% Cacturne flavor add.
- **Fossils:** Revive at **Level 30**.
- **Meteor Falls:** Major upgrade — **Bagon, Lunatone, Solrock, Mawile**. **Mt. Pyre:** Frequent Duskull & Shuppet.
- **Global & Ocean Wild Levels:** Raised throughout to cut late-game grinding; Lv 5–10 ocean Wingulls purged; Routes 130+ feature stronger high-level wilds.

### Simplified Evolutions & Evo Item Locations (`[12:40–13:31]`)
- **Trade Evos → Level-Up:** Alakazam & Gengar @ **Lv 42**; Golem & Machamp @ **Lv 38**.
- **Held-Item Trade Evos → Direct Item Use:** Slowking, Steelix, Politoed, Kingdra, Scizor, Porygon2, Huntail, Gorebyss evolve by using their item directly.
- **Hitmontop:** Evolves via **Brick Piece** (reward from **Brawly's 1st postgame rematch**).
- **New Evo Stone/Item Locations:** **Sun Stone** in Meteor Falls; **Water Stone** north of top pond in Petalburg (so Ludicolo evolves alongside Shiftry instead of post-Gym 7); postgame Mauville sells Sun/Moon Stones; **Metal Coat** at Battle Frontier shop; **2nd Deep Sea item** from Captain Stern; postgame Gym rematch item gifts (**Roxanne** Old Amber, **Brawly** Brick Piece, **Wattson** Up-Grade, **Tate & Liza** King's Rock, **Juan** Dragon Scale).

### Postgame 386 Dex, Starters & Legendaries (`[13:31–15:19]`)
- **Altering Cave Restored:** Cycles through all cut encounter groups on entry after **Jirachi events**.
- **Postgame Routes:** 1–2 National Dex additions per route.
- **Special Gifts/Fossils:** **Eevee** (Trick House), **Porygon** (Mauville Game Corner), **Helix Fossil** (Route 124), **Dome Fossil** (Route 127), **Snorlax** (Trainer Hill Expert).
- **Starters:** **Johto Starters** re-obtainable on each E4 clear; other **2 Hoenn Starters** via Brendan/May breeding/trading quest; **Kanto Starters** via custom Craig quests (**Squirtle** = Heart Scales, **Charmander** = Red/Yellow/Blue Flutes, **Bulbasaur** = hidden Kecleons).
- **All Legendaries & Event Tickets:** Every legendary/mythical and Event Island included (locations kept secret for launch Easter egg hunt).

---

## 4. Moves, Weather & Species Balancing (`[15:51–24:09]` + Boss Notes)

### Mechanics & Weather (`[21:48]`, `[22:50]`, `[41:35]`)
- **Dark → Physical, Ghost → Special.**
- **Sandstorm (Gen 4 buff):** **+50% Sp. Def** to Rock-types.
- **Hail (Gen 9 Snow buff):** **+50% Defense** to Ice-types + **100% accurate Blizzard**.

### Move Changes (`[15:51–19:57]`, `[26:54]`, `[39:39]`)
- **PP Normalization:** Ice Beam & Psychic raised to **15 PP** (matching Thunderbolt); **Giga Drain** buffed to **15 PP & +15 BP (75 BP)**; **Recovery moves** lowered to **5 PP**.
- **Power & Accuracy Buffs:** Outclassed 100-BP moves (e.g., **Iron Tail**) → **≥90% acc**; **Signal Beam** → **85 BP**; **High Jump Kick** → **120 BP**; **Sky Attack** → **120 BP, 1-turn**; **Dynamic Punch & Zap Cannon** → **70% acc**; **Absorb** → **30 BP**.
- **HMs:** **Cut** → **Bug**; **Fly** → **100% acc**; **Dive** → **80 BP**; **Waterfall** → higher flinch chance; **Flash** intentionally unbuffed.
- **Starter Signature Moves:** **Blaze Kick** → **100% acc, 20% burn, 20% flinch**; **Sky Uppercut** → **+5% acc (95%)**; **Leaf Blade** → **50% chance to apply Focus Energy** (stacks with high crit → ~50% crit rate); **Muddy Water** → **50% chance to lower opponent's Speed** (synergizes with Mud Shot).
- **Anti-Cheese Tweak:** **Protect / Detect** moved to Level 1 relearn on a few Pokémon so cheesing Norman's Slaking requires effort.

### Species Stat, Ability, Evolution & Learnset Changes
- **Torchic Line (`[16:29–18:21]`):** Torchic **Peck @ Lv 6** (was 16); Combusken **Fire Punch @ Lv 23** (fixes Fire gap); Blaziken **Blaze Kick @ 36**, **Sky Uppercut @ 42**, **+5 Speed** (first Legacy starter stat buff; closes 5-BST gap with Swampert).
- **Treecko Line (`[18:21–19:19]`):** Treecko keeps 30 BP Absorb; Grovyle learns **Razor Leaf** on evo (foreshadows Leaf Blade, fixes Lv 29 drought); Sceptile **Leaf Blade @ 36**, **+5 Sp. Atk** (matches Swampert BST; rescues Gen 3's weakest starter).
- **Mudkip Line (`[19:57]`):** No nerfs (enemies get Grass coverage instead); **Bubble Beam @ Lv 21**, reworked **Muddy Water @ Lv 36**.
- **Trapinch Line (`[19:57–21:48]`):** Evos lowered **Trapinch → Lv 32**, **Vibrava → Lv 42**; **Vibrava +10 all stats** (was 350 BST); **Flygon +10 Sp. Atk** + natural **Dragon Claw, Earthquake, Signal Beam**.
- **Aron Line (`[21:48]`):** Aron evolves @ **Lv 28**; actually learns Rock moves via level-up; huge Sandstorm Sp. Def winner.
- **Snorunt Line (`[8:45]`, `[41:35]`):** Snorunt evolves @ **Lv 36**, **+10 all stats**; **Glalie +5 all stats**.
- **Seedot / Lotad / Whiscash / Rapidash / Cacturne (`[22:50]`):** **Shiftry** gets actual Grass level-up moves + Physical Dark; **Ludicolo** gets real Grass/Water moves + early Petalburg Water Stone; **Whiscash** upgraded learnset; **Rapidash** keeps Legacy Speed + kicking moves; **Cacturne** full stat rework to carve unique identity from Shiftry.
- **Magcargo & Camerupt (`[25:57–26:54]`):** Slugma evo lowered; **Magma Armor redesigned exclusively for Magcargo** to grant heavy **Water resistance** (vaporizes water on contact); **Camerupt** switched to **Flame Body**.
- **Other Buffs Highlighted:** **Sableye & Mawile** (noteworthy stat + learnset upgrades) `[23:50]`; **Plusle** (sweeper build + **Magical Leaf** egg move) `[25:57]`; **Tropius** ("insane stat boost" + **Thick Fat**) `[26:54]`; **Absol** (**+20 Speed → 95** + Physical Dark) `[39:39]`; **Banette** (**+Sp. Atk** for mixed Ghost/Physical kit) `[40:37]`; **Murkrow** (Legacy buffs + 1-turn Sky Attack) `[39:39]`.

---

## 5. Gym Leaders & Pre-Postgame Optional Rematches (`[24:09–30:31]`)

*(Major trainers lose healing items `[4:58]`; from ~Gym 8 onward, enemy Pokémon have perfect IVs `[54:27]`.)*

1. **Roxanne (`[24:09]`):** Replaced two boring Geodudes with Hoenn fossils **Anorith** (Rock/Bug) & **Lileep** (Rock/Grass) + **Nosepass** — forces real matchup thought on Gym 1.
2. **Brawly (`[25:06]`):** **Makuhita** lead + **Breloom** ace (Hariyama too strong for Gym 2; spotlights Breloom). **Dynamic Badge Scaling:** scales up to add **Hariyama** and a **4th mon** if skipped until Badge 3/4.
3. **Wattson (`[25:06–25:57]`):** Cap raised to **Lv 25**; replaced Electrike & Voltorb with **Chinchou** (Water + Icy Wind) & sweeper **Plusle** (**Magical Leaf**) so Marshtomp/Ground can't auto-win.
4. **Flannery (`[25:57–26:54]`):** Added **Vulpix** lead (Sunny Day); Slugma evolved into **Magcargo** (Water-resisting Magma Armor).
5. **Norman (`[26:54]`):** Swapped Spinda → **Girafarig** for consistency; harder to cheese Slaking with Protect.
6. **Winona (`[26:54]`):** Swapped Swablu → **Swellow**, real movesets across team, hugely buffed **Thick Fat Tropius**.
7. **Tate & Liza (`[26:54–27:29]`):** Upgraded movesets + added **Chimecho** (levitating healer) & **Medicham** (destroys Dark counters).
8. **Wallace — Gym 8 (`[27:29–28:24]`):** Returns as Sootopolis Leader (blending Juan & Champion Wallace): **Milotic ace** (Dive, Toxic, Leftovers — evokes Juan's Kingdra energy), **Tentacruel, Whiscash, Masquerain** (beauty theme, evolves from Surskit, Intimidate + Ground immunity + Grass/Gardevoir check), plus **Ludicolo** (with Double Team option).

### Optional Mid-Story Double-Battle Gym Rematches (`[28:24–30:31]`, `[52:34]`)
- Moved **1 of each Leader's 4 Double rematches** into the main story (except Gym 8) as optional XP & Double Battle variety (subtle PokéNav dot, except **Norman**, who calls you after Badge 8 for a **6-mon Double Battle**):
  - **Roxanne** (after Wattson — 4 mons, Lv 26, adds Corsola & Rock partner), **Brawly** (after Flannery — Badge 4 team), **Wattson** (after New Mauville), **Flannery** (after Magma Hideout), **Winona & Tate & Liza** (after Victory Road Wally), **Norman** (after Badge 8).

---

## 6. Evil Teams (`[30:31–35:13]`) & Rivals (`[35:13–39:37]`)

### Team Magma & Team Aqua Overhaul
- **Grunts (`[30:32]`):** Petalburg Woods Aqua grunt gains **Carvanha** (establishes Water identity early); Mt. Chimney onward grunts use diverse teams instead of endless Zubat/Poochyena/Numel.
- **Mt. Chimney (`[30:32]`):** **Tabitha** (Cacnea, Lairon, Zangoose); **Maxie** (Mightyena, Golbat, Nuzleaf, Camerupt).
- **Magma Hideout (`[30:32–31:11]`):** **Courtney returns** (Murkrow, Roselia, Claydol, Ninetales); **Tabitha** (Crobat, Lairon, Cacturne, Zangoose); **Maxie** (Shiftry, Aggron, Crobat, Camerupt, **Houndoom** — Smith's favorite trainer add).
- **Mossdeep Space Center Rewrite (`[31:11–32:07]`):** Maxie's motive rewritten around the real-world **Isahaya Bay land reclamation** parallel (farmland for society); no longer tries to blow up Mt. Chimney. Instead, knowing Groudon is loose and waking Kyogre too will destroy the continents, he hijacks Space Center **satellites to track Archie**. Fights: **Courtney** + **Maxie & Tabitha Double Battle** (Houndoom+Crobat → Shiftry+Aggron → Camerupt+Zangoose).
- **Weather Institute (`[32:07]`):** **Shelly** (Mightyena, Shiftry, **Gorebyss**).
- **Mt. Pyre — New Act 2 Climax (`[32:07–33:59]`):** Magma & Aqua actively clash; Maxie & Archie debate ideals before Maxie escapes. Adds a brand-new **Archie & Matt Double Battle** (balancing boss count with Magma: **Wailord, Electrode, Crobat, Crawdaunt, Sharpedo, Huntail**).
- **Aqua Hideout & Seafloor Cavern (`[32:07]`, `[33:59]`):** **Matt** (Electrode, Crawdaunt, **Machamp**, Huntail); **Shelly** (adds **Castform**, implied stolen from Weather Institute); **Archie finale** (playtester favorite: **Mightyena, Wailord, Machamp, Crobat, Sharpedo**).
- **Climax Dialogue & Postgame Rematches (`[33:59–35:13]`):** Wallace knows Sky Pillar from **studying cave drawings** (instead of asking a child); Maxie & Archie explicitly acknowledge almost ending the world and get **postgame rematches** near their dungeons completing their arcs around balance.

### Rivals — Brendan/May & Wally
- **Brendan / May (`[35:15–37:59]`):** Team reflects growing focus on rare species/research (**Spoink** 2nd fight → 2nd elemental mon Route 110 → **Kecleon** post-Weather Inst. before Devon Scope → **Donphan/Pinsir/Heracross** at Lilycove). **New scene leaving Sootopolis after Badge 8:** admits battling isn't their passion and announces becoming a **Pokémon Professor** like Dad; later runs postgame starter quests.
- **Wally (`[36:09]`, `[37:05–39:37]`):**
  - **New pre-Norman battle** (bridges the huge Mauville→Victory Road gap + XP).
  - **Victory Road:** Adds **Azumarill** (6th mon) to buffed Delcatty/Altaria/Magneton/Roselia/Gardevoir + **custom Wally battle theme** (ORAS arrangement).
  - **4 Postgame Double Rematches:** Rematches 1–2 add **Minun & Mawile**; Rematch 3 leads **Altaria + Meganium** + White Herb Rapidash + Silk Scarf Granbull; Rematch 4 leads **Toxic + Follow Me Clefable + Choice Band Guts Facade Swellow** + Azumarill, Altaria, Gardevoir, SD/Grass Whistle Meganium.

---

## 7. Elite Four & Champion Steven (`[39:37–47:34]`)

1. **Sidney (`[39:39]`):** **Mightyena lead** (Intimidate + Super Fang), **Murkrow** (replaces Cacturne; stops Blaziken sweeps w/ 1-turn Sky Attack), **Shiftry, Crawdaunt, Absol ace** (95 Speed + Physical Dark).
2. **Phoebe — Spirit/Mystic (`[40:37–41:35]`):** **Sableye lead** (no weaknesses; Shedinja rejected as AI-exploitable), **Banette** (mixed attacker: Revenge, Thunderbolt, Destiny Bond), **Dusclops**, **Ninetales** (White Herb Overheat, Will-O-Wisp, Shadow Ball, Confuse Ray), **Medicham**. Rejected Gengar (overused) & Misdreavus (crowded mono-Ghost).
3. **Glacia — Ice/Hail (`[41:35–43:31]`):** **Glalie lead** (+5 stats + Snow-buffed Hail), **Sneasel** (Scope Lens, SD, Slash), **Piloswine** (Resto-Chesto), **Castform** (Hail form — replaces duplicates), **Walrein ace** (Leftovers + keeps iconic **Sheer Cold**).
4. **Drake (`[43:31–45:02]`):** **Flygon lead** (hyper-aggressive disruptor), **Altaria** (Dragon Dance), **Kingdra** (RestTalk), **Huntail** (replaces setup-fodder Shelgon; serpentine without cliché Gyarados), **Salamence ace**.
5. **Champion Steven (`[45:02–47:34]`):** Exact Ruby/Sapphire roster with ruthless sets: **Skarmory lead** (Toxic + Whirlwind anti-setup), **Claydol** (Quick Claw, Light Screen, Psychic, EQ, Explosion), **Aggron** (Salac Berry + Thunder Wave), **Armaldo** (Choice Band Twineedle/Iron Tail/Rock Blast/Facade), **Cradily** (Leftovers Curse/Leech Seed/Recover/AncientPower), **Metagross ace** (Lum Berry + Agility).

---

## 8. Postgame Overhaul (`[47:34–1:02:02]`)

### Trainer Hill (`[47:34–48:37]`)
- Populated with **Emerald Legacy playtesters**; Expert Course culminates in **Craig, Weebro, and SmithPlays** + rewards **Snorlax** (any clear time).
- Revamped repeatable prizes (evo stones) + final rewards: Normal = **Rare Candy**, Variety = **PP Max**, Unique = **Sacred Ash**, Expert = **Master Ball**.

### Battle Frontier (Led by Arrow) (`[48:37–50:10]`)
- **Battle Factory:** Expanded rental diversity & strong late-game sets; cut **>50% of BrightPowder, Double Team, and OHKO cheese**; replaced random AI in Rounds 1–4 with ramping smart AI (harder, vastly fairer).
- **Doubles Symbols Added:** Frontier Brains & Symbols now earnable in **Double Battle** formats.
- **Brains & Legality:** Upgraded all Brains while preserving spice; **complete overhaul of Greta** (poor vanilla Battle Arena team); **Jirachi, Celebi, Mew, Deoxys-Speed, and Deoxys-Defense** now legal.

### Berry, Pokéblock & Contest-Adjacent Overhaul (Led by Iizona) (`[50:10–52:34]`)
- Growth times cut (**≤1.5 days**); lower smoothness; **Sheen Cap removed** and replaced with diminishing returns (minimum +1 per Pokéblock, so one mon can max all 5 contest stats).
- **Blend Master** always present postgame & upgrades matched berries instead of downgrading; **Berry Master's garden** grows all **6 EV-reducing berries** (+ 1 tree of each in the overworld); **Berry Master's wife** gives berries without passwords (best locked post-E4); **Kiri** gives **all 5 pinch berries**.

### 3-Tier Postgame Double-Battle Gym Rematches (`[52:34–57:50]`)
- **Tier 1 (Post-Champion):** Cap **Lv 55**. **Tier 2 (Silver Frontier Symbol):** Cap **Lv 60**. **Tier 3 (All Tier 2 cleared):** Cap **Lv 65**, **perfect IVs + maxed competitive EVs** (BDSP-style).
- **Roxanne 3–5:** Relicanth/Armaldo → Quick Claw permanent-Sand **Tyranitar** + Aerodactyl → Choice Band Tyranitar + Leftovers Flygon.
- **Brawly 3–5:** Hitmonchan/Breloom + Poliwrath/Primeape/Hariyama → Salac Belly Drum Poliwrath + Overheat Magmar → Breloom/Hitmontop + **Blaziken & Heracross**.
- **Wattson 3–5:** Surf Raichu/Lanturn/Jolteon/Electabuzz/Manectric → Plusle/Minun + Porygon2 → Rain Dance Raichu/Lanturn + Electabuzz.
- **Flannery 3–5 (6-mon teams start):** Adds Charizard/Bellossom/Magmar → Charizard+Camerupt lead → **Arcanine, Blaziken, Typhlosion**, Torkoal, Magcargo, Shiftry.
- **Norman 3–5:** Johto-heavy Normal rosters → **Norman 5 masterpiece:** Leftovers mixed **Slaking + Quick Claw Skill Swap Blissey** (removes Truant!), Tauros, Belly Drum/Sub/Spore/Baton Pass **Smeargle**, Curse Resto-Chesto **Snorlax**, Choice Band **Zangoose**.
- **Winona 3–5:** Xatu/Masquerain/Murkrow/Pidgeot/Mantine/Altaria → Crobat+Skarmory + Dragonite → Dragonite + **Yanma** + **Charizard**.
- **Tate & Liza 3–5:** Medicham/Claydol/Gardevoir/Exeggutor/twins → Resto-Chesto Slowking + CM Slowbro → **Skill Swap Claydol + Umbreon**, Espeon, Lunatone/Solrock, **Metagross ace** (fusion of 2 Metang / 4 Beldum).
- **Juan 1–3 (Replaces Wallace in Postgame Sootopolis):** Huntail+Gorebyss lead, Quagsire, Walrein, Ludicolo, Resto-Chesto Double Team **Kingdra** → Mantine+Whiscash, Crawdaunt, Azumarill, Lanturn → Whirlpool Perish Song **Politoed** + Water Castform, **Blastoise**, full-troll Resto-Chesto Double Team + **Octazooka Kingdra**.

### Elite Four Rematches, Wallace Title Defense, Zinnia & Meteor Falls Steven (`[57:50–1:02:02]`)
- **Mixed Singles/Doubles E4 Rematch (Perfect IVs + Max EVs; framed as a warm-up for Wallace's Title Defense):**
  - **Sidney (Doubles, Lv 67+):** Protect/Baton Pass **Ninjask** + Shiftry, Dark elemental trio (**Sharpedo & Houndoom**), Endure/Flail Salac **Zangoose**, Choice Band **Absol** (Lv 69).
  - **Phoebe (Doubles):** **Misdreavus** + **Wobbuffet** lead, Ninetales, Medicham, dual Lv 70 aces (**Gengar & Dusclops**).
  - **Glacia (Singles, avg Lv 72):** Hail Lapras & Piloswine, Glalie, Jynx, Castform, Walrein.
  - **Drake (Singles, Lv 72–75):** Features **1 starter per Gen 1–3 elemental trio** — **Feraligatr** lead, Black Belt Dynamic Punch **Dragonite**, **Charizard**, **Sceptile** (Mega Dragon nod), **Salamence** (Lv 75).
- **Wallace Title Defense (Singles, +20 levels over vanilla Champion = postgame boss tier):** Exact vanilla Champion roster tuned to perfection — Quick Claw Wailord, Salac Tentacruel, Rain Dance throughout, Focus Band Whiscash, Choice Band Gyarados, Leftovers Dive/Recover/Toxic/Light Screen **Milotic**. Post-battle rival dialogue triggers Wallace explaining his **Earth-vs-Water rivalry with Steven**, unifying Ruby/Sapphire/Emerald's themes.
- **Hidden Postgame Bosses:**
  - **Zinnia:** Newly added postgame boss with custom ORAS music arrangement (`versus Zinnia`).
  - **Steven (Meteor Falls):** Same level tier as postgame Wallace; defeating him crowns you strongest trainer in Hoenn and awards a special present.
