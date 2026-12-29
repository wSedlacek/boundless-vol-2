# Pokémon Heartfelt Gold — Design Research for Boundless

Research date: 2026-12-15. Primary-source documentation review of Trinsic64's Heartfelt Gold v1.0.15, not a local build, source audit, or playtest. This is the HeartGold Retiled successor, not Sacred Gold or a Legacy-series entry. Version-specific claims below follow the project's current documentation rather than promotional feature counts.

## What specifically stands out

### 1. Presentation targets real DS screens as well as upscaled emulation

v1.0.15 distributes a default camera patch for upscaled PC emulation and a Zoomed In patch for DS hardware/native-resolution emulation. Its release notes report matching audited builds, boot/continue checks with a copied save, and a difference limited to Camera 0. [v1.0.15 release notes](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/RELEASE-NOTES-HEARTFELT-v1.0.15.md).

**Boundless application:** assess readability on native DS resolution and the 3DS port independently. A view that looks good enlarged may make actors or landmarks too small on hardware. Prefer runtime configuration if feasible; adding patch variants also adds release and support work. This is a validation lesson, not a recommendation to alter our camera immediately.

### 2. Guides explicitly identify their release and underlying data

The guide index ties its interactive Pokédex to v31 move/ability tables and includes trainer, evolution, encounter, and shop data. Static encounter documentation includes script-bank identifiers. It explicitly warns that older Retiled walkthrough/item guides need fresh audits and that the v7 draft is not a patch-specific guide. [Guide index](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/Docs/Guides/README.md).

**Why interesting:** documentation distinguishes extracted configuration, reviewed event behavior, and obsolete material. For Boundless, expose the build identity behind guide data and keep old research separate from current implementation status. In particular, older comparison documents contain recommendations that the current feature catalog already marks as shipped.

### 3. Progression rewards provide preparation tools

Hoenn starters receive their matching Mega Stones at creation; the Mega Ring has a separate documented Oak-event source. Three free Blackthorn tutors collectively offer 158 moves and filter by the selected Pokémon's compatibility. Victory scripts update EXP caps, including through the League. [Gameplay features](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/Docs/Guides/HG-Engine-Features.md).

**Boundless application:** distinguish owning a Mega Stone from being able to activate it when auditing boss/player parity. Evaluate preparation through the actual player path: acquisition, unlock, compatibility, cost, and use. A large tutor list is useful only if players can find and use relevant options at the intended point.

### 4. EXP sharing and evolution shops are explicit progression systems

Earlier release notes document a persistent EXP All toggle through the Exp. Share: participants get full calculated EXP, eligible non-participants half, with existing caps/scaling still applied. They also specify Armor unlocks after Gym 5 and Urshifu scrolls after Gym 6, expanded department-store stock, and lower prices. [Release history, v1.0.6](https://github.com/Trinsic64/Heartfelt-Gold/releases/tag/heartfelt-v1.0.6).

**Boundless application:** audit replacement-team preparation as a complete loop rather than judging only wild levels. Verify that a newly available family can obtain its evolution item, learn a functional kit, and reach the cap without excessive work. Exact Heartfelt EXP behavior is documented for that release; it should not be assumed to describe every later build without checking.

### 5. Expanded item IDs exposed a concrete integration failure

v1.0.8 reports fixing incompatibility between hg-engine expanded items and DSPRE event numbering by using explicit grant scripts for affected pickups and replacing other rewards. It also corrected encounter and sprite-placement issues. [Release history](https://github.com/Trinsic64/Heartfelt-Gold/releases).

**Boundless application:** an item being present in a table does not prove that an overworld event awards the same item. For selected expanded evolution/Mega items, trace intended reward → event operand → received item → bag display → successful use. Validate old saves with already-collected flags as well as fresh saves. This suggests an event integration check alongside our data gates, without claiming the same bug exists here.

## Focused follow-up: intentional caps and item placement

### Player feedback motivating the investigation

CharizardMT, in feedback supplied by the user (21:05; date/version unspecified), praises item placement and calls Heartfelt Gold's use of caps particularly intentional. Treat this as a player-experience lead, not proof of creator intent or a controlled comparison. The item-placement remark may refer to Unbound in the preceding conversation; it should not be attributed exclusively to Heartfelt Gold.

### Follow-up feedback: perceived late-game jumps and Johto stagnation

In the user-supplied 21:15–21:16 exchange, CharizardMT recalls a jump from the 50s to 74 after Marlon and a lack of Johto caps; Will describes the tension between keeping New Bark's wild Pokémon low-level and supplying enough trainer EXP for Johto Gyms. The played build/layer/mode is unspecified, so this is experience feedback rather than a verified defect in current Unwritten base.

The current [`nds/payload/difficulty_rules.c`](../../../nds/payload/difficulty_rules.c) distinguishes the layers: Unwritten base Normal uses Marlon cap 52, late-story cap 57 before the Ghetsis flag, and League cap 62. Its Johto branch explicitly uses badge-based caps starting at 66, with separate Victory Road, League, and Red states. Layer 1 follows a different branch that can return cap 74 before the Unova Hall of Fame and has its own Johto ladder. These are source-code observations, not a replay of the reported build.

**Research priority:** examine EXP pacing and recruitment separately from the existence of caps. Low-level local wildlife can preserve the feel of New Bark while regional trainers sustain the Champion's progression, provided newly caught team members have a discoverable, affordable catch-up path. Audit trainer EXP between milestones, expected player levels on arrival, and replacement-team preparation time. A smoother cap array alone does not establish that those parts work. Also audit Johto's late transitions rather than assuming every large jump is solved.

### Caps define a preparation window

The current feature guide documents **post-victory** cap updates: Johto progresses through 24, 29, 34, 38, 42, 45, 50, and 65. These are the caps set after Falkner through Clair, not their own ace levels or the caps on entering those fights. Selected League wins also advance the cap. [Current cap settings](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/Docs/Guides/HG-Engine-Features.md).

Cross-reading the current trainer tables gives concrete examples:

- After Falkner, cap 24 accommodates regular Bugsy's level-22 ace and bonus Bugsy's level-24 ace.
- After Bugsy, cap 29 accommodates regular Whitney's level-27 ace and bonus Whitney's level-29 ace.
- After Whitney, cap 34 accommodates regular Morty's level-32 ace and bonus Morty's level-34 ace.

The regular and bonus teams are distinct parties, not just a numerical level increase. [v1.0.15 trainer tables, IDs 21/739, 30/740, 31/741](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/Docs/Guides/Trainer-Guide.md).

**Interpretation:** these examples provide room to prepare for the ordinary badge battle while keeping a harder optional target within the same leveling window. Copying a rule that every cap must equal the next regular ace would miss this relationship. This does not establish that every stage uses the same margin, or that the cap was chosen for this reason by the creator.

### The transition itself is part of the design

The upstream script audit associates victory cap updates and optional bonus branches with actual map/script references; several bonus branches heal the party first. It explicitly says conditional triggers were not all played through. [Scripted trainer audit](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/Docs/Player-Guide/site/Scripted-Trainer-Audit.md).

For Boundless, check the entire sequence: incoming cap, regular fight, victory update, healing, optional challenge, and next route. In particular, test whether unlocking a higher cap before a bonus fight lets players trivialize it, whether declining preserves access, and whether losses or reloads leave the cap in the intended state. These are investigation questions, not verified Heartfelt behaviors.

### Follow-up: early pieces, later power (Starly example)

In the user-supplied 21:43–21:44 exchange, CharizardMT describes getting **Starly and its stone before the 3rd gym**, with the **cap delaying full use until after**. Will asks how the game decides which cap window a stone evolution belongs in.

Guide/export cross-check (v1.0.15 tables — documentary, not a playthrough):

- **Starly** appears on **Route 32** grass (Lv ~10). [Wild encounter guide](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/Docs/Guides/Wild-Encounter-Guide.md)
- Evolution is **level-based**, not stone: Starly → Staravia **Lv 14**, Staravia → Staraptor **Lv 34**. [Evolution guide](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/Docs/Guides/Evolution-Guide.md)
- The early “stone” in the wild/item data is **Staraptite** (Mega Stone: wild held / dept-store stock), not an evolution stone. Mega Ring is a separate Oak/Pokédex unlock. [Item locations / marts exports](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/Docs/Player-Guide/site/)
- Cap ladder after Falkner/Bugsy/Whitney: **24 → 29 → 34**. Staraptor’s Lv 34 requirement lines up with the **post-Whitney** cap (3rd Johto gym in guide order). Before that, cap 29 blocks the final evo.

**Answer to “how does it know which cap?”:** documented Heartfelt sources show **no automatic mapping** from stone/Mega items onto cap windows. Placement is content design: encounter + item timing + evo level + post-gym cap numbers are chosen so players can **collect early** and **activate later**. True `EVO_STONE` lines are not themselves level-gated by the cap (they evolve at the Pokémon’s current level); the Starly case is the stronger pattern of **level-evo threshold ≈ upcoming cap**, with Mega pieces possibly available even earlier.

Treat CharizardMT’s read as playtest flavor confirming that pattern feels intentional; it is not a creator changelog quote.

In the same thread (21:47–21:49), CharizardMT adds that **moves are placed well too**, and that caps + items + moves together felt balanced. Treat that as another player-experience lead about **prep-window completeness**, not a TM-by-TM audit. Documentary cross-checks already show early-route move tools sitting beside species/item prep (e.g. Route 32 ground **TM009** near Starly / Life Orb / Shell Bell evidence in the v22 pickup export)—useful as a study template: for each boss window, ask which **learnset milestones, TMs, and tutors** unlock inside the same incoming cap, not only which mons and stones exist.

### Item placement needs current event evidence

The upstream Markdown item guide is explicitly historical and warns that pickups, shop stock, and held sources have not been fully rechecked. Its old coordinate tables cannot establish current progression accessibility. [Historical item guide warning](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/Docs/Guides/Item-Locations.md).

A useful placement study should record, for each selected boss: the available species, reachable evolution/held items and TMs, their access requirements, and the first battle where they matter. Distinguish mandatory pickups, optional exploration, purchases, and random held-item hunting. Check both acquisition and successful use. Ask whether exploration unlocks a new tactical option before the relevant fight, and whether that option remains worthwhile afterward.

**Boundless takeaway:** evaluate a cap together with the tools available below it. Candidate gate coverage is a progression-state audit linking boss requirements to reachable counters, legal evolutions, usable moves, and obtainable items. Keep that structural audit separate from blind-playtest evidence about pacing and discovery. This follow-up does not justify changing our cap numbers yet.

## Suggested evaluation order

1. Reconstruct cap transitions alongside regular/bonus battles and reachable preparation tools.
2. Add release/build provenance to generated guide exports wherever absent.
3. Pick representative expanded-item rewards for end-to-end event checks.
4. Audit early Mega ownership versus actual activation timing.
5. Review native-resolution readability and replacement-team preparation in existing test workflows.

The upstream repository acknowledges unfinished map polish; redesigned maps are not evidence of verified collision or transition quality. [Project README](https://github.com/Trinsic64/Heartfelt-Gold).

No assets were copied and no mechanics changed. These are candidate lessons for [Boundless's current feature set](../../../docs/nds/FEATURE_CATALOG.md), subject to [our doctrine](../../../docs/unwritten/reference/DESIGN_PHILOSOPHY.md).
