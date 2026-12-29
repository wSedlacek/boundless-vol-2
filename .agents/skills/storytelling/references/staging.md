# Gen 5 production and verification

## Hard Invariants (Never Violate)

- **Both protagonists (`hilbert` & `rosa`) are 100% voiceless.** Zero spoken lines; no NPC may claim either spoke verbally.
- **Black text boxes (`OP_SYSTEM_MSG`) are strictly narration-only.** All spoken character dialogue goes in white actor speech balloons (`OP_ACTOR_MSG` / `OP_PARENT_ACTOR_MSG`).
- **Gen 5 line budget & punctuation:** Every line in every `[PAGE]` / `[SCROLL]` segment must be `<= 34` characters. **NEVER use double dashes (`--`), em dashes (`—`), or en dashes (`–`)** in dialogue or narration; use periods, commas, colons, or `...` instead.
- **Purposeful blocking, gaze, eyelines & factions (never rigid universal rules):** Touch when physically or emotionally natural (checking a scratched Pokédex, passing back the Pokédex, stepping shoulder-to-shoulder, normal NPC interaction); leave deliberate breathing room when dramatically or spatially natural (N halting on the Dragon's Den bridge, Accumula confrontation across the cobblestones, Ilex Shrine clearing semicircle, Colress & N diagonal on Radio Tower 6F). **Always sketch an ASCII stage diagram with facing arrows (`^ v < >`) for every phase of a scene and think through what EVERY character is looking at on every beat:**
  - **On-axis speaker eyeline:** When Character A directly addresses Character B on Gen 5's 4-direction grid, align A and B orthogonally (`ax == bx` or `az == bz`, or strictly `forward > perp` in front of A) so neither character stares diagonally into empty space at a 90-degree angle.
  - **Reactive bystander gaze:** Whenever someone enters, speaks, gives an order to a subordinate, recoils, or leaves, every other character on stage must intentionally turn to track who or what they are watching (or deliberately stay locked on a direct rival/adversary).
  - **Faction separation:** Opposing factions stand on opposite sides of the stage; allies never linger idle behind enemy lines before arriving.
- **Following Pokémon Pokéball recall (`follower_recall()` / `follower_release()`):** Recall the following Pokémon into its Poké Ball (`EventWork 0x5004 = 3`, native 3D Pokéball VFX) for tight or solemn indoor/shrine/siege framing (Dragon's Den bridge, Sprout Tower Silver clash, Ilex Celebi startle, Ilex Siege standoff, Ilex Shrine mind-leap rituals), and keep the follower **out** whenever N directly reads or addresses the player's Pokémon (Castelia Pier, Olivine Harbor, Burned Tower, Radio Tower 6F).
- **Act II / Act III capture protagonist:** Always use **Rosa** (`gender=1`, name `"Rosa"`) for Act II and Act III live 3DS captures and clips, and **Hilbert** (`gender=0`, name `"Hilbert"`) for Act I.
- **Verified real geometry & sprite completeness:** Every spawn tile and movement step must be walkable on the real ROM `sec1` grid, avoid unintended triggers/NPCs, and walk-off exits must clear the 400×240 New 3DS widescreen viewport (`>= 9` tiles X or `>= 6` tiles Z from camera center).
  - **NPC fast walks only (`0x4C`/`0x10`, NEVER `0xA3`/`0x58`):** Always use standard 4-direction NPC walks (`MOV_WALK_*_6F` = `"jog"`, `MOV_WALK_*_4F` = `"dash"`). Never emit Gen 5 player running-shoes commands (`DASH_*_6F` `0xA3` / `RUN4F` `0x58`) on NPCs without running sheets, or they render their fallback `DOWN` frame while sliding sideways.
  - **Camera shake safety (`OP_EVCAMERA_SHAKE` `0x0148`):** Retail BW2's `FieldCameraShakeTask_Callback` dereferences `*FieldCamera_GetBind(camera)` and closes the Event Camera on finish. Always use `CinematicScriptBuilder.camera_shake()`, which automatically wraps `REBIND -> SHAKE -> INIT+UNBIND` when unbound so the camera never snaps to origin/void sky.
  - **Overworld BTX0 placeholder-frame audit:** Vanilla BW2 PWT sprites (such as Giovanni `a/0/4/8[236]`) ship with monochrome black `X` placeholders in unused UP/DOWN walk slots. Run `cinematic_director.py audit` to verify every moved/faced actor has complete multi-color frames across all 12 BTX0 slots.
- **Cutscene battles fully teamed & verified:** Every cutscene that calls `OP_TRAINER_BATTLE` must have a curated entry in `data/unwritten/johto_option_a_trainers.json` (or Act I/II specs) with an authentic trainer class & front sprite (`a/0/9/1`), matching display name (`a/0/0/2[382]`), single-battle smart AI (`ai_flags = 7`, clearing legacy `0x80` tag-battle bits), area-appropriate level cap, legal evolutions, 4-move sets, held items, and TR3D spreads. Use `sb.party_heal()` (`OP_PARTY_RECOVER_ALL = 0x0104`) between back-to-back cutscene boss battles so players are never unfairly attrition-wiped.
- **Live 60 FPS clip verification (`instant_ui=False`):** Capture every finished cutscene as a native 60 FPS widescreen `.mp4` clip via `stage_inspect.py clip` with smooth Gen 5 scrolling text (`instant_ui=False`, `text_speed="fast"`), Rosa (`gender=1`) for Act II/III, and Hilbert (`gender=0`) for Act I. Always inspect the generated `sheet.png` contact sheet with an image viewer to catch sprite placeholders, gaze misses, text clipping, or dead pauses before sharing.
- **Respect existing canonical scenes (`baseline` / `modify` / `new`):** Never change an existing BW1/BW2/HGSS script without an explicit narrative reason and an upfront change budget.
  - **`baseline`** scenes (e.g. `S1-01` Nuvema Lab): read-only continuity anchors — zero script edits allowed.
  - **`modify`** scenes include the hook-only S1-05 farewell, whose dialogue stays untouched. Other modified scenes (e.g. `S1-02` Accumula Truth/Ideals prompt, `S1-03`/`S1-04`/`S2-02`/`S2-03` foreshadowing beats): establish up front **why** the scene is being touched, **how much** may change (`change_budget` + `max_new_dialogue_beats`), **where** the edit anchors (inspecting the real ROM lines first via `stage_inspect.py existing-script`), and **what must remain untouched**. `story_bible.py record-scene` fails closed if a `modify` scene exceeds its dialogue budget or omits its `modification_plan`.
  - **`new`** scenes (e.g. Act III Johto encounters, Dragon's Den reunion, Return #2): full greenfield blocking & scripting on the map.
- **Concurrent HGSS Johto timeline & `de-aify-prose`:** Read `.agents/skills/de-aify-prose/SKILL.md` before final polish. No AI tells, no show-then-tell, no editorializing `-ing` tails.

## Tooling Reference

Invoke Python via the project `.venv` (created by `make setup`):

```bash
PY=".venv/bin/python3"
```

### 1. Stage & Map Tooling (`tools/story/stage_inspect.py`)

```bash
# Search zones across BW1 and BB2/Johto
python3 tools/story/stage_inspect.py zones --search "Burned Tower"

# Dump annotated ASCII collision map, heights, NPCs, warps, triggers, and BG landmarks
python3 tools/story/stage_inspect.py map 1182 --cx 29 --cz 41 --radius 8 --actors "@R@30:42,@H@30:41,@N@28:41"

# Verify a movement sequence against real sec1 collision, occupied tiles, triggers, and 3DS widescreen clear
python3 tools/story/stage_inspect.py check-path 1194 --start 27,13 --moves "DOWN:8" --camera-center 27,13

# Inspect the existing canonical ROM text bank & script anchors BEFORE modifying any existing scene (`scene_mode: modify`)
python3 tools/story/stage_inspect.py existing-script 1677 --start 20 --end 31

# Capture a live hidden-Azahar 3DS widescreen backdrop PNG for the Director to inspect visually with read_file
python3 tools/story/stage_inspect.py snapshot 1677 --x 787 --z 656 --dir 2 --stage 5 --flags "0x020B=1,0x020C=1,0x020D=1,0x0210=1"

# Capture a live hidden-Azahar 3DS widescreen MP4 video clip (+ contact sheet) of the finished scene to verify & present
python3 tools/story/stage_inspect.py clip --recipe build/replays/story_clips/s1_02/recipe.json
```

### Verify the edited scene in Azahar

Rebuild and stage the Unwritten debug package after editing packed dialogue. List the available replays and run the ones that cover the change.

```bash
python3 tools/unwritten/smoke_unwritten_story.py --list
python3 tools/unwritten/smoke_unwritten_story.py --beat act1_colress,act2_sister,beat1b_aspertia_bianca
```

Open `build/replays/story_smoke/runs/<beat>/sheet.png` and compare the revised line, the reaction and the last action with the scene record. Check `log.txt` for the next script, warp or ending. A script can start and still leave the player at a menu. When the text gains a page, adjust the input sequence and rerun it. Keep the progression checks in place. Each replay starts from an isolated save, so report which transitions you actually saw.

### 1b. Gen 5 Cinematic Direction & Scene Auditor (`tools/story/cinematic_director.py`)

Every new or revised cutscene MUST be built with `CinematicScriptBuilder` (`tools/story/cinematic_director.py`) and audited against the real ROM collision & `400×240` widescreen geometry before shipping:

```bash
# Audit every Unwritten field cutscene for collision clipping, player/NPC overlap, widescreen pop-in/poof-out, and cinematography score
python3 tools/story/cinematic_director.py audit
```

Key primitives in `tools/story/cinematic_director.py`:
- **Dynamic player staging (`stage_player(x, z, dir)`)**: uses retail `OP_ACTOR_WALK_ROUTE` (`0x024F`) so wide triggers and multi-angle NPC talks normalize the player onto center stage cleanly, eliminating actor-through-player overlap.
- **Event Camera choreography (`camera_take_control()`, `camera_pan(x, z, y_fx=..., frames=..., distance=SHOT_CLOSEUP|SHOT_STANDARD|SHOT_WIDE)`, `camera_shake(...)`, `camera_release()`)**: frames landmarks, reveals, and entrances smoothly instead of bolting the camera to the player. `camera_shake()` automatically protects against retail BW2's NULL-bind shake crash/void-sky bug.
- **Compile-time pathfinding (`plan_walkable_path`, `plan_offscreen_exit`)**: BFS over real `sec1` ROM tiles that fails closed on walls/trees/water/actors and guarantees entrances/exits clear the `400×240` New 3DS widescreen viewport (`|dx| >= 9` or `|dz| >= 6`).
- **Following Pokémon & recovery (`follower_recall()`, `follower_release()`, `party_heal()`)**: native 3D Pokéball recall/release (`EventWork 0x5004 = 3/2`, zone-scoped, preserves manual player recalls) plus full party heal (`0x0104`) between chained boss fights.
- **Expressive acting & atmosphere**: 5 NPC-safe walk speeds (`creep`, `slow`, `walk`, `jog` `0x4C`, `dash` `0x10`), recoil hops (`recoil_cmd`), in-place hops (`hop_in_place_cmd`), simultaneous multi-actor `choreograph({...})`, rhythmic `sleep(frames)`, `bgm`/`bgm_silence`/`bgm_end` (never `BGMPlayPush`; consult [BGM scoring](../../bgm-scoring/SKILL.md)), `pokemon_cry`, and `flash_white`.
- **Automated quality & sprite auditor (`cinematic_director.py audit`)**: simulates compiled script bytecode against real ROM `sec1` collision, checks player/NPC overlap, 400×240 widescreen pop-in/poof-out, speaker orthogonal eyelines (`Speaker eyeline defect`), bystander sightlines (`Sightline defect`), `EvCameraShake` bind safety, and BTX0 monochrome `X` placeholder frames.

## Hard Cinematography & In-Universe Rules (Never Violate)

1. **100% In-Universe Dialogue Only:** Characters and black narration boxes must NEVER use out-of-universe or meta game terms (`postgame`, `open-era`, `Act I/II/III`, `campaign`, `vault`, `owner ID`, `open the menu`, `protagonist`, `save file`).
2. **Never Explain "Mind-Only Time Travel" Aloud:** That time travel sends only the mind is a behind-the-scenes story constraint, not dialogue exposition. Characters simply call it time travel / going back to a moment they lived.
3. **Zero Double/Em/En Dashes:** Never put `--`, `—`, or `–` in any dialogue, narration, or converted Gen 4 text.
4. **Never Walk Through Any Character:** Every moving actor (both `OP_ACTOR_CMD_EXEC` and `OP_ACTOR_WALK_ROUTE`) must clear ALL static (`flag == 0`) and dynamic NPCs on every single tile step.
5. **Never Spawn or Exit From a Dead-End Water Edge:** Every actor entrance/exit must use a real doorway (`WARP`) or an open walkable road/walkway off-screen, never a dead-end pier surrounded by water.
6. **Never Snap the Camera on Flash/Shake or Fight Scenic Camera Areas:**
   - Never call `OP_EVCAMERA_SHAKE` via `camera_rebind()` while panned away from the player; always shake in place via `CinematicScriptBuilder.camera_shake()`.
   - Never override custom scenic Camera Areas (like Aspertia Overlook) with `EvCameraMoveTo` using `CAM_PITCH_DEFAULT`.
7. **Never Visually Swap Player Sprites Before a Time-Warp Fade:** Defer sprite switches to the warp load (`unwritten_ensure_playing_character_for_warp`) and fade to white before triggering warp actions.
8. **Show, Don't Tell in Epilogues:** An epilogue must be a real staged scene with the cast on stage, never a lone player reading summary narration boxes.
9. **Compiled Dialogue & C-String Lint Gate:** Always run `tools/story/story_bible.py lint-compiled` alongside `tools/story/cinematic_director.py audit` to enforce zero banned dashes (`--`, `—`, `–`), zero out-of-universe meta terms (`Act I/II/III`, `Lv. 5`, `Vault`, `registry`, `ID`, `postgame`, `open-era`), zero `", yet "` prose crutches, and proper acute `é` (`Pokémon`, `Pokédex`) across all Python scripts AND C UI notices.
10. **Dynamic Protagonist Name Tags & Custom Overworld Pokémon Sprites:** Never hardcode `"Hilbert"` or `"Rosa"` in compiled Gen 5 dialogue — use `[HILBERT]` (WordSet slot 6) and `[ROSA]` (WordSet slot 7), which expand dynamically to the player's custom save names at runtime while staying within the 34-char line budget under 7-char worst-case expansion. When a scene visibly features Celebi (`OBJ_CELEBI = 10894`), Weavile (`OBJ_WEAVILE = 10893`), or Sneasel (`OBJ_SNEASEL = 10892`), spawn the real overworld Pokémon actor instead of narrating an invisible creature.
11. **Everyone Leaves on Cue:** Decide where each character goes when their part is over, and write it in the scene JSON. Whoever speaks needs one of these, or the pak build fails:
    - `"exits": [{"after": "GATE_BLUE_TRUCK_TEXT", "who": "GATE_GRUNT_POST_TEXT", "how": "The Grunt runs around Rosa and out to his truck."}]`. The speaker of `after` has to be gone before the next line. `who` names a line of the character leaving when somebody else has the last word. `through` names a doorway that is closer than three tiles.
    - `"stays": [{"line": "NEW_BARK_ELM_LAB_TEXT", "why": "This is his lab."}]`, for a character with a reason to be there afterwards. Being beaten, or out of things to say, is not a reason.
    - Stepping aside is not an exit. Walk them off through a door or along an open road, then `actor_delete` them, and keep them gone with a hide flag that the map's init script sets. `tools/unwritten/stage_exits.py` follows the compiled scripts to check this.
