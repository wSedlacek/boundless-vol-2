# Boundless Black 2 Vol. III — Pre-Postgame Story Architecture & ROM Audit

Authoritative engineering and narrative specification for the Vol. III Stage 1–2 pre-postgame trilogy campaign (**Act I: BW1 Hilbert** → **Act II: BW2 Rosa** → **Act III: Fresh-Start Johto** → **Return #1: Giant Chasm** → **Twist #2** → **Return #2: Accumula Town** → **True Ending**).

Every Zone ID, Script File ID (`a/0/5/6`, BW1 `a/0/5/7`), Text Bank ID (`a/0/0/3`), Entity File ID (`a/1/2/6`, BW1 `a/1/2/5`), Trainer ID (`a/0/9/1`, BW1 `a/0/9/2`), EventWork, and EventFlag in Section 3 was audited directly against `roms/boundless_black2.nds` (1,268 zones) and `roms/Pokémon Black (USA, Europe).nds` (427 zones).

---

## 0. Locked Design Decisions

| Parameter | Locked Specification |
| --- | --- |
| **Pre-Postgame Scope** | `ACT1` (BW1 Hilbert) → `ACT2` (BW2 Rosa) → `ACT2_FRACTURED` → `ACT3_JOHTO` (Fresh-Start Johto) → `ACT3_HILBERT_FOUND` → `ACT3_RETURN1_CLEARED` → `TRUE_ENDING`. |
| **Level Curve (Option A — "Triple Convergence")** | **Act I (BW1)**: `[15, 21, 25, 30, 35, 40, 44, 48, 55]`, N/Ghetsis climax `58`, BW1 postgame `75`.<br>**Act II (BW2)**: `[13, 18, 24, 30, 35, 41, 47, 52]`, Giant Chasm Ghetsis `57`.<br>**Act III (Fresh-Start Johto)**: `[15, 20, 25, 31, 36, 42, 48, 55]`, Return #1 Giant Chasm `57`.<br>**Postgame**: BW2 League / Iris `62`, BW1 Postgame `75`, Indigo Plateau `82/86`, Mt. Silver `95`. |
| **Unwiped Cumulative Pokédex & Hand-Me-Down Anchor** | **The Pokédex NEVER resets** across Act I, Act II, or Act III in either play order (`PokemonDexSave` + `B2DEXEXT` carry straight through). After Act I, Hilbert leaves his corner-scratched Unova Pokédex with Prof. Juniper; at Act II's start (`S2-01`), Bianca hands Rosa **that exact Pokédex with Hilbert's entries still intact** (`tools/vol3/aspertia.py`) so it acts as a tangible gameplay link. In Order 2 (`Act II → Mandatory Act I`), the Pokédex also carries untouched into Act I—deliberately left unexplained in dialogue (open to player speculation about Celebi's resonance). At Giant Chasm (`S2-04`), Kyurem's overload keeps every Pokédex entry intact while snapping its **Owner ID / PC storage lock** back to Hilbert's ID (`Vault #2`). |
| **Mandatory Act I (Both Play Orders)** | Act I is **never optional**. Players starting in Act I play `Act I → Title Screen (Continue) → Act II → Fracture → Title Screen (Continue) → Act III → True Ending → Title Screen (Continue) → Postgame`. Players starting in Act II play `Act II → Fracture → Title Screen (Continue) → mandatory Act I → Title Screen (Continue) → Act III → True Ending → Title Screen (Continue) → Postgame`. |
| **Title-Screen Act Boundary Rule** | **Every Act ending saves cleanly and returns to the Title Screen so the player presses Continue to begin the next Act (or Postgame)** — Act I → Act II (`VOL3_SCENE_TWO_YEARS_LATER`), Act II Fracture → Act III (`VOL3_SCENE_ACT3_WAKE`) or Order 2 Act I (`VOL3_SCENE_MEMORIES`), Order 2 Act I → Act III (`VOL3_SCENE_RETURN`), and Act III Return #2 True Ending → Postgame (`vol3_campaign_create_title_return_event`). |
| **Act II Mid-Battle Fracture** | Occurs during Ghetsis (`tr=345`) in Giant Chasm Cave (`z=604`). Atomically vaults Rosa's Act II Party + PC into Vault #2 inside the 2 MiB `save.sav`, **preserves the live Pokédex intact** while activating Hilbert's Owner ID / PC storage lock (`VOL3_DEX_FLAG_HILBERT_ACTIVE`), and returns to Title Screen / Aspertia Home (`z=428`). Meanwhile, N's dragon breaks free and wrecks Plasma's weapon so Ghetsis retreats and Unova stays safe while Rosa rebuilds in Johto. |
| **Johto Map Pipeline** | Johto map layouts pull retiled data from `Trinsic64/Heartfelt-Gold` through a clean-room HGSS→BW2 converter at build time. Zero third-party binaries are committed to git. Conversion preserves Base BB2 Johto Zone IDs (`1024..1267`), keeping all script/entity/text/warp IDs in Section 3 invariant. |
| **Hard Exclusions** | Zero dimensional expeditions, zero portal/wormhole menus, zero Team Flare / Lysandre / Kalos-plot carryovers in Johto, zero Professor Sada Paradox time-break in Ilex Forest. |

---

## 1. Locked Causal-Loop & State-Machine Specification (D03–D09)

### 1.1 Decision Register Resolution (D03–D09)

| ID | Topic | Locked Resolution |
| --- | --- | --- |
| **D03** | Truth / Ideals choice & Order 2 Coin Flip | In BW1 Accumula Town (`z=397`, relocated `z=1677`, `scr=794`/`2650`), during Hilbert's first meeting with N (`tr=64`/`1408`), a binary prompt (`Truth` vs `Ideals`) writes `VOL3_BW1_WORK_IDEOLOGY` (`0x41F0`: `1=TRUTH`, `2=IDEALS`), which dynamically assigns Reshiram vs. Zekrom in Act I and (in Order 1) Black vs. White Kyurem in Act II. **In Order 2 (`Act II first`), Act II's dragon version (Black 2 / Black Kyurem vs. White 2 / White Kyurem) is decided by a 50/50 coin flip at game creation** (`vol3_save_roll_act2_dragon_coinflip` in `header_flags` bits 10..11); if the player's later Act I choice contradicts that coin flip, **both are preserved as part of the fractured-timeline plot** (`vol3_save_has_dragon_paradox`). On Return #2, the goal is to **erase that polarized Act I dragon-war campaign before it begins** by refusing the split so Young N abandons Ghetsis's formula on day one. |
| **D04** | Mid-battle rules violation & party/PC loss | Deterministic narrative hook inside Ghetsis (`tr=345`, Giant Chasm `z=604`). Trigger fires only **after** Rosa earns the legitimate KO on Ghetsis's final Pokémon (works for any party size, move, status, or Nuzlocke state; ordinary defeats before the trigger retry normally at the Pokémon Center). Victory resolution aborts: Kyurem's resonance snaps Hilbert's hand-me-down Pokédex in Rosa's pocket back to Hilbert's OT/TID, locking out Rosa's 6 belt Pokémon & PC boxes (zero Nuzlocke death marks; Bag items remain intact). Vault #2 archives Rosa's Act II roster safely; live Party and PC become empty; N's dragon shatters Plasma's weapon so Ghetsis flees; scene cuts to Title Screen → Aspertia Home (`z=428`) (or mandatory Act I first in Order 2). |
| **D05** | Hilbert's Pokédex & Aspertia opening | Rosa wakes in her Aspertia house (`z=428`, single-floor interior) with an empty belt and PC `TRAINER ID MISMATCH`. Every entry in the corner-scratched Pokédex Bianca gave her in `S2-01` is **still intact** (the Pokédex never resets), **yet its Owner ID / PC storage lock snapped back to Hilbert's ID from two years ago**, locking out Rosa's Act II team (`Vault #2`). Bianca gives Rosa a Lv. 5 Johto-run partner (Grookey/Fennekin/Popplio) and directs her to Castelia Pier (`z=36`) where N is waiting to cross to Olivine City (`z=1025`). |
| **D06** | Act II pivot battle | Locked to **Ghetsis (`tr=345`)** in Giant Chasm Cave (`z=604`, `scr=1208`), immediately after the Fused Kyurem sequence. |
| **D07** | Causal-loop mechanism | **Single-world Kyurem Dragon-Split + Living-Memory Celebi Recoil** (not parallel dimensions and not a software XOR database). Kyurem is the empty husk of Unova's split Original Dragon. When Ghetsis overdrives Colress's DNA-Splicer amplifier at Giant Chasm, Kyurem violently tries to collapse the Truth/Ideals split onto the nearest anchor of the original Dragon Hero—**Hilbert's old Pokédex in Rosa's pocket**—reverting its logs to Hilbert's ID and locking Rosa's team into Vault #2. On Return #1, Celebi opens the **living memory of Giant Chasm** anchored in **Rosa's mind alone** (every Pokémon bonded to her mind fights beside her; shattering the overload restores Vault #2 and auto-snaps her straight back to Ilex Shrine), **but** breaking Kyurem's overload inside Celebi's leap sends a 0.8-second temporal recoil two years backward along Hilbert's Pokédex thread to **Accumula Town (`z=397`)**—paying off Colress's Mistralton & Route 4 spikes, threatening to erase one protagonist's era, and pinning Celebi in the rift until Hilbert's mind refuses the split. |
| **D08** | Why only Rosa loses access, why Hilbert is in Johto, and Celebi's mental-only time travel | **Why only Rosa**: Only Rosa carried Hilbert's physical Pokédex into Giant Chasm, giving Kyurem's forced-fusion resonance a direct Dragon-Hero anchor to latch onto (explaining why N's team isn't locked out and eliminating any hardware-teleportation paradox).<br>**Why Hilbert is in Johto**: After Act I, Hilbert left his Unova Pokédex with Prof. Juniper and departed quietly (matching vanilla BW2 Nuvema canon), sailing to Johto (simultaneous with HGSS) to seek answers from Ecruteak's towers and Blackthorn's dragon clan on how Unova's split dragon can coexist without erasing either half. Hilbert does **not** know about Giant Chasm until N and Rosa catch up to him at Dragon's Den.<br>**Why 8 Johto Gyms**: Rosa's Lv. 5 partner cannot survive Giant Chasm's Lv. 57 Ghetsis/Kyurem, and Clair requires 8 Johto Badges before admitting outsiders to Dragon's Den (`z=1182`).<br>**Celebi's strict mental-only rules**: (1) **Time travel is NEVER physical — only of the mind, and only to places the traveler has personally been before.** Nobody teleports bodies into the past or creates duplicates. Only **Rosa** stood in Giant Chasm (so only Rosa's mind makes Return #1); only **Hilbert** stood in Accumula Plaza two years ago (so only Hilbert's mind makes Return #2 — making finding Hilbert essential to break Twist #2!). (2) **Conservation Invariant**: Celebi carries the traveler's memories and the strength of their forged bonds intact without erasing Act I, Act II, or Act III. |
| **D09** | BW2 League / Iris placement | **Postgame (Cap 62)**. The Giant Chasm fracture interrupts Act II before Victory Road and the Unova League. Once `TRUE_ENDING` clears the loop, Rosa challenges Victory Road, the BW2 Elite Four, and Champion Iris (`Cap 62`) as the first postgame pillar, alongside BW1 Postgame (`Cap 75`) and Johto Indigo Plateau (`Cap 82/86`) → Mt. Silver (`Cap 95`). |

---

### 1.2 Story Phase State Machine

```mermaid
stateDiagram-v2
    [*] --> ACT1 : New Game (Order 1 — Hilbert)
    [*] --> ACT2 : New Game (Order 2 — Rosa)
    ACT1 --> ACT2 : BW1 N & Ghetsis cleared (Vault #1 sealed, Dex1 snapshotted)
    ACT2 --> ACT2_FRACTURED : Giant Chasm Ghetsis tr=345 KO trigger (Vault #2 sealed, Dex2 saved)
    ACT2_FRACTURED --> ACT1 : Order 2 (bw1_completed == 0) — wiped Pokédex pulls back to mandatory Act I
    ACT2_FRACTURED --> ACT3_JOHTO : Order 1 (or after Order 2 Act I) — Aspertia wake-up -> Bianca starter -> Castelia Pier N ferry
    ACT3_JOHTO --> ACT3_HILBERT_FOUND : Dragon's Den Shrine z=1182 silent reunion with Hilbert & N
    ACT3_HILBERT_FOUND --> ACT3_RETURN1_CLEARED : Ilex Shrine z=1120 -> Return #1 Giant Chasm z=604 clear (Vault #2 unlocked)
    ACT3_RETURN1_CLEARED --> TRUE_ENDING : Ilex Shrine Twist #2 (N + Colress + Hilbert) -> Return #2 Accumula z=1677 -> Refuse the split (Vault #1 + Dex merge + Free Celebi)
```

#### Exact State Transition Matrix

Proposed persistent enum in `Vol3SaveState` (`V3BW` metadata, `compat/boundless-vol3/src/vol3_save_timeskip.h`): `uint8_t story_phase` (`0..6`) + `uint8_t binary_choice` (`0=UNSET, 1=TRUTH, 2=IDEALS, 3=NEGATED`).

| State (`Vol3StoryPhase`) | Active Era & Protagonist | Level Cap Curve | Active Party & Live PC | Vault #1 (Hilbert BW1) | Vault #2 (Rosa BW2) | Pokédex State | Badges | Partner Switch | Celebi Time Travel | Exit Trigger |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `0: ACT1` | `VOL3_ERA_BW1`, Hilbert | `[15,21,25,30,35,40,44,48,55]`, climax `58` | Hilbert's BW1 Party + PC (Lv 5→58) | Empty (live) | Empty | Act I live Dex (`Dex1`) | BW1 0..8 (`bw1_badges`) | Locked | Locked | Clear BW1 N's Castle (`z=1558`, N `1930/1931` + Ghetsis `1576`) |
| `1: ACT2` | `VOL3_ERA_BW2`, Rosa | `[13,18,24,30,35,41,47,52]`, Ghetsis `57` | Rosa's BW2 Party + PC (Lv 5→57) | **Sealed** in `V3PC` flash (`0x100000`, up to 1,208 mons) | Empty (live) | Fresh blank Act II Dex (`Dex2`), granted by Bianca at `z=427` | BW2 0..8 (Unova) | Locked | Locked | Lethal KO on Ghetsis's (`tr=345`) final mon in Giant Chasm (`z=604`) |
| `2: ACT2_FRACTURED` | `VOL3_ERA_BW2`, Rosa | Cap `15` (pre-ferry Aspertia/Castelia) | **Empty** (0 Party, 0 PC; PC Link displays `TRAINER ID MISMATCH`) | **Sealed** | **Sealed** in Vault #2 (`0x180000`, Act II Party + PC + Bag/Dex2 snapshot) | **Hilbert's `Dex1` loaded** into live Pokédex block (physical hook) | BW2 8 badges shown greyed/locked on PC Link; Johto 0 | Locked | Locked | Bianca/Juniper authenticate `Dex1` -> Castelia Pier (`z=36`) ferry to Olivine (`z=1025`) |
| `3: ACT3_JOHTO` | `VOL3_ERA_BW2` (Johto), Rosa | Option A: `[15,20,25,31,36,42,48,55]` | Fresh-start Johto Party + PC (Lv 5 Grookey/Fennekin/Popplio from Bianca -> Lv 55) | **Sealed** | **Sealed** | `Dex1` active (new Johto catches append cleanly to live Dex) | Johto 0..8 tracked in `V3BW.johto_badges` | Locked | Locked | Reunite with Hilbert & N at Dragon's Den Shrine (`z=1182`) after earning 8 Johto Badges |
| `4: ACT3_HILBERT_FOUND` | `VOL3_ERA_BW2` (Johto), Rosa + Hilbert | Cap `55` → Return #1 `57` | Live Johto Party + PC **+ Vault #1 restored immediately into PC** | **Unlocked & Claimable** into PC (+ Act I Mega Stones) on Dragon's Den reunion | **Sealed** | `Dex1` + Johto progress | Johto 8 | Locked until True Ending | **Story-scripted only** at Ilex Forest Shrine (`z=1120`) → Giant Chasm (`z=604`) | Return #1: shatter Kyurem's overload & defeat Ghetsis (`tr=345`, Cap `57`) cleanly |
| `5: ACT3_RETURN1_CLEARED` | `VOL3_ERA_BW2`, Rosa + Hilbert | Cap `57` (Return #2 prep) | Live Johto Party + PC **+ Vault #1 + Vault #2 restored** | **Unlocked** (already restored) | **Unlocked & Claimable** into PC (all Act II mons, held items, nicknames, `Dex2` restored) | `Dex1` + `Dex2` **partial merge** (discrepancy markers highlight Act I/II split) | Unova 8 + Johto 8 | Locked until True Ending | **Story-scripted only** at Ilex Shrine (`z=1120`) → Accumula Town (`z=1677`) | Return #2: Hilbert's mind refuses the Truth/Ideals split at Accumula Town (`z=1677`) |
| `6: TRUE_ENDING` | Free switch (`VOL3_ERA_BW1` or `VOL3_ERA_BW2`), Rosa + Hilbert | Postgame: BW2 League `62`, BW1 Postgame `75`, Indigo Plateau `82/86`, Mt. Silver `95` | Unified live PC + Party (Act I + Act II + Act III teams coexist) | **Unlocked** (already restored on Hilbert reunion) | **Unlocked** (already restored on Return #1) | **Full Union Merge** (`Dex1 ∪ Dex2 ∪ Johto` into National Pokédex) | All 24 badges (BW1 8 + BW2 8 + Johto 8) active | **Free Switch** (`VOL3_SWITCH_TRAINER`) | **Free Era Travel** (`vol3_travel_to_era` via Town Map/Celebi) | Saves & returns to Title Screen → Continue opens Postgame freely (`62 / 75 / 82 / 95`) |

---

### 1.3 Exact Causal-Loop Invariant (Zero-Gap Formal Rules)

1. **No Multiverse / No Branch Cloning**: There is one continuous timeline. No parallel dimensions or software databases are involved — the fracture is a **Pokémon-lore resonance collapse** driven by **Kyurem** (the empty husk of Unova's split Original Dragon) and **Celebi's mental-only time travel**.
2. **Why Only Rosa Is Hit & Why Return #1 Causes Twist #2**:
   - After Act I, Hilbert leaves his corner-scratched Unova Pokédex with Prof. Juniper, who tunes it up (leaving his Unova entries intact!) and has Bianca hand it to Rosa at the start of Act II (`S2-01`). The Pokédex **never resets** in any act or order (in Order 2, its survival into Act I is intentionally left unexplained).
   - At Giant Chasm (`z=604`), Ghetsis overdrives Colress's DNA-Splicer amplifier on Kyurem. Trying to force one single Dragon-Hero bond, Kyurem's surge latches onto **Hilbert's old Pokédex in Rosa's pocket** — keeping every Pokédex entry intact while snapping its **Owner ID / PC storage lock** back to Hilbert's ID and sealing Rosa's Act II belt & PC into **Vault #2** while N's dragon shatters Plasma's weapon so Ghetsis retreats.
   - Because **time travel is strictly mental (never physical) and only reaches places that specific traveler has personally been**, **only Rosa's mind** can return to Giant Chasm on **Return #1** (`S3-08`). Shattering Ghetsis's overload cleanly restores **Vault #2** (and **Vault #1** was already restored the moment Rosa reunited with Hilbert at Dragon's Den `S3-07`).
   - **Non-local side effect (Twist #2, `S3-09`)**: Breaking Kyurem's overload while Celebi's mental jump is open sends a temporal recoil two years backward along **Hilbert's Pokédex thread** to **Accumula Plaza (`z=397`)**, hardening N's opening Truth/Ideals question into a rigid split that still divides Unova's two eras and records.
3. **Why Only Hilbert Can Make Return #2 Without Paradox**:
   - Rosa was never at Accumula Plaza two years ago — **only Hilbert** was. So on **Return #2** (`S3-10`), **only Hilbert's mind** leaps back into his own Act I body on Accumula Plaza (zero duplicate bodies, zero physical Rosa).
   - Flipping `Truth -> Ideals` (or `Ideals -> Truth`) only re-arms the dragon war. **Refusing the split** (`binary_choice = NEGATED`, holding Rosa's journey beside his own) makes Young N walk away from Ghetsis's formula right on Accumula Plaza—**erasing the polarized two-year Act I dragon-war campaign at its root**, breaking the war loop, and freeing Celebi.
4. **Conservation Invariant (Player Investment Guarantee)**:
   - Although the polarized war dissolves in white light, **bonds and memories are conserved**: every Pokémon caught, trained, or nicknamed in Act I (Vault #1), Act II (Vault #2), and Act III (Johto live party/PC) plus the unbroken Pokédex survive into the healed Present, and Act III closes with the **Rebuilding Unova** epilogue (`S3-11`) before saving and returning to the **Title Screen** for Postgame (with Celebi Open-Era Travel unlocked).
   - Cross-era unique species deduplication remains enforced by `Vol3SaveState.caught_statics` (64-bit bitmask in `vol3_save_timeskip.h`), preventing legendary cloning across eras.
   - Dragon ownership locked in Act I stays intact postgame, and both dragons remain accessible without forfeiting either for the true ending.

---

### 1.4 2 MiB Flash Save Layout Reconciliation (`vol3_save_timeskip.h`)

The existing 2 MiB `save.sav` (`0x000000..0x1FFFFF`) already provides sufficient flash headroom for dual vaults and isolated Pokédex snapshots with zero sidecar files:

| Flash Range | Size | Current Usage (`vol3_save_timeskip.h`) | Stage 2 Vol. III Architecture Usage |
| --- | --- | --- | --- |
| `0x000000..0x0FB2FF` | ~1,004 KiB | Main/backup BW2 saves + `B2DEXEXT` (`0x2722` packed / `0x5658` max) + `B2DEXNAV` | Unchanged (live era save + live Pokédex block) |
| `0x0FC000..0x0FFFFF` | 16 KiB (2×8 KiB) | `V3BW` Metadata Slot A / Slot B (SHA-256 + commit) | Add `story_phase`, `binary_choice`, `johto_badges`, `vault2_mon_count`, `vault2_unlocked`, `dex_flags` inside reserved/versioned fields |
| `0x100000..0x17FFFF` | 512 KiB (2×256 KiB) | `V3PC` Slot A / Slot B (Vault #1: Hilbert's up to 1,208 `BoxPkm` × 136 B = 164,288 B) | **Vault #1 (Hilbert Act I)** — unchanged dual-bank atomic streaming vault |
| `0x180000..0x1BFFFF` | 256 KiB | First half of `ROSA_BASE` (`vol3_rosa_checkpoint`) | **Vault #2 (Rosa Act II)** — `V3P2` header + up to 1,208 `BoxPkm` (164,288 B) + Act II Bag/Key-Item ledger + SHA-256 digest |
| `0x1C0000..0x1FFFFF` | 256 KiB | Second half of `ROSA_BASE` (digest at `0x1FFFE0`) | **Pokédex Snapshot Bank (`Dex1` + `Dex2`, ~2×24 KiB = 48 KiB)** + **Act I Memory Flashback Checkpoint** (~200 KiB compressed or raw core blocks for Act II-start players replaying Act I) |

*(Stage 2 will bump `VOL3_SAVE_FORMAT_VERSION` cleanly from `3` to `4` and verify via `tools/port/audit_save_abi.py`.)*

---

### 1.5 Mandatory Act I Specification: Starting in Act II (Order 2)

**Act I is never optional.** Players who select **Rosa (Start in Act II)** at New Game begin at `story_phase = ACT2` with `bw1_completed = 0`:

1. **During Act II**: Bianca hands Rosa her close friend's refurbished, factory-wiped, corner-scratched Pokédex (`Dex2` blank) at Aspertia Lookout (`z=427`) — the player does not yet know who the friend is, and Act II clues (`S2-02` Cheren, `S2-03` Colress) read cleanly without requiring Act I foreknowledge.
2. **At `ACT2_FRACTURED` (Giant Chasm Fracture)**: Vault #2 seals Rosa's Act II team + `Dex2`, the save returns to Title Screen, and `sFractureMemories` pulls the player directly into **mandatory Act I (`VOL3_ERA_BW1`)** to live out the original owner's journey as the wiped Pokédex wakes back up.
3. **Upon Clearing Act I (`N's Castle`)**: Vault #1 seals Hilbert's BW1 PC and snapshots his **real player-authored `Dex1`**, then `sAct3Wake` transitions seamlessly back to Rosa waking up in Aspertia Home (`z=428`) holding that exact `Dex1` for **Act III (`ACT3_JOHTO`)**. No synthetic Pokédex is ever generated or needed.

---

## 2. Pre-Postgame Scene & Foreshadowing Ledger

Each foreshadowing beat (`F01..F12`) has a **mundane first reading** on initial play and a **specific mechanical/narrative payoff** after Twist #1 or Twist #2.

### 2.1–2.4 Unified Scene Ledger (`S1-01..S3-10`)

The authoritative scene-by-scene ledger (IDs `S1-01..S1-05`, `S2-01..S2-04`, `S3-01..S3-10`, charters, blocking, and foreshadowing tags) lives in [`data/vol3/story/timeline.json`](../../data/vol3/story/timeline.json) and recorded scenes under [`data/vol3/story/scenes/`](../../data/vol3/story/scenes/). Summary of the locked spine:

- **Act I (`S1-01..S1-05`):** `S1-01` Nuvema opening (`Dex1`) → `S1-02` Accumula Plaza (N notices the **Pokédex corner scratch**; Truth/Ideals choice `0x41F0` assigns **Reshiram vs. Zekrom** dynamically across Act I & II, `F01/F02`) → `S1-03` Nimbasa Ferris Wheel fractured dragon chronicles (`F03`) → `S1-04` Mistralton Pokédex-bond echo (`F02/F08`, voiceless-safe) + unaffiliated young Colress logging the 0.8s resonance spike (*"You hear them. I measure them."*) → `S1-05` N's Castle climax (chosen Reshiram/Zekrom branch; Vault #1 sealed, Hilbert leaves his scratched Pokédex with Prof. Juniper, saves & returns to Title Screen). *(Looker's Sage Hunt — Zinzolin escaping & Looker letting Rood go — stays in BW1 Postgame, not a mandatory Act I extension.)*
- **Act II (`S2-01..S2-04`):** `S2-01` Aspertia Overlook (Bianca hands Rosa her close friend's refurbished, factory-wiped, **corner-scratched** Pokédex — blank `Dex2`) → `S2-01A` Hugh's Family (`F07` *"It was summer."* / *"No, honey. It was snowing."*) → `S2-02` Aspertia Gym (Cheren & Bianca's branch-aware N's Castle dragon disagreement, `F05`) → `S2-03` Route 4 (Colress links Rosa's Pokédex resonance back to Mistralton, `F06`) → `S2-03A` Driftveil (Rood's reformed Old Plasma + Hugh confronts N) → `S2-03B` Opelucid Freeze (Champion Iris steps up) → `S2-03C` Plasma Frigate (N & Colress turning point: *"...They're screaming. Measure that."* / *"...I did. That is what bothers me."*) → `S2-04` Giant Chasm Fracture (branch-aware Black/White Kyurem + Ghetsis's father-son rejection; Kyurem's overloaded fusion snaps Hilbert's Pokédex back to `Dex1`, locking Rosa's team into Vault #2; N's dragon breaks Plasma's weapon so Ghetsis flees; saves & returns to Title Screen → Order 2 enters mandatory Act I before Act III).
- **Act III — Selective Stalled HGSS Johto + Escalating Team Rocket Occupation (`S3-01..S3-10`, Olivine-first `15 → 55`, earnest & never grimdark, zero Kanto Act IV, zero cloned birds):**
  - *Phase 1 (Quiet Unease, Gyms #1–#3):* `S3-01` Aspertia wake-up → `S3-02` Aspertia Overlook (Bianca confirms Juniper factory-wiped that unit; grants Lv. 5 Grookey/Fennekin/Popplio) → `S3-03` Castelia Pier (N recognizes the corner scratch & crosses with Rosa) → `S3-04` Olivine Harbor (**dark lighthouse** — sick Amphy sends Rosa to **Cianwood #1 Chuck** for medicine, then lighting the tower for **Olivine #2 Jasmine**) → `S3-05` Burned Tower (**Ecruteak #3 Morty** & split Kimono Girls; N shares Eusine's radio-static lead toward Goldenrod).
  - *Phase 2 (First Street Patrols & Celebi Leak, Gyms #4–#6):* `S3-05A` **Violet (#4 Falkner + Silver Clash #1 groomed by Giovanni) → Azalea (#5 Bugsy, injured Kurt, patrolling Rocket Grunts mid-town & Slowpoke Well)** → Kurt shares Voice of the Forest lore → **Hilbert's fractured Pokédex hums and startles Celebi out of Ilex Shrine on-screen, witnessed by Silver who reports it to Giovanni!** → `S3-06` **Goldenrod (#6 discouraged Whitney sparked back to life, Rocket street patrols + adapted NPCs) & Radio Tower 6F** (Colress delivers dead-end Giant Chasm diagnosis; **N connects it to Celebi reacting to Hilbert's Pokédex**).
  - *Phase 3 (Full City Occupation & Ilex Shrine Gate, Gyms #7–#8 → Finale):* `S3-07` **Occupied Mahogany (#7 Pryce) & Blackthorn (#8 Clair)** — marching Team Rocket Grunts/Executives challenge Rosa mid-city while adapted town NPCs react to the siege, explaining Clair's 8-Badge demand → **Dragon's Den (`z=1182`)**: warm Hilbert reunion (*"...Two years. ...It says you missed me."* + Hilbert gently pushing his scratched Pokédex back to Rosa) + **Vault #1 restores immediately into the PC!** → **`S3-08A` Ilex Forest Siege Gate**: fight past Rocket sentries up to the mossy shrine where **Giovanni & Groomed Silver** block Celebi (Giovanni wants Celebi to send his own mind back 3 years to undo his Kanto defeat!). N calls out Giovanni's father-son leash; Rosa defeats **Groomed Silver (Clash #2, Cap 55 — breaking Giovanni's hold: *"...Mine obey me. Yours want to."*)** and **Giovanni (Cap 55–56)**, lifting Rocket's occupation across Johto and earning Celebi's willing trust! → `S3-08` Return #1 (mental-only: **only Rosa's mind** → Giant Chasm, **Vault #2 restored**) → `S3-09` Twist #2 (Colress + Present N + Hilbert at Ilex Shrine) → `S3-10` Return #2 (mental-only: **only Hilbert's mind** → Accumula Plaza refusing the split) → `S3-11` Rebuilding Unova epilogue (Iris, Drayden, Rood, Hugh & N) → saves & returns to Title Screen for Postgame.
- **24 Gym Leaders Thematic Arc Ledger:** See [`data/vol3/story/gym_leaders.json`](../../data/vol3/story/gym_leaders.json) for all 8 BW1, 8 BW2, and 8 Johto Leader arcs tying protagonist impact directly into Vol. III's themes.

---

## 3. ROM-Verified Script, Zone & Trainer Audit

All IDs below were read directly from `roms/boundless_black2.nds` (`BB2`) and `roms/Pokémon Black (USA, Europe).nds` (`BW1`).
Vol. III BW1 relocation bases (from `tools/vol3/vol3_layout.py` and `compat/boundless-vol3/src/vol3_bw1_offsets.h`):

- `VOL3_BW1_ZONE_BASE = 1280` | `VOL3_BW1_SCRIPT_FILE_BASE = 1856` | `VOL3_BW1_TEXT_BANK_BASE = 960` | `VOL3_BW1_ENTITY_BASE = 896` | `VOL3_BW1_TRAINER_BASE = 1344` | `VOL3_BW1_WORK_BASE = 0x6000` (relocates BW1 works `0x4000+k` → `0x6000+k`) | `VOL3_BW1_FLAG_BASE = 0x6000`.

---

### 3.1 BW1 (Act I) Key Narrative Beats

*BW1 source NARCs: Zones `a/0/1/2[0]`, Scripts `a/0/5/7`, Text `a/0/0/3`, Entities `a/1/2/5`, Trainers `a/0/9/2` & `a/0/9/3`, Trainer Names `a/0/0/2[190]`.*

| Narrative Beat | Raw Zone (Vol. III) | Raw Script / Init (Vol. III) | Raw Text Bank (Vol. III) | Raw Entity (Vol. III) | Key Trainers (Raw / Vol. III) | Verified Works, Flags & Script Notes |
| --- | --- | --- | --- | --- | --- | --- |
| **Nuvema Bedroom 2F** (Act I Start) | `391` (`1671`) | `782` / `783` (`2638` / `2639`) | `430` (`1390`) | `391` (`1287`) | — | Opening gift box & starter selection. |
| **Nuvema House 1F / Town / Lab** | `390` (`1670`) / `389` (`1669`) / `396` (`1676`) | `780` (`2636`) / `778` (`2634`) / `792` (`2648`) | `429` (`1389`) / `428` (`1388`) / `435` (`1395`) | `390` (`1286`) / `389` (`1285`) / `396` (`1292`) | — | Juniper grants Act I Pokédex (`Dex1`). |
| **Accumula Town — N's First Encounter (D03 & Return #2)** | **`397` (`1677`)** | **`794` / `795` (`2650` / `2651`)** | **`436` (`1396`)** | **`397` (`1293`)** | **N `tr=64` (`1408`)** (`Purrloin@Lv7`, cls `40`) | Triggers `scr=7` (`val=0`), `scr=10` & `scr=14` (`val=2`) on **`work 0x407A`** (`0x607A`). `scr=794` advances `0x407A`: `0→1` (`@0x32A`), `1→2` (`@0x3EB`), `2→3` (`@0xD65`). `CallTrainerBattle` (`0x0085`) for N `tr=64` is at **`scr=794 @0xCE4`**. N NPC is `npc=11` (`obj=103`, hide **`flag 0x020C`**, set `@0xD6B`). Insert D03 binary choice right before `@0xCE4` (or in post-battle dialogue before `0x407A=3`). |
| **Nimbasa Ferris Wheel** | `64` (`1344`) | `128` / `129` (`1984` / `1985`) | `69` (`1029`) | `64` (`960`) | N `tr=89` (`1433`) | N reveals he is Team Plasma's King; mathematical worldview beat. |
| **Relic Castle (Key Stone)** | `160..168` (`1440..1448`) | `320..336` (`2176..2192`) | `168..176` (`1128..1136`) | `160..168` (`1056..1064`) | — | Act I Ancient Key Stone (`bw1_mega_ring_claimed`). |
| **Chargestone Cave** | `195` (`1475`) | `390` / `391` (`2246` / `2247`) | `203` (`1163`) | `195` (`1091`) | N `tr=218` (`1562`) | N critiques Pokédex categorization. |
| **Mistralton City** | `107` (`1387`) | `214` / `215` (`2070` / `2071`) | `112` (`1072`) | `107` (`1003`) | — | N speaks with lead Pokémon (`txt[21]`). |
| **Dragonspiral Tower Summit** | `213` (`1493`) | `426` / `427` (`2282` / `2283`) | `221` (`1181`) | `213` (`1109`) | — | N awakens Reshiram/Zekrom. |
| **N's Castle — Throne Room (Act I Climax)** | `278` (`1558`) | `556` / `557` (`2412` / `2413`) | `301` (`1261`) | `278` (`1174`) | **N `tr=586` (`1930`, Reshiram) / `tr=587` (`1931`, Zekrom)**, **Ghetsis `tr=232` (`1576`)** | Climax (Cap `58`); `vol3_campaign_on_bw1_hof_clear()` seals Vault #1 + snapshots `Dex1`. Entrance hall: `z=277` (`1557`), `scr=554`, `txt=300`, `ent=277`. |

---

### 3.2 BW2 (Act II & Fracture / Ferry) Key Narrative Beats

*BB2 source NARCs: Zones `a/0/1/2[0]`, Scripts `a/0/5/6`, Text `a/0/0/3`, Entities `a/1/2/6`, Trainers `a/0/9/1` & `a/0/9/2`, Trainer Names `a/0/0/2[382]`, Classes `a/0/0/2[383]`.*

| Narrative Beat | Zone ID | Script / Init (`a/0/5/6`) | Text Bank (`a/0/0/3`) | Entity (`a/1/2/6`) | Key Trainers | Verified Works, Flags & Engineering Notes |
| --- | --- | --- | --- | --- | --- | --- |
| **Aspertia Player's House (Mom's House & Bedroom)** | **`428`** | **`856` / `857`** | **`173`** | **`167`** | — | **Single-floor interior** in vanilla BW2 (`warps_to=[427]`; there is no separate 2F bedroom zone). Opening triggers `scr=3` (`val=0`) & `scr=16` (`val=2`) on **`work 0x40A0`**. Contains Mom (`npc=0`, `flag=0x02E4`), Bianca (`npc=1`, `flag=0x02E3`), Cedric Juniper (`txt[27..35]`). Spawn Rosa at bedroom tile inside `z=428` for Act III wake-up (`ACT2_FRACTURED`). |
| **Aspertia City & Lookout (Bianca Pokédex Scene)** | **`427`** | **`854` / `855`** | **`169`** | **`163`** | — | Lookout scene runs via **`work 0x40A1`** triggers (`0..5`). Bianca (`npc=1`, `obj=251`, `flag=0x02E7`, `scr=9`) grants starter (`txt[31..47]`) and Pokédex (**`txt[48..50]`**). `tools/vol3/aspertia.py` overrides `txt[48]` so Bianca warmly hands Rosa **her close friend's refurbished, factory-wiped, corner-scratched Pokédex (`Dex2` blank)**—planting the physical Act III anchor innocently on Day 1 of Act II. |
| **Aspertia Gym (Cheren)** | `436` (School) / `489` (Gym) | `872` / `873` & `978` / `979` | `170` / `171` | `164` / `165` | Cheren | Good anchor for `F05` (Cheren & Bianca Act I memory contradiction). Note `z=436` also hosts Base BB2 Shauna/Tierno/Trevor Kalos cameos (`txt[24, 27, 45]`). |
| **Plasma Frigate — Colress Battle** | `555` | `1110` / `1111` | `356` | `347` | **Colress `tr=344`** (story), `tr=813` (postgame) | Frigate climax room before Giant Chasm; `tr=344` called at `scr=1110 @0x1B0`. Kyurem containment deck: `z=556` (`scr=1112`, `txt=357`), Ghetsis bridge: `z=557` (`scr=1114`, `txt=358`). |
| **Giant Chasm Cave — Kyurem & Ghetsis Climax (D04/D06 & Return #1)** | **`604`** | **`1208` / `1209`** | **`294`** | **`285`** | **Ghetsis `tr=345`** (cls `189`, 6 mons) | Triggers `scr=3` (`val=1`) & `scr=10` (`val=3`) on **`work 0x4072`** (`scr=1208` advances `0x4072`: `→2` `@0x6AD`, `→3` `@0x7AC`, `→4` `@0xC63`). Kyurem (`sp=646`) scripted sequence in `scr=1208` entry 3; **`CallTrainerBattle` (`0x0085`) for Ghetsis `tr=345` is at `scr=1208 @0x8EE`** (entry 10, `0x7B8`). Intercept `tr=345` KO resolution when `story_phase == ACT2` to fire Mid-Battle Fracture; allow clean victory on Return #1 (`story_phase == ACT3_HILBERT_FOUND`). |
| **Castelia Pier → Olivine City Ferry** | **`36`** | **`72` / `73`** | **`43`** | **`37`** | — | **Base BB2 Champion-Gate Chain**: `EVENT_FLAG_GAME_CLEARED` (`0x0960`, set in global HOF `scr=1242`) → beat postgame N at N's Castle (`z=278`, `scr=556` sets **`work 0x4114 = 3`**) → Nuvema House (`z=390`, `scr=780` checks `0x4114 >= 3`, sets **`work 0x5039 = 1`**) → Nuvema (`z=389`, `scr=778` sets `0x5039 = 2`) → Nimbasa (`z=64`, `scr=128`) & global `scr=1286` (`0x5039 = 4`) → global `scr=1272` (`0x5039 = 5`).<br>At Castelia Pier (`z=36`), `init=73` runs `scr=72` entry 5 (`@0x468`): when **`work 0x5039 == 5`**, unhides N (`npc=3`, `obj=103`, **`flag 0x3159`**, `scr=6`) and swaps Sailor (**`flag 0x315A`**); trigger `scr=7` fires on `0x5039 == 5`. Entry 6 (`@0x53E`) sets `0x5039 = 6`, hides N, and warps to **Olivine Harbor (`z=1025`, `0x0401`)** (`@0x5A6`). Entry 3 (Sailor menu) checks `0x5039 >= 6` to offer **"Olivine City"** permanently (`txt[18..19]`).<br>**Stage 2 Action**: Decouple Olivine ferry from `0x0960` / `0x4114` / N-escort; unlock Sailor's Olivine passage directly on `story_phase >= ACT3_JOHTO` (set `0x5039 = 6` or patch `scr=72` entry 3). |

---

### 3.3 Base BB2 Johto Key Zones, Gyms, Shrines & Bosses

*Note: Base `roms/boundless_black2.nds` contains Johto (`z=1024..1267`), Indigo Plateau (`z=1180, 1198..1205`), and Mt. Silver (`z=617..625, 1237`). **Zero Kanto town/route maps** exist in Base BB2.*

| Region Hub / Landmark | Zone ID(s) | Script / Init (`a/0/5/6`) | Text Bank (`a/0/0/3`) | Entity (`a/1/2/6`) | Key Trainers & Notes |
| --- | --- | --- | --- | --- | --- |
| **Olivine City** (Exterior / Harbor / Pier / Gym) | `1024` / `1025` / `1026` / `1076` | `1331`/`1332`, `1333`/`1334`, `1335`/`1336`, `1435`/`1436` | `697`, `698`, `699`, `749` | `637`, `638`, `639`, `689` | Castelia ferry lands at **`z=1025`** (`scr=1333` advances `0x5039` `6→7`). Gym `z=1076`: **Jasmine `tr=1061`**. Lighthouse: `z=1062..1068` (`scr=1407..1419`, `txt=735..741`, `ent=675..681`, Amphy/Jasmine top `z=1067`). |
| **Cianwood City** (Exterior / Pharmacy / Gym) | `1079` / `1083` / `1087` | `1441`/`1442`, `1449`/`1450`, `1457`/`1458` | `752`, `756`, `760` | `692`, `696`, `700` | Exterior `z=1079`: **Eusine `tr=1060`**. Gym `z=1087`: **Chuck `tr=1059`**. |
| **Violet City & Sprout Tower** | `1034` (Ext), `1111` (Gym), `1107..1109` (Tower) | `1351`, `1505`, `1497..1501` | `707`, `784`, `780..782` | `647`, `724`, `720..722` | Gym `z=1111`: **Falkner `tr=1086`**. Sprout Tower 3F `z=1109`: **Elder Li `tr=1081`**, **Silver `tr=1083`** (Stage 1 Hilbert witness hook). |
| **Azalea Town & Slowpoke Well** | `1038` (Ext), `1118` (Kurt), `1126` (Gym), `1122..1124` (Well) | `1359`, `1519`, `1535`, `1527..1531` | `711`, `791`, `799`, `795..797` | `651`, `731`, `739`, `735..737` | Gym `z=1126`: **Bugsy `tr=1108`**. Slowpoke Well `z=1122..1123` currently hosts Team Flare Mable (`tr=1112`) + Serena (purge in Stage 2). |
| **Ilex Forest (Celebi Shrine)** | **`1120`** (Gates: `1121`, `1127`) | **`1523` / `1524`** | **`793`** | **`733`** | **Four stacked Base BB2 events in `z=1120`**:<br>1. Farfetch'd charcoal puzzle (`txt[0..13]`, keep).<br>2. Team Rocket Grunts (`tr=1114..1117`) + Lyra tag battle (`txt[14..27]`, `flag 0x3F7D`, triggers `0x5153..0x5160`).<br>3. **Celebi Shrine + Professor Sada Paradox Rift** (`txt[28..35, 46..51]`, BG events `scr=5`/`32`, Sada `npc=17 obj=8409 flag=0x318D`, Paradox beasts `npc=22..24 flags 0x3190/0x3193/0x318F`). **Stage 2 Action**: Strip Sada/Paradox rift; repurpose Ilex Shrine (`scr=5`/`32`) as the **Act III Celebi Time-Travel Ritual** (Return #1 & Return #2). *(Note: Base BB2's wild Celebi currently spawns in Unova Rumination Field `z=156`, `scr=312`, `txt=214`.)*<br>4. **Calem/Serena + Xerneas** (`txt[36..43]`, `flags 0x3FC8..0x3FCA`, trigger `scr=36` on `work 0x5178 == 9`) — purge with Team Flare cleanup. |
| **Goldenrod City** (Exterior / Gym / Underground / Radio Tower) | `1040` (Ext), `1146` (Gym), `1145`/`1148` (Underground), `1190..1196` (Radio Tower + Warehouse) | `1363`, `1575`, `1573`/`1579`, `1663..1675` | `713`, `819`, `818`/`821`, `863..869` | `653`, `759`, `758`/`761`, `803..809` | Gym `z=1146`: **Whitney `tr=1141`**. Underground `z=1145`/`1148` & Radio Tower `z=1190..1196` currently hold Bryony (`1147`, `1225`) & **Lysandre (`1235`, `1236`)** — purge & repurpose for Stage 2 signal-anomaly investigation. |
| **Ecruteak City, Burned Tower & Bell Tower** | `1044` (Ext), `1098` (Gym), `1100` (Dance Theater), `1092`/`1093` (Burned Tower), `1099` & `1207..1216` (Bell Tower) | `1371`, `1479`, `1483`, `1467`/`1469`, `1481` & `1697..1715` | `717`, `771`, `773`, `765`/`766`, `772` & `880..889` | `657`, `711`, `713`, `705`/`706`, `712` & `820..829` | Gym `z=1098`: **Morty `tr=1070`**. Exterior `z=1044` has **AZ `tr=1262`** (Kalos plot, purge). Burned Tower `z=1092`/`1093`: Eusine & N Rendezvous #1 (`S3-05`). *(Note: Base BB2 staged Hilbert/N/Ho-Oh at Bell Tower Summit `z=1216`; Vol. III relocates Stage 4 Hilbert Reunion + Vault #1 unlock to **Dragon's Den `z=1182`** after Gym #8 Clair.)* |
| **Mahogany Town & Lake of Rage** | `1051` (Ext), `1164` (Gym), `1053` (Lake), `1159..1161` (Underground HQ) | `1385`, `1611`, `1389`, `1601..1605` | `724`, `837`, `726`, `832..834` | `664`, `777`, `666`, `772..774` | Gym `z=1164`: **Pryce `tr=1153`**. Lake of Rage `z=1053` (Calem + Yveltal) & HQ `z=1159..1161` (Aliana `1181`, Xerosic `1179`, Grunts) — purge & repurpose for Stage 3 Colress resonance relay. |
| **Blackthorn City & Dragon's Den** | `1055` (Ext), `1172` (Gym), `1181..1183` (Dragon's Den) | `1393`, `1627`, `1645..1649` | `728`, `845`, `854..856` | `668`, `785`, `794..796` | Gym `z=1172`: **Clair `tr=1213`**. Base BB2's Team Rocket Grunts (`1205`, `1206`) & Executive **Proton (`tr=1207`)** in `z=1055`/`1182`/`1183` are repurposed for Phase 3 Blackthorn occupation and Hilbert's iconic Dragon's Den entrance (retreating Grunts whispering that Hilbert just wiped out Proton's squad). |
| **Indigo Plateau (Postgame Cap `82/86`)** | `1180` (Ext), `1199..1203` (E4 + Champ), `1205` (HOF) | `1643`, `1681..1689`, `1693` | `853`, `872..876`, `878` | `793`, `812..816`, `818` | **Will `1237`** (`1199`), **Koga `1238`** (`1200`), **Bruno `1239`** (`1201`), **Karen `1242`** (`1202`), **Champion Lance `1243`** (`1203`). |
| **Mt. Silver (Postgame Cap `95`)** | `617..625`, `1237` — **Summit `618`** | **`1293` / `1294`** (`z=618`) | **`678`** (`z=618`) | **`618`** (`z=618`) | **Red `tr=834`** (`scr=1293`, defeat flag `VOL3_RED_DEFEATED = 0x3211`). *(Hilbert/Hilda are NOT at Mt. Silver in Base BB2; they are at Bell Tower Summit `z=1216`.)* |
| **Other Key Johto Hubs** | New Bark `1028` (Elm Lab `1185`), Ruins of Alph `1049`/`1254..1267`, Sinjoh Ruins `1243`, Whirl Islands `1249..1253` | `1339`/`1653`, `1381`, `1769`, `1781..1789` | `701`/`858`, `722`, `916`, `922..926` | `641`/`798`, `662`, `856`, `862..866` | Elm (`z=1185`), Cynthia (`tr=1261` at Sinjoh Ruins `z=1243`). |

---

### 3.4 Exhaustive Team Flare / Lysandre & Kalos-Plot Cleanup Audit

In `roms/boundless_black2.nds`, extended Trainer Classes (`>= 256`) are encoded in `a/0/9/1` as `cls_ext = byte[1] + (256 if (byte[16] & 2) else 0)`.
Team Flare occupies **7 extended classes** (`278` Team Flare Boss, `425`/`426`/`432` Team Flare, `427`/`429`/`433` Team Flare Admin) across **39 Trainer IDs**, **12 battle zones**, **8 non-battle cutscene/dialogue zones**, and **7 system text banks**.

#### A. Zones with Team Flare Trainer Battles (Must Strip/Repurpose Entities, Scripts & Text)

| Zone ID | Location | Script / Init (`a/0/5/6`) | Text (`a/0/0/3`) | Entity (`a/1/2/6`) | Team Flare Trainer IDs (Exact Ownership) | Hide Flag(s) / Notes |
| --- | --- | --- | --- | --- | --- | --- |
| **`1123`** | Slowpoke Well B1F | `1529` / `1530` | `796` | `736` | Grunts `1109` (`npc=2`), `1110` (`npc=3`), `1111` (`npc=4`); **Mable `1112`** (`scr=1529 @0x12B`) | `flag 0x3F7A`; Serena post-battle cutscene (`txt[4]`). |
| **`1145`** | Goldenrod Underground Entry | `1573` / `1574` | `818` | `758` | Grunt `1214` (`scr=1573 @0x135`) | Flare checkpoint blocking Underground (`txt[6, 8]`). |
| **`1148`** | Goldenrod Underground Path | `1579` / `1580` | `821` | `761` | Grunt `1146` (`scr=1579 @0x84D`); **Bryony `1147`** (`scr=1579 @0x8A6`) | Whitney Miltank + Bryony signal-test cutscene (`txt[40..42]`). |
| **`1159`** | Mahogany HQ B1F | `1601` / `1602` | `832` | `772` | Grunts `1168` (`npc=7`), `1169` (`npc=8`); Trap Grunts `1170`, `1171` (10× `0x0085` refs each in `scr=1601`) | `flag 0x3FB2`. |
| **`1160`** | Mahogany HQ B2F | `1603` / `1604` | `833` | `773` | Grunts `1172` (`npc=0`), `1173` (`npc=1`), `1174` (`npc=2`); **Aliana `1181` + Grunt `1182`** (Tag Battle `0x0086` with Calem `1180` at `scr=1603 @0x6D2`) | `flag 0x3FB2`; Chatot Xerosic-password event (`txt[3, 9..10]`). |
| **`1161`** | Mahogany HQ B3F | `1605` / `1606` | `834` | `774` | Grunts `1175` (`@0x199`), `1176` (`@0x1FB`), `1177` (`npc=5`), `1178` (`npc=6`); **Xerosic `1179`** (`scr=1605 @0x356`) | `flag 0x3FB2`; Calem transmitter-room cutscene (`txt[0, 7..8]`). |
| **`1190`** | Goldenrod Radio Tower 1F | `1663` / `1664` | `863` | `803` | Grunts `1215` (`npc=6`), `1216` (`npc=7`), `1217` (`npc=8`), `1218` (`npc=9`) | `flag 0x35B7`; Xerneas/Flare chatter (`txt[9, 11, 13]`). |
| **`1191`** | Goldenrod Radio Tower 2F | `1665` / `1666` | `864` | `804` | Grunts `1219` (`npc=2`), `1220` (`npc=3`), `1222` (`npc=5`) | `flag 0x35B7`. |
| **`1192`** | Goldenrod Radio Tower 3F | `1667` / `1668` | `865` | `805` | Grunt `1224` (`npc=6`) | `flag 0x35B7`; Ben Flare/Xerneas dialogue (`txt[7, 10]`). |
| **`1193`** | Goldenrod Radio Tower 4F | `1669` / `1670` | `866` | `806` | **Bryony `1225`** (`scr=1669 @0x2BF`) | Calem pre-climax speech (`txt[7..9]`). |
| **`1194`** | **Goldenrod Radio Tower 5F (Lysandre Climax)** | **`1671` / `1672`** | **`867`** | **`807`** | **Lysandre `1235`** (`scr=1671 @0x2EE`, 6 mons) & **Lysandre `1236`** (`scr=1671 @0x931`, 1 mon / Yveltal phase) | Serena arrival + 26 Flare/Lysandre text entries (`txt[4..29]`). |
| **`1195`** | Goldenrod Underground Warehouse | `1673` / `1674` | `868` | `808` | Grunts `1226..1229` (`npc=24..27`) | `flag 0x35B7`. |
| **`1196`** | Goldenrod Radio Tower Basement / Director Room | `1675` / `1676` | `869` | `809` | Grunts `1232..1234` (`npc=3..5`) | `flag 0x35B7`; Director rescue (`txt[0]`). |

#### B. Non-Battle Flare / Kalos-Plot Zones (Scripts, Entities & Text to Clean)

| Zone ID | Location | Script / Init | Text Bank | Entity | Kalos / Flare Content Present in Base BB2 |
| --- | --- | --- | --- | --- | --- |
| `1038` | Azalea Town | `1359` / `1360` | `711` | `651` | Flare Grunt blocking Slowpoke Well + Serena intro (`txt[11, 16, 17]`). |
| `1122` | Slowpoke Well Entrance | `1527` / `1528` | `795` | `735` | Serena entrance cutscene (`txt[0]`). |
| `1040` | Goldenrod City Exterior | `1363` / `1364` | `713` | `653` | 8 Team Flare Grunt takeover dialogue lines (`txt[20, 21, 25, ...]`). |
| `1044` | Ecruteak City Exterior | `1371` / `1372` | `717` | `657` | AZ (`tr=1262`) Kalos Ultimate Weapon / Xerneas lore beat. |
| `1053` | Lake of Rage | `1389` / `1390` | `726` | `666` | Calem + Yveltal rage-signal cutscene (`txt[4, 5, 10]`). |
| `1054` | Route 44 | `1391` / `1392` | `727` | `667` | AZ / "The weapon is gone" / Xerneas lore (`txt[4..6]`). |
| `1120` | Ilex Forest | `1523` / `1524` | `793` | `733` | Calem/Serena + Xerneas capture (`txt[36..43]`, `flags 0x3FC8..0x3FCA`, `work 0x5178`) + Sada Paradox rift (`txt[30..35, 46..51]`, `flag 0x318D`). |
| `1154` | Route 43 Gate | `1591` / `1592` | `827` | `767` | Team Flare tollgate guard text (`txt[0]`). |

#### C. System Text Banks (`a/0/0/2`) with Team Flare / Lysandre Strings

- `a/0/0/2[381]`: Trainer battle dialogue for Slowpoke Well, Mahogany HQ, and Goldenrod Radio Tower Flare Grunts (entries `2784, 2787, 2950, 2952, 2965, 3066, 3075, 3078, 3092, 3105, 3117, 3123`).
- `a/0/0/2[382]`: Trainer names (`1235 = Lysandre`, `1236 = Lysandre`, `1112 = Mable`, `1147/1225 = Bryony`, `1179 = Xerosic`, `1181 = Aliana`).
- `a/0/0/2[383]` & `a/0/0/2[485]`: Trainer class names (`278`, `425`, `426`, `427`, `429`, `432`, `433`).
- `a/0/0/2[393]`: Entry `24` (`"It's terrible! Team Flare has taken over the Radio Tower in Goldenrod!"`).
- `a/0/0/2[407]` & `a/0/0/2[409]`: PWT Lysandre battle intro/outro & entry `208` (`Lysandre`) — optional PWT cameo; keep or replace cleanly per Stage 2 scope.

#### D. Team Rocket Remnant Inventory (For Stage 2 Decision Consistency)

Base BB2 also retains **16 Team Rocket remnant trainers** (`cls=419` Team Rocket, `cls=437` Executive) across Johto:
- Ecruteak Dance Theater (`z=1100`, `scr=1483`, `txt=773`, `ent=713`): Grunt `1073`.
- Ilex Forest (`z=1120`, `scr=1523`, `txt=793`, `ent=733`): Grunts `1114..1117` (Lyra tag battle).
- Blackthorn City (`z=1055`, `scr=1393`) & Dragon's Den (`z=1182`/`1183`, `scr=1647`/`1649`): Grunts `1205`, `1206`; **Executive Proton `1207`**.
- Bell Tower (`z=1208`, `scr=1699`; `z=1212`, `scr=1707`): Grunts `1252`, `1253`.
- Whirl Islands / Johto remnants: Grunts `1245..1250`.

Stage 2 should strip or re-skin these alongside Team Flare so Johto reads as one cohesive Act III investigation rather than overlapping villain-team fragments.
