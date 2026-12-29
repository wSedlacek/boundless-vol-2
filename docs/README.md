# Pokémon Unwritten documentation

| I want to… | Start here |
| --- | --- |
| Play the New 3DS campaign | [Acts, regional inputs and saves](unwritten/README.md) · [Strategy Guide](https://unwritten.pokebw.dev/) |
| Build or install Vol. I or Unwritten | [Development and releases](operations/00_development.md) |
| Understand trainer decisions | [Player FAQ](unwritten/reference/BATTLE_AI_PLAYER_FAQ.md) · [Engine and tests](nds/AI.md) |
| Review balance changes | [Internal base tables](unwritten/reference/README.md) · [How the trilogy changes the rules](unwritten/DOCTRINE.md) |
| Compare other projects | [Research sources and scope](../research/README.md) |

**Vol. I** runs on DS and New 3DS and uses a 1 MiB save. **Pokémon Unwritten** is a separate New 3DS title with a 2 MiB save. The **Unwritten base** is an intermediate ROM used to build and validate the campaign. Its Unova and postgame Johto tables precede the act-specific changes.

## Maintaining the references

From the repository root, run `make check-docs` for local links and the Markdown and JSON preparation exports. This needs the Python dependencies but no ROM. With local inputs, use the following sequence.

```sh
make rom verify
make unwritten-base verify-unwritten-base
make refresh-docs
make verify-docs
```

For peer data, follow the [research rebuild instructions](../research/README.md#rebuilding--running-analyses) first. The guide charts use the published comparison and the difficulty tables.

Edit the [guide generator](../tools/unwritten/generate_base_docs.py) or [preparation exporter](../research/scripts/generate_prep_windows.py) for generated prose. Review the regenerated diff. The [progression snapshot](../research/snapshots/campaign_snapshot.json) has separate review rules. Run `make audit-progression` for diagnostics and use `make refresh-progression` only to accept intentional planner changes.

## Reference index

- **[`docs/internals/`](internals/):** Cross-cutting architecture, invariants, and maintainer contracts (linked from [`AGENTS.md`](../AGENTS.md)).
  - [00_glossary.md](internals/00_glossary.md) — Shared vocabulary for builds, saves and the guide
  - [01_nds-3ds-parity.md](internals/01_nds-3ds-parity.md) — Mandatory NDS ↔ 3DS parity contract & PR Surfaces checklist
  - [02_nds-architecture.md](internals/02_nds-architecture.md) — Vol. I payload budget, Unwritten base, and local extensions
  - [03_3ds-port-and-patches.md](internals/03_3ds-port-and-patches.md) — Resident 3DS runtime, pinned upstreams, and zero-overlap patch stacks
  - [04_unwritten-and-guide.md](internals/04_unwritten-and-guide.md) — Base and trilogy campaign data, progression checks, and Strategy Guide (`web/`)
  - [05_save-abi-and-releases.md](internals/05_save-abi-and-releases.md) — 1 MiB Save ABI (`boundless-1m`), Unwritten's 2 MiB save & clean public web delta releases
  - [06_testing.md](internals/06_testing.md) — Test keep bar, CI checks, and unified NDS + 3DS testbed (`tools/testbed.py`)
  - [07_scripts-and-targets.md](internals/07_scripts-and-targets.md) — Canonical Make targets and Python tool conventions
- **[`docs/operations/`](operations/):** Maintainer setup, builds, hardware installs, and release runbooks.
  - [00_development.md](operations/00_development.md) — First checkout, daily NDS/3DS builds, NSA installs, and `make release-web`
- **[`docs/nds/`](nds/):** Vol. I architecture, hook ownership, feature catalog, Enemy Battle AI, and upstream NDS patch update workflow.
  - [ARCHITECTURE.md](nds/ARCHITECTURE.md) — ARM9 autoload memory map, hook ownership, and NitroFS ownership
  - [FEATURE_CATALOG.md](nds/FEATURE_CATALOG.md) — Complete Vol. I, Unwritten base and companion feature catalog
  - [AI.md](nds/AI.md) — Boundless Enemy Battle AI policy & VM architecture
  - [UPDATING.md](nds/UPDATING.md) — Updating pinned NDS upstream patches
- **[`docs/unwritten/reference/`](unwritten/reference/):** Internal base reference guides, difficulty & cap guides, design doctrine, and live balance audits.
  - **Generated base guides:** [README.md](unwritten/reference/README.md), [POKEMON_CHANGES.md](unwritten/reference/POKEMON_CHANGES.md), [MOVE_AND_LEARNSET_CHANGES.md](unwritten/reference/MOVE_AND_LEARNSET_CHANGES.md), [WILD_ENCOUNTERS.md](unwritten/reference/WILD_ENCOUNTERS.md), [ITEMS_AND_MARTS.md](unwritten/reference/ITEMS_AND_MARTS.md), [MILESTONES_AND_BOSSES.md](unwritten/reference/MILESTONES_AND_BOSSES.md)
  - **Base difficulty and shared AI:** [LEVEL_CAPS_AND_PREP.md](unwritten/reference/LEVEL_CAPS_AND_PREP.md), [AT_CAP_TEAM_STRENGTH.md](unwritten/reference/AT_CAP_TEAM_STRENGTH.md), [BATTLE_AI_PLAYER_FAQ.md](unwritten/reference/BATTLE_AI_PLAYER_FAQ.md)
  - **Design Doctrine & Live Audits:** [DESIGN_PHILOSOPHY.md](unwritten/reference/DESIGN_PHILOSOPHY.md), [DIFFICULTY_ANATOMY.md](unwritten/reference/DIFFICULTY_ANATOMY.md), [TEAM_DESIGN_CASE_STUDIES.md](unwritten/reference/TEAM_DESIGN_CASE_STUDIES.md), [BALANCE_AUDIT.md](unwritten/reference/BALANCE_AUDIT.md), [ITEM_OBTAINABILITY.md](unwritten/reference/ITEM_OBTAINABILITY.md), [DESIGN_DECISION_LOG.md](unwritten/reference/DESIGN_DECISION_LOG.md)
- **[`docs/unwritten/`](unwritten/):** The New 3DS exclusive trilogy.
  - [README.md](unwritten/README.md) — The three acts, saves, builds and where Unwritten's data and code live
  - [DOCTRINE.md](unwritten/DOCTRINE.md) — How the 23 base laws apply to three acts
- **[`docs/3ds/`](3ds/):** Native New 3DS engine architecture, PICA200 pipeline, widescreen UI, engine features, and verification status.
  - [ARCHITECTURE.md](3ds/ARCHITECTURE.md) — 3DS port architecture & 4-core threading layout
  - [PIPELINE_PORT.md](3ds/PIPELINE_PORT.md) — Resident PICA200 display pipeline & capture design
  - [ENGINE_FEATURES.md](3ds/ENGINE_FEATURES.md) — Native 3DS presentation, HD filters, audio, LiveSync, and LinkRoom
  - [WIDESCREEN_UI.md](3ds/WIDESCREEN_UI.md) — Widescreen layout architecture & verification
  - [FEATURE_STATUS.md](3ds/FEATURE_STATUS.md) — Verification snapshot & NDS→3DS parity status
- **[`docs/guide/`](guide/):** Interactive Strategy Guide PWA (`web/`) design system.
  - [DESIGN_PRINCIPLES.md](guide/DESIGN_PRINCIPLES.md) — Strategy Guide editorial, layout, and visual QA principles
- **[`research/`](../research/README.md):** Isolated cross-hack SQLite database, analysis scripts, Pokémon Legacy catalogs, peer ROM hack studies, creator/player callouts, battle AI comparisons, and Unwritten base structural audits.
