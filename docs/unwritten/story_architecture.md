# Pokémon Unwritten: Story Architecture & ROM Audit

Authoritative engineering and narrative specification for the Unwritten trilogy campaign (**Act I: BW1 Hilbert** -> **Act II: BW2 Rosa** -> **Act III: Eastern Unova Prologue & Johto** -> **Return #1: Giant Chasm** -> **Return #2: Accumula Town** -> **True Ending & Postgame**).

All story scenes, dialogue strings, gym leader patches, ambient world-building copy, and cameo trainers live as a single source of truth under [`data/unwritten/story/`](../../data/unwritten/story/):
- [`data/unwritten/story/scenes/`](../../data/unwritten/story/scenes/) (every scene, `S1-01.json` through `S3-12.json`)
- [`data/unwritten/story/timeline.json`](../../data/unwritten/story/timeline.json), [`characters.json`](../../data/unwritten/story/characters.json), [`gym_leaders.json`](../../data/unwritten/story/gym_leaders.json), [`world_building.json`](../../data/unwritten/story/world_building.json), and [`cameos.json`](../../data/unwritten/story/cameos.json)

Every Zone ID, Script File ID (`a/0/5/6`, BW1 `a/0/5/7`), Text Bank ID (`a/0/0/3`), Entity File ID (`a/1/2/6`, BW1 `a/1/2/5`), Trainer ID (`a/0/9/1`, BW1 `a/0/9/2`), EventWork, and EventFlag in Section 3 was audited directly against `roms/boundless_black2.nds` (1,268 zones) and `roms/Pokémon Black (USA, Europe).nds` (427 zones).

---

## 0. Locked Design Decisions

| Parameter | Locked Specification |
| --- | --- |
| **Campaign Scope** | `ACT1` (BW1 Hilbert) -> `ACT2` (BW2 Rosa) -> `ACT2_FRACTURED` -> `ACT3_JOHTO` (Eastern Unova Prologue & Johto) -> `ACT3_HILBERT_FOUND` -> `ACT3_RETURN1_CLEARED` -> `TRUE_ENDING` (Postgame). |
| **Level Curve (Option A)** | **Act I (BW1)**: `[15, 21, 25, 30, 35, 40, 44, 48, 55]`, N/Ghetsis climax `58`, BW1 postgame `75`.<br>**Act II (BW2)**: `[13, 18, 24, 30, 35, 41, 47, 52]`, Giant Chasm Ghetsis `57`.<br>**Act III Eastern Unova Prologue**: Start Lv. 5 (Grookey/Fennekin/Popplio), Cap `18` (Pinwheel Outer Neo Plasma, Nuvema Town Hilbert's Mom -> Castelia Pier).<br>**Act III Johto (Mainland-first)**: `[24, 29, 34, 39, 44, 49, 54, 59, 62]` (`Morty (24, Surf) -> Chuck (29, Fly) -> Jasmine (34) -> Falkner (39, Strength) -> Bugsy (44, Cut) -> Whitney (49) -> Pryce (54) -> Clair (59, Waterfall/Dive)`), Return #1 Giant Chasm `62/67`.<br>**Postgame**: BW2 League / Iris `67`, BW1 Postgame `75`, Johto Victory Road `82`, Indigo Plateau `86`, Mt. Silver Red `95`. |
| **Unwiped Cumulative Pokédex** | **The Pokédex NEVER resets** across Act I, Act II, or Act III in either play order (`PokemonDexSave` + `B2DEXEXT` carry straight through). At Act II's start (`S2-01`), Bianca hands Rosa Hilbert's tuned-up, corner-scratched Pokédex (`tools/unwritten/aspertia.py`) with Act I entries intact. In Order 2 (`Act II -> Mandatory Act I`), the Pokédex also carries untouched into Act I, intentionally left unexplained in dialogue. Its cover keeps the damage: the scratch from Act I's Chargestone Cave scene on (always, in Acts II and III), and the fracture's cracks for as long as Vault #2 is sealed. |
| **Mandatory Act I (Both Play Orders)** | Act I is never optional. Order 1: `Act I -> Act II -> Fracture -> Act III -> True Ending -> Postgame`. Order 2: `Act II -> Fracture -> Mandatory Act I -> Act III -> True Ending -> Postgame`. Every arrow is an act ending: the credits, THE END, the title screen, then Continue. |
| **Act Endings** | Every act saves on black, then plays the credits (START skips them) and the THE END card (`unwritten_campaign_create_credits_event`) before the title. The return is in-process (`GameBootProc_ResetFullBoot`), through the boot logos and the intro. All 4 title screens and intros (Black, White, Black 2, White 2) follow the era and dragon branch. The credits show Black 2's pictures only in the BW2 era. |
| **Act II Mid-Battle Lockout & Fracture** | In Giant Chasm Cave (`z=604`), Rosa defeats Kyurem to defuse it and battles Ghetsis (`tr=345`). Mid-battle, before Ghetsis's last Pokémon faints, Ghetsis activates his Poké Ball jammer (`unwritten_fracture_run_lockout_client`: animation, taunts, and forced recall of Rosa's active Pokémon), sealing Rosa's Act II party and PC into Vault #2. A post-battle defeat cutscene plays on the cavern floor with Ghetsis, N, and the Shadow Triad (`S2-04`) before the act ending. |
| **Protagonist Switching** | Hilbert joins only after he breaks out of the Kanto Power Plant and meets Rosa (`S3-08J`). That unlocks `SELECT` and joins the two collections. Dragon's Den (`S3-07`) only sends him and N ahead to Ilex Forest. |
| **Johto Map Pipeline** | Johto map layouts pull retiled data from `Trinsic64/Heartfelt-Gold` through a clean-room HGSS-to-BW2 converter at build time. Zero third-party binaries are committed to git. Conversion preserves Base BB2 Johto Zone IDs (`1024..1267`). |
| **Hard Exclusions** | Zero dimensional expeditions, zero portal menus, zero Team Flare / Kalos carryovers in Johto, zero protagonist speech or puppeted cutscene gestures, and zero out-of-universe dialogue terms. |

---

## 1. Causal-Loop & State-Machine Specification

### 1.1 Key Design Rules

| ID | Topic | Resolution |
| --- | --- | --- |
| **D03** | Truth / Ideals choice & Order 2 Coin Flip | In BW1 Accumula Plaza (`z=1677`, `scr=794`), N asks whether Hilbert puts faith in Truth or Ideals (`UNWRITTEN_BW1_WORK_IDEOLOGY 0x41F0`: `1=TRUTH`, `2=IDEALS`), dynamically assigning Reshiram vs. Zekrom in Act I and (in Order 1) Black vs. White Kyurem in Act II. In Order 2, Act II rolls a 50/50 Black 2 vs. White 2 coin flip at game creation; if Act I later contradicts it, that contradiction becomes part of the fractured-timeline plot (`unwritten_save_has_dragon_paradox`). |
| **D04** | Mid-battle lockout & Vault #2 | Inside Giant Chasm (`z=604`), after defeating Kyurem to defuse it, Ghetsis (`tr=345`) jams Rosa's Poké Balls mid-battle before his final Pokémon can faint, forcing her active Pokémon back into their balls and taunting her. Vault #2 archives Rosa's Act II roster safely (zero Nuzlocke death marks; Pokédex stays unwiped), the post-battle defeat cutscene (`S2-04`) plays, and the act ends. |
| **D05** | Act III Opening & Eastern Unova Prologue | Rosa wakes in Aspertia House (`z=428`) with an empty party and the scratched Pokédex intact. On Aspertia Overlook (`S3-02`), Bianca offers a fresh Lv. 5 starter (Grookey, Fennekin, or Popplio via the Act II Poké Ball selection) and sends Rosa east across Skyarrow Bridge (through Pinwheel Forest Outer's Neo Plasma stragglers `S3-02A`) to ask Hilbert's Mom in Nuvema Town (`S3-02B`) where Hilbert went. Learning he sailed for Olivine a week ago leads Rosa to Castelia Pier (`S3-03`), where N joins her to cross to Johto. |
| **D06** | Johto Search & Progression Gates | N and Rosa split up at Olivine Harbor (`S3-04`) to search Johto in parallel. Progression gates and Act III HM locks (`0022-unwritten-act3-hm-gates.patch`) keep the Mainland-first route sequence-break-free from Olivine Harbor north up Route 39 and Route 38 (open immediately with 0 HMs) through Ecruteak (`#1 Morty 24`, restores `HM03 Surf`), Cianwood (`#2 Chuck 29`, restores `HM02 Fly`), Olivine (`#3 Jasmine 34`), Violet (`#4 Falkner 39`, restores `HM04 Strength` + Silver Clash #1), Azalea (`#5 Bugsy 44`, restores `HM01 Cut` + Kurt + Celebi startle + Silver), Goldenrod (`#6 Whitney 49` + Radio Tower 6F), Mahogany (`#7 Pryce 54` + Lake of Rage), Ice Path, and Blackthorn (`#8 Clair 59`, restores `HM05 Waterfall`/`HM06 Dive` + Proton + Dragon's Den). |
| **D07** | Kidnapping, Kanto and the Ilex Climax | Tracked by `act3_chapter` (`UNWRITTEN_WORK_ACT3_CHAPTER 0x51F6`), section 1.4. Rosa keeps her team throughout. Rocket takes N and Hilbert at Ilex and the shrine goes dark. Rosa catches Ho-Oh, crosses to Kanto and cuts the Power Plant's supply; Hilbert breaks out and joins her. They stop Giovanni at Silph Co. today and three years ago, then Ho-Oh relights the shrine. Return #1 (`S3-09`) refights Ghetsis with no lockout and brings Rosa's Act II team back. Return #2 (`S3-10`, `S3-11`) lands in Accumula Plaza with Cheren present and only Truth and Ideals on the menu. B makes N ask again twice. A third B refuses the split. The original answer stays in `0x41F0`. From Return #2, `0x51F1` records the final answer independently. Matching saves Hilbert’s journey, reversing saves Rosa’s, and refusing three times clears both collections. In that case Continue must spawn upstairs in Nuvema with an empty party. The bedroom script adds Celebi before returning control. See [the outcome table](README.md#the-last-answer-in-accumula). |
| **D07a** | Catching Ho-Oh | The story waits for the catch (`S3-08C`). Running or losing leaves Ho-Oh there. Knocking it out is a gag ending (D07b). A full party and full boxes are refused before the battle. Nuzlocke does not count it as the area's encounter. No later scene assumes Ho-Oh is in the party. |
| **D07b** | Gag endings | A joke outcome rolls the credits at 48 times the speed, with the fast-forward tape effect, the music sped up and none of the photos, then shows THE END and resets **without** saving. The endings of the three acts run at normal speed. Each one uses a question or battle the game already had, never an added prompt. Refusals (`tools/unwritten/gag_endings.py`): telling Professor Juniper, Rosa's Mom or Bianca No twice, and answering Alder No and then Yes over the dragon stone. Losses (`unwritten_campaign_boss_loss_message`), shown on the blackout screen: N and Ghetsis at N's Castle, Ghetsis at Giant Chasm in Act II and in Return #1, and the two Giovannis (`S3-08L`). Knocking out Ho-Oh is the last (`S3-08C`). The text is in `world_building.json` under `GAG_`. A Nuzlocke loss keeps its own game over screen. |
| **D07c** | Music | Each song belongs to one character or one thread of the plot (the `BGM_` motifs in `cinematic_director.py`), and a quiet meeting keeps the zone's own song. A scene plays its song with `bgm()` and ends it with `bgm_end()`; the song then survives a battle, as in BW2. Never use `BGMPlayPush` in a scene: the field remembers one song, the battle needs that slot, and the route music would come back in the middle of the dialogue. A battle in a reused trainer slot needs a row in `UNWRITTEN_ACT3_BATTLE_BGM` (`unwritten_campaign.c`), or it plays Team Flare's song. |
| **D08** | Postgame & Conservation Invariant | All Pokémon across Act I (Vault #1), Act II (Vault #2), and Act III (live party/PC) plus the unwiped Pokédex and all cleared flags survive into postgame. Cross-era static deduplication is enforced by `UnwrittenSaveState.caught_statics`. |

---

### 1.2 Story Phase State Machine

```mermaid
stateDiagram-v2
    [*] --> ACT1 : New Game (Order 1, Hilbert)
    [*] --> ACT2 : New Game (Order 2, Rosa)
    ACT1 --> ACT2 : BW1 N & Ghetsis cleared (Vault #1 sealed)
    ACT2 --> ACT2_FRACTURED : Giant Chasm Ghetsis tr=345 mid-battle lockout & S2-04 defeat cutscene (Vault #2 sealed)
    ACT2_FRACTURED --> ACT1 : Order 2 (bw1_completed == 0) act ending, then mandatory Act I
    ACT2_FRACTURED --> ACT3_JOHTO : Order 1 (or after Order 2 Act I) Aspertia wake-up -> Bianca -> Nuvema Mom -> Castelia Pier N ferry
    ACT3_JOHTO --> ACT3_HILBERT_FOUND : Chapters 0-5, then the Power Plant join (Hilbert's boxes, Bag and money)
    ACT3_HILBERT_FOUND --> ACT3_RETURN1_CLEARED : Chapters 6-9 -> Return #1 Giant Chasm z=604 clear (Vault #2 unlocked)
    ACT3_RETURN1_CLEARED --> TRUE_ENDING : Ilex Shrine S3-10 -> Return #2 Accumula z=1677 S3-11 answer -> credits -> Continue
```

#### Exact State Transition Matrix

Persistent enum in `UnwrittenSaveState` (`UNWR` metadata, `compat/unwritten/src/unwritten_save_timeskip.h`): `campaign_stage` (`0..6`) + `binary_choice` (`0=UNSET, 1=TRUTH, 2=IDEALS, 3=NEGATED`).

| Stage | Active Era & Protagonist | Level Cap Curve | Active Party & Live PC | Vault #1 (Hilbert BW1) | Vault #2 (Rosa BW2) | Pokédex | Partner Switch | Exit Trigger |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `0: ACT1` | `UNWRITTEN_ERA_BW1`, Hilbert | `[15,21,25,30,35,40,44,48,55]`, climax `58` | Hilbert's BW1 Party + PC | Live | Empty | Cumulative (never resets) | Locked | Clear BW1 N's Castle (`z=1558`) |
| `1: ACT2` | `UNWRITTEN_ERA_BW2`, Rosa | `[13,18,24,30,35,41,47,52]`, Ghetsis `57` | Rosa's BW2 Party + PC | Sealed (`UWPC`) | Live | Cumulative (never resets) | Locked | Giant Chasm Ghetsis (`tr=345`) lockout + `S2-04` |
| `2: ACT2_FRACTURED` | `UNWRITTEN_ERA_BW2`, Rosa | Prologue Cap `18` | Empty -> Lv. 5 Act III starter | Sealed | Sealed (`V3P2`) | Cumulative (never resets) | Locked | Bianca (`S3-02`) -> Hilbert's Mom (`S3-02B`) -> Castelia Pier (`S3-03`) |
| `3: ACT3_JOHTO` | `UNWRITTEN_ERA_BW2` (Johto), Rosa | `[24,29,34,39,44,49,54,59]` | Act III Party + PC | Sealed | Sealed | Cumulative (never resets) | Locked | Hilbert and Rosa meet in the Kanto Power Plant (`S3-08J`, chapter 6) |
| `4: ACT3_HILBERT_FOUND` | `UNWRITTEN_ERA_BW2`, Rosa or Hilbert | Cap `59` -> Return #1 `62/67` | Live Party + PC, Hilbert's joined in | Joined | Sealed | Cumulative (never resets) | **Unlocked (`SELECT`)** | Relight the shrine (chapter 9), then clear Return #1 (`S3-09`) |
| `5: ACT3_RETURN1_CLEARED` | `UNWRITTEN_ERA_BW2`, Rosa or Hilbert | Cap `62/67` | Live Party + PC + Vault #1 + Vault #2 | Unlocked | Unlocked | Cumulative (never resets) | **Unlocked (`SELECT`)** | Return #2 at Ilex Shrine (`S3-10`) -> Accumula Plaza (`S3-11`) |
| `6: TRUE_ENDING` | Nuvema or Aspertia | Postgame by era | One collection or Celebi alone | By answer | By answer | Cumulative | Only after three refusals | Continue at home |

---

### 1.3 2 MiB Flash Save Layout (`unwritten_save_timeskip.h`)

The 2 MiB `save.sav` (`0x000000..0x1FFFFF`) holds dual vaults and live/parked era state with zero sidecar files:

| Flash Range | Size | Usage |
| --- | --- | --- |
| `0x000000..0x0FB2FF` | ~1,004 KiB | Main/backup BW2 saves + `B2DEXEXT` + `B2DEXNAV` (live era save + unwiped Pokédex) |
| `0x0FC000..0x0FFFFF` | 16 KiB (2x8 KiB) | `UNWR` Metadata Slot A / Slot B (SHA-256 + commit, `campaign_stage`, `binary_choice`, `johto_badges`, dragon coin flip, vault counters) |
| `0x100000..0x17FFFF` | 512 KiB (2x256 KiB) | `UWPC` Slot A / Slot B (**Vault #1**: Hilbert's Act I party + PC; Slot A headroom stores `UWDX` Pokédex snapshots at `0x130000..0x130FFF` for Act I and `0x131000..0x131FFF` for Act II, plus `UWBG` Act I Bag snapshot at `0x132000..0x132FFF` and Rosa's parked set, below) |
| `0x180000..0x1FFFFF` | 512 KiB | `ROSA_BASE` parked save bank (holds Rosa's Act II save + Vault #2 Pokémon; Act II Bag items stay live into Act III while HM field access resets for Johto badge unlocks, with SHA-256 digest at `0x1FFFE0`) |

### 1.4 Act III Chapters

`act3_chapter` advances only inside stages 3 and 4. A save from before chapters existed, already at stage 4, loads as chapter 9 with Hilbert joined.

| Chapter | Set by | What is open |
| --- | --- | --- |
| `0 START` | Reaching Johto | The eight Johto Gyms |
| `1 SIEGE` | Dragon's Den (`S3-07`): N and Hilbert run ahead | Ilex siege (`S3-08A`) |
| `2 KIDNAPPED` | The end of the siege | Dance Theater (`S3-08B`), Bell Tower roof (`S3-08C`) |
| `3 HO_OH` | Catching Ho-Oh | New Bark Town (`S3-08D`), Tohjo Falls, the Reception Gate |
| `4 KANTO` | Clearing the Reception Gate | Route 22, the Viridian Gym shelter and the Power Plant blackout |
| `5 ESCAPE` | The blackout | Hilbert alone in the cells |
| `6 JOINED` | The two Trainers meeting | Proton, `SELECT` |
| `7 SAFFRON` | Beating Proton | Silph Co. today |
| `8 SILPH_DONE` | The two Giovannis, three years ago | The Magnet Train |
| `9 SHRINE_LIT` | Ho-Oh relighting the shrine | Return #1 |

### 1.5 Hilbert's Escape and the Join (`unwritten_reunion.c`)

- **Escape:** Rosa's party, boxes, Bag and money are written to the UWPC slot that does not hold Hilbert's vault (`UWPK`, digest, header committed last). Hilbert plays with his own Johto six, his Act I boxes, Bag and money. `SELECT` and the shared vault stay closed.
- **Boxes:** Both teams are healed and Rosa's six stay active. Hilbert's six, then his boxes, go into new boxes under his name after Rosa's. If separate boxes do not fit, his are packed, then both. If more than 1,200 Pokémon would be left, nothing moves and the player is asked to make room.
- **Bag:** Stacks add up to 999. What does not fit waits and is claimed at a PC. TMs, Key Items and Mega Stones are kept once. Act I story items are dropped. HM use still follows Johto Badges.
- **Money:** Added together, up to 9,999,999.
- **Rosa's Act II team:** Returns after Giant Chasm into boxes under her name, in batches if there is not enough room.

SELECT swaps the full PlayerInfo in both GameData and the trainer save block. New catches use the active Trainer. The reunion moves Pokémon without changing their original Trainer records. At a single-Trainer ending, the native OT check identifies the departing Trainer’s Pokémon by full ID, name and gender. Trades and gifts from other Trainers stay with either survivor. Apply the same check when claiming either vault after the ending, since a full PC can delay those claims. The Celebi ending closes both vaults.

### 1.6 Kanto's Leaders After the True Ending (`S3-12`)

Route 22 opens during chapter 4. At stage 6 the Leaders return to their Gyms, including Blaine in the Seafoam Islands. Only Blue battles in Viridian. The first seven go in any order (cap 67) and Blue goes last (cap 75). Flags `0x3E77..0x3E7E` record each first win, in `KANTO_GYMS` order (`tools/unwritten/kanto.py`), and rematches stay open. There are no Kanto Badges, and nothing later depends on these wins.

---

## 2. Scene Ledger (`S1-01..S3-12`)

Scene numbers follow play order. A new scene takes the next letter after the one it follows, and later letters move along (`tests/port/test_story_harness.py` checks this).

The authoritative single source of truth for every scene lives in [`data/unwritten/story/scenes/`](../../data/unwritten/story/scenes/) and [`data/unwritten/story/timeline.json`](../../data/unwritten/story/timeline.json):

- **Act I (`S1-01..S1-05`):** `S1-01` Nuvema Opening -> `S1-02` Accumula Plaza Truth or Ideals (`0x41F0`, dynamic Reshiram/Zekrom) -> `S1-03` Nimbasa Ferris Wheel fractured dragon chronicles -> `S1-04` Chargestone Cave Pokédex scratch and Mistralton City familiar bond -> `S1-05` N's Castle climax (Vault #1 sealed, credits, then BW2).
- **Act II (`S2-01..S2-04`):** `S2-01` Aspertia Overlook (Hilbert's unwiped scratched Pokédex) -> `S2-01A` Hugh's Family (grounded grief over stolen Purrloin) -> `S2-02` Aspertia Gym (branch-aware Cheren dragon memory) -> `S2-03` Route 4 (Colress Pokédex resonance readout) -> `S2-03A` Driftveil Rood's House -> `S2-03B` Opelucid Freeze (Champion Iris) -> `S2-03C` Plasma Frigate (Colress's lab & N) -> `S2-04` Giant Chasm (defuse Kyurem, Ghetsis mid-battle Poké Ball lockout, post-battle defeat cutscene, Vault #2 sealed, credits).
- **Act III (`S3-01..S3-12`):**
  - *Eastern Unova Prologue (Lv. 5 -> Cap 18):* `S3-01` Aspertia wake-up -> `S3-02` Aspertia Overlook (Bianca starter & Nuvema lead) -> `S3-02A` Pinwheel Forest Outer (Neo Plasma stragglers ambush) -> `S3-02B` Nuvema Town (Hilbert's Mom reveals Olivine ferry lead + Accumula callback) -> `S3-03` Castelia Pier (N joins to search for Hilbert).
  - *Johto Search & Rocket Escalation (Mainland-first, Caps `24 -> 59`):* `S3-04` Olivine Harbor (dark lighthouse, road north up Route 39 to Ecruteak) -> `S3-05` Ecruteak & Burned Tower (`#1 Morty 24`, restores Surf) -> `S3-05A` Cianwood Beach (Colress scan, `#2 Chuck 29`, restores Fly) -> `S3-05B` Olivine Plaza (N check-in after `#3 Jasmine 34`) -> `S3-05C` Violet City (N outside Sprout Tower) -> `S3-05D` Sprout Tower (Silver Clash #1, `#4 Falkner 39`, restores Strength) -> `S3-05E` Azalea Town (Neo Plasma x Rocket handoff) -> `S3-05F` Kurt's House (`#5 Bugsy 44`, restores Cut) & Ilex Forest (Celebi startles; Silver battles for the Pokédex) -> `S3-06` Goldenrod patrols (`#6 Whitney 49`) & Radio Tower 6F (Colress & N) -> `S3-06A` Occupied Mahogany (`#7 Pryce 54`) -> `S3-06B` Lake of Rage (N & Silver clash) -> `S3-06C` Ice Path 1F (Colress & Neo Plasma Veteran ambush) -> `S3-06D` Occupied Blackthorn (`#8 Clair 59`, restores Waterfall/Dive, Executive Proton, Dragon's Den Elder).
  - *Kidnapping and Ho-Oh:* `S3-07` Dragon's Den (N and Hilbert run ahead to Ilex) -> `S3-08A` Ilex siege (both taken, shrine dark) -> `S3-08B` Dance Theater (five Kimono Girls) -> `S3-08C` Bell Tower roof (catch Ho-Oh).
  - *Kanto:* `S3-08D` New Bark Town through `S3-08M` the Magnet Train: Tohjo Falls, the Reception Gate, the Viridian Gym shelter, the Power Plant blackout, Hilbert's escape, the join, Proton, and Silph Co. today and three years ago. See `timeline.json` for the order.
  - *Returns:* `S3-09` Return #1 -> Giant Chasm rematch (the victory restores the Act II collection and returns Rosa to the shrine) -> `S3-10` aftermath and the farewell -> `S3-11` Accumula Plaza Return #2 (identical `S1-02` framing with Cheren; either answer or a third refusal cuts directly to the credits) -> homecoming after the credits -> `S3-12` the Kanto Leaders in their own Gyms (section 1.6).
- **24 Gym Leaders Thematic Arc Ledger & Patches:** [`data/unwritten/story/gym_leaders.json`](../../data/unwritten/story/gym_leaders.json).

---

## 3. ROM-Verified Script, Zone & Trainer Audit

All IDs below were read directly from `roms/boundless_black2.nds` (`BB2`) and `roms/Pokémon Black (USA, Europe).nds` (`BW1`).
Unwritten BW1 relocation bases (from `tools/unwritten/unwritten_layout.py` and `compat/unwritten/src/unwritten_bw1_offsets.h`):

- `UNWRITTEN_BW1_ZONE_BASE = 1280` | `UNWRITTEN_BW1_SCRIPT_FILE_BASE = 1856` | `UNWRITTEN_BW1_TEXT_BANK_BASE = 960` | `UNWRITTEN_BW1_ENTITY_BASE = 896` | `UNWRITTEN_BW1_TRAINER_BASE = 1344` | `UNWRITTEN_BW1_WORK_BASE = 0x6000` (relocates BW1 works `0x4000+k` → `0x6000+k`) | `UNWRITTEN_BW1_FLAG_BASE = 0x6000`.

---

### 3.1 BW1 (Act I) Key Narrative Beats

*BW1 source NARCs: Zones `a/0/1/2[0]`, Scripts `a/0/5/7`, Text `a/0/0/3`, Entities `a/1/2/5`, Trainers `a/0/9/2` & `a/0/9/3`, Trainer Names `a/0/0/2[190]`.*

| Narrative Beat | Raw Zone (Unwritten) | Raw Script / Init (Unwritten) | Raw Text Bank (Unwritten) | Raw Entity (Unwritten) | Key Trainers (Raw / Unwritten) | Verified Works, Flags & Script Notes |
| --- | --- | --- | --- | --- | --- | --- |
| **Nuvema Bedroom 2F** (Act I Start) | `391` (`1671`) | `782` / `783` (`2638` / `2639`) | `430` (`1390`) | `391` (`1287`) | None | Opening gift box & starter selection. |
| **Nuvema House 1F / Town / Lab** | `390` (`1670`) / `389` (`1669`) / `396` (`1676`) | `780` (`2636`) / `778` (`2634`) / `792` (`2648`) | `429` (`1389`) / `428` (`1388`) / `435` (`1395`) | `390` (`1286`) / `389` (`1285`) / `396` (`1292`) | None | Juniper grants Act I Pokédex (`Dex1`). |
| **Accumula Town: N's First Encounter (D03 & Return #2)** | **`397` (`1677`)** | **`794` / `795` (`2650` / `2651`)** | **`436` (`1396`)** | **`397` (`1293`)** | **N `tr=64` (`1408`)** (`Purrloin@Lv7`, cls `40`) | Triggers `scr=7` (`val=0`), `scr=10` & `scr=14` (`val=2`) on **`work 0x407A`** (`0x607A`). `scr=794` advances `0x407A`: `0->1` (`@0x32A`), `1->2` (`@0x3EB`), `2->3` (`@0xD65`). `CallTrainerBattle` (`0x0085`) for N `tr=64` is at **`scr=794 @0xCE4`**. N NPC is `npc=11` (`obj=103`, hide **`flag 0x020C`**, set `@0xD6B`). D03 binary choice is hooked after `txt[29]` (`@0x0D0F`). |
| **Nimbasa Ferris Wheel** | `64` (`1344`) | `128` / `129` (`1984` / `1985`) | `69` (`1029`) | `64` (`960`) | N `tr=89` (`1433`) | N reveals he is Team Plasma's King; mathematical worldview beat. |
| **Relic Castle (Key Stone)** | `160..168` (`1440..1448`) | `320..336` (`2176..2192`) | `168..176` (`1128..1136`) | `160..168` (`1056..1064`) | None | Act I Ancient Key Stone (`bw1_mega_ring_claimed`). |
| **Chargestone Cave** | `195` (`1475`) | `390` / `391` (`2246` / `2247`) | `203` (`1163`) | `195` (`1091`) | N `tr=218` (`1562`) | N critiques Pokédex categorization. |
| **Mistralton City** | `107` (`1387`) | `214` / `215` (`2070` / `2071`) | `112` (`1072`) | `107` (`1003`) | None | N speaks with lead Pokémon (`txt[21]`). |
| **Dragonspiral Tower Summit** | `213` (`1493`) | `426` / `427` (`2282` / `2283`) | `221` (`1181`) | `213` (`1109`) | None | N awakens Reshiram/Zekrom. |
| **N's Castle: Throne Room (Act I Climax)** | `278` (`1558`) | `556` / `557` (`2412` / `2413`) | `301` (`1261`) | `278` (`1174`) | **N `tr=586` (`1930`, Reshiram) / `tr=587` (`1931`, Zekrom)**, **Ghetsis `tr=232` (`1576`)** | Climax (Cap `58`); `unwritten_campaign_on_bw1_hof_clear()` seals Vault #1 + snapshots `Dex1`. Entrance hall: `z=277` (`1557`), `scr=554`, `txt=300`, `ent=277`. |

---

### 3.2 BW2 (Act II & Fracture / Ferry) Key Narrative Beats

*BB2 source NARCs: Zones `a/0/1/2[0]`, Scripts `a/0/5/6`, Text `a/0/0/3`, Entities `a/1/2/6`, Trainers `a/0/9/1` & `a/0/9/2`, Trainer Names `a/0/0/2[382]`, Classes `a/0/0/2[383]`.*

| Narrative Beat | Zone ID | Script / Init (`a/0/5/6`) | Text Bank (`a/0/0/3`) | Entity (`a/1/2/6`) | Key Trainers | Verified Works, Flags & Engineering Notes |
| --- | --- | --- | --- | --- | --- | --- |
| **Aspertia Player's House (Mom's House & Bedroom)** | **`428`** | **`856` / `857`** | **`173`** | **`167`** | None | **Single-floor interior** in vanilla BW2 (`warps_to=[427]`; there is no separate 2F bedroom zone). Opening triggers `scr=3` (`val=0`) & `scr=16` (`val=2`) on **`work 0x40A0`**. Contains Mom (`npc=0`, `flag=0x02E4`), Bianca (`npc=1`, `flag=0x02E3`), Cedric Juniper (`txt[27..35]`). Spawn Rosa at bedroom tile inside `z=428` for Act III wake-up (`ACT2_FRACTURED`). |
| **Aspertia City & Lookout (Bianca Pokédex Scene)** | **`427`** | **`854` / `855`** | **`169`** | **`163`** | None | Lookout scene runs via **`work 0x40A1`** triggers (`0..5`). Bianca (`npc=1`, `obj=251`, `flag=0x02E7`, `scr=9`) grants starter (`txt[31..47]`) and Pokédex (**`txt[48..50]`**). `tools/unwritten/aspertia.py` reads `ASPERTIA_BIANCA_POKEDEX_HANDOFF` from `data/unwritten/story/scenes/S2-01.json` so Bianca hands Rosa her close friend's tuned-up, corner-scratched Pokédex with Act I entries intact. |
| **Aspertia Gym (Cheren)** | `436` (School) / `489` (Gym) | `872` / `873` & `978` / `979` | `170` / `171` | `164` / `165` | Cheren | Hosts `F05` (Cheren & Bianca Act I memory beat at `txt[11]`, branching on `UNWRITTEN_WORK_DRAGON_PARADOX` at `scr=978 @0x02F7` for Order 2 dragon paradox). |
| **Plasma Frigate: Colress Battle** | `555` | `1110` / `1111` | `356` | `347` | **Colress `tr=344`** (story), `tr=813` (postgame) | Frigate climax room before Giant Chasm; `tr=344` called at `scr=1110 @0x1B0`. Kyurem containment deck: `z=556` (`scr=1112`, `txt=357`), Ghetsis bridge: `z=557` (`scr=1114`, `txt=358`). |
| **Giant Chasm Cave: Kyurem & Ghetsis Climax (D04/D06 & Return #1)** | **`604`** | **`1208` / `1209`** | **`294`** | **`285`** | **Ghetsis `tr=345`** (cls `189`, 6 mons) | Triggers `scr=3` (`val=1`) & `scr=10` (`val=3`) on **`work 0x4072`** (`scr=1208` advances `0x4072`: `->2` `@0x6AD`, `->3` `@0x7AC`, `->4` `@0xC63`). Kyurem (`sp=646`) scripted sequence in `scr=1208` entry 3; **`CallTrainerBattle` (`0x0085`) for Ghetsis `tr=345` is at `scr=1208 @0x8EE`** (entry 10, `0x7B8`). Intercepts `tr=345` KO resolution when `story_phase == ACT2` to fire Mid-Battle Fracture; allows clean victory on Return #1 (`story_phase == ACT3_HILBERT_FOUND`). |
| **Castelia Pier -> Olivine City Ferry** | **`36`** | **`72` / `73`** | **`43`** | **`37`** | None | Decoupled from Base BB2's Champion-Gate chain (`0x0960` / `0x4114` / `0x5039`) by `patch_castelia_ferry_gate` in `tools/unwritten/story_scripts.py`: unlocks Olivine passage directly during Act III after Hilbert's Mom (`UNWRITTEN_FLAG_HILBERT_MOM_SEEN`), shows N (`uid=3`, `flag 0x3159`) + escort attendant (`uid=4`) prior to Olivine arrival (`UNWRITTEN_FLAG_N_SEEN_OLIVINE == 0`), and unconditionally restores the default ferry attendant (`uid=1`, `flag 0x315A = 0`) afterward and in all other stages. |

---

### 3.3 Base BB2 Johto Key Zones, Gyms, Shrines & Bosses

*Note: Base `roms/boundless_black2.nds` contains Johto (`z=1024..1267`), Indigo Plateau (`z=1180, 1198..1205`), and Mt. Silver (`z=617..625, 1237`). The packer appends Kanto after the Act I maps to preserve existing zone IDs. It reads the expanded header table and matrices in the verified Heartfelt Gold v1.0.15 ROM (see [source discovery](../../tools/unwritten/kanto_region.py)). Without that ROM, the gate guide offers direct travel to standalone Gyms. The shelter, blackout and Silph scenes keep their staged interiors.*

| Region Hub / Landmark | Zone ID(s) | Script / Init (`a/0/5/6`) | Text Bank (`a/0/0/3`) | Entity (`a/1/2/6`) | Key Trainers & Notes |
| --- | --- | --- | --- | --- | --- |
| **Olivine City** (Exterior / Harbor / Pier / Gym) | `1024` / `1025` / `1026` / `1076` | `1331`/`1332`, `1333`/`1334`, `1335`/`1336`, `1435`/`1436` | `697`, `698`, `699`, `749` | `637`, `638`, `639`, `689` | Castelia ferry lands at **`z=1025`** (`scr=1333` advances `0x5039` `6→7`). Gym `z=1076`: **Jasmine `tr=1061`**. Lighthouse: `z=1062..1068` (`scr=1407..1419`, `txt=735..741`, `ent=675..681`, Amphy/Jasmine top `z=1067`). |
| **Cianwood City** (Exterior / Pharmacy / Gym) | `1079` / `1083` / `1087` | `1441`/`1442`, `1449`/`1450`, `1457`/`1458` | `752`, `756`, `760` | `692`, `696`, `700` | Exterior `z=1079`: **Eusine `tr=1060`**. Gym `z=1087`: **Chuck `tr=1059`**. |
| **Violet City & Sprout Tower** | `1034` (Ext), `1111` (Gym), `1107..1109` (Tower) | `1351`, `1505`, `1497..1501` | `707`, `784`, `780..782` | `647`, `724`, `720..722` | Gym `z=1111`: **Falkner `tr=1086`**. Sprout Tower 3F `z=1109`: **Elder Li `tr=1081`**, **Silver `tr=1083`** (Stage 1 Hilbert witness hook). |
| **Azalea Town & Slowpoke Well** | `1038` (Ext), `1118` (Kurt), `1126` (Gym), `1122..1124` (Well) | `1359`, `1519`, `1535`, `1527..1531` | `711`, `791`, `799`, `795..797` | `651`, `731`, `739`, `735..737` | Gym `z=1126`: **Bugsy `tr=1108`**. Slowpoke Well `z=1122..1123` currently hosts Team Flare Mable (`tr=1112`) + Serena (purge in Stage 2). |
| **Ilex Forest (Celebi Shrine)** | **`1120`** (Gates: `1121`, `1127`) | **`1523` / `1524`** | **`793`** | **`733`** | **Implemented Unwritten state in `z=1120`**:<br>1. Farfetch'd charcoal puzzle (`txt[0..13]`, preserved).<br>2. Lyra tag battle (`scr=1523:31`, gated to Postgame `stage >= 6`).<br>3. **Ilex Shrine (`scr=32`)**: Prof. Sada / Paradox rift (`npc=17, 22..24`) and Calem/Serena + Xerneas (`flags 0x3FC8..0x3FCA`) are stripped by `patch_ilex_forest_shrine`; `scr=32` runs the stage-aware **Act III Celebi Time-Travel Ritual** (Return #1 & Return #2), gated until chapter 9 by the `S3-08A` siege and the dark shrine (`story_johto_siege.py`), with companion talk scripts on N, Colress, and Hilbert/Rosa, plus an automatic scene trigger for Return #2 at stage 5. |
| **Goldenrod City** (Exterior / Gym / Underground / Radio Tower) | `1040` (Ext), `1146` (Gym), `1145`/`1148` (Underground), `1190..1196` (Radio Tower + Warehouse) | `1363`, `1575`, `1573`/`1579`, `1663..1675` | `713`, `819`, `818`/`821`, `863..869` | `653`, `759`, `758`/`761`, `803..809` | Gym `z=1146`: **Whitney `tr=1141`**. Underground & Radio Tower Team Flare / Lysandre actors are purged by `patch_johto_cleanup` and repurposed for Goldenrod Rocket patrols (`story_johto_siege.py`) and Radio Tower 6F Colress + N signal investigation (`S3-06`). |
| **Ecruteak City, Burned Tower & Bell Tower** | `1044` (Ext), `1098` (Gym), `1100` (Dance Theater), `1092`/`1093` (Burned Tower), `1099` & `1207..1216` (Bell Tower) | `1371`, `1479`, `1483`, `1467`/`1469`, `1481` & `1697..1715` | `717`, `771`, `773`, `765`/`766`, `772` & `880..889` | `657`, `711`, `713`, `705`/`706`, `712` & `820..829` | Gym `z=1098`: **Morty `tr=1070`**. Exterior `z=1044` AZ (`tr=1262`) Kalos plot is purged. The south road opens with Morty's Badge. Burned Tower `z=1092`/`1093`: Eusine & N Rendezvous #1 (`S3-05`). *(Base BB2 staged Hilbert/N/Ho-Oh at Bell Tower Summit `z=1216`; Unwritten uses the roof for the Ho-Oh catch, `S3-08C`.)* |
| **Mahogany Town & Lake of Rage** | `1051` (Ext), `1164` (Gym), `1053` (Lake), `1159..1161` (Underground HQ) | `1385`, `1611`, `1389`, `1601..1605` | `724`, `837`, `726`, `832..834` | `664`, `777`, `666`, `772..774` | Gym `z=1164`: **Pryce `tr=1153`**. Lake of Rage `z=1053` (Calem + Yveltal) & HQ `z=1159..1161` (Team Flare) are purged and replaced by Occupied Mahogany Rocket patrols (`S3-06A`) and Lake of Rage N & Silver clash (`S3-06B`). |
| **Blackthorn City & Dragon's Den** | `1055` (Ext), `1172` (Gym), `1181..1183` (Dragon's Den) | `1393`, `1627`, `1645..1649` | `728`, `845`, `854..856` | `668`, `785`, `794..796` | Gym `z=1172`: **Clair `tr=1213`**. Base BB2's Team Rocket Grunts (`1205`, `1206`) & Executive **Proton (`tr=1207`)** in `z=1055`/`1182`/`1183` are repurposed for Phase 3 Blackthorn occupation and Hilbert's Dragon's Den entrance (one Grunt blocks the cave until Proton loses, then steps aside for the Dragon Clan's elder). |
| **Indigo Plateau (Postgame Cap `82/86`)** | `1180` (Ext), `1199..1203` (E4 + Champ), `1205` (HOF) | `1643`, `1681..1689`, `1693` | `853`, `872..876`, `878` | `793`, `812..816`, `818` | **Will `1237`** (`1199`), **Koga `1238`** (`1200`), **Bruno `1239`** (`1201`), **Karen `1242`** (`1202`), **Champion Lance `1243`** (`1203`). |
| **Mt. Silver (Postgame Cap `95`)** | `617..625`, `1237` (Summit `618`) | **`1293` / `1294`** (`z=618`) | **`678`** (`z=618`) | **`618`** (`z=618`) | **Red `tr=834`** (`scr=1293`, defeat flag `UNWRITTEN_RED_DEFEATED = 0x3211`). *(Hilbert/Hilda are NOT at Mt. Silver in Base BB2; they are at Bell Tower Summit `z=1216`.)* |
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
- `a/0/0/2[407]` & `a/0/0/2[409]`: PWT Lysandre battle intro/outro & entry `208` (`Lysandre`), kept isolated to optional PWT tournaments.

#### D. Team Rocket Remnant Inventory (Act III Rocket Occupation Ownership)

Base BB2 also retains **16 Team Rocket remnant trainers** (`cls=419` Team Rocket, `cls=437` Executive) across Johto:
- Ecruteak Dance Theater (`z=1100`, `scr=1483`, `txt=773`, `ent=713`): Grunt `1073`.
- Ilex Forest (`z=1120`, `scr=1523`, `txt=793`, `ent=733`): Grunts `1114..1117` (Lyra tag battle, gated to postgame `stage >= 6`).
- Blackthorn City (`z=1055`, `scr=1393`) & Dragon's Den (`z=1182`/`1183`, `scr=1647`/`1649`): Grunts `1205`, `1206`; **Executive Proton `1207`**.
- Bell Tower (`z=1208`, `scr=1699`; `z=1212`, `scr=1707`): Grunts `1252`, `1253`.
- Whirl Islands / Johto remnants: Grunts `1245..1250` (repurposed by `story_johto_siege.py` for Occupied Mahogany patrols, Ilex Siege sentries, and Boss Giovanni `tr=1249`).

All Team Flare / Lysandre actors are stripped by `patch_johto_cleanup` while these Team Rocket slots power the cohesive Act III Rocket occupation and Ilex Siege arc (`story_johto_siege.py`).
