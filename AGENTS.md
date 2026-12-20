# Agent notes (`bw2-boundless`)

Project Agent Skills live in [`.agents/skills/`](.agents/skills/). Discovery roots for Claude, Codex, and Grok are symlinks to that tree — see [`.agents/README.md`](.agents/README.md).

## Skills (when to load)

| Skill | Use when |
| --- | --- |
| `build-and-verify` | Building NDS ROMs / xdeltas, `make doctor`, 3DS handoff sync |
| `cross-platform-testing` | NDS ↔ 3DS parity / shared save-collection tests |
| `headless-nds-testing` | Headless melonDS / `nds_harness.py` scenarios |
| `headless-replays` | Hidden Azahar 3DS replays, screenshots, and FPS/capture telemetry |
| `install-to-3ds` | Packaging/repackaging 3DS `.cia` builds, wireless NSA install, or pulling 3DS logs/saves |
| `patch-authoring` | Editing or rebasing `patches/port/`, `patches/pokebw2/`, or `compat/boundless-b2/patches/` |
| `upstream-sync` | Checking or updating pinned 3DS upstreams in `upstream.lock` and running `make import-check` |
| `redux-and-guide` | Redux JSON specs (`data/redux/*.json`) or the `web/` Strategy Guide PWA |
| `strategy-guide-preview` | Previewing / debugging the guide Vite server |
| `svelte-code-writer` | Editing or analyzing `.svelte` / `.svelte.ts` modules |
| `svelte-core-bestpractices` | Svelte 5 reactivity / component patterns |
| `de-aify-prose` | Humanizing AI-sounding prose |

Validate harness wiring:

```sh
python3 .agents/check-skills.py
```

Web-app Svelte MCP notes: [`web/AGENTS.md`](web/AGENTS.md).

## Upstream provenance (3DS port)

Never edit upstream-imported files tracked in `3ds_port/UPSTREAM*.json` or `3ds_port/nitro/UPSTREAM.json` directly — express changes through `patches/port/`, `patches/pokebw2/`, or `compat/boundless-b2/patches/` and verify with `make import-check`.

## Redux progression

Apply the [campaign rules](docs/redux/REDUX_PHILOSOPHY.md#campaign-progression-checks) to every region, form, and difficulty. Keep the current caps, Poké Center services, and paid tutor model. Treat practice levels as advice. Check changes against the earliest legal cap and story access, including alternate routes, seasons, and starter branches. Run `make validate-redux` before building. Use `make refresh-progression` for intentional planner changes, then review the generated diff. Never regenerate the reviewed coverage floors to clear a failure.
