# Agent notes (`bw2-boundless`)

Project Agent Skills live in [`.agents/skills/`](.agents/skills/). Discovery roots for Claude, Codex, and Grok are symlinks to that tree — see [`.agents/README.md`](.agents/README.md).

## Skills (when to load)

| Skill | Use when |
| --- | --- |
| `build-and-verify` | Building NDS ROMs / xdeltas, `make doctor`, 3DS handoff sync |
| `cross-platform-testing` | NDS ↔ 3DS parity / shared save-collection tests |
| `headless-nds-testing` | Headless melonDS / `nds_harness.py` scenarios |
| `redux-and-guide` | Redux JSON specs or the `web/` Strategy Guide PWA |
| `strategy-guide-preview` | Previewing / debugging the guide Vite server |
| `svelte-code-writer` | Editing or analyzing `.svelte` / `.svelte.ts` modules |
| `svelte-core-bestpractices` | Svelte 5 reactivity / component patterns |
| `de-aify-prose` | Humanizing AI-sounding prose |

Validate harness wiring:

```sh
python3 .agents/check-skills.py
```

Web-app Svelte MCP notes: [`web/AGENTS.md`](web/AGENTS.md).
