# Redux design audit · 16 December 2026

[P3 follow-up](P3_FOLLOW_UP.md) covers the lesson, facility checks and observation status.

> This is the original audit snapshot. For the changes, regression checks and remaining playtest questions, see [the follow-up on all twelve findings](BALANCE_AUDIT.md#follow-up-on-the-twelve-design-findings).

**Recommendation — fix the evidence behind the preparation advice before changing difficulty.** Three tag battles lose an opponent in the strategy audit. The shop directory and progression model disagree about where important equipment is sold. Nine early recommendations already exceed their own modeled budgets. These affect what players can plan around. The data gives no reason for a blanket nerf, a universal wild-level increase or broader bans on Fire and Ice types.

This review covers the current worktree, including the latest item and habitat changes. It introduces no gameplay changes. **Confirmed** means a discrepancy can be reproduced in the supplied data, compiled tables or implementation. **Model** means a result depends on assumptions. **Playtest** means the next decision requires observation. No human blind run, emulator playthrough or 3DS parity run was performed.

## What passed

| Area | Evidence from the current build |
| --- | --- |
| Build and integrity | All 27 Redux NARCs passed verification, including 57 boss overrides, 24 Challenge zone offsets and six facility archives. The Pokédex table and NitroFS checks passed. |
| Species and moves | 1,082 species patches, 301 move patches, 883 learnset patches, 532 evolution edges, 102 stone evolutions and 128 Mega forms checked. The signature rules passed for 140 moves and 154 abilities. The existing kit check passed for 570 fully evolved species. |
| World and rewards | 219 encounter records, 421 retained wild families, 55 retained alternate forms, 20 grottos, 35 trades, 11 gift patches, 122 static script patches, 45 story Mega Stones and 17 boss reward loops. All 100 items in the dedicated HM check passed. That check has a narrower scope than the inventory. |
| Battles | 1,139 trainer records and 3,125 party slots. All three trainer stat tiers passed. The 18 difficulty pairs passed their escalation checks. The facility filter found no remaining banned entries across 7,136 sets. |
| Preparation | 62 milestones, 198 recommended lines, 75 strategy rows, 163 threat rows and 186 reward rows. All 13 doctrine laws and 14 supplementary checks passed with zero current advisories. The gaps below explain why that result needs qualification. |
| Inventory | Re-reading compiled sources with the same extraction rules reproduced every source in the simulation. 841 covered IDs, 111 explicit exceptions, 227 unused records, zero open findings. This verifies parity. Both paths share the same assumptions about accessible shops and scripted grants. |
| Tests | 61 Redux tests across the two gate suites, two native policy tests and 158 web tests passed. Svelte reported zero errors or warnings. Documentation parity passed within its checked fields. |

## P1 · Correct before relying on the guide or retuning fights

### 1. The strategy audit sees only part of five encounters · Confirmed

[Curriculum](../../data/redux/curriculum.json) names one trainer per mode for these fights. [Strategy analysis](../../tools/redux_balance.py) reads that trainer's party and format. [Guide events](../../tools/guide/guide_content.py) identify the other participants and branches.

| Battle | What the audit sees | What it misses |
| --- | --- | --- |
| Castelia Sewers | 342, Single, two opponents' Pokémon | 356 adds Intimidate Sandile with Bulldoze and Tyrogue with Fake Out and two priority attacks. |
| Ingo and Emmet | 732, Single, three Pokémon, zero setup or recovery | 733 adds Escavalier, Slack Off Bellibolt and Bulk Up Gurdurr. Law 11d reports only the sash/Sturdy threat for this fight. |
| Driftveil Harbor tag | 376, Single, two Pokémon | 377 adds Scrappy Pangoro and No Guard Watchog with Mega Kick, Gunk Shot and Iron Tail. |
| Hugh at Undella and Victory Road | 378 and 684, the Emboar branches | 379/380 and 685/686 change both the starter and elemental monkey. |

All seven omitted trainer records still undergo general trainer checks. The gap is in encounter-level strategy, threat and preparation coverage. Model simultaneous enemies as one battle with two parties and model rivals as mutually exclusive variants. Keep the scripted partner separate. Check spread damage, ally immunities, priority and available switches. **Acceptance** — three tag encounters expose 4/6/4 opposing slots, Emmet's setup and recovery register, and each Hugh fight has three separately evaluated branches. Never merge all three starters into one team.

### 2. Shop location and unlock data disagree · Confirmed

The [economy spec](../../data/redux/economy_marts.json) supplies unlocks. The [active directory](../../tools/guide/mart_directory.py) supplies different labels. Both can read identical inventory bytes and still send a player to the wrong place.

| Mart | Economy spec | Directory |
| --- | --- | --- |
| 6 | Aspertia / Floccesy, split 0 | Accumula. Aspertia and Floccesy are listed as 27 and 30. |
| 9 / 28 | Virbank and Castelia / Nimbasa | Castelia / Virbank |
| 13 / 14 | Mistralton / Icirrus or postgame | Icirrus / Opelucid |
| 17 / 18 | Shopping Mall Nine / Lacunosa | Lacunosa / Undella |
| 29 / 31 | Undella / Opelucid or League | Humilau / Lentimas |
| 24 | Mall Nine, split 7, 25 stock entries | Omitted and explicitly skipped by the [directory completeness check](../../tools/guide/build_full_guide.py). |

[Documentation verification](../../tools/verify_docs.py) counts **140** affordable story mart TMs. Restricting the same calculation to configured shops also present in the directory gives **137**. TM158, TM177 and TM189 account for the difference. Each has separate script evidence in Law 9a, respectively script 1321, zone 569/script 1138 and zone 255/script 510. No new missing item follows from this discrepancy.

First trace the actual clerk dispatch, map and badge conditions, especially for early status berries at 6/9, Boots at 13 and Choice items at 31. Confirm 24 by opening the clerk or tracing a reachable call. Neither conflicting label alone settles the destination. Generate all labels, progression stock and guide counts from that mapping. Check both first purchase and return after a tier change. Preserve one-time access separately from renewable access.

### 3. Early affordability and independence tell different stories · Confirmed model results

[Law 2f](../../tools/redux_balance.py) separates families and limited consumables. Its simple-line threshold is ₽10,000. It does not use the current wallet. Law 11e prices each line separately, using two balls at ₽100 each. Nine rows fail that individual test.

| Window | Modeled cash | Individually in budget | Above budget |
| --- | ---: | ---: | --- |
| Cheren | ₽360 | 3/4 | Riolu with TM17 |
| Roxie | ₽2,153 | 2/4 | Koffing and Timburr with TM12 |
| Burgh | ₽5,167 | 2/6 | Fletchinder with TM17, Golbat with TM12, Roggenrola and Drilbur with TM39 |
| Dawn, optional | ₽5,167 | 1/3 | Steelix and Glimmet with TM39 |

Each flagged row charges ₽5,000 plus ₽200. Burgh and Dawn miss by just ₽33. **Do not cut prices on this evidence alone.** A reusable TM can already be owned. Riolu's text offers a healthy pivot instead of Protect. Fletchinder already lists four attacks alongside TM17. Separate core moves from optional alternatives and state which move to replace.

The [income policy](../../data/redux/balance_policy.json) selects one ₽360 school pair for split 0. Later, all six pupils are in the optional trainer pool and training calculation. The three mutually exclusive pairs contribute ₽1,080 to that pool, weighted to ₽270 at 25% completion. A mandatory pair would contribute ₽360 exactly once. This isolated correction adds ₽90 to each later modeled balance and changes both ₽33 results, before accounting for earlier spending.

**Acceptance** — replay each starter branch with a rolling wallet, starting funds, actual gifts, prior purchases, consumables, badge stock changes and reusable machines. Report guaranteed and optional income separately. Produce a legal basic plan at minimum income and a priced upgrade. Distinguish three alternative solutions from three that can be built together.

### 4. The curriculum mixes suggested levels with enforced caps · Confirmed

The [milestone table](../redux/MILESTONES_AND_BOSSES.md) labels its column “Split / Cap”. **27 of 62** target levels occur nowhere in the Normal Redux ceiling ladder in [difficulty_rules.c](../../src/difficulty_rules.c). Examples include Sewers 19 under the pre-Burgh ceiling of 24, Shauntal 60 under 62 and Will 88 under 90. A lower training target can be useful. The discrepancy is in labeling and how the target feeds legality checks.

All **26 split-9 windows** use one ₽441,601 estimate. Supply is accumulated by split. The engine changes caps with Johto badges, Victory Road work state and Hall of Fame flags. Falkner, Bugsy, Whitney, Pryce and Clair scale by order. A single split cannot prove an item precedes a specific gym. A stock list that unions every earlier tier also cannot tell a returning buyer what remains on sale.

**Acceptance** — separate target, current ceiling and effective enemy ace by mode. Easy has no imposed cap. Enumerate the 120 candidate Act II orders, retain only reachable states and test each valid prefix. Gate late items by events. Test before and after Ghetsis, Silver, Lance and Red. Treat each League as a continuous party and resource problem, with actual PC, healing and shopping opportunities. Give rematches distinct windows as proposed in [Rematch and bonus prep](REMATCH_AND_BONUS_PREP.md).

### 5. Seasonal recommendations need explicit fallback routes · Confirmed

The optimizer picks one path. Its season list describes matching rates for that path. Rechecking all methods and rates for the selected recruit at the named location produced four exceptions. Every affected milestone has exactly three lines. The SELECT season control makes a change possible. Retain seasonal identity and tell the player when a change is needed.

| Fight | Finding | Suggested guide fix |
| --- | --- | --- |
| Zinzolin, Opelucid Siege | Route 7 Cubchoo is 20% within winter shimmering grass. Its winter condition is already documented. The all-season Beartic at encounter 34 is split 8, after this split-7 fight. | Keep the winter note. Highlight Drednaw and Tinkaton for players keeping their season. Test a third year-round alternative before promising three. |
| Clair | Dragonspiral exterior Haxorus is absent in winter. | Point to Dragonspiral 2F or 3F, 30% or 20% ordinary grass tables year-round, subject to access. Earlier Axew is another route. |
| Karen | Mt. Mortar Hitmonlee is 20% in spring grass only. | State spring explicitly. Route 33 Tyrogue is 5% all year. Explain its evolution condition and training before recommending it. |
| Hilbert | Burned Tower B1F direct Typhlosion is spring only. | Same-map Cyndaquil is 5% every season. Include the evolution path. |

These are source restrictions. They do not establish impossible battles. Test each season with and without season switching and report the method, chance, prerequisites and earliest usable form.

### 6. Advice can imply an immunity or a benefit the player lacks · Confirmed

The [Sewers Drilbur role](../../data/redux/curriculum.json#L1922) calls it Ground/Steel. Compiled Drilbur is pure Ground. Metal Claw provides Steel coverage without Steel defenses. Koffing's nearby “Poison answer” is accurate but omits its Fire typing. Show both types when discussing defensive switches. Roxie's Growlithe includes Helping Hand in a singles plan. Replace that suggestion with a useful solo action or simply explain Intimidate and Flame Wheel. Generate type labels from the personal record, keep coverage in a separate field and lint ally-only actions against the encounter format.

## P2 · Improve the balance checks before expanding the roster

### 7. Local identity is mostly unmeasured · Model

The hard climate check passed across 881 active method/season pools. The Black 2 balance scan excludes White 2-only records and covers 864 pools with 5,136 species/form entries. Of 271 ordinary grass pools, one is the intentional Ruins of Alph Unown puzzle. **40 of the remaining 270** have confirmed matches for both 60% of probability and three families. **43** have no classified odds. Median unclassified probability is **65%**. The warning logic allows incomplete classifications when unknown odds could close the gap. The other 230 pools are unresolved, not 230 proven placement errors.

Route 6 is a useful control. All four seasons have 100% aligned odds, with six aligned families in spring, summer and autumn and seven in winter. Keep Ponyta unrestricted. Preserve species and form-specific climate requirements. Start [ecology classification](../../data/redux/species_ecology.json) with Mamoswine (24 pools), Larvesta and Druddigon (18 each). Record generalists explicitly, allow multiple plausible habitats and review high-probability slots first. Report confirmed, impossible and unknown outcomes separately for both family count and probability.

### 8. Discovery and immediate usefulness differ · Model and playtest

The [learnset check](../../tools/redux_lib.py) can see historical moves through a level. A caught creature may have forgotten them. The supplemental scan inspects every actual slot level and takes the last four eligible learnset entries. It finds 65 source/species/level combinations across 11 species or forms with no damaging category in that model. These are overlapping level cases, not 65 broken encounters. Ditto, Smeargle and Magikarp illustrate why this should remain a review list.

- Village Bridge surf, Slowbro form 1 at 45–47, shows Psych Up, Belly Drum, Rain Dance and Heal Pulse. Law 2e already credits a 60-power attack by that split.
- Ruins of Alph outside, Elgyem at 12–14, shows Growl, Heal Block, Miracle Eye and Teleport. Psybeam arrives at 15.
- Route 20 dark grass, Sunkern at 8–9, shows Growth, Ingrain, Sleep Powder and GrassWhistle. Ember arrives at 10.

Inspect actual generated moves, Summary relearning, evolution timing and any associated cost before moving attacks. Verify a legal four-slot history through each evolution. Prioritize Slowbro if the native result matches. For intentional support sets, explain the role. Apply the same test to gifts, trades and grotto catches. [Heartfelt's early Staraptite](PREP_WINDOW_LEARNINGS.md) illustrates why discovery, evolution and activation deserve separate dates.

### 9. Late replacements rely heavily on Rare Candy · Model

All 95 pre-split-9 ordinary grass pools have at least one best roll within ten levels of the modeled cap. **119 of 176** split-9 pools lack one, including the Unown puzzle. All 119 receive a single-recruit candy exception. Route 29 Sentret and Sprout Tower 2F/3F Bellsprout each model level 8 to 72 at ₽153,600. Three replacements at that price would cost ₽460,800, above the entire ₽441,601 estimate before other spending. This is a stress case, not a typical team forecast.

Keep peaceful Johto routes low-level. Measure minutes and cash to restore one and three team members after a loss on each branch. Test a repeatable trainer drill or catch-up service if attrition stalls progress. Test the service under Nuzlocke without restoring fainted members. Show affordable partial training to a useful move rather than assuming every catch needs the cap.

### 10. Family diversity overstates first-encounter choice · Confirmed concentration, playtest impact

52 of 62 milestones have exactly three independent families. Nine have fewer than three distinct recommended encounter IDs. Cheren has three of four lines in Floccesy Ranch inner. All four Roxie lines come from Virbank Complex outer and all three Lt. Surge lines from Route 20. Roxie's four species collectively occupy 65% of the ordinary grass table there. That is good access for a standard run. A single first encounter cannot supply all four.

Use the [actual Nuzlocke area lock](../FEATURE_CATALOG.md), which may group multiple encounter IDs. Simulate first encounters, failed catches, starter choice, losses and duplicate rules. Report the chance of having at least one viable response, plus a fallback using a previously guaranteed tool. Do not force three selectable catches into every area.

### 11. Threat coverage can be a single held item · Confirmed model limitation

Of 163 threat rows, **16** rely solely on Heavy-Duty Boots and **three** solely on a list of Cheri Berry, Lum Berry and Parlyz Heal. Normal and Challenge prohibit using Parlyz Heal from the bag during trainer fights. Berries still work. Boots protect their holder and leave hazards in play for teammates. Keep personal protection, prevention and field removal separate. Check holder availability and item conflicts.

[The nine policies](../../data/redux/battle_strategies.json) include rain and Trick Room. Add specific checks for sand, snow, sun, terrain, Tailwind and priority where relevant. Require one valid sequence against the actual setter and payoff, including turn order, immunities, suppression and Mega ability changes. The [Unbound field examples](UNBOUND_HEARTFELT_STATS.md) are a reason to test the interaction before adding more field effects.

### 12. AI documentation and prediction need separate checks · Confirmed and playtest

The [player FAQ](BATTLE_AI_PLAYER_FAQ.md) describes deterministic behavior, links an obsolete source filename and answers the difficulty question too broadly. [Battle AI](../../src/battle_ai.c) uses random rolls for some switching and scoring decisions. Its [knowledge policy](../../src/battle_ai_policy.c) filters moves with PP remaining. Easy sees revealed moves, Normal adds unrevealed moves matching the opponent's type, and Challenge can consider the full usable-PP set in those checks. This is move knowledge, not evidence of reading player inputs.

The setup speed helper recognizes Scale Shot and Trailblaze but omits Aqua Step, compiled move 872. Chuck's Quaquaval uses it in trainer 1059. The opponent KO check doubles projected incoming damage when the user remains slower. Test a speed of 100 against 120 before and after a successful boost, plus misses, blocks and Trick Room. Trace whether that scoring path runs for Aqua Step before claiming a bad in-game choice. Derive an explicit list of supported speed effects and add native policy fixtures.

## P3 · Experiments worth running after the corrections

- **Teach one tactical item.** Gym setup rates already sit inside the intended band at 32.4% Normal and 31.8% Challenge. Zero of 746 audited held-item rows use Power Herb. Following [Heartfelt Morty](UNBOUND_HEARTFELT_STATS.md), try one optional post-Skyla demonstration with a visible clue, a legal defensive response and a useful reward. Verify the AI actually takes the accelerated turn. Avoid raising setup density just to hit a quota.
- **Reward a lesson.** Use [Unbound's challenge and equipment example](UNBOUND_HEARTFELT_STATS.md) to select an optional fight whose reward enables the tactic just demonstrated. Measure whether the player can use it before the next major test. Label the 12 [legacy souvenirs](ITEM_OBTAINABILITY.md) as collectibles in player-facing descriptions, especially the Pass inside Mt. Silver.
- **Audit facility substitutions in context.** The [Legacy facility review](FACILITY_FAIRNESS_AUDIT.md) supports the existing anti-RNG pass. After replacements, test move locks, status-only sets, disabled item combinations and doubles partners. Sample early, middle and streak-end opposition. Give rematches a distinct reason to replay beyond higher stats.
- **Close the research loop.** [Backlog 71–72](RESEARCH_ACTION_BACKLOG.md) still needs blind runs. Record entry level, cash, retries, catch-up time, what the player understood before the first turn and which tool they actually used. Recheck item 75 against the available build path. Item 91 marks a proposal complete while dialogue implementation remains open. Track proposal, compiled change and observed behavior separately.

## Verification and next decisions

1. **Correct the inputs.** Resolve clerk dispatch, branch IDs, partner rosters, caps and guaranteed payouts. Re-run with only those changes. Preserve the existing balance until the corrected report identifies a real shortage.
2. **Test the player paths.** Prioritize three starter branches through Burgh, all three tag fights, seasonal sources, nonlinear Johto and both League gauntlets. Compare Normal and Challenge. Use Easy as the uncapped control. Include a no-season-change run and a first-encounter run.
3. **Change the smallest lever.** If a response is present but obscure, improve the clue. If reachable but unaffordable, adjust the earliest source or price. Change a roster only after confirming that practical counterplay is missing. Repeat the same scenarios after each intervention.

Run from the repository root after building the current Redux ROM. The supplemental command emits evidence and makes no edits to game data. Run the prerequisite commands successfully first to avoid reading stale reports.

```sh
make audit-items audit-redux verify-redux verify-docs
make test-redux test-web
PYTHONPATH=. .venv/bin/python3 -m unittest tests.test_battle_ai_policy tests.test_redux_abilities
PYTHONPATH=. .venv/bin/python3 tools/audit_redux_design.py > build/redux_design_audit.json
```

The [supplemental scanner](../../tools/audit_redux_design.py) emits the shop crosswalk, TM difference, direct recruit season gaps, type-label candidates, budget failures, school payouts, habitat coverage, replacement counts, stock-only threats and initial-move screening cases. Narrative findings also use source review. The scoped role parser only checks labels beginning with a type followed by “answer”. The ROM SHA-256 for this review was `f9b57f7a2ecd15d4c9a99d58f75e180e6ba9225847b034cd9180940b43549159`.
