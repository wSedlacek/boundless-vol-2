# Main-Thread Relay Protocol & Scene Ledger Schema

The **Main Thread** is the **Stage Manager / Relay**. Subagents never lose continuity because every beat flows through the main thread, gets logged in exact order, and gets persisted to `data/vol3/story/scenes/<scene_id>.json`.

---

## Step-by-Step Relay Loop (Per Scene)

### Phase 1 — Stage, Charter & Dossier Prep (Main Thread)
1. Run `story_bible.py scene-brief <scene_id>` to get the scene's `scene_mode` (`baseline` | `modify` | `new`), cast, zone, off-screen lead-in, and required mechanical outcomes.
   - If `scene_mode == "baseline"`: **STOP — do not alter the script.** Record only a no-change ledger marker (`{"scene_id": ..., "no_changes": true}`) if needed, or advance directly to the next scene.
   - If `scene_mode == "modify"`:
     1. Read the `modification_charter` (`narrative_purpose`, `change_budget`, `max_new_dialogue_beats`, `anchor`, `must_preserve`) and confirm with the user / charter up front **how much** will change and **why**.
     2. Run `stage_inspect.py existing-script <vol3_zone_id> --start A --end B` to pull the **exact verbatim canonical lines and battle/message offsets** from the ROM!
2. Run `stage_inspect.py map <vol3_zone_id> [--cx X --cz Z --radius R]` to get the exact ASCII collision grid, heights, NPCs, warps, triggers, and BG landmarks.
3. For key set-piece scenes (or any map not yet visually inspected), run `stage_inspect.py snapshot <vol3_zone_id> --x X --z Z ...` to capture a real hidden-Azahar 3DS widescreen `backdrop.png`, and inspect it with `read_file`.
4. For each character `c` in `cast`, run `story_bible.py dossier <c> --as-of <scene_id> --samples 10`.
   - For `modify` scenes, attach the verbatim surrounding canonical lines (`msg[k-2..k+2]`) to the Director's and Character Actors' prompts so the surgical addition fits seamlessly into the existing scene without repeating what was already said.

### Phase 2 — Spin Up / Resume `N + 2` Subagents
1. **Director** (`story-director`): send the scene brief, ASCII stage map, entity table, and `backdrop.png` path. Ask the Director for the **Stage Plan**:
   - Backdrop & landmark framing summary
   - Starting `(x, z, y_fx, dir)` for every actor on stage (and off-stage spawn coord if entering mid-scene)
   - Per-beat gaze map (`who/what each actor is looking at` and orthogonal speaker-to-addressee alignment check)
   - Touch-vs-space rationale for each beat
   - Planned entrance/exit paths
   - Opening cue (`CUE NARRATOR`, `CUE <char>`, or `MOVE ...`)
2. **Validate the Director's Stage Plan** immediately with `stage_inspect.py check-path`! If any path hits a `#` blocked tile, an active trigger, or fails to clear the 3DS widescreen viewport on walk-off, tell the Director the exact collision error and let them revise BEFORE calling "Action!"
3. **Narrator** (`story-narrator`): send the scene brief, Director's Stage Plan (backdrop + positions), and `de-aify-prose` reminder.
4. **Characters (`1..N`)** (`story-character`):
   - If not yet spawned in this session: `invoke_subagent` with their full `dossier --as-of <scene_id>` plus the Director's Stage Plan (where they are standing, who else is visible, what landmark is in front of them).
   - If already spawned from an earlier scene in the same Act: `send_message` with any new `offscreen_before` events since their last scene + the new Stage Plan!

### Phase 3 — Live In-Character Relay (Action -> Cut!)
Repeat until the Director signals `CUT`:
1. Follow the Director's current cue:
   - **`MOVE` / `EMOTE`**: Record the movement/emote beat, validate any newly improvised path with `stage_inspect.py check-path`, and announce the visible movement to all cast members on stage.
   - **`CUE <character>`**: Send that character subagent everything that has visibly happened and been spoken since their last turn. Receive their in-character response:
     - If speaking (`voiceless: false`): record a `dialogue` beat (`<= 34` chars/line), relay their spoken lines + `[ACTION]` to the Director AND to the other characters on stage (on their next cue).
     - If voiceless (`voiceless: true` — Hilbert/Rosa): NEVER record dialogue; pass their `[PHYSICAL]` cue to the Director (for movement/emote) and to the Narrator (for black-box rendering).
   - **`CUE NARRATOR`**: Send the Narrator the Director's visual cue + any voiceless `[PHYSICAL]` actions. Receive the black-box text (`<= 34` chars/line) and record a `narration` beat.
   - **`CHOICE`**: Record the player menu options (and loop/branch outcomes) per the scene's `required_outcomes`.
2. Send the latest beat (including every actor's `[GAZE]` tag) back to the Director to get the next cue (or revision note if a line feels off-pace, too long, out of framing, or if any speaker/listener is staring into empty tiles instead of their addressee).
3. When all `required_outcomes` are fulfilled and the closing movement/exit completes, the Director calls **`CUT`**.

### Phase 4 — Wrap, Validate, and Commit to Ledger
1. Send `SCENE WRAP` to all `N` Character subagents in parallel to collect each character's 2-sentence `character_updates` entry (what they learned, how they feel, and what they do off-screen next).
2. Write the assembled scene draft JSON to `build/story_drafts/<scene_id>.json` matching the schema below.
3. Run:
   ```bash
   python3 tools/story/story_bible.py record-scene <scene_id> \
     --input build/story_drafts/<scene_id>.json \
     --validate-stage
   ```
   - If any validation error occurs (voiceless leak, speaker prefix in black box, line > 34 chars, AI tell, or ROM collision error), bounce ONLY the offending beat back to that subagent (Narrator, Character, or Director) to revise cleanly, then re-run `record-scene` until `[OK]`.
4. Proceed to the next scene in the Act or segment!

---

## Scene Ledger JSON Schema (`data/vol3/story/scenes/<scene_id>.json`)

```json
{
  "scene_id": "S3-07",
  "title": "Dragon's Den Cavern — Silent Hilbert Reunion Driven by N",
  "summary": "Rosa meets silent Hilbert at the Dragon Shrine; N runs down the bridge on cue, reads Hilbert's red-inked chart, and sends both to Ilex Forest Shrine.",
  "director_plan": {
    "zone_id": 1182,
    "era": "bw2",
    "backdrop_summary": "Elevated red-railed Dragon Shrine deck over swirling cavern water, stone stele at (31,41), north stone bridge at x=28.",
    "backdrop_png": "build/replays/story_stage/z1182_29_41.png",
    "proximity_notes": "Touch at (30,42)/(30,41) for Pokédex scratch inspection; 1-tile bridge gap at (28,41) when N arrives in shock; touch at (29,41) for chart handover.",
    "actors": {
      "rosa": {"x": 30, "z": 42, "y_fx": 131072, "dir": "UP"},
      "hilbert": {"uid": 10, "x": 30, "z": 41, "y_fx": 131072, "dir": "DOWN"},
      "n": {"uid": 11, "x": 28, "z": 38, "y_fx": 65536, "dir": "DOWN", "enters_mid_scene": true}
    }
  },
  "beats": [
    {"kind": "emote", "actor": "hilbert", "actor_uid": 10, "emote": "MOV_EXMARK"},
    {
      "kind": "narration",
      "text": "The Trainer in the red cap turns\naround--and freezes.[PAGE]His eyes lock onto the Pokédex in\nyour hand."
    },
    {"kind": "move", "actor": "n", "actor_uid": 11, "moves": [["DOWN", 3]]},
    {
      "kind": "dialogue",
      "speaker": "n",
      "actor_uid": 11,
      "text": "N: ...Hilbert! You really are\nhere!"
    },
    {"kind": "move", "actor": "hilbert", "actor_uid": 10, "moves": [["LEFT", 1]]},
    {
      "kind": "narration",
      "text": "Hilbert pulls a folded chart from\nhis bag and holds it out to N."
    },
    {"kind": "move", "actor": "n", "actor_uid": 11, "moves": [["UP", 5]]},
    {"kind": "action", "work": "0x51F2", "value": 2, "note": "ACTION_HILBERT_REUNITED"}
  ],
  "character_updates": {
    "hilbert": "Confirmed Rosa carries his real scratched Act I Pokédex; handed N his red-inked contradiction chart and agreed silently to head west to Ilex Forest Shrine.",
    "n": "Found Hilbert alive and searching for the same contradictions; rushing ahead to Ilex Forest Shrine to prepare Celebi for Return #1.",
    "rosa": "Finally met Hilbert face-to-face; preparing to reunite with N and Hilbert at Ilex Forest Shrine."
  }
}
```

### Existing-Scene Modification Schema (`scene_mode: "modify"`)

For any `modify` scene (e.g. `S1-02` Accumula Plaza Act I Truth/Ideals prompt), include a top-level `modification_plan` and annotate modified beats with `edit_op` (`"insert_before"` | `"insert_after"` | `"replace_entry"`) and `target_msg_id`:

```json
{
  "scene_id": "S1-02",
  "title": "Accumula Plaza — Truth or Ideals",
  "modification_plan": {
    "narrative_purpose": "Plant Act I Truth/Ideals choice (D03/F01) and Pokémon echo (F02) inside N's existing post-battle speech without disturbing the rally, battle, or exit.",
    "scope": "minimal_insertion",
    "anchor_description": "Immediately after N's canonical post-battle line txt[29] (@0x0D0F) in BW1 scr=794.",
    "preserved_elements": [
      "Ghetsis's entire speech (txt[1..20]) and crowd reactions (txt[21..22])",
      "N's introduction, Cheren's lines, and N's battle tr=64 (@0x0CE4)",
      "N's canonical txt[29] and departure; Cheren's txt[30]"
    ]
  },
  "director_plan": {
    "zone_id": 1677,
    "era": "bw1",
    "backdrop_summary": "Existing canonical Accumula Plaza staging preserved untouched; N pauses one beat after txt[29] before leaving.",
    "actors": {}
  },
  "beats": [
    {
      "kind": "dialogue",
      "speaker": "n",
      "actor_uid": 11,
      "edit_op": "insert_after",
      "target_msg_id": 29,
      "text": "N: Wait. Before I go, tell me\nsomething.[PAGE]Cold, undeniable truth... or the\nideals people dream of?"
    },
    {"kind": "choice", "options": ["Truth", "Ideals"], "writes_work": "0x41F0"},
    {
      "kind": "dialogue",
      "speaker": "n",
      "actor_uid": 11,
      "edit_op": "insert_after",
      "target_msg_id": 29,
      "text": "N: ...Odd. Your Pokémon answered\nthe same way before you nodded."
    }
  ],
  "character_updates": {
    "n": "Left Accumula unsettled by how Hilbert's Pokémon answered before Hilbert even nodded.",
    "hilbert": "Committed silently to Truth or Ideals in Accumula Plaza before continuing north."
  }
}
```

## Bridging Recorded Scenes into the Game Build & Live Clip Capture

Once a scene or Act passes `story_bible.py continuity-check`:
1. Run `story_bible.py export-dialogue --act act3` (or `--scene <id>`) to generate ready-to-integrate `story_dialogue.py` constants and `ScriptBuilder` choreography.
2. Update `tools/vol3/story_dialogue.py` and `tools/vol3/story_scripts.py` (ensuring `OP_LAST_KEY_WAIT` before every closing balloon and clean menu `y` clearance).
3. Rebuild (`make 3ds-vol3-debug` if C changed, `make 3ds-vol3-pak`, and `build_vol3_cia.py --stage-only --debug`).
4. **Capture & Inspect a Live 60 FPS 3DS Clip:** Run `stage_inspect.py clip --recipe <recipe.json>` (defaults to native 60 FPS via `shot_video` `PBWV` streaming into `clip.raw`, piped straight to `ffmpeg` with 2× nearest-neighbor scaling) to produce both a sampled 48-keyframe `sheet.png` and silky-smooth `<slug>.mp4` inside gitignored `build/replays/story_clips/`.
5. **Visually inspect `sheet.png` with `read_file`** (checking text wrapping, speech balloon tails, menu positioning, emote bubbles, walk paths, and key-waits), fix any live defect caught in the frames, and embed the verified `.mp4` clip for review!
