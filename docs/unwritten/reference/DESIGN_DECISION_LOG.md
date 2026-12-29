# Design decision log

Explicit **adopted / rejected / deferred** design decisions grounded in cross-hack research across [creator_callouts/README.md](../../../research/notes/creator_callouts/README.md), [PREP_WINDOW_LEARNINGS.md](../../../research/notes/other_hacks/PREP_WINDOW_LEARNINGS.md), [battle_ai_design/README.md](../../../research/notes/battle_ai_design/README.md), and [TRACKED_HACKS_FULL_REPORT.md](../../../research/notes/other_hacks/TRACKED_HACKS_FULL_REPORT.md).

---

## Adopted (shipped in Boundless Black 2 Vol. II)

| Theme | Decision | Research basis | Boundless posture |
| --- | --- | --- | --- |
| **Prep windows** | Treat each cap as **cap + species + evo/Mega + items + moves**, not a lone number | Heartfelt guides; [PREP_WINDOW_LEARNINGS.md](../../../research/notes/other_hacks/PREP_WINDOW_LEARNINGS.md) | Automated curriculum & prep-window audits in [BALANCE_AUDIT.md](BALANCE_AUDIT.md); checklist in [LEVEL_CAPS_AND_PREP.md](LEVEL_CAPS_AND_PREP.md) |
| **Published caps** | Show **cap ladders where players plan** (guide + in-game milestones) | Heartfelt walkthrough cards; Unbound badge tables | [README.md](README.md), [LEVEL_CAPS_AND_PREP.md](LEVEL_CAPS_AND_PREP.md), and Strategy Guide PWA |
| **Deterministic AI** | Enemy AI should be a **learnable evaluator** (KO, status, pivot, switch-in), documented for players | XY Legacy Y Nouveau AI; [battle_ai_design/README.md](../../../research/notes/battle_ai_design/README.md) | Boundless AI policy hooks (`nds/payload/battle_ai.c`, `shared/battle_ai_policy.c`) + Battle Scan + [BATTLE_AI_PLAYER_FAQ.md](BATTLE_AI_PLAYER_FAQ.md) |
| **Rules-only hard modes** | Keep difficulty differences transparent rather than hiding silent AI tweaks | Legacy Hard/Hardcore; XY Hard Mode pages | Normal/Challenge split; Challenge uses dedicated rosters (`tr_764..781`, `tr_931..949`, `tr_871..930`) and documented full-moveset AI policy |
| **Honest extreme labels** | Name demanding tiers honestly and keep rules symmetric | Unbound Frontier Demo; RR Hardcore callouts | Challenge Mode stresses Set + no bag + tuned bosses with zero asymmetric player-only bans |
| **Status / berry economy** | When AI prioritizes status, stock recovery berries and status answers before spikes | XY Legacy Coumarine/Snowbelle marts | Verified mart & field placements under Law 9 and [BALANCE_AUDIT.md](BALANCE_AUDIT.md) |
| **Anti-Kaizo major trainers** | No **healing-item spam** on Gym/E4/Champion fights | Legacy series from Yellow onward | Law 3 + no enemy mid-battle Full Restore spam on milestones |
| **Learnsets before BST** | Fix **availability and moves** before large stat inflation | Legacy playbook across all four games | Vol. II 25-Law learnset, move, and ecology gates |
| **Signpost mechanics early** | Introduce **Megas / stones / systems** with clear previews before the first exam boss | XY Legacy early Mega stone pedagogy | Burgh `Mega Scizor` exam + Law 6c/6d Mega Stone reward & pre-obtainability parity ([UNWRITTEN_VS_LEGACY_COMPARISON.md](../../../research/notes/legacy/UNWRITTEN_VS_LEGACY_COMPARISON.md)) |
| **Separate structural vs. feel evidence** | Keep **SQLite/automated structural metrics** distinct from blind playtests | Cross-hack methodology | Audits and docs explicitly separate static/modeled coverage from playtest feel |
| **Transparency on switches** | Document **when** AI switches and what it knows; never use input reading | Unbound FAQ; XY deterministic stack | Published in [BATTLE_AI_PLAYER_FAQ.md](BATTLE_AI_PLAYER_FAQ.md) |
| **Johto Act II dynamic boss levels** | Scale open-order Act II Gyms to live Johto badge count | [UNWRITTEN_VS_LEGACY_COMPARISON.md](../../../research/notes/legacy/UNWRITTEN_VS_LEGACY_COMPARISON.md) | Shipped in `Hook_TrainerParty_Difficulty` (`nds/payload/difficulty_rules.c`) across `kJohtoBaseCaps[jb]` (`72 → 74 → 76 → 78 → 80`) and verified by `Law 1c` |
| **Symmetric Gym & E4 field effects** | Give Gym Leaders and Elite Four rooms readable, symmetric arena effects (damage rules + opening weather) with full Battle Info, AI, and NDS/3DS parity | *Boundless Black 2 Hardcore* by KarasKoa (Live Amplifiers, Silk Canopy, Counterweight), generalized across Unova, Johto, Indigo, Kanto, and Act I without player-only bans | Shared table & rules in `shared/gym_field_rules.h`; battle-start banners in `a/0/0/2[19]`; Gym Guide briefings & Strategy Guide cards |

---

## Rejected (explicit anti-goals)

| Theme | Decision | Why not | Boundless alternative |
| --- | --- | --- | --- |
| **Input-reading AI** | Do **not** implement or hide **player-input-reading** battle AI | Burns player trust | Boundless AI policy hooks (`nds/payload/battle_ai.c`, `shared/battle_ai_policy.c`); documented in [BATTLE_AI_PLAYER_FAQ.md](BATTLE_AI_PLAYER_FAQ.md) |
| **Undocumented switch anti-abuse** | Do **not** ship **opaque switch limits** without guide text | Confuses players when AI stops switching | Documented trainer-side repeat-switch damping in [BATTLE_AI_PLAYER_FAQ.md](BATTLE_AI_PLAYER_FAQ.md) |
| **Silent Hard-only AI buffs** | Do **not** make **Challenge** secretly smarter without stating the rules | Violates fairness transparency | Challenge uses documented full-moveset AI policy, dedicated rosters, `TR3D` spreads, and native `+1..+4` offsets |
| **Unbounded form bloat** | Do **not** drop unaudited forms into story splits | Breaks split power curves and regional identity | Gen 1–9 + 128 Megas/G-Max audited under Vol. II 25-Law gates |
| **Kaizo healing / X-item spam** | Do **not** restore **mid-battle full heals** on story bosses | Turns tactical exams into PP stalls | Held berries and intentional tactical items only |
| **Cap without prep** | Do **not** enforce **hard caps** without coordinating recruitment, evo timing, and mart unlocks | Creates artificial walls | Automated prep-window and readiness audits in [BALANCE_AUDIT.md](BALANCE_AUDIT.md) |
| **Wiki-mandatory bosses** | Do **not** rely on **undocumented** mechanics for mandatory milestones | Punishes in-game exploration | In-game Gym Guides, Battle Scan, Pokédex Strategy UI, and Strategy Guide PWA |
| **1%-only wild grinds** | Do **not** force **1%-only** obtainability for main-dex species | Tedious RNG gating | Law 8c: `>=5%` standard floor + `<2%` Dex curated `1%` ultra-rare tier with `>=5%` phenomenon rescue and zero `2%–4%` band |
| **RNG robbery on AI** | Do **not** give AI **Quick Claw / BrightPowder / OHKO / Double Team** on trainers or facilities | Rewards luck over strategy | Law 3: zero banned RNG items/moves across all trainers and 7,136 Subway/PWT sets |
| **Zero-retype dogma** | Do **not** adopt Legacy’s **0% retype** constraint literally | Vol. II is explicitly a holistic tactical sandbox | 187 3-pillar audited base retypes in Vol. II; Vol. I stays vanilla-faithful |
| **Era-fake mechanics as default** | Do **not** pretend BW2 is Gen 6/9 native | Hides real engine boundaries | Modern moves and abilities integrated cleanly under documented rules |
| **Inverse battles without HUD+AI parity** | Do **not** ship Inverse (or similar type-chart gimmicks) unless Battle Scan and Boundless AI share the same chart | Opaque type-chart mismatch feels unfair | Weather, Terrain, and Trick Room fully supported; Inverse deferred |
| **Second Center cap NPC** | Do **not** add a Center cap-override NPC while Easy already lifts caps | Creates two conflicting sources of truth for caps | Choose Easy at New Game ([LEVEL_CAPS_AND_PREP.md](LEVEL_CAPS_AND_PREP.md)) |

---

## Deferred / open product calls

| Topic | Options | Notes |
| --- | --- | --- |
| **Normal Mode Set + no bag** | Keep Normal on Forced Set + no bag vs. soften toward Legacy “classic Normal” | Easy already provides Shift + Bag + no caps ([UNWRITTEN_VS_LEGACY_COMPARISON.md](../../../research/notes/legacy/UNWRITTEN_VS_LEGACY_COMPARISON.md) §3.3) |
| **Center cap override NPC** | Keep Easy (chosen on New Game) as sole cap-off path | Avoids dual cap state |
| **Mid-run difficulty switching** | Disallowed — difficulty is chosen on New Game and locked to the save | Unova Link / Key System & Memory Link settings removed; Memory Link is always on |
| **Black City / White Forest toggle (TODO)** | Explore how to handle switching between Black City / Black Tower and White Forest / White Treehollow now that Key System is removed | Left as an open gap to revisit after removing Key System |
| **Extreme “Insane” tier** | Keep three-tier Easy/Normal/Challenge vs. add a fourth mode | If ever added, fair rules and parity remain mandatory ([creator_callouts/README.md](../../../research/notes/creator_callouts/README.md)) |
| **In-game mission-log / collectible UX** | Rely on Strategy Guide PWA checklists vs. build a new overworld log | Guide PWA already tracks chapters, dex, and LiveSync |

---

## Related

- Player hub & cap reference: [README.md](README.md) · [LEVEL_CAPS_AND_PREP.md](LEVEL_CAPS_AND_PREP.md)
- AI knowledge FAQ & difficulty knobs: [BATTLE_AI_PLAYER_FAQ.md](BATTLE_AI_PLAYER_FAQ.md) · [DIFFICULTY_ANATOMY.md](DIFFICULTY_ANATOMY.md)
- Doctrine & NDS feature catalog: [DESIGN_PHILOSOPHY.md](DESIGN_PHILOSOPHY.md) · [FEATURE_CATALOG.md](../../nds/FEATURE_CATALOG.md)
- Vol. II vs. Legacy comparison: [UNWRITTEN_VS_LEGACY_COMPARISON.md](../../../research/notes/legacy/UNWRITTEN_VS_LEGACY_COMPARISON.md)
