# GitHub Actions

Actions are pinned to release commits. Dependabot groups GitHub Actions updates into one weekly PR when updates are available.

## Pull requests to main

**Boundless quality** requires three parallel jobs to pass. One runs NDS checks, static
checks and localization unit tests. Another runs the web tests. The third builds
the decoder and guide, checks translations and runs browser audits. **3DS quality** runs independently. CI and Pages
skip the base xdelta and submodules. New commits cancel older runs on the same
PR. The same checks run on pushes to main, merge queue entries and manual runs.

- Ruff checks Python for syntax errors, undefined names and invalid control flow.
- Clang checks ARM C sources with the project flags. Unit tests exercise the native
  battle policies, extension configuration, tracked JSON and research exports.
- Every run unpacks the guide and checks [localization](../../web/i18n/README.md)
  across the app and guide. The tests use mocked translation providers and need no API keys.
- Every run checks application, test and Svelte types, formatting and lint diagnostics.
  Node runs the custom rule tests. Bun and Vite+ run the guide suite. Both the
  decoder and guide builds must complete without warnings. CI also checks
  Progress Tracker contrast in both themes and navigation across routes.

CI and Pages use proto to install Python, Node.js and Bun from the root [tool pins](../../.prototools). Local checks also need Ruff 0.17.7, Clang and xdelta3.

```sh
proto install
ruff check --select E9,F63,F7,F82 tools tests research
make ci-nds SHELL=/bin/bash PYTHON=python3 ARM_CC=clang
make ci-3ds SHELL=/bin/bash
python3 tools/guide/export_web_data.py --unpack --web web
(cd web && bun install --frozen-lockfile && bun run i18n:test && bun run i18n:check && bun run verify)
make audit-contrast
```

## Deployment and ROM verification

`pages.yml` builds and deploys the guide on relevant pushes to `main` or manual
dispatch. Keep proprietary ROMs, saves, private extensions and emulator runs local.

## Local Pre-Merge Verification

Run the checks relevant to your PR locally before merging into `main`:

- **Layer 1 (Vol. I incl. built-in Nuzlocke):** `make payload && make rom && make verify`
- **Layer 2 (Vol. II):** `make validate-vol2 && make vol2 && make verify-vol2 && make verify-docs`
- **Fast dev loop (Layer 1 + Layer 2 + handoff):** `make dev`
- **Vol. II gate tests:** `make test-vol2` (or `.venv/bin/pytest tests/test_vol2_gates.py`)
- **Strategy Guide Web PWA:** `make guide-pages` (or `cd web && bun run verify`)
- **Headless NDS & Battle verification:** `make test-nds` (`tools/nds_harness.py`) and `make test-battles` (`tools/battle_lab.py`)
