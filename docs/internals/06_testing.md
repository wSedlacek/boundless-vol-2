# Testing & unified NDS + 3DS testbed

Rules for verifying changes across NDS, New 3DS, and Web, and for deciding which tests to commit.

## What to test (proof vs keep bar)

- **Proof is not automatically a permanent test.** Every fix needs proof recorded in the PR's Verification section (a fast unit/host test, a unified testbed run + contact sheet, a Battle Lab trace, or a `make test-web` pass). Delete temporary repro scripts before committing unless they clear the keep bar below. Zero new tests is a valid outcome for narrow fixes.
- **Keep bar.** Commit a new test or scenario only when **both** hold:
  1. It catches a realistic regression that compilers (`clang`, `devkitARM`, `svelte-check`), `validate-vol2`, and existing suites miss.
  2. Players would hit it or it guards a high-consequence boundary (NDS ↔ 3DS parity, 1 MiB save integrity, public release cleanliness, upstream provenance, battle/render hang guards).
- Extend existing suites (`tests/nds/`, `tests/port/`, `tests/replays/scenarios.json`, `web/tests/`) instead of creating one-off files per bug fix.

## Fast ROM-free checks (CI)

- `make import-check` — upstream import byte-exactness.
- `make check-port-patches` — 3DS patch stacks apply in order and match `patch_stack.py export` (needs `make bootstrap`; part of `make test-3ds-host`).
- `make ci-nds` — ARM5TE `-fsyntax-only` check on `nds/` + `shared/` and ROM-free NDS/Vol. II unit tests.
- The suites run through [`tools/run_tests.py`](../../tools/run_tests.py), which gives each test its own process forked after the class fixtures load. Tests can't depend on order, and `setUpModule` doesn't run. The runner uses the workspace CPU budget. Set `BW2_MAX_JOBS` to limit workers per invocation or pass `-j` to override it. To run one test: `python3 tools/run_tests.py tests.nds.test_vol2_gates.TestVol2Gates.<name>`.
- `make ci-3ds` — fast 3DS host tests (build guardrails, save ABI, release safety, the unified testbed and Vol. III's data, layout and save checks) + CIA recipe validation.
- `make test-3ds-host` — full 3DS host Python + C fixture suite (`tests/port/`) + `.pak` C/Python cross-check.
- `make test-web` — `web/` typecheck, lint, formatting, Bun/Vitest tests, lib + production build.

## Unified NDS + 3DS headless testbed (`tools/testbed.py`)

Both Nintendo DS (in-process `melondsds_libretro.dylib`) and New 3DS (isolated hidden XDG Azahar sandbox) run through **one unified testbed**:

- **Single scenario catalog:** `tests/replays/scenarios.json` (schema v2) declares `"platforms": ["nds"]`, `["3ds"]`, or `["nds", "3ds"]`.
- **Single Step DSL & adhoc macro parser:** `boot` (`continue` | `cgear_no`), `wait`, `tap`, `hold`, `touch: [x, y]` / `T<x>_<y>`, `shot`, `shot_range`, and `repeat` work identically across NDS and 3DS.
- **Shared save collection & conditioning:** `build/save-collection/catalog.json` + `tools/port/save_factory.py` (auto-reseals CRC16 blocks + `B2DEXEXT` SHA-256 footers + 3DS `settings.bin`).
- **Unified output:** `build/replays/{nds,3ds}/<ts>-<name>/{sheet.png,report.json}` and `build/parity/<ts>-<name>/{nds_sheet.png,3ds_sheet.png,parity_report.json}`.

```sh
# List saves and scenarios
python3 tools/testbed.py saves list
python3 tools/testbed.py scenarios list [--platform nds|3ds|both] [--tag smoke]

# Run smoke & parity suites
make test-nds
make test-3ds
make test-parity

# Run a single dual-platform scenario or ad-hoc macro on both platforms
python3 tools/testbed.py run boundless-route19-overworld --platform both
python3 tools/testbed.py adhoc --platform both --save boundless-route19-starter \
  --keys "X,wait:60,shot:01_xmenu"
```

### 3DS shadow timings

Use `tools/testbed.py adhoc --platform 3ds --otel-verbose` with the usual save and keys, or `python3 tools/port/otel_tool.py live --verbose` on hardware. Read `shadow_timings` in the replay report or run `python3 tools/port/otel_tool.py summary <telemetry.otel.bin>`. The `bw2.shadow.*` timers measure CPU preparation and command submission. A map can serve multiple views, so compare stage means using the corresponding preparation, map or view count. Adding them together does not give GPU time or frame latency. Use upper LCD intervals to assess pacing and repeat with verbose telemetry off to check logging overhead.

Run `boundless-field-pacing` separately from `boundless-field-stereo`. Synchronous captures can stall presentation. The pacing scenario disables even the default end capture. Its `shadow_pacing` summary reports the worst window p95, longest interval, windows above 25 ms and dropped presents during normal-speed shadow rendering. The pacing check rejects dropped presentations across the entire replay, including startup and speed transitions. It also rejects normal-speed field intervals over 25 ms even when p95 stays in budget. The stereo scenario records both eyes and checks trunk and shadow motion against the Route 19 save. The shore scenario checks the waterline and open path at low sun.

### Vol. III

Vol. III runs on 3DS only. Build `make 3ds-vol3-debug` and the pak (`make 3ds-vol3-cia` stages it), then pass `--platform 3ds --target boundless-vol3-debug`. The harness pads a 1 MiB Boundless save to 2 MiB, but a save without Vol. III's campaign slot does not load. Start a new game, or use a save made in Vol. III.

#### Sinnoh field tests

The isolated `sinnoh-debug` target appends Sinnoh after Black's zones (and `make 3ds-vol3` auto-includes Sinnoh when the pinned Platinum Reforged ROM is placed in `roms/` or passed via `SINNOH_ROM`). The build supports the full Sinnoh campaign from Twinleaf through Cynthia and the Battle Zone, Platinum day/night/battle/Frontier BGM and Jukebox categories, 8-badge Sinnoh level caps, Sinnoh Badge Case page (L/R), Sinnoh Nuzlocke per-area tracking, cross-zone Dowsing MCHN, Sinnoh Fly map, Hearthome Super Contests, Pal Park Catching Show, Veilstone Game Corner, Battle Frontier, and all 18 Sinnoh legendaries (including Regieleki, Regidrago, Diancie, and Enamorus).

Use the local Platinum Reforged v0.8.1-beta ROM identified in [upstream.lock](../../upstream.lock). The optional [Anvil source](https://github.com/smoldice/platinum-reforged-anvil/tree/v0.8.1-beta) documents the Reforged inputs and patch format. It does not supply the field assets. To inspect the pinned reference, run `python3 tools/port/bootstrap.py --source platinum-reforged-anvil --shallow`.

From the repository root with the project Python environment active and the shared save collection available, run

```sh
make nds 3ds-vol3-debug
python3 -m tools.vol3.import_sinnoh_maps "/path/to/Platinum Reforged (v0.8.1-beta).nds"
python3 -m tools.vol3.sinnoh
python3 tools/testbed.py adhoc --platform 3ds --target sinnoh-debug --hidden \
  --save build/sinnoh/region/home.sav --clock 2026-06-01-12-00 --crop top \
  --keys 'wait:60,shot:outside,UP:12,wait:225,shot:room,UP:45,wait:25,shot:tv,DOWN:100,wait:330,shot:back'
```

Both builds import Sinnoh battle scenery from the supplied Reforged ROM. Check the mine in `roark.sav`, the garden in `gardenia.sav`, and the forest in `forest-pair.sav`. The default accelerated clock advances a game hour every 150 seconds. Compare `trainer.sav` with `--clock 2026-06-01-12-30`, `--clock 2026-06-01-12-44` and `--clock 2026-06-01-12-53` for day, evening and night. Scene assignments come from `tools/vol3/sinnoh_backgrounds.py`. They use the Reforged models, animation files and platforms with a Vol. III mapping of locations and times.

For a local build with the private Unova backgrounds, use `make nds 3ds-vol3-debug LOCAL_3D_BGS=1` and stage with `python3 -m tools.vol3.sinnoh --local-3d-bgs`. Restage after rebuilding the Vol. III debug ELF.

Check that the room stays framed as the player approaches the TV and that walking south returns to Twinleaf. For conversation tests, use `talk.sav` with `--keys 'wait:90,shot:before,A:8,wait:115,shot:opening,wait:80,shot:first,A:8,wait:120,shot:continuation,wait:120,shot:second,wait:100,shot:complete,B:8,wait:75,DOWN:35,wait:60,shot:walk'`. Use `twinleaf.sav` for the north exit to Route 201.

Use `mistralton.sav` for the postgame flight. Only the first trip should start the bedroom broadcast. After selecting a starter in `rowan.sav`, save in Twinleaf and check that the arriving team is in storage and only the new starter is in the party. Compare the Sandgem terminal in `pc-locked.sav` and `pc-open.sav`. The second should open Organize Boxes. The pilot in `return-flight.sav` should take the player back to Mistralton.

Use `stairs.sav` to start on the downstairs landing after the opening. Walk left to go upstairs and right to come back down.

Use `bedroom.sav` to start at the TV in Twinleaf. Finish the broadcast and take one step in any direction. Barry should enter from the stairs, walk to the player, inspect the PC and leave. Cross the same tile again to check that he stays gone. Use `--no-boot` with a manual boot sequence to capture the first page of the broadcast because the default boot inputs advance it.

Use `mom.sav` for the same bedroom after Barry leaves. Walk north down the stairs. Mom should approach, greet the player and return to the cushions. Step onto the front mat to hear her warning, then go outside and reenter. Neither scene should repeat.

Use `rival.sav` to approach Barry’s front door from the south. After the collision he should run back inside. Use `rival-gate.sav` to try leaving town before visiting him upstairs. The neighbor should intercept the player and move them one tile south. From `rival-stairs.sav`, walk north to meet Barry upstairs. After he leaves, saving and reloading should leave his room empty and the road open.

Use `rowan.sav` and walk north to meet Barry. Decline Rowan’s question and check that he asks again. Check both screens when the briefcase opens. On the lower screen, check that the open case shows its contents behind the three balls. Cycle through Rowlet, Scorbunny and Piplup. The selected starter should take the spotlight with a silhouette on each side. Barry should choose the next starter in that order, wrapping back to Rowlet after Piplup. Cancel the confirmation and check that all three choices return. Accept one and battle Barry. Mom should start the Running Shoes scene automatically when the player arrives home. Use `shoes.sav` to test this arrival separately. Save and reload to check that the gift does not repeat. The debug save keeps the original party during this sequence.

The later saves isolate scenes. They seed Rowlet as the player’s selection and keep the test party. They do not carry items forward from other checkpoints. Use `lesson.sav` to walk west and check that Rowan’s assistant uses Piplup against Bidoof. Keep recording until the field reappears, the assistant gives five Poké Balls and the player can move. The replay runner can report a pass while the field is still black.

In `school.sav`, talk to Barry with and without `--item key_items:459:1` to test the Parcel check. In `watch.sav`, use `--item key_items:460:1 --item key_items:461:1 --item key_items:462:1` for the coupon exchange. This sets the story stage for the Route 203 battle. The Pokétch apps are unavailable. In `route203.sav`, walk east to check Barry’s portrait and opening Pokémon.

For Oreburgh, use `gate.sav` for the hiker, `oreburgh.sav` for the escort and `mine.sav` for Roark’s demonstration. Check `roark.sav` before victory and `coal.sav` for the pending TM reward. In this build the opening stage records the Coal Badge and unlocks Rock Smash. It never writes the Unova badge case. A party member must know the move. The mine demonstration and the player’s field action are separate scripts.

In `pal-pad.sav`, walk west to meet Looker. Compare his dialogue with and without `--item key_items:437:1`. In `galactic.sav`, walk north toward Route 204. The assistant should use Piplup against two Galactic grunts. Check that losing lets you try again and winning clears the path. The Habitat List upgrade and Contest accessories are unavailable.

Walk east from `daughter.sav` to trigger the request for help. From `meadow.sav`, walk north to fight the two grunts in succession. The keeper should hand over the Works Key and ten jars of Honey. In `windworks.sav`, fight the door guard and approach the door with and without `--item key_items:438:1`. Use `factory.sav` for the guard’s retreat and `mars.sav` for the fight and family reunion. Check Looker’s return in `investigation.sav`. From `bridge.sav`, the grunts should stop you before the rescue.

In `forest.sav`, walk north to meet Cheryl. Use `forest-grass.sav` to test a wild encounter after reloading, `forest-pair.sav` to check overlapping trainer sight lines, and `forest-east.sav` to check the Soothe Bell and departure.

In Eterna City, walk east in `statue.sav` for the rival encounter and north in `cynthia.sav` for HM01. Check Gardenia’s opening party in `gardenia.sav` and the pending TM86 reward in `forest-badge.sav`. In `cut.sav`, try a tree before and after teaching Cut.

Check Looker in `disguise.sav` and compare the Galactic lobby in `raid.sav` and `rescued.sav`. Use `jupiter.sav` for the commander battle and `bicycle.sav` for the Cycle Shop. Walk south in `cycling.sav` and north in `cycling-south.sav` to test the bicycle restriction. In `aide.sav`, speak to the aide with fewer than 35 species seen and again after reaching 35.

Walk east from `route207.sav` to choose a hand and from `coronet.sav` to meet Cyrus. To test rematches, walk north one tile in `rematch.sav` and talk to the defeated Youngster with and without `--item key_items:443:1`. This build offers the Vs. Seeker during conversation. The original Bag scan and recharge are unavailable.

Walk east in `hearthome.sav` for Buneary. In `contest.sav`, watch Keira and Mom leave. The outfit and accessory use story flags. Speak to Fantina in `invitation.sav` and check the Gym battle in `fantina.sav`. Use `relic.sav` to test the pending TM65 reward. Walk east in `route209.sav` to challenge Barry. These saves isolate each scene and do not verify the route between scenes.

In `fisherman.sav`, face south and accept the rod. Vol. III uses its single working Super Rod and the Reforged Super Rod encounter table. Walk north from `solaceon.sav` for Barry and from `psyduck.sav` for the roadblock. Check the gifts in `roost.sav` and `payback.sav`. For the two levels of Route 215, walk east from `underpass.sav` and south from `bridge-deck.sav`. The lower road must pass beneath the bridge without snapping the player onto the deck.

In Veilstone, walk east in `warehouse.sav` before the Cobble Badge and north in `wake.sav` to meet Crasher Wake. Compare `maylene.sav` with the pending Drain Punch reward in `cobble.sav`. After the Gym, use `pokedex.sav` for the request for help and `tag.sav` for the battle. Walk north one tile and talk to the assistant. In `storage.sav`, check Looker’s explanation and the locked inner door. Check the HM02 pickup separately in `fly.sav` and the Sinnoh Town Map / Fly screen. Use `snowpoint-regis.sav`, `iron-diancie.sav`, and `sendoff-enamorus.sav` for the post-Cynthia Regieleki/Regidrago, Diancie, and Enamorus shrines.

Walk north in `pastoria.sav` to challenge Barry. Enter Wake’s Gym from `water.sav`. Step left in `drain.sav`, `raise.sav` and `lower.sav` to test the orange, blue and green switches respectively. Check that the water and collision change together and that the player can walk away. The room reloads at each change instead of animating the water rise. Talk to Wake in `fill.sav` at high water and compare his battle background with `fen.sav` at the initial level.

Start `warning.sav` for Barry and Wake outside the Gym. Walk east after their departure. At the Great Marsh, walk north in `marsh.sav`. Follow the grunt east in `east.sav`, `gatehouse.sav` and `beach.sav`. Check Looker in `hotel.sav`, the next sighting in `valor.sav` and the battle in `bomb.sav`. Talk to Cynthia in `medicine.sav` to retry the SecretPotion handoff. In `cure.sav`, use `--item key_items:464:1` to test using the medicine and receiving the Old Charm. Without it the Psyduck should stay put.

Walk north in `celestic.sav` to hear the elder’s warning. In `spaceman.sav`, give the player the Old Charm with `--item key_items:439:1` and challenge the grunt. Inspect the painting in `painting.sav` for Cyrus or `surf.sav` for the pending HM03 reward. Use `library.sav` to meet Cynthia outside. Compare `shore-before.sav` and `shore.sav` with `--party-slot '0:species=395:moves=57,33,0,0'` to check Surf clearance on Route 218. To check the untaught HM path, use `--item tms:422:1 --party-slot '0:species=395:moves=33,0,0,0'`. Press A facing north, return south to the dock and walk east. Check the battle scenery on the water separately from encounters on land.

In Canalave, walk west in `upgrade.sav` and `canalave.sav` for the gate and bridge. Start the Gym in `steel.sav`. In `lift.sav`, step north onto the lift, step south off it and back north to return. In `rail.sav`, step east onto the rail, then east off the pad and west to return. Check that the pad stays under the player on arrival and the far end is empty. Use `byron.sav` for the leader and `invite.sav` for Barry outside the Gym.

Talk to the sailor in `ferry.sav` and Riley in `riley.sav`. Use `meeting.sav` for the third-floor library scene and `tremor.sav` for the conversation outside.

At the lakes, compare the north exit of `quiet.sav` with both lanes in `rescue.sav` and `rescue2.sav`. Only the latter should start Rowan’s warning. Check the drained lake in `drained.sav` and the commander battles in `saturn.sav` and `marslake.sav`.

Walk north in `blizzard.sav` and `cliff.sav` for Maylene and Barry. In `ice.sav`, slide east down the slope. All five snowballs across the lane should disappear and stay gone when you slide back. Start at the Gym entrance in `snowpoint.sav` or face Candice in `candice.sav`. In `climb.sav`, face north and press A with and without `--item tms:1178:1`. Walk north in `summit.sav` to enter Lake Acuity.

Use `storagekey.sav` for the Veilstone grunt and `unlock.sav` for Looker at the warehouse. In `galactickey.sav`, check the two door halves with and without `--item key_items:440:1`. Walk north in `speech.sav` and `boss.sav`. Use `labraid.sav` for Saturn and `button.sav` for the release switch.

On Mt. Coronet, check `coronetclimb.sav` facing north and `sideclimb.sav` facing east with `--item tms:1178:1`. Walk west in `mural.sav` for Looker. On Spear Pillar walk north in `guards.sav` with two healthy Pokémon, then check Barry’s tag battle in `commanders.sav`. Compare Cynthia’s introduction in `rift.sav` with her repeat invitation in `portal.sav`. In `gap.sav`, face south and press A to cross to the first elevator.

Use `grass.sav` to walk east into Route 201 grass. On Route 202, `trainer.sav` starts one tile west of the first Youngster’s line of sight. Use `--keys "wait:90,shot:path,RIGHT:16,wait:175,shot:approach,wait:150,shot:intro"` to trigger the challenge without pressing A. After winning, crossing his sight line again should leave the player free to move. The first opposing Pokémon should be a level-6 Starly. The trainer uses the Reforged party across all three difficulties.

For the optional [Griseous Platinum](https://github.com/logdog2325/AdamantDiamond-LustrousPearl) story audit, run `python3 tools/port/bootstrap.py --source griseous-platinum --shallow` and then `python3 -m tools.vol3.sinnoh_flow` after staging. The audit reads the pinned world and story files with Git and writes `build/sinnoh/region/story-checkpoints.json`. It checks static destinations and mapped scene hooks. An actor or trigger at the expected position does not prove its story conditions or outcome. Use replays to verify those.

The importer applies the Reforged matrix redirects before checking materials. It borrows from banks of the same kind when all copies agree after offset normalization. For terrain it also checks the area’s paired prop bank for a complete match. The importer records donor banks and unresolved materials in `build/sinnoh/maps.zip` under `manifest.json`. Check `narc_stats.sinnoh_debug` in `build/sinnoh/region/pak/vol3_pak_manifest.json` for disabled warps, the count of compiled conversations, and reasons for skipped objects.

### Parallel Battle Lab (`tools/nds/battle_lab.py`)

For deterministic move, ability, item, and damage-interaction verification directly against live `BattleMon` + `OV 167` RAM across CPU cores:

```sh
make test-battles BATTLE_FLAGS="--workers 8"
```

## Hard testing rules

- **Zero GUI windows, zero focus stealing, zero host input.** Never launch GUI `melonDS.app` or use `osascript`, `CGEvent`, or `screencapture`.
- **Never mutate live saves.** Azahar replays always run inside per-run temporary XDG sandboxes; melonDS runs copy saves into per-PID temp directories.
- **Inspect contact sheets visually.** Whenever a change affects UI, sprites, dialogue, or widescreen rendering, open `sheet.png` (and both `nds_sheet.png` + `3ds_sheet.png` for parity) with `read_file` before claiming it works.
