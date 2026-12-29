# Strategy guide web project

The guide covers Vol. I and II features and has full walkthrough editions for Vol. II and Unwritten. The patcher offers Vol. I and II and lists Unwritten as coming soon.

Use [proto](https://moonrepo.dev/proto) to install the same Python, Node.js and Bun versions used by CI and Pages. Bun manages dependencies and runs the local Vite+ CLI.

Run `make guide-data` from the repository root before using Bun directly. It verifies existing files and repairs missing or changed outputs. The web Make targets run this step automatically.

```sh
proto install
make guide-data
cd web
bun install --frozen-lockfile
bun run dev
```

Use `bun add` and `bun remove` for dependency changes. Commit `bun.lockb` with the manifest.

## Checks and builds

- `bun run verify` runs the same checks, tests and production builds as CI and Pages. Use Node 24 and install xdelta3 for the decoder tests.
- `bun run check` checks the application, Svelte components, tests, build configuration and tooling. It also enforces formatting and zero lint diagnostics. Use `bun run fmt` to format sources.
- `bun run test` runs Vitest. `bun run test:bun` runs the same suite with Bun for a faster local check. CI runs Vitest only. `bun run test:rules` runs custom lint rule tests with Node (upstream `oxlint/plugins-dev` `RuleTester` throws on Bun).
- `bun run build` writes the app to `dist/`. `bun run build:lib` produces the decoder and declarations in `dist-lib/`. Both commands fail on build warnings. For a separate plugin timing report, run `GUIDE_PROFILE_BUILD=1 bun run vp build`.
- `bun run staged` checks staged web source files on demand. It does not install a repository-wide Git hook.
- `bun run vp --help` lists the local CLI commands. Localization has its own [review and verification process](i18n/README.md).

## Lint policy

Oxlint extends `@cloudflare/oxlint-config/vite-plus` and Effect (`strict` and `maintainers`) presets alongside vendored `anti-slop` and curated `t3code` rules, with every enabled rule enforced as an error (`denyWarnings: true`, `maxWarnings: 0`, and `reportUnusedDisableDirectives: 'error'`). Category-wide defaults stay off, project-specific overrides live in `vite.config.ts`, and `tools/oxlint/lint-debt.json` tracks the staged burn-down of temporarily disabled rules as legacy buckets are cleared.

Use `bun run lint` for the full report or pass a path, e.g. `bun run lint src/lib/assets.ts`. `bun run lint:budget` enforces zero diagnostics during `bun run check`. Review changes from `bun run lint:fix` before committing. Any warning or error fails verification.

## Routing

Navigation uses [sv-router](https://sv-router.dev/) file-based routes under `src/routes/`. Each appendix (`/ref/...`) and companion tool (`/tools/...`) is its own route file; the root `layout.svelte` keeps walkthrough/Pokédex/profile panes mounted. `bun install` runs `sv-router` to regenerate `.router/` (gitignored). Import `navigate` / `p` / `route` from `sv-router/generated`. Cross-page moves use [View Transitions](https://sv-router.dev/guide/file-based/view-transitions) (`viewTransition: true` / `data-view-transition`), with CSS on `.page-shell` and a reduced-motion kill switch.

## Effect and Svelte

The guide stays a static PWA. [Svelte Effect Runtime](https://github.com/artisanstreet/svelte-effect-runtime) manages component work through `EffectTask.svelte`. Pass a stable, error-handled `Effect<void>` as its task. Use a derived task for changing inputs such as a map region. Replacing the task or removing the component interrupts its fiber. Keep synchronous calculations and rendering in ordinary TypeScript and Svelte.

The adapter uses SER's top-level `yield*`. The Vite plugin compiles it, and the Svelte check and localization scanner use the same transform. Standalone Oxlint and Oxfmt cannot parse that syntax, so the adapter alone is excluded. The programs and their call sites remain checked.

- Compose the lazy `loadCore`, `loadDex` and related programs directly in a view. Use `asLoader` only where an existing browser or guide callback requires a Promise. Keep optional failures local to the feature that can recover.
- `src/lib/guide-query.ts` owns each shared request as an Effect fiber. Interrupting a view detaches its waiter. Cancelling a query interrupts the underlying transport. Validate incoming chapter data before caching and install shared registries once per dataset.
- `src/lib/requests.ts` keeps the request deadline active through body consumption. LiveSync bypasses the cache and never retries writes. Supply `HttpTransport` with `Effect.provideService` to test a program in isolation.
- `src/lib/patch-stream.ts` reads parts in order at the consumer’s pace. A checksum failure stops the stream before the next part opens. The patch worker acknowledges cancellation after cleaning up partial output.
- `src/lib/save-vault.ts` scopes each database connection to one transaction. Queue IndexedDB requests synchronously and report success only after commit. In tests, supply `VaultStorage` or `PatchWorker` to isolate browser services.
- The app owns PWA listeners, while search, map, Pokédex, reference, profile and patcher tasks follow their views. The legacy engines own their modal waits and save polling. Avoid starting a second poll while an import is still active.

## Guide UI

Open `/library.html` on the development server to browse live pages at phone, tablet and desktop widths, try interactive examples, and search component and renderer sources. The library is excluded from the production PWA. Run `python3 tools/guide/component_inventory.py` from the repository root to refresh `build/components.md`. Review the reported matches before extracting a component. Shared styling and intentional reuse also appear in the report.

Start with `src/lib/components/layout` for page controls and `src/lib/components/guide` for game content. For decorative control icons, pass literal Iconify classes to `UiIcon`, for example `icon-[lucide--search] size-4`. Tailwind embeds the local Lucide masks at build time. Keep decorative icons hidden from assistive technology and label the button itself. The generated guide and game-specific artwork retain their sprite references.

The development entry retires old guide service workers before loading the application. Test offline behavior against a production preview, where the service worker is enabled.

Use the local shadcn-svelte Nova components in `src/lib/components/ui` for new controls. Run `bunx shadcn-svelte@latest add <component>` from this directory and review the diff before accepting changes to existing variants. The light and dark palettes come from the guide’s Tailwind theme. Keep utility classes close to the component and use semantic foreground, card, popover, border and ring colors.

Profile tools share reactive controls with the save and calculator engines through `profile-controls.svelte.ts`. Use NativeSelect when the engine populates options by ID and Select when Svelte owns the options. Generated walkthrough fragments, the atlas canvas and dynamically assembled detail views keep their own DOM lifecycles. The Tailwind plugin applies shared button and badge variants to their standard controls.

After a production build, run `bun scripts/layout-audit.ts <preview-url>` against a local preview to check navigation, maps, search, touch controls and profile flows.

### Act I gifts and trades

After changing `data/unwritten/bw1_gifts.json` or the shared gift and trade renderers, run `PYTHONPATH=. .venv/bin/python tools/guide/build_full_guide.py --bw1-gifts` from the repository root. This reads the local Black ROM and built Vol. I and II ROMs and regenerates `web/src/lib/unwritten-gifts.json`. Regular web builds use the checked-in cards. The Nuvema starter selection uses the Aspertia chapter card directly, with separate progress and matchup advice.
