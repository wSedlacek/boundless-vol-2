# GitHub Actions

## Pull requests to main

`ci.yml` reports one **Boundless quality** check for every PR. New commits cancel
older runs on the same PR. Manual runs include the guide regardless of changes.

- Ruff checks Python for syntax errors, undefined names and invalid control flow.
- Clang checks ARM C sources with the project flags. Unit tests exercise the native
  battle policies, extension configuration, tracked JSON and research exports.
- Changes to the guide, its snapshots, export tools, patch manifest, Makefile or
  workflows also run Bun tests and Svelte type checking with the frozen lockfile.

To enforce this check after its first successful PR run, add **Boundless quality**
from GitHub Actions to the required status checks in the existing **Protect main
(solo PR workflow)** ruleset. Keep the job unconditional so every PR gets a result.

Run the same checks locally with Ruff 0.17.7, Clang, Python 3, xdelta3 and Bun 1.4.4.

```sh
ruff check --select E9,F63,F7,F82 tools tests research
make ci-core SHELL=/bin/bash PYTHON=python3 ARM_CC=clang
python3 tools/guide/export_web_data.py --unpack --web web
(cd web && bun install --frozen-lockfile && bun test && bun run check)
```

## Deployment and ROM verification

`pages.yml` builds and deploys the guide on relevant pushes to `main` or manual
dispatch. Keep proprietary ROMs, saves, private extensions and emulator runs local.

## Local Pre-Merge Verification

Run the checks relevant to your PR locally before merging into `main`:

- **Layer 1 (Base Enhanced incl. built-in Nuzlocke):** `make payload && make rom && make verify`
- **Layer 2 (Redux):** `make validate-redux && make redux && make verify-redux && make verify-docs`
- **Fast dev loop (Layer 1 + Layer 2 + handoff):** `make dev`
- **Redux gate tests:** `make test-redux` (or `.venv/bin/pytest tests/test_redux_gates.py`)
- **Strategy Guide Web PWA:** `make guide-pages` (or `cd web && bun run check && bun run build && bun test`)
- **Headless NDS & Battle verification:** `make test-nds` (`tools/nds_harness.py`) and `make test-battles` (`tools/battle_lab.py`)
