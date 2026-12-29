---
name: strategy-guide-preview
description: >-
  Start, view, and interactively inspect the Pokémon Unwritten & Boundless Black 2 Vol. I
  Strategy Guide & Companion PWA (pokemon-unwritten/web/) in a local Vite HMR dev server or
  production preview server. Use whenever the user asks to preview, view, open,
  debug, or visually verify the Strategy Guide in a dev server or browser.
---

# Strategy Guide Dev Server & Live Browser Preview (`pokemon-unwritten/web/`)

The Interactive Strategy Guide, National Pokédex, LiveSync Companion, and Client-Side 3DS CIA / NDS ROM Patcher PWA is a **Svelte 5 + Vite + Bun** app in `web/`.

## 1. Locate `web/`

`web/` lives directly at the root of the unified `pokemon-unwritten` monorepo (`BOUNDLESS_DIR="$(pwd)"`).

## 2. Ensure Generated Guide Data & Dependencies Exist

Before starting Vite, make sure both the unpacked guide dataset (`web/src/generated/meta.json` + `web/public/data/`) and `web/node_modules` are present. Neither requires rebuilding the `.nds` ROM:

```sh
cd "$BOUNDLESS_DIR"

# 1. Unpack committed guide snapshot into web/src/generated & web/public/data (fast, no ROM needed)
if [ ! -f web/src/generated/meta.json ]; then
  uv run --quiet --no-project --python "$(proto -r text bin python)" --with-requirements requirements.txt python tools/guide/export_web_data.py --unpack --web web
fi

# 2. Install Bun dependencies if missing
if [ ! -d web/node_modules ]; then
  (cd web && bun install)
fi
```

> **Note:** After editing `data/unwritten/*.json`, run the [Unwritten exporters](../unwritten-and-guide/SKILL.md#unwritten-trilogy-dataunwritten). If you edited `data/unwritten/base/*.json` or want freshly compiled ROM sprites/maps/data reflected in the guide, run `make guide` in `pokemon-unwritten` instead of `--unpack`.

## 3. Start the Dev Server (HMR) or Production Preview

### Option A: Vite HMR Dev Server (recommended for live editing & visual inspection)

Check if port `5173` is already serving, or start Vite as a background daemon bound to `127.0.0.1`:

```sh
# Check if already running
curl -fsS -o /dev/null http://127.0.0.1:5173/ && echo "ALREADY_RUNNING"

# Otherwise launch Vite HMR dev server (run as a background daemon; wait ~2s then poll curl)
cd "$BOUNDLESS_DIR/web" && bun run dev -- --host 127.0.0.1 --port 5173
```

- `web/vite.config.ts` has `strictPort: false`, so if `5173` is already occupied by another worktree, Vite auto-increments (`5174`, `5175`, …) — read the printed `Local: http://127.0.0.1:<port>/` URL from the daemon log before opening the browser.
- `make web-dev` in `pokemon-unwritten` runs the unpack check, `bun install`, and `bun run dev` in one command.

### Option B: Production PWA Preview (Service Worker, Offline, & Local Patcher Testing)

Use `vite preview` when testing the compiled bundle, Service Worker caching, or local CIA/ROM patcher chunks staged via `make release-web-local`:

```sh
cd "$BOUNDLESS_DIR" && make serve-pages   # serves http://127.0.0.1:4173/
```

## 4. Open & Inspect in the Shared Browser

When the user asks to see or visually verify the Strategy Guide:

1. Wait until the server responds `200 OK` (`curl -fsS -o /dev/null http://127.0.0.1:<port>/`).
2. Open the URL in the shared preview browser (`preview_status` first, then `preview_open` to `http://127.0.0.1:<port>/`) so the user can view and interact with the live app directly.
3. Verify the page renders cleanly (no console/runtime errors) and inspect relevant views:
   - **Region & Act navigation:** Switch across Act I, Act II, Johto, Kanto, and Sinnoh and check that the chapters, teams, maps and Pokédex follow.
   - **Walkthrough & Difficulty selector:** Easy / Normal / Challenge toggle + starter selector (`Snivy` / `Tepig` / `Oshawott`).
   - **Theme & Responsive layout:** Dark / Light / Auto toggle; check both desktop (`1280×800`) and mobile (`390×844`) layouts.
   - **Pokédex & Modals:** Open a species card, test form switches / animated sprites, move links, and search filters.
   - **Tracker / Profile & LiveSync:** Check progress bar, JSON import/export, and LiveSync panel.
   - **Patcher modal:** Verify ROM/CIA patcher UI loads cleanly (requires `make release-web-local` + `make serve-pages` for local chunk downloads).

## 5. Typecheck, Unit Tests & Cleanup

Before committing edits to `web/`:

```sh
cd "$BOUNDLESS_DIR/web"
bun run check   # svelte-check + TypeScript
bun test        # Bun unit tests (VCDIFF patcher, LiveSync URLs, etc.)
bun run build   # verify production Vite bundle compiles cleanly
```

- **Keep the server running** if the user asked to view/browse the live Strategy Guide, and give them the exact clickable URL (`http://127.0.0.1:<port>/`).
- **Stop the daemon** (`manage_task` `kill`) and close any browser tab you opened once an automated verification-only check is complete and the user no longer needs it open.
