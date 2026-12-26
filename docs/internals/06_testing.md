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

### Parallel Battle Lab (`tools/nds/battle_lab.py`)

For deterministic move, ability, item, and damage-interaction verification directly against live `BattleMon` + `OV 167` RAM across CPU cores:

```sh
make test-battles BATTLE_FLAGS="--workers 8"
```

## Hard testing rules

- **Zero GUI windows, zero focus stealing, zero host input.** Never launch GUI `melonDS.app` or use `osascript`, `CGEvent`, or `screencapture`.
- **Never mutate live saves.** Azahar replays always run inside per-run temporary XDG sandboxes; melonDS runs copy saves into per-PID temp directories.
- **Inspect contact sheets visually.** Whenever a change affects UI, sprites, dialogue, or widescreen rendering, open `sheet.png` (and both `nds_sheet.png` + `3ds_sheet.png` for parity) with `read_file` before claiming it works.
