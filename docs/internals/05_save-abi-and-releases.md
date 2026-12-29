# 1 MiB Save ABI & public web releases

## Shared 1 MiB Save ABI (`boundless-1m`)

DS hardware/emulators, native New 3DS (`sdmc:/3ds/pokebw-3ds/boundless-b2/save.sav`), and the Strategy Guide (`web/` LiveSync & tracker) all read and write the exact same 1 MiB save image:

The Boundless main and backup banks span both halves of the image. Each committed `B2DEXEXT` slot identifies its bank by save counter and SHA-256 digest. Even a box rename changes that digest. A save can pass every block CRC and still fail to load.

When editing a bank, verify the original slot and its binding first. Recompute the bank CRCs, then the main digest, then the matching slot digest. Preserve unrelated generations. Follow [the native implementation](../../compat/boundless-b2/src/bb2_ext_save.c) and [the guide exporter](../../web/src/lib/living-dex.ts).

Any save layout or offset change MUST stay bit-for-bit identical across:
1. NDS (Boundless' own `AL[4]` save code, `nds/payload/stability_fixes.c`, `nds/payload/bag_autosort.c`)
2. 3DS (`compat/boundless-b2/src/bb2_ext_save.*`, `tests/port/save_abi_layout.c`)
3. Testbed save conditioning (`tools/port/save_factory.py`)
4. Strategy Guide save parser and exporter (`web/src/lib/profile/save-parser.ts`, `web/src/lib/living-dex.ts`)

Run `tests.port.test_save_abi_layout` and `tests.port.test_save_image` (`make ci-3ds`) on every save-related edit.

### Unwritten's 2 MiB save

Unwritten uses a 2 MiB file. The trilogy's campaign slots fill the unused tail of the 1 MiB image, and the vault and Rosa's checkpoint take the second MiB. The layout is in [`unwritten_save_timeskip.h`](../../compat/unwritten/src/unwritten_save_timeskip.h). Each campaign slot is bound to the active `B2DEXEXT` digest, so any tool that edits the Boundless banks and re-signs them must also re-sign the campaign slot, or the game rejects the save.

Header flag bit 6 marks the layout with Kanto at zones 1707–1910 and Sinnoh at 1911–2537. Earlier Sinnoh test builds started at 1707. Continue relocates old locations only after the true ending when Sinnoh story work `0x51DA` is nonzero and bit 6 is clear. Set the bit in generated fixtures that use the new zone numbers.

Work `0x601F` determines which extra bytes follow the campaign digest in the commit hash. Use the offset for the tag stored in each slot. A save can contain two different formats during an upgrade.

| Tag | Slot offset | Bytes | Last section included |
| --- | --- | ---: | --- |
| `0x5057` | `0xC00` | 168 | Retired Pokétch storage |
| `0x5058` | `0xC00` | 772 | Poffin Case |
| `0x5059` | `0xC00` | 2,188 | Berry plots |
| `0x505A` | `0xC00` | 2,656 | Solaceon Day Care |
| `0x505B` | `0xC00` | 5,072 | Battle Hall records |
| `0x505C` | `0xBC0` | 5,168 | Frontier checkpoint |

The checkpoint moves the start of the entire extension back 64 bytes so the last byte still precedes the commit marker. Keep the base campaign digest unchanged. Truncating to 1 MiB drops the vault and the checkpoint. The guide checks the binding in [`unwritten-binding.ts`](../../web/src/lib/profile/unwritten-binding.ts).

## Clean-room public releases & website deltas

Public releases (`make release`, `make release-web`, `make release-web-local`, `make release-pages`) ship **only** lightweight deltas over Clean Black 2 + `boundless-black-2-v1.1.0.xdelta` using **base battle backgrounds**. Local build settings (`LOCAL_3D_BGS=1`, `BOUNDLESS_LOCAL_EXTENSION`, `BOUNDLESS_LOCAL_3D_BGS`, `LOCAL_FEATURES_MK`, or anything in `patches/local/`) are strictly forbidden.

### Fail-closed guards in `tools/release_cia.py`

1. **Environment refusal & sanitization:** Refuses to run if any local build env var is set, and strips them (`LOCAL_3D_BGS=0`) from every child `make`, `build_sdk.py`, and `build_cia.py` subprocess.
2. **Fresh clean builds & isolated CIA staging:** Rebuilds public NDS ROM/xdeltas in `ROOT`, verifies/rebuilds the clean resident ELFs (`local_3d_bgs == false`, `debug == false`), and stages the public CIA under `build/release/cia-stage/` (isolated from local `build/cia-variants/boundless-b2/`).
3. **Binary NARC & PAK provenance checks:** Before generating any `.vcdiff.gz`, verifies that each public NDS ROM and each staged CIA’s `romfs/black2-nitrofs-1.pak` contain base battle backgrounds (`a/0/1/1` = `593` files, `a/1/5/1` = 3 files, `a/1/5/1[0]` = `968` bytes — rejecting local private 3D's `890` / `3696`).
4. **Bit-for-bit round-trip decode:** Every `.vcdiff.gz` (`xdelta3 -9 -S none` + gzip) is decoded via `gunzip + xdelta3 -d` and SHA-256 verified before replacing `web/public/patcher/manifest.json` (and cleanly replacing `web/public/patcher/releases/<ver>/` when using `make release-web-local`).

The public bundle holds Vol. I. `build_unwritten_delta` builds and round-trips Unwritten's CIA delta under `build/release/unwritten/`, and only its hash enters the Pages receipt. CI rejects Unwritten in the public bundle.
