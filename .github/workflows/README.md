# GitHub Actions

Actions are pinned to release commits. Dependabot groups GitHub Actions updates into one weekly PR when updates are available.

## Pull requests to main

Four required checks guard each merge. **NDS and guide checks** runs static
checks and localization unit tests, and links the NDS payloads within their slots.
**3DS quality** requires a successful scope decision and host tests. When a
change can affect native builds, all five builds start alongside the host tests
and import and patch checks. All must pass. Manual runs and changes whose base
is missing from the shallow checkout run the full matrix.
**Guide and patcher tests** and **Guide builds and browser audits** each build
the guide locally. The latter also builds the decoder, generates the translation
inventory for the icon audit and uploads its verified build for Pages when needed.
They split navigation by viewport (320/869 and 390/1440). Locally, run
`cd web && bun run audit:navigation` after building to exercise all widths, or
set `NAVIGATION_SHARD=1` or `2` to reproduce a single runner.

CI skips the base xdelta and submodules. The native jobs and the first navigation
shard also skip the binary patch chunks. The Pages build and content scans keep
the chunks. New commits cancel older runs on the same PR, but never runs on
`main`, so a later merge cannot stop a release from deploying. The same checks
run on pushes to main, merge queue entries and manual runs.

- Ruff checks Python with the rules in [ruff.toml](../../ruff.toml).
- `tools/content_safety.py` (also run in `content-safety.yml`) rejects tracked ROMs, CIAs, saves, extracted ROM binaries, `patches/local/` files, oversized blobs, and exposed secrets.
- The 3DS builds run in a devkitPro container moved to the versions in `upstream.lock`.
  The compilers and linkers treat warnings as errors, and `build_sdk.py` fails when a
  build log has any warning. CI skips them only when a change cannot reach the 3DS build.
- `tests/port/test_build_guardrails.py` rejects new warning suppressions and documented
  `make` targets that do not exist.
- Clang checks ARM C sources with the project flags. Unit tests exercise the native
  battle policies, extension configuration, tracked JSON and research exports.
- Every run unpacks the guide and checks [localization](../../web/i18n/README.md)
  across the app and guide. The tests use mocked translation providers and need no API keys.
- Every run checks application, test and Svelte types, formatting and lint diagnostics.
  Node runs the custom rule tests. Bun and Vite+ run the guide suite. Both the
  decoder and guide builds must complete without warnings. CI also checks
  Progress Tracker contrast in both themes and navigation across routes.

## Reproducing CI locally (optional)

CI uses proto to install Python, uv, Node.js and Bun from the root [tool pins](../../.prototools). Local checks also need Clang and xdelta3. `make setup` installs the pinned Ruff.

```sh
proto install
make setup check
make 3ds-elf 3ds-debug 3ds-unwritten-elf 3ds-unwritten-debug resident
python3 tools/guide/export_web_data.py --unpack --web web
(cd web && bun install --frozen-lockfile && bun run i18n:test && bun run i18n:check && bun run verify)
make audit-contrast
```

## Deployment and ROM verification

Only a push to `main` with a new local release receipt and patch manifest can
publish. Follow the [release procedure](../../docs/operations/00_development.md#publish-the-guide-and-browser-patches-together)
on a machine with the ROMs. CI verifies the merged source, manifest and bundled
patch bytes before uploading the tested guide. All four checks must pass before
`pages.yml` deploys it. Manual CI runs only test. Keep ROMs and saves local.

## Local verification before merge

Run focused tests for the behavior you changed. CI handles full web checks and
fresh release ELFs. Build debug targets locally for the affected replays.

- For ROM changes, `make nds` builds and verifies both volumes. For Unwritten data,
  also run `make validate-unwritten-base` and `make verify-docs`.
- For Unwritten campaign changes, run `make validate-unwritten` and the relevant 3DS replay.
- For shared gameplay or UI changes, run `python3 tools/testbed.py run <scenario> --platform both`
  and inspect both contact sheets.
