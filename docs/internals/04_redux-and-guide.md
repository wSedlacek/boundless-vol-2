# Redux doctrine & Strategy Guide (`web/`)

## Redux progression & data specs (`data/redux/`)

All Layer 2 Redux balance, species, learnsets, encounters, trainers, items, marts, and moves live in `data/redux/*.json` and compile into 29 NitroFS NARCs (`make redux`).

- **Apply the campaign rules across every region, form, and difficulty.** Keep the shared Normal/Challenge EXP caps (`13→62`, Johto `66→80→87→90`, Red `95`), Poké Center services, and paid tutor model. Treat practice levels as advice; verify changes against the earliest legal cap and story access, including alternate routes, seasons, and starter branches.
- **Run `make validate-redux` and `make verify-docs` before building.**
- **Never weaken reviewed coverage floors to clear a failure.** Use `make refresh-progression` only for intentional planner changes, and review the generated diff line by line.
- **Keep docs synchronized.** Regenerate player-facing `docs/redux/` tables via `tools/redux/generate_redux_docs.py` when specs change.
- Deep doctrine reference: [`docs/redux/REDUX_PHILOSOPHY.md`](../redux/REDUX_PHILOSOPHY.md) and [`docs/guide/DESIGN_PRINCIPLES.md`](../guide/DESIGN_PRINCIPLES.md).

## Strategy Guide & Client-Side Patcher PWA (`web/`)

`web/` is an offline-first Svelte 5 + Vite + Bun PWA (`https://boundless.pokebw.dev/`) serving the interactive Strategy Guide, National Pokédex, 3DS LiveSync companion, and 100% client-side VCDIFF patcher.

- **Svelte 5 discipline:** Follow [`web/AGENTS.md`](../../web/AGENTS.md) and the `svelte-code-writer` / `svelte-core-bestpractices` skills. Always run `svelte-autofixer` on edited `.svelte` components and keep Effect services and strict TypeScript clean (no `any`).
- **ROM snapshot decoupling:** CI and GitHub Pages build without any `.nds` ROM by unpacking `data/guide/guide_assets.zip` and `data/guide/rom_ani.bin` via `make guide-pages` (`tools/guide/export_web_data.py --unpack --web web`). Use `make guide` only when regenerating maps/sprites from a locally built Redux ROM.
- **Localization:** Any new user-visible copy in `web/src/` must update `web/public/i18n/` and pass `cd web && bun run i18n:test && bun run i18n:check`.
- **Verification before pushing `web/` edits:** Run `make test-web` (`svelte-check`, TypeScript, oxlint/Effect rules, format check, Bun tests, Vitest, lib + production build).
- **Patcher manifest invariants:** `web/tests/patcher-manifest.test.ts` enforces that every release in `web/public/patcher/manifest.json` uses native 2D backgrounds (`has3dBackgrounds: false`), clean Black 2 (`IREO`) input, and the `boundless-black-2-v1.1.0.xdelta` Stage-1 chain.
