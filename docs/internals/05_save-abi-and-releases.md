# 1 MiB Save ABI & public web releases

## Shared 1 MiB Save ABI (`bw2-boundless-1m`)

DS hardware/emulators, native New 3DS (`sdmc:/3ds/pokebw-3ds/boundless-b2/save.sav`), and the Strategy Guide (`web/` LiveSync & tracker) all read and write the exact same 1 MiB save image:

- **Lower 512 KiB (`0x000000..0x07FFFF`):** Standard BW2 dual-bank save (CRC16-sealed blocks; inspected/migrated by `tools/port/save_image.py`).
- **Upper 512 KiB (`0x080000..0x0FFFFF`):** Boundless `B2DEXEXT` extended slots (expanded TM/HM pockets, DexNav data, Boundless flags/settings) sealed with SHA-256 footers.

Any save layout or offset change MUST stay bit-for-bit identical across:
1. NDS (`nds/payload/ext_save.c`, `nds/payload/bag_*.c`)
2. 3DS (`compat/boundless-b2/src/bb2_ext_save.*`, `tests/port/save_abi_layout.c`)
3. Testbed save conditioning (`tools/port/save_factory.py`)
4. Strategy Guide save parser (`web/`)

Run `tests.port.test_save_abi_layout` and `tests.port.test_save_image` (`make ci-3ds`) on every save-related edit.

## Clean-room public releases & website deltas

Public releases (`make release`, `make release-web`, `make release-web-local`) ship **only** lightweight deltas over Clean Black 2 + `boundless-black-2-v1.1.0.xdelta` using **native 2D battle backgrounds**. Local build settings (`LOCAL_3D_BGS=1`, `BOUNDLESS_LOCAL_EXTENSION`, `BOUNDLESS_LOCAL_3D_BGS`, `LOCAL_FEATURES_MK`, or anything in `patches/local/`) are strictly forbidden.

### Fail-closed guards in `tools/release_cia.py`

1. **Environment refusal & sanitization:** Refuses to run if any local build env var is set, and strips them (`LOCAL_3D_BGS=0`) from every child `make`, `build_sdk.py`, and `build_cia.py` subprocess.
2. **Fresh clean builds & isolated CIA staging:** Rebuilds clean native-2D NDS ROM/xdeltas in `ROOT`, verifies/rebuilds the clean resident ELF (`local_3d_bgs == false`, `debug == false`), and stages the public CIA under `build/release/cia-stage/boundless-b2` (isolated from local `build/cia-variants/boundless-b2/`).
3. **Binary NARC & PAK provenance checks:** Before generating any `.vcdiff.gz`, verifies that both `build/nds/bb2_enhanced_redux.nds` and the staged CIA's `romfs/black2-nitrofs-1.pak` contain native 2D battle backgrounds (`a/0/1/1` = `593` files, `a/1/5/1[0]` = `968` bytes — rejecting Cascade 3D's `890` / `3696`).
4. **Bit-for-bit round-trip decode:** Every `.vcdiff.gz` (`xdelta3 -9 -S none -B 512M` + gzip) is decoded via `gunzip + xdelta3 -d` and SHA-256 verified before replacing `web/public/patcher/manifest.json` (and cleanly replacing `web/public/patcher/releases/<ver>/` when using `make release-web-local`).
