---
name: bgm-scoring
description: Direction, track selection, anti-overuse budgeting, and Gen 5 VM rules for background music (BGM) across Pokémon Unwritten cutscenes, story zones, and battles. ALWAYS consult this skill before adding, changing, or auditing BGM calls (`sb.bgm`, `sb.bgm_silence`, `sb.bgm_end`), zone BGM headers, or battle music overrides (`UNWRITTEN_ACT3_BATTLE_BGM`, `unwritten_campaign.c`) in Unova, Johto, Kanto, or Sinnoh.
---

# BGM Scoring & Music Direction

Use this skill whenever scoring a cutscene, setting a zone's default BGM, adding a boss battle track, or auditing soundtrack variety across Pokémon Unwritten.

Curated, SDAT-verified track IDs grouped by mood, faction, and build tier live in `references/track-catalog.md`. Open that file when picking specific sequence IDs.

## Core Scoring Rules (Anti-Overuse & Craft)

1. **Default to the zone's own song.**
   Quiet meetings, short check-ins, and routine patrol/grunt encounters should keep the map's BGM, the way retail BW2 does. Only override the map song when a scene introduces a major character, a sharp tonal shift, or a sustained set-piece.

2. **Match the track's *role* to the scene's *role*.**
   - **Never stretch short eye-contact jingles across full cutscenes.** Tracks like `SEQ_MUSIC_ROCKET_EYE` (`2460`) or `SEQ_BGM_EYE_*` are 10-second trainer-spotted loops—not scene themes. Never let them loop across multi-line dialogue or post-battle monologues.
   - **Never use high-tempo boss battle themes for dialogue.** Tracks like `SEQ_MUSIC_HO_OH` (`2435`), `SEQ_BGM_VS_*`, or `SEQ_MUSIC_ROCKET_BATTLE` (`2459`) are battle songs; use event/summon/location tracks (`2419` Bell Tower, `3191` Ho-Oh Appears, `2478` Sinjoh Ruins, `1094` Ancient Theme) for the cutscene itself.

3. **Budget motifs across the whole act, never one scene in isolation.**
   - **No back-to-back repeats** of the same event track across consecutive scenes or adjacent zones.
   - **Protect scarce high-impact cues:**
     - `BGM_EMOTION` (`1095`): **strictly at most once per act** (matching retail BW1 and BW2, which each use it once in the entire main story). Never leave it on a zone header, never let it bleed past the heartbreak/goodbye beat into follow-up exposition, and never use it on warm relief or travel scenes—use `1242` (`SEQ_BGM_E_EPILOGUE`) or `3016` (`SEQ_BGM_E_LAST`, BW1 Farewell) instead.
     - `BGM_SILENCE` (`1001`): reserve for genuine shock, power-downs, or a held breath before a reveal—at most **1 silence beat per scene** (2 only in an act-ending ritual).
   - **Evolve character motifs with their arc:** Do not play an antagonistic entrance theme after a character turns ally (e.g., hostile Silver uses `2477` `SEQ_MUSIC_SILVER_MEETS`, whereas post-turn Silver should use `3115` `SEQ_GS_E_RIVAL2` when Heartfelt Gold is present or stay on the room's song).
   - **Differentiate consecutive dungeon/story zones:** Never assign the same tense track (such as `2461` `SEQ_MUSIC_ROCKET_HIDEOUT`) to 3–4 consecutive story zones in a row, and never assign an overworld route song (`2462` Route 27) to Gyms (`2438` Johto Gym / `3091` HG Gym).

4. **Check the underlying zone's BGM before writing a cutscene.**
   `sb.bgm_end()` restores the zone's header BGM from `a/0/1/2`. Always inspect what the zone actually plays in the ROM first—base `boundless_black2.nds` has inherited mismatches (for example, Bell Tower Roof `z=1216` ships with `1095` `SEQ_BGM_E_EMOTION`, and Ilex Forest `z=1120` plays `SEQ_MUSIC_RUINS_OF_ALPH`). If a zone's default song clashes with your scene or leaks a rare cutscene cue, fix the zone header rather than fighting it in script.

5. **Prevent BGM whiplash inside a single scene.**
   Target **1–2 intentional music shifts** per cutscene (hard cap of **3** even in a multi-phase act climax). Do not bounce `Track A -> Track B -> Silence -> Track A -> Silence -> Track C -> Silence -> Track D` inside one trigger.

## Gen 5 VM & Engine Rules

### Field script playback (`CinematicScriptBuilder` in `tools/story/cinematic_director.py`)
- **`sb.bgm(bgm_id, fade_out=0)`** — emits `OP_BGM_PLAY` (`0x0098`) or `OP_BGM_PLAY_EX` (`0x0235`). Use `fade_out` (`16`–`40` frames) for smooth dramatic transitions; `0` for sudden interruptions (ambush, Shadow Triad flash).
- **`sb.bgm_silence(fade_out=0)`** — plays `BGM_SILENCE` (`1001`, `SEQ_BGM_SILENCE_FIELD`).
- **`sb.bgm_end(fade_out=40)`** — emits `OP_BGM_CHANGE_MAP_EX` (`0x0238`) to return smoothly to the zone's own song.
- **NEVER use `OP_BGM_PLAY_PUSH` (`0x009F`) or `OP_BGM_POP` (`0x00A2`) in cutscenes.** The field engine has only one remembered-song slot, and trainer battles use that slot to restore the cutscene's song when the battle ends. Filling it with `BGMPlayPush` causes the route/town music to snap back mid-dialogue after a battle.
- **Exit hygiene:** Every in-zone return path (including early-exit `"No"` / `"Wait"` / `"Refused"` branches) must call `sb.bgm_end()` if it changed the BGM. Paths ending in a warp or trainer blackout (`call_trainer_lose`) do not need `sb.bgm_end()` because zone transitions reset BGM automatically.

### Battle & regional BGM overrides (`compat/unwritten/src/unwritten_campaign.c`)
- **Act III reused trainer slots:** Reused trainer IDs inherit Team Flare's battle music unless explicitly mapped in `UNWRITTEN_ACT3_BATTLE_BGM[]`. Always check that every cutscene trainer ID has the right battle song (e.g., Rocket, Silver, Neo Plasma, Kimono Girls `1288`, Kanto Leader/Champion) and victory song.
- **BW1 Era (`unwritten_is_bw1_era()`):** `unwritten_remap_bw1_bgm_if_needed()` automatically remaps BW1 script sequence IDs to the 27 BW1-only tracks imported at `3020..3046`.
- **GB Sounds & Jukebox:** Postgame GB Sounds (`unwritten_music()`) maps Johto/HG tracks automatically when active; the in-game Jukebox (`compat/boundless-b2/src/bb2_jukebox.c`) respects player overrides on overridable tracks. Do not bypass `GFL_SoundBGMPlay` or hardcode raw hardware audio calls in story scripts.

## SDAT Availability Tiers (Fail-Closed Track Selection)

Unwritten merges multiple NDS sound archives into `swan_sound_data.sdat` (`tools/unwritten/build_unwritten_pak.py:merge_bgm_into_sdat`):

| Tier | Sequence IDs | Source | When Present | Safe to Use In |
| --- | --- | --- | --- | --- |
| **Tier 1 (Always safe)** | `1000..1296`, `2417..2489`, `2964..3019`, `3020..3046` | Base BB2/BW2 + OST + 27 merged BW1-only tracks | **Every** Unwritten build | Any Act I/II/III cutscene, zone, or battle |
| **Tier 2 (Optional HG)** | `3047..3367` | Heartfelt Gold (`gs_sound_data.sdat`, incl. GB Sounds) | Only when Heartfelt Gold ROM is supplied (zero-volume sentinels otherwise) | Only `connected=True` / HG-only paths, OR pick a Tier 1 fallback when HG is absent |
| **Tier 3 (Sinnoh / Pt)** | `3368..3586` | Pokémon Platinum (`pl_sound_data.sdat`) | Whenever Platinum ROM is merged (`sinnoh_audio_ready()`) | `tools/unwritten/sinnoh*.py` zones, cutscenes, and `unwritten_campaign.c` Sinnoh hooks |

Never hardcode a Tier 2 (`3047..3367`) track unconditionally in a shared Johto/Kanto script that also builds without Heartfelt Gold—unless you pass a flag/fallback to a Tier 1 track.

## Audit & Verification Workflow

Before shipping any cutscene or zone music edit:

1. **Inspect the target zone's real ROM BGM** (never guess from memory):
   ```bash
   .venv/bin/python3 -c '
   import ndspy.rom, ndspy.narc
   from tools import workspace
   from tools.unwritten import build_unwritten_pak as pak
   rom = ndspy.rom.NintendoDSRom.fromFile(str(workspace.find_boundless_black2()))
   seqs = pak._read_sdat_symb_list(rom.files[rom.filenames.idOf("swan_sound_data.sdat")], 0)
   zdata = ndspy.narc.NARC(rom.files[rom.filenames.idOf("a/0/1/2")]).files[0]
   for zid in [1216, 1222]:
       b = pak.ZONE_STRUCT.unpack_from(zdata, zid * pak.ZONE_STRUCT.size)[7]
       print(zid, b, seqs.get(b, "?"))
   '
   ```
2. **Count track frequency across all story scripts** to verify no track is piling up:
   ```bash
   rg -n "sb\w*\.bgm(_silence)?\(" tools/unwritten/story_*.py tools/unwritten/kanto.py tools/unwritten/sinnoh*.py
   ```
3. **Run the cutscene & BGM budget auditors** to verify zero `OP_BGM_PLAY_PUSH` defects, zero `BGM_EMOTION` overuse or zone-header leaks, and clean staging:
   ```bash
   .venv/bin/python3 tools/story/cinematic_director.py bgm-audit
   .venv/bin/python3 tools/story/cinematic_director.py audit
   ```
4. **Verify trainer battle overrides** in `compat/unwritten/src/unwritten_campaign.c` (`UNWRITTEN_ACT3_BATTLE_BGM`, `unwritten_campaign_override_trainer_bgm`) for every `run_trainer_battle` / `trainer_battle` inside the edited scene.
