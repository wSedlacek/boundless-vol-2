# Redux opening through Clay · design preview

**Original recommendation for playtesting** — Give two common catches better moves, make the existing school sequence legible, and tell players what each gym tests. Keep current caps, story flags, battle formats, encounter boundaries, inventory and boss teams for the first test. No Pokémon Center changes or tutor changes. The comparisons below use the pre-change build.

[Hardcore overview](https://docs.google.com/spreadsheets/d/1uHE3KfQQvRcA8Cb6KaOfgcs6k1xuo2aiUbBLWfw-1fY/edit#gid=18193042) · [Trainer order](https://docs.google.com/spreadsheets/d/1uHE3KfQQvRcA8Cb6KaOfgcs6k1xuo2aiUbBLWfw-1fY/edit#gid=428035) · [Encounter reference](https://docs.google.com/spreadsheets/d/1uHE3KfQQvRcA8Cb6KaOfgcs6k1xuo2aiUbBLWfw-1fY/edit#gid=328030) · [Redux laws](../docs/REDUX_PHILOSOPHY.md#8-the-enforceable-redux-doctrine-24-non-negotiable-laws) · [Current opening audit](../docs/legacy_research/BALANCE_AUDIT.md)

## Implementation update

Redux now includes Wooloo’s Double Kick, Snarl for both Purrloin and Liepard, Litleo’s Flame Burst and Klink’s earlier evolution. The guide includes recommended levels, catch choices, school preparation, priority and Speed information. Wooper and Quagsire learn Mud Bomb at 18. Klink gets Discharge at 39 and its evolutions at 41. Challenge Skyla gains a second Tailwind setter. Ten trainers now give a first-win prize, including a Potion at the Ranch and a White Herb on Route 7. The [campaign audit](CAMPAIGN_AUDIT.md) explains the profile planner’s odds. The proposals and comparison tables below record the original design review. For the baseline comparison below, use a ROM built before these edits.

## What players would see

**Home and Lookout** — Keep the first Hugh fight at its existing level. The opening guide shows the selected difficulty and current gym cap. Keep SELECT, Auto Run, Portable PC, season, day cycle and the Wii Repel switch. A short control hint is sufficient. Unlimited pre-starter leveling undermines the first rival lesson, the ₽1,200 late-game candy market and Easy’s uncapped rules.

**Route 19** — Keep the gate Potion. Show the three Balls on the route and the Aspertia berry counter before the player leaves. Purrloin has a 15% chance in ordinary grass.

> Purrloin learns Snarl at Lv 11. Use it against special attackers. Bite arrives one level later for physical damage. Neither move stops a physical Work Up sweep.

**Route 20 and the Ranch** — Offer training advice for the required Hugh fight at 8 Normal or 9 Challenge. These are recommendations, with no EXP lock. Keep Molly optional in Singles, with her Oran Berry intact. Her base Lv 6 pair teaches switching out of Leech Seed before Spritzee builds momentum. A mandatory double here would punish a player down to one survivor. Wooloo has a 10% chance in ordinary grass.

> Keep Tackle when Wooloo learns Guard Split if you want a reliable Normal attack. At Lv 13, Double Kick hits Patrat twice. Switch out against Stufful. Fluffy blunts contact and Mach Punch threatens Wooloo.

**Herdier and Alder** — Keep both pupils and the five Orans. Place the Grove reminder immediately after both pupils. The existing route already offers the Grove before Cheren. Moving it earlier would affect the pupil fights, without adding a catch for the gym. Use a separate, optional White Herb lesson later if item access and resale checks pass.

**School** — Show an optional three-fight challenge before entry. Trevor teaches Reflect, Tierno punishes careless moves with Copycat, and Shauna finishes with the starter-dependent team. Show the Galette and Oran reward. Preserve the same payout for all branches. Until runtime verification, say “Bring a team ready for all three.” Only after testing all branches should the guide promise uninterrupted fights. If an extra streak is desired, use an opt-in guide checklist with no additional reward. No forced battles, menu locks or altered healing.

**Cheren** — Keep the existing four-member Challenge team. Show the following in a compact guide card. These Speeds use the ROM-derived base stats and Challenge spread at +1 level, before stage, item, weather or ability effects. A tie is unsafe.

| Opponent | Lv | Speed | What to watch |
|---|---:|---:|---|
| Patrat | 11 | 18 | Stop Work Up or attack immediately. Detect can waste a turn. |
| Aipom | 12 | 35 | Fake Out and Quick Attack have priority even if you are faster. |
| Stufful | 13 | 22 | Prefer special damage. Mach Punch punishes Normal types. |
| Lillipup | 14 | 25 | Intimidate weakens physical attacks. Protect against an immediate boosted Retaliate if available. |

Use each mode’s actual party, IVs, EVs, nature and effective level. Label priority separately. For conditional Speed show the trigger and both values. Example for Clay — show Sand Rush only while Excadrill has that ability. Suppress it after Mega Evolution. Cross-check the guide against Battle Scan before release.

## What changed in the experiment

[Reproduce the comparison](opening_preview.py) with a compiled Redux ROM for revision 4347e48 and the project Python environment.

```sh
PYTHONPATH=. .venv/bin/python3 research/opening_preview.py build/bb2_enhanced_redux.nds
```

The script loads the compiled encounters, personal data, moves, learnsets and TR3D spreads. It patches learnsets in memory using the project merger and uses the checkout’s trainer specs. Each row repeats 1,000 seeds per starter per mode with the same encounter draws and actual Shauna branches. Lower wipes and higher deathless counts are favorable. Each column covers 3,000 runs except the per-starter cells, which cover 1,000 each.

| Version | Normal deathless | Challenge wipes | Snivy / Tepig / Oshawott wipes | Challenge deathless |
|---|---:|---:|---|---:|
| Current | 2,416 | 1,759 | 554 / 599 / 606 | 22 |
| Wooloo 13 | 2,460 | 1,719 | 537 / 589 / 593 | 22 |
| Purrloin 11 | 2,415 | 1,722 | 545 / 579 / 598 | 21 |
| **Both 13 / 11** | **2,464** | **1,680** | **528 / 568 / 584** | **21** |
| Both 10 / 9 | 2,472 | 1,682 | 530 / 571 / 581 | 21 |

No Normal wipes. For the recommended pair Challenge losses fall from 11,887 to 11,709, while the worst quarter remains at five losses. Starter gap widens from 5.2 to 5.6 points, below the existing 10-point review threshold. The earlier pair is close enough that the two-wipe difference should carry little weight. Pick 13 / 11 to preserve the earlier lessons and avoid introducing Snarl alongside Lick at Lv 9. If testing only one change, start with Wooloo. Snarl alone costs one Normal deathless run overall.

The [opening model](../tools/redux_journey.py) starts with the starter and all four successful grass rolls, including the Grove even for Molly. It models Molly, school, gym trainers and Cheren. It skips both Hugh fights and Alder’s pupils. It carries HP through school, restores survivors between stops and uses recent moves, fixed player training, direct damage and selected items. It omits player switching costs, many effects, evolutions and TMs. These are stress tests. They do not predict player win rates, establish event order or measure a new cap, reward, gift or encounter rule. Cheren accounts for 10,940 of 11,709 candidate Challenge losses. Verify this fight in particular.

### Proposed data edits

Merge into [balance_learnsets.json](../data/redux/balance_learnsets.json). Add a Wooloo row and append Snarl to Purrloin’s existing moves. Retain Foul Play, Knock Off and Night Daze. No global move changes.

```json
[
  {"species":"Wooloo","add_moves":[{"level":13,"move":"Double Kick"}]},
  {"species":"Purrloin","add_moves":[{"level":11,"move":"Snarl"}]}
]
```

The merge moved Double Kick from 16 and grew Purrloin’s record from 96 to 100 bytes under the 104-byte limit. Neither lost a learned move. Automatic last-four selection does displace Tackle for Wooloo. Purrloin ends with Sand-Attack, Snarl, Bite and Fury Swipes. Test manual move retention, evolution and relearning. Keep current curriculum answers until both abilities and live matchups are demonstrated. Snarl is already 65 power and 100% accurate here.

## Optional experiments and reasons to defer

| Idea | Redux version if pursued | Decision and constraints |
|---|---|---|
| Intermediate caps | Show recommended levels for Hugh 8/9, Molly 9/10, school 10/11 and Cheren 13/14. Hide cap labels in Easy. | Ship advice first. Molly is optional. A hard gate would need a required event shared by all branches, verified flags, save migration, mode switching, EXP and candy tests. Do not tie progression to her. |
| Infinite candy | Test a single ordinary candy after the Basic Badge only if replacement grinding emerges in play. | Defer. Verify existing Wii options first. Do not add a pre-Hugh bypass or a new leveling service. |
| Field healing | Optional experiment after the Basic Badge. One use restores up to 20 HP to one living party member outside battle. Refill on the next badge only, maximum one. | Defer. No Center dependency. Avoid revival, status/PP resets, PC exploits, repeated badge awards, mid-battle access and saving during consumption. A normal Potion pickup achieves much of this without persistent state. |
| Early supplies | If players miss the mart, add one Oran alongside the gate Potion in a separate test. Retain current school and Alder payouts. | Do not stack with other gifts in the first test. Reusable held items make bulk berries unusually valuable. Check full Bag and repeat visits. |
| Optional rewards | Highlight current first-win prizes in route order. If testing White Herb, use a one-time side pickup after the school, ahead of Challenge Intimidate, and explain that it resets a drop once. | Keep existing prizes. ₽3,000 White Herb can affect resale, setup and later fights. Check held-item reuse, Trick, Fling and Knock Off across wild and trainer battles. Avoid early Air Balloon and five-copy sets. |
| Later supplies | At Virbank highlight existing Pecha access. Before Route 4 show affordable Balls and current held gear in the guide. | Keep Quick/Ultra Ball bundles, broad resist-berry kits and milestone items out of guaranteed income. Preserve Mega Stone loops. |
| Gift coverage | Start with a guide recommendation keyed to the starter and actual catches, e.g. Route 19 Smoliv for Water resistance or Ranch Mareep for speed control. | A new elemental monkey imports a late line, adds evolution-stone dependencies and could collide with Floccesy’s later Kubfu gift. No guaranteed monkey or random one-step Egg. |
| Eggs | If a rescue option proves necessary, prototype a single optional choice among locally obtainable families after the Basic Badge. Display species before acceptance. | No extra roster credit. Test decline, full party, PC fallback, hatch location, duplicate families, save/reload and Gifts Clause. Avoid a random exclusive family or a new hatch shortcut. |

## Catch boundaries and fishing

Count one starter plus Route 19, Route 20, Ranch and Grove. That is five modeled recruits. The Ranch pond is a later water table. It cannot supply a second early grass roll. Keep the four-area floor and test resilience when the Ranch roll is lost. Current Cheren coverage is 65.24%, dropping to 36.80% without the Ranch. If both regular Wooloo abilities eventually qualify, 10 additional percentage points in the Ranch pool would yield 71.56% overall under the existing independent-roll assumptions. The Ranch-loss case would still be 36.80%. An answer elsewhere matters more for that failure case.

- **Aspertia** — Inspect the starter’s actual summary and catch lock with gifts on and off. The guide’s City label does not establish the saved met location. Only separate the Lookout if there is a real later catch conflict and a distinct location name can be supported. Never rewrite existing Pokémon.
- **Ranch** — Keep one area. A separate meadow requires a distinct visible name, actual grass on each side, confirmed Hugh gate, separate catch keys and viable seasonal tables. Avoid a heavily Electric-biased second pool. Do not promise seven rolls or silently reset old saves.
- **Virbank** — Test the existing choice first. For an ordinary roll, outer Magnemite 25%, standard Growlithe 10%, eligible Koffing 5% and eligible Timburr 10% yield 50%. Inner gives 20 + 20 + 5 + 5 = 50%. Prefer outer for Magnemite and inner for Growlithe. With both independent, modeled Roxie coverage would rise from 63.45% to 81.73% using 1 − 0.731 × 0.5². This would substantially soften a deliberate constraint. Keep one catch. Investigate alternate answers outside Virbank instead.
- **Relic Castle** — Keep the floors grouped. Different species and access times already reward saving the encounter. Show a “catch here or wait” comparison with story availability.
- **Fishing** — Keep the Super Rod unlock. The audit treats rod methods as split 9. Route 19 alone has Lv 50–55 regular and 54–58 rippling slots. Giving the rod at Virbank would expose late species even if level clamping worked. A future angling detour could use one clearly marked shore interaction after Roxie, with an existing local family at Lv 16–18, sharing the local catch. First verify Surf, rod, ripples, duplicates and static rules. No separate free roll.

These estimates assume observed weights and successful catches. For any boundary experiment retest [location rules](../patches/upstream/bb2-patch-collection/NUZLOCKE.md), optional clauses, spent encounters, lost encounters, seasonal pools and [campaign minimums](../data/redux/checkpoints.json). Keep the 5% standard floor and all habitat, family and evolution checks.

## Give each gym a visible lesson

Keep the existing [curriculum](../data/redux/curriculum.json), [Gym Guide hints](../data/redux/dialogue_hints.json), boss rosters, natural weather duration, ability rules and original formats. The proposed strategy guide adds a short decision before each leader. Display each line only in modes with the referenced setup. No invisible field multipliers.

| Leader and workbook | Normal / Challenge cap | Suggested decision prompt |
|---|---|---|
| [Cheren](https://docs.google.com/spreadsheets/d/1uHE3KfQQvRcA8Cb6KaOfgcs6k1xuo2aiUbBLWfw-1fY/edit#gid=340500739) | 13 / 14 | Can you deny Work Up? On Challenge, keep a safe switch for Retaliate after a knockout. |
| [Roxie](https://docs.google.com/spreadsheets/d/1uHE3KfQQvRcA8Cb6KaOfgcs6k1xuo2aiUbBLWfw-1fY/edit#gid=217452021) | 18 / 19 | Check Koffing’s ability. Neutralizing Gas lets it clear Toxic Spikes on entry. Levitate leaves them in play. Use special Ground damage against Glimmet. |
| [Burgh](https://docs.google.com/spreadsheets/d/1uHE3KfQQvRcA8Cb6KaOfgcs6k1xuo2aiUbBLWfw-1fY/edit#gid=328028) | 24 / 26 | Which switch ignores Sticky Web? Keep Fire coverage for Mega Scizor. Show Speed before and after Web for grounded entrants. |
| [Elesa](https://docs.google.com/spreadsheets/d/1uHE3KfQQvRcA8Cb6KaOfgcs6k1xuo2aiUbBLWfw-1fY/edit#gid=428034) | 30 / 32 | A Ground switch can stop Volt Switch. Check the opponent’s coverage before committing. Show terrain expiry. |
| [Clay](https://docs.google.com/spreadsheets/d/1uHE3KfQQvRcA8Cb6KaOfgcs6k1xuo2aiUbBLWfw-1fY/edit#gid=428036) | 35 / 38 | Change the weather or use priority. Check Excadrill’s current form before relying on a Speed calculation. |

The transferable idea is a visible cause and response. Our poison, webs, terrain and sand already supply these interactions. Preserve the player’s ability to remove hazards, deny setup and change weather. Leave sound boosts, permanent fields, forced doubles and rain Cheren out. Use existing doubles for partner lessons and verify doubles AI and depleted-party behavior before altering any format.

## Remaining balance decisions

- **Implemented** — Klink evolves at 30, in time for Elesa on Normal. Klink learns Wild Charge at 28. Klang lists it at 30 and learns Autotomize at 31, one level above the Normal cap. Keep Klinklang at 44. Litleo could learn Flame Burst at 24 after Fire Fang at 23 and before Hyper Voice at 29. Check special damage with Competitive and keep the existing Pyroar development requirement. Neither idea was in the opening simulation.
- **Keep evolution timing** — Glameow appears at 42–43, past 38. Slugma’s wild and Egg opportunities are in Johto. Sandshrew already evolves by Burgh. Riolu reaches Lucario at the Castelia cap without time restrictions. Early Swinub could unlock Mamoswine through AncientPower before intended. Keep 33 until that path is audited.
- **Keep identities** — Dedenne would duplicate Mareep’s early terrain role. Moving Toxic Debris to Koffing would change Roxie preparation. Preserve Water/Fighting Samurott, Fighting/Steel Falinks and Psychic/Steel Chimecho. Play Rough already trades 95 power against 95% accuracy. No global accuracy increase. Plusle and Minun already have early Spark and Nuzzle. The other numerical differences supply no demonstrated missing matchup. Avoid unrelated changes to hundreds of opponent and facility sets.

## Verification before shipping

1. Rebuild the two proposed learnsets from source. Verify compiled records and exact levels, test move refusal and evolution, then rerun the Redux validator, gate suite and full balance audit. Keep the 10-point starter threshold and all existing campaign floors. Never count a candidate as a verified answer based on type alone.
2. Replay all starter branches in Normal and Challenge with Molly skipped and completed, and school skipped and completed. Test Easy and mid-run difficulty changes. Test Shauna 817/818/819, script 872, HP/status/PP carryover, held items, loss, rematch and reward flags. Include one surviving Pokémon and one fainted member. Confirm no Nuzlocke revival.
3. For any later rewards or access experiment, isolate one change per run. Update script checks, economy, checkpoint metadata and the simulation’s reward model together. Check fresh and existing saves. Preserve original Layer 1 progression and all three difficulty tiers. Any new engine service needs independent Layer 1 review.
4. Refresh the ROM-derived guide, compare the speed example with Battle Scan and verify item names, map pins and branch-specific text. The present work is a design and in-memory experiment. No patched ROM, save migration, guide deployment or emulator verification is included.

## Balance ledger

All 74 entries in the [balance tab](https://docs.google.com/spreadsheets/d/1uHE3KfQQvRcA8Cb6KaOfgcs6k1xuo2aiUbBLWfw-1fY/edit#gid=328029) were checked against the committed ROM-derived guide snapshot, with tutor compatibility checked separately in the compiled personal records. Numbers identify source rows. “Keep” retains Redux even where the reference differs. Ability slots use the guide’s order. Levels refer to learning by level unless otherwise specified.

| Row | Subject | Field | Redux before edits | Decision |
|---:|---|---|---|---|
| 5 | Arbok | HP / Def | 82 / 82 | Keep |
| 6 | Beautifly | Atk / SpA / Spe | 65 / 115 / 102 | Keep |
| 7 | Boltund | Atk / SpA | 105 / 90 | Keep |
| 8 | Cacnea | Ability 1 | Wind Rider | Keep |
| 9 | Cacturne | Ability 1 | Wind Rider | Keep |
| 10 | Camerupt | HP | 85 | Keep |
| 11 | Chimecho | Type | Psychic / Steel | Keep |
| 12 | Claydol | SpA | 85 | Keep |
| 13 | Combee | Hidden ability | Pressure | Keep |
| 14 | Combee | Helping Hand tutor | Unavailable by this method | Keep |
| 15 | Covet | Type | Fairy | Already aligned |
| 16 | Dedenne | Ability 2 | Cheek Pouch | Keep |
| 17 | Dedenne | SpA | 98 | Keep |
| 18 | Delcatty | SpA | 95 | Keep |
| 19 | Delcatty | Type | Normal / Fairy | Already aligned |
| 20 | Dunsparce | Def / SpD | 70 / 65 | Keep |
| 21 | Dustox | HP / Atk / SpA | 80 / 50 / 85 | Keep |
| 22 | Falinks | HP / SpA | 75 / 60 | Already aligned |
| 23 | Falinks | Bug Bite tutor | Unavailable by this method | Keep |
| 24 | Falinks | Type | Fighting / Steel | Keep |
| 25 | Fire Fang | Accuracy | 100% | Already aligned |
| 26 | Furret | Atk | 95 | Keep |
| 27 | Glameow | Hidden ability | Own Tempo | Keep |
| 28 | Glameow | Evolution | Lv 38 → Purugly | Keep |
| 29 | Goldeen | Waterfall | 32 | Already aligned |
| 30 | Golduck | SpA / Spe | 110 / 95 | Keep |
| 31 | Golduck | Type | Water / Psychic | Already aligned |
| 32 | Ice Fang | Accuracy | 100% | Already aligned |
| 33 | Icy Wind | Accuracy | 100% | Already aligned |
| 34 | Joltik | SpA | 67 | Keep |
| 35 | Klink | HP | 46 | Keep |
| 36 | Klink | Evolution | Lv 32 → Klang | Implemented at 30 |
| 37 | Koffing | Hidden ability | Stench | Keep |
| 38 | Kricketune | Def / SpD | 70 / 70 | Keep |
| 39 | Leavanny | Fell Stinger | 29 | Keep |
| 40 | Leavanny | TM89 U-turn | Unavailable by this method | Keep |
| 41 | Liepard | Atk / SpA | 98 / 98 | Keep |
| 42 | Litleo | Flame Burst | Unavailable by this method | Separate test at 24 |
| 43 | Lunatone | SpA / Spe | 110 / 75 | Keep |
| 44 | Masquerain | HP | 75 | Keep |
| 45 | Masquerain | Type | Bug / Water | Already aligned |
| 46 | Minun | Spe | 105 | Keep |
| 47 | Minun | ThunderShock | Unavailable by this method | Keep |
| 48 | Nosepass | Hidden ability | Magnet Pull | Keep |
| 49 | Onix | HP / Atk / Def / Spe | 43 / 49 / 164 / 70 | Keep |
| 50 | Oshawott | Aerial Ace | 13 | Already aligned |
| 51 | Pachirisu | HP / SpD | 75 / 100 | Keep |
| 52 | Parasect | HP / Atk / Def | 85 / 115 / 95 | Keep |
| 53 | Play Rough | Accuracy | 95% | Keep |
| 54 | Plusle | Spe | 110 | Already aligned |
| 55 | Plusle | ThunderShock | 11 | Keep |
| 56 | Purrloin | Snarl | Unavailable by this method | Test Lv 11 |
| 57 | Raticate | HP / Atk | 70 / 105 | Keep |
| 58 | Riolu | Evolution | Lv 24 → Lucario | Keep |
| 59 | Rock Tomb | Accuracy | 100% | Already aligned |
| 60 | Samurott | Type | Water / Fighting | Keep |
| 61 | Sandshrew | Evolution | Lv 22 → Sandslash | Keep |
| 62 | Seaking | Waterfall | 32 | Already aligned |
| 63 | Skitty | Type | Normal / Fairy | Already aligned |
| 64 | Skuntank | SpA | 71 | Keep |
| 65 | Slugma | Evolution | Lv 38 → Magcargo | Keep |
| 66 | Spinda | HP | 85 | Keep |
| 67 | Stunky | SpA | 47 | Keep |
| 68 | Sunkern | HP / SpA | 45 / 45 | Keep |
| 69 | Swalot | Atk / Def / SpA / SpD | 73 / 90 / 85 / 90 | Keep |
| 70 | Swinub | Evolution | Lv 33 → Piloswine | Keep |
| 71 | Swoobat | HP / Def | 75 / 65 | Already aligned |
| 72 | Thievul | SpA / Spe | 112 / 111 | Keep |
| 73 | Thunder Fang | Accuracy | 100% | Already aligned |
| 74 | Trubbish | Ability 1 | Toxic Debris | Keep |
| 75 | Watchog | Ability 1 | Analytic | Keep |
| 76 | Wattrel | Atk | 50 | Keep |
| 77 | Wooloo | Double Kick | 16 | Test Lv 13 |
| 78 | Yamper | Atk | 55 | Already aligned |
