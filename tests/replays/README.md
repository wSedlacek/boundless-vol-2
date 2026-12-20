# Controlled renderer routes

[fixtures.json](fixtures.json) records the input scripts, clock, source-save hashes, capture windows and register
observation windows used by the sampled startup/menu gates. These files contain no ROM, player save or reference
pixel data. The menu route requires the matching privately supplied Route 19 save; a different save cannot be
claimed as the same fixture. Scripts count actual game input calls, not wall time or displayed frames.

Use `tools/port/build_melonref.py` and a current resident debug build. Generate the startup save as 512 KiB of `FF`,
or supply and hash-check the private menu save. Run `tools/port/run_resident_replay.py` with the fixture's script,
clock and `--canonical`, and its native capture settings. Choose a new output directory: the runner preserves
controls/save files, closes project test instances and refuses to overwrite existing replay evidence.

For the reference, set `MELONREF_GAME_CLOCK`, `MELONREF_CAPTURE_GAME_FROM`, `MELONREF_REGISTER_COUNT`, and
`MELONREF_UPPER_REGISTER_TRACE` (A) or `MELONREF_REGISTER_TRACE` (B) from the manifest. Run melonref with the
same script and starting save, capture range `0 .. capture_frames-1`, and archive its stderr log.

Run `tools/port/melonref/compare_epochs.py` with those raw files, the native trace, the reference log and the
manifest's comparison count/screen. It uses observed input calls; never choose offsets by matching images.
Retain the ordinary fixed-offset comparison beside this gate. The menu epoch comparison excludes the terminal
LCD capture, whose following input call falls outside the bounded trace. It refuses to extrapolate missing
observations. The terminal image remains in the ordinary 280-frame comparison.

Acceptance must retain the negative control: the renderer before the historical `port/0064` synchronization fix (now
integrated into `port/0008–0009`) still loses the distinct menu intermediate at frame 70. Passing the clock gate must
not hide that bug. The current reference's extra loading frames at startup inputs 175→176 and menu inputs 2668→2669
contain no distinct omitted image in these windows.

These are 64×48 pixel-grid samples of two live routes, with channel tolerance 1 in DS 5-bit color. They are not
full-resolution comparisons, frozen renderer-state replays, complete battle tests or hardware timing gates.

## Declarative Scenario & Battle Suites

This directory also holds the declarative test suites shared across NDS and 3DS headless runners:

- [scenarios.json](scenarios.json): Headless New 3DS Azahar replay scenarios (`tools/port/replay_harness.py`, `make test-3ds`).
- [nds_scenarios.json](nds_scenarios.json): Headless Nintendo DS libretro melonDS DS scenarios (`tools/nds/nds_harness.py`, `make test-nds`).
- [battle_cases.json](battle_cases.json): Parallel NDS Battle Lab mechanics & AI regression cases (`tools/nds/battle_lab.py`, `make test-battles`).
- [widescreen/](widescreen/README.md): Widescreen UI inspection scripts (`tools/port/run_resident_replay.py`).
