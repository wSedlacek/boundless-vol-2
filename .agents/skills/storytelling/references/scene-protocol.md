# Relay and story ledger

Run from the project root. Replace the example IDs with the requested slice.

```sh
story() { .venv/bin/python3 tools/story/story_bible.py "$@"; }
story list-scenes --act act3
story reading-copy > build/story.md
story scene-brief S3-07 --json
story dossier n --as-of S3-07 --post-choice-reply truth --cheren-dragon normal --json
```

## Separate the packets

- The Director gets the full brief and the actual stage. The Narrator gets the visible actions. The Editor initially gets just what the player will see. Never send an actor the whole timeline, outcome list, other characters' memories, or a full shared transcript.
- The Manager may inspect an untimed `story dossier n --samples 10` for voice research. ROM examples and full profiles span eras. Extract cadence, discard plot details, then give the actor only the timed dossier and observable cues. Use the existing charter and the local script lines immediately around an insertion.
- Select the actual path with `--post-choice-reply truth|ideals`, `--cheren-dragon normal|paradox`, `--starter grookey|fennekin|popplio` and `--lead rosa|hilbert`. Omitted switches withhold conditional dialogue. Replay each alternative in isolation. At the return to Accumula, N has his first-meeting knowledge and Hilbert retains his journey. Never reuse the older N's session for that scene.
- A cast list can include people elsewhere in town. Relay a movement or line only to those present. Hold a requested movement until the Director has checked the route. For each cue, collect the actor's response, separate private information, stage the visible action and request narration only if something remains invisible. Repeat until the scene turns and every required exit or stay is accounted for.

## Write the record

Start from the actual JSON in `data/unwritten/story/scenes/`. Use S1-02 for an insertion, S3-07 for a reunion, S3-09 for perspective variants and S3-11A through S3-11C for separate endings. Preserve untouched fields. Never paste a sample over a live scene.

- `dramatic_turn` states the change in one sentence. `character_updates` maps character IDs to private memories, including people who did not speak. Use the same IDs as the character registry. Write only what remains true across the scene's variants. Store new offstage events in the later scene's `offscreen_before` when they actually happen.
- Add a `character_state` entry when a goal or relationship changes. Supply the new `objective` and any changed `relationships` by character ID. These take effect after the scene. Mark a specific line with `witnesses` when another character needs its exact wording or a conditional observation.
- Use `branch_group` and `branch` for exclusive spoken lines. Mark a conditional revisit, failure or declined interaction `optional: true` to keep it out of common memory. The runtime script still controls which lines play. Check the script when adding a branch.
- In `timeline.json`, each `threads` entry lists ordered beat keys for a setup, developments and payoff. Give mutually exclusive payoffs separate entries. Audit the words and actions yourself. The checker can prove that the keys exist in order on a compatible route. It cannot judge whether a player will understand the connection.
- Use `ending` for route-specific scenes and `memory_reset` to point an actor at an earlier scene's entry state. Read the adjacent brief on the same route. For a cut or rewrite, check everyone who used to know that fact, including people who only learned it later.

## Verify

```sh
story record-scene S3-07 --input build/story_drafts/S3-07.json --validate-stage
story continuity-check
story lint-compiled
.venv/bin/python3 tools/story/cinematic_director.py audit
.venv/bin/python3 tools/run_tests.py tests.port.test_story_harness tests.port.test_unwritten_story_fixes
make validate-unwritten
```

Use `record-scene` only for an approved draft. Run the full check even after a single-Act pass. Compare the opening question in S1-02 to the two joined balloons in S3-11. Check both replies, both lead perspectives, three refusals and each Continue outcome. Check that the names, hands, partner and destination fit the route. Check objectives again after taking an optional detour.

With the local ROMs, run `tools/unwritten/story_scripts.py --dry-run` with the project Python and explicit ROM paths if needed. Rebuild the Unwritten pak, debug ELF and isolated debug stage. Follow [the capture rules](staging.md) and the headless-replays skill. Inspect contact sheets for the changed sequences, including line wraps, interruptions, menu placement, and pauses. Record any missing runtime evidence explicitly.
