# Tooling (`tools/`)

- **Root shared entrypoints:**
  - `workspace.py` — Unified worktree cache, ROM, save-collection, and libretro discovery.
  - `doctor.py` — Unified NDS + 3DS + Web environment health check (`make doctor`).
  - `parity_test.py` — Side-by-side headless NDS + 3DS parity runner (`make test-parity`).
  - `release_cia.py` — Unified NDS + 3DS CIA + client-side web VCDIFF release packager.
- **[`tools/nds/`](nds/):** NDS Layer 1 patcher, feature registry, ROM verifier, handoff contract emitter, headless libretro melonDS runner/harness, and Battle Lab.
- **[`tools/redux/`](redux/):** Layer 2 Redux ROM builder, 25-Law doctrine validator, balance/progression/item/design auditors, and documentation generator/verifier.
- **[`tools/port/`](port/):** Native New 3DS bootstrap, upstream importer, project preparer, SDK/ELF/CIA builders, 3D Kyurem banner pipeline (`banner3d/`), melonDS reference comparator (`melonref/`), and hidden Azahar replay harness.
- **[`tools/guide/`](guide/):** Strategy Guide builders, 3D DS map renderer, i18n packager, and ROM asset exporters.
- **[`tools/upstream/`](upstream/):** Pinned upstream-imported 3DS scripts (exact `upstream.lock` path; verified by `make import-check`).
