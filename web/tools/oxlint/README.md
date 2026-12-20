# Oxlint extras (vendored)

- `anti-slop/` — from [dmmulroy/anti-slop](https://github.com/dmmulroy/anti-slop) (plus Effect plugin)
- `t3code/` — curated copy of `@t3tools/oxlint-plugin-t3code` from the t3code repo
- `guide/` — local Strategy Guide correctness rules (e.g. `guide/no-outer-html-assignment`)
- `lint-debt.json` — rules temporarily `off` until their buckets are cleaned; re-enable by deleting entries
- Shared preset: `@cloudflare/oxlint-config/vite-plus`

Policy: no warn severity (`denyWarnings` + `maxWarnings: 0`). `bun run lint` / `lint:budget` must report 0 diagnostics.
