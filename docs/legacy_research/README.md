# Pokémon Legacy Series — Complete Research Catalog & Design Synthesis

> Exhaustive, lossless research catalog of **every stated goal, anti-goal, mechanical/balance/encounter/boss/story/postgame change, and creator rationale** documented across all official **Pokémon Legacy** ROM hack release and update videos by **SmithPlays Pokémon** (`@smithplayspokemon`) and the Legacy development team (led technically by **cRz-Shadows / Craig**).
>
> Derived directly from the complete timestamped YouTube release transcripts cached locally in `research/sources/legacy_release_scripts/` (gitignored; see `README.md` there for direct YouTube links and raw scripts).

---

## Additional ROM Hack Research

These independent projects extend the research beyond the Legacy series. Entries are sourced documentary reviews with Boundless-specific proposals, not exhaustive creator transcripts or playtest results.

- [Redux design audit](REDUX_DESIGN_AUDIT.md) reviews the compiled game, progression advice, research findings and remaining playtests.
- [Tracked hacks — full statistics & synthesis report](TRACKED_HACKS_FULL_REPORT.md): cross-hack coverage matrix, milestone synergy composition, BST datapoints, and Boundless design carryovers. Twin JSON: [tracked_hacks_stats.json](tracked_hacks_stats.json). Re-run via `research/analyze_tracked_hacks.py`.
- [Prep-window learnings](PREP_WINDOW_LEARNINGS.md): cited notes on caps + species + evo/Mega + items + moves (Heartfelt Starly/Staraptite case; Boundless Redux vs L1; Discord leads).
- [Boundless prep-window audit (62 milestones)](BOUNDLESS_PREP_WINDOWS.md): generated checklist stubs per Redux milestone; JSON: [boundless_prep_windows.json](boundless_prep_windows.json). Re-run: `python3 research/generate_prep_windows.py`.
- [Prep-window mega, mart & candidate-gate audit](PREP_WINDOW_MEGA_AND_MART_AUDIT.md): Mega Ring vs stones (#2/#7), specialty marts by gym split (#6), curriculum candidate gates (#10), mid-evo loops (#8), TM doc pointers (#5).
- [Boss setup & Cascade White AI proposals](BOSS_SETUP_AND_AI_PROPOSALS.md): setup-density targets, Power Herb / BP / Pursuit / doubles proposals (#26–#28, #33–#34); Challenge vs Normal roster table (#31) — **proposals only**, no trainer JSON edits.
- [Ace rules pass — Unova gyms](ACE_RULES_PASS.md): five-rule signature-ace checklist on `trainers_unova.json` (#30).
- [Battle AI player FAQ](BATTLE_AI_PLAYER_FAQ.md): Cascade White deterministic AI, Battle Scan, Easy/Normal/Challenge rules (no silent AI brain swap).
- [Battle AI design research](BATTLE_AI_DESIGN.md): enemy battle/switch AI philosophies across tracked hacks — **starts with X & Y Legacy** (Y Nouveau Trainer AI, status priority). Source notes: [`research_notes/battle_ai_design/`](../../research_notes/battle_ai_design/). Player FAQ: [BATTLE_AI_PLAYER_FAQ.md](BATTLE_AI_PLAYER_FAQ.md).
- [Boundless prep-window JSON](boundless_prep_windows.json) + [human summary](BOUNDLESS_PREP_WINDOWS.md): milestone cap/prep machine export from Redux specs.
- [Pokémon Unbound](POKEMON_UNBOUND.md): mission tracking, independent settings, HM use, Stat Scanner progression, and battle facilities.
- [Pokémon Heartfelt Gold](HEARTFELT_GOLD.md): native-resolution camera variants, versioned guides, preparation tools, and expanded-item event integration.
- [Unbound and Heartfelt database statistics and case studies](UNBOUND_HEARTFELT_STATS.md): reproducible imports, trainer cohorts, cap windows, six land-route studies, and concrete item placements. See [the research database instructions](../../research/README.md#unbound-and-heartfelt-gold-imports). Charts: [caps](unbound_heartfelt_caps.html), [BB2 comparison](unbound_heartfelt_bb2_comparison.html), [team synergy](unbound_heartfelt_team_synergy.html).
- [Creator and player callouts (tracked ROM hacks)](CREATOR_AND_PLAYER_CALLOUTS.md): creator-priority synthesis of public design commentary on caps, difficulty, QoL, fairness, and pacing for Unbound, Heartfelt Gold, Legacy, Radical Red, and other Boundless comparison hacks (not playtest). Source notes: [`research_notes/ROM hack creator player callouts/`](../../research_notes/ROM%20hack%20creator%20player%20callouts/).
- [Research action backlog (items 1–95)](RESEARCH_ACTION_BACKLOG.md): ranked P0–P3 board from the research TODO mega-list; status tracked against deliverables in this folder and Redux. (**GitHub Issues are disabled** on `bw2-boundless` — this file is the tracker.)
- [Design decision log](DESIGN_DECISION_LOG.md): explicit will-copy / will-not-copy decisions grounded in cross-hack research.
- [Rematch & bonus prep loops](REMATCH_AND_BONUS_PREP.md): Heartfelt bonus windows vs Boundless rematch tiers 64–66 (#9/#93).
- [Inverse & gimmick fights](INVERSE_AND_GIMMICK_FIGHTS.md): Inverse deferred until HUD+AI share type math (#29).
- [BST diff coverage](BST_DIFF_COVERAGE.md): UH/Legacy `bst_old` NULL in research DB (#50).
- [Remaining product proposals](PRODUCT_PROPOSALS_REMAINING.md): mission-log, at-cap planner, dual-build, DexNav, Center NPC, facilities (#55/#58–#60/#66/#68–#70/#92).
- [Callouts refresh cadence](CALLOUTS_REFRESH_CADENCE.md) · [Research prose style](RESEARCH_PROSE_STYLE.md) (#80/#82).
- XY Legacy ↔ Y Nouveau ship delta: [`xy_legacy_y_nouveau_ship_delta.md`](../../research_notes/battle_ai_design/xy_legacy_y_nouveau_ship_delta.md) (#36).
- [Economy status & setup audit](ECONOMY_STATUS_AND_SETUP_AUDIT.md): Lum/Pecha/Power Herb mart timing vs trainer held items.
- [EV & competitive tools timing](EV_AND_COMPETITIVE_TOOLS_TIMING.md): Ability Capsule / BP Power items vs first EV-relevant bosses (#19–#20).
- [Late Unova & early Johto EXP audit](LATE_UNOVA_AND_JOHTO_EXP_AUDIT.md): Layer‑1 74 → Redux 57/62; Johto Edge caps (#3–#4).
- [Law 3 RNG audit](LAW3_RNG_AUDIT.md): trainer-spec BrightPowder/Quick Claw/Double Team scan (#32).
- [Ingest policy — remaining hacks](INGEST_POLICY_REMAINING_HACKS.md): Elite Redux / Emerald Imperium / Cascade W2 stay callouts-only (#46).
- [Item guide honesty](ITEM_GUIDE_HONESTY.md): prefer live Redux/guide data over stale pickups (#23–#24).
- [Cap-toggle safety](CAP_TOGGLE_SAFETY.md): Edge EXP enable paths vs Heartfelt #23 (#17).
- [Validation — Illusion / Choice / switch AI hooks](VALIDATION_AI_HOOKS.md): `src/ai_overhaul.c` inventory (#43).
- [Boss AI checklist — early gyms](BOSS_AI_CHECKLIST_EARLY_GYMS.md): Cheren / Roxie / Elesa / Skyla (#41).
- [Boss dossier AI notes](BOSS_DOSSIER_AI_NOTES.md): how the guide should present AI (#57).
- [Fair fights player note](FAIR_FIGHTS_PLAYER_NOTE.md): why fights feel fair (#95).
- [Field moves audit](FIELD_MOVES_AUDIT.md): HM / relearner vs Unbound (#64).
- [Facility fairness audit](FACILITY_FAIRNESS_AUDIT.md): Subway / PWT Law 3 (#67/#94).
- [Learnsets / evo / trades audit](LEARNSETS_EVO_TRADES_AUDIT.md): signatures, evo smooths, trades (#85–#90).
- Player-facing caps & prep windows: [LEVEL_CAPS_AND_PREP.md](../redux/LEVEL_CAPS_AND_PREP.md) · [AT_CAP_TEAM_STRENGTH.md](../redux/AT_CAP_TEAM_STRENGTH.md) · [CAP_EXP_SOFT_VS_HARD.md](../redux/CAP_EXP_SOFT_VS_HARD.md) · [STAT_VIEWER_BY_MODE.md](../redux/STAT_VIEWER_BY_MODE.md) · [GYM_GUIDE_TIPS_PROPOSAL.md](../redux/GYM_GUIDE_TIPS_PROPOSAL.md).
- Difficulty mode copy (draft): [DIFFICULTY_MODE_COPY.md](../redux/DIFFICULTY_MODE_COPY.md) · Cap UX proposals: [CAP_UX_PROPOSALS.md](../redux/CAP_UX_PROPOSALS.md).

## Navigation — Per-Project Exhaustive Catalogs

| # | Project | Generation | Release Date | Scope / Effort | Exhaustive Catalog |
|---|---|---|---:|---|---|
| 1 | **Pokémon Crystal Legacy** *(v1.0 + v1.1–v1.3)* | Gen 2 (GBC) | 2023-10-01 *(updates through 2024-08-24)* | ~250 hrs (v1.0) + community team updates | [CRYSTAL_LEGACY.md](CRYSTAL_LEGACY.md) |
| 2 | **Pokémon Yellow Legacy** & **Stadium Legacy** | Gen 1 (GB / N64) | 2024-05-04 *(Stadium: 2025-08-07)* | 750+ team hrs, 6 mos, 100+ test saves | [YELLOW_AND_STADIUM_LEGACY.md](YELLOW_AND_STADIUM_LEGACY.md) |
| 3 | **Pokémon Emerald Legacy** | Gen 3 (GBA) | 2024-12-12 | 5,000+ team hrs, ~1.5 yrs | [EMERALD_LEGACY.md](EMERALD_LEGACY.md) |
| 4 | **Pokémon X & Y Legacy** | Gen 6 (3DS) | 2026-11-26 | 10,000+ team hrs, ~1.5 yrs *(groundbreaking 3DS binary RE)* | [XY_LEGACY.md](XY_LEGACY.md) |
| — | **Redux vs. Legacy Design Comparison** | Cross-Series | — | Direct audit against Boundless Black 2 Enhanced / Redux + ranked upgrade roadmap | [REDUX_VS_LEGACY_COMPARISON.md](REDUX_VS_LEGACY_COMPARISON.md) |

---

## 1. Master List of Goals Stated in Every Project

### A. Universal Legacy Pillars (Shared Across All 4 Mainline Projects)

1. **"The Game Your Nostalgia Remembers, Not the Flawed Original"**
   - Realize each vanilla game's full latent potential while staying immediately recognizable and "not ROM-hacky." Fix compounding small flaws without transforming the game into an unrecognizable fangame.
2. **Strict Era / Generation Preservation (Deliberate Anti-Goals)**
   - **Never add future-generation Pokémon, moves, mechanics, or forms** (e.g., no Fairy type in Gens 1–3; no full Physical/Special split in Gens 1–3; no newer-gen moves in Yellow; no ORAS Megas or custom Kalos Starter Megas in X & Y).
   - **Only exception to type-based split:** In Gens 1–3, **Ghost → Special** and **Dark → Physical** (and in Gen 1, **Dragon → Physical**, **Ghost 2× vs. Psychic**, **Bug 1× vs. Poison**) because those specific inversions directly broke species identity and type balance within the native era.
   - **Zero species retypes** across all four mainline hacks (`0.0%` retype rate — e.g., explicitly refusing to retype Masquerain to Bug/Water in Emerald Legacy).
3. **100% Single-Cartridge Living Dex Completion**
   - Every Pokémon in that generation's National Dex (**251** in Crystal, **151** in Yellow, **386** in Emerald, **721** in X & Y) must be legitimately obtainable solo without trading, external hardware, or expired distributions—with Mythicals and Mew serving as culminating postgame/Dex rewards.
   - **Trade evolutions fixed consistently:** Pure trade evolutions convert to level-up (Machamp/Golem Lv 38; Alakazam/Gengar Lv 42), and held-item trade evolutions convert to direct item use like Evolution Stones.
4. **Universal Viability Without Homogenization**
   - Eliminate "dead" / unusable Pokémon by giving every species at least a clear early-, mid-, or late-game niche (with rare deliberate joke exceptions like Crystal's Delibird).
   - Prioritize **learnset fixes first** (intuitive early-, mid-, and late-game STAB without TM reliance), **ability & evolution-timing fixes second**, and **modest, identity-preserving stat nudges third**.
   - **Avoid nerfs** unless a single element warps the entire game (only 3 major explicit nerfs across 4 games: Crystal's Fire/Ice Punch Alakazam & Gengar, Yellow's Dig 100→70 & Blizzard 90→85% acc, X & Y's Korrina gift Lucario forced to `-Atk` nature & 1 IVs).
5. **Respect Regional Dex Spotlight During the Main Story**
   - Make the region's native Pokémon shine instead of being gated to postgame (Johto mons moved into Johto; Gen 6 mons spread across Kalos by opening all 3 sub-Dexes early; Hoenn National Dex strictly postgame except 5 surgical type-hole additions).
6. **Eliminate Grinding & Pacing Friction Without Breaking Economy**
   - Scale trainer rosters, trainer levels, and wild levels smoothly to eliminate mid-/late-game level drop-offs (and use **dynamic badge-count scaling** wherever progression is nonlinear: Chuck/Pryce/Jasmine in Crystal, Erika/Koga/Sabrina in Yellow, Brawly in Emerald).
   - **Keep single-use TMs** in Gens 1–3 to preserve midgame decision-making, paired with progressive late-game/postgame TM shops so nothing is permanently missable.
   - **Aggressive QoL & speedups:** Removable HMs, faster saving/healing/text/surfing/hatching, expanded bags, cheap `$10` Repels ("government-subsidized safety programs"), accessible Berry shops, IV/DV/EV viewers, and **self-contained in-game Pokédex documentation** (stats, learnsets, TMs, encounter rates/locations, evolutions) so players don't have to alt-tab to spreadsheets.
7. **Engaging, Fair, Anti-Kaizo Difficulty + Optional Challenge Modes**
   - Explicitly **NOT a Kaizo / difficulty hack**—tuned to challenge an average adult player who builds a real team (blind-run target in X & Y: expect to lose once, adapt, and win on attempt 2).
   - **Remove enemy healing/X-item spam** on major trainers (introduced in Yellow, carried through Emerald and X & Y).
   - **Optional Hard & Hardcore Modes** (introduced in Crystal v1.2/v1.3, standard from launch thereafter) that **never alter curated trainer teams**—instead applying clean challenge rules on top: forced **Set** style, **no in-battle bag items**, **next-Gym-ace level caps** (plus disabling Amie/O-Powers in X & Y, and Fire-Emblem-style permadeath in Hardcore).
8. **Cohesive, Lore-Faithful Boss Teams & Completed Story Arcs**
   - Every Gym Leader, Rival, Evil Team boss, Elite Four member, and Champion should have a team that **matches their dialogue, lore, and aesthetic**, plugs glaring mono-sweep holes without losing type identity, and escalates cleanly into a substantial postgame (Gym rematches, E4 rematches, iconic Battle Facility fixes, and secret/legendary capstone fights).

---

### B. Project-Specific Stated Goals (What Each Project Uniquely Aimed to Do)

#### 1. Pokémon Crystal Legacy *(Gen 2 — v1.0 + v1.1–v1.3)*
- **Honor Gen 2 as a Kanto Sequel, Not a Standalone Modern Region:** Keep iconic Gen 1 anchors (Falkner's Pidgey, Bugsy's Scyther) alongside neglected Johto newcomers rather than forcing pure-Johto teams.
- **Showcase Held Items:** Put Gen 2's flagship innovation onto Gym Leaders and E4 aces where vanilla relegated it to side trainers.
- **Fix Johto's Broken Midgame & Late-Game Level Curve:** Implement badge-based scaling across nonlinear Badges 5–7 (Chuck, Pryce, Jasmine) and dramatically boost post-Radio Tower through Route 26 trainer team sizes (3 → 4 → 5 mons) and wild levels.
- **Bring Postgame-Locked Johto Pokémon into Johto:** Move Houndour, Murkrow, Misdreavus, Slugma, Larvitar, Skarmory, Gligar, etc., into Johto routes and restore Gold/Silver exclusives cut from Crystal (Mareep, Girafarig, Magmar).
- **Give Team Rocket Narrative Payoff Without Rewriting Lore:** Introduce a recurring grunt arc ("Ido"), fix Lance Hyper Beaming a guard by introducing a disguised Giovanni working alongside him, and conclude Goldenrod Radio Tower with Giovanni personally disbanding Archer's rogue remnants.
- **Give Silver a Distinct Identity:** Replace redundant Gen 1 overlap (Alakazam/Gengar) with a dynamic Fire/Water/Grass elemental trio + early Larvitar evolving into a Lv 48 Tyranitar at Victory Road.
- **Make Ruins of Alph Meaningful Without Inventing Fanfic:** Tie the four puzzles directly to Gen 1 Fossil restoration (Kabuto, Omanyte, Aerodactyl) and the GS Ball (Celebi).
- **Rehabilitate Kanto via a "Two Separate Leagues" Framing:** Frame Kanto as a distinct postgame League (Lv 60+ 6-mon Kanto Gyms → Lv 68–70 E4 Rematch → Red with Mewtwo), tying the missing Legendary Birds into Lance (Zapdos), Blaine (Moltres), and Blue (Articuno).
- **Post-Launch Iteration Goals (v1.1–v1.3):** Smooth Azalea vs. Whitney difficulty curve from player feedback; introduce **Hard Mode** (v1.2) and **Hardcore Mode** (v1.3) without altering teams; add **Stat Experience** to E4 rematch & Red; overhaul **Battle Tower** into themed floors (Lv 10–100) with unique rewards; build a self-contained **utility Pokédex + Move Reminder**; make Kurt balls instant; backport **Yellow Legacy parity** (Grass Egg Bomb, 85% Blizzard, 130 Atk Flareon).

#### 2. Pokémon Yellow Legacy *(Gen 1)* & Pokémon Stadium Legacy *(N64)*
- **Achieve Gen 1 Balance Strictly Inside Gen 1's Move Pool:** Zero future-gen moves added—fix weak types (Bug, Poison, Fighting, Flying, Ghost, Dragon, Grass) by retyping existing moves (Bug Cut, Flying Gust, Fighting Karate Chop, Grass Egg Bomb, Dragon Slam), rebalancing tiers (Poison Sting/Acid/Sludge; Absorb/Mega Drain/Solar Beam), converting Night Shade into a 60 BP Special Ghost attack, and standardizing all 120-BP power moves to **85% accuracy** (nerfing Blizzard 90→85%, buffing Thunder/Hydro Pump/Mega Kick/1-turn Sky Attack).
- **Preserve Iconic Gen 1 Quirks While Fixing Pure Bugs:** Keep speed-based crits, high-crit Razor Leaf, Toxic + Leech Seed, and Gen 1 Stat Experience underleveled progression, while fixing Focus Energy, Ghost vs. Psychic (0×→2×), 1-in-256 miss (in Normal Mode; kept in Hard Mode), 25% enemy stat-down miss, Fly/Dig invulnerability, Haze freeze-lock, AI Psywave, and AI status-move type checking (via Bird type + Kanto Expansion Project AI).
- **Fix Gen 1's Back Sprites:** Manually update **all 151 back sprites** (never updated after Pokémon Green).
- **Break Yellow's Rigid Team Homogeneity:** Add Vulpix, Oddish, Poliwag, and Beedrill before Brock so players aren't forced into the exact same Pikachu + 3 Starters + Snorlax team every playthrough.
- **Make Starter Pikachu Uniquely Rewarding Without Making It Mindlessly OP:** Grant +25 HP/+20 Def/+20 Spec, double its Badge Boosts (12.5%→25%), add early Thunder Punch/Headbutt/Thunderbolt, and let it learn all 5 HMs (anime nod).
- **Resolve Canon Yellow vs. Red/Blue Blue (Rival) Split:** Give Blue **3 completely different teams & difficulty tiers** (Vaporeon = Manga/Easy, Flareon = Yellow/Medium, Jolteon = Red/Blue/Hard) determined by Oak's Lab & Route 22 outcomes.
- **Honor "Catch 'Em All" as Gen 1's True Postgame:** Make postgame NPCs acknowledge your Championship, add Crystal-modeled Gym rematches + Pokémon Stadium E4 rematches + Officer Jenny & Nurse Joy anime cameos, and cap off 150-Dex completion with a two-part **Professor Oak boss storyline** culminating in capturing **Mew (#151)** in Pokémon Mansion's basement.
- **Pokémon Stadium Legacy (Companion Goal):** Deliver a 1:1 companion N64 hack to Yellow Legacy with identical stats/learnsets, Yellow Legacy team registration/trading, completely rebuilt usable Rental Pokémon, rebalanced trainer rosters, and Yellow Legacy Easter egg trainers.

#### 3. Pokémon Emerald Legacy *(Gen 3)*
- **Eliminate Hoenn's Late-Game Water Saturation & Restore Steven as Champion:** Move Wallace back to Gym 8 (Sootopolis), shift Juan to postgame Sootopolis, restore **Steven as Story Champion**, and move Wallace to a **postgame E4 Title Defense Champion**—narratively connecting them as Earth-vs-Water rivals mirroring Groudon vs. Kyogre.
- **Keep Main Story Strictly a Celebration of Hoenn:** Lock National Dex to postgame except **exactly 5 surgical additions** (Ponyta, Houndoom, Sneasel, Swinub/Piloswine, Murkrow) to patch Fire, Ice, and Dark/Flying holes without Kanto overexposure.
- **Upgrade Starter & Late-Bloomer Viability:** Give Blaziken (+5 Speed) and Sceptile (+5 Sp. Atk) their first-ever Legacy starter stat buffs plus signature move reworks (Blaze Kick, Leaf Blade, Muddy Water); lower harsh evolution levels (Trapinch/Vibrava, Aron, Snorunt, Slugma) and buff pre-evos (Vibrava +10 all, Snorunt +10 all); redesign **Magma Armor** (Magcargo exclusive Water resistance) and import Gen 4 Sandstorm (+50% Rock Sp. Def) + Gen 9 Snow/Hail (+50% Ice Def, 100% Blizzard).
- **Eliminate Hoenn's HM & Backtracking Pain:** Removable HMs, permanent Cut trees/Rock Smash rocks, removed mandatory Rock Smash in Seafloor Cavern/Victory Road, pre-lit Victory Road, vastly expanded HM learnsets (Fly Gyarados, Flash Tentacruel), optional fast-travel prompts after Meteor Falls/Flannery/Norman, postgame dual-mode Bike, and a Pacifidlog anti-softlock NPC.
- **Fix Emerald's Story & Rival Arcs:** Rewrite Maxie's Space Center motivation around the Isahaya Bay land-reclamation parallel (tracking Archie via satellites rather than nuking Mt. Chimney), add a missing **Act 2 Climax on Mt. Pyre** (Magma vs. Aqua + Archie/Matt Double Battle), complete **Brendan/May's Professor arc** after Badge 8, and give **Wally** a pre-Norman fight + custom battle theme + 4 postgame Double rematches.
- **Deliver Rich Double Battles & Definitive Gen 3 Postgame:** Seed 1 optional Double-Battle Gym rematch into the main story + 3 postgame tiers (capping with Lv 65 max-EV/IV teams), mixed Singles/Doubles E4 rematches, overhauled **Trainer Hill** (with dev cameos & Master Ball/Snorlax prizes), fairer **Battle Frontier** (cut RNG cheese, smarter early AI, **Doubles Symbols**, overhauled Greta, newly legal Mythicals), **Contest/Berry QoL** (removed Sheen Cap, fast growth, always-on Blend Master, all EV berries), custom Kanto Starter quests, restored Altering Cave, Zinnia fight, and Meteor Falls Steven finale.

#### 4. Pokémon X & Y Legacy *(Gen 6 — 3DS)*
- **Break New Technical Ground for 3DS ROM Hacking (Zero AI Binary RE):** Lead programmer cRz-Shadows manually reverse-engineered 3DS binaries to achieve removable HMs, cutscene/event pacing edits, expanded Eevee evolution methods, Gen 5 EXP scaling, built-in IV/EV viewer, custom models/story scenes, and an in-browser client-side patcher.
- **Restore Visual Life to 3D Kalos:** Manually recolor **every single Pokémon and Shiny 3D palette** to match vibrant Gen 4/Gen 5 2D sprites (ZuperZack), add dozens of custom flapping/flavor animations (BlueTwo), and ship an optional 5× HD UI & type-icon texture pack.
- **Fix Kalos's Brutal Early Pacing (Save up to 60 Minutes):** Make **Parfum Palace optional** (Cut no longer progression-mandatory), merge Route 4 & Lumiose Lab interruptions, make Mr. Bonding & Trevor gate stops optional, add **Glittering Cave fast travel**, and cut the redundant first Lysandre battle in Team Flare HQ.
- **Solve the EXP Share Dilemma Intentionally:** Balance around **EXP Share ON** at **65% yield** combined with **Gen 5 level-scaled EXP**, while giving **EXP Share OFF** players **+20% per other party member** so both playstyles stay on curve.
- **Unlock Kalos's True Mega & Gen 6 Roster:** Open all 3 Kalos sub-Dexes from the start; scatter **all 20 main-story Mega Stones** starting with Pinsirite in Santalune Forest (teaching blind players early); balance **no custom Kalos Starter Megas** by making Kalos starters dominant early-to-midgame; nerf **Korrina's gift Lucario** (`-Atk`, 1 IVs) so players try other Megas; explicitly reject ORAS Megas to keep spotlight on XY's own Megas.
- **Make Kalos's League the Hardest in Legacy History (Anti-Kaizo):** Equip Gym Leaders 4–8, all 5 Team Flare Scientists, and all 4 Elite Four members with **Mega Evolutions** and cohesive strategies (Screens/Sand, Baton Pass/Unburden, Terrain, Trick Room, Calm Mind/Stored Power, Hail, Weather foils) without healing-item spam.
- **Complete XY's Unfinished Narrative & Tie Directly Into *Pokémon Legends: Z-A*:** Unify Shauna (fear of change), Tierno (compromise/teamwork), Trevor (accepting the unknown), Calem/Serena (bond over will → Victory Road Mega Absol climax), Sycamore (first-ever Mega Garchomp), Lysandre (humanized sympathetic start → genuine twist → tragic refusal to accept failure leading into Z-A), all 5 Flare Scientists (individual motivations, Mable's Z-A redemption, Grisham & Griselle rookie cameo), and **rebuild Champion Diantha from the ground up** (active HQ climax opposing Lysandre + competitive team featuring **Weakness Policy Magic Bounce Diancie**).
- **Transform XY's Thin Postgame:** Default-unlock all **Friend Safaris** (+ sub-legendary & rare Vivillon safaris), repurpose Anistar Sundial for **Hoopa-portal Mythicals** + custom Hoopa/Volcanion quests + Diantha Diancie trade + Shauna Blazikenite trade + AZ Eternal Flower Floette rematch, add true **Gym & E4 rematches**, fix & turbocharge **Battle Chateau** (Writs bug fix, faster ranking, unique postgame legendary teams + dev/playtester cameos), and optimize **Super Battle Maison** (less RNG, added Megas & Mythicals, demonic Chatelaines).

---

## 2. Cross-Series Design Philosophy Evolution Matrix

| Design Dimension | Crystal Legacy (2023) | Yellow Legacy (2024) | Emerald Legacy (2024) | X & Y Legacy (2026) |
|---|---|---|---|---|
| **Core Scope / Effort** | 250 hrs (v1.0); GBC disassembly | 750+ hrs, 100+ saves; GB disassembly | 5,000+ hrs; GBA `pokeemerald` | 10,000+ hrs; 3DS manual binary RE |
| **Native Dex / Catchable** | 251 / 251 | 151 / 151 | 386 / 386 | 721 / 721 |
| **Mechanical Era Rules** | Ghost=Spec, Dark=Phys; single-use TMs | No new moves; Ghost=Spec (2× Psy), Bug 1× Poi, Dragon=Phys; 1/8 DoT | Ghost=Spec, Dark=Phys; Gen 4 Sand + Gen 9 Hail; single-use TMs | Gen 6 baseline (1.3× Pixilate); Gen 5 EXP scaling; Gen 9 Hail; no ORAS Megas |
| **Difficulty Modes** | Normal → Hard (v1.2) → Hardcore (v1.3) | Normal + Hard (Surge lower cap; 1/256 kept in Hard) | Normal + Hard + Hardcore (FE permadeath) | Normal + Hard (also disables Amie bonuses & pre-postgame O-Powers) |
| **Enemy Healing Items** | Kept minimal/held berries | **Removed on all major trainers** | **Removed on all major trainers** | **No healing-item spam**; strategic held items |
| **Nonlinear Gym Scaling** | Badges 5–7 (Chuck, Pryce, Jasmine) | Badges 4–6 (Erika 3 teams; Koga/Sabrina 43 vs 50) | Gym 2 Brawly (if skipped to Badge 3/4) | Linear Kalos gyms; Battle Chateau tier gating |
| **Level Curve Solution** | Mid/late trainer & wild boosts; 5-mon Route 26 | Celadon/Rocket/Silph boosts; Stat Exp aware | Higher wild/ocean levels; optional midgame Double rematches | 65% EXP Share + Gen 5 level scaling; +20%/ally if EXP Share OFF |
| **Balancing Strategy** | Learnsets first; small ≤15 stat nudges; larger for weak Gen 2/E4 | Move tier shifts + 85% power-move parity; Pikachu 2× badge boost; huge Onix buff | First starter stat buffs (+5); lowered late evos; pre-evo buffs; redesigned Magma Armor | Larger power-creep-aware min-maxing; form/gender splits; ability upgrades; early Mega Stones |
| **Explicit Player Nerfs** | Alakazam & Gengar lose Fire/Ice Punch; Cut 65→55 (v1.1); Scyther/Scizor setup delayed | Dig 100→70; Blizzard 90→85% acc; Sleep moves gated by game stage | Protect/Detect moved to Lv 1 relearn on select mons (Slaking anti-cheese) | Korrina's gift Lucario forced to `-Atk` nature & 1 IVs; Axew/Bagon delayed |
| **In-Game Trades as Tools** | Rocky Onix obedience fix; Blackthorn → Mr. Mime | — (2nd Fossil moved to Fuchsia) | Shroomish→Numel, Whismur→Snorunt, Kecleon→Loudred, Relicanth→Bagon | Bunnelby→Bergmite, Steelix→Klefki (Thumper moved to hotel), Snorlax→HA Rotom, Shauna Torchic, Diantha Diancie |
| **Economy & QoL Staples** | 84-slot bag, removable HMs, Goldenrod/Cianwood/Mahogany/Blackthorn marts, utility Dex (v1.2) | 60-slot auto-sort bag, all TMs buyable progressively, 500-coin NPC, Pikachu all HMs | `$10` Repels, 3 Berry shops, progressive TM shops, fast travel, permanent Cut/Rock Smash | `$10` Repels, Coumarine/Snowbelle berries, healing NPCs, Parfum Palace optional, fast travel, HD pack |
| **Story Rewrite Ambition** | Light, surgical payoff (Giovanni at Radio Tower, Ido arc) | Postgame narrative extension (Champion recognition + 2-part Oak/Mew arc) | Medium structural fixes (Maxie Space Center, Mt. Pyre Act 2 climax, May/Wally arcs, Steven/Wallace rivalry) | Full thematic overhaul (all 4 friends, Sycamore, all 5 Scientists, Lysandre, Diantha climax, *Legends: Z-A* tie-ins) |
| **Postgame Signature** | 2nd League (Kanto Gyms → E4 Rematch → Red w/ Mewtwo), themed Battle Tower | 7 Gym Rematches, Stadium E4 Rematches, Jenny/Joy, 2× Oak → Mew | 3-tier Double Gym Rematches, mixed E4 + Wallace Title Defense, Trainer Hill, Doubles Frontier, Zinnia, Steven | Default Friend Safari, Hoopa-portal Mythicals, Gym & E4 Rematches, Battle Chateau overhaul, Super Maison Megas/Mythicals |

---

## 3. Recurring Legacy Playbook (Key Takeaways for Boundless Black 2 Redux)

Cross-referencing this qualitative creator catalog against our quantitative database (`research/romhack_analysis.sqlite`) and [REDUX_PHILOSOPHY.md](../REDUX_PHILOSOPHY.md):

1. **Always Fix Learnsets & Availability Before Touching Base Stats:** Across all 4 games, giving early-, mid-, and late-game STAB moves and unlocking late-game native lines earlier produced far greater team-building variety than raw BST inflation.
2. **Pre-Evolution & Evolution-Timing Adjustments Beat Late-Game Stat Sticks:** Lowering harsh Gen 3/5/6 evolution levels and buffing weak middle stages (Vibrava, Snorunt, Noibat, Goomy) lets players actually play with iconic lines during the main story rather than benching them until Victory Road.
3. **Purposeful In-Game Trades Solve Regional Type Droughts:** Placing early Fire/Ice/Fairy/Steel trades right ahead of type-starved splits (Shroomish→Numel, Whismur→Snorunt, Bunnelby→Bergmite, Cyllage→Klefki, Snowbelle→HA Rotom) supplies guaranteed counterplay without flooding wild grass.
4. **Signpost Mechanics Early for Blind Players:** Placing Pinsirite in Santalune Forest (before Gym 1) solely so blind players immediately discover scattered Mega Stones, or updating Gym Guide tips to preview revamped boss mechanics, eliminates "wiki mandatory" design.
5. **Respect Vanilla Anchors While Fixing Glaring Type Holes:** Retaining signature aces (Bugsy's Scyther, Whitney's Miltank, Norman's Slaking, Diantha's Mega Gardevoir) preserves emotional identity while surrounding them with leads and coverage partners that punish autopilot mono-type sweeps (Magneton Rain Dance, Clemont Levitate Rotom-Frost, Valerie Trick Room Aromatisse, Sidney Murkrow).
6. **Separate Core Balance From Challenge Rules:** Never rebuild trainer teams separately to punish Hard Mode players—tune one crisp, fair set of teams and layer clean mechanical constraints (Set mode, no battle items, level caps, disabled affection/O-Power cheese) on top.
7. **Post-Launch Iteration Matters:** Crystal v1.1–v1.3 shows the value of watching real blind playtests—tightening early spikes (Bugsy Ledian, Azalea Silver), reinforcing overshadowed icons (Whitney), removing accidental cheese (Heracross pre-Whitney Rock Smash), and eliminating player friction (instant Kurt balls, utility Pokédex, non-missable TMs).
