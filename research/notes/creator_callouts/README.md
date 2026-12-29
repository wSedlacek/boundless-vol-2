# Creator and Player Callouts — Tracked ROM Hacks (Synthesis & Index)

## Methodology

This document is the canonical synthesis for `research/notes/creator_callouts/`, compiling public **creator-primary** sources (PokéCommunity OP/FAQ, Project Pokémon, GitHub release notes, official READMEs) and **community** discourse (Reddit, GitHub issues, selected reviews), December 2026. **Creator statements are prioritized** over player opinion when they conflict on intent. Labels used in source notes: `[creator]`, `[community]`, `[community-team]` (Legacy staff/playtesters), `[secondary]` (wikis, mirrors, press paraphrases).

This document is **not** Boundless playtest results, balance simulation, or endorsement of any hack’s numbers. **Boundless takeaways** appear only where they follow directly from quoted or cited creator/community material in the sibling source notes:
- [unbound.md](unbound.md) — Pokémon Unbound
- [heartfelt_gold.md](heartfelt_gold.md) — Pokémon Heartfelt Gold
- [legacy_series.md](legacy_series.md) — Pokémon Legacy series (Crystal, Yellow, Emerald, X & Y)
- [other_tracked_hacks.md](other_tracked_hacks.md) — Radical Red, Renegade Platinum, Inclement Emerald, Run & Bun, Elite Redux, Emerald Imperium, Cascade White 2, Vintage White

Related: prep-window citations [PREP_WINDOW_LEARNINGS.md](../other_hacks/PREP_WINDOW_LEARNINGS.md); quantitative peer table [TRACKED_HACKS_FULL_REPORT.md](../other_hacks/TRACKED_HACKS_FULL_REPORT.md); battle AI synthesis [battle_ai_design/README.md](../battle_ai_design/README.md).

---

## Pokémon Unbound (Skeli / Skeli789)

### Creator callouts

- **Product split:** Main game is a *“story-driven game with complex puzzles”*; Battle Frontier Demo is recommended *“for a fair battling experience … over the main game's Insane difficulty”* ([PokéCommunity OP](https://www.pokecommunity.com/threads/pok%C3%A9mon-unbound-completed.382178/)).
- **Difficulty ladder:** Vanilla for official-like play; Difficult for bosses that may require one or two losses; Expert for EV-trained teams with late-game heat; Insane as *“the hardest hack you've ever played”* with no items in trainer battles, full boss EVs, and *“designed to be inherently unfun for most players”* ([FAQ](https://www.pokecommunity.com/threads/pok%C3%A9mon-unbound-completed.382178/)).
- **Caps & EXP:** BW-style scaling; bosses’ strongest Pokémon ~1 above player highest; **Capped Share** enables badge caps; Gen 8 battle mechanics only—no Gen 8 species requirement ([FAQ](https://www.pokecommunity.com/threads/pok%C3%A9mon-unbound-completed.382178/)).
- **Fairness framing:** Insane in-game intro states unfair/tedious intent; Megas/Z/Dynamax rejected for gym battles ([FAQ](https://www.pokecommunity.com/threads/pok%C3%A9mon-unbound-completed.382178/), [Difficulty wiki](https://pokemonunbound.miraheze.org/wiki/Difficulty)).
- **Missions & discovery:** Collectibles logged in **Mission Log** when found; long missions *“reward you for playing the game”* ([FAQ](https://www.pokecommunity.com/threads/pok%C3%A9mon-unbound-completed.382178/)).
- **QoL gates:** DexNav *“just before the 3rd Gym”*; IV tools and optimization mostly post-game / mode-gated ([FAQ](https://www.pokecommunity.com/threads/pok%C3%A9mon-unbound-completed.382178/)).

### Community callouts

- **Tool timing:** Repeated criticism that EVs matter by Gym 2–3 while Power Items arrive late/scattered vs Radical Red’s fuller toolkit ([candid review](https://www.reddit.com/r/PokemonROMhacks/comments/q2a3ia/a_candid_review_of_pokemon_unbound/), [thoughts](https://www.reddit.com/r/PokemonUnbound/comments/12riwbe/thoughts_on_this_game/)).
- **Caps praised:** Caps plus scaling credited with avoiding overlevel stomps ([Backloggd](https://backloggd.com/reviews/preview/pokemon-unbound/?sort_by=liked)).
- **Pacing:** First five gyms dominate runtime; late game can feel rushed ([pacing thread](https://www.reddit.com/r/PokemonUnbound/comments/1te7w6l/anyone_else_feel_like_the_pacing_of_the_game_is/)).
- **Insane:** Boss sets seen as intentionally harsh; switch-pattern AI rules debated ([Expert or Insane?](https://www.reddit.com/r/PokemonUnbound/comments/1ff8pcv/expert_or_insane/), [AI thread](https://www.reddit.com/r/PokemonUnbound/comments/16eyc1i/insane_mode_just_reads_your_inputs_before/)).
- **Post-game:** Missions, Frontier (especially 6v6), legendaries widely praised ([endgame thread](https://www.reddit.com/r/PokemonUnbound/comments/1ol69t0/do_you_reckon_unbound_has_the_best_endgame_of_all/)).

### Boundless takeaways (grounded)

- If Unwritten base offers an extreme tier, Skeli’s Insane labeling (*“inherently unfun”*) plus a **fair alternative facility** (Frontier Demo analogue) is an explicit creator pattern ([FAQ](https://www.pokecommunity.com/threads/pok%C3%A9mon-unbound-completed.382178/)).
- Community pain on **clustering EV/breeding tools** before first EV-critical bosses mirrors cited Unbound vs RR comparisons—relevant if Unwritten base expects mid-game EV relevance ([candid review](https://www.reddit.com/r/PokemonROMhacks/comments/q2a3ia/a_candid_review_of_pokemon_unbound/)).
- **Mission Log**-style in-game discoverability is a cited substitute for external spreadsheets ([FAQ](https://www.pokecommunity.com/threads/pok%C3%A9mon-unbound-completed.382178/)).

---

## Pokémon Heartfelt Gold (Trinsic64)

### Creator callouts

- **Caps:** Post-gym **EXP cap** ladder documented (e.g. 24→72 through first League, Clair **65**, postgame **100**); **EXP All** respects caps ([HG-Engine-Features](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/Docs/Guides/HG-Engine-Features.md), [v1.0.5 release](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/RELEASE-NOTES-HEARTFELT-v1.0.5.md)).
- **Optional control:** Center **Level Cap NPC** (view, disable to 100, restore default, ±1); v1.0.7 fixed gyms re-enabling cap after player disabled ([v1.0.4 release](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/RELEASE-NOTES-HEARTFELT-v1.0.4.md), [Issue #23](https://github.com/Trinsic64/Heartfelt-Gold/issues/23)).
- **Recruitment pacing:** Mart unlocks for **Auspicious/Malicious Armor** (Gym 5), **Scrolls** (Gym 6) under caps ([v1.0.5 release](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/RELEASE-NOTES-HEARTFELT-v1.0.5.md)).
- **Bonus fights:** Separate trainer IDs/parties; scripted **pre-heal** on some branches; walkthrough order documented ([Trainer-Guide](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/Docs/Guides/Trainer-Guide.md), [Scripted-Trainer-Audit](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/Docs/Player-Guide/site/Scripted-Trainer-Audit.md)).
- **Items:** v1.0.8 **explicit script grants** when pickups broke; legacy Item-Locations marked Retiled, not audited ([v1.0.8 release](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/RELEASE-NOTES-HEARTFELT-v1.0.8.md)).
- **Guides / builds:** Versioned interactive guide; **Default** vs **Zoomed In** camera ROMs ([README](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/README.md)).

### Community callouts

- **Thin balance discourse** through Dec 2026; friction is mostly **bugs/crashes**, cap toggle behavior (addressed by creator), emulator/camera mismatch ([review index](https://pokemonheartfeltgold.org/review/), [GitHub issues aggregators](https://pokemonheartfeltgold.org/crashing/)).
- No located magazine-scale reviews scoring the cap feature ([review index](https://pokemonheartfeltgold.org/review/)).

### Boundless takeaways (grounded)

- **Publish caps where players plan** (walkthrough cards + feature docs) is creator-documented Heartfelt practice—not yet community-validated as “players love caps” ([v1.0.13 release](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/RELEASE-NOTES-HEARTFELT-v1.0.13.md)).
- **Badge-gated mart unlocks** paired with caps are an explicit recruitment template ([v1.0.5 release](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/RELEASE-NOTES-HEARTFELT-v1.0.5.md)).
- If offering cap toggle, **gym scripts must not re-enable** caps without intent (Heartfelt v1.0.7 fix) ([Issue #23](https://github.com/Trinsic64/Heartfelt-Gold/issues/23)).

---

## Pokémon Legacy series (SmithPlays / cRz-Shadows)

### Creator callouts

- **Improved vanilla, not Kaizo:** Yellow/Emerald/X&Y READMEs reject Kaizo; preserve era identity (no Fairy, no full Physical/Special split in Gen 3, etc.) ([Yellow README](https://github.com/cRz-Shadows/Pokemon_Yellow_Legacy/blob/main/README.md), [Emerald README](https://github.com/cRz-Shadows/Pokemon_Emerald_Legacy)).
- **Crystal precedent rule:** Changes *“based off precedents set in the game’s original design”*; **Trainer AI untouched** ([Romhacking.net #8134](https://www.romhacking.net/hacks/8134/)).
- **X & Y Legacy AI inflection:** Credits **Axyn / Y Nouveau Trainer AI**; release video: updated AI **prioritizes status moves** (Snowbelle Lum/Sitrus as counter) ([README](https://github.com/cRz-Shadows/Pokemon_XY_Legacy/blob/main/README.md), [release video](https://www.youtube.com/watch?v=tRPvlP5pdD0)). Full notes: [battle_ai_design/README.md](../battle_ai_design/README.md).
- **Hard Mode:** Set, no battle items, **level caps**—**does not change trainer levels or teams** ([V1.2 release](https://github.com/cRz-Shadows/Pokemon_Crystal_Legacy/releases/tag/V1.2), [JanitorOP FAQ](https://www.reddit.com/r/PokemonLegacy/comments/1d802wl/faq_simple_questions_thread_start_here_or_you/)).
- **Learnsets first:** Crystal README leads with learnset/move fixes ([Crystal README](https://github.com/cRz-Shadows/Pokemon_Crystal_Legacy/blob/main/README.md)).
- **Smith roadmap (2024):** *“improved vanilla experience”*; not starting another ROM out of obligation ([So, What’s Next?](https://www.reddit.com/r/PokemonLegacy/comments/1hfl5nl/so_whats_next/)).
- **Wattson intent:** *“As he should be :)”* ([Watson thread](https://www.reddit.com/r/PokemonLegacy/comments/1hfn4a7/watson_is_still_a_menace/)).

### Community callouts

- Praise: *“logical”* difficulty, *“not difficulty hacks”*, **caps feel fair** because enemies aren’t buffed ([comparison thread](https://www.reddit.com/r/PokemonLegacy/comments/1iyuqf0/how_much_harder_are_the_legacy_games_compared_to/), [drygnfyre](https://www.reddit.com/r/PokemonLegacy/comments/1mkhb2i/is_crystalemerald_legacy_worth_it/)).
- Pain: **Emerald Wattson** (Minun/Magical Leaf); gen mechanics explain Yellow vs Crystal gap per testers ([difficulty thread](https://www.reddit.com/r/PokemonLegacy/comments/1hj6c19/difficulty/), [nuzlocke thread](https://www.reddit.com/r/nuzlocke/comments/1jep3qt/pokemon_emerald_is_breaking_me/)).

### Boundless takeaways (grounded)

- **Optional Hard as player contract** without editing enemy tables is a stated Legacy doctrine ([FAQ megathread](https://www.reddit.com/r/PokemonLegacy/comments/1jxr7ne/faqmegathread_pok%C3%A9mon_legacy_faqs_and_resources/))—useful contrast to RR/Unbound trainer-buff tiers.
- Player praise for caps **without** enemy level bumps supports documenting Unwritten base cap modes as fairness tools when trainer data stays fixed ([drygnfyre](https://www.reddit.com/r/PokemonLegacy/comments/1mkhb2i/is_crystalemerald_legacy_worth_it/)).

---

## Pokémon Radical Red (soupercell / koala4)

### Creator callouts

- Difficulty hack + **massive QoL**; soft cap before important battles → *“almost no experience”* at cap to stop turbo-overlevel ([v4.1 thread](https://www.pokecommunity.com/threads/pok%C3%A9mon-radical-red-version-4-1-released-gen-9-dlc-pokemon-character-customization-now-available.437688/)).
- *“Hard and challenging in a reasonable way, not just increasing level curve like crazy.”*
- Mode ladder: Easy through Hardcore (Hardcore admits unfair obstacles); Restrict recommended for streaming Nuzlockes ([same thread](https://www.pokecommunity.com/threads/pok%C3%A9mon-radical-red-version-4-1-released-gen-9-dlc-pokemon-character-customization-now-available.437688/)).
- Set; no bag vs Gym Leaders; boss IV/EV optimization ([same thread](https://www.pokecommunity.com/threads/pok%C3%A9mon-radical-red-version-4-1-released-gen-9-dlc-pokemon-character-customization-now-available.437688/)).

### Community callouts

- Caps central: level **full party to each cap** ([caps thread](https://www.reddit.com/r/PokemonROMhacks/comments/jgh1rc/radical_red_level_caps/)).
- Hardcore move/weather bans criticized as *“dumbed down”* ([Hardcore debate](https://www.reddit.com/r/pokemonradicalred/comments/p2jvje/hardcore_mode_is_not_hardcore_its_just_dumbed_down/)).
- Default community answer for hacks with caps ([recommendation thread](https://www.reddit.com/r/PokemonROMhacks/comments/jyclu9/looking_for_a_hard_romhack_that_has_level_caps/)).

### Boundless takeaways (grounded)

- **Soft cap + published boss milestones** as pacing contract ([RR thread](https://www.pokecommunity.com/threads/pok%C3%A9mon-radical-red-version-4-1-released-gen-9-dlc-pokemon-character-customization-now-available.437688/))—cited benchmark in BB2 Redux announcement discourse ([BB2 Redux announcement](https://www.reddit.com/r/PokemonROMhacks/comments/rb264e/pok%C3%A9mon_blaze_black_2_and_volt_white_2_redux/)).
- Separate **Restrict/Normal** from **Hardcore** rather than one knob ([RR thread](https://www.pokecommunity.com/threads/pok%C3%A9mon-radical-red-version-4-1-released-gen-9-dlc-pokemon-character-customization-now-available.437688/)).

---

## Pokémon Renegade Platinum (Drayano60)

### Creator callouts

- **Enhancement hack**—493 obtainable, revamped trainers, weak-Pokémon buffs, QoL; **no enforced level caps**; teams reach **70s by E4** ([Project Pokémon RP](https://projectpokemon.org/home/forums/topic/52294-pok%C3%A9mon-renegade-platinum/)).
- Bosses: six Pokémon, custom sets; challenge high but *“shouldn't be literally impossible.”*

### Community callouts

- Calibrated **~6/10** hardness vs Vintage White 8/10 in creator scale quotes ([recommendation thread](https://www.reddit.com/r/PokemonROMhacks/comments/v1e9vf/creating_the_ultimate_recommendation_thread_day_6/)).
- Often described as grind-tolerant enhancement, not cap-driven ([Drayano hardness thread](https://www.reddit.com/r/PokemonROMhacks/comments/grdc03/how_hard_are_the_drayano_hacks/)).

### Boundless takeaways (grounded)

- **Identity-rich bosses without caps** is a documented alternative pacing model ([Project Pokémon RP](https://projectpokemon.org/home/forums/topic/52294-pok%C3%A9mon-renegade-platinum/))—parallels enhancement-layer Unwritten base goals in cited comparison notes.

---

## Pokémon Inclement Emerald (Buffel Saft)

### Creator callouts

- Scaling world + **v1.3+ level caps**; over cap = **1 EXP/KO**, still EVs ([v1.13 thread](https://www.pokecommunity.com/threads/pok%C3%A9mon-inclement-emerald-a-decomp-difficulty-hack-version-1-13.457039/)).
- **Exp-all load-bearing** (up to **125%**); removing would break curve because levels scale but movesets don’t ([FAQ, same thread](https://www.pokecommunity.com/threads/pok%C3%A9mon-inclement-emerald-a-decomp-difficulty-hack-version-1-13.457039/)).
- Modes: Normal / Hard / **Challenge** (Hard + no bag + no Shift).
- Custom boss sets so scaling doesn’t leave weak moves ([same thread](https://www.pokecommunity.com/threads/pok%C3%A9mon-inclement-emerald-a-decomp-difficulty-hack-version-1-13.457039/)).

### Community callouts

- Creator acknowledges RR overlap ([PokéCommunity thread](https://www.pokecommunity.com/threads/pok%C3%A9mon-inclement-emerald-a-decomp-difficulty-hack-version-1-13.457039/)).

### Boundless takeaways (grounded)

- **Scaling + caps require curated boss movesets** per Buffel’s stated design ([IE thread](https://www.pokecommunity.com/threads/pok%C3%A9mon-inclement-emerald-a-decomp-difficulty-hack-version-1-13.457039/)).
- **Challenge = Set + bag lock** as low-cost tier ([IE thread](https://www.pokecommunity.com/threads/pok%C3%A9mon-inclement-emerald-a-decomp-difficulty-hack-version-1-13.457039/)).

---

## Pokémon Run & Bun (dekzeh)

### Creator callouts

- ~**500 custom synergistic battles**; player should feel like *“another trainer in the world”* ([v1.07 thread](https://www.pokecommunity.com/threads/pok%C3%A9mon-run-bun-v1-07.493223/)).
- **Hard level caps** at boss milestones; **EVs removed**; QoL (Endless Candy, IV/nature NPCs, docs).
- AI effort to avoid *“feel bad”* wins from stupid AI ([thread reply](https://www.pokecommunity.com/threads/pok%C3%A9mon-run-bun-v1-07.493223/)).

### Community callouts

- Editorial: RR caps taken further; *“brutal but fair”* at known levels ([RomHackHub caps list](https://romhackhub.com/lists/pokemon-rom-hacks-with-level-caps/)) — `[secondary]`.

### Boundless takeaways (grounded)

- **Non-Gym cap milestones** (grunts, admins) tighten pacing ([Nuzlocke Atlas](https://nuzlockeatlas.com/run-and-bun/level-caps/), [Seatgem summary](https://seatgem.com/2023/03/pokemon-run-bun-mechanic-and-move-changes.html)).

---

## Pokémon Elite Redux (darkyy92)

### Creator callouts

- *“Most strategies the AI uses, you can too”*; **Set** always ([v2.65 thread](https://www.pokecommunity.com/threads/pok%C3%A9mon-elite-redux-v2-65-beta-complete-%E2%80%94-unique-multi-ability-difficulty-hack.499227/)).
- Three cap settings; over cap minimal EXP; **Candy Box**; cap shown in Start Menu; **lower difficulty anytime**, never raise ([same thread](https://www.pokecommunity.com/threads/pok%C3%A9mon-elite-redux-v2-65-beta-complete-%E2%80%94-unique-multi-ability-difficulty-hack.499227/)).

### Community callouts

- Tier comparisons to Vintage White hardness ([nuzlocke thread](https://www.reddit.com/r/nuzlocke/comments/10lgk4o/hardest_rom_hacks_for_each_gen/)).

### Boundless takeaways (grounded)

- **Visible cap UI + candy-to-cap** cited as friction reducers while keeping discipline ([ER thread](https://www.pokecommunity.com/threads/pok%C3%A9mon-elite-redux-v2-65-beta-complete-%E2%80%94-unique-multi-ability-difficulty-hack.499227/)).

---

## Pokémon Emerald Imperium (iriv24)

### Creator callouts

- Target: Emerald *“as close as practical to Radical Red”*; **built-in caps**; MGM matches RR (perfect IVs, no EVs when on) ([v1.0 release](https://www.pokecommunity.com/threads/new-release-pokemon-emerald-imperium.534582/)).
- Normal: Set, no bag; Easy: bosses −2 levels, bag allowed.
- QoL: nurse **set mon to level cap**, infinite candy, item care packages ([same thread](https://www.pokecommunity.com/threads/new-release-pokemon-emerald-imperium.534582/)).

### Community callouts

- **Swingy difficulty**—some bosses trivial, others trial-and-error unfair ([Retro Dodo](https://retrododo.com/pokemon-emerald-imperium-rom-hack-review/)).

### Boundless takeaways (grounded)

- **Nurse-to-cap** is a creator-offered EXP pacing tool at boundaries ([EI thread](https://www.pokecommunity.com/threads/new-release-pokemon-emerald-imperium.534582/)).
- Review warns **inconsistent optional boss tuning** when importing RR-style balance ([Retro Dodo](https://retrododo.com/pokemon-emerald-imperium-rom-hack-review/)).

---

## Cascade White 2 (TrustyPeaches) — thinner coverage

### Creator callouts

- **Upcoming White 2 difficulty hack**; Expressive Backgrounds shared with BB2 Redux v2; backgrounds optional ([Mar 2026 thread](https://www.reddit.com/r/PokemonROMhacks/comments/1rodagv/unova_has_never_looked_so_good_introducing/)).

### Community callouts

- Early builds (e.g. v0.1.3): mini-bosses, gatekeepers, double gym battles implied by playthrough material ([YouTube description](https://www.youtube.com/watch?v=Y1TkS7XN7_Q)); players sometimes use **manual caps** equal to boss ace.

### Gaps

- No indexed PokéCommunity design post or public **cap/EXP philosophy** as of Dec 2026.

### Boundless takeaways (grounded)

- Only peer Gen 5 difficulty positioning located is **presentation + documentation pipeline**, not cap doctrine ([Mar 2026 thread](https://www.reddit.com/r/PokemonROMhacks/comments/1rodagv/unova_has_never_looked_so_good_introducing/)).

---

## Pokémon Vintage White (NotSuicuu) — thinner coverage

### Creator callouts

- **Nuzlocke-focused**; **no EVs**; **no enforced level cap**; steep curve; encourages Rare Candies vs grind ([Vintage White documentation](https://www.emulatorhacks.com/2021/09/pokemon-vintage-white-documentation.html)).
- Self-rated **8/10** vs RP **6/10** ([recommendation thread](https://www.reddit.com/r/PokemonROMhacks/comments/v1e9vf/creating_the_ultimate_recommendation_thread_day_6/)).
- **Use trainer docs** for major fights ([documentation](https://www.emulatorhacks.com/2021/09/pokemon-vintage-white-documentation.html)).

### Community callouts

- Overlevel concern when no cap—difficulty from **trainer quality** ([release thread](https://www.reddit.com/r/PokemonROMhacks/comments/nr57vv/screenshots_of_my_recently_released_rom_hack/)).
- Praise for avoiding cheap strategies in showcased battles ([recommendation thread](https://www.reddit.com/r/PokemonROMhacks/comments/v1e9vf/creating_the_ultimate_recommendation_thread_day_6/)).

### Boundless takeaways (grounded)

- **Documentation-first boss prep** when caps absent ([Vintage White documentation](https://www.emulatorhacks.com/2021/09/pokemon-vintage-white-documentation.html)).

---

## Cross-hack themes (sourced summary)

| Theme | Representative creator voice | Source |
| --- | --- | --- |
| Anti-overlevel | RR soft cap; Run & Bun hard cap; IE badge caps | [RR](https://www.pokecommunity.com/threads/pok%C3%A9mon-radical-red-version-4-1-released-gen-9-dlc-pokemon-character-customization-now-available.437688/), [Run & Bun](https://www.pokecommunity.com/threads/pok%C3%A9mon-run-bun-v1-07.493223/), [IE](https://www.pokecommunity.com/threads/pok%C3%A9mon-inclement-emerald-a-decomp-difficulty-hack-version-1-13.457039/) |
| Set + bag lock on challenge tiers | IE Challenge, Run & Bun, EI Normal, RR gyms | threads above |
| Fair vs unfair tier honesty | Unbound Insane vs Frontier; RR Hardcore | [Unbound FAQ](https://www.pokecommunity.com/threads/pok%C3%A9mon-unbound-completed.382178/), [RR](https://www.pokecommunity.com/threads/pok%C3%A9mon-radical-red-version-4-1-released-gen-9-dlc-pokemon-character-customization-now-available.437688/) |
| Enhancement without caps | Renegade Platinum | [Project Pokémon](https://projectpokemon.org/home/forums/topic/52294-pok%C3%A9mon-renegade-platinum/) |
| Improved vanilla + rule-only Hard | Legacy series | [Legacy FAQ](https://www.reddit.com/r/PokemonLegacy/comments/1jxr7ne/faqmegathread_pok%C3%A9mon_legacy_faqs_and_resources/) |

---

## Related in-repo material

- [Pokémon Unbound catalog](../other_hacks/POKEMON_UNBOUND.md)
- [Pokémon Heartfelt Gold catalog](../other_hacks/HEARTFELT_GOLD.md)
- [Unbound and Heartfelt statistics](../other_hacks/UNBOUND_HEARTFELT_STATS.md)
- [Pokémon Legacy series catalog](../legacy/README.md)
- [Unwritten base Design Decision Log](../../../docs/unwritten/reference/DESIGN_DECISION_LOG.md)
- [Unwritten base Philosophy](../../../docs/unwritten/reference/DESIGN_PHILOSOPHY.md)