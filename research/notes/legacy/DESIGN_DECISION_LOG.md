# Design decision log — research carryovers

Explicit **will adopt / will not adopt** decisions from `docs/legacy_research/` cross-hack research (2026-12-15). Grounds Boundless Black 2 Enhanced + Redux against creator-primary sources in [CREATOR_AND_PLAYER_CALLOUTS.md](CREATOR_AND_PLAYER_CALLOUTS.md), [PREP_WINDOW_LEARNINGS.md](PREP_WINDOW_LEARNINGS.md), [BATTLE_AI_DESIGN.md](BATTLE_AI_DESIGN.md), and [TRACKED_HACKS_FULL_REPORT.md](TRACKED_HACKS_FULL_REPORT.md).

This is a living log—not every row is shipped in ROM yet; some are documentation or backlog commitments.

---

## Will copy (aligned with Boundless goals)

| Theme | Decision | Research basis | Boundless posture |
| --- | --- | --- | --- |
| **Prep windows** | Treat each cap as **cap + species + evo/Mega + items + moves**, not a lone number | Heartfelt guides; CharizardMT Discord leads; [PREP_WINDOW_LEARNINGS.md](PREP_WINDOW_LEARNINGS.md) | Audit curriculum windows; publish checklist in [LEVEL_CAPS_AND_PREP.md](../redux/LEVEL_CAPS_AND_PREP.md) |
| **Published caps** | Show **cap ladders where players plan** (guide + in-game milestones) | Heartfelt walkthrough cards; Unbound badge tables in callouts | [docs/redux/README.md](../redux/README.md), Strategy Guide PWA |
| **Deterministic AI** | Enemy AI should be a **learnable evaluator** (KO, status, pivot, switch-in), documented for players | XY Legacy Y Nouveau AI; Axyn deterministic claims; [BATTLE_AI_DESIGN.md](BATTLE_AI_DESIGN.md) | Cascade White AI + Battle Scan; FAQ backlog |
| **Rules-only hard modes** | **Optional extreme modes** change **player rules** (Set, no bag, caps, permadeath)—not secret second trainer tables | Legacy Hard/Hardcore; XY Hard Mode pages | Normal/Challenge split; Challenge uses dedicated rosters **by design** (documented), not silent Normal AI buffs |
| **Honest extreme labels** | Name unfair tiers honestly (**Insane**, **Hardcore**) and point players to fair facilities | Unbound Frontier Demo; RR Hardcore callouts | Challenge Mode copy stresses Set + no bag + tuned bosses; no “gotcha” undisclosed AI |
| **Status / berry economy** | If AI **prioritizes status**, sell **Lum/Sitrus/Chesto** before spikes | XY release video + Coumarine/Snowbelle marts | Mart + field placement audits (backlog) |
| **Anti-Kaizo major trainers** | No **healing-item spam** on Gym/E4/Champion fights | Legacy series from Yellow onward | Law 3 + no enemy mid-battle healing pattern on milestones |
| **Learnsets before BST** | Fix **availability and moves** before large stat inflation | Legacy playbook all four games | Redux 13-Law learnset/ecology gates |
| **Signpost mechanics early** | Scatter **Megas / stones / systems** before first exam boss | Pinsirite pre–Gym 1 (XY Legacy) | Burgh Scizorite parity debate in [REDUX_VS_LEGACY_COMPARISON.md](REDUX_VS_LEGACY_COMPARISON.md) |
| **Separate structural vs feel evidence** | Keep **sqlite stats** and **blind playtests** in different evidence buckets | This research thread | Reports label “documentary” vs “playtest” |
| **Transparency on switches** | Document **when** AI switches aggressively; no myth that it reads inputs | Unbound FAQ mirrors; XY deterministic stack | Player-facing AI FAQ (in progress) |

---

## Will not copy (explicit anti-goals)

| Theme | Decision | Why not | Boundless alternative |
| --- | --- | --- | --- |
| **Input-reading AI** | Do **not** implement or hide **player-input-reading** battle AI | Burns trust; Unbound community FAQ explicitly denies—still rumor-prone | Cascade White deterministic scripts; publish what we do |
| **Undocumented switch anti-abuse** | Do **not** ship **opaque switch limits** without guide text | Unbound Insane switch rules cited only via community mirrors | Document switch scoring; teach counterplay |
| **Silent Hard-only AI buffs** | Do **not** make **Hard/Challenge** secretly smarter without roster or rules change | Legacy: same teams + harder rules | Challenge = separate teams + offsets where intended |
| **ORAS Mega bloat into BW2** | Do **not** import **out-of-era Mega/form bloat** as default content | XY Legacy **rejects** ORAS Megas to keep Kalos identity | Gen 1–9 + 128 Megas/G-Max **audited** under Redux laws—not unlimited gen creep |
| **Kaizo healing / X-item spam** | Do **not** restore **mid-battle full heals** on story bosses | Legacy anti-goal; Kaizo pattern | Held berries + intentional items only |
| **Cap without prep** | Do **not** add **hard caps** without coordinating recruitment, evo timing, and mart unlocks | Heartfelt prep-window thesis | Prep-window audits (backlog) |
| **Wiki-mandatory bosses** | Do **not** rely on **undocumented** mechanics for mandatory milestones | XY Gym Guide / early stone pedagogy | Gym Guides + Battle Scan + PWA |
| **1% wild grinds** | Do **not** reintroduce **1%-only** obtainability for main dex | Legacy still has some; Redux Law 8c | ≥5% standard / 4% curated rare floor |
| **RNG robbery on AI** | Do **not** give AI **Quick Claw / BrightPowder / OHKO / Double Team** on bosses | Law 3; cleaner puzzles than Emerald spice | Explicit zero on milestone trainers |
| **Retype-everything homogenization** | Do **not** pursue Legacy’s **0% retype** rule literally | Boundless mission is tactical sandbox with audited retypes | 170 retypes under philosophy doc—not nostalgia-only preservation |
| **Era-fake mechanics as default** | Do **not** pretend BW2 is Gen 6/9 native | Legacy “era preservation” pillar | Import modern moves/abilities **deliberately** with laws—not cosplay vanilla |
| **Inverse battles without HUD+AI parity** | Do **not** ship Inverse (or similar type-chart gimmicks) until Battle Scan and Cascade White AI share the same chart | Unbound Inverse works because it is telegraphed; opaque chart mismatch is unfair | Weather/Terrain/Trick Room OK; Inverse deferred — [INVERSE_AND_GIMMICK_FIGHTS.md](INVERSE_AND_GIMMICK_FIGHTS.md) |
| **Second Center cap NPC** | Do **not** add a Heartfelt-style Center cap override while Easy already lifts caps | Two sources of truth for “are caps on?” | Mid-run Easy via Key System; [CAP_TOGGLE_SAFETY.md](CAP_TOGGLE_SAFETY.md) |

---

## Open / deferred (needs product call)

| Topic | Options | Research pointers |
| --- | --- | --- |
| **Normal Mode Set + no bag** | Soften Normal vs Legacy “classic Normal” | [REDUX_VS_LEGACY_COMPARISON.md](REDUX_VS_LEGACY_COMPARISON.md) §3.3 |
| **Center cap override NPC** | **Deferred / refuse** unless Easy is insufficient — see will-not above | Heartfelt Issue #23; [PRODUCT_PROPOSALS_REMAINING.md](PRODUCT_PROPOSALS_REMAINING.md) #68 |
| **Downgrade-only difficulty at Centers** | Elite Redux pattern — Key System already allows mid-run step-down | Callouts; PRODUCT_PROPOSALS #69 |
| **Johto Act II dynamic boss levels** | Scale gym teams to `kJohtoReduxCaps[jb]` | Comparison doc Priority 1 |
| **Extreme “Insane” tier** | Add fourth mode vs keep three-tier; if added, fair facility is mandatory | Unbound Insane + Frontier Demo; PRODUCT_PROPOSALS #70 |
| **Mission-log / collectible UX** | Guide checklist vs new overworld Mission Log | PRODUCT_PROPOSALS #58/#92 |

---

## Related

- Ranked implementation backlog: [RESEARCH_ACTION_BACKLOG.md](RESEARCH_ACTION_BACKLOG.md)
- Player cap reference: [LEVEL_CAPS_AND_PREP.md](../redux/LEVEL_CAPS_AND_PREP.md)
- Redux vs Legacy roadmap: [REDUX_VS_LEGACY_COMPARISON.md](REDUX_VS_LEGACY_COMPARISON.md)