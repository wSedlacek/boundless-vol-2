# Pokémon Heartfelt Gold — Online Commentary Research

Research conducted **2026-12-15** (sources checked through project **v1.0.15**, GitHub `main` as of Dec 2026).  
**Label key:** `[creator]` = Trinsic64 / Heartfelt Gold team primary docs or @Trinsic72 posts; `[community]` = players (Reddit, GitHub issues); `[secondary]` = press/fan aggregators paraphrasing primary material (not independent playtests unless noted).

**Named players in public posts:** No **CharizardMT** (or similar) appearances found in indexed Reddit/GitHub/X/Hackdex commentary; any CharizardMT feedback on caps/items lives outside this public corpus (see Boundless internal notes separately).

---

## What have Trinsic64 and official docs said about level caps, bonus fights, item grants, guides, cameras, and design goals?

### Takeaway

Heartfelt Gold treats **post-victory EXP caps** as the core Johto pacing lever (24→100 schedule documented in scripts), pairs them with **optional Center NPC overrides** (v1.0.4+), **EXP All under the same cap** (v1.0.5+), **story-gated mart unlocks** for evolution items, **optional bonus leader/E4 parties** (often with pre-fight heals), and a **versioned interactive player guide** with dual camera ROM builds—not a fixed “hardcore only” ruleset.

### Cited Findings

#### Level caps & EXP pacing

- `[creator]` v1.0.0 shipped with a **“variable-driven level cap”** alongside National Dex, reusable TMs, forgettable HMs, and expanded marts — [RELEASE-NOTES-HEARTFELT-v1.0.0.md](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/RELEASE-NOTES-HEARTFELT-v1.0.0.md) (2026, first Heartfelt-branded release).
- `[creator]` **Gym and League victory scripts raise the EXP cap** (only while current cap &lt; 100). Documented **post-victory** values for v1.0.15: Falkner/Bugsy/Whitney/Morty → **24, 29, 34, 38**; Chuck/Jasmine/Pryce/Clair → **42, 45, 50, 65**; first League (Will→Lance) → **67, 68, 70, 70, 72**; Kanto leaders Surge→Blue → **74–94**; postgame Karen/Lance → **98, 100** — [HG-Engine-Features.md](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/Docs/Guides/HG-Engine-Features.md).
- `[creator]` v1.0.4 added an **optional Level Cap NPC in 24 Pokémon Centers** (Johto + Kanto): view cap, set to **100 to disable**, restore badge-based cap, adjust ±1 (range 1–100). Release notes note **NPC interactions were not yet playtested in game** at ship — [RELEASE-NOTES-HEARTFELT-v1.0.4.md](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/RELEASE-NOTES-HEARTFELT-v1.0.4.md) (Nov 2026).
- `[creator]` @Trinsic72 on **resetting default cap** (Nov 2026): *“To refresh the Level Cap settings to Default Level Cap: Disable Level Cap -> Enable Level Cap”* — [nitter mirror of @Trinsic72](https://nitter.gq/Trinsic72) (post dated Nov 2, 2026 in index).
- `[creator]` v1.0.7 **“Fixed Gyms automatically setting the level cap”** when the player had disabled it; release text also cites **Dragon’s Den encounters**, **new camera views**, and continued optional Level Cap NPC — [GitHub Releases v1.0.7](https://github.com/Trinsic64/Heartfelt-Gold/releases/tag/heartfelt-v1.0.7) (Nov 5, 2026).
- `[creator]` @Trinsic72 (Nov 5, 2026): *“Also fixed Gym Leaders automatically enabling the Level Cap when the Player has disabled it.”* — [nitter @Trinsic72](https://nitter.gq/Trinsic72).
- `[creator]` @Trinsic72 on v1.0.13 (Nov 10, 2026): *“Set Level Cap somewhat through Kanto”* and *“Kanto Gym Leaders Levels Increased”* — [nitter @Trinsic72](https://nitter.gq/Trinsic72).
- `[creator]` **EXP All** (v1.0.5): toggle via **Exp. Share** in bag; fighters full EXP, healthy non-Egg non-fainted bench **half**; setting persists on save; **“Existing level scaling and level caps still apply.”** Automated tests cited for eggs/fainted/held Exp. Share compatibility — [RELEASE-NOTES-HEARTFELT-v1.0.5.md](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/RELEASE-NOTES-HEARTFELT-v1.0.5.md).
- `[creator]` **Preparation / recruitment windows via marts** (v1.0.5 release notes): **Auspicious & Malicious Armor unlock after Gym 5**; **Scroll of Water & Scroll of Darkness after Gym 6**; cheaper mart prices; Mega Stones, Evo Stones, Nature Mints in department stores — same source as above.
- `[secondary]` Trailer/feature marketing (aggregating author claims): **“Level Cap applied throughout Johto”** — [GameRant summary of Oct 31, 2026 trailer](https://gamerant.com/pokemon-heartgold-soulsilver-multi-region-heartfelt-gold/) (Nov 14, 2026). Treat as promotional framing, not a separate design spec.

#### Bonus fights & difficulty framing

- `[creator]` Hackdex page copy (author-attributed on Hackdex): **“Increased Trainer Difficulty”**, **“Optional Level Caps”**, **“Optional Bonus Battles for Gym Leaders, Elite 4 & Champion”** — [hackdex.app/pokemon-heartfelt-gold](https://www.hackdex.app/hack/pokemon-heartfelt-gold) (v1.0.15; page updated Nov 13, 2026).
- `[creator]` **Bonus teams are separate trainer IDs/parties**, not level bumps on the main team (e.g. Falkner main ID 20 vs bonus ID **738** with different species/sets; Bugsy **21** vs **739**) — [Trainer-Guide.md](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/Docs/Guides/Trainer-Guide.md).
- `[creator]` **Scripted trainer audit (v1.0.15):** *“Several bonus-battle branches heal the party before the optional challenge.”* Gym/League scripts update caps; audit **did not play through every conditional branch** — [Scripted-Trainer-Audit.md](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/Docs/Player-Guide/site/Scripted-Trainer-Audit.md).
- `[creator]` v1.0.13 player guide scope: documents **59 changed parties** including League, Kanto gyms, **bonus teams**, and **level 90 Gym rematches**; walkthrough shows **Gym → Leader → Bonus Battle** order — [RELEASE-NOTES-HEARTFELT-v1.0.13.md](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/RELEASE-NOTES-HEARTFELT-v1.0.13.md) (Nov 2026).
- `[creator]` @Trinsic72 v1.0.13 changelog snippet (Nov 10, 2026): *“Rescripted Bonus Battle (Healing Fade Screen)”*; *“Fixed Bonus Battle Gym's when no room for TM's”* — [nitter @Trinsic72](https://nitter.gq/Trinsic72).
- `[creator]` Guide structure separates **first eight-badge E4 run** from **postgame second E4 run + five bonus battles** (post–Gym #16 Blue) — [Docs/Player-Guide/README.md](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/Docs/Player-Guide/README.md).

#### Items & grants

- `[creator]` v1.0.8 **explicit grant scripts** for hg-engine items that broke on DSPRE ground pickups: *“Expanded items that could not be picked up through the event item numbering are now given through explicit scripts. Other ground rewards have been replaced with suitable items.”* — [RELEASE-NOTES-HEARTFELT-v1.0.8.md](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/RELEASE-NOTES-HEARTFELT-v1.0.8.md).
- `[creator]` Historical **[Item-Locations.md](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/Docs/Guides/Item-Locations.md)** is **Retiled Expansion v6**, not audited for Heartfelt; current shop settings pointed to **HG-Engine-Features.md** and `mart.c`.
- `[creator]` v1.0.15 README/release: **Syrupy Apple** restored Goldenrod Dept. Store 2F (₽1,000 per features guide); starters **Treecko/Torchic/Mudkip** each get matching **Mega Stone** at creation — [README.md](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/README.md), [HG-Engine-Features.md](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/Docs/Guides/HG-Engine-Features.md).
- `[creator]` Hackdex feature line: **“Infinite Rare Candies (Not explicitly granted to Players)”** — engine affordance, not a story grant — [Hackdex](https://www.hackdex.app/hack/pokemon-heartfelt-gold).

#### Guides, cameras, project goals

- `[creator]` README positions Heartfelt as **HeartGold Retiled + reworked encounters/trainers + scripted statics + hg-engine QoL**; invites feedback on what worked/looked odd; **WIP** with visual glitches expected — [README.md](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/README.md).
- `[creator]` **Interactive player guide** (v1.0.15): online + offline ZIP; covers both camera variants, trainer parties, caps on walkthrough cards, marts, evolutions — [Docs/Guides/README.md](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/Docs/Guides/README.md).
- `[creator]` **Dual ROM patches**: Default (zoomed out / PC upscaling) vs **Zoomed In** (DS hardware / native res); v1.0.15 adds **dynamic cameras** in some areas — [README.md](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/README.md), [RELEASE-NOTES-HEARTFELT-v1.0.15.md](https://github.com/Trinsic64/Heartfelt-Gold/releases/tag/heartfelt-v1.0.15) (Nov 13, 2026).
- `[creator]` v1.0.0 scope statement: **87 scripted static encounters**, broad Johto/Kanto trainer/encounter rework; owner did **small playthrough** before first release; static reachability still needs broader checks — [RELEASE-NOTES-HEARTFELT-v1.0.0.md](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/RELEASE-NOTES-HEARTFELT-v1.0.0.md).
- `[creator]` @Trinsic72 (Nov 12, 2026): no **“Official”** third-party `.nds` download sites; patches **only GitHub** (then Hackdex listing) — [nitter @Trinsic72](https://nitter.gq/Trinsic72).

### Inferences

- Caps are **milestone rewards** (post-gym), not pre-gym gates in the documented table—prep time is the route segment **until the next cap rises**.
- **Optional** bonus fights and **optional** cap disable/NPC tuning signal intent to support both “curated challenge” and “vanilla-ish grinding” without forking the ROM.
- **Mart unlocks tied to badge count** are the documented way evolution-heavy teams stay viable under caps (armor/scrolls after Gyms 5–6).
- Item placement credibility for players depends on **explicit scripts** post-v1.0.8; legacy coordinate guides are explicitly untrusted.

### Gaps

- No creator prose explaining **why** specific cap numbers (e.g. Clair **65** jump) were chosen—only script-derived tables.
- **Trinsic “AI usage” explanation post** referenced by a Reddit reply was **not recovered** in this search — [FAQ aggregator note](https://pokemonheartfeltgold.org/faq/) (secondary, Nov 9, 2026).
- **PokéCommunity / public Discord mirrors:** no invite or indexed design threads found; [community aggregator](https://pokemonheartfeltgold.org/community/) reports **~4 Reddit threads** as of Nov 9, 2026 and a **removed** r/RomHacks post (not linked).

---

## What do players praise or criticize (caps, items, challenge, guides)?

### Takeaway

Public **player** discourse is **thin** as of late 2026: almost no Reddit praise/criticism of caps or item pacing; reported pain points are **stability** (cave/Ultra Space freezes), **level-cap toggle bugs** (fixed per author), and **emulator/camera patch mismatch**—not difficulty balance essays.

### Cited Findings

#### Praise / positive design callouts

- `[secondary]` Press recap of trailer feature list repeats author selling points (**bonus battles**, **level cap in Johto**, static legendaries) but is **not player testimony** — [The Daily Game News](https://thedailygame.news/story/2026-11-14-pokemon-heartgold-rom-hack-heartfelt-gold-adds-1-000-catchable-pokemon--71fcabf7) (Nov 14, 2026).
- `[secondary]` PokeHackDex (author copy): positions hack as **“new way to experience Johto and Kanto”** with caps/bonuses as headline features — [pokehackdex.com](https://pokehackdex.com/romhacks/pokemon-heartfelt-gold/) — promotional, not reviews.

#### Criticism / friction

- `[community]` GitHub **#23** (flyingaxolotlz, opened Nov 4, 2026): *“So I turned off level caps and when I beat a gym, it would turn on”* — [Issue #23](https://github.com/Trinsic64/Heartfelt-Gold/issues/23).
- `[creator]` Trinsic64 reply (Nov 5, 2026) on #23: *“That is addressed in the upcoming release”* (v1.0.7 per release notes) — same issue URL.
- `[community]` **r/Delta_Emulator** thread (linked via secondary review page, checked Nov 9, 2026): one report that a **legendary cave blacks out and freezes** on Delta; separate comment that only the creator can answer **AI usage**, citing a missing older post — [review aggregator](https://pokemonheartfeltgold.org/review/) → primary thread not fully indexed here.
- `[community]` GitHub issues list (aggregated secondary): open reports include **Suicune capture freeze (#52)**, **Ultra Space black screens (#31, #36)**, **box open crash on 3DS (#57)**, touch UI stalls (#20), egg battle freeze (#35) — [crashing aggregator](https://pokemonheartfeltgold.org/crashing/) citing GitHub Issues (Nov 9, 2026).
- `[creator]` @Trinsic72 v1.0.13 note (Nov 10, 2026): *“Save Importing becoming less stable, flickering white screen becoming more frequent 😬”* — author-flagged regression risk — [nitter @Trinsic72](https://nitter.gq/Trinsic72).

#### Caps / difficulty specifically

- `[secondary]` Early review index (Nov 9, 2026): **“Do players like the level cap? The trailer advertises it. I do not have a review that scores that feature.”** — [pokemonheartfeltgold.org/review/](https://pokemonheartfeltgold.org/review/).
- `[secondary]` Same page: **no magazine/blog review** located; sample = **2 Reddit comments** + trailer.

### Inferences

- **Community validation of “intentional caps” or “great item placement” is not present** in discoverable Reddit/GitHub commentary through Dec 2026; design reception is mostly **creator documentation + trailer marketing**.
- Player-facing **challenge talk** in public channels is overshadowed by **ROM patch literacy** (camera variant, save import) and **crash reports**.

### Gaps

- **r/PokemonROMhacks** release-trailer thread** (Oct 31, 2026)** cited by press but **not fetched** in this pass—comment volume unknown.
- No PokéCommunity threads found for **Heartfelt Gold** specifically (search noise from unrelated “Heartfelt” products).
- **CharizardMT** not in public corpus; user-local praise on caps/items is **out of scope** for this file.

---

## Which callouts are concrete enough for Boundless Black 2 Johto/Unova leveling & recruitment design?

### Takeaway

Use Heartfelt as a **reference implementation** for: (1) **published cap ladder + walkthrough visibility**, (2) **badge-gated mart unlocks** aligned to caps, (3) **distinct optional bonus parties with heal gates**, (4) **EXP share under cap**, and (5) **honest guide versioning**—not as proof that players universally want HG’s exact numbers.

### Cited Findings (design-transferable)

- `[creator]` **Document caps where players plan** (walkthrough cards + CSV + feature md)—reduces “hidden rules” complaints; Boundless analogue: strategy guide / Unwritten base docs showing **post-badge cap** vs **boss levels** — [RELEASE-NOTES-HEARTFELT-v1.0.13.md](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/RELEASE-NOTES-HEARTFELT-v1.0.13.md), [HG-Engine-Features.md](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/Docs/Guides/HG-Engine-Features.md).
- `[creator]` **Large cap step after Clair (50→65)** creates a **wide preparation band** before League; compare to Boundless Johto/Unova jump concerns (e.g. late-split jumps) — cap table in HG-Engine-Features.
- `[creator]` **Gym 5/6 mart unlocks** pair **recruitment/evolution tools** to badge progress while EXP is still capped—template for **when** Unwritten base should expose Armor/scroll analogues relative to caps — [RELEASE-NOTES-HEARTFELT-v1.0.5.md](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/RELEASE-NOTES-HEARTFELT-v1.0.5.md).
- `[creator]` **Bonus battles**: separate parties + documented **pre-heal** + guide order **Gym trainers → Leader → Bonus** → audit scripted sequence (cap update timing vs optional fight) — [Scripted-Trainer-Audit.md](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/Docs/Player-Guide/site/Scripted-Trainer-Audit.md), [Player-Guide README](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/Docs/Player-Guide/README.md).
- `[creator]` **Level 90 Dojo rematches** as **postgame EXP sink** separate from story bonuses—distinction between **main path**, **optional bonus**, and **rematch cohort** — v1.0.13 release notes.
- `[creator]` **EXP All + cap**: bench gets half EXP but **cannot bypass cap**—relevant if BB2 toggles wide sharing while keeping Edge/cap doctrine — [RELEASE-NOTES-HEARTFELT-v1.0.5.md](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/RELEASE-NOTES-HEARTFELT-v1.0.5.md).
- `[creator]` **Item grant honesty**: mark outdated pickup guides; use **script-granted** items when engine/event IDs break—aligns with BB2 audits of reachability vs raw data rows — [Item-Locations.md](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/Docs/Guides/Item-Locations.md), [RELEASE-NOTES-HEARTFELT-v1.0.8.md](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/RELEASE-NOTES-HEARTFELT-v1.0.8.md).
- `[creator]` **Player-selectable cap override** (disable to 100, restore default, ±1) while story still advances caps on gym win—design question for BB2: if offering cap toggle, **prevent gym scripts from re-enabling** without player intent (Heartfelt fixed this in v1.0.7) — [Issue #23](https://github.com/Trinsic64/Heartfelt-Gold/issues/23), [v1.0.7 release](https://github.com/Trinsic64/Heartfelt-Gold/releases/tag/heartfelt-v1.0.7).
- `[creator]` **Camera/guide parity**: two ROM builds differ only in **Camera 0**; guide `release.json` tracks both—BB2 cross-platform docs should state which build matches which viewport — [README.md](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/README.md).

### Inferences

- Heartfelt’s **intentional pacing** is evidenced primarily by **data + scripts + guide transparency**, not by loud community praise—BB2 should validate caps through **playbooks** (prep window length, evolution item timing) similar to Heartfelt’s published tables.
- **Optional challenge layers** (bonus fights) work best when documented as **distinct parties** and when **healing/cap state** is scripted predictably—matches Boundless audit questions already noted in internal Heartfelt research.
- Lack of public player essays means BB2 should **not** treat Heartfelt’s cap curve as community-validated; treat it as **one hg-engine reference**.

### Gaps

- No public player comments comparing Heartfelt caps to **Unbound**, **Run & Bun**, or **BB2**—no competitive consensus to import.
- Trailer/press **“throughout Johto”** cap wording vs **Kanto cap extension** in v1.0.13: exact player-facing explanation outside script tables not found.

---

## Appendix: Quotable creator snippets (short)

| Date (2026) | Speaker | Quote / paraphrase | Label | Source |
| --- | --- | --- | --- | --- |
| Nov 2 | @Trinsic72 | Default cap reset: **Disable Level Cap → Enable Level Cap** | creator | [nitter](https://nitter.gq/Trinsic72) |
| Nov 5 | @Trinsic72 | Fixed gyms **re-enabling** cap after player disabled it | creator | [nitter](https://nitter.gq/Trinsic72) |
| Nov 10 | @Trinsic72 | v1.0.13: **bonus battle heal fade**; level cap **through Kanto** | creator | [nitter](https://nitter.gq/Trinsic72) |
| Nov 12 | @Trinsic72 | **No official** third-party `.nds` sites | creator | [nitter](https://nitter.gq/Trinsic72) |
| Nov 5 | Trinsic64 | Issue #23 cap re-enable: **addressed in upcoming release** | creator | [GitHub #23](https://github.com/Trinsic64/Heartfelt-Gold/issues/23) |
| ongoing | README | Project **playable, wants community feedback**; still **WIP** maps | creator | [README](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/README.md) |