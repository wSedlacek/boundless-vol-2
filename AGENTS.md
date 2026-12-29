# Pokémon Unwritten

`pokemon-unwritten` is a unified monorepo for **Pokémon Unwritten** (alongside **Boundless Black 2 Vol. I**), its **native New Nintendo 3DS C port**, and its **offline-first Interactive Strategy Guide & Client-Side Patcher PWA** (`unwritten.pokebw.dev`).

One repository owns the NDS ARM5TE engine payloads and Unwritten base data specs (`nds/`, `data/unwritten/base/`), the shared C policy headers (`shared/`), the native New 3DS port and Boundless compatibility package (`3ds_port/`, `patches/`, `compat/boundless-b2/`), the 3DS-exclusive Unwritten campaign (`compat/unwritten/`, `data/unwritten/`, `tools/unwritten/`), and the Svelte 5 Strategy Guide & browser VCDIFF patcher (`web/`).

## What makes Pokémon Unwritten special?

Players run the same 1 MiB save across Nintendo DS hardware/emulators, native widescreen New Nintendo 3DS hardware, and the web Strategy Guide. Here are the things we never compromise on.

### 1. Clean-room & open at the core

We ship only our own code, patch diffs, data specs, and web assets. Never commit copyrighted ROMs (`.nds`), `.cia`, `.bnr`, `.pak`, `.sav`, `build/`, `roms/`, or private local extensions (`patches/local/`). Public builds and website deltas (`make release`, `make release-web`) always use base battle backgrounds and verified upstream provenance (`upstream.lock`, `patches/nds/manifest.json`).

### 2. Performance & hardware fidelity without compromise

Every surface runs under real hardware constraints: a 4 MB DS memory map and strict 35 KB Vol. I payload slot on NDS, 60 FPS native 400×240 widescreen + stereoscopic 3D + audio/cache budgets on New 3DS, and fast client-side streaming VCDIFF patching and PWA startup on web. Check payload size, frame pacing, cache budgets, and bundle budgets before shipping.

### 3. One save, every device

The 1 MiB `boundless-1m` save layout is shared bit-for-bit across DS hardware/melonDS, native New 3DS (`sdmc:/3ds/pokebw-3ds/boundless-b2/save.sav`), and the Strategy Guide's LiveSync (Direct LAN TLS). Save schema, block checksums, and `B2DEXEXT` footers must never silently drift between surfaces. Unwritten keeps its own 2 MiB save, which extends that layout and exists only on 3DS and web.

### 4. Multi-surface: NDS, New 3DS, and Web

`pokemon-unwritten` ships on **three surfaces**:

- **NDS** (`nds/`, `data/unwritten/base/`): Vol. I ARM5TE payload + overlays and Unwritten data/NARCs, running in 4 MB DS mode.
- **New 3DS** (`3ds_port/`, `patches/`, `compat/`): Native ARM11 resident port built from pinned upstreams + zero-overlap patch stacks, reading Boundless NitroFS/NARCs and executing native C gameplay/AI/UI hooks. Unwritten (`compat/unwritten/`) extends that package and ships here only, as a separate title.
- **Web** (`web/`): Offline-first Svelte 5 + Vite + Bun Strategy Guide, National Pokédex, 3DS LiveSync companion, and 100% client-side VCDIFF patcher.

## Working principles

Prefer simple systems and obvious behavior over clever machinery. Do not preserve legacy build flags, duplicate harnesses, or dead code paths just because they already exist. Understand the hardware or compatibility constraint first, then write the smallest change that makes the right behavior unsurprising across NDS, 3DS, and Web.

Measure twice, cut once. Fight scope creep. Think of these instructions as strong defaults that keep the three surfaces aligned; the developer's explicit preference overrides anything here.

## Terminology

- **you** = the agent reading this file. **we / us / maintainers** = the people building `pokemon-unwritten`. **player** = person playing Boundless Black 2 on DS, 3DS, or using the Strategy Guide.
- Domain terms (Base BB2, Vol. I, Unwritten, `AL[4]`/`AL[6]`/`AL[7]`/`AL[8]`, compat package, resident ELF, `B2DEXEXT`, VCDIFF delta, etc.): [00_glossary.md](docs/internals/00_glossary.md).

## The four ways to hurt yourself

1. **Letting NDS and 3DS drift out of sync.** The native 3DS port reads Boundless NitroFS/NARCs (`a/0/1/1`, Unwritten NARCs, `AL[4]`, `AL[6]`, `AL[8]`, OST) but does **not** execute NDS ARM9 payload code (`AL[7]`). Any engine, battle, AI, level-cap, overworld, save, or UI behavior changed in `nds/` will be missing on 3DS unless ported to `compat/boundless-b2/` (or extracted into `shared/`) in the same change. See [01_nds-3ds-parity.md](docs/internals/01_nds-3ds-parity.md).
2. **Leaking local settings or private assets into tracked files or web deltas.** Never commit `.nds`, `.cia`, `.bnr`, `.pak`, `.sav`, `build/`, `roms/`, `patches/local/`, or private local 3D background code/assets. Never edit tracked `compat/boundless-b2/src/bb2_battle_ext.c` to enable 3D backgrounds—use `LOCAL_3D_BGS=1`, which overlays untracked `patches/local/bb2_battle_bg_3d.c` inside `build/workspaces/`. Public `make release` and `make release-web` must never use `LOCAL_3D_BGS=1` or any local extension.
3. **Touching live player saves or stealing desktop focus.** Never open or mutate `~/Library/Application Support/Azahar/sdmc/.../save.sav`, never launch GUI `melonDS.app`, never inject macOS keyboard/mouse events (`osascript`, `CGEvent`, `screencapture`), and never `pkill -f` by worktree path. Always run emulator tests through `tools/testbed.py` (in-process libretro melonDS DS and isolated hidden XDG Azahar sandboxes).
4. **Editing vendored upstream imports directly.** Never edit `build/upstream/` or hand-edit generated files in `3ds_port/` without updating the tracked patch stack (`patches/port/`, `patches/pokebw2/`, `compat/boundless-b2/patches/`). `make import-check` enforces byte-exact upstream provenance.

## Hit every surface

The most common defect in this repo is a feature or bug fix that lands on NDS and leaves 3DS behind (or vice versa), or changes Unwritten data without updating docs/guide checks. Before calling any feature or fix done, walk this list and fill in the PR's **Surfaces** section:

- **NDS and 3DS parity (mandatory, same PR).** Every gameplay mechanic, battle rule, AI rule, level cap, overworld encounter behavior, save field, or shared UI change ships on **both** NDS (`nds/` + `shared/`) and New 3DS (`compat/boundless-b2/` + `shared/`) in the same PR. A follow-up, "deferred", or "separate PR" is never a reason to skip one platform—only the platform-bound exceptions in [01_nds-3ds-parity.md](docs/internals/01_nds-3ds-parity.md) qualify.
- **Shared C logic (`shared/`).** Pure rules that apply to both NDS ARM5TE and 3DS ARM11 (such as AI strategy policy in `shared/battle_ai_strategy.h`) belong in `shared/`, not duplicated between `nds/payload/` and `compat/boundless-b2/src/`. Before fixing a rule on one side, search the other side and `shared/` for every copy and fix or unify them.
- **Unwritten.** It inherits everything in `compat/boundless-b2/` and the Unwritten base ROM, so a Vol. I change also changes Unwritten. Check Act I, where Black's zones and flags need [translation](docs/internals/03_3ds-port-and-patches.md#non-negotiable-invariants). Confirm the Unwritten ELF passes in CI. Only Unwritten's own campaign content (`compat/unwritten/`, `data/unwritten/`) is exempt from NDS parity.
- **Data vs code boundary.** Pure Unwritten data changes (`data/unwritten/base/*.json` compiled into Unwritten NARCs) flow into 3DS when rebuilding NDS + `make 3ds`, provided no new engine hook is required. Any ARM9/overlay code change in `nds/payload/` or `nds/overlays/` requires the matching native C hook in `compat/boundless-b2/`.
- **1 MiB Save ABI (`boundless-1m`).** Any save struct, offset, flag, or `B2DEXEXT` change stays bit-for-bit identical across NDS (`nds/`), 3DS (`compat/boundless-b2/src/bb2_ext_save.*`, `tools/port/save_factory.py`), and `web/` save parsing. Unwritten's extra slots (`unwritten_save_timeskip.h`) stay in step with `save_factory.py` and `web/`.
- **Options & settings.** New user options work end-to-end across in-game menus, save/`settings.bin` persistence, and `tools/port/settings_registry.py`, with clean default/off states.
- **Campaign doctrine & Strategy Guide (`web/`).** Apply the campaign progression rules across every region, form, and difficulty (`make validate-unwritten-base`, `make validate-unwritten`, `make verify-docs`). Never weaken reviewed coverage floors to clear a failure. Translate new `web/` user-facing copy (`bun run i18n:check`).
- **Website patcher deltas.** Public web releases (`make release-web` / `make release-web-local`) always emit clean NDS + 3DS CIA deltas with base battle backgrounds for Vol. I and refuse local toggles. Unwritten's delta stays local while the patcher lists it as coming soon.
- **Docs & skills.** Check whether the change makes existing guidance inaccurate. Follow [Documentation](#documentation).

## Builds, dev servers, and test data

See [00_development.md](docs/operations/00_development.md) for first-time setup (`make setup`, `make bootstrap`, `make doctor`, `make base-roms`), streamlined builds, NSA wireless installs, and website delta releases. Agent-specific rules:

- **Canonical builds:** Default commands always build the clean public configuration (`make nds`, `make 3ds`, `make 3ds-cia`, `make install-3ds`, and `make 3ds-unwritten`, `make install-3ds-unwritten` for Unwritten). Pass `LOCAL_3D_BGS=1` **only** for local personal NDS/3DS builds with untracked `patches/local/` 3D backgrounds—never for `make release` or `make release-web`.
- **Worktree isolation:** `tools/workspace.py` auto-discovers `roms/`, `build/upstream/`, `build/cia-tools/`, `build/save-collection/`, and `patches/local/` from the main checkout when running inside a linked git worktree. Never copy ROMs into tracked paths or mutate the main checkout's `build/` unexpectedly.
- **Process lifecycle:** Start Vite dev servers (`make web-dev` / `make serve-pages`) and builds from your own shell so they exit with your session. Stop background daemons cleanly when done.
- **Test saves:** Use the shared save collection (`build/save-collection/catalog.json`) via `python3 tools/testbed.py saves ...` and `tools/port/save_factory.py` conditioning. Never mutate base catalog saves in place.

## Verifying

- Before pushing, review the diff for private files and secrets, run `git diff --check`, and test the affected behavior. For prose alone, check the edited text and links. For Python, lint the changed files and run the relevant modules, for example `python3 tools/run_tests.py tests.port.test_save_abi_layout`. Set `BW2_MAX_JOBS=2` to limit workers when sharing the machine.
- CI runs the ROM-free suites, payload links, full web verification and the applicable warning-free 3DS build matrix. Check those results before merge. Use `make check`, `make test-web` or a local release ELF for failure reproduction, offline verification or when the artifact itself is needed. Build the debug targets needed for local replays.
- Run the relevant ROM, campaign, parity and release checks locally. CI has no private game assets.
- For deeper local verification:
  - `make test-3ds-host` (full 3DS host C/Python suite + `.pak` cross-check)
  - `make test-fast` (Unwritten doctrine + fast gates)
  - Unified headless testbed (`tools/testbed.py`): `make test-nds`, `make test-3ds`, `make test-parity`, `make test-battles`.
- Unwritten has no NDS side: build `make 3ds-unwritten-debug` and use `--platform 3ds --target unwritten-debug`.
- Give user-visible gameplay/UI changes a real headless pass on **both** NDS and 3DS via `python3 tools/testbed.py run <scenario> --platform both` (or `adhoc --platform both`), and inspect the resulting `nds_sheet.png` and `3ds_sheet.png` directly with `read_file`.
- Proof of a fix is not automatically a permanent test: commit a new test only when it clears the keep bar in [06_testing.md](docs/internals/06_testing.md).

## Pull requests

- Never open a PR unless the developer explicitly asks you to do so.
- Conventional commit titles in plain language: `fix(parity): guard multi-battle allies from attacking partners`.
- Body: state the problem in a sentence or two, then how you fixed it. Include a **Surfaces** section (NDS, 3DS, Shared C, Web/Guide, Save ABI — see [01_nds-3ds-parity.md](docs/internals/01_nds-3ds-parity.md#the-surfaces-section)) and a **Verification** section listing exact commands run and proof.
- Visual or UI changes need before/after contact sheets uploaded to the PR—never commit PR-only screenshots or binary artifacts.
- One request is one PR. Split only when asked.

## Documentation

Most code changes do not need an internal documentation change. Agents can read the code.

- `docs/internals/` is for architectural decisions, cross-surface invariants, and implementation traps that are hard to discover from the source. Before adding a paragraph, ask what a maintainer would get wrong without it. If reading the source answers the question, leave it out.
- Do not enumerate every feature, constant, offset, or PR summary in `docs/internals/`; anything that can drift will drift. Link to the owning source file instead of copying it.
- A local constraint goes in a short nearby code comment. Use `docs/internals/` when the reasoning crosses boundaries (such as NDS ↔ 3DS parity or the 1 MiB save ABI).
- When a documented decision or constraint changes, rewrite or remove the affected text—do not append a second account.
- `docs/operations/` holds maintainer setup, build, hardware install, and release runbooks.
- `docs/unwritten/reference/` holds generated/player-facing Unwritten reference docs, and `docs/unwritten/` covers the Unwritten trilogy; `docs/nds/` and `docs/3ds/` hold deep legacy/subsystem references.

## Plans and work artifacts

- Do not commit implementation plans, temporary diffs, `.nds`, `.cia`, `.bnr`, `.pak`, `.sav`, or agent scratch files (keep temporary outputs inside ignored `build/` or outside the worktree).

## Where code lives

- `nds/` — NDS Vol. I ARM5TE C payloads (`nds/payload/`), overlays (`nds/overlays/`), headers (`nds/include/`), and linker scripts.
- `shared/` — Platform-neutral C headers/logic compiled by **both** NDS ARM5TE and 3DS ARM11 (put shared game/AI policy here first).
- `compat/boundless-b2/` — Native New 3DS Boundless compatibility package: C implementations (`src/`) and patch stack (`patches/`) mirroring `nds/`.
- `compat/unwritten/` — Unwritten on top of `boundless-b2`: trilogy campaign, Black's Act I and the 2 MiB save.
- `3ds_port/` — Native New 3DS engine & runtime sources (imported from pinned upstreams in `upstream.lock` and patched via `patches/port/` and `patches/pokebw2/`).
- `patches/` — Tracked upstream NDS base patches (`patches/nds/`) and 3DS port/pokebw2 patch stacks (`patches/port/`, `patches/pokebw2/`). Local private extensions live exclusively in gitignored `patches/local/`.
- `data/unwritten/base/`, `data/unwritten/` & `data/guide/` — Unwritten JSON specs (30 NARCs), Unwritten trilogy specs and the packed Strategy Guide snapshot.
- `web/` — Svelte 5 + Vite + Bun Interactive Strategy Guide, LiveSync companion, and client-side VCDIFF patcher PWA (see also [web/AGENTS.md](web/AGENTS.md)).
- `tools/` — Unified build, verification, release, and testbed tooling (`testbed.py`, `release_cia.py`, `workspace.py`, `doctor.py`, `nds/`, `port/`, `unwritten/`, `guide/`).
- `tests/` — Unit/host tests (`tests/nds/`, `tests/port/`, `tests/native/`) and the single unified replay scenario catalog (`tests/replays/scenarios.json`).
- `.agents/skills/` — Project Agent Skills (single source of truth; `.claude/skills`, `.codex/skills`, `.grok/skills` symlink here — validate with `python3 .agents/check-skills.py`).

### Internal docs by area

Read the matching doc before changing code in that area; review enforces them.

| Area                                     | Read first                                                                                                 |
| ---------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| Glossary & shared vocabulary             | [00_glossary.md](docs/internals/00_glossary.md)                                                            |
| **NDS ↔ 3DS parity (read on every edit)** | [01_nds-3ds-parity.md](docs/internals/01_nds-3ds-parity.md)                                                |
| NDS Vol. I payloads & overlays           | [02_nds-architecture.md](docs/internals/02_nds-architecture.md)                                            |
| Native 3DS port, patches & upstream sync | [03_3ds-port-and-patches.md](docs/internals/03_3ds-port-and-patches.md)                                    |
| Pokémon Unwritten campaign data & Web PWA    | [04_unwritten-and-guide.md](docs/internals/04_unwritten-and-guide.md), [web/AGENTS.md](web/AGENTS.md)              |
| 1 MiB Save ABI & public web releases     | [05_save-abi-and-releases.md](docs/internals/05_save-abi-and-releases.md)                                  |
| Unwritten trilogy                         | [docs/unwritten/README.md](docs/unwritten/README.md), [compat/unwritten/README.md](compat/unwritten/README.md) |
| Testing & unified NDS + 3DS testbed      | [06_testing.md](docs/internals/06_testing.md)                                                              |
| Make targets & tool conventions          | [07_scripts-and-targets.md](docs/internals/07_scripts-and-targets.md)                                      |
| Dev setup, builds, NSA & web releases    | [00_development.md](docs/operations/00_development.md)                                                     |

### Skills (when to load)

| Skill | Use when |
| --- | --- |
| `bug-reports` | Pulling or triaging player submissions from the website inbox |
| `build-and-verify` | Building NDS ROMs/xdeltas, `make doctor`, 3DS sync, Unwritten builds |
| `release-pages` | Preparing or publishing a synchronized Strategy Guide and patch release |
| `install-to-3ds` | Packaging/repackaging CIAs, wireless NSA install, pulling 3DS logs/saves |
| `patch-authoring` | Editing or rebasing `patches/port/`, `patches/pokebw2/`, `compat/boundless-b2/patches/`, or `compat/unwritten/patches/` |
| `upstream-sync` | Checking or pulling pinned upstream commits in `upstream.lock` |
| `cross-platform-testing` | Running unified NDS + 3DS parity tests via `tools/testbed.py` |
| `headless-nds-testing` | NDS libretro melonDS DS scenarios, RAM inspection, or `battle_lab.py` |
| `headless-replays` | Hidden Azahar 3DS replays, OTel telemetry, or widescreen routes |
| `unwritten-and-guide` | Editing `data/unwritten/base/*.json` or `data/unwritten/*.json`, doctrine checks, or `web/` companion |
| `bgm-scoring` | Scoring cutscenes, setting zone/battle BGM, or auditing soundtrack usage across Unwritten |
| `strategy-guide-preview` | Starting or visually inspecting the Strategy Guide dev/preview server |
| `svelte-code-writer` / `svelte-core-bestpractices` | Creating, editing, or reviewing `.svelte` or `.svelte.ts` modules |

## Taste

- Shared rules go in `shared/`, never copy-pasted between `nds/` and `compat/boundless-b2/`.
- Keep 3DS patch stacks minimal and zero-overlap; isolate Boundless-specific native code in `compat/boundless-b2/` rather than bloating generic `patches/port/` or `patches/pokebw2/`.
- Fail closed on provenance, checksums, save sizes, and public release purity—never silently fall back to stale or local-tainted artifacts.
- Respect ARM5TE (NDS) and ARM11 (3DS) memory, stack, and frame budgets; avoid heap churn in hot battle/render loops.
- In `web/`, use Svelte 5 runes cleanly, keep types inferred without `any`, and run `svelte-autofixer` on edited components and test the affected behavior.
- Default to no comment. Write one only for a hardware quirk, memory-layout invariant, or cross-surface constraint the code cannot show (1–4 lines).
- If a rule here fights the task in front of you, say so loudly and get a human sign-off before breaking it.
