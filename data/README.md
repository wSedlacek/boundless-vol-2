# Authoritative Data (`data/`)

- **`ow_temperament.json`:** Audited 1,025-species overworld temperament table (`tools/nds/ow_temperament.py` → `nds/include/ow_temperament.h`).
- **`vol2/`:** Authoritative JSON specs for Layer 2 Boundless Black 2 Vol. II (validated by `make validate-vol2`).
- **`vol3/`:** Trilogy specs for Vol. III: Act I data and the overlays on Vol. II (validated by `make validate-vol3`). See [docs/vol3](../docs/vol3/README.md#data).
- **`nds/`:** Dialogue edits applied to every volume.
- **`guide/`:** Pre-exported Strategy Guide asset snapshot (`guide_assets.zip` + `rom_ani.bin`) unpacked into `web/` by `tools/guide/export_web_data.py --unpack` so web builds do not require a local `.nds` ROM. Contains third-party game-derived sprites, maps, and animations published solely for the non-commercial companion guide; excluded from the GPLv3 license grant and not licensed for commercial use or standalone redistribution (see [NOTICE.md](../NOTICE.md)).
