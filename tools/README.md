# Tooling (`tools/`)

- **Root shared entrypoints:**
  - `workspace.py` — Unified worktree cache, ROM, local-patch, save-collection, and libretro discovery.
  - `doctor.py` — Unified NDS + 3DS + Web environment health check (`make doctor`).
  - `testbed.py` — Unified NDS + 3DS headless testbed core & CLI (`make test-nds`, `make test-3ds`, `make test-parity`).
  - `release_cia.py` — Clean-room public website delta builder (`make release-web` / `make release-web-local`, refuses local 3D BGs).
- **[`tools/nds/`](nds/):** NDS Layer 1 patcher, feature registry, ROM verifier, handoff contract emitter, headless libretro melonDS runner/harness, and Battle Lab.
- **[`tools/vol2/`](vol2/):** Layer 2 Vol. II ROM builder, 23-Law doctrine validator, balance/progression/item/design auditors, and documentation generator/verifier.
- **[`tools/vol3/`](vol3/):** Vol. III pak and CIA builders, ROM-free trilogy validator (`make validate-vol3`), Black data extractors and Strategy Guide exporters.
- **[`tools/port/`](port/):** Native New 3DS bootstrap, upstream importer, project preparer, SDK/ELF/CIA builders, 3D Kyurem banner pipeline (`banner3d/`), melonDS reference comparator (`melonref/`), and hidden Azahar replay harness.
- **[`tools/guide/`](guide/):** Strategy Guide builders, 3D DS map renderer, i18n packager, and ROM asset exporters.
- **[`tools/upstream/`](upstream/):** Pinned upstream-imported 3DS scripts (exact `upstream.lock` path; verified by `make import-check`).
