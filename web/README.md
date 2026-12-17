# Strategy guide web project

Use Bun 1.4.5 for dependency management and Node 22.18+ on the 22.x line, 24.11+ on the 24.x line, or 26+ for Vite+. The project pins its local CLI, so no global installation is required.

From the repository root, unpack the guide data before building or running tests.

```sh
python3 tools/guide/export_web_data.py --unpack --web web
cd web
bun install --frozen-lockfile
bun run dev
```

Use `bun add` and `bun remove` for dependency changes. Commit `bun.lockb` with the manifest.

## Checks and builds

- `bun run verify` runs the same checks, tests and production builds as CI and Pages. Use Node 24 and install xdelta3 for the decoder tests.
- `bun run check` checks the application, Svelte components, tests, build configuration and tooling. It also enforces formatting and zero lint diagnostics. Use `bun run fmt` to format sources.
- `bun run test` runs Vitest. `bun run test:bun` runs the same suite with Bun. `bun run test:rules` runs custom lint rule tests with Node.
- `bun run build` writes the app to `dist/`. `bun run build:lib` produces the decoder and declarations in `dist-lib/`. Both commands fail on build warnings. For a separate plugin timing report, run `GUIDE_PROFILE_BUILD=1 bun run vp build`.
- `bun run staged` checks staged web source files on demand. It does not install a repository-wide Git hook.
- `bun run vp --help` lists the local CLI commands. Localization has its own [review and verification process](i18n/README.md).

## Lint policy

All seven Oxlint categories are enabled for the applicable JavaScript, TypeScript, and test plugins. Correctness findings default to errors. Other categories are warnings. The exceptions in `vite.config.ts` cover Svelte runes, legacy event handlers, binary data, TypeScript settings, and conflicting style requirements.

Use `bun run lint` for the full report or pass a path, e.g. `bun run lint src/lib/assets.ts`. Review changes from `bun run lint:fix` before committing. Any warning or error fails verification.

## Routing

Navigation uses [sv-router](https://sv-router.dev/) file-based routes under `src/routes/`. Each appendix (`/ref/...`) and companion tool (`/tools/...`) is its own route file; the root `layout.svelte` keeps walkthrough/Pokédex/profile panes mounted. `bun install` runs `sv-router` to regenerate `.router/` (gitignored). Import `navigate` / `p` / `route` from `sv-router/generated`. Cross-page moves use [View Transitions](https://sv-router.dev/guide/file-based/view-transitions) (`viewTransition: true` / `data-view-transition`), with CSS on `.page-shell` and a reduced-motion kill switch.

## Effect and Svelte

The guide stays a static PWA. [Svelte Effect Runtime](https://github.com/artisanstreet/svelte-effect-runtime) manages component work through `EffectTask.svelte`. Pass a stable, error-handled `Effect<void>` as its task. Use a derived task for changing inputs such as a map region. Replacing the task or removing the component interrupts its fiber. Keep synchronous calculations and rendering in ordinary TypeScript and Svelte.

The adapter uses SER's top-level `yield*`. The Vite plugin compiles it, and the Svelte check and localization scanner use the same transform. Standalone Oxlint and Oxfmt cannot parse that syntax, so the adapter alone is excluded. The programs and their call sites remain checked.

- Compose the lazy `loadCore`, `loadDex` and related programs directly in a view. Use `asLoader` only where an existing browser or guide callback requires a Promise. Keep optional failures local to the feature that can recover.
- `src/lib/guide-query.ts` gives TanStack Query ownership of each shared request. Interrupting a view detaches its waiter. Cancelling a query interrupts the underlying transport. Validate incoming chapter data before caching and install shared registries once per dataset.
- `src/lib/requests.ts` keeps the request deadline active through body consumption. LiveSync bypasses the cache and never retries writes. Supply `HttpTransport` with `Effect.provideService` to test a program in isolation.
- `src/lib/patch-stream.ts` reads parts in order at the consumer’s pace. A checksum failure stops the stream before the next part opens. The patch worker acknowledges cancellation after cleaning up partial output.
- `src/lib/save-vault.ts` scopes each database connection to one transaction. Queue IndexedDB requests synchronously and report success only after commit. In tests, supply `VaultStorage` or `PatchWorker` to isolate browser services.
- The app owns PWA listeners, while search, map, Pokédex, reference, profile and patcher tasks follow their views. The legacy engines own their modal waits and save polling. Avoid starting a second poll while an import is still active.

## Guide UI

Use literal Iconify classes such as `icon-[lucide--search] size-4` for controls. Tailwind embeds the local Lucide masks at build time. Keep decorative icons hidden from assistive technology and label the button itself. The generated guide and game-specific artwork retain their sprite references.

The development entry retires old guide service workers before loading the application. Test offline behavior against a production preview, where the service worker is enabled.

Use the local shadcn-svelte Nova components in `src/lib/components/ui` for new controls. Run `bunx shadcn-svelte@latest add <component>` from this directory and review the diff before accepting changes to existing variants. The light and dark palettes come from the guide’s Tailwind theme. Keep utility classes close to the component and use semantic foreground, card, popover, border and ring colors.

Profile tools share reactive controls with the save and calculator engines through `profile-controls.svelte.ts`. Use NativeSelect when the engine populates options by ID and Select when Svelte owns the options. Generated walkthrough fragments, the atlas canvas and dynamically assembled detail views keep their own DOM lifecycles. The Tailwind plugin applies shared button and badge variants to their standard controls.

After a production build, run `node scripts/layout-audit.mjs <preview-url>` against a local preview to check navigation, maps, search, touch controls and profile flows.
