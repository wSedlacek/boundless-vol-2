# Boundless Black 2 Redux — prep-window audit (62 milestones)

Generated: 2026-12-15. Machine-readable export: [boundless_prep_windows.json](boundless_prep_windows.json).
Checklist schema: [PREP_WINDOW_LEARNINGS.md](PREP_WINDOW_LEARNINGS.md). Mart/Mega enrichment: [PREP_WINDOW_MEGA_AND_MART_AUDIT.md](PREP_WINDOW_MEGA_AND_MART_AUDIT.md).
**Remaining open-audit fields** (`reachable_species_notes`, `catch_up_cost`, `ai_preferences`) stay TODO until blind playtest / ROM proofs land.

## Redux Normal level-cap ladder (Edge EXP)

Source: [`src/difficulty_rules.c`](../../src/difficulty_rules.c) (`kUnovaRedux`, `kJohtoReduxCaps`, Ghetsis flag `0x0375`); gym ace targets align with `data/redux/curriculum.json` `cap` fields.

| Phase | Badge / milestone band | Normal cap | Notes |
| --- | --- | ---: | --- |
| Unova | Badge 1 → Badge 8 | **13 → 52** | Maps Layer‑1 `kUnovaBase` 15–58 → Redux 13–52 |
| Unova | Post–Team Plasma (pre-Ghetsis) | **57** | Vanilla hook cap 74 split; flag `0x0375` not set |
| Unova | E4 / Iris (post-Ghetsis) | **62** | After Ghetsis defeat |
| Johto | Chuck → Clair (8 badges) | **66 → 80** | `kJohtoReduxCaps`: +2 per badge |
| Johto | VR Silver #3 done → League | **90** | VR gate (`EventWork 0x5182`); stuck at **87** if VR incomplete |
| Postgame | After Johto HoF | **95** | Mt. Silver / Red window (Challenge **+4** on applicable caps) |
| Postgame | Red defeated | **100** | Flag `0x0AFA` |

**Challenge Mode** (Redux only): adds native zone offsets — Unova **+1..+4** by badge band, Johto **+4** on the same ladder (e.g. first gym **14**, Marlon band **56**, late Unova **61/66**, Johto Chuck **70**, Clair **84**, League **94**, Red **99**).

**Easy Mode:** caps **off** (`difficulty == 0`); prep-window audits still describe intended Normal pacing.

**Mega Ring:** post-Burgh (`Scizorite` + Ring). See [PREP_WINDOW_MEGA_AND_MART_AUDIT.md](PREP_WINDOW_MEGA_AND_MART_AUDIT.md).

---

## Milestone windows

### 1. Cheren (Aspertia Gym)

| Field | Value |
| --- | --- |
| Region / split | Unova / 0 |
| Category | `gym` |
| Incoming cap | **13** |
| Trainer IDs | Challenge=`764`, Normal=`156` |
| Boss ace | Normal ace **Lv 13**; Challenge ace **Lv 13** |
| Specialty marts ≤ split | 1 |
| Setup sponsors (mart) | — |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry` |
| Player Mega usable | no (pre-Ring or Burgh exam) |
| Candidate gates | 4 solutions |
| Curriculum TMs cited | `TM17` |

**Gimmick:** Work Up tempo + STAB Normal burst (Stoutland-line/Lillipup Ace with Bite coverage)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Riolu` (Floccesy Ranch (Inner) (enc_45)) — Fighting STAB (Force Palm) breaks Normal cores; use Protect (TM17) or a healthy pivot for Challenge Lillipup boosted Retaliate, then Counter survivable physical hits
- **T1** `Machop` (Floccesy Ranch (Inner) (enc_45)) — Bulky early Fighting STAB that shrugs off early Normal hits
- **T1** `Rookidee` (Route 20 (enc_129)) — Fast defensive flyer with Protect/stat control to disrupt Work Up
- **T1** `Mareep` (Floccesy Ranch (Inner) (enc_45)) — Electric Surge + Thunder Wave speed control & Growl neutralizes Work Up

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
| Incoming cap | **18** |
| Trainer IDs | Challenge=`765`, Normal=`157` |
| Boss ace | Normal ace **Lv 18**; Challenge ace **Lv 18** |
| Specialty marts ≤ split | 2 |
| Setup sponsors (mart) | `Ability Capsule` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | no (pre-Ring or Burgh exam) |
| Candidate gates | 4 solutions |
| Curriculum TMs cited | `TM12` |

**Gimmick:** Toxic Spikes + Venoshock payoff (Glimmet/Koffing setup into Scolipede-line Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Magnemite` (Virbank Complex (Outer) (enc_46)) — Steel-type is completely immune to Poison & Toxic Spikes
- **T1** `Koffing` (Virbank Complex (Outer) (enc_46)) — Neutralizing Gas Koffing is grounded to absorb Toxic Spikes; Clear Smog / Taunt halts setup
- **T1** `Growlithe` (Virbank Complex (Outer) (enc_46)) — Intimidate weakens Whirlipede/Sneasel & Fire STAB melts Whirlipede
- **T1** `Timburr` (Virbank Complex (Outer) (enc_46)) — Guts weaponizes Roxie's poison into a +50% Attack sweep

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
| Incoming cap | **24** |
| Trainer IDs | Challenge=`766`, Normal=`154` |
| Boss ace | Normal ace **Lv 24**; Challenge ace **Lv 24** |
| Specialty marts ≤ split | 3 |
| Setup sponsors (mart) | `Ability Capsule` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | no (pre-Ring or Burgh exam) |
| Candidate gates | 6 solutions |
| Curriculum TMs cited | `TM12`, `TM17`, `TM39` |

**Gimmick:** Sticky Web speed control + Struggle Bug Sp.Atk drops + Mega Scizor (Normal & Challenge) & Sharpness Leavanny (Challenge adds Vivillon)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Fletchinder` (Castelia Park (enc_1)) — Fire/Flying is immune to Sticky Web & 4x resists Bug/Grass
- **T1** `Growlithe` (Virbank Complex (Outer) (enc_46)) — Intimidate + Fire Fang (~94% OHKO on Mega Scizor after dry Sewers Fire Stone scr_7033 into Arcanine; chip Dwebble first)
- **T1** `Golbat` (Castelia Sewers 1 (enc_37, catch Zubat)) — Poison/Flying 4x resists Bug & Grass and is immune to Sticky Web, switching safely into Leavanny and Ribombee
- **T1** `Roggenrola` (Relic Passage (Castelia Side) (enc_81)) — Physical Rock wall that OHKOs Ribombee/Vivillon with Rock Tomb/Rock Blast (pivot out against Mega Scizor's Technician Bullet Punch)
- **T1** `Drilbur` (Relic Passage (Castelia Side) (enc_81)) — 25% Dust Cloud catch providing Rapid Spin Sticky Web removal plus Rock coverage for Ribombee/Vivillon
- **T1** `Koffing` (Castelia Sewers 2 (enc_38)) — Poison/Fire retype whose Neutralizing Gas disables Technician, Sturdy, and Sharpness all at once while 2HKOing Mega Scizor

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
| Incoming cap | **30** |
| Trainer IDs | Challenge=`767`, Normal=`153` |
| Boss ace | Normal ace **Lv 30**; Challenge ace **Lv 30** |
| Specialty marts ≤ split | 4 |
| Setup sponsors (mart) | `Ability Capsule` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 4 solutions |
| Curriculum TMs cited | `TM17`, `TM78` |

**Gimmick:** Volt Switch pivot chains + Electric Terrain burst into Zebstrika Ace (Flame Charge coverage)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Krokorok` (Desert Resort (Inner) (enc_11, catch Sandile)) — Ground immunity hard-stops Volt Switch chains + Intimidate checks Zebstrika
- **T1** `Vibrava` (Relic Castle (1F) (enc_12, catch Trapinch)) — Ground/Dragon resists Fire & Electric, stops Volt Switch cold
- **T1** `Gligar` (Desert Resort (Outer) (enc_10)) — Bulky Ground/Flying blocks Volt Switch and beats Emolga/Pincurchin
- **T2** `Lilligant` (Route 16 (Main) (enc_125, catch Petilil)) — Electric resistance + Protect/Quiver Dance breaks Electric Terrain momentum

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
| Incoming cap | **35** |
| Trainer IDs | Challenge=`768`, Normal=`158` |
| Boss ace | Normal ace **Lv 35**; Challenge ace **Lv 35** |
| Specialty marts ≤ split | 6 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 4 solutions |
| Curriculum TMs cited | `TM17`, `TM78`, `TM100` |

**Gimmick:** Hippowdon Sand Stream + Sand Rush Excadrill Ace (Challenge: Donphan + Mega Excadrill / Sandstorm pressure)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Azumarill` (Floccesy Ranch (Inner) (enc_45, catch Azurill)) — Huge Power Aqua Jet bypasses Sand Rush Excadrill speed & level-up Rain Dance breaks Sand
- **T1** `Ferroseed` (Route 5 (Main) (enc_106)) — Physical tank punishing Sand Rush contact moves
- **T1** `Roselia` (Pledge Grove (Early Forest) (enc_135, catch Budew)) — Grass STAB destroys Hippowdon/Seismitoad/Mudsdale
- **T1** `Palpitoad` (Lostlorn Forest (enc_126, catch Tympole)) — Water/Ground resists Rock/Steel and overwrites Sand with level-up Rain Dance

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
| Incoming cap | **41** |
| Trainer IDs | Challenge=`769`, Normal=`155` |
| Boss ace | Normal ace **Lv 41**; Challenge ace **Lv 41** |
| Specialty marts ≤ split | 7 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 4 solutions |
| Curriculum TMs cited | `TM17`, `TM72`, `TM80` |

**Gimmick:** Tailwind hyper-offense + Skarmory/Talonflame pivot into Mega Altaria / Swanna Ace

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Magnezone` (Virbank Complex (Outer) (enc_46, catch Magnemite)) — 4x resists Flying STAB & Volt Switches cleanly around Tailwind
- **T1** `Galvantula` (Chargestone Cave (1F) (enc_20, catch Joltik)) — Fast Electric STAB threatens Skyla's entire Flying core
- **T1** `Ferrothorn` (Route 5 (Main) (enc_106, catch Ferroseed)) — Walls physical Flying attackers & stalls out Tailwind turns with Protect
- **T1** `Gigalith` (Relic Passage (Castelia Side) (enc_81, catch Roggenrola)) — Stealth Rock punishes Skyla's pivots & Rock Slide cleans Flying threats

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
| Incoming cap | **47** |
| Trainer IDs | Challenge=`770`, Normal=`159` |
| Boss ace | Normal ace **Lv 47**; Challenge ace **Lv 47** |
| Specialty marts ≤ split | 9 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 4 solutions |
| Curriculum TMs cited | `TM05`, `TM17`, `TM61`, `TM75` |

**Gimmick:** Dragon Dance setup + heavy physical/special Dragon wallbreakers into Mold Breaker Haxorus Ace

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Clefable` (Route 13 (enc_121, catch Clefairy)) — Fairy immunity stops Outrage/Dragon Claw cold
- **T1** `Weavile` (Route 11 (enc_119, catch Sneasel)) — Priority Ice Shard stops +1 Dragon Dance Haxorus & Flygon
- **T1** `Skarmory` (Reversal Mountain (Zone 48) (enc_48)) — Physical Steel wall + Roar phazes Dragon Dance boosts
- **T1** `Jellicent` (Virbank Complex (Outer) (enc_46, catch Frillish)) — Will-O-Wisp halves Haxorus/Druddigon Attack & boosted Hex punishes burned Dragons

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
| Incoming cap | **52** |
| Trainer IDs | Challenge=`771`, Normal=`160` |
| Boss ace | Normal ace **Lv 52**; Challenge ace **Lv 52** |
| Specialty marts ≤ split | 11 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 4 solutions |
| Curriculum TMs cited | `TM17`, `TM72` |

**Gimmick:** Pelipper Drizzle Rain + Barraskewda Swift Swim + bulky Water/Ghost Jellicent Ace

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Gastrodon` (Castelia Sewers 1 (enc_37, catch Shellos)) — Storm Drain completely walls Water STAB & gains +1 Sp.Atk
- **T1** `Amoonguss` (Lostlorn Forest (enc_126, catch Foongus)) — Resists Water/Electric/Fighting & puts Swift Swim sweepers to sleep
- **T1** `Torkoal` (Reversal Mountain (Zone 48) (enc_48)) — Drought overwrites Drizzle immediately, cutting Swift Swim speed in half
- **T1** `Eelektross` (Chargestone Cave (1F) (enc_20, catch Tynamo)) — Zero weaknesses + Electric/Grass coverage melts Marlon's Rain core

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
| Incoming cap | **57** |
| Trainer IDs | Normal=`344` |
| Boss ace | Normal ace **Lv 57** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM61` |

**Gimmick:** Steel/Electric Terrain & Sturdy/Analytic machine synergy culminating in Shift Gear Klinklang

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Excadrill` (Relic Passage (Castelia Side) (enc_81, catch Drilbur)) — Mold Breaker Earthquake bypasses Rotom/Vikavolt Levitate & Magnezone Sturdy
- **T1** `Volcarona` (Relic Castle (1F) (enc_12, catch Larvesta)) — Fire STAB sweeps Steel/Electric squad once hazards are controlled
- **T1** `Chandelure` (Celestial Tower (2F) (enc_112, catch Litwick)) — Special Fire/Ghost wallbreaker shreds Metagross/Beheeyem/Klinklang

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
| Incoming cap | **57** |
| Trainer IDs | Normal=`345` |
| Boss ace | Normal ace **Lv 57** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM75`, `TM89` |

**Gimmick:** Anti-hero mixed offense & status traps (Cofagrigus/Toxicroak/Malamar) into Life Orb Hydreigon Ace

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Mienshao` (Route 16 (Main) (enc_125, catch Mienfoo)) — Outspeeds and OHKOs Hydreigon while pivoting safely around Cofagrigus
- **T1** `Gardevoir` (Pledge Grove (Early Forest) (enc_135, catch Ralts)) — Fairy/Psychic breaks Hydreigon, Toxicroak, and Malamar cleanly
- **T1** `Bisharp` (Route 11 (enc_119, catch Pawniard)) — Defiant punishes stat drops & Sucker Punch checks Cofagrigus/Hydreigon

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
| Incoming cap | **60** |
| Trainer IDs | Challenge=`772`, Normal=`38` |
| Boss ace | Normal ace **Lv 60**; Challenge ace **Lv 60** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM75` |

**Gimmick:** Status-amplified Ghost breakers & bulky pivots (Leftovers Cofagrigus & Golurk bulk into Focus Sash Gengar & Mega Chandelure Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Weavile` (Route 11 (enc_119, catch Sneasel))
- **T1** `Kingambit` (Route 11 (enc_119, catch Pawniard))
- **T1** `Krookodile` (Desert Resort (Inner) (enc_11, catch Sandile))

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
| Incoming cap | **60** |
| Trainer IDs | Challenge=`773`, Normal=`40` |
| Boss ace | Normal ace **Lv 60**; Challenge ace **Lv 60** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM73`, `TM75`, `TM89` |

**Gimmick:** High-speed Dark/Steel setup & Knock Off disruption (Prankster Liepard/Krookodile tempo into Scrafty, Kingambit & Mega Absol Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Mienshao` (Route 16 (Main) (enc_125, catch Mienfoo))
- **T1** `Lucario` (Floccesy Ranch (Inner) (enc_45, catch Riolu))
- **T2** `Togekiss` (Route 14 (enc_122, catch Togetic))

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
| Incoming cap | **60** |
| Trainer IDs | Challenge=`774`, Normal=`39` |
| Boss ace | Normal ace **Lv 60**; Challenge ace **Lv 60** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM61`, `TM73` |

**Gimmick:** Guts/Sheer Force Fighting wallbreakers with Rock coverage (Throh/Sawk/Mienshao momentum into Conkeldurr Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Gardevoir` (Pledge Grove (Early Forest) (enc_135, catch Ralts))
- **T2** `Togekiss` (Route 14 (enc_122, catch Togetic))
- **T1** `Chandelure` (Celestial Tower (2F) (enc_112, catch Litwick))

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
| Incoming cap | **60** |
| Trainer IDs | Challenge=`775`, Normal=`41` |
| Boss ace | Normal ace **Lv 60**; Challenge ace **Lv 60** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM75` |

**Gimmick:** Calm Mind Psychic sweepers & Terrain/Trick Room control (Musharna/Sigilyph/Reuniclus into Gothitelle & Metagross)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Kingambit` (Route 11 (enc_119, catch Pawniard))
- **T1** `Weavile` (Route 11 (enc_119, catch Sneasel))
- **T1** `Volcarona` (Relic Castle (1F) (enc_12, catch Larvesta))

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
| Incoming cap | **62** |
| Trainer IDs | Challenge=`776`, Normal=`341` |
| Boss ace | Normal ace **Lv 62**; Challenge ace **Lv 62** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 4 solutions |
| Curriculum TMs cited | `TM17`, `TM73`, `TM75` |

**Gimmick:** Multi-Dragon offensive pressure & Focus Sash Haxorus Dragon Dance climax (Hydreigon, Druddigon, Salamence, Goodra, Dragonite/Kommo-o, Haxorus Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Weavile` (Route 11 (enc_119, catch Sneasel))
- **T1** `Clefable` (Route 13 (enc_121, catch Clefairy))
- **T2** `Togekiss` (Route 14 (enc_122, catch Togetic))
- **T1** `Ferrothorn` (Route 5 (Main) (enc_106, catch Ferroseed))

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
| Incoming cap | **66** |
| Trainer IDs | Normal=`1059` |
| Boss ace | Normal ace **Lv 66** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM29`, `TM53` |

**Gimmick:** Mixed Fighting wallbreakers & setup tempo (Special Life Orb Lucario, Annihilape Rage Fist, Quaquaval Focus Sash, Mega Medicham, Belly Drum Poliwrath Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Sigilyph` (Dreamyard (Postgame) (enc_6)) — Psychic/Flying answer (Psycho Boost, Hurricane) that breaks through Annihilape, Machamp & Mega Medicham
- **T1** `Drifblim` (Reversal Mountain (Zone 48) (enc_48)) — Ghost/Flying answer (Hurricane, Psychic) that breaks through Annihilape, Machamp & Mega Medicham
- **T1** `Noivern` (Dragonspiral Tower (Exterior) (enc_27)) — Flying/Dragon answer (Hurricane, Psychic) that breaks through Annihilape, Machamp & Mega Medicham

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
| Incoming cap | **68** |
| Trainer IDs | Normal=`1061` |
| Boss ace | Normal ace **Lv 68** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM50` |

**Gimmick:** Air Balloon Steel fortress (Skarmory hazards, Air Balloon Magnezone & Tinkaton, Kingambit Supreme Overlord, Gholdengo, Mega Steelix Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Chandelure` (Celestial Tower (2F) (enc_112, catch Litwick)) — Fire/Ghost wallbreaker torching Skarmory, Tinkaton, Kingambit & Mega Steelix
- **T1** `Houndoom` (Virbank Complex (Outer) (enc_47, catch Houndour)) — Dark/Fire answer (Overheat, Scorching Sands) that demolishes Magnezone, Gholdengo & Kingambit
- **T1** `Zebstrika` (Route 3 (Unova) (enc_101)) — Electric/Fire answer (Overheat, High Horsepower) that demolishes Magnezone, Gholdengo & Kingambit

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
| Incoming cap | **70** |
| Trainer IDs | Normal=`1070` |
| Boss ace | Normal ace **Lv 70** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM29`, `TM30` |

**Gimmick:** Ghost disruption & Mega Gengar sweep (Drifblim Unburden, Spiritomb bulk, Dusknoir/Golurk physical breakers, Sash Mismagius, Mega Gengar Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Banette` (Strange House (1F) (enc_61)) — Ghost/Normal answer (Poltergeist, Sucker Punch) that breaks through Drifblim, Dusknoir & Golurk
- **T1** `Obstagoon` (Route 9 (Main) (enc_118)) — Dark/Normal answer (Night Slash, Shadow Ball) that breaks through Drifblim, Dusknoir & Golurk
- **T1** `Delcatty` (Castelia Park (enc_1, catch Skitty)) — Normal/Fairy answer (Moonblast, Shadow Ball) that breaks through Drifblim, Dusknoir & Golurk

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
| Incoming cap | **72** |
| Trainer IDs | Normal=`1086` |
| Boss ace | Normal ace **Lv 72** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM13`, `TM24`, `TM80` |

**Gimmick:** High-speed Flying momentum (Rocky Helmet Corviknight, Toxic Orb Gliscor, Togekiss flinch, Scarf Staraptor, Mega Pidgeot No Guard Hurricane)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Abomasnow` (Giant Chasm (Crater 2) (enc_34)) — Grass/Ice answer (Blizzard, Rock Slide) that demolishes Gliscor, Honchkrow & Mega Pidgeot
- **T1** `Froslass` (Dark Cave (North) (enc_205)) — Ice/Ghost answer (Blizzard, Thunderbolt) that demolishes Gliscor, Corviknight & Honchkrow
- **T1** `Bastiodon` (Seaside Cave B1F (enc_94)) — Rock/Steel answer (Rock Wrecker, Ice Beam) that demolishes Gliscor, Corviknight & Honchkrow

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
| Incoming cap | **74** |
| Trainer IDs | Normal=`1108` |
| Boss ace | Normal ace **Lv 74** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM29`, `TM35` |

**Gimmick:** Hyper-offensive Bug pivot & Mega Scizor core (Araquanid Water Bubble, Yanmega Speed Boost, Sash Kleavor, Assault Vest Golisopod, Scarf Heracross, Mega Scizor Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Bastiodon` (Seaside Cave B1F (enc_94)) — Rock/Steel answer (Rock Wrecker, Iron Head) that demolishes Mega Scizor, Araquanid & Golisopod
- **T1** `Unfezant` (Route 47 (Johto) (enc_183)) — Normal/Flying answer (Sky Attack, Double-Edge) that demolishes Heracross, Araquanid & Golisopod
- **T1** `Mothim` (Route 12 (Main) (enc_120)) — Bug/Flying answer (Sky Attack, Skitter Smack) that demolishes Heracross, Araquanid & Golisopod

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
| Incoming cap | **78** |
| Trainer IDs | Normal=`1141` |
| Boss ace | Normal ace **Lv 78** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM26` |

**Gimmick:** Bulky Normal/Fairy wall-and-sweep core (Farigiraf anti-priority, Life Orb Clefable, Chople Berry Lickilicky & Rocky Helmet Bewear, Mega Lopunny, Leftovers Miltank Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Dusknoir` (Burned Tower (Johto) (enc_171)) — Ghost/Fighting answer (Superpower, Future Sight) that breaks through Bewear, Lickilicky & Mega Lopunny
- **T1** `Annihilape` (Route 42 (Johto) (enc_163)) — Fighting/Ghost answer (Close Combat, Outrage) that breaks through Bewear, Lickilicky & Mega Lopunny
- **T1** `Blaziken` (Route 35 (Johto) (enc_155)) — Fire/Fighting answer (Hi Jump Kick, Flare Blitz) that breaks through Bewear, Lickilicky & Mega Lopunny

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
| Incoming cap | **76** |
| Trainer IDs | Normal=`1153` |
| Boss ace | Normal ace **Lv 76** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM71` |

**Gimmick:** Snow/Aurora Veil offensive blitz (Mega Abomasnow Snow Warning, Arctozolt Slush Rush, Rocky Helmet Avalugg wall, Sash Weavile & NeverMeltIce Glalie, Life Orb Mamoswine Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Sirfetch'd` (Ilex Forest (Johto) (enc_178)) — Fighting answer (Meteor Assault, FirstImpression) that demolishes Glalie, Weavile & Arctozolt
- **T1** `Beartic` (Ice Path (B3F) (enc_211)) — Ice/Fighting answer (Superpower, Stone Edge) that demolishes Glalie, Weavile & Arctozolt
- **T1** `Blaziken` (Route 35 (Johto) (enc_155)) — Fire/Fighting answer (Hi Jump Kick, Flare Blitz) that demolishes Glalie, Mega Abomasnow & Weavile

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
| Incoming cap | **80** |
| Trainer IDs | Normal=`1213` |
| Boss ace | Normal ace **Lv 80** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM13`, `TM26` |

**Gimmick:** Dragon-core sweepers with resist berries & Mega Dragalge (Life Orb Gyarados, Rocky Helmet Druddigon, Yache Garchomp, Lum Kommo-o, Mega Dragalge, Life Orb Kingdra Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Altaria` (Route 44 (Johto) (enc_166)) — Fairy/Dragon answer (Draco Meteor, Moonblast) that demolishes Garchomp, Kommo-o & Druddigon
- **T1** `Haxorus` (Dragonspiral Tower (Exterior) (enc_27)) — Dragon/Steel answer (Outrage, Iron Tail) that breaks through Druddigon, Garchomp & Kingdra
- **T1** `Sceptile` (Flower Paradise (enc_136)) — Grass/Dragon answer (Draco Meteor, Leaf Storm) that breaks through Druddigon, Garchomp & Kingdra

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
| Incoming cap | **88** |
| Trainer IDs | Normal=`1237` |
| Boss ace | Normal ace **Lv 88** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM39` |

**Gimmick:** Psychic trickery & Mega Slowbro anchor (Bronzong, Xatu Magic Bounce, Farigiraf, Sash Espathra, Life Orb Latios, Mega Slowbro Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Grimmsnarl` (Dark Cave (South) (enc_204)) — Dark/Fairy answer (Darkest Lariat, Play Rough) that breaks through Bronzong, Espathra & Farigiraf
- **T1** `Ariados` (Route 37 (Johto) (enc_157)) — Bug/Dark answer (Megahorn, Night Slash) that breaks through Bronzong, Espathra & Farigiraf
- **T1** `Spiritomb` (Bell Tower (3F) (enc_190)) — Ghost/Dark answer (Foul Play, Ominous Wind) that breaks through Bronzong, Espathra & Farigiraf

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
| Incoming cap | **88** |
| Trainer IDs | Normal=`1238` |
| Boss ace | Normal ace **Lv 88** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | — |

**Gimmick:** Toxic Debris hazards & fast Poison sweepers (Sash Glimmora, Life Orb Scolipede, Black Sludge Weezing, Pecharunt, Mega Beedrill, Band Crobat Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Chimecho` (Whirl Islands (1F) (enc_214)) — Psychic/Steel answer (Synchronoise, Flash Cannon) that breaks through Crobat, Glimmora & Mega Beedrill
- **T1** `Claydol` (Tohjo Falls (enc_187)) — Ground/Psychic answer (Psycho Boost, Earth Power) that demolishes Glimmora, Weezing & Crobat
- **T1** `Jynx` (Castelia Park (enc_1)) — Ice/Psychic answer (Psychic, Blizzard) that breaks through Crobat, Glimmora & Mega Beedrill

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
| Incoming cap | **89** |
| Trainer IDs | Normal=`1239` |
| Boss ace | Normal ace **Lv 89** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM29` |

**Gimmick:** Mixed Fighting powerhouse gauntlet (Assault Vest Hitmontop & Iron Hands, Choice Specs Lucario, Leftovers Annihilape, Rocky Helmet Buzzwole, Band Machamp Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Noctowl` (Route 35 (Johto) (enc_155)) — Psychic/Flying answer (Psychic, Hurricane) that demolishes Buzzwole, Annihilape & Hitmontop
- **T1** `Drifblim` (Reversal Mountain (Zone 48) (enc_48)) — Ghost/Flying answer (Hurricane, Psychic) that demolishes Buzzwole, Annihilape & Hitmontop
- **T1** `Staraptor` (Village Bridge (enc_97)) — Fighting/Flying answer (Brave Bird, Superpower) that demolishes Buzzwole, Annihilape & Hitmontop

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
| Incoming cap | **89** |
| Trainer IDs | Normal=`1242` |
| Boss ace | Normal ace **Lv 89** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM71`, `TM89` |

**Gimmick:** Prankster Dual Screens into Darkrai & Mega Houndoom (Light Clay Grimmsnarl, Sash Weavile, Life Orb Honchkrow, Darkrai, Mega Houndoom, Leftovers Umbreon Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Tsareena` (Pinwheel Forest (Waters) (enc_9)) — Grass/Fighting answer (Hi Jump Kick, Play Rough) that demolishes Weavile, Darkrai & Grimmsnarl
- **T1** `Hitmonlee` (Mt. Mortar (Johto) (enc_201)) — Fighting answer (Hi Jump Kick, Stone Edge) that demolishes Weavile, Darkrai & Honchkrow
- **T1** `Drednaw` (Cherrygrove City (enc_206)) — Water/Fighting answer (Superpower, Head Smash) that demolishes Weavile, Darkrai & Honchkrow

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
| Incoming cap | **90** |
| Trainer IDs | Normal=`1243` |
| Boss ace | Normal ace **Lv 90** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM71`, `TM80` |

**Gimmick:** Pseudo-legendary Dragon onslaught (Wacan Berry Gyarados, Sash Garchomp, Expert Belt Baxcalibur, Choice Band Roaring Moon, Mega Salamence, Boots Dragonite Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Abomasnow` (Giant Chasm (Crater 2) (enc_34)) — Grass/Ice answer (Blizzard, Rock Slide) that demolishes Dragonite, Garchomp & Mega Salamence
- **T1** `Golem` (Dark Cave (South) (enc_204)) — Rock/Ground answer (Rock Wrecker, Skull Bash) that breaks through Baxcalibur, Dragonite & Gyarados
- **T1** `Avalugg` (Iceberg Chamber (enc_91)) — Ice answer (Mountain Gale, Stone Edge) that demolishes Dragonite, Garchomp & Mega Salamence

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
| Incoming cap | **95** |
| Trainer IDs | Normal=`834` |
| Boss ace | Normal ace **Lv 95** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM26` |

**Gimmick:** Lv 95 All-Star Kanto Sun & Wallbreaker Finals (Leftovers Snorlax, Life Orb Venusaur, White Herb Shell Smash Blastoise, Expert Belt Mewtwo, Light Ball Partner Cap Pikachu, Mega Charizard Y Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Rampardos` (Seaside Cave B1F (enc_94)) — Rock/Dragon answer (Rock Wrecker, Outrage) that breaks through Mega Blastoise, Mega Charizard & Pikachu
- **T1** `Rhyperior` (Clay Tunnel (enc_84)) — Ground/Rock answer (Rock Wrecker, Earthquake) that breaks through Mega Blastoise, Mega Charizard & Pikachu
- **T1** `Kommo-o` (Mt. Silver Foothills (enc_142)) — Dragon/Fighting answer (Close Combat, Outrage) that breaks through Mega Blastoise, Mega Charizard & Pikachu

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 30. Rival Hugh #3 (Castelia Sewers)

| Field | Value |
| --- | --- |
| Region / split | Unova / 2 |
| Category | `rival` |
| Incoming cap | **20** |
| Trainer IDs | Normal=`588` |
| Boss ace | Normal ace **Lv 20** |
| Specialty marts ≤ split | 3 |
| Setup sponsors (mart) | `Ability Capsule` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | no (pre-Ring or Burgh exam) |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | — |

**Gimmick:** Early starter-evolution check alongside Scraggy & Yamper (Scraggy Lv 19, Yamper Lv 19, Sitrus Starter Lv 20)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Drilbur` (Relic Passage (Castelia Side) (enc_81)) — Ground answer (Dig, Rapid Spin) that breaks through Pignite & Yamper
- **T1** `Oinkologne` (Route 20 (enc_129)) — Normal/Ground answer (Dig, Covet) that demolishes Scraggy, Pignite & Yamper
- **T1** `Cottonee` (Pledge Grove (Early Forest) (enc_135)) — Grass/Fairy answer (Draining Kiss, Mega Drain) that demolishes Scraggy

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
| Incoming cap | **26** |
| Trainer IDs | Normal=`358` |
| Boss ace | Normal ace **Lv 26** |
| Specialty marts ≤ split | 4 |
| Setup sponsors (mart) | `Ability Capsule` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM78` |

**Gimmick:** Steel/Electric/Psychic Eviolite & Light Clay core (Eviolite Magnemite, Light Clay Elgyem, Eviolite Metang, Sitrus Klink Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Hippopotas` (Desert Resort (Outer) (enc_10)) — Ground answer (Dig, Take Down) that demolishes Klink, Magnemite & Metang
- **T1** `Oinkologne` (Route 20 (enc_129)) — Normal/Ground answer (Dig, Headbutt) that demolishes Klink, Magnemite & Metang
- **T1** `Arcanine` (Virbank Complex (Outer) (enc_46)) — Fire answer (Flame Wheel, Bulldoze) that demolishes Klink, Magnemite & Metang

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
| Incoming cap | **27** |
| Trainer IDs | Normal=`732` |
| Boss ace | Normal ace **Lv 27** |
| Specialty marts ≤ split | 4 |
| Setup sponsors (mart) | `Ability Capsule` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM39` |

**Gimmick:** Multi-battle Rock/Bug pressure alongside Hugh (Eviolite Carkol, Focus Sash Accelgor, Sitrus Boldore)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Tympole` (Lostlorn Forest (enc_126)) — Water answer (Muddy Water, Mud Shot) that demolishes Carkol & Boldore
- **T1** `Trapinch` (Route 4 (enc_104)) — Ground answer (Dig, Rock Slide) that demolishes Carkol, Accelgor & Boldore
- **T1** `Gurdurr` (Virbank Complex (Outer) (enc_46)) — Fighting answer (Drain Punch, Rock Tomb) that breaks through Accelgor, Boldore & Carkol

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
| Incoming cap | **32** |
| Trainer IDs | Normal=`346` |
| Boss ace | Normal ace **Lv 32** |
| Specialty marts ≤ split | 6 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM59` |

**Gimmick:** Light Clay Bronzor Trick Room + Reflect + bulky Leftovers Slowking & Stoutland Ace (Swoobat, Bronzor, Slowking, Stoutland)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Zoroark` (Lostlorn Forest (enc_126)) — Dark answer (Dark Pulse, Hex) that breaks through Bronzor, Slowking & Swoobat
- **T1** `Magneton` (Desert Resort (Outer) (enc_10)) — Electric/Steel answer (Zap Cannon, Flash Cannon) that breaks through Slowking & Swoobat
- **T1** `Klang` (Virbank Complex (Outer) (enc_46)) — Steel/Electric answer (Wild Charge, Iron Head) that breaks through Slowking & Swoobat

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 34. Rival Hugh #4 (PWT Driftveil)

| Field | Value |
| --- | --- |
| Region / split | Unova / 4 |
| Category | `rival` |
| Incoming cap | **35** |
| Trainer IDs | Normal=`368` |
| Boss ace | Normal ace **Lv 35** |
| Specialty marts ≤ split | 6 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | — |

**Gimmick:** Mid-game PWT semi-final power spike (Sitrus Scrafty, Expert Belt Boltund, Life Orb Starter Ace Lv 35)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Rhydon` (Relic Castle (Chamber 1) (enc_14)) — Ground/Rock answer (Drill Run, Hammer Arm) that breaks through Boltund, Pignite & Scrafty
- **T1** `Swanna` (Driftveil Drawbridge (Wings) (enc_96)) — Water/Flying answer (Scald, Alluring Voice) that demolishes Pignite & Scrafty
- **T1** `Whimsicott` (Route 16 (Main) (enc_125)) — Grass/Fairy answer (Dazzling Gleam, Giga Drain) that demolishes Scrafty

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 35. Rival Hugh #5 (Undella Town)

| Field | Value |
| --- | --- |
| Region / split | Unova / 6 |
| Category | `rival` |
| Incoming cap | **43** |
| Trainer IDs | Normal=`378` |
| Boss ace | Normal ace **Lv 43** |
| Specialty marts ≤ split | 9 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM78` |

**Gimmick:** Full 5-Pokémon ambush right upon entering Undella Town (Unfezant, Simipour, Assault Vest Bouffalant, Leftovers Scrafty, Life Orb Starter Ace Lv 43)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Tsareena` (Route 6 (enc_107)) — Grass/Fighting answer (Hi Jump Kick, Seed Bomb) that demolishes Scrafty, Bouffalant & Simipour
- **T1** `Poliwrath` (Floccesy Ranch (Pond) (enc_44)) — Water/Fighting answer (Drain Punch, Liquidation) that demolishes Emboar, Bouffalant & Scrafty
- **T1** `Electivire` (Mistralton Cave (2F) (enc_109)) — Electric/Fighting answer (Close Combat, ThunderPunch) that breaks through Bouffalant, Emboar & Scrafty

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
| Incoming cap | **51** |
| Trainer IDs | Normal=`584` |
| Boss ace | Normal ace **Lv 51** |
| Specialty marts ≤ split | 11 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM31`, `TM80` |

**Gimmick:** Snow + Aurora Veil Ice rush (Light Clay Abomasnow, Boots Cryogonal, Sitrus Cetitan, Focus Sash Weavile Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Beartic` (Route 7 (Main) (enc_111)) — Ice/Fighting answer (Superpower, Rock Slide) that demolishes Weavile, Abomasnow & Cetitan
- **T1** `Drednaw` (Route 14 (enc_122)) — Water/Fighting answer (Superpower, Rock Slide) that demolishes Weavile, Abomasnow & Cetitan
- **T1** `Tinkaton` (Chargestone Cave (B2F) (enc_22)) — Fairy/Steel answer (Gigaton Hammer, Brick Break) that demolishes Weavile, Abomasnow & Cetitan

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
| Incoming cap | **50** |
| Trainer IDs | Normal=`583` |
| Boss ace | Normal ace **Lv 50** |
| Specialty marts ≤ split | 11 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM59`, `TM78` |

**Gimmick:** High-speed mixed Dark/Poison/Steel ambush (Focus Sash Sneasler, Eviolite Bisharp, Focus Sash Zoroark, Weavile Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Tsareena` (Route 6 (enc_107)) — Grass/Fighting answer (Hi Jump Kick, Play Rough) that demolishes Bisharp, Weavile & Sneasler
- **T1** `Electivire` (Mistralton Cave (2F) (enc_109)) — Electric/Fighting answer (Close Combat, Bulldoze) that demolishes Bisharp, Weavile & Sneasler
- **T1** `Scrafty` (Route 4 (enc_104)) — Dark/Fighting answer (Hi Jump Kick, Crunch) that demolishes Bisharp, Weavile & Zoroark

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
| Incoming cap | **52** |
| Trainer IDs | Normal=`497` |
| Boss ace | Normal ace **Lv 52** |
| Specialty marts ≤ split | 11 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM50`, `TM71` |

**Gimmick:** Upgraded 5-mon Snow & physical-wall gauntlet (Light Clay Abomasnow, Cryogonal, Leftovers Avalugg, Cetitan, Life Orb Weavile Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Magmortar` (Route 7 (Main) (enc_111)) — Fire answer (Overheat, Focus Blast) that demolishes Abomasnow, Weavile & Avalugg
- **T1** `Crabmnable` (Seaside Cave 1F (enc_93)) — Fighting/Ice answer (Close Combat, Stone Edge) that demolishes Weavile, Abomasnow & Avalugg
- **T1** `Salazzle` (Reversal Mountain (Zone 48) (enc_48)) — Poison/Fire answer (Overheat, Sludge Wave) that demolishes Abomasnow, Avalugg & Cetitan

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
| Incoming cap | **52** |
| Trainer IDs | Normal=`348` |
| Boss ace | Normal ace **Lv 52** |
| Specialty marts ≤ split | 11 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM50` |

**Gimmick:** Frigate Deck 4-mon ninja squad (Focus Sash Sneasler, Focus Sash Accelgor, Eviolite Bisharp, Leftovers Malamar Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Charizard` (Reversal Mountain (Interior 1) (enc_49)) — Fire/Dragon answer (Overheat, Focus Blast) that demolishes Bisharp & Accelgor
- **T1** `Houndoom` (Virbank Complex (Outer) (enc_47)) — Dark/Fire answer (Overheat, Scorching Sands) that breaks through Accelgor, Bisharp & Sneasler
- **T1** `Salazzle` (Reversal Mountain (Zone 48) (enc_48)) — Poison/Fire answer (Overheat, Sludge Wave) that breaks through Accelgor & Bisharp

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---

### 40. Rival Hugh #6 (Victory Road)

| Field | Value |
| --- | --- |
| Region / split | Unova / 8 |
| Category | `rival` |
| Incoming cap | **59** |
| Trainer IDs | Normal=`684` |
| Boss ace | Normal ace **Lv 59** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM71`, `TM78` |

**Gimmick:** Full 6-mon Victory Road exam featuring Mega Scrafty & Choice Scarf Boltund (Unfezant, Sash Simipour, AV Bouffalant, Scarf Boltund, Mega Scrafty, Life Orb Starter Ace Lv 59)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Golurk` (Victory Road (Sector 1) (enc_31)) — Ground/Ghost answer (Headlong Rush, Hammer Arm) that breaks through Boltund, Bouffalant & Emboar
- **T1** `Breloom` (Victory Road (Sector 3) (enc_72)) — Grass/Fighting answer (Superpower, Power Whip) that breaks through Boltund, Bouffalant & Emboar
- **T1** `Swampert` (Chargestone Cave (B1F) (enc_21)) — Water/Ground answer (Headlong Rush, Wave Crash) that demolishes Emboar, Boltund & Bouffalant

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
| Incoming cap | **16** |
| Trainer IDs | Normal=`822` |
| Boss ace | Normal ace **Lv 16** |
| Specialty marts ≤ split | 2 |
| Setup sponsors (mart) | `Ability Capsule` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | no (pre-Ring or Burgh exam) |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | — |

**Gimmick:** Fast early Electric duo inside Virbank Gym (Voltorb Lv 16, Pikachu Lv 16)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Lechonk` (Route 20 (enc_129)) — Normal/Ground answer (Mud Shot, Covet) that demolishes Voltorb & Pikachu
- **T1** `Sunkern` (Route 20 (enc_129)) — Grass/Fire answer (Mega Drain, Razor Leaf) that punishes Voltorb
- **T1** `Sewaddle` (Route 20 (enc_129)) — Bug/Grass wallbreaker (Razor Leaf, Bug Bite) trading cleanly into Voltorb & Pikachu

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
| Incoming cap | **21** |
| Trainer IDs | Normal=`867` |
| Boss ace | Normal ace **Lv 21** |
| Specialty marts ≤ split | 3 |
| Setup sponsors (mart) | `Ability Capsule` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | no (pre-Ring or Burgh exam) |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM39` |

**Gimmick:** Fast mixed Sinnoh trio (Pachirisu Lv 19, Quilava Lv 19, Guts Taillow Ace Lv 21)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Drilbur` (Relic Passage (Castelia Side) (enc_81)) — Ground answer (Rapid Spin, Dig) that breaks through Pachirisu & Quilava
- **T1** `Steelix` (Relic Passage (Castelia Side) (enc_81)) — Steel/Ground answer (Bulldoze, Rock Tomb) that breaks through Pachirisu, Quilava & Taillow
- **T1** `Glimmet` (Virbank Complex (Outer) (enc_47)) — Rock/Poison answer (AncientPower, Acid Spray) that punishes Taillow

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
| Incoming cap | **28** |
| Trainer IDs | Normal=`823` |
| Boss ace | Normal ace **Lv 28** |
| Specialty marts ≤ split | 4 |
| Setup sponsors (mart) | `Ability Capsule` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM59`, `TM78` |

**Gimmick:** Fairy/Steel Mawilite showcase (Oddish Lv 26, Sylveon Lv 27, Mawile Ace Lv 28)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Arcanine` (Virbank Complex (Outer) (enc_46)) — Fire answer (Fire Fang, Flame Wheel) that breaks through Mega Mawile & Oddish
- **T1** `Scovillain` (Route 16 (Main) (enc_125)) — Grass/Fire answer (Flamethrower, Zen Headbutt) that breaks through Mega Mawile & Oddish
- **T1** `Mawile` (Relic Passage (Castelia Side) (enc_81)) — Steel/Fairy answer (Metal Claw, Incinerate) that breaks through Mega Mawile, Oddish & Sylveon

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
| Incoming cap | **28** |
| Trainer IDs | Normal=`833` |
| Boss ace | Normal ace **Lv 28** |
| Specialty marts ≤ split | 4 |
| Setup sponsors (mart) | `Ability Capsule` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM78` |

**Gimmick:** Electric/Psychic Manectite duel (Chingling Lv 26, Elekid Lv 27, Manectric Ace Lv 28)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Hippopotas` (Desert Resort (Outer) (enc_10)) — Ground answer (Dig, Take Down) that breaks through Chingling, Elekid & Mega Manectric
- **T1** `Oinkologne` (Route 20 (enc_129)) — Normal/Ground answer (Dig, Take Down) that breaks through Chingling, Elekid & Mega Manectric
- **T1** `Gabite` (Desert Resort (Inner) (enc_11)) — Dragon/Ground answer (Bulldoze, Dual Chop) that breaks through Chingling, Elekid & Mega Manectric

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
| Incoming cap | **32** |
| Trainer IDs | Normal=`868` |
| Boss ace | Normal ace **Lv 32** |
| Specialty marts ≤ split | 7 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM80` |

**Gimmick:** Electric/Grass pivot squad (Emolga Lv 30, Quilladin Lv 30, Heliolisk Ace Lv 32)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Rhyperior` (Relic Castle (Chamber 1) (enc_14)) — Ground/Rock answer (Rock Wrecker, Hammer Arm) that breaks through Emolga, Heliolisk & Quilladin
- **T1** `Mamoswine` (Chargestone Cave (B1F) (enc_21)) — Ice/Ground answer (Ice Fang, Rock Slide) that breaks through Emolga, Heliolisk & Quilladin
- **T1** `Sawsbuck` (Mistralton Cave (1F) (enc_108)) — Normal/Grass answer (Horn Leech, Jump Kick) that breaks through Heliolisk & Quilladin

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
| Incoming cap | **39** |
| Trainer IDs | Normal=`869` |
| Boss ace | Normal ace **Lv 39** |
| Specialty marts ≤ split | 7 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM42`, `TM48` |

**Gimmick:** High-tempo Fighting/Dragon runway duel (Hawlucha Lv 38, Pangoro Lv 38, Hakamo-o Ace Lv 39)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Delcatty` (Castelia Park (enc_1)) — Normal/Fairy answer (Moonblast, Hyper Voice) that demolishes Hakamo-o, Pangoro & Hawlucha
- **T1** `Lilligant` (Route 16 (Main) (enc_125)) — Grass/Fairy answer (Alluring Voice, Energy Ball) that demolishes Hakamo-o, Pangoro & Hawlucha
- **T1** `Slurpuff` (Castelia Park (enc_1)) — Fairy answer (Play Rough, Facade) that demolishes Hakamo-o, Pangoro & Hawlucha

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
| Incoming cap | **45** |
| Trainer IDs | Normal=`856` |
| Boss ace | Normal ace **Lv 45** |
| Specialty marts ≤ split | 9 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM42`, `TM48` |

**Gimmick:** Rain-boosted Water/Fairy Gyaradosite duel (Politoed Lv 43, Primarina Lv 43, Gyarados Ace Lv 45)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Vikavolt` (Chargestone Cave (1F) (enc_20)) — Bug/Electric answer (Zap Cannon, Energy Ball) that demolishes Mega Gyarados, Politoed & Primarina
- **T1** `Raichu` (Castelia Park (enc_1)) — Electric answer (Thunder, Surf) that demolishes Mega Gyarados, Politoed & Primarina
- **T1** `Klinklang` (Chargestone Cave (1F) (enc_20)) — Steel/Electric answer (Wild Charge, Iron Head) that demolishes Mega Gyarados, Politoed & Primarina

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
| Incoming cap | **50** |
| Trainer IDs | Normal=`858` |
| Boss ace | Normal ace **Lv 50** |
| Specialty marts ≤ split | 11 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | — |

**Gimmick:** Drizzle Rain + Blastoisinite G showdown (Pelipper Lv 48, Golisopod Lv 48, Blastoise Ace Lv 50)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Porygon-Z` (Route 9 (Main) (enc_118)) — Normal/Electric answer (Zap Cannon, Tri Attack) that demolishes Pelipper, Golisopod & Mega Blastoise
- **T1** `Jolteon` (Castelia Park (enc_1)) — Electric answer (Thunder, Aura Sphere) that demolishes Pelipper, Golisopod & Mega Blastoise
- **T1** `Lanturn` (Floccesy Ranch (Pond) (enc_44)) — Water/Electric answer (Thunder, Scald) that demolishes Pelipper, Golisopod & Mega Blastoise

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
| Incoming cap | **46** |
| Trainer IDs | Normal=`857` |
| Boss ace | Normal ace **Lv 46** |
| Specialty marts ≤ split | 11 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM71`, `TM78` |

**Gimmick:** Kalos Champion Gardevoirite showcase (Diancie Lv 44, Tyrantrum Lv 44, Gardevoir Ace Lv 46)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Tinkaton` (Chargestone Cave (B2F) (enc_22)) — Fairy/Steel answer (Gigaton Hammer, Play Rough) that demolishes Diancie, Mega Gardevoir & Tyrantrum
- **T1** `Aggron` (Mistralton Cave (1F) (enc_108)) — Steel answer (Iron Tail, Bulldoze) that demolishes Diancie, Mega Gardevoir & Tyrantrum
- **T1** `Heatmor` (Reversal Mountain (Interior 1) (enc_49)) — Fire/Steel answer (Iron Tail, Cross Chop) that demolishes Diancie, Mega Gardevoir & Tyrantrum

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
| Incoming cap | **60** |
| Trainer IDs | Normal=`859` |
| Boss ace | Normal ace **Lv 60** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM26`, `TM71` |

**Gimmick:** 5-mon Galar Champion Charizardite G showdown (Seismitoad, Aegislash, Dragapult, Rhyperior, Charizard Ace Lv 60)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Gyarados` (Victory Road (Sector 6) (enc_75)) — Water/Flying answer (Wave Crash, Earthquake) that demolishes Rhyperior, Seismitoad & Aegislash
- **T1** `Bouffalant` (Route 10 (Eternatus Shrine) (enc_145)) — Normal/Ground answer (Headlong Rush, Head Charge) that breaks through Aegislash, Mega Charizard & Rhyperior
- **T1** `Garchomp` (Victory Road (Sector 1) (enc_31)) — Dragon/Ground answer (Earthquake, Outrage) that breaks through Aegislash, Dragapult & Mega Charizard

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
| Incoming cap | **66** |
| Trainer IDs | Normal=`582` |
| Boss ace | Normal ace **Lv 66** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM26`, `TM42` |

**Gimmick:** Bug/Fighting offensive powerhouse squad (White Herb Hawlucha, AV Bouffalant, Sash Kleavor, Annihilape, Mega Pinsir, Boots Volcarona Ace Lv 66)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Talonflame` (Route 19 (enc_128, catch Fletchling)) — Fire/Flying priority breaker shredding Hawlucha, Mega Pinsir, and Kleavor cleanly
- **T2** `Tyranitar` (Clay Tunnel (enc_84)) — Bulky Rock/Dark wall crushing Volcarona, Mega Pinsir, and Kleavor
- **T1** `Squawkbily` (Route 9 (Main) (enc_118)) — Intimidate Flying pivot softening Hawlucha/Bouffalant and chunking Bug/Fighting threats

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
| Incoming cap | **66** |
| Trainer IDs | Normal=`844` |
| Boss ace | Normal ace **Lv 66** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM24`, `TM26` |

**Gimmick:** Alola Bug-type disruption & First Impression burst (Ariados, Masquerain, Sitrus Golisopod Ace Lv 66)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Talonflame` (Route 19 (enc_128, catch Fletchling)) — 4x Bug resistance and priority Brave Bird cleanly sweep Ariados and Masquerain
- **T1** `Magnezone` (Virbank Complex (Outer) (enc_46, catch Magnemite)) — Steel/Electric wall shrugging off First Impression and OHKOing Masquerain & Golisopod
- **T2** `Tyranitar` (Clay Tunnel (enc_84)) — Heavy Rock STAB demolishes Guzma’s Bug core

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
| Incoming cap | **67** |
| Trainer IDs | Normal=`1083` |
| Boss ace | Normal ace **Lv 67** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM26` |

**Gimmick:** 6-mon hyper-offensive Johto Rival clash (Sash Weavile, Boots Talonflame, Air Balloon Magnezone, Mimikyu, Mega Alakazam, Life Orb Feraligatr Ace Lv 67)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Bewear` (Village Bridge (enc_97)) — Normal/Fighting answer (Superpower, Thrash) that demolishes Magnezone, Weavile & Feraligatr
- **T1** `Mienshao` (Route 14 (enc_122)) — Fast Fighting breaker pressuring Weavile, Magnezone & Alakazam
- **T1** `Pawmot` (Pinwheel Forest (Postgame) (enc_8)) — Electric/Fighting answer (Close Combat, Double Shock) that demolishes Magnezone, Weavile & Feraligatr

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
| Incoming cap | **66** |
| Trainer IDs | Normal=`849` |
| Boss ace | Normal ace **Lv 66** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM26`, `TM52`, `TM78` |

**Gimmick:** Ultra Deep Sea climax led by Life Orb Nihilego (Bewear, Lilligant, Mismagius, Clefable, Life Orb Nihilego Ace Lv 66)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Electrode` (Route 9 (Main) (enc_118)) — Fast Electric/Steel breaker pressuring Clefable and Nihilego
- **T1** `Excadrill` (Victory Road (Sector 1) (enc_31)) — Poison-immune Ground/Steel sweeper OHKOing Life Orb Nihilego and Clefable
- **T1** `Tinkaton` (Chargestone Cave (1F) (enc_20, catch Tinkatink)) — Poison-immune Fairy/Steel wall smashing Nihilego, Clefable, and Bewear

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
| Incoming cap | **66** |
| Trainer IDs | Normal=`854` |
| Boss ace | Normal ace **Lv 66** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM24` |

**Gimmick:** Multiverse elite core anchored by Mega Baxcalibur (Corviknight, Sneasler, Samurott, Kingambit, Mega Baxcalibur Ace Lv 66)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Granbull` (Route 23 (enc_131)) — Intimidate Fairy/Fighting breaker checking Mega Baxcalibur and Kingambit
- **T1** `Magnezone` (Virbank Complex (Outer) (enc_46, catch Magnemite)) — Shuts down Corviknight and Samurott while resisting Mega Baxcalibur Ice/Dragon STAB
- **T1** `Lucario` (Victory Road (Sector 2) (enc_71)) — Fast Fighting/Steel priority breaker demolishing Kingambit and Mega Baxcalibur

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
| Incoming cap | **66** |
| Trainer IDs | Normal=`5` |
| Boss ace | Normal ace **Lv 66** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM26` |

**Gimmick:** Zoroark Illusion lead into Life Orb Zekrom climax (Zoroark, Klinklang, Archeops, Vanilluxe, Life Orb Zekrom Ace Lv 66)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Granbull` (Route 23 (enc_131)) — Intimidate Fairy/Fighting wall handling Zoroark and Zekrom
- **T1** `Excadrill` (Victory Road (Sector 1) (enc_31)) — Electric-immune sweeper threatening Zekrom, Klinklang, Archeops, and Vanilluxe
- **T1** `Lucario` (Victory Road (Sector 2) (enc_71)) — Fast Fighting/Steel breaker punishing Zoroark, Klinklang, and Vanilluxe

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
| Incoming cap | **66** |
| Trainer IDs | Normal=`456` |
| Boss ace | Normal ace **Lv 66** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM24`, `TM26`, `TM35` |

**Gimmick:** Iconic 6-mon balanced Champion squad with Mega Garchomp (Spiritomb, Flame Orb Milotic, Glaceon, Togekiss, Life Orb Lucario, Mega Garchomp Ace Lv 66)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Clefable` (Giant Chasm (Crater 1) (enc_32)) — Fairy wall checking Spiritomb and Mega Garchomp while roasting Lucario with Flamethrower
- **T1** `Mamoswine` (Giant Chasm (Crater 1) (enc_32)) — Priority Ice Shard + Ground STAB revenge-killing Mega Garchomp and pressuring Togekiss/Lucario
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
| Incoming cap | **80** |
| Trainer IDs | Normal=`1235` |
| Boss ace | Normal ace **Lv 80** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM13`, `TM42` |

**Gimmick:** Radio Tower climax trio (Mienshao Lv 78, Aegislash Lv 79, Gyarados Ace Lv 80) followed by Lv 80 Destruction Yveltal under Cap 80

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Lanturn` (Dark Cave (South) (enc_204)) — Water/Electric answer (Thunderbolt, Hydro Pump) that demolishes Mega Gyarados
- **T1** `Luxray` (Cherrygrove City (enc_206)) — Electric/Dark answer (Supercell Slam, Play Rough) that demolishes Mega Gyarados, Aegislash & Mienshao
- **T1** `Klinklang` (Clay Tunnel (North) (enc_85)) — Steel/Electric answer (Wild Charge, Iron Head) that demolishes Mega Gyarados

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
| Incoming cap | **87** |
| Trainer IDs | Normal=`1262` |
| Boss ace | Normal ace **Lv 87** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM13` |

**Gimmick:** Sun-boosted Fire/Ghost/Ground trio (Torkoal Lv 85, Ceruledge Lv 86, Golurk Ace Lv 87)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Simipour` (Route 42 (Johto) (enc_163)) — Water answer (Water Spout, Crunch) that breaks through Ceruledge, Golurk & Torkoal
- **T1** `Cramorant` (Route 32 (Johto) (enc_152)) — Flying/Water answer (Hydro Pump, Ice Beam) that breaks through Ceruledge, Golurk & Torkoal
- **T1** `Kabutops` (Mt. Mortar (1F) (enc_202)) — Rock/Water answer (Wave Crash, Rock Wrecker) that breaks through Ceruledge, Golurk & Torkoal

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
| Incoming cap | **87** |
| Trainer IDs | Normal=`1260` |
| Boss ace | Normal ace **Lv 87** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM31` |

**Gimmick:** Full Lv 87 6-mon Rival climax (Sash Weavile, Boots Crobat, Magnezone, Sash Gengar, Assault Vest Tyranitar & Feraligatr Ace)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Machamp` (Floccesy Ranch (Inner) (enc_45, or Goldenrod Dept. Store 5F Lv 70 Trade)) — Ready-raised Guts Fighting breaker (Close Combat, Bullet Punch, Knock Off) that OHKOs Tyranitar, Weavile & Magnezone
- **T1** `Emboar` (Route 15 (Postgame) (enc_124)) — Fire/Ground answer (Headlong Rush, Rock Wrecker) that demolishes Magnezone, Crobat & Gengar
- **T1** `Luxray` (Cherrygrove City (enc_206)) — Electric/Dark answer (Supercell Slam, Superpower) that demolishes Tyranitar, Weavile & Crobat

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
| Incoming cap | **95** |
| Trainer IDs | Normal=`1254` |
| Boss ace | Normal ace **Lv 95** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM13`, `TM71` |

**Gimmick:** Lv 95 Co-Equal Legend gauntlet with Reshiram & Mega Emboar (Diancie, Tornadus, Iron Leaves, Choice Scarf Dragapult, Choice Specs Reshiram, Mega Emboar Ace Lv 95)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Primarina` (Lake of Rage (Johto) (enc_165)) — Water/Fairy answer (Hydro Pump, Moonblast) that demolishes Mega Emboar, Diancie & Dragapult
- **T1** `Omastar` (Relic Passage (Driftveil Side) (enc_82)) — Rock/Water answer (Hydro Pump, Meteor Beam) that demolishes Mega Emboar, Diancie & Reshiram
- **T1** `Flygon` (Dragonspiral Tower (Exterior) (enc_27)) — Ground/Dragon answer (Headlong Rush, Dragon Rush) that breaks through Diancie, Dragapult & Mega Emboar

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
| Incoming cap | **95** |
| Trainer IDs | Normal=`1255` |
| Boss ace | Normal ace **Lv 95** |
| Specialty marts ≤ split | 12 |
| Setup sponsors (mart) | `Ability Capsule`, `White Herb`, `Mental Herb`, `Heavy-Duty Boots`, `Safety Goggles`, `Power Herb`, `Focus Sash`, `Weakness Policy`, `Assault Vest`, `Choice Band`, `Choice Specs`, `Choice Scarf`, `Life Orb` |
| Status berries (mart) | `Oran Berry`, `Pecha Berry`, `Cheri Berry`, `Chesto Berry`, `Sitrus Berry`, `Lum Berry` |
| Player Mega usable | yes |
| Candidate gates | 3 solutions |
| Curriculum TMs cited | `TM29`, `TM52` |

**Gimmick:** Lv 95 Co-Equal Legend gauntlet with Genesect, Thundurus, Reshiram & Mega Excadrill (Choice Scarf Genesect, Life Orb Thundurus, Samurott, Sash Dragapult, Reshiram, Mega Excadrill Ace Lv 95)

**Intended solutions (curriculum / candidate-gate coverage):**

- **T1** `Typhlosion` (Burned Tower (B1F) (enc_172)) — Fire/Ground answer (Eruption, Earth Power) that demolishes Genesect, Mega Excadrill & Reshiram
- **T1** `Florges` (Route 35 (Johto) (enc_155)) — Fairy/Grass answer (Moonblast, SolarBeam) that breaks through Dragapult & Samurott
- **T1** `Meganium` (Flower Paradise (enc_136)) — Grass/Fairy answer (Moonblast, SolarBeam) that breaks through Dragapult, Mega Excadrill & Reshiram

**Open audit (remaining TODO):**

| Check | Status |
| --- | --- |
| reachable species notes | TODO |
| catch up cost | TODO |
| ai preferences | TODO |

---
