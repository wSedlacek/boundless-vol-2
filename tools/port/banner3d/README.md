# The HOME Menu's animated 3D banner

Pokémon Unwritten ships with its own **Pokémon Unwritten** HOME Menu presentation. Its [banner builder](../../unwritten/home_menu.py)
uses the [same local Y Legacy image](../../../compat/unwritten/README.md) as the ending.
The icon shows a Poké Ball. The banner uses Celebi’s idle motion fitted to the HOME Menu’s joint budget.
The CIA builder plays the opening 2.95 seconds of “Farewell” from the same Black ROM used for Unwritten.
Install Rust and Cargo for the [DS audio player](../../unwritten/banner-audio/). The first build downloads
the locked playback libraries. The sequence, instruments and recorded clip stay local.

Boundless Black 2 Vol. I and the stock games use the title screen's **Kyurem** (**Black Kyurem** for Black 2 and Boundless Black 2, **White Kyurem** for
White 2) and an extruded version emblem. Boundless places Black Kyurem above the title.
The Boundless title stays centered while Kyurem moves. With a private
`build/banner3d/kyurem-legacy.json` the banner plays Black Kyurem’s Legacy Y battle
motions `ba10_waitB01` and `ba10_waitA01` in a five-second loop. Without the local
file, the DS idle and a wingbeat play instead. The stock versions hold their
title-screen pose beside the emblem and turn together by ±8°.

The optional motion file contains 161 model-space XYZW quaternions per source
joint in `legacy_motion.JOINTS`. The 70-frame action and 90-frame rest share
a neutral pose, repeated at the end. Keep this ROM-derived file private. The
generator fingerprint includes it so a change triggers repackaging.

`tools/port/build_cia.py` invokes this pipeline automatically for `--banner 3d` (the default) for both `--game black2` and
`--game white2`, and records full CGFX / `.bnr` / art / chime SHA-256 provenance in the CIA `report.json`. Pass
`--banner flat` for the 2D ROM-icon banner instead.

## Version emblems

CIA builds select the matching Black 2, White 2 or Boundless Black 2 artwork.
For direct builds use `--emblem black2`, `--emblem white2` or `--emblem boundless`.
Each 256×128 texture shares one draw call across the raised face, extruded rim and domed ball.
The mesh restores the original proportions. To regenerate the textures from
the approved sheet, run `python3 tools/port/banner3d/dev/pack_emblems.py build/y/concepts/compact-2-concepts.png`.
A custom title PNG overrides the emblem and uses the original card and turntable.

Boundless can use the blue-tinted light rays from a local decrypted Pokémon Y
cartridge. The importer verifies the common scene revision before saving it
to ignored `build/banner3d/pokemon-y.cgfx`. Removing it restores the blue
crystal stage on the next repackage.

```sh
python3 tools/port/banner3d/y_banner.py "/path/to/Pokemon Y Legacy.3ds"
python3 tools/port/build_cia.py --repackage boundless
```

## Making it directly

You need **Python 3.10 or later**, and nothing else: no external Python packages, no devkitPro, no `bannertool`.

```sh
# Black Kyurem from Black 2 ROM
python3 tools/port/banner3d/make_banner.py --rom black2.nds -o build/cia/home-menu-art/banner3d.bnr

# White Kyurem from White 2 ROM (or from a built .pak + manifest.json)
python3 tools/port/banner3d/make_banner.py --rom white2.nds --kyurem white -o build/cia-white2/home-menu-art/banner3d.bnr
python3 tools/port/banner3d/make_banner.py --pack build/data/white2/white2-nitrofs-1.pak \
    --manifest build/data/white2/extracted/manifest.json --kyurem white -o build/cia-white2/home-menu-art/banner3d.bnr
```

Options: `--kyurem black|white` for either Kyurem form (both ROMs contain both), `--title-art FILE.png` (optional custom
power-of-two RGBA title card override; when both this and `--emblem` are omitted, the official in-game title logo is extracted from `a/0/2/6` in the
ROM or pack, automatically supporting Black 2, White 2, Boundless Black 2, and other ROM hacks), `--chime FILE.wav`
(optional 16-bit PCM WAV chime override, at most 3 seconds; when omitted, the 2.95-second title screen fanfare is
extracted automatically from `swan_sound_data.sdat` `STRM_TITLE`), `--no-chime` (emit silent banner audio), `--meta-out FILE.json`
(provenance hashes), `-o FILE` for the output, and `--keep DIR` to keep the glTF scene and CGFX.

Generated `.bnr` and `.cia` files contain the game's model, stay under ignored `build/`, and are **yours alone: never
commit or share them**. Zero Nintendo ROM pixels exist in tracked repository files.

## What comes from where

- **Kyurem** (its model, textures and animation) comes from your ROM, at build time: the title screen's 3D archive
  `a/1/5/8` (`ARCID_DEMO3D_RESOURCE`), members 447/446 (Black Kyurem) and 455/454 (White Kyurem); see
  `src/ov162/title.c`. Nothing from the game is in this folder.
- **The version emblems** are the approved concept artwork in `art/emblem_*.png`.
- **The optional original title card** comes from your ROM (or patched ROM-hack pack) at build time: `a/0/2/6`
  (`ARCID_TITLE`), members 0/1/2 (Sub BG 3 `NCGR`/`NSCR`/`NCLR`), decoded by `title_logo.py` in pure Python stdlib into
  a 256x128 RGBA4-dithered banner card with a subtle drop shadow. Zero ROM pixels exist in tracked repository files.
- **The title screen banner music** also comes from your ROM (or `.pak`) at build time: `swan_sound_data.sdat`, stream
  `0` (`STRM_TITLE`), read via seek/read by `title_audio.py`, resampled to 22,050 Hz stereo, and encoded by `bnr.py`
  into a compact (~72 KB) 2.85-second stereo Nintendo 3DS **DSP-ADPCM** `BCWAV` chime with smooth cosine
  fade-in/fade-out (matching retail 3DS HOME Menu banners and staying well inside the HOME Menu's sound buffer and
  3-second limit). Zero ROM audio exists in tracked repository files.
- **The crystalline backdrops and fallback title** (`art/`) are this project's own procedural art. `dev/` remakes them
  (needs Pillow; not needed to build): `make_backdrop.py` (`backdrop_black.png`, `backdrop_white.png`), `make_vortex.py`,
  `make_title.py` (with Black Ops One, under the SIL Open Font License, `dev/fonts/`), `make_flat_banner.py`.
- **The converter** is [skyfloogle/pycgfx](https://github.com/skyfloogle/pycgfx) (MIT, `pycgfx/`, at commit 6c2e0cd:
  the hardware-tested 1f78850 plus its licence). Its two libraries are replaced by small standard-library stand-ins
  (`shims/`: only the parts of Pillow and gltflib that pycgfx calls).
- **The approach, the model reader and the stand-ins** are adapted from
  [GabeSud0/pokeplatinum-3ds](https://github.com/GabeSud0/pokeplatinum-3ds)'s `tools/banner3d` (GPL-3.0, as this
  project), whose animated Giratina banner showed the way; its HOME Menu fixes were found by
  [daaaaavia/CBC-for-YANBF](https://github.com/daaaaavia/CBC-for-YANBF) (MIT). The model format knowledge is
  [apicula](https://github.com/scurest/apicula)'s.

## How it's made

| File | |
|---|---|
| `make_banner.py` | the whole thing: ROM (and `.cia`) in, `.cia` (or `.bnr`) out |
| `rom.py` | which game a ROM is, its NitroFS files and Nitro archives |
| `nitro.py` | reads NitroSystem 3D models (NSBMD) and joint animations (NSBCA) |
| `kyurem_parts.py` | runs the model's render commands: every vertex is bound to one joint, with each joint's matrix per frame |
| `title_audio.py` | extracts the 2.95s title screen fanfare from `swan_sound_data.sdat` (`STRM_TITLE`) via seek/read |
| `title_logo.py` | decodes the official in-game title logo (`a/0/2/6` NCGR/NSCR/NCLR) into a 256x128 RGBA4 card with drop shadow |
| `scene.py` | the banner as a glTF scene: Kyurem’s atlas, joints, idle loop, backdrop and title mesh |
| `to_cgfx.py` | glTF to CGFX with pycgfx, plus the fixes the HOME Menu needs |
| `bnr.py` | the `.bnr` (a CBMD: the CGFX LZ11-compressed, a silent BCWAV), laid out as bannertool's |
| `cia.py` | the `.cia` with its banner replaced: the ExeFS, the NCCH header, the TMD's sizes and hashes |
| `linalg.py`, `pngio.py` | matrices and PNGs, in plain Python |

The two independent-pivot builds (nine meshes and three meshes) froze during preview on a New 3DS XL
despite passing the local checks. The shared rotation uses the original skeleton and joint tracks.
Verify preview on the console after changing
the scene or exporter.

## Local harness (hardware-rule checks)

Azahar cannot draw the animated HOME Menu banner unless a full 3DS system NAND (with the
HOME Menu applet) is installed — a typical Azahar NAND here is empty, so freezes must still
be confirmed on hardware (NSA). For day-to-day regression, validate the CGFX against the
rules below:

```sh
make test-banner
python3 tools/port/banner3d/harness.py --bnr build/cia-variants/boundless-b2/boundless-b2.bnr
python3 tools/port/banner3d/harness.py --cia-variant boundless-b2 --azahar-probe
```

The harness fails on known crash patterns (too many meshes/materials, `DepthFlag(0)`,
`titledepth` overlay, broken size/DICT fields). It does **not** replace a real HOME Menu select.

## What the HOME Menu needs (learnt on hardware)

Each of these cost a frozen or crashed HOME Menu before it was found (ours, and pokeplatinum-3ds's).

- **Few meshes and materials.** With one material per texture, Kyurem had 24 meshes and 12 materials, and the HOME
  Menu froze (Platinum's working banner has 11 meshes and 5 materials). Kyurem's textures are packed into one
  256 x 256 atlas (every texture coordinate of these models is inside its texture), so it has one material and a
  mesh per joint group: 9 meshes and 3 materials in all.
- **One Kyurem.** Both (3,824 triangles) froze it, at any size. Making Giratina 4x as detailed crashed it too.
- **Every material textured.** The unlit stage samples texture 0; a material without a texture gets one in its
  colour.
- **Mesh layout.** Each 128-byte mesh record points to a node name string at offset 112
  and ends with 12 zero bytes reserved for runtime use. The exporter rebuilds the lookup
  tree after reordering bones and marks see-through materials translucent.
- **Image layout.** Include the eight-byte IMAG header in the section length. Align each
  texture payload to 128 bytes from the start of CGFX. Check the actual TXOB image pointers
  because vertex and index streams can precede the pixels. In local testing the old flat
  design happened to align all three textures, while three builds that froze on hardware
  placed them at offsets of 48, 112 and 112 modulo 128. The Japanese HOME Menu loaded
  even the failing builds under Vulkan, so replay success alone cannot confirm a fix.
- **Keep the normals,** though the materials are unlit (a model without them crashed it).
- **It spins every banner** one turn per 10 seconds (faster when you blow into the microphone). The scene sits
  under an `autorotate` bone that turns the other way at the same rate, so it stays still. Only the old card layout adds a
  turntable (a `_spin` bone, one turn per animation), written as one linear curve. The 20-second animation spans
  two HOME Menu turns. Only the stock emblems add four cycles of visible rotation.
  Boundless uses linear spin compensation and animates the skeleton independently.
- **pycgfx's frames are 1/60 s.**
- **Only the band between its bars is drawn** (about y 40 to 212 of the 240-pixel screen).
- **The version emblem** uses a 256×128 texture projected at about 190 pixels wide.
- **The CGFX must stay under 512 KB;** the largest known to work is about 431 KB.
