# Boundless Black 2 Vol. II — prep-window audit (62 milestones)

Generated: 2026-12-16. Machine-readable export: [boundless_prep_windows.json](boundless_prep_windows.json).
Checklist schema: [PREP_WINDOW_LEARNINGS.md](../other_hacks/PREP_WINDOW_LEARNINGS.md). Mart/Mega enrichment: [PREP_WINDOW_MEGA_AND_MART_AUDIT.md](PREP_WINDOW_MEGA_AND_MART_AUDIT.md). Player cap reference: [LEVEL_CAPS_AND_PREP.md](../../../docs/unwritten/reference/LEVEL_CAPS_AND_PREP.md) · [AT_CAP_TEAM_STRENGTH.md](../../../docs/unwritten/reference/AT_CAP_TEAM_STRENGTH.md).
**Remaining open-audit fields** (`reachable_species_notes`, `catch_up_cost`, `ai_preferences`) stay TODO until blind playtest / ROM proofs land.

## Vol. II Normal level-cap ladder (Edge EXP)

Source: [`nds/payload/difficulty_rules.c`](../../../nds/payload/difficulty_rules.c) (`kUnovaVol2`, `kJohtoBaseCaps`, Ghetsis flag `0x0375`); gym ace targets align with `data/unwritten/base/curriculum.json` `cap` fields.

| Phase | Badge / milestone band | Normal cap | Notes |
| --- | --- | ---: | --- |
| Unova | Badge 1 → Badge 8 | **13 → 52** | Maps Layer‑1 `kUnovaBase` 15–58 → Vol. II 13–52 |
| Unova | Post–Team Plasma (pre-Ghetsis) | **57** | Vanilla hook cap 74 split; flag `0x0375` not set |
| Unova | E4 / Iris (post-Ghetsis) | **62** | After Ghetsis defeat |
| Johto | Chuck → Clair (8 badges) | **66 → 80** | `kJohtoBaseCaps`: +2 per badge |
| Johto | VR Silver #3 done → League | **90** | VR gate (`EventWork 0x5182`); stuck at **87** if VR incomplete |
| Postgame | After Johto HoF | **95** | Mt. Silver / Red window (Challenge **+4** on applicable caps) |
| Postgame | Red defeated | **100** | Flag `0x0AFA` |

**Challenge Mode** (Vol. II only): adds native zone offsets — Unova **+1..+4** by badge band, Johto **+4** on the same ladder (e.g. first gym **14**, Marlon band **56**, late Unova **61/66**, Johto Chuck **70**, Clair **84**, League **94**, Red **99**).

**Easy Mode:** caps **off** (`difficulty == 0`); prep-window audits still describe intended Normal pacing.

**Mega Ring:** post-Burgh (`Scizorite` + Ring). See [PREP_WINDOW_MEGA_AND_MART_AUDIT.md](PREP_WINDOW_MEGA_AND_MART_AUDIT.md).

---

## Milestone windows

### 1. Cheren (Aspertia Gym)

| Field | Value |
| --- | --- |
| Region / split | Unova / 0 |
| Category | `gym` |
| Training target | **13** |
| Caps | Easy uncapped · Normal [13] · Challenge [14] |
| Opponents | {'Normal': [156], 'Challenge': [764]} |
| First encounter | Keep Route 20 and Pledge Grove available if the Ranch roll misses. Riolu also appears in Pledge Grove. Machop can use Low Kick with either ability. Stamina helps Rookidee take hits, but either ability lets it use Taunt. |
| Trainer IDs | Challenge=`764`, Normal=`156` |
| Boss ace | Normal ace **Lv 13**; Challenge ace **Lv 13** |
| Specialty marts ≤ split | 1 |
| Setup sponsors (mart) | — |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | no (pre-Ring or Burgh exam) |
| Candidate gates | 4 solutions |
| Curriculum TMs cited | — |

**Gimmick:** Work Up tempo + STAB Normal burst (Stoutland-line/Lillipup Ace with Bite coverage)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Riolu` (Floccesy Ranch (Inner) (enc_45)) — Use Force Palm against Patrat. Keep Riolu healthy for Counter after a survivable Quick Attack. Fake Out flinches on entry.
- **T1** `Machop` (Floccesy Ranch (Inner) (enc_45)) — Bulky early Fighting STAB that shrugs off early Normal hits. Use Karate Chop against Patrat.
- **T1** `Rookidee` (Route 20 (enc_129)) — Taunt blocks Work Up. Watch for Fake Out on entry.
- **T1** `Mareep` (Floccesy Ranch (Inner) (enc_45)) — Use Thunder Wave for speed control and Growl to offset Work Up.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 2. Roxie (Virbank Gym)

| Field | Value |
| --- | --- |
| Region / split | Unova / 1 |
| Category | `gym` |
| Training target | **18** |
| Caps | Easy uncapped · Normal [18] · Challenge [19] |
| Opponents | {'Normal': [157], 'Challenge': [765]} |
| First encounter | Floccesy Ranch gives a separate chance at Psyduck. The four Virbank Complex options share one roll. If you missed both, Route 20 Lechonk blocks Nuzzle and can use Mud Shot. A hidden Ability Capsule in Virbank Complex can switch one regular ability. Save it for Levitate Koffing if you need to remove Toxic Spikes. |
| Trainer IDs | Challenge=`765`, Normal=`157` |
| Boss ace | Normal ace **Lv 18**; Challenge ace **Lv 18** |
| Specialty marts ≤ split | 2 |
| Setup sponsors (mart) | `Ability Capsule` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | no (pre-Ring or Burgh exam) |
| Candidate gates | 5 solutions |
| Curriculum TMs cited | — |

**Gimmick:** Roxie uses Toxic Spikes to power up Venoshock. Switch in Koffing with Neutralizing Gas to absorb the spikes.

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Magnemite` (Virbank Complex (Outer) (enc_46)) — Magnemite ignores Toxic Spikes. Salandit can still poison it with Corrosion and Toxic, and Flame Charge hits hard. Use Magnet Bomb against Glimmet.
- **T1** `Koffing` (Virbank Complex (Outer) (enc_46)) — Neutralizing Gas lets grounded Koffing absorb Toxic Spikes. Levitate prevents this. Clear Smog removes boosts. Use Incinerate against Whirlipede.
- **T1** `Growlithe` (Virbank Complex (Outer) (enc_46)) — Use Fire attacks against Whirlipede. Intimidate helps against physical attacks, but Flash Fire also works. Use Flame Wheel against Whirlipede.
- **T1** `Timburr` (Virbank Complex (Outer) (enc_46)) — Guts raises Attack when poisoned. With Iron Fist, keep Timburr healthy and use Drain Punch. Use Rock Throw against Whirlipede.
- **T1** `Psyduck` (Floccesy Ranch (Inner) (enc_45)) — At Lv 16, use Water Pulse against Salandit. Special hits also avoid activating Toxic Debris on Glimmet.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 3. Burgh (Castelia Gym)

| Field | Value |
| --- | --- |
| Region / split | Unova / 2 |
| Category | `gym` |
| Training target | **24** |
| Caps | Easy uncapped · Normal [24] · Challenge [26] |
| Opponents | {'Normal': [154], 'Challenge': [766]} |
| First encounter | Separate areas available |
| Preparation | Pidgeotto from Castelia Park learns Defog at Lv 24. Vigoroth with Vital Spirit can switch into Sleep Powder in Challenge mode. |
| Trainer IDs | Challenge=`766`, Normal=`154` |
| Boss ace | Normal ace **Lv 24**; Challenge ace **Lv 24** |
| Specialty marts ≤ split | 3 |
| Setup sponsors (mart) | `Ability Capsule` |
| Status berries (mart) | `Sitrus Berry`, `Lum Berry`, `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | no (pre-Ring or Burgh exam) |
| Candidate gates | 6 solutions |
| Curriculum TMs cited | `TM39` |

**Gimmick:** Sticky Web speed control + Struggle Bug Sp.Atk drops + Mega Scizor (Normal & Challenge) & Sharpness Leavanny (Challenge adds Vivillon)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Fletchinder` (Castelia Park (enc_1)) — Fire/Flying is immune to Sticky Web & 4x resists Bug/Grass. Use Incinerate against Scizor.
- **T1** `Growlithe` (Virbank Complex (Outer) (enc_46)) — Use Fire Fang against Mega Scizor. Chip Dwebble first. Use Flame Wheel against Scizor.
- **T1** `Golbat` (Castelia Sewers 1 (enc_37, catch Zubat)) — Poison/Flying 4x resists Bug & Grass and is immune to Sticky Web, switching safely into Leavanny and Ribombee. Use Wing Attack against Leavanny.
- **T1** `Roggenrola` (Relic Passage (Castelia Side) (enc_81)) — Challenge Ribombee holds a Focus Sash. Rock Blast can break it and hit again. Rock Tomb alone leaves it alive from full HP. Avoid Bullet Punch. Use Smack Down against Ribombee.
- **T1** `Drilbur` (Relic Passage (Castelia Side) (enc_81)) — 25% Dust Cloud catch providing Rapid Spin Sticky Web removal plus Rock coverage for Ribombee. Use Rock Tomb against Ribombee.
- **T1** `Koffing` (Castelia Sewers 2 (enc_38)) — Poison/Fire retype whose Neutralizing Gas suppresses opposing abilities while it stays in battle. Use Incinerate against Scizor.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 4. Elesa (Nimbasa Gym)

| Field | Value |
| --- | --- |
| Region / split | Unova / 3 |
| Category | `gym` |
| Training target | **30** |
| Caps | Easy uncapped · Normal [30] · Challenge [32] |
| Opponents | {'Normal': [153], 'Challenge': [767]} |
| First encounter | Separate areas available |
| Trainer IDs | Challenge=`767`, Normal=`153` |
| Boss ace | Normal ace **Lv 30**; Challenge ace **Lv 30** |
| Specialty marts ≤ split | 4 |
| Setup sponsors (mart) | `Ability Capsule` |
| Status berries (mart) | `Sitrus Berry`, `Lum Berry`, `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | yes |
| Candidate gates | 4 solutions |
| Curriculum TMs cited | `TM17`, `TM78` |

**Gimmick:** Volt Switch pivot chains + Electric Terrain burst into Zebstrika Ace (Flame Charge coverage)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Krokorok` (Desert Resort (Inner) (enc_11, catch Sandile)) — Ground immunity hard-stops Volt Switch chains + Intimidate checks Zebstrika. Use Bulldoze against Zebstrika.
- **T1** `Vibrava` (Relic Castle (1F) (enc_12, catch Trapinch)) — Ground/Dragon resists Fire & Electric, stops Volt Switch cold. Use Earth Power against Zebstrika.
- **T1** `Gligar` (Desert Resort (Outer) (enc_10)) — Block Volt Switch with Ground typing and use U-turn against Raichu to pivot.
- **T2** `Lilligant` (Route 16 (Main) (enc_125, catch Petilil)) — Resist Electric attacks and use Quiver Dance to improve special bulk.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 5. Clay (Driftveil Gym)

| Field | Value |
| --- | --- |
| Region / split | Unova / 4 |
| Category | `gym` |
| Training target | **35** |
| Caps | Easy uncapped · Normal [35] · Challenge [38] |
| Opponents | {'Normal': [158], 'Challenge': [768]} |
| First encounter | Separate areas available |
| Trainer IDs | Challenge=`768`, Normal=`158` |
| Boss ace | Normal ace **Lv 35**; Challenge ace **Lv 35** |
| Specialty marts ≤ split | 8 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb` |
| Status berries (mart) | `Sitrus Berry`, `Lum Berry`, `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | yes |
| Candidate gates | 4 solutions |
| Curriculum TMs cited | `TM17`, `TM78`, `TM100` |

**Gimmick:** Hippowdon sets sand. Excadrill has Sand Rush before Mega Evolution and Piercing Drill as Mega Excadrill.

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Azumarill` (Floccesy Ranch (Inner) (enc_45, catch Azurill)) — Use Aqua Jet for priority against Excadrill. Rain Dance clears sand and boosts Water moves. Use Aqua Tail against Excadrill.
- **T1** `Ferroseed` (Route 5 (Main) (enc_106)) — Use Leech Seed for recovery. Iron Barbs only punishes contact.
- **T1** `Roselia` (Pledge Grove (Early Forest) (enc_135, catch Budew)) — Use Giga Drain against Seismitoad.
- **T1** `Palpitoad` (Lostlorn Forest (enc_126, catch Tympole)) — Water/Ground resists Rock/Steel and overwrites Sand with level-up Rain Dance. Use Muddy Water against Hippowdon.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 6. Skyla (Mistralton Gym)

| Field | Value |
| --- | --- |
| Region / split | Unova / 5 |
| Category | `gym` |
| Training target | **41** |
| Caps | Easy uncapped · Normal [41] · Challenge [44] |
| Opponents | {'Normal': [155], 'Challenge': [769]} |
| First encounter | Separate areas available |
| Trainer IDs | Challenge=`769`, Normal=`155` |
| Boss ace | Normal ace **Lv 41**; Challenge ace **Lv 41** |
| Specialty marts ≤ split | 10 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb`, `Power Herb`, `Heavy-Duty Boots`, `Safety Goggles` |
| Status berries (mart) | `Sitrus Berry`, `Lum Berry`, `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | yes |
| Candidate gates | 4 solutions |
| Curriculum TMs cited | `TM17`, `TM72`, `TM80` |

**Gimmick:** Skyla uses Tailwind for speed and Calm Mind on Mega Altaria. Pidgeotto from Castelia Park learns Whirlwind at Lv 17 and can force a boosted opponent out while it has teammates left.

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Magnezone` (Virbank Complex (Outer) (enc_46, catch Magnemite)) — 4x resists Flying STAB & Volt Switches cleanly around Tailwind. Use Discharge against Swanna.
- **T1** `Galvantula` (Chargestone Cave (1F) (enc_20, catch Joltik)) — Fast Electric STAB threatens Skyla's entire Flying core. Use Thunder against Swanna.
- **T1** `Ferrothorn` (Route 5 (Main) (enc_106, catch Ferroseed)) — Walls physical Flying attackers & stalls out Tailwind turns with Protect. Use Gyro Ball against Altaria.
- **T1** `Gigalith` (Relic Passage (Castelia Side) (enc_81, catch Roggenrola)) — Stealth Rock punishes Skyla's pivots & Rock Slide cleans Flying threats. Use Rock Slide against Talonflame.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 7. Drayden (Opelucid Gym)

| Field | Value |
| --- | --- |
| Region / split | Unova / 6 |
| Category | `gym` |
| Training target | **47** |
| Caps | Easy uncapped · Normal [47] · Challenge [51] |
| Opponents | {'Normal': [159], 'Challenge': [770]} |
| First encounter | Separate areas available |
| Trainer IDs | Challenge=`770`, Normal=`159` |
| Boss ace | Normal ace **Lv 47**; Challenge ace **Lv 47** |
| Specialty marts ≤ split | 13 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb`, `Power Herb`, `Heavy-Duty Boots`, `Safety Goggles` |
| Status berries (mart) | `Sitrus Berry`, `Lum Berry`, `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | yes |
| Candidate gates | 4 solutions |
| Curriculum TMs cited | `TM05`, `TM17`, `TM61`, `TM75` |

**Gimmick:** Dragon Dance setup + heavy physical/special Dragon wallbreakers into Mold Breaker Haxorus Ace

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Clefable` (Route 13 (enc_121, catch Clefairy)) — Fairy immunity stops Outrage/Dragon Claw cold. Use Moonblast against Goodra.
- **T1** `Weavile` (Route 11 (enc_119, catch Sneasel)) — Priority Ice Shard stops +1 Dragon Dance Haxorus & Flygon. Use Icicle Crash against Flygon.
- **T1** `Skarmory` (Reversal Mountain (Caldera 1) (enc_48)) — Set Spikes on a switch and use Roost to recover.
- **T1** `Jellicent` (Virbank Complex (Outer) (enc_46, catch Frillish)) — Use Will-O-Wisp to weaken physical attacks and boost Hex.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 8. Marlon (Humilau Gym)

| Field | Value |
| --- | --- |
| Region / split | Unova / 7 |
| Category | `gym` |
| Training target | **52** |
| Caps | Easy uncapped · Normal [52] · Challenge [56] |
| Opponents | {'Normal': [160], 'Challenge': [771]} |
| First encounter | Separate areas available |
| Trainer IDs | Challenge=`771`, Normal=`160` |
| Boss ace | Normal ace **Lv 52**; Challenge ace **Lv 52** |
| Specialty marts ≤ split | 18 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb` |
| Status berries (mart) | `Sitrus Berry`, `Lum Berry`, `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | yes |
| Candidate gates | 4 solutions |
| Curriculum TMs cited | `TM17`, `TM72` |

**Gimmick:** Pelipper Drizzle Rain + Barraskewda Swift Swim + bulky Water/Ghost Jellicent Ace

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Gastrodon` (Castelia Sewers 1 (enc_37, catch Shellos)) — Storm Drain completely walls Water STAB & gains +1 Sp.Atk. Use Earth Power against Carracosta.
- **T1** `Amoonguss` (Lostlorn Forest (enc_126, catch Foongus)) — Resists Water/Electric/Fighting & puts Swift Swim sweepers to sleep. Use Giga Drain against Carracosta.
- **T1** `Torkoal` (Reversal Mountain (Caldera 1) (enc_48)) — Drought overwrites Drizzle immediately, cutting Swift Swim speed in half. Use Earth Power against Carracosta.
- **T1** `Eelektross` (Chargestone Cave (1F) (enc_20, catch Tynamo)) — Zero weaknesses + Electric/Grass coverage melts Marlon's Rain core. Use Thunderbolt against Pelipper.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 9. Colress (Plasma Frigate)

| Field | Value |
| --- | --- |
| Region / split | Unova / 8 |
| Category | `villain` |
| Training target | **57** |
| Caps | Easy uncapped · Normal [57] · Challenge [61] |
| Opponents | {'Normal': [344]} |
| First encounter | Separate areas available |
| Preparation | Like Avalugg, Magnezone can hit hard with Body Press even after an Attack drop. Use special Ground damage. |
| Trainer IDs | Normal=`344` |
| Boss ace | Normal ace **Lv 57** |
| Specialty marts ≤ split | 18 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb` |
| Status berries (mart) | `Sitrus Berry`, `Lum Berry`, `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM61` |

**Gimmick:** Steel/Electric Terrain & Sturdy/Analytic machine synergy culminating in Shift Gear Klinklang

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Excadrill` (Relic Passage (Castelia Side) (enc_81, catch Drilbur)) — Mold Breaker Earthquake bypasses Rotom/Vikavolt Levitate & Magnezone Sturdy
- **T1** `Volcarona` (Relic Castle (1F) (enc_12, catch Larvesta)) — Fire STAB sweeps Steel/Electric squad once hazards are controlled. Use Bug Buzz against Beheeyem.
- **T1** `Chandelure` (Celestial Tower (2F) (enc_112, catch Litwick)) — Special Fire/Ghost wallbreaker shreds Metagross/Beheeyem/Klinklang. Use Flamethrower against Metagross.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 10. Ghetsis (Giant Chasm)

| Field | Value |
| --- | --- |
| Region / split | Unova / 8 |
| Category | `villain` |
| Training target | **57** |
| Caps | Easy uncapped · Normal [57] · Challenge [61] |
| Opponents | {'Normal': [345]} |
| First encounter | Look for Mienfoo in Route 16 dark grass or Ralts in Pledge Grove. Pawniard is a separate Route 11 roll. |
| Preparation | Use Defog against hazards while Cofagrigus can block Rapid Spin. Castelia Park Pidgeotto learns Defog at Lv 24. |
| Trainer IDs | Normal=`345` |
| Boss ace | Normal ace **Lv 57** |
| Specialty marts ≤ split | 18 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb` |
| Status berries (mart) | `Sitrus Berry`, `Lum Berry`, `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM75`, `TM89` |

**Gimmick:** Anti-hero mixed offense & status traps (Cofagrigus/Toxicroak/Malamar) into Life Orb Hydreigon Ace

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Mienshao` (Route 16 (Main) (enc_125, catch Mienfoo)) — Hi Jump Kick threatens Hydreigon but misses against Cofagrigus. Use U-turn to pivot. Use U-turn against Malamar.
- **T1** `Gardevoir` (Pledge Grove (Early Forest) (enc_135, catch Ralts)) — Fairy/Psychic breaks Hydreigon, Toxicroak, and Malamar cleanly. Use Moonblast against Hydreigon.
- **T1** `Bisharp` (Route 11 (enc_119, catch Pawniard)) — Use Iron Head for neutral damage against Hydreigon only on a safe entry. Watch for Fighting or Fire coverage.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 11. Elite Four Shauntal (Unova League)

| Field | Value |
| --- | --- |
| Region / split | Unova / 8 |
| Category | `league` |
| Training target | **60** |
| Caps | Easy uncapped · Normal [62] · Challenge [66] |
| Opponents | {'Normal': [38], 'Challenge': [772]} |
| First encounter | Take one Route 11 roll for Sneasel or Pawniard. Look for the Krookodile line in Desert Resort. |
| Preparation | Train one party before entry. Bring Weavile and Kingambit for Shauntal and Caitlin, Mienshao for Grimsley, Togekiss and Chandelure for Marshal, and Clefable for Iris. Keep Weavile and Togekiss healthy for the champion. Level 60 is a training target. Normal Edge allows level 62. |
| Trainer IDs | Challenge=`772`, Normal=`38` |
| Boss ace | Normal ace **Lv 60**; Challenge ace **Lv 60** |
| Specialty marts ≤ split | 18 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb` |
| Status berries (mart) | `Sitrus Berry`, `Lum Berry`, `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM75` |

**Gimmick:** Leftovers Cofagrigus opens for Mega Chandelure. On Challenge, Golurk holds a Choice Band and Gengar holds a Focus Sash.

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Weavile` (Route 11 (enc_119, catch Sneasel)) — Use Night Slash against Chandelure.
- **T1** `Kingambit` (Route 11 (enc_119, catch Pawniard)) — Use Sucker Punch against Chandelure when you expect an attack. It fails against status moves.
- **T1** `Krookodile` (Desert Resort (Inner) (enc_11, catch Sandile)) — Use Earthquake against Cofagrigus.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 12. Elite Four Grimsley (Unova League)

| Field | Value |
| --- | --- |
| Region / split | Unova / 8 |
| Category | `league` |
| Training target | **60** |
| Caps | Easy uncapped · Normal [62] · Challenge [66] |
| Opponents | {'Normal': [40], 'Challenge': [773]} |
| First encounter | Try the Ranch for Riolu or Route 16 dark grass for Mienfoo. Save a separate encounter for Togetic. |
| Trainer IDs | Challenge=`773`, Normal=`40` |
| Boss ace | Normal ace **Lv 60**; Challenge ace **Lv 60** |
| Specialty marts ≤ split | 18 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb` |
| Status berries (mart) | `Sitrus Berry`, `Lum Berry`, `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM73`, `TM75`, `TM89` |

**Gimmick:** High-speed Dark/Steel setup & Knock Off disruption (Prankster Liepard/Krookodile tempo into Scrafty, Kingambit & Mega Absol Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Mienshao` (Route 16 (Main) (enc_125, catch Mienfoo)) — Use Hi Jump Kick against Krookodile.
- **T1** `Lucario` (Floccesy Ranch (Inner) (enc_45, catch Riolu)) — Use Close Combat against Scrafty.
- **T2** `Togekiss` (Route 14 (enc_122, catch Togetic)) — Use Moonblast against Scrafty.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 13. Elite Four Marshal (Unova League)

| Field | Value |
| --- | --- |
| Region / split | Unova / 8 |
| Category | `league` |
| Training target | **60** |
| Caps | Easy uncapped · Normal [62] · Challenge [66] |
| Opponents | {'Normal': [39], 'Challenge': [774]} |
| First encounter | Separate areas available |
| Trainer IDs | Challenge=`774`, Normal=`39` |
| Boss ace | Normal ace **Lv 60**; Challenge ace **Lv 60** |
| Specialty marts ≤ split | 18 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb` |
| Status berries (mart) | `Sitrus Berry`, `Lum Berry`, `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM61`, `TM73` |

**Gimmick:** Guts/Sheer Force Fighting wallbreakers with Rock coverage (Throh/Sawk/Mienshao momentum into Conkeldurr Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Gardevoir` (Pledge Grove (Early Forest) (enc_135, catch Ralts)) — Use Moonblast against Sawk.
- **T2** `Togekiss` (Route 14 (enc_122, catch Togetic)) — Use Moonblast against Sawk.
- **T1** `Chandelure` (Celestial Tower (2F) (enc_112, catch Litwick)) — Use Flamethrower against Lucario.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 14. Elite Four Caitlin (Unova League)

| Field | Value |
| --- | --- |
| Region / split | Unova / 8 |
| Category | `league` |
| Training target | **60** |
| Caps | Easy uncapped · Normal [62] · Challenge [66] |
| Opponents | {'Normal': [41], 'Challenge': [775]} |
| First encounter | Use Route 11 for Sneasel or Pawniard. Relic Castle offers a separate Larvesta roll. |
| Preparation | Like Colress’s Metagross, Caitlin’s can finish a weakened opponent with Bullet Punch. Psychic Terrain blocks priority against grounded targets while it lasts. |
| Trainer IDs | Challenge=`775`, Normal=`41` |
| Boss ace | Normal ace **Lv 60**; Challenge ace **Lv 60** |
| Specialty marts ≤ split | 18 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb` |
| Status berries (mart) | `Sitrus Berry`, `Lum Berry`, `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM75` |

**Gimmick:** Calm Mind and Mega Gardevoir. Challenge adds Psychic Terrain and Gothitelle.

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Kingambit` (Route 11 (enc_119, catch Pawniard)) — Use Sucker Punch against Sigilyph when it attacks. Watch for status moves.
- **T1** `Weavile` (Route 11 (enc_119, catch Sneasel)) — Use Night Slash against Sigilyph.
- **T1** `Volcarona` (Relic Castle (1F) (enc_12, catch Larvesta)) — Use Bug Buzz against Reuniclus.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 15. Champion Iris (Unova League)

| Field | Value |
| --- | --- |
| Region / split | Unova / 8 |
| Category | `league` |
| Training target | **62** |
| Caps | Easy uncapped · Normal [62] · Challenge [66] |
| Opponents | {'Normal': [341], 'Challenge': [776]} |
| First encounter | Separate areas available |
| Preparation | Drayden’s Haxorus demonstrates Dragon Dance. Save priority for Iris. Expect Stealth Rock from Druddigon on Normal or Kommo-o on Challenge. |
| Trainer IDs | Challenge=`776`, Normal=`341` |
| Boss ace | Normal ace **Lv 62**; Challenge ace **Lv 62** |
| Specialty marts ≤ split | 18 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb` |
| Status berries (mart) | `Sitrus Berry`, `Lum Berry`, `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | yes |
| Candidate gates | 4 solutions |
| Curriculum TMs cited | `TM17`, `TM73`, `TM75` |

**Gimmick:** Multi-Dragon offensive pressure & Focus Sash Haxorus Dragon Dance climax (Hydreigon, Druddigon, Salamence, Goodra, Dragonite/Kommo-o, Haxorus Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Weavile` (Route 11 (enc_119, catch Sneasel)) — Use Icicle Crash against Salamence.
- **T1** `Clefable` (Route 13 (enc_121, catch Clefairy)) — Use Moonblast against Hydreigon.
- **T2** `Togekiss` (Route 14 (enc_122, catch Togetic)) — Use Moonblast against Hydreigon.
- **T1** `Ferrothorn` (Route 5 (Main) (enc_106, catch Ferroseed)) — Use Leech Seed on a predicted switch. Avoid Fire coverage and leave before a Fire attack.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 16. Chuck (Cianwood Gym)

| Field | Value |
| --- | --- |
| Region / split | Johto / 9 |
| Category | `gym` |
| Training target | **66** |
| Caps | Easy uncapped · Normal [66] · Challenge [70] |
| Opponents | {'Normal': [1059]} |
| First encounter | Separate areas available |
| Preparation | Use SELECT on the Summary moves screen to relearn Hurricane and Ominous Wind for free on Drifblim. |
| Trainer IDs | Normal=`1059` |
| Boss ace | Normal ace **Lv 66** |
| Specialty marts ≤ split | 27 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM29`, `TM53` |

**Gimmick:** Mixed Fighting wallbreakers & setup tempo (Special Life Orb Lucario, Annihilape Rage Fist, Quaquaval Focus Sash, Mega Medicham, Belly Drum Poliwrath Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Sigilyph` (Dreamyard (Postgame) (enc_6)) — Keep Sigilyph healthy for Poliwrath. Use Energy Ball immediately to deny a free Belly Drum. Avoid switching into Ice Punch. Whirlwind removes a boosted opponent if you can survive the hit and it has a teammate left.
- **T1** `Drifblim` (Reversal Mountain (Caldera 1) (enc_48)) — Switch into a predicted Close Combat from Mega Medicham. Hurricane can miss, so keep a backup.
- **T1** `Noivern` (Dragonspiral Tower (Exterior) (enc_27)) — Use Psychic against Annihilape. Avoid weak hits that build Rage Fist.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 17. Jasmine (Olivine Gym)

| Field | Value |
| --- | --- |
| Region / split | Johto / 9 |
| Category | `gym` |
| Training target | **68** |
| Caps | Easy uncapped · Normal [68] · Challenge [72] |
| Opponents | {'Normal': [1061]} |
| First encounter | Separate areas available |
| Preparation | Iris uses Stealth Rock on Normal. Clear it before Skarmory forces repeated switches with Whirlwind. |
| Trainer IDs | Normal=`1061` |
| Boss ace | Normal ace **Lv 68** |
| Specialty marts ≤ split | 27 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM50` |

**Gimmick:** Skarmory sets hazards. Magnezone holds an Air Balloon. Tinkaton holds a Sitrus Berry and can use Swords Dance.

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Chandelure` (Celestial Tower (2F) (enc_112, catch Litwick)) — Fire/Ghost wallbreaker torching Skarmory, Tinkaton, Kingambit & Mega Steelix. Use Flamethrower against Tinkaton.
- **T1** `Houndoom` (Virbank Complex (Inner) (enc_47, catch Houndour)) — Use Overheat against Gholdengo. Roar forces out a Swords Dance user if you can take a hit and another foe remains.
- **T1** `Zebstrika` (Route 3 (Unova) (enc_101)) — Use Overheat against Magnezone to break its Air Balloon and Sturdy. Only use High Horsepower after the balloon pops.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 18. Morty (Ecruteak Gym)

| Field | Value |
| --- | --- |
| Region / split | Johto / 9 |
| Category | `gym` |
| Training target | **70** |
| Caps | Easy uncapped · Normal [70] · Challenge [74] |
| Opponents | {'Normal': [1070]} |
| First encounter | Separate areas available |
| Trainer IDs | Normal=`1070` |
| Boss ace | Normal ace **Lv 70** |
| Specialty marts ≤ split | 27 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM29`, `TM30` |

**Gimmick:** Ghost disruption & Mega Gengar sweep (Drifblim Unburden, Spiritomb bulk, Dusknoir/Golurk physical breakers, Sash Mismagius, Mega Gengar Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Banette` (Strange House (1F) (enc_61)) — Use Poltergeist against Drifblim. Strike before the target consumes its held item.
- **T1** `Obstagoon` (Route 9 (Main) (enc_118)) — Use Night Slash against Drifblim. Use Taunt to stop Drifblim from setting up.
- **T1** `Delcatty` (Castelia Park (enc_1, catch Skitty)) — Use Moonblast against Dusknoir.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 19. Falkner (Violet Gym)

| Field | Value |
| --- | --- |
| Region / split | Johto / 9 |
| Category | `gym` |
| Training target | **72** |
| Caps | Easy uncapped · Normal [72, 74, 76, 78, 80] · Challenge [76, 78, 80, 82, 84] |
| Opponents | {'Normal': [1086]} |
| First encounter | Giant Chasm gives one roll. Keep Seaside Cave available for Bastiodon. |
| Trainer IDs | Normal=`1086` |
| Boss ace | Normal ace **Lv 72** |
| Specialty marts ≤ split | 27 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM13`, `TM24`, `TM80` |

**Gimmick:** High-speed Flying momentum (Rocky Helmet Corviknight, Toxic Orb Gliscor, Togekiss flinch, Scarf Staraptor, Mega Pidgeot No Guard Hurricane)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Abomasnow` (Giant Chasm (Crater 2) (enc_34)) — Use Blizzard against Gliscor. Avoid switching into U-turn.
- **T1** `Froslass` (Giant Chasm (Entrance Cave) (enc_33)) — Use Blizzard against Staraptor. Will-O-Wisp cuts Staraptor’s physical damage if it lands.
- **T1** `Bastiodon` (Seaside Cave B1F (enc_94)) — Use Rock Wrecker against Togekiss. Plan for a recharge turn after a hit.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 20. Bugsy (Azalea Gym)

| Field | Value |
| --- | --- |
| Region / split | Johto / 9 |
| Category | `gym` |
| Training target | **74** |
| Caps | Easy uncapped · Normal [72, 74, 76, 78, 80] · Challenge [76, 78, 80, 82, 84] |
| Opponents | {'Normal': [1108]} |
| First encounter | Separate areas available |
| Preparation | As in Chuck’s Gym, punish Close Combat on the following turn while both defenses are lower. |
| Trainer IDs | Normal=`1108` |
| Boss ace | Normal ace **Lv 74** |
| Specialty marts ≤ split | 27 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM29`, `TM35` |

**Gimmick:** Hyper-offensive Bug pivot & Mega Scizor core (Araquanid Water Bubble, Yanmega Speed Boost, Sash Kleavor, Assault Vest Golisopod, Scarf Heracross, Mega Scizor Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Bastiodon` (Seaside Cave B1F (enc_94)) — Use Rock Wrecker against Yanmega. Plan for a recharge turn after a hit.
- **T1** `Unfezant` (Route 47 (Johto) (enc_183)) — Use Sky Attack against Araquanid. Allow a turn to charge or equip Power Herb. Use Tailwind to give your Fire attacker a Speed advantage.
- **T1** `Mothim` (Route 12 (Main) (enc_120)) — Use Sky Attack against Golisopod. Allow a turn to charge or equip Power Herb.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 21. Whitney (Goldenrod Gym)

| Field | Value |
| --- | --- |
| Region / split | Johto / 9 |
| Category | `gym` |
| Training target | **78** |
| Caps | Easy uncapped · Normal [72, 74, 76, 78, 80] · Challenge [76, 78, 80, 82, 84] |
| Opponents | {'Normal': [1141]} |
| First encounter | Separate areas available |
| Preparation | For a late replacement, Victory Road Lucario starts at Lv 56–58. The League shop sells Rare Candies for ₽1,200 each. On the Summary moves screen, press SELECT to relearn Aura Sphere and ExtremeSpeed for free. |
| Trainer IDs | Normal=`1141` |
| Boss ace | Normal ace **Lv 78** |
| Specialty marts ≤ split | 27 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM13`, `TM26` |

**Gimmick:** Bulky Normal/Fairy wall-and-sweep core (Farigiraf anti-priority, Life Orb Clefable, Chople Berry Lickilicky & Rocky Helmet Bewear, Mega Lopunny, Leftovers Miltank Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Lucario` (Victory Road (Sector 2) (enc_71)) — Aura Sphere bypasses Fluffy on Bewear. Meteor Mash threatens Clefable, but avoid switching into Flamethrower.
- **T1** `Annihilape` (Route 42 (Johto) (enc_163)) — Use Close Combat against Miltank before it stacks Curse. Scrappy lets Body Slam hit Ghost types.
- **T1** `Primarina` (Lake of Rage (Johto) (enc_165)) — Use Moonblast on Mega Lopunny after a safe entry. Special damage also avoids Rocky Helmet on Bewear. Use Encore after Calm Mind to create a switch opportunity.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 22. Pryce (Mahogany Gym)

| Field | Value |
| --- | --- |
| Region / split | Johto / 9 |
| Category | `gym` |
| Training target | **76** |
| Caps | Easy uncapped · Normal [72, 74, 76, 78, 80] · Challenge [76, 78, 80, 82, 84] |
| Opponents | {'Normal': [1153]} |
| First encounter | Separate areas available |
| Preparation | Watch Vanilluxe set Aurora Veil. Change the weather before the screen goes up or use Brick Break afterward. |
| Trainer IDs | Normal=`1153` |
| Boss ace | Normal ace **Lv 76** |
| Specialty marts ≤ split | 27 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM71` |

**Gimmick:** Snow/Aurora Veil offensive blitz (Mega Abomasnow Snow Warning, Arctozolt Slush Rush, Rocky Helmet Avalugg wall, Sash Weavile & NeverMeltIce Glalie, Life Orb Mamoswine Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Sirfetch'd` (Ilex Forest (Johto) (enc_178)) — Use Meteor Assault against Glalie. Plan for a recharge turn after a hit. Sunny Day ends snow and stops Slush Rush. Use Defog to remove Aurora Veil. Watch for Ice coverage.
- **T1** `Beartic` (Ice Path (B3F) (enc_211)) — Use Superpower against Weavile.
- **T1** `Blaziken` (Route 35 (Johto) (enc_155)) — Use Flare Blitz against Abomasnow.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 23. Clair (Blackthorn Gym)

| Field | Value |
| --- | --- |
| Region / split | Johto / 9 |
| Category | `gym` |
| Training target | **80** |
| Caps | Easy uncapped · Normal [72, 74, 76, 78, 80] · Challenge [76, 78, 80, 82, 84] |
| Opponents | {'Normal': [1213]} |
| First encounter | Separate areas available |
| Trainer IDs | Normal=`1213` |
| Boss ace | Normal ace **Lv 80** |
| Specialty marts ≤ split | 27 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM13`, `TM26` |

**Gimmick:** Dragon-core sweepers with resist berries & Mega Dragalge (Life Orb Gyarados, Rocky Helmet Druddigon, Yache Garchomp, Lum Kommo-o, Mega Dragalge, Life Orb Kingdra Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Altaria` (Route 44 (Johto) (enc_166)) — Use Ice Beam against Garchomp.
- **T1** `Haxorus` (Dragonspiral Tower (2F) (enc_29)) — Use Outrage against Druddigon. Taunt stops further Dragon Dance attempts.
- **T1** `Sceptile` (Flower Paradise (enc_136)) — Use Draco Meteor against Dragalge. Avoid switching into Sludge Bomb.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 24. Elite Four Will (Indigo Plateau)

| Field | Value |
| --- | --- |
| Region / split | Johto / 9 |
| Category | `league` |
| Training target | **88** |
| Caps | Easy uncapped · Normal [90] · Challenge [94] |
| Opponents | {'Normal': [1237]} |
| First encounter | Separate areas available |
| Preparation | Farigiraf at Whitney’s Gym demonstrates Trick Room. Protect and switches can run down its turns. One team for all five battles is Tyranitar for Will, Chimecho and Claydol for Koga, Drifblim for Bruno, Lucario for Karen and Abomasnow for Lance. Catch Tyranitar at Lv 59–62 on Johto Victory Road 1F. Train all six before entering. |
| Trainer IDs | Normal=`1237` |
| Boss ace | Normal ace **Lv 88** |
| Specialty marts ≤ split | 27 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 4 solutions |
| Curriculum TMs cited | `TM39` |

**Gimmick:** Psychic trickery & Mega Slowbro anchor (Bronzong, Xatu Magic Bounce, Farigiraf, Sash Espathra, Life Orb Latios, Mega Slowbro Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Grimmsnarl` (Dark Cave (South) (enc_204)) — Use Darkest Lariat against Farigiraf. Use Thunder Wave to slow Latios outside Trick Room. Avoid Magic Bounce.
- **T1** `Ariados` (Route 37 (Johto) (enc_157)) — Use Megahorn against Latios.
- **T1** `Spiritomb` (Bell Tower (3F) (enc_190)) — Use Foul Play against Bronzong.
- **T2** `Tyranitar` (Johto Victory Road (1F) (enc_198)) — Use Crunch against Xatu. Psychic cannot hit Tyranitar, but U-turn can punish a switch. Sand also chips teammates.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 25. Elite Four Koga (Indigo Plateau)

| Field | Value |
| --- | --- |
| Region / split | Johto / 9 |
| Category | `league` |
| Training target | **88** |
| Caps | Easy uncapped · Normal [90] · Challenge [94] |
| Opponents | {'Normal': [1238]} |
| First encounter | Separate areas available |
| Preparation | Clair’s Druddigon shows how Stealth Rock punishes switching. Hit Glimmora on the special side to avoid adding Toxic Spikes. Claydol starts at Lv 36–40. Train it before entering the League if you want Earth Power for Glimmora. Chimecho starts at Lv 36–40 in Whirl Islands B1F. In summer, catch Jynx at Lv 46–50 on Ice Path B2F instead of raising Smoochum. |
| Trainer IDs | Normal=`1238` |
| Boss ace | Normal ace **Lv 88** |
| Specialty marts ≤ split | 27 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 4 solutions |
| Curriculum TMs cited | `TM53` |

**Gimmick:** Toxic Debris hazards & fast Poison sweepers (Sash Glimmora, Life Orb Scolipede, Black Sludge Weezing, Pecharunt, Mega Beedrill, Band Crobat Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Chimecho` (Whirl Islands (B1F) (enc_216)) — Use Extrasensory against Crobat and Mega Beedrill. Flash Cannon hits Glimmora without activating Toxic Debris. Use Recover on a safe turn to stay healthy for Crobat.
- **T1** `Claydol` (Tohjo Falls (enc_187)) — Use Earth Power against Glimmora.
- **T1** `Sigilyph` (Dreamyard (Postgame) (enc_6)) — Reuse Sigilyph from Chuck. Psycho Boost hits Crobat. Switch out to reset the Special Attack drop.
- **T1** `Jynx` (Castelia Park (enc_1)) — Use Blizzard against Crobat. Avoid switching into U-turn.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 26. Elite Four Bruno (Indigo Plateau)

| Field | Value |
| --- | --- |
| Region / split | Johto / 9 |
| Category | `league` |
| Training target | **89** |
| Caps | Easy uncapped · Normal [90] · Challenge [94] |
| Opponents | {'Normal': [1239]} |
| First encounter | Separate areas available |
| Preparation | After Mega Lopunny’s Close Combat in Goldenrod, look for the same Defense drop on Hitmontop. |
| Trainer IDs | Normal=`1239` |
| Boss ace | Normal ace **Lv 89** |
| Specialty marts ≤ split | 27 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM29` |

**Gimmick:** Mixed Fighting powerhouse gauntlet (Assault Vest Hitmontop & Iron Hands, Choice Specs Lucario, Leftovers Annihilape, Rocky Helmet Buzzwole, Band Machamp Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Noctowl` (Route 35 (Johto) (enc_155)) — Use Hurricane against Buzzwole. Avoid switching into Ice Punch.
- **T1** `Drifblim` (Reversal Mountain (Caldera 1) (enc_48)) — Use Hurricane against Annihilape. Avoid switching into Rage Fist. Use Haze to reset Bulk Up. Strength Sap lowers physical Attack and restores HP. Avoid Defiant.
- **T1** `Staraptor` (Village Bridge (enc_97)) — Use Brave Bird against Hitmontop.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 27. Elite Four Karen (Indigo Plateau)

| Field | Value |
| --- | --- |
| Region / split | Johto / 9 |
| Category | `league` |
| Training target | **89** |
| Caps | Easy uncapped · Normal [90] · Challenge [94] |
| Opponents | {'Normal': [1242]} |
| First encounter | Save the Ranch roll for Riolu or use a Fighting attack from your existing team against Dark types. |
| Trainer IDs | Normal=`1242` |
| Boss ace | Normal ace **Lv 89** |
| Specialty marts ≤ split | 27 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 4 solutions |
| Curriculum TMs cited | `TM71`, `TM75`, `TM89` |

**Gimmick:** Prankster Dual Screens into Darkrai & Mega Houndoom (Light Clay Grimmsnarl, Sash Weavile, Life Orb Honchkrow, Darkrai, Mega Houndoom, Leftovers Umbreon Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Tsareena` (Pinwheel Forest (Waters) (enc_9)) — Use Hi Jump Kick against Weavile. Avoid switching into Triple Axel. Use Aromatherapy to clear poison from the party.
- **T1** `Hitmonlee` (Mt. Mortar (Johto) (enc_201, spring grass, use SELECT to change season or train Route 33 Tyrogue with Attack above Defense at Lv 20)) — Use Hi Jump Kick against Darkrai.
- **T1** `Drednaw` (Cherrygrove City (enc_206)) — Use Wave Crash against Houndoom. Leave room for recoil.
- **T1** `Lucario` (Victory Road (Sector 2) (enc_71)) — Use Fighting STAB against Dark types and Extreme Speed against weakened foes. Use Close Combat against Weavile.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 28. Champion Lance (Indigo Plateau)

| Field | Value |
| --- | --- |
| Region / split | Johto / 9 |
| Category | `league` |
| Training target | **90** |
| Caps | Easy uncapped · Normal [90] · Challenge [94] |
| Opponents | {'Normal': [1243]} |
| First encounter | Separate areas available |
| Trainer IDs | Normal=`1243` |
| Boss ace | Normal ace **Lv 90** |
| Specialty marts ≤ split | 27 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM71`, `TM80` |

**Gimmick:** Pseudo-legendary Dragon onslaught (Wacan Berry Gyarados, Sash Garchomp, Expert Belt Baxcalibur, Choice Band Roaring Moon, Mega Salamence, Boots Dragonite Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Abomasnow` (Giant Chasm (Crater 2) (enc_34)) — Use Blizzard against Dragonite.
- **T1** `Golem` (Dark Cave (South) (enc_204)) — Use Rock Wrecker against Salamence. Plan for a recharge turn after a hit. Stealth Rock breaks Garchomp’s Focus Sash on entry. Dragonite ignores it with Heavy-Duty Boots.
- **T1** `Avalugg` (Iceberg Chamber (enc_91)) — Use Mountain Gale against Garchomp.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 29. Legend Trainer Red (Mt. Silver Summit)

| Field | Value |
| --- | --- |
| Region / split | Johto / 9 |
| Category | `superboss` |
| Training target | **95** |
| Caps | Easy uncapped · Normal [95] · Challenge [99] |
| Opponents | {'Normal': [834]} |
| First encounter | If you miss Lanturn, keep an Electric attacker for Blastoise. Bring a Rock move for Charizard and a Fighting move for Snorlax. |
| Preparation | Lance’s Dragonite demonstrates ExtremeSpeed. Pikachu can also move before ordinary priority. Keep a Ghost switch available. To save training, reuse Bastiodon, Zebstrika and Annihilape. Starting at Lv 72, 68 and 72, they need 73 more levels combined to reach Lv 95. |
| Trainer IDs | Normal=`834` |
| Boss ace | Normal ace **Lv 95** |
| Specialty marts ≤ split | 27 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 6 solutions |
| Curriculum TMs cited | `TM13`, `TM26`, `TM50` |

**Gimmick:** Lv 95 All-Star Kanto Sun & Wallbreaker Finals (Leftovers Snorlax, Life Orb Venusaur, White Herb Shell Smash Blastoise, Expert Belt Mewtwo, Light Ball Partner Cap Pikachu, Mega Charizard Y Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Rampardos` (Seaside Cave B1F (enc_94)) — Bring Rampardos in safely against Mega Charizard and use Rock Wrecker. Watch for Dragon Pulse and the recharge turn.
- **T1** `Lanturn` (Dark Cave (South) (enc_204)) — Use Thunderbolt against Blastoise from a safe position. Expect Blastoise to move first and allow for Shell Smash. Volt Absorb blocks Pikachu’s Volt Tackle, but watch for Grass Knot. Use Rain Dance to replace sun and slow Venusaur. Eerie Impulse cuts special damage after Shell Smash.
- **T1** `Kommo-o` (Mt. Silver Foothills (enc_142)) — Use Close Combat against Snorlax. Curse raises its Defense, so apply pressure early. Avoid Mewtwo and its Ice Beam.
- **T1** `Bastiodon` (Seaside Cave B1F (enc_94)) — Reuse Bastiodon from Falkner for Rock Wrecker against Mega Charizard. Avoid switching into sun-boosted Weather Ball. Allow for recharge.
- **T1** `Zebstrika` (Route 3 (Unova) (enc_101)) — Reuse Zebstrika from Jasmine. Use Thunderbolt against Blastoise on safe entry. Do not assume you can outrun a boosted target.
- **T1** `Annihilape` (Route 42 (Johto) (enc_163)) — Reuse Annihilape from Whitney. Switch into Body Slam and hit Snorlax with Close Combat. Watch for Crunch.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 30. Sewers Tag Battle (Castelia Sewers)

| Field | Value |
| --- | --- |
| Region / split | Unova / 2 |
| Category | `villain` |
| Training target | **19** |
| Caps | Easy uncapped · Normal [24] · Challenge [26] |
| Opponents | {'Normal': [342, 356]} |
| First encounter | Separate areas available |
| Trainer IDs | Normal=`342` |
| Boss ace | Normal ace **Lv 19** |
| Specialty marts ≤ split | 3 |
| Setup sponsors (mart) | `Ability Capsule` |
| Status berries (mart) | `Sitrus Berry`, `Lum Berry`, `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | no (pre-Ring or Burgh exam) |
| Candidate gates | 4 solutions |
| Curriculum TMs cited | — |

**Gimmick:** Multi Battle with Hugh as your partner against two Neo Plasma Grunts (Snubbull & Wingull · Sandile & Tyrogue, Ace Lv 19)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Magnemite` (Virbank Complex (Outer) (enc_46)) — Electric/Steel answer (Spark, Magnet Bomb) that drops Wingull and walls Snubbull
- **T1** `Koffing` (Castelia Sewers 2 (enc_38)) — Poison/Fire answer with Sludge against Snubbull. Switch out before Sandile uses Bulldoze.
- **T1** `Cottonee` (Pledge Grove (Early Forest) (enc_135)) — Use Draining Kiss against Sandile.
- **T1** `Drilbur` (Relic Passage (Castelia Side) (enc_81)) — Ground answer with Steel coverage from Metal Claw against Snubbull. Avoid switching into Wingull.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 31. Colress (Route 4 First Test)

| Field | Value |
| --- | --- |
| Region / split | Unova / 3 |
| Category | `villain` |
| Training target | **26** |
| Caps | Easy uncapped · Normal [30] · Challenge [32] |
| Opponents | {'Normal': [358]} |
| First encounter | Separate areas available |
| Preparation | The listed sets work by Lv 24 before the roadblock. Let Growlithe learn Fire Fang at Lv 21 before using the Fire Stone. |
| Trainer IDs | Normal=`358` |
| Boss ace | Normal ace **Lv 26** |
| Specialty marts ≤ split | 4 |
| Setup sponsors (mart) | `Ability Capsule` |
| Status berries (mart) | `Sitrus Berry`, `Lum Berry`, `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | — |

**Gimmick:** Eviolite Magnemite and Light Clay Elgyem set screens for Metal Coat Metang and Sitrus Berry Klink.

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Drilbur` (Relic Passage (Castelia Side) (enc_81)) — Dig threatens Magnemite, Metang and Klink. Switch out against a boosted Elgyem.
- **T1** `Oinkologne` (Route 20 (enc_129)) — Use Dig against Klink.
- **T1** `Arcanine` (Virbank Complex (Outer) (enc_46)) — Intimidate softens Metang and Klink. Use Fire Fang against Steel types. Use Flame Wheel against Metang.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 32. Battle Subway Bosses Ingo & Emmet (Tag Battle)

| Field | Value |
| --- | --- |
| Region / split | Unova / 3 |
| Category | `cameo` |
| Training target | **27** |
| Caps | Easy uncapped · Normal [30] · Challenge [32] |
| Opponents | {'Normal': [732, 733]} |
| First encounter | Separate areas available |
| Trainer IDs | Normal=`732` |
| Boss ace | Normal ace **Lv 27** |
| Specialty marts ≤ split | 4 |
| Setup sponsors (mart) | `Ability Capsule` |
| Status berries (mart) | `Sitrus Berry`, `Lum Berry`, `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM39` |

**Gimmick:** Multi-battle Rock/Bug pressure alongside Hugh (Eviolite Carkol, Focus Sash Accelgor, Sitrus Boldore)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Tympole` (Lostlorn Forest (enc_126)) — Use Muddy Water against Carkol.
- **T1** `Trapinch` (Route 4 (enc_104)) — Use Dig against Bellibolt.
- **T1** `Gurdurr` (Virbank Complex (Outer) (enc_46)) — Use Drain Punch against Boldore.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 33. Sage Rood (Driftveil Old Plasma)

| Field | Value |
| --- | --- |
| Region / split | Unova / 4 |
| Category | `villain` |
| Training target | **32** |
| Caps | Easy uncapped · Normal [35] · Challenge [38] |
| Opponents | {'Normal': [346]} |
| First encounter | Separate areas available |
| Trainer IDs | Normal=`346` |
| Boss ace | Normal ace **Lv 32** |
| Specialty marts ≤ split | 8 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb` |
| Status berries (mart) | `Sitrus Berry`, `Lum Berry`, `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM59` |

**Gimmick:** Simple Swoobat can set up while Eviolite Bronzor provides Reflect and Light Screen. Slowking has Leftovers and Stoutland has Intimidate.

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Zoroark` (Lostlorn Forest (enc_126)) — Use Dark Pulse against Bronzor.
- **T1** `Magneton` (Desert Resort (Outer) (enc_10)) — Use Zap Cannon against Slowking. Its low accuracy makes this a risky play. Use Thunder Wave to slow a fast attacker.
- **T1** `Klang` (Virbank Complex (Outer) (enc_46)) — Use Wild Charge against Swoobat.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 34. Plasma Frigate Tag Battle (Driftveil Harbor)

| Field | Value |
| --- | --- |
| Region / split | Unova / 4 |
| Category | `villain` |
| Training target | **35** |
| Caps | Easy uncapped · Normal [41] · Challenge [44] |
| Opponents | {'Normal': [376, 377]} |
| First encounter | Separate areas available |
| Trainer IDs | Normal=`376` |
| Boss ace | Normal ace **Lv 35** |
| Specialty marts ≤ split | 8 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb` |
| Status berries (mart) | `Sitrus Berry`, `Lum Berry`, `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | — |

**Gimmick:** Multi Battle with Hugh as your partner against two deck Grunts (Seviper & Raticate · Pangoro & Watchog, Ace Lv 36)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Rhydon` (Relic Castle (Chamber 1) (enc_14)) — Use Drill Run against Seviper.
- **T1** `Swanna` (Driftveil Drawbridge (Wings) (enc_96)) — Use Alluring Voice against Pangoro.
- **T1** `Whimsicott` (Route 16 (Main) (enc_125)) — Use Dazzling Gleam against Pangoro for 4× damage.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 35. Rival Hugh #4 (Undella Town)

| Field | Value |
| --- | --- |
| Region / split | Unova / 6 |
| Category | `rival` |
| Training target | **43** |
| Caps | Easy uncapped · Normal [47] · Challenge [51] |
| Opponents | {'Normal': [378], 'Normal-379': [379], 'Normal-380': [380]} |
| First encounter | Separate areas available |
| Trainer IDs | Normal=`378` |
| Boss ace | Normal ace **Lv 43** |
| Specialty marts ≤ split | 13 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb`, `Power Herb`, `Heavy-Duty Boots`, `Safety Goggles` |
| Status berries (mart) | `Sitrus Berry`, `Lum Berry`, `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM78` |

**Gimmick:** Full 5-Pokémon ambush right upon entering Undella Town (Unfezant, Simipour, Simisage or Simisear, Assault Vest Bouffalant, Leftovers Scrafty, Life Orb Starter Ace Lv 43)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Tsareena` (Route 6 (enc_107)) — Use Hi Jump Kick against Bouffalant.
- **T1** `Poliwrath` (Floccesy Ranch (Pond) (enc_44)) — Use Drain Punch against Scrafty.
- **T1** `Electivire` (Mistralton Cave (2F) (enc_109)) — Use ThunderPunch against Unfezant on all three teams.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 36. Sage Zinzolin (Opelucid Siege)

| Field | Value |
| --- | --- |
| Region / split | Unova / 7 |
| Category | `villain` |
| Training target | **51** |
| Caps | Easy uncapped · Normal [52] · Challenge [56] |
| Opponents | {'Normal': [584]} |
| First encounter | Outside winter, look for the Tinkaton line in Chargestone Cave or the Lucario line at the Ranch. |
| Trainer IDs | Normal=`584` |
| Boss ace | Normal ace **Lv 51** |
| Specialty marts ≤ split | 18 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb` |
| Status berries (mart) | `Sitrus Berry`, `Lum Berry`, `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | yes |
| Candidate gates | 4 solutions |
| Curriculum TMs cited | `TM31`, `TM75`, `TM80` |

**Gimmick:** Snow + Aurora Veil Ice rush (Light Clay Abomasnow, Boots Cryogonal, Sitrus Cetitan, Focus Sash Weavile Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Beartic` (Route 7 (Main) (enc_111, winter shimmering grass — Cubchoo)) — Use Superpower against Weavile.
- **T1** `Drednaw` (Route 14 (enc_122)) — Use Superpower against Cetitan.
- **T1** `Tinkaton` (Chargestone Cave (B2F) (enc_22)) — Use Gigaton Hammer against Abomasnow.
- **T1** `Lucario` (Floccesy Ranch (Inner) (enc_45, catch Riolu)) — Close Combat pressures Ice types. Use Extreme Speed after breaking a Focus Sash. Use Close Combat against Weavile.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 37. Shadow Triad (Opelucid Ambush)

| Field | Value |
| --- | --- |
| Region / split | Unova / 7 |
| Category | `villain` |
| Training target | **50** |
| Caps | Easy uncapped · Normal [52] · Challenge [56] |
| Opponents | {'Normal': [583]} |
| First encounter | Separate areas available |
| Trainer IDs | Normal=`583` |
| Boss ace | Normal ace **Lv 50** |
| Specialty marts ≤ split | 18 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb` |
| Status berries (mart) | `Sitrus Berry`, `Lum Berry`, `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM59`, `TM78` |

**Gimmick:** High-speed mixed Dark/Poison/Steel ambush (Focus Sash Sneasler, Eviolite Bisharp, Focus Sash Zoroark, Weavile Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Tsareena` (Route 6 (enc_107)) — Use Hi Jump Kick against Bisharp.
- **T1** `Electivire` (Mistralton Cave (2F) (enc_109)) — Use Close Combat against Weavile.
- **T1** `Scrafty` (Route 4 (enc_104)) — Use Hi Jump Kick against Zoroark.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 38. Sage Zinzolin (Plasma Frigate Bridge)

| Field | Value |
| --- | --- |
| Region / split | Unova / 7 |
| Category | `villain` |
| Training target | **52** |
| Caps | Easy uncapped · Normal [57] · Challenge [61] |
| Opponents | {'Normal': [497]} |
| First encounter | A Magnemite from Virbank can supply Steel damage if the Reversal Mountain roll misses. |
| Trainer IDs | Normal=`497` |
| Boss ace | Normal ace **Lv 52** |
| Specialty marts ≤ split | 18 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb` |
| Status berries (mart) | `Sitrus Berry`, `Lum Berry`, `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | yes |
| Candidate gates | 4 solutions |
| Curriculum TMs cited | `TM50`, `TM71`, `TM72` |

**Gimmick:** Upgraded 5-mon Snow & physical-wall gauntlet (Light Clay Abomasnow, Cryogonal, Leftovers Avalugg, Cetitan, Life Orb Weavile Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Magmortar` (Reversal Mountain (Interior 1) (enc_49, shimmering grass — Magmar)) — Use Overheat against Abomasnow.
- **T1** `Crabmnable` (Seaside Cave 1F (enc_93)) — Use Close Combat against Cetitan.
- **T1** `Salazzle` (Reversal Mountain (Caldera 1) (enc_48)) — Use level-up Flamethrower against Abomasnow and Avalugg. Encore punishes a support turn.
- **T1** `Magnezone` (Virbank Complex (Outer) (enc_46, catch Magnemite)) — Use Steel attacks on the Ice types. Beware of Ground coverage. Use Flash Cannon against Weavile.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 39. Shadow Triad (Plasma Frigate Deck)

| Field | Value |
| --- | --- |
| Region / split | Unova / 7 |
| Category | `villain` |
| Training target | **52** |
| Caps | Easy uncapped · Normal [57] · Challenge [61] |
| Opponents | {'Normal': [348], 'Phase-2': [498], 'Phase-3': [499]} |
| First encounter | Houndour and Growlithe share the Virbank roll. Save a separate Reversal Mountain encounter for a Fire attacker. |
| Trainer IDs | Normal=`348` |
| Boss ace | Normal ace **Lv 52** |
| Specialty marts ≤ split | 18 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb` |
| Status berries (mart) | `Sitrus Berry`, `Lum Berry`, `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | yes |
| Candidate gates | 4 solutions |
| Curriculum TMs cited | `TM50` |

**Gimmick:** Three consecutive teams open with Focus Sash Sneasler, Focus Sash Ninjask and Leftovers Sableye.

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Charizard` (Reversal Mountain (Interior 1) (enc_49)) — In the first two battles, use Focus Blast against Bisharp.
- **T1** `Houndoom` (Virbank Complex (Inner) (enc_47)) — Save Dark Pulse for Gengar in the third battle.
- **T1** `Salazzle` (Reversal Mountain (Caldera 1) (enc_48)) — In the first two battles, use Overheat against Accelgor.
- **T1** `Arcanine` (Virbank Complex (Outer) (enc_46)) — Use Fire Fang against Escavalier in the second battle.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 40. Rival Hugh #5 (Victory Road)

| Field | Value |
| --- | --- |
| Region / split | Unova / 8 |
| Category | `rival` |
| Training target | **59** |
| Caps | Easy uncapped · Normal [62] · Challenge [66] |
| Opponents | {'Normal': [684], 'Normal-685': [685], 'Normal-686': [686]} |
| First encounter | Treat Victory Road as one roll. Keep the Chargestone Cave Swampert line in reserve. |
| Trainer IDs | Normal=`684` |
| Boss ace | Normal ace **Lv 59** |
| Specialty marts ≤ split | 18 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb` |
| Status berries (mart) | `Sitrus Berry`, `Lum Berry`, `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM71`, `TM78` |

**Gimmick:** Full 6-mon Victory Road exam featuring Mega Scrafty & Choice Scarf Boltund (Unfezant, Simipour, Simisage or Simisear, AV Bouffalant, Scarf Boltund, Mega Scrafty, Life Orb Starter Ace Lv 59)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Golurk` (Victory Road (Sector 1) (enc_31)) — Use Stone Edge against Unfezant. A miss can leave Golurk exposed.
- **T1** `Breloom` (Victory Road (Sector 3) (enc_72)) — Use Superpower against Bouffalant. Sap Sipper absorbs Power Whip and raises its Attack.
- **T1** `Swampert` (Chargestone Cave (B1F) (enc_21)) — Use Headlong Rush against Boltund. Use Protect to scout a Choice lock.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 41. Lt. Surge (Virbank Gym Cameo)

| Field | Value |
| --- | --- |
| Region / split | Unova / 1 |
| Category | `cameo` |
| Training target | **16** |
| Caps | Easy uncapped · Normal [18] · Challenge [19] |
| Opponents | {'Normal': [822]} |
| First encounter | Route 20 gives one roll. Keep a healthy Floccesy Ranch Mareep for Electric resistance and use a Cheri Berry. |
| Trainer IDs | Normal=`822` |
| Boss ace | Normal ace **Lv 16** |
| Specialty marts ≤ split | 2 |
| Setup sponsors (mart) | `Ability Capsule` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | no (pre-Ring or Burgh exam) |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | — |

**Gimmick:** Fast early Electric duo inside Virbank Gym (Voltorb Lv 16, Pikachu Lv 16)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Lechonk` (Route 20 (enc_129)) — Use Mud Shot against Voltorb. Switch Lechonk out against Pikachu to avoid Grass Knot and Brick Break.
- **T1** `Sunkern` (Route 20 (enc_129)) — Seed Voltorb and recover with Mega Drain while resisting Electric attacks. Use Ember against Voltorb.
- **T1** `Sewaddle` (Route 20 (enc_129)) — Resist Electric attacks and use Razor Leaf against Pikachu for neutral damage.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 42. Dawn (Pokéstar Studios Cameo)

| Field | Value |
| --- | --- |
| Region / split | Unova / 2 |
| Category | `cameo` |
| Training target | **21** |
| Caps | Easy uncapped · Normal [24] · Challenge [26] |
| Opponents | {'Normal': [867]} |
| First encounter | Take one Virbank roll for Magnemite or Glimmet. Route 20 Lechonk and Floccesy Ranch Mareep give separate chances. |
| Preparation | The listed sets work at Lv 18 after Roxie. Lechonk has its listed moves by Lv 16. |
| Trainer IDs | Normal=`867` |
| Boss ace | Normal ace **Lv 21** |
| Specialty marts ≤ split | 3 |
| Setup sponsors (mart) | `Ability Capsule` |
| Status berries (mart) | `Sitrus Berry`, `Lum Berry`, `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | no (pre-Ring or Burgh exam) |
| Candidate gates | 4 solutions |
| Curriculum TMs cited | `TM39` |

**Gimmick:** Fast mixed Sinnoh trio (Pachirisu Lv 19, Quilava Lv 19, Guts Taillow Ace Lv 21)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Lechonk` (Route 20 (enc_129)) — Ground typing blocks Nuzzle. Mud Shot hits Pachirisu and Quilava.
- **T1** `Magnemite` (Virbank Complex (Outer) (enc_46)) — Resist Taillow’s attacks and answer with Spark. Avoid Quilava.
- **T1** `Glimmet` (Virbank Complex (Inner) (enc_47)) — Rock/Poison answer (AncientPower, Acid Spray) that punishes Taillow
- **T1** `Mareep` (Floccesy Ranch (Inner) (enc_45)) — Use Electric damage against Taillow. Avoid giving it a status boost. Use ThunderShock against Taillow.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 43. Valerie (Old Nimbasa Gym Cameo)

| Field | Value |
| --- | --- |
| Region / split | Unova / 3 |
| Category | `cameo` |
| Training target | **28** |
| Caps | Easy uncapped · Normal [30] · Challenge [32] |
| Opponents | {'Normal': [823]} |
| First encounter | Separate areas available |
| Trainer IDs | Normal=`823` |
| Boss ace | Normal ace **Lv 28** |
| Specialty marts ≤ split | 4 |
| Setup sponsors (mart) | `Ability Capsule` |
| Status berries (mart) | `Sitrus Berry`, `Lum Berry`, `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM59`, `TM78` |

**Gimmick:** Fairy/Steel Mawilite showcase (Oddish Lv 26, Sylveon Lv 27, Mawile Ace Lv 28)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Arcanine` (Virbank Complex (Outer) (enc_46)) — Use Fire Fang against Mawile.
- **T1** `Scovillain` (Route 16 (Main) (enc_125)) — Use Flamethrower against Mawile.
- **T1** `Mawile` (Relic Passage (Castelia Side) (enc_81)) — Use Metal Claw against Sylveon.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 44. Wattson (Nimbasa City Cameo)

| Field | Value |
| --- | --- |
| Region / split | Unova / 3 |
| Category | `cameo` |
| Training target | **28** |
| Caps | Easy uncapped · Normal [30] · Challenge [32] |
| Opponents | {'Normal': [833]} |
| First encounter | Pick one Desert Resort line and keep the Route 20 option in reserve. |
| Trainer IDs | Normal=`833` |
| Boss ace | Normal ace **Lv 28** |
| Specialty marts ≤ split | 4 |
| Setup sponsors (mart) | `Ability Capsule` |
| Status berries (mart) | `Sitrus Berry`, `Lum Berry`, `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | — |

**Gimmick:** Electric/Psychic Manectite duel (Chingling Lv 26, Elekid Lv 27, Manectric Ace Lv 28)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Hippopotas` (Desert Resort (Outer) (enc_10)) — Use Dig against Elekid. Watch for Ice Punch on the turn you surface.
- **T1** `Oinkologne` (Route 20 (enc_129)) — Use Dig against Manectric. Thick Fat softens Ice Punch and Flamethrower.
- **T1** `Sandile` (Desert Resort (Inner) (enc_11)) — Crunch threatens Chingling. Reflect reduces the damage. Intimidate weakens Elekid, but beware Brick Break. Bulldoze also hits your partner.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 45. Clemont (Route 6 Cameo)

| Field | Value |
| --- | --- |
| Region / split | Unova / 5 |
| Category | `cameo` |
| Training target | **32** |
| Caps | Easy uncapped · Normal [41] · Challenge [44] |
| Opponents | {'Normal': [868]} |
| First encounter | Separate areas available |
| Trainer IDs | Normal=`868` |
| Boss ace | Normal ace **Lv 32** |
| Specialty marts ≤ split | 10 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb`, `Power Herb`, `Heavy-Duty Boots`, `Safety Goggles` |
| Status berries (mart) | `Sitrus Berry`, `Lum Berry`, `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM80` |

**Gimmick:** Electric/Grass pivot squad (Emolga Lv 30, Quilladin Lv 30, Heliolisk Ace Lv 32)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Arcanine` (Virbank Complex (Outer) (enc_46)) — Fire Fang hits Quilladin. Expect Iron Barbs damage and avoid Heliolisk’s Surf.
- **T1** `Mamoswine` (Chargestone Cave (B1F) (enc_21)) — Use Ice Fang against Emolga. Avoid switching into Energy Ball.
- **T1** `Sawsbuck` (Mistralton Cave (1F) (enc_108)) — Use Jump Kick against Heliolisk.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 46. Korrina (Mistralton City Cameo)

| Field | Value |
| --- | --- |
| Region / split | Unova / 5 |
| Category | `cameo` |
| Training target | **39** |
| Caps | Easy uncapped · Normal [41] · Challenge [44] |
| Opponents | {'Normal': [869]} |
| First encounter | Castelia Park gives one roll. Keep Pledge Grove or Route 16 available for the Lilligant line. |
| Trainer IDs | Normal=`869` |
| Boss ace | Normal ace **Lv 39** |
| Specialty marts ≤ split | 10 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb`, `Power Herb`, `Heavy-Duty Boots`, `Safety Goggles` |
| Status berries (mart) | `Sitrus Berry`, `Lum Berry`, `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM48`, `TM72` |

**Gimmick:** High-tempo Fighting/Dragon runway duel (Hawlucha Lv 38, Pangoro Lv 38, Hakamo-o Ace Lv 39)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Delcatty` (Castelia Park (enc_1)) — Use Moonblast against Hakamo-o.
- **T1** `Lilligant` (Route 16 (Main) (enc_125)) — Use Alluring Voice against Pangoro. Bullet Punch has priority.
- **T1** `Magnezone` (Virbank Complex (Outer) (enc_46, catch Magnemite)) — Resist Acrobatics and use Discharge against Hawlucha. Avoid Close Combat and watch for Unburden if its berry activates.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 47. Misty (Undella Waterfront Cameo)

| Field | Value |
| --- | --- |
| Region / split | Unova / 6 |
| Category | `cameo` |
| Training target | **45** |
| Caps | Easy uncapped · Normal [47] · Challenge [51] |
| Opponents | {'Normal': [856]} |
| First encounter | Count Chargestone Cave once. Look for the Klink line at Virbank Complex instead. |
| Trainer IDs | Normal=`856` |
| Boss ace | Normal ace **Lv 45** |
| Specialty marts ≤ split | 13 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb`, `Power Herb`, `Heavy-Duty Boots`, `Safety Goggles` |
| Status berries (mart) | `Sitrus Berry`, `Lum Berry`, `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM42`, `TM48` |

**Gimmick:** Rain-boosted Water/Fairy Gyaradosite duel (Politoed Lv 43, Primarina Lv 43, Gyarados Ace Lv 45)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Vikavolt` (Chargestone Cave (1F) (enc_20)) — Use Zap Cannon against Gyarados. Its low accuracy makes this a risky play.
- **T1** `Raichu` (Castelia Park (enc_1)) — Use Thunder against Primarina.
- **T1** `Klinklang` (Chargestone Cave (1F) (enc_20)) — Use Wild Charge against Gyarados.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 48. Nessa (Humilau Boardwalk Cameo)

| Field | Value |
| --- | --- |
| Region / split | Unova / 7 |
| Category | `cameo` |
| Training target | **50** |
| Caps | Easy uncapped · Normal [52] · Challenge [56] |
| Opponents | {'Normal': [858]} |
| First encounter | Separate areas available |
| Trainer IDs | Normal=`858` |
| Boss ace | Normal ace **Lv 50** |
| Specialty marts ≤ split | 18 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb` |
| Status berries (mart) | `Sitrus Berry`, `Lum Berry`, `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM24` |

**Gimmick:** Drizzle Rain + Blastoisinite G showdown (Pelipper Lv 48, Golisopod Lv 48, Blastoise Ace Lv 50)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Porygon-Z` (Route 9 (Main) (enc_118)) — Use Thunderbolt against Pelipper even if the rain ends.
- **T1** `Jolteon` (Castelia Park (enc_1)) — While rain lasts, use Thunder against Blastoise.
- **T1** `Lanturn` (Floccesy Ranch (Pond) (enc_44)) — While rain lasts, use Thunder against Golisopod.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 49. Diantha (Shopping Mall Nine Cameo)

| Field | Value |
| --- | --- |
| Region / split | Unova / 7 |
| Category | `cameo` |
| Training target | **46** |
| Caps | Easy uncapped · Normal [52] · Challenge [56] |
| Opponents | {'Normal': [857]} |
| First encounter | Separate areas available |
| Preparation | Diantha warns you about Power Herb before you accept the battle. Protect blocks damage but Meteor Beam still raises Special Attack. |
| Trainer IDs | Normal=`857` |
| Boss ace | Normal ace **Lv 46** |
| Specialty marts ≤ split | 18 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb` |
| Status berries (mart) | `Sitrus Berry`, `Lum Berry`, `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM71`, `TM78` |

**Gimmick:** Diancie can spend its Power Herb to fire Meteor Beam on the first turn and raise Special Attack.

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Tinkaton` (Chargestone Cave (B2F) (enc_22)) — Use Gigaton Hammer against Diancie. Avoid switching into Earth Power. Use Encore after a setup move.
- **T1** `Aggron` (Mistralton Cave (1F) (enc_108)) — Use Iron Tail against Gardevoir. Avoid switching into Mystical Fire.
- **T1** `Heatmor` (Reversal Mountain (Interior 1) (enc_49)) — Use Iron Tail against Gardevoir. Avoid switching into Focus Blast.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 50. Leon (Thawed Opelucid Cameo)

| Field | Value |
| --- | --- |
| Region / split | Unova / 8 |
| Category | `cameo` |
| Training target | **60** |
| Caps | Easy uncapped · Normal [62] · Challenge [66] |
| Opponents | {'Normal': [859]} |
| First encounter | Count Victory Road once. Keep Route 10 available for Bouffalant. |
| Trainer IDs | Normal=`859` |
| Boss ace | Normal ace **Lv 60** |
| Specialty marts ≤ split | 18 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb` |
| Status berries (mart) | `Sitrus Berry`, `Lum Berry`, `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM26`, `TM71` |

**Gimmick:** 5-mon Galar Champion Charizardite G showdown (Seismitoad, Aegislash, Dragapult, Rhyperior, Charizard Ace Lv 60)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Gyarados` (Victory Road (Sector 6) (enc_75)) — Use Power Whip against Seismitoad.
- **T1** `Bouffalant` (Route 10 (Eternatus Shrine) (enc_145)) — Use Headlong Rush against Aegislash. Avoid switching into Sacred Sword.
- **T1** `Garchomp` (Victory Road (Sector 1) (enc_31)) — Use Earthquake against Aegislash.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 51. Former Champion Alder (Floccesy Town)

| Field | Value |
| --- | --- |
| Region / split | Unova / 9 |
| Category | `superboss` |
| Training target | **66** |
| Caps | Easy uncapped · Normal [66, 68, 70, 72, 74, 76, 78, 80, 87, 90, 95] · Challenge [70, 72, 74, 76, 78, 80, 82, 84, 91, 94, 99] |
| Opponents | {'Normal': [582]} |
| First encounter | Separate areas available |
| Trainer IDs | Normal=`582` |
| Boss ace | Normal ace **Lv 66** |
| Specialty marts ≤ split | 27 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM26`, `TM42` |

**Gimmick:** Bug/Fighting offensive powerhouse squad (White Herb Hawlucha, AV Bouffalant, Sash Kleavor, Annihilape, Mega Pinsir, Boots Volcarona Ace Lv 66)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Talonflame` (Route 19 (enc_128, catch Fletchling)) — Fire/Flying priority breaker shredding Hawlucha, Mega Pinsir, and Kleavor cleanly. Use Flare Blitz against Pinsir.
- **T2** `Tyranitar` (Clay Tunnel (enc_84)) — Bulky Rock/Dark wall crushing Volcarona, Mega Pinsir, and Kleavor. Use Stone Edge against Volcarona.
- **T1** `Squawkbily` (Route 9 (Main) (enc_118)) — Intimidate Flying pivot softening Hawlucha/Bouffalant and chunking Bug/Fighting threats. Use Brave Bird against Hawlucha.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 52. Team Skull Boss Guzma (Dreamyard)

| Field | Value |
| --- | --- |
| Region / split | Unova / 9 |
| Category | `villain` |
| Training target | **66** |
| Caps | Easy uncapped · Normal [66, 68, 70, 72, 74, 76, 78, 80, 87, 90, 95] · Challenge [70, 72, 74, 76, 78, 80, 82, 84, 91, 94, 99] |
| Opponents | {'Normal': [844]} |
| First encounter | Separate areas available |
| Trainer IDs | Normal=`844` |
| Boss ace | Normal ace **Lv 66** |
| Specialty marts ≤ split | 27 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM24`, `TM26` |

**Gimmick:** Alola Bug-type disruption & First Impression burst (Ariados, Masquerain, Sitrus Golisopod Ace Lv 66)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Talonflame` (Route 19 (enc_128, catch Fletchling)) — Resist First Impression and pressure Ariados with Brave Bird. Expect Focus Sash and watch for Intimidate from Masquerain.
- **T1** `Magnezone` (Virbank Complex (Outer) (enc_46, catch Magnemite)) — Use Thunderbolt to pressure Masquerain and Golisopod without losing damage to Intimidate.
- **T2** `Tyranitar` (Clay Tunnel (enc_84)) — Use Stone Edge against Masquerain. Watch for a miss.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 53. Rival Silver #1 (Burned Tower)

| Field | Value |
| --- | --- |
| Region / split | Johto / 9 |
| Category | `rival` |
| Training target | **67** |
| Caps | Easy uncapped · Normal [70] · Challenge [74] |
| Opponents | {'Normal': [1083]} |
| First encounter | Separate areas available |
| Trainer IDs | Normal=`1083` |
| Boss ace | Normal ace **Lv 67** |
| Specialty marts ≤ split | 27 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM26` |

**Gimmick:** 6-mon hyper-offensive Johto Rival clash (Sash Weavile, Boots Talonflame, Air Balloon Magnezone, Mimikyu, Mega Alakazam, Life Orb Feraligatr Ace Lv 67)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Bewear` (Village Bridge (enc_97)) — Use Superpower against Feraligatr.
- **T1** `Mienshao` (Route 14 (enc_122)) — Fast Fighting breaker pressuring Weavile, Magnezone & Alakazam. Use Close Combat against Weavile.
- **T1** `Pawmot` (Pinwheel Forest (Postgame) (enc_8)) — Use Close Combat against Weavile. Use Thunder Wave to help slower teammates.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 54. Mother Beast Lusamine (Ultra Deep Sea)

| Field | Value |
| --- | --- |
| Region / split | Unova / 9 |
| Category | `villain` |
| Training target | **66** |
| Caps | Easy uncapped · Normal [66, 68, 70, 72, 74, 76, 78, 80, 87, 90, 95] · Challenge [70, 72, 74, 76, 78, 80, 82, 84, 91, 94, 99] |
| Opponents | {'Normal': [849]} |
| First encounter | Separate areas available |
| Trainer IDs | Normal=`849` |
| Boss ace | Normal ace **Lv 66** |
| Specialty marts ≤ split | 27 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM26`, `TM52`, `TM78` |

**Gimmick:** Ultra Deep Sea climax led by Life Orb Nihilego (Bewear, Lilligant, Mismagius, Clefable, Life Orb Nihilego Ace Lv 66)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Electrode` (Route 9 (Main) (enc_118)) — Fast Electric/Steel breaker pressuring Clefable and Nihilego. Use Steel Beam against Nihilego.
- **T1** `Excadrill` (Victory Road (Sector 1) (enc_31)) — Use Ground coverage on Nihilego and Steel coverage on Clefable. Use Earthquake against Nihilego.
- **T1** `Tinkaton` (Chargestone Cave (1F) (enc_20, catch Tinkatink)) — Use Gigaton Hammer against Clefable. Set Stealth Rock to chip incoming foes.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 55. Team Galactic Boss Cyrus (Giant Chasm)

| Field | Value |
| --- | --- |
| Region / split | Unova / 9 |
| Category | `villain` |
| Training target | **66** |
| Caps | Easy uncapped · Normal [66, 68, 70, 72, 74, 76, 78, 80, 87, 90, 95] · Challenge [70, 72, 74, 76, 78, 80, 82, 84, 91, 94, 99] |
| Opponents | {'Normal': [854]} |
| First encounter | Separate areas available |
| Trainer IDs | Normal=`854` |
| Boss ace | Normal ace **Lv 66** |
| Specialty marts ≤ split | 27 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM24` |

**Gimmick:** Multiverse elite core anchored by Mega Baxcalibur (Corviknight, Sneasler, Samurott, Kingambit, Mega Baxcalibur Ace Lv 66)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Granbull` (Route 23 (enc_131)) — Intimidate Fairy/Fighting breaker checking Mega Baxcalibur and Kingambit. Use Close Combat against Kingambit.
- **T1** `Magnezone` (Virbank Complex (Outer) (enc_46, catch Magnemite)) — Shuts down Corviknight and Samurott while resisting Mega Baxcalibur Ice/Dragon STAB. Use Thunderbolt against Samurott.
- **T1** `Lucario` (Victory Road (Sector 2) (enc_71)) — Fast Fighting/Steel priority breaker demolishing Kingambit and Mega Baxcalibur. Use Close Combat against Kingambit.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 56. King N (N’s Castle Dragon Showdown)

| Field | Value |
| --- | --- |
| Region / split | Unova / 9 |
| Category | `superboss` |
| Training target | **66** |
| Caps | Easy uncapped · Normal [66, 68, 70, 72, 74, 76, 78, 80, 87, 90, 95] · Challenge [70, 72, 74, 76, 78, 80, 82, 84, 91, 94, 99] |
| Opponents | {'Normal': [5]} |
| First encounter | Count Victory Road once. Lucario can also evolve from a Ranch Riolu. |
| Trainer IDs | Normal=`5` |
| Boss ace | Normal ace **Lv 66** |
| Specialty marts ≤ split | 27 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM26` |

**Gimmick:** Zoroark Illusion lead into Life Orb Zekrom climax (Zoroark, Klinklang, Archeops, Vanilluxe, Life Orb Zekrom Ace Lv 66)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Granbull` (Route 23 (enc_131)) — Intimidate Fairy/Fighting wall handling Zoroark and Zekrom. Use Close Combat against Zoroark.
- **T1** `Excadrill` (Victory Road (Sector 1) (enc_31)) — Use Rock Slide on Archeops. Break Klinklang’s Air Balloon before trying Earthquake. Avoid switching into Earthquake from Archeops. Use Iron Head against Archeops.
- **T1** `Lucario` (Victory Road (Sector 2) (enc_71)) — Fast Fighting/Steel breaker punishing Zoroark, Klinklang, and Vanilluxe. Use Close Combat against Zoroark.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 57. Sinnoh Champion Cynthia (Undella Villa)

| Field | Value |
| --- | --- |
| Region / split | Unova / 9 |
| Category | `superboss` |
| Training target | **66** |
| Caps | Easy uncapped · Normal [66, 68, 70, 72, 74, 76, 78, 80, 87, 90, 95] · Challenge [70, 72, 74, 76, 78, 80, 82, 84, 91, 94, 99] |
| Opponents | {'Normal': [456]} |
| First encounter | Keep Virbank Complex available for Magnemite and use a separate ice cave for the Mamoswine line. |
| Trainer IDs | Normal=`456` |
| Boss ace | Normal ace **Lv 66** |
| Specialty marts ≤ split | 27 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM24`, `TM26`, `TM35` |

**Gimmick:** Iconic 6-mon balanced Champion squad with Mega Garchomp (Spiritomb, Flame Orb Milotic, Glaceon, Togekiss, Life Orb Lucario, Mega Garchomp Ace Lv 66)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Clefable` (Giant Chasm (Crater 1) (enc_32)) — Fairy wall checking Spiritomb and Mega Garchomp while roasting Lucario with Flamethrower. Use Moonblast against Spiritomb.
- **T1** `Mamoswine` (Giant Chasm (Crater 1) (enc_32)) — Priority Ice Shard + Ground STAB revenge-killing Mega Garchomp and pressuring Togekiss/Lucario. Use Icicle Crash against Garchomp.
- **T1** `Magnezone` (Virbank Complex (Outer) (enc_46, catch Magnemite)) — Walls Glaceon and Togekiss while frying Flame Orb Milotic with Thunderbolt

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 58. Team Flare Boss Lysandre (Radio Tower)

| Field | Value |
| --- | --- |
| Region / split | Johto / 9 |
| Category | `villain` |
| Training target | **80** |
| Caps | Easy uncapped · Normal [80] · Challenge [84] |
| Opponents | {'Normal': [1235], 'Phase-2': [1236]} |
| First encounter | Separate areas available |
| Preparation | Morty’s Golurk demonstrates Earthquake. A Flying switch can dodge it, but scout the next attack. |
| Trainer IDs | Normal=`1235` |
| Boss ace | Normal ace **Lv 80** |
| Specialty marts ≤ split | 27 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM13`, `TM42` |

**Gimmick:** Radio Tower climax trio (Mienshao Lv 78, Aegislash Lv 79, Gyarados Ace Lv 80) followed by Lv 80 Destruction Yveltal under Cap 80

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Lanturn` (Dark Cave (South) (enc_204)) — In the first battle, use Thunderbolt against Gyarados. Avoid switching into Earthquake.
- **T1** `Luxray` (Cherrygrove City (enc_206)) — In the first battle, use Play Rough against Mienshao. Avoid switching into U-turn.
- **T1** `Klinklang` (Clay Tunnel (North) (enc_85)) — Against the second team, use Wild Charge against Yveltal. Avoid switching into Focus Blast.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 59. AZ (Eternal Flower Floette)

| Field | Value |
| --- | --- |
| Region / split | Johto / 9 |
| Category | `superboss` |
| Training target | **87** |
| Caps | Easy uncapped · Normal [87] · Challenge [91] |
| Opponents | {'Normal': [1262]} |
| First encounter | Try surfing for Simipour. If you miss, use Rain Dance on the Azumarill line to replace sun. |
| Preparation | As against Clair’s Druddigon, prepare for Stealth Rock. Hit Torkoal early to weaken Eruption too. Look for Cramorant at Lv 36–40 by surfing at Cianwood City Beach. |
| Trainer IDs | Normal=`1262` |
| Boss ace | Normal ace **Lv 87** |
| Specialty marts ≤ split | 27 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 5 solutions |
| Curriculum TMs cited | `TM13`, `TM17`, `TM80` |

**Gimmick:** Sun-boosted Fire/Ghost/Ground trio (Torkoal Lv 85, Ceruledge Lv 86, Golurk Ace Lv 87)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Simipour` (Route 42 (Johto) (enc_163)) — Use Water Spout against Ceruledge.
- **T1** `Cramorant` (Cianwood City (Beach) (enc_169)) — Use Hydro Pump against Torkoal.
- **T1** `Kabutops` (Mt. Mortar (1F) (enc_202)) — Use Wave Crash against Golurk. Avoid switching into Earthquake.
- **T1** `Gigalith` (Relic Passage (Castelia Side) (enc_81, catch Roggenrola)) — Sturdy can buy a turn at full health. Use Rock Slide against Torkoal while sun weakens Water moves.
- **T1** `Azumarill` (Floccesy Ranch (Inner) (enc_45, catch Azurill)) — Use Water attacks against Ceruledge and Golurk after the sun fades. Use Aqua Tail against Golurk.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 60. Rival Silver #3 (Johto Victory Road)

| Field | Value |
| --- | --- |
| Region / split | Johto / 9 |
| Category | `rival` |
| Training target | **87** |
| Caps | Easy uncapped · Normal [87] · Challenge [91] |
| Opponents | {'Normal': [1260]} |
| First encounter | Separate areas available |
| Preparation | Try Victory Road preparation with Tohjo Falls Machamp at Lv 36–40 and Village Bridge Luxray at Lv 45–46. Reuse a trained Emboar if you have one. Catch Tyranitar on Johto Victory Road 1F at Lv 59–62 and keep it for Will. |
| Trainer IDs | Normal=`1260` |
| Boss ace | Normal ace **Lv 87** |
| Specialty marts ≤ split | 27 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 4 solutions |
| Curriculum TMs cited | `TM31` |

**Gimmick:** Full Lv 87 6-mon Rival climax (Sash Weavile, Boots Crobat, Magnezone, Sash Gengar, Assault Vest Tyranitar & Feraligatr Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Machamp` (Tohjo Falls (enc_187)) — Use Close Combat on Tyranitar or Magnezone. Weavile has a Focus Sash. Chip it first or follow up with Bullet Punch.
- **T1** `Emboar` (Route 15 (Postgame) (enc_124)) — Use Headlong Rush against Magnezone.
- **T1** `Luxray` (Village Bridge (enc_97)) — Use Superpower against Weavile.
- **T2** `Tyranitar` (Johto Victory Road (1F) (enc_198)) — Use Rock Slide against Crobat. U-turn hits Tyranitar for super-effective damage, so avoid switching in at low HP.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 61. Unova Legend Hilda (Mt. Silver Summit)

| Field | Value |
| --- | --- |
| Region / split | Johto / 9 |
| Category | `superboss` |
| Training target | **95** |
| Caps | Easy uncapped · Normal [95] · Challenge [99] |
| Opponents | {'Normal': [1254]} |
| First encounter | Save a Virbank Magnemite for Diancie or seek Mamoswine in Giant Chasm dark grass for Zekrom. |
| Preparation | Lance’s Baxcalibur demonstrates Glaive Rush. Switch a Fairy into the repeat if the Choice Scarf locks it in. |
| Trainer IDs | Normal=`1254` |
| Boss ace | Normal ace **Lv 95** |
| Specialty marts ≤ split | 27 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 4 solutions |
| Curriculum TMs cited | `TM13`, `TM17`, `TM26`, `TM72` |

**Gimmick:** Diancie lays Stealth Rock. Choice Scarf Baxcalibur and Leftovers Zekrom pressure different switches before Mega Emboar.

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Primarina` (Lake of Rage (Johto) (enc_165)) — Switch into a locked Glaive Rush and use Moonblast. Save Hydro Pump for Emboar and avoid Bolt Strike.
- **T1** `Mamoswine` (Giant Chasm (Crater 1) (enc_32)) — Switch into Bolt Strike and use Ground damage against Zekrom. Avoid a direct fight with Emboar. Use Earthquake against Zekrom.
- **T1** `Ferrothorn` (Route 5 (Main) (enc_106, catch Ferroseed)) — Resist Icicle Crash after Baxcalibur locks in. Switch out against Emboar. Use Gyro Ball against Diancie.
- **T1** `Magnezone` (Virbank Complex (Outer) (enc_46, catch Magnemite)) — Use Steel coverage on Diancie and Electric coverage on Tornadus. Avoid Earthquake and Focus Blast. Use Flash Cannon against Diancie.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 62. Unova Legend Hilbert (Mt. Silver Summit)

| Field | Value |
| --- | --- |
| Region / split | Johto / 9 |
| Category | `superboss` |
| Training target | **95** |
| Caps | Easy uncapped · Normal [95] · Challenge [99] |
| Opponents | {'Normal': [1255]} |
| First encounter | Separate areas available |
| Preparation | Lance’s Roaring Moon shows how U-turn escapes a bad matchup. Keep pressure on the other slot if Genesect pivots. |
| Trainer IDs | Normal=`1255` |
| Boss ace | Normal ace **Lv 95** |
| Specialty marts ≤ split | 27 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 4 solutions |
| Curriculum TMs cited | `TM13`, `TM29`, `TM52` |

**Gimmick:** Lv 95 Co-Equal Legend gauntlet with Genesect, Thundurus, Reshiram & Mega Excadrill (Choice Scarf Genesect, Life Orb Thundurus, Samurott, Sash Dragapult, Reshiram, Mega Excadrill Ace Lv 95)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Typhlosion` (Burned Tower (B1F) (enc_172, spring Typhlosion or evolve year-round Cyndaquil)) — Use Eruption against Genesect.
- **T1** `Florges` (Route 35 (Johto) (enc_155)) — Use SolarBeam against Samurott. Allow a turn to charge or equip Power Herb. Use Safeguard to protect both allies from status.
- **T1** `Meganium` (Flower Paradise (enc_136)) — Use Moonblast against Dragapult.
- **T1** `Primarina` (Lake of Rage (Johto) (enc_165)) — Use Water STAB against Fire types and Moonblast against Dragons. Use Hydro Pump against Excadrill.

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---
