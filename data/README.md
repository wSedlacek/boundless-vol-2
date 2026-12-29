# Authoritative Data (`data/`)

- **`ow_temperament.json`:** Audited 1,025-species overworld temperament table (`tools/nds/ow_temperament.py` → `nds/include/ow_temperament.h`).
- **`unwritten/base/`:** Authoritative base NARC specs for Pokémon Unwritten (validated by `make validate-unwritten-base`).
- **`unwritten/`:** Trilogy specs for Pokémon Unwritten: Act I data and the overlays on the base NARC layer (validated by `make validate-unwritten`). See [docs/unwritten](../docs/unwritten/README.md#data).
- **`nds/`:** Dialogue edits applied to every volume.
- **`guide/`:** Pre-exported Strategy Guide asset snapshot (`guide_assets.zip` + `rom_ani.bin`) unpacked into `web/` by `tools/guide/export_web_data.py --unpack` so web builds do not require a local `.nds` ROM. Contains third-party game-derived sprites, maps, and animations published solely for the non-commercial companion guide; excluded from the GPLv3 license grant and not licensed for commercial use or standalone redistribution (see [NOTICE.md](../NOTICE.md)).
