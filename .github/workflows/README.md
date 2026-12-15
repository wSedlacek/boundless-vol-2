# GitHub Actions Policy

This is a private, solo-maintained repository with **no cloud CI budget beyond GitHub Pages**.

## Active Workflows

- **`pages.yml` (`Deploy Strategy Guide to GitHub Pages`)** — The sole workflow in this repository. It runs **only** on pushes to `main` touching `web/**`, `tools/guide/export_web_data.py`, `docs/redux/guide_assets.zip`, `docs/redux/rom_ani.bin`, or `.github/workflows/pages.yml` (plus manual `workflow_dispatch`), with `concurrency.cancel-in-progress: true`.

## No PR / Push CI Runners

Do **not** add `pull_request` or general `push` CI workflows. Proprietary `.nds` ROMs are also intentionally untracked, so ROM builds and emulator verification must run locally before merging PRs.

## Local Pre-Merge Verification

Run the checks relevant to your PR locally before merging into `main`:

- **Layer 1 (Base Enhanced incl. built-in Nuzlocke):** `make payload && make rom && make verify`
- **Layer 2 (Redux):** `make validate-redux && make redux && make verify-redux && make verify-docs`
- **Fast dev loop (Layer 1 + Layer 2 + handoff):** `make dev`
- **Redux gate tests:** `make test-redux` (or `.venv/bin/pytest tests/test_redux_gates.py`)
- **Strategy Guide Web PWA:** `make guide-pages` (or `cd web && bun run check && bun run build && bun test`)
- **Headless NDS & Battle verification:** `make test-nds` (`tools/nds_harness.py`) and `make test-battles` (`tools/battle_lab.py`)
