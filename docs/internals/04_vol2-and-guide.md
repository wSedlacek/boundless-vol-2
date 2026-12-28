# Campaign data (Vol. II & III) & Strategy Guide (`web/`)

## Vol. II progression & data specs (`data/vol2/`)

All Vol. II balance, species, learnsets, encounters, trainers, items, marts, and moves live in `data/vol2/*.json` and compile into 30 NitroFS NARCs (`make vol2`).

- **Apply the campaign rules across every region, form, and difficulty.** Keep the shared Normal/Challenge EXP caps (`13→62`, Johto `66→80→87→90`, Red `95`), Poké Center services, and paid tutor model. Treat practice levels as advice; verify changes against the earliest legal cap and story access, including alternate routes, seasons, and starter branches.
- **Run `make validate-vol2` and `make verify-docs` before building.**
- **Never weaken reviewed coverage floors to clear a failure.** Use `make refresh-progression` only for intentional planner changes, and review the generated diff line by line.
- **Keep docs synchronized.** Regenerate player-facing `docs/vol2/` tables via `tools/vol2/generate_vol2_docs.py` when specs change.
- Deep doctrine reference: [`docs/vol2/VOL2_PHILOSOPHY.md`](../vol2/VOL2_PHILOSOPHY.md) and [`docs/guide/DESIGN_PRINCIPLES.md`](../guide/DESIGN_PRINCIPLES.md).

## Vol. III trilogy specs (`data/vol3/`)

Act I has its own encounters, trainers, items and level curve. Acts II and III overlay the finished Vol. II data, so a Vol. II balance change can break a Vol. III rule.

- **Run `make validate-vol3` after editing either `data/vol2/` or `data/vol3/`.** It needs no ROM and also runs in `make ci-3ds`. `make doctrine-vol3` runs Vol. II's own validator over all three acts and needs the ROM. See [the Vol. III doctrine](../vol3/DOCTRINE.md).
- **Keep the C tables in step.** The level curve, statics and relocated ids are mirrored in `compat/boundless-vol3/src/`. The validator and `tests/port/test_vol3_compat.py` compare them.
- **Refresh the guide.** `tools/vol3/export_vol3_guide_data.py` and `tools/vol3/export_teams.py` write the trilogy data bundled in `web/src/lib/`. Do this before validating, because the checks read Act III's rescaled teams from there.
- Overview and build steps: [`docs/vol3/README.md`](../vol3/README.md).

## Strategy Guide & Client-Side Patcher PWA (`web/`)

`web/` is an offline-first Svelte 5 + Vite + Bun PWA (`https://vol2.pokebw.dev/`) serving the interactive Strategy Guide in Vol. II and Vol. III editions, National Pokédex, 3DS LiveSync companion, and 100% client-side VCDIFF patcher.

- **Svelte 5 discipline:** Follow [`web/AGENTS.md`](../../web/AGENTS.md) and the `svelte-code-writer` / `svelte-core-bestpractices` skills. Always run `svelte-autofixer` on edited `.svelte` components and keep Effect services and strict TypeScript clean (no `any`).
- **ROM snapshot decoupling:** CI and GitHub Pages build without any `.nds` ROM by unpacking `data/guide/guide_assets.zip` and `data/guide/rom_ani.bin` via `make guide-pages` (`tools/guide/export_web_data.py --unpack --web web`). Use `make guide` only when regenerating maps/sprites from a locally built Vol. II ROM.
- **Localization:** Any new user-visible copy in `web/src/` must update `web/public/i18n/` and pass `cd web && bun run i18n:test && bun run i18n:check`.
- **Verification:** Run focused tests locally, for example `cd web && bun run test tests/patcher-manifest.test.ts`. CI runs the full checks, tests, builds and browser audits. Use `make test-web` to reproduce the checks, tests and builds locally.
- **Patcher manifest invariants:** `web/tests/patcher-manifest.test.ts` enforces that every release in `web/public/patcher/manifest.json` declares background availability (`has3dBackgrounds: false` for new releases) and uses clean Black 2 (`IREO`) input, and the `boundless-black-2-v1.1.0.xdelta` Stage-1 chain.
