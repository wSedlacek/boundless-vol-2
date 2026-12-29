# Campaign data (Pokémon Unwritten) & Strategy Guide (`web/`)

## Unwritten base progression & data specs (`data/unwritten/base/`)

All base balance, species, learnsets, encounters, trainers, items, marts, and moves live in `data/unwritten/base/*.json` and compile into 30 NitroFS NARCs (`make unwritten-base`).

- **Apply the campaign rules across every region, form, and difficulty.** Keep the shared Normal/Challenge EXP caps (`13→62`, Johto `66→80→87→90`, Red `95`), Poké Center services, and paid tutor model. Treat practice levels as advice; verify changes against the earliest legal cap and story access, including alternate routes, seasons, and starter branches.
- Run `make rom` before `make validate-unwritten-base`. Build with `make unwritten-base` before `make verify-docs`. See [document checks](../README.md#maintaining-the-references).
- **Never weaken reviewed coverage floors to clear a failure.** Use `make refresh-progression` only for intentional planner changes, and review the generated diff line by line.
- **Keep docs synchronized.** Regenerate player-facing `docs/unwritten/reference/` tables and preparation windows via `make refresh-docs` when specs change.
- Deep doctrine reference: [`docs/unwritten/reference/DESIGN_PHILOSOPHY.md`](../unwritten/reference/DESIGN_PHILOSOPHY.md) and [`docs/guide/DESIGN_PRINCIPLES.md`](../guide/DESIGN_PRINCIPLES.md).

## Unwritten trilogy specs (`data/unwritten/`)

Act I has its own encounters, trainers, items and level curve. Acts II and III overlay the base Unwritten data (`data/unwritten/base/`), so a base balance change can break an Unwritten rule.

- **Run `make validate-unwritten` after editing either `data/unwritten/base/` or `data/unwritten/`.** It needs no ROM and also runs in `make ci-3ds`. `make doctrine-unwritten` runs the base validator over all three acts and needs the ROM. See [the Unwritten doctrine](../unwritten/DOCTRINE.md).
- **Keep the C tables in step.** The level curve, statics and relocated ids are mirrored in `compat/unwritten/src/`. The validator and `tests/port/test_unwritten_compat.py` compare them.
- **Refresh the guide.** `tools/unwritten/export_unwritten_guide_data.py` and `tools/unwritten/export_teams.py` write the trilogy data bundled in `web/src/lib/`. Do this before validating, because the checks read Act III's rescaled teams from there.
- Overview and build steps: [`docs/unwritten/README.md`](../unwritten/README.md).

## Strategy Guide & Client-Side Patcher PWA (`web/`)

`web/` is an offline-first Svelte 5 + Vite + Bun PWA (`https://unwritten.pokebw.dev/`) serving the interactive Pokémon Unwritten Strategy Guide, National Pokédex, 3DS LiveSync companion, and 100% client-side VCDIFF patcher.

- **Svelte 5 discipline:** Follow [`web/AGENTS.md`](../../web/AGENTS.md) and the `svelte-code-writer` / `svelte-core-bestpractices` skills. Always run `svelte-autofixer` on edited `.svelte` components and keep Effect services and strict TypeScript clean (no `any`).
- **ROM snapshot decoupling:** CI and GitHub Pages build without any `.nds` ROM by unpacking `data/guide/guide_assets.zip` and `data/guide/rom_ani.bin` via `make guide-pages` (`tools/guide/export_web_data.py --unpack --web web`). Use `make guide` only when regenerating maps/sprites from a locally built Unwritten base ROM.
- **Localization:** Any new user-visible copy in `web/src/` must update `web/public/i18n/` and pass `cd web && bun run i18n:test && bun run i18n:check`.
- **Verification:** Run focused tests locally, for example `cd web && bun run test tests/patcher-manifest.test.ts`. CI runs the full checks, tests, builds and browser audits. Use `make test-web` to reproduce the checks, tests and builds locally.
- **Patcher manifest invariants:** `web/tests/patcher-manifest.test.ts` uses a fixture on clean checkouts. Release CI restores `web/public/patcher/manifest.json` from the tagged archive first so the test checks that each published entry uses clean Black 2 (`IREO`) input and the `boundless-black-2-v1.1.0.xdelta` Stage-1 chain.
