# Late Unova & early Johto EXP audit (structural)

This audit covers the internal base. [Act III](../../../docs/unwritten/README.md#the-campaign) starts a new level curve.

Research date: 2026-12-15. **Documentary / source audit only** — not blind playtest. Examines the Marlon → late Unova cap transition and New Bark / early Johto EXP pacing.

Evidence buckets: [PREP_WINDOW_LEARNINGS.md](../other_hacks/PREP_WINDOW_LEARNINGS.md) (Discord leads), [`nds/payload/difficulty_rules.c`](../../../nds/payload/difficulty_rules.c), Unwritten base specs (`data/unwritten/base/curriculum.json`, `encounters.json`, `trainers_*.json`).

---

## 1. Layer 1 vs Unwritten base — Unova badge caps & the old **74** hook

Boundless Black 2 drives badge caps through `B2_GetActiveLevelCap()` (Layer 1 **Vol. I** still uses the `kUnovaBase` ladder when Unwritten base TR3D is absent). **Layer 2 Unwritten base** remaps each matching vanilla cap through `kUnovaVol2` and replaces the single late-story **74** plateau with a **two-step** post-Marlon ladder gated by Ghetsis.

| Badge # | Layer 1 `kUnovaBase` | Unwritten base `kUnovaVol2` | Δ (Normal) |
| ---: | ---: | ---: | ---: |
| 1 | 15 | 13 | −2 |
| 2 | 21 | 18 | −3 |
| 3 | 28 | 24 | −4 |
| 4 | 34 | 30 | −4 |
| 5 | 38 | 35 | −3 |
| 6 | 45 | 41 | −4 |
| 7 | 53 | 47 | −6 |
| 8 (Marlon) | 58 | 52 | −6 |

**After Marlon (vanilla active cap 74 on the BW2 timeline):**

| Story state | Vanilla hook | Shared Unwritten base player cap (Normal & Challenge) | Challenge enemy band (`+4` native offset) |
| --- | ---: | ---: | ---: |
| Giant Chasm / pre-Ghetsis (`0x0375` **not** set) | 74 | **57** | **61** |
| Post-Ghetsis → E4 / Iris | 74 | **62** | **66** |

Source (late branch in [`nds/payload/difficulty_rules.c`](../../../nds/payload/difficulty_rules.c)):

```c
// Flag 0x0375 = Ghetsis defeated: Lv 57 for Colress/Ghetsis -> Lv 62 for E4/Iris (shared Normal & Challenge)
return (cap == 74u && ev && !B2_EventWork_CheckFlag(ev, 0x0375u)) ? 57u : 62u;
```

### Design notes (catch-up & memory of “50s → 74”)

| Lead | Structural read |
| --- | --- |
| CharizardMT / Will (**21:15–21:16**): felt like **~50s → 74** after Marlon; Johto “had no caps” | Treat as **experience lead** for an unspecified build (Layer 1, pre-split late cap, or Easy caps off). Current Unwritten base **compresses** the Marlon→League band: max Normal jump Marlon→Ghetsis window is **52 → 57 (+5)**, not **58 → 74 (+16)**. See [PREP_WINDOW_LEARNINGS.md](../other_hacks/PREP_WINDOW_LEARNINGS.md) §4. |
| Discord “74” anchor | Still the incoming **Vol. I cap** Unwritten base hooks; players who remember **74** may be recalling Vol. I hard caps, not the **57/62** split. |
| Catch-up affordances (structural) | League Mart 5+: unlimited stones, **₽1,200 Rare Candy**, Ether (`economy_marts.json`); gifts like Kubfu **Lv 62** for Johto entry (`trades_gifts.json`). **Blind affordability** still open. |

**Open (feel, not structure):** time to fill **52→57** and **57→62** bands with legal EXP under Edge clamp in blind playtesting.

---

## 2. Johto `kJohtoBaseCaps` (post-Unova HoF, flag `0x0960`)

Unwritten base replaces vanilla’s coarse Johto badge formula (`76 + 2×badges` below 8 badges) with a smooth **+2** ladder shared by Normal and Challenge so Challenge Mode's native `+4` enemy bonus levels stay above the player's cap.

| Johto badges (`0x3F62`–`0x3F69`) | Gym (Act) | Shared Unwritten base player cap | Challenge enemy band (`+4`) |
| ---: | --- | ---: | ---: |
| 0 | (entry; Chuck next) | **66** | **70** |
| 1 | Chuck | **68** | **72** |
| 2 | Jasmine | **70** | **74** |
| 3 | Morty | **72** | **76** |
| 4 | Falkner (Act II open order) | **74** | **78** |
| 5 | Bugsy | **76** | **80** |
| 6 | Pryce | **78** | **82** |
| 7 | Whitney | **80** | **84** |
| 8 + VR Silver #3 (`EventWork 0x5182 ≥ 1`) | Indigo band | **90** | **94** |
| Incomplete VR with 8 badges | — | **87** (clamp) | **91** |
| Post–Johto HoF (`0x352B`) | Mt. Silver / Red | **95** | **99** |
| Red defeated (`0x3211`) | — | **100** | **100** |

Source: `kJohtoBaseCaps[9]` and post-Unova branch in [`nds/payload/difficulty_rules.c`](../../../nds/payload/difficulty_rules.c).

**Base Johto scaling** — nonlinear gym order adjusts trainer levels toward the **live** `kJohtoBaseCaps[jb]` ace target (`kAct2Gyms` table, same file). Structural intent: open-order Johto keeps **cap ≡ badge band**, not vanilla order.

---

## 3. New Bark / early Johto — wild vs trainer EXP vs Edge cap

### Discord lead (cited)

| Time | Speaker | Claim |
| --- | --- | --- |
| 21:15–21:16 | CharizardMT / Will | Johto felt **uncapped** in memory; **New Bark wilds vs trainer EXP** felt tense |

Full table: [PREP_WINDOW_LEARNINGS.md](../other_hacks/PREP_WINDOW_LEARNINGS.md#discord-leads-user-supplied).

### Structural facts (current Unwritten base)

| Layer | Johto entry cap (Normal) | Caps enabled? |
| --- | ---: | --- |
| Easy | — | **OFF** (`difficulty == 0`) — matches “no caps” **if** player uses Easy postgame |
| Normal / Challenge | **66** (0 Johto badges, pre-Chuck) | **ON** (HoF flag `0x0960` keeps Edge EXP through Johto) |

**Wild (Route 29 — New Bark meadows):** `encounters.json` grass **Lv 8–11** (`split` 9). At cap **66**, Edge EXP grants **no battle EXP** to mons already at/above cap; wilds far below cap yield negligible leveling value for the main team (standard EXP curve), so **wild grinding is not a catch-up vector**.

**Trainers (early Johto):** Unwritten base postgame route specs use **elite/postgame levels** (e.g. Johto `trainers_routes.json` regulars **~65–67**, Chuck ace band **64–66** per `trainers_johto.json` / `curriculum.json` `cap: 66`). Trainer fights remain the **primary EXP source** inside the cap window.

**Tension design note (structural, not playtest-verified):**

1. **Wild/trainer asymmetry** — intentional route ecology (low wild split-9 BST ceiling per Law 8) vs **tactical route tax** at postgame trainer levels; caps force **trainer engagement** over mass wild sweeps.
2. **“No caps” memory** — may conflate **Easy**, **pre-Unwritten base**, or **caps-off Layer 1** Johto; current source **does** enforce caps on Normal/Challenge after Unova HoF.
3. **Prep-window link** — first Johto milestone Chuck **`cap` 66** aligns with curriculum aces; see [BOUNDLESS_PREP_WINDOWS.md](BOUNDLESS_PREP_WINDOWS.md).

---

## 4. EXP clamp mechanics (all regions)

Edge EXP uses **max EXP = Lv(cap+1) − 1** (`c_hook_clamp_battle_exp_edge`, `c_hook_clamp_exp_at_level_edge`). This is **hard zero additional EXP** at cap (contrast Radical Red **soft** cap and Inclement **1 EXP/KO** — see [LEVEL_CAPS_AND_PREP.md](../../../docs/unwritten/reference/LEVEL_CAPS_AND_PREP.md)).

---

## Related

- Player cap ladders: [LEVEL_CAPS_AND_PREP.md](../../../docs/unwritten/reference/LEVEL_CAPS_AND_PREP.md)
- Milestone stubs: [boundless_prep_windows.json](boundless_prep_windows.json) · [BOUNDLESS_PREP_WINDOWS.md](BOUNDLESS_PREP_WINDOWS.md)