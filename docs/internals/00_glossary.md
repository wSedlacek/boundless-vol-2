# Glossary

Shared vocabulary across `pokemon-unwritten`. Cross-surface rules belong in [NDS ↔ 3DS parity](./01_nds-3ds-parity.md) and the subsystem docs.

## ROM layers & binaries

| Term | Meaning |
| --- | --- |
| Clean Black 2 | Unmodified retail *Pokémon Black 2 (USA, Europe).nds* (`IREO`, 512 MiB, never committed). |
| Boundless Black 2 (`BB2 v1.1.0`) | Base ROM produced by applying `patches/nds/upstream/boundless-black-2-v1.1.0.xdelta` to Clean Black 2 (`roms/boundless_black2.nds`). |
| Vol. I | Our ARM5TE C payload + overlay hooks built on top of `BB2 v1.1.0` (`build/nds/bb2_vol1.nds`). Includes opt-in Nuzlocke Challenge. |
| Unwritten base (`unwritten_base.nds`) | Our 30 data NARCs (species, learnsets, encounters, trainers, marts, moves, abilities, scripts) + Unwritten-only ability code built on top of Vol. I (`build/nds/unwritten_base.nds`). |
| Unwritten | 3DS-exclusive trilogy campaign (`compat/unwritten/`, `data/unwritten/`) layered on the Boundless compat package. It has its own title ID and save folder. See [docs/unwritten](../unwritten/README.md). |
| Act I, II, III, Kanto, Sinnoh (Unwritten) | The Black story with Hilbert, the Black 2 Unova story with Rosa, Johto with both teams, plus postgame Kanto and Sinnoh. |
| Clean Black | Unmodified retail *Pokémon Black (USA, Europe).nds*. Supplies the Hilbert/Hilda assets and Unwritten's Act I (`BW1` in code). Never committed. |
| `AL[4]`, `AL[6]`, `AL[7]`, `AL[8]` | Boundless extra ARM9 overlay/table payloads (`AL[4]` trainer/TM tables, `AL[6]` ability/item tables, `AL[7]` NDS ARM9 C payload — **not executed by 3DS**, `AL[8]` extended save/data tables). |
| Handoff contract | `build/handoff.json` emitted by `tools/nds/emit_handoff.py`; records verified clean NDS ROM hashes, executable diffs, and xdelta chains for 3DS CIA packaging. |
| Local extension | Untracked, private build overlay under gitignored `patches/local/` (e.g., `LOCAL_3D_BGS=1`). Never committed and never allowed in public releases. |

## Species numbers

Three different numbers identify a Pokémon. Name every variable after the one it holds; never call it just `id`, `sid` or `dex`.

| Term | Meaning |
| --- | --- |
| National Dex number (`nationalDex`, `national_dex`) | The public number, 1–1025. Used for display, on the LiveSync wire and in online trades. |
| ROM species (`romSpecies`, `rom_species`) | The species ID in the ROM and in saves: 1–649, then 710–1085. Equal to the National number only up to 649. Generation 6–9 IDs are **not** in National order (710 is Froakie, #656), so subtracting an offset is always wrong. |
| Personal index (`personalIndex`, `personal_index`) | Row in the personal table (`a/0/1/6`). Every form has its own row; a base form's row equals its ROM species. |

Convert with `bb2_rom_species_to_national_dex()` / `bb2_national_dex_to_rom_species()` (3DS), `SpeciesIds` in `tools/species_ids.py`, or `web/src/lib/species-ids.ts`. Range constants live in `shared/species_ids.h`.

Some stored keys predate these names and keep their spelling: `species_id`, `rom_sid` and the keys of `sidToNat` hold ROM species, `pidx` and `DexEntry.i` hold personal indexes, and `DexEntry.d` holds the National number.

## Native New 3DS port

| Term | Meaning |
| --- | --- |
| Resident build | The sole canonical 3DS runtime (`--stage resident`): runs the full C port natively on ARM11 with threaded rendering, widescreen, stereoscopic 3D, and streaming audio. |
| Compat package | `compat/boundless-b2/`: Boundless-specific native 3DS C implementations (`src/`) and patch stack (`patches/`) layered on top of `patches/port/` and `patches/pokebw2/`. It serves Vol. I and II. `compat/unwritten/` extends it for Unwritten. |
| `.pak` (`black2-nitrofs-1.pak`) | ID-indexed NitroFS archive packed from the NDS ROM into the 3DS CIA's RomFS (`builder/pack.py`). Unwritten's holds the Unwritten base ROM plus the Black data Act I needs (`tools/unwritten/build_unwritten_pak.py`). |
| `texcache.bin` | Precomputed 2× xBRZ sprite/texture cache staged into the 3DS CIA RomFS. |
| `settings.bin` | CRC32-verified 3DS port options file on SDMC (`/3ds/pokebw-3ds/boundless-b2/settings.bin`), cataloged by `tools/port/settings_registry.py`. |
| NSA | Network SD Access running on real 3DS hardware (default `10.0.0.46:8080`) for wireless `.cia` installs and log/save pulls. |

## Save ABI, testing & web

| Term | Meaning |
| --- | --- |
| `boundless-1m` | Shared 1 MiB save layout (512 KiB standard BW2 dual-bank save + 512 KiB `B2DEXEXT` extended data with SHA-256 footers). Identical across NDS, 3DS, and Web LiveSync. |
| `unwritten` save | Unwritten's 2 MiB save (`sdmc:/3ds/pokebw-3ds/unwritten/save.sav`): the `boundless-1m` layout plus the trilogy's campaign, vault and checkpoint slots. 3DS and web only. |
| Unified testbed | `tools/testbed.py` + `tests/replays/scenarios.json`: shared scenario runner, step DSL, save conditioning (`save_factory.py`), contact sheets, and `report.json` schema for both NDS (libretro melonDS DS) and 3DS (hidden Azahar). |
| Battle Lab | `tools/nds/battle_lab.py`: parallel in-process NDS runner that injects `BattleMon` structs and `OV 167` ability/item handlers directly into Main RAM. |
| LiveSync | Real-time save synchronization between the 3DS port and the Strategy Guide PWA (`web/`) over direct LAN TLS (`*.lan.pokebw.dev`). |
| Web delta | Browser-compatible gzipped VCDIFF (`.vcdiff.gz`, `-S none -B 512M`) generated by `tools/release_cia.py` (`make release-web`) and indexed in `web/public/patcher/manifest.json`. |
