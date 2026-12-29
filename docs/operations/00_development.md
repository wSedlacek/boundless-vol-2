# Development

## First checkout

Guide development and ROM-free CI can skip submodules. For a fresh checkout, follow the [quick start](../../README.md#quick-start) or run this in a new worktree.

```sh
git submodule update --init --jobs 3 --depth 1 --filter=blob:none
```

The shallow setting in `.gitmodules` covers the initial clone. When the pinned commit is behind the branch tip, Git can fetch its entire history in a second request. Explicit `--depth 1` limits that request too. The blob filter skips the tip’s files when only the pin is needed. For full offline history on first initialization, replace both `--depth 1` and `--filter=blob:none` with `--no-recommend-shallow`. `make update-upstream` fetches missing history before merging.

### Speed up repeated worktree creation

Once all three patches are checked out at their pins, run `tools/cache_patch_submodules.sh --install` from the repository root. It caches one snapshot per pin under the common Git directory and installs a repository-local `post-checkout` hook. It refuses to replace a different hook.

New linked worktrees that run the hook check out matching pins locally, even for guide work. Existing checkouts and branch switches are untouched. Uncached pins use the normal submodule command above. Rerun the installer after initializing new pins. To disable caching, remove the installed `hooks/post-checkout` copy and `patch-cache/` under `git rev-parse --git-common-dir`. Existing worktrees keep their own objects.

### Install the toolchain

Install [proto](https://moonrepo.dev/proto) (for the pinned Python, `uv`, Node.js, and Bun versions in `.prototools`), LLVM (`clang`, `ld.lld`, `llvm-objcopy`, `llvm-nm`), `xdelta3`, and devkitPro/devkitARM (for native 3DS builds). From the repository root:

```sh
proto install       # install pinned Python, uv, Node.js, and Bun from .prototools
make setup          # create .venv with the Python dependencies
make bootstrap      # clone pinned 3DS upstreams into build/upstream/ (optional if NDS-only)
make doctor         # verify toolchains, base ROMs, libretro core, and handoff state
```

Place your clean `Pokémon Black 2 (USA, Europe).nds` under `roms/` (or set `BLACK2_ROM`), then generate the untracked intermediate base ROM:

```sh
make base-roms      # patches clean Black 2 + patches/nds/upstream/boundless-black-2-v1.1.0.xdelta -> roms/boundless_black2.nds
```

Unwritten and the Hilbert/Hilda assets also need a clean `Pokémon Black (USA, Europe).nds` in `roms/`.

When working in a linked git worktree, `tools/workspace.py` automatically discovers `roms/`, `build/upstream/`, `build/cia-tools/`, `build/save-collection/`, and `patches/local/` from the main checkout—do not duplicate ROMs into the worktree.

## Settled T3 Code worktrees

In **Settings → Projects → Actions**, import **Clean settled worktree builds** from
`t3.json` once for this project. T3 runs the action on manual and automatic
settlement in linked worktrees. Stop any builds or dev servers before settling.
From the worktree root, preview the same cleanup with
`python3 tools/clean_worktree.py --dry-run`.

On macOS, the same action asks hidden and background Azahar replays launched
by T3 agents in this worktree to quit once their threads settle. After three
seconds it force-closes any verified survivors. The action needs the T3 CLI
and Xcode command line tools. It skips visible, manual and older untagged
instances, and leaves sessions alone if it cannot verify ownership or settlement.
The dry run lists only replays whose threads have already settled.

The action removes generated NDS and 3DS builds, staging directories, relay
builds, web bundles and `web/node_modules`. Keep personal files outside those
directories. It leaves the checkout, `roms/`, `patches/local/`, `output/`,
shared tools, upstream imports, save collections and replays in place.
When resuming, run `(cd web && bun install --frozen-lockfile)` for guide work
and rebuild the native targets you need. The main checkout refuses cleanup.

## Daily builds (NDS & New 3DS)

Default targets always build the clean public configuration (base battle backgrounds, resident 3DS runtime, animated 3D Kyurem banner, 60 FPS HD intro FMVs, and pre-xBRZ `texcache.bin`):

```sh
make nds            # Vol. I + Unwritten base ROM + verify + build/handoff.json
make 3ds            # End-to-end NDS -> incremental 3DS resident ELF -> 3DS CIA
make 3ds-cia        # Incremental 3DS resident ELF + smart CIA sync/repackage (~4s if RomFS unchanged)
make 3ds-elf        # Incremental Boundless Black 2 3DS resident ELF only
make 3ds-debug      # Debug 3DS resident ELF (enables replay scripts, shots, OTel telemetry)
make install-3ds    # Build 3DS CIA + wireless install via NSA (default NSA_HOST=10.0.0.46:8080)
```

`make 3ds`, `make 3ds-cia`, `make 3ds-status`, and `make install-3ds` target Boundless Black 2 Vol. I. Add `LOCAL_3D_BGS=1` for enhanced backgrounds. Each combination has a separate directory under `build/cia-variants/`. For Pokémon Unwritten, use the `make 3ds-unwritten*` targets below (separate HOME Menu title ID and 2 MiB save path).

Unwritten is a separate title with its own save, so it installs beside Vol. I or II:

```sh
make 3ds-unwritten         # NDS -> dual-era pak -> resident ELF -> CIA
make 3ds-unwritten-cia     # pak, ELF and CIA from the current Unwritten base ROM
make 3ds-unwritten-elf     # ELF only
make 3ds-unwritten-debug   # debug ELF for the testbed
make install-3ds-unwritten # build + wireless install
```

### Unwritten regional inputs

Local Unwritten packages require Platinum Reforged v0.8.2-beta for Sinnoh and its [battle backgrounds](../unwritten/reforged-battle-backgrounds.md). Place the ROM in `roms/` or pass its path as shown below. This applies with either setting of `LOCAL_3D_BGS`. The build checks the ROM against `upstream.lock`, imports the region and verifies the staged data before packaging. For the story checks, run `python3 tools/port/bootstrap.py --source griseous-platinum --shallow` once. See [all regional inputs](../unwritten/README.md#building) for Heartfelt Gold and the Johto maps.

```sh
make 3ds-unwritten-cia SINNOH_ROM="/path/to/Platinum Reforged (v0.8.2-beta).nds"
```

The CIA goes to `build/cia-variants/unwritten/unwritten.cia`. All regions share one installation and one Unwritten save. Enter through the Sinjoh Ruins in Act III. Defeat or catch Giratina and use the portal at Spear Pillar to return. Public patch builds do not import Sinnoh.

### Local-only enhanced 3D battle backgrounds (`LOCAL_3D_BGS=1`)

Keep the private extension together in the gitignored `patches/local/` directory of the worktree or main checkout. The NDS build needs both `battle_bg_3d_nds.py` and `battle_bg_3d_nds.c` alongside the archive merger `battle_bg_3d_ext.py` and shared scene rules in `bb2_battle_bg_3d.c`. Pass `LOCAL_3D_BGS=1` for personal builds.

```sh
make nds LOCAL_3D_BGS=1
make 3ds LOCAL_3D_BGS=1
make install-3ds LOCAL_3D_BGS=1
make install-3ds-unwritten LOCAL_3D_BGS=1
```

`LOCAL_3D_BGS=1` overlays `patches/local/bb2_battle_bg_3d.c` inside `build/workspaces/` without ever modifying tracked `compat/boundless-b2/src/bb2_battle_ext.c`, writes NDS outputs to `build/nds/*_3d.nds`, and never touches public `build/handoff.json`.

## Wireless 3DS install, logs, and saves (NSA)

Open **NSA (Network SD Access)** on the 3DS (default `10.0.0.46:8080`, override with `NSA_HOST=<ip>:8080`):

```sh
python3 .agents/skills/install-to-3ds/scripts/nsa_tool.py info --host 10.0.0.46:8080
make install-3ds LOCAL_3D_BGS=1
python3 .agents/skills/install-to-3ds/scripts/nsa_tool.py pull \
  /3ds/pokebw-3ds/boundless-b2/log.txt build/logs/3ds-log.txt --host 10.0.0.46:8080
python3 tools/testbed.py saves pull-nsa --id <slug> --host 10.0.0.46:8080 --save-dir boundless-b2
```

Keep the 3DS awake on NSA while installing (~4–6 min for ~575 MB CIAs). Game data lives at `/3ds/pokebw-3ds/boundless-b2/`, or `unwritten/` for Unwritten.

## Strategy Guide & Patcher PWA (`web/`)

```sh
make web-dev        # unpack committed snapshot if missing + Vite HMR dev server
make serve-pages    # unpack + production build + vite preview (http://127.0.0.1:4173)
make guide          # regenerate ROM-derived maps/sprites/extras from built Unwritten base ROM + build web/
make test-web       # svelte-check, TypeScript, lint, format, Bun/Vitest tests, lib + prod build
```

## Public releases and website deltas

### Publish the guide and browser patches together

Ordinary merges and manual CI runs test the guide without publishing it. To release, start from a clean branch based on current `main` on a machine with the ROMs and both build toolchains. Commit all source changes first, including any regenerated guide snapshot under `data/guide/`.

```sh
make release-pages
git add -A -- .github/pages-release.json web/public/patcher/manifest.json web/public/patcher/standard
git diff --cached --stat
git commit -m "chore(release): publish the guide and browser patches together"
```

Review the release commit and merge it to `main`. Keep it last on the branch. CI builds the guide from the committed snapshot, checks the release against the merged source and verifies every patch in `web/dist`. Once all four checks pass, Pages publishes that single artifact. A failed check leaves the live site unchanged. Retry transient failures by rerunning the original push workflow.

The generated `.github/pages-release.json` records hashes of the patch manifest and of every tracked file that can reach a patch. A squash merge preserves the source hash. Changes limited to the paths in `NOT_PATCH_INPUTS` in [`tools/pages_release.py`](../../tools/pages_release.py), such as `docs/`, `tests/` and most of `web/`, leave a finished release valid. The JSON in `web/src/lib/` still counts, because Unwritten is built from it. If any other change lands first, update the branch and rerun `make release-pages` from a clean checkout. Never edit the receipt by hand. The build runs the `make release` steps locally, side by side with the CIA builds and website patches. Desktop xdeltas stay under `build/release/`. Pages serves the browser-compatible xdelta3 patches. Keep ROMs, CIAs and private build inputs local.

The patcher bundles Vol. I NDS and CIA deltas under `web/public/patcher/standard/`. Each filename is the SHA-256 of the compressed chunk. These files are fetched only when patching. Every full web release rebuilds the public Vol. I patches from the same NDS handoff.

Unwritten is exclusive to New 3DS. Full web releases also require clean Pokémon Black (USA, Europe) in `roms/` for the dual-era build. The release tool builds and verifies the Unwritten CIA delta locally using the stage-one Boundless Black 2 ROM followed by clean Black as its source. The delta stays under `build/release/unwritten/`. While the patcher shows “Coming soon”, only its SHA-256 goes in the release receipt. CI checks for that record and rejects Unwritten in the public bundle. It cannot independently verify private bytes.

### Desktop, CDN and preview builds

These commands do not trigger Pages deployment. Public releases **never** use local settings (`LOCAL_3D_BGS=1`, `BOUNDLESS_LOCAL_EXTENSION`, `BOUNDLESS_LOCAL_3D_BGS`, `LOCAL_FEATURES_MK`). Both `Makefile` and `tools/release_cia.py` refuse active local env vars, sanitize subprocess environments, build in isolated public staging directories (`build/release/cia-stage/`), and verify base background NARC counts (`a/0/1/1` = 593 files, `a/1/5/1` = 3 files, `a/1/5/1[0]` = 968 bytes) and clean ELF provenance (`local_3d_bgs == false`) before emitting deltas:

```sh
# Public NDS ROM + round-trip-verified desktop .xdelta patches + handoff.json
make release

# Rebuild, round-trip verify, and replace all four public website deltas (New 3DS .cia + NDS .nds)
# and update web/public/patcher/manifest.json:
make release-web BASE_URL=https://your-cdn.example.com

# Same + cleanly replace web/public/patcher/releases/<ver>/ for local `make serve-pages` preview:
make release-web-local && make serve-pages
```

## Checks before publication

Review the [creator permissions](../../PERMISSIONS.md) and [release checklist](licensing-review.md).
Distribute `licenses.txt` alongside the desktop xdeltas and sync it with the
website chunks. Production Guide builds also generate `web/dist/licenses.txt`
and link it from Credits. Keep the full dependency inventory in the build output.

Build from a clean, committed revision. The notice generator links to that Git
revision using the GitHub Actions repository or the local project default.
Set `BOUNDLESS_SOURCE_URL` to a public, revision-specific source location when
using a separate mirror. The value is published verbatim. Never include a token.
Verify access while signed out, including pinned dependencies, editable source
and build scripts. If the repository is private or incomplete, arrange matching
source delivery before distributing GPL-covered binaries. Generating a notice
does not publish source or clear third-party material.

## Checks

- `make import-check` — verify byte-exact 3DS upstream imports against `upstream.lock`.
- `make ci-nds` — ARM5TE syntax check + ROM-free NDS/Unwritten base unit tests.
- `make validate-unwritten-base` / `make validate-unwritten` — ROM-free campaign data rules.
- `make ci-3ds` — fast 3DS host tests + unified testbed + Unwritten checks + release safety + CIA recipe validation.
- `make test-3ds-host` — full 3DS host C/Python test suite + `.pak` cross-check.
- `make test-nds` / `make test-3ds` / `make test-parity` — unified headless testbed (`tools/testbed.py`).
- `make test-battles` — parallel live-RAM Battle Lab (`tools/nds/battle_lab.py`).
- `make test-web` — full Strategy Guide & patcher verification.
