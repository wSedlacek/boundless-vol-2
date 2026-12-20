# 3ds_port/game

The 3DS program shell linking `pokebw2`, the NitroSDK hardware layer (`3ds_port/nitro`), and the resident PICA200
display pipeline (`3ds_port/game/resident/`) into `.3dsx` and standalone `.cia` targets.

- `make` / `make game` / `make resident` build the default resident PICA200 release binaries for both Black 2 and
  White 2 (`tools/build_sdk.py --stage resident`).
- `make classic` builds the legacy classic composition path (`--stage app`) for comparison only.
- `make game-cia` / `tools/build_cia.py` package standalone HOME Menu CIAs with embedded RomFS packs and animated 3D
  Kyurem banners (`build/cia/pokebw2.cia` and `build/cia-white2/pokew2.cia`).
