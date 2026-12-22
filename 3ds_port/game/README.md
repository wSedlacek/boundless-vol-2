# 3ds_port/game

The 3DS program shell linking `pokebw2`, the NitroSDK hardware layer (`3ds_port/nitro`), and the resident PICA200
display pipeline (`3ds_port/game/resident/`) into `.3dsx` and standalone `.cia` targets.

- `make resident` builds the PICA200 release binaries for plain Black 2 and White 2; `make 3ds-elf` builds the
  Boundless Black 2 target.
- `make game-cia` / `make 3ds-cia` / `tools/port/build_cia.py` package standalone HOME Menu CIAs with embedded RomFS packs and animated 3D
  Kyurem banners (`build/cia/pokebw2.cia`, `build/cia-white2/pokew2.cia`, and `build/cia-variants/boundless-b2/boundless-b2.cia`).
