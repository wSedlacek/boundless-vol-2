"""Host checks for HOME Menu CIA packaging, White 2 parity, and 3D Kyurem banner pipeline."""

from __future__ import annotations

import json
import re
import struct
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path[:0] = [str(ROOT), str(ROOT / "tools" / "port")]
sys.path.insert(0, str(ROOT / "tools" / "port" / "banner3d"))

import build_cia
import home_menu_art
from builder.pack import write_pak
from cia_inputs import ROM_SHA1, STOCK_IDENTITIES, inspect_pack

CIA_DIR = ROOT / "3ds_port" / "game" / "cia"
RSF = CIA_DIR / "pokebw2.rsf"


class CiaRecipeTests(unittest.TestCase):
    def test_recipe_files_exist(self):
        expected = [
            RSF,
            CIA_DIR / "README.md",
            ROOT / "tools" / "port" / "build_cia.py",
            ROOT / "tools" / "port" / "build_cia_tools.sh",
            ROOT / "tools" / "port" / "home_menu_art.py",
            ROOT / "tools" / "port" / "banner3d" / "make_banner.py",
            ROOT / "tools" / "port" / "banner3d" / "scene.py",
            ROOT / "tools" / "port" / "banner3d" / "title_audio.py",
            ROOT / "tools" / "port" / "banner3d" / "title_logo.py",
            ROOT / "tools" / "port" / "banner3d" / "kyurem_parts.py",
            ROOT / "tools" / "port" / "banner3d" / "to_cgfx.py",
            ROOT / "tools" / "port" / "banner3d" / "bnr.py",
            ROOT / "tools" / "port" / "banner3d" / "rom.py",
            ROOT / "tools" / "port" / "banner3d" / "art" / "backdrop_black.png",
            ROOT / "tools" / "port" / "banner3d" / "art" / "backdrop_white.png",
            ROOT / "tools" / "port" / "banner3d" / "art" / "vortex.png",
            ROOT / "tools" / "port" / "banner3d" / "art" / "title.png",
            ROOT / "tools" / "port" / "banner3d" / "pycgfx" / "LICENSE",
            ROOT / "tools" / "port" / "banner3d" / "pycgfx" / "main.py",
        ]
        missing = [str(path.relative_to(ROOT)) for path in expected if not path.is_file()]
        self.assertEqual(missing, [], f"missing CIA recipe files: {missing}")

    def test_rsf_unique_id_and_title_fields(self):
        text = RSF.read_text(encoding="utf-8")
        unique = re.search(r"^\s*UniqueId\s*:\s*(\S+)", text, re.M)
        title = re.search(r'^\s*Title\s*:\s*"([^"]+)"', text, re.M)
        product = re.search(r'^\s*ProductCode\s*:\s*"([^"]+)"', text, re.M)
        self.assertIsNotNone(unique, "UniqueId missing from pokebw2.rsf")
        self.assertIsNotNone(title, "Title missing from pokebw2.rsf")
        self.assertIsNotNone(product, "ProductCode missing from pokebw2.rsf")
        self.assertEqual(unique.group(1), "0xB2D51")
        self.assertEqual(title.group(1), "Black and White 2 3DS")
        self.assertEqual(product.group(1), "CTR-H-PBW3")
        # Homebrew application title ID shape: category Application + UniqueId.
        self.assertRegex(text, r"Category\s*:\s*Application")

    def test_makefile_wires_cia_targets(self):
        makefile = (ROOT / "Makefile").read_text(encoding="utf-8")
        for target in (
            "cia-tools",
            "game-cia",
            "3ds",
            "3ds-elf",
            "3ds-debug",
            "3ds-cia",
            "install-3ds",
            "repackage",
        ):
            self.assertRegex(makefile, rf"(?m)^{re.escape(target)}:")
        self.assertIn("--banner 3d", makefile)
        self.assertRegex(makefile, r"(?m)^sdk:\s*\n\t\$\(BUILD_ELF\) --game both --stage sdk\s*$")

    def test_build_cia_validate_only(self):
        completed = subprocess.run(
            [sys.executable, str(ROOT / "tools" / "port" / "build_cia.py"), "--validate-only"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr or completed.stdout)
        self.assertIn("CIA recipe OK", completed.stdout)
        self.assertIn("0xB2D51", completed.stdout)

    def test_build_cia_validate_only_white2_distinct_identity(self):
        completed = subprocess.run(
            [sys.executable, str(ROOT / "tools" / "port" / "build_cia.py"), "--game", "white2", "--validate-only"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr or completed.stdout)
        self.assertIn("CIA recipe OK", completed.stdout)
        self.assertIn("0xB2D52", completed.stdout)
        self.assertIn("CTR-H-PW23", completed.stdout)
        self.assertIn("white2-dev", completed.stdout)

        b2, w2 = STOCK_IDENTITIES["black2"], STOCK_IDENTITIES["white2"]
        self.assertNotEqual(b2["unique_id"], w2["unique_id"])
        self.assertNotEqual(b2["title_id"], w2["title_id"])
        self.assertNotEqual(b2["product_code"], w2["product_code"])
        self.assertNotEqual(b2["save_dir"], w2["save_dir"])
        self.assertNotEqual(b2["output_subdir"], w2["output_subdir"])
        self.assertNotEqual(b2["kyurem"], w2["kyurem"])
        self.assertNotEqual(b2["pak_filename"], w2["pak_filename"])

    def test_white2_working_rsf_and_romfs_staging(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pack, manifest = root / "w2.pak", root / "manifest.json"
            with pack.open("wb") as output:
                write_pak(output, [(3, b"white2data")], build_id="white2-nitrofs-1", rom_sha1=ROM_SHA1["white2"])
            manifest.write_text(
                json.dumps({"rom_sha1": ROM_SHA1["white2"], "files": [{"id": 3, "size": 10, "path": "a/1/5/8"}]}),
                encoding="utf-8",
            )
            self.assertEqual(inspect_pack(pack, manifest, game="white2")["build_id"], "white2-nitrofs-1")
            with mock.patch.object(build_cia, "ROMFS", root / "romfs"), mock.patch.object(build_cia, "OUT", root / "out"):
                staged = build_cia.stage_romfs(pack, manifest, game="white2")
                self.assertEqual((staged / "white2-nitrofs-1.pak").read_bytes(), pack.read_bytes())
                self.assertFalse((staged / "black2-nitrofs-1.pak").exists())
                rsf = build_cia.write_working_rsf(staged, identity=STOCK_IDENTITIES["white2"])
                rsf_text = rsf.read_text(encoding="utf-8")
                self.assertEqual(build_cia.read_rsf_field(rsf_text, "UniqueId"), "0xB2D52")
                self.assertEqual(build_cia.read_rsf_field(rsf_text, "ProductCode"), "CTR-H-PW23")
                self.assertEqual(build_cia.read_rsf_field(rsf_text, "Title"), "Pokemon White 2 3DS")
                self.assertIn('RootPath                 : "romfs"', rsf_text)

    def test_home_menu_art_black2_vs_white2_backdrops(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            b2_dir, w2_dir = root / "b2", root / "w2"
            home_menu_art.make(None, str(b2_dir), game="black2")
            home_menu_art.make(None, str(w2_dir), game="white2")
            self.assertTrue((b2_dir / "icon.png").is_file())
            self.assertTrue((w2_dir / "icon.png").is_file())
            self.assertNotEqual((b2_dir / "icon.png").read_bytes(), (w2_dir / "icon.png").read_bytes())
            self.assertNotEqual((b2_dir / "banner.png").read_bytes(), (w2_dir / "banner.png").read_bytes())

    def test_banner3d_bnr_lz11_bcwav_wav_and_pak_reader(self):
        import bnr
        import rom as banner_rom
        import to_cgfx

        # LZ11 roundtrip and CBMD container structure
        payload = b"CGFX_TEST_BLOCK_" * 128 + bytes(range(256))
        packed = bnr.lz11(payload)
        self.assertEqual(bnr.unlz11(packed), payload)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wav_path = root / "chime.wav"
            with wave.open(str(wav_path), "wb") as wf:
                wf.setnchannels(2)
                wf.setsampwidth(2)
                wf.setframerate(22050)
                wf.writeframes(struct.pack("<200h", *([1000, -1000] * 100)))
            samples, rate = bnr.read_wav(wav_path)
            self.assertEqual(rate, 22050)
            self.assertEqual(len(samples), 100)
            self.assertTrue(all(s == 0 for s in samples))

            banner = bnr.banner(payload, samples=samples, rate=rate)
            self.assertEqual(banner[:4], b"CBMD")
            cwav_offset = struct.unpack_from("<I", banner, 0x84)[0]
            self.assertEqual(banner[cwav_offset:cwav_offset + 4], b"CWAV")

            # Pack reader detects game and extracts target NitroFS path
            pak, manifest = root / "white2.pak", root / "manifest.json"
            with pak.open("wb") as out:
                write_pak(out, [(42, b"NARC_PAYLOAD")], build_id="white2-nitrofs-1", rom_sha1=ROM_SHA1["white2"])
            manifest.write_text(
                json.dumps({"rom_sha1": ROM_SHA1["white2"], "files": [{"id": 42, "size": 12, "path": "a/1/5/8"}]}),
                encoding="utf-8",
            )
            game, data = banner_rom.file_from_pak(pak, manifest, "a/1/5/8")
            self.assertEqual(game, "white2")
            self.assertEqual(data, b"NARC_PAYLOAD")

        # ROM game-code detection for both Black 2 and White 2
        self.assertEqual(banner_rom.game(b"\0" * 0x0C + b"IREO" + b"\0" * 0x20), "black2")
        self.assertEqual(banner_rom.game(b"\0" * 0x0C + b"IRDO" + b"\0" * 0x20), "white2")
        self.assertIsNone(banner_rom.game(b"\0" * 0x0C + b"CPUE" + b"\0" * 0x20))

        # Deterministic 64-bit CPython hash and vendored MIT pycgfx load
        self.assertEqual(to_cgfx.hash64((1, 2, 3)), to_cgfx.hash64((1, 2, 3)))
        self.assertIsNotNone(to_cgfx.load_pycgfx())

        # No leftover Platinum-only assets/modules under tools/port/banner3d/
        self.assertFalse((ROOT / "tools" / "port" / "banner3d" / "giratina_parts.py").exists())
        self.assertFalse((ROOT / "tools" / "port" / "banner3d" / "art" / "portal.png").exists())

    def test_boundless_custom_3d_banner_title_art_and_resolution(self):
        import bnr
        import make_banner
        import pngio
        import scene
        import title_logo
        from cia_inputs import load_recipe, validate_recipe_data

        stock_title = ROOT / "tools" / "port" / "banner3d" / "art" / "title.png"
        boundless_title = ROOT / "compat" / "boundless-b2" / "art" / "title.png"
        bg_black = ROOT / "tools" / "port" / "banner3d" / "art" / "backdrop_black.png"
        bg_white = ROOT / "tools" / "port" / "banner3d" / "art" / "backdrop_white.png"
        self.assertTrue(boundless_title.is_file(), "missing Boundless Black 2 custom 3D banner title PNG")
        self.assertNotEqual(boundless_title.read_bytes(), stock_title.read_bytes())
        self.assertNotEqual(bg_black.read_bytes(), bg_white.read_bytes())

        # Pure-stdlib pngio decodes the backdrops and fallback title with RGBA4 alpha and transparent edges
        for art_path in (boundless_title, bg_black, bg_white):
            w, h, rgba = pngio.read(str(art_path))
            self.assertEqual((w, h), (256, 64), f"unexpected size for {art_path.name}")
            self.assertEqual(len(rgba), 256 * 64 * 4)
            self.assertTrue(all(rgba[i + 3] % 17 == 0 for i in range(0, len(rgba), 4)))
            border_alphas = (
                [rgba[(0 * w + x) * 4 + 3] for x in range(w)]
                + [rgba[((h - 1) * w + x) * 4 + 3] for x in range(w)]
                + [rgba[(y * w + 0) * 4 + 3] for y in range(h)]
                + [rgba[(y * w + (w - 1)) * 4 + 3] for y in range(h)]
            )
            self.assertEqual(max(border_alphas), 0, f"{art_path.name} border must be transparent for CLAMP_TO_EDGE")

        # Stock Black 2 / White 2 and Boundless example recipe default to extracting the official ROM logo (a/0/2/6)
        self.assertIsNone(build_cia.resolve_banner_title_art(None, STOCK_IDENTITIES["black2"]))
        self.assertIsNone(build_cia.resolve_banner_title_art(None, STOCK_IDENTITIES["white2"]))

        example_recipe_path = ROOT / "compat" / "boundless-b2" / "recipe.example.json"
        loaded = load_recipe(example_recipe_path)
        self.assertIsNone(loaded["banner_title"])
        self.assertIsNone(build_cia.resolve_banner_title_art(None, loaded))

        # Explicit recipe presentation.banner_title and explicit CLI --title-art overrides still work
        raw_override = json.loads(example_recipe_path.read_text(encoding="utf-8"))
        raw_override["presentation"]["banner_title"] = "compat/boundless-b2/art/title.png"
        with_override = validate_recipe_data(raw_override)
        self.assertEqual(Path(with_override["banner_title"]).resolve(), boundless_title.resolve())
        self.assertEqual(build_cia.resolve_banner_title_art(None, with_override), boundless_title.resolve())
        self.assertEqual(build_cia.resolve_banner_title_art(stock_title, with_override), stock_title.resolve())

        # --validate-only on compat/boundless-b2/recipe.example.json succeeds cleanly
        completed = subprocess.run(
            [
                sys.executable,
                str(ROOT / "tools" / "port" / "build_cia.py"),
                "--recipe",
                str(example_recipe_path),
                "--validate-only",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr or completed.stdout)
        self.assertIn("CIA recipe OK", completed.stdout)

        # Synthetic zero-ROM-data ARCID_TITLE NARC (8bpp NCGR + NSCR + NCLR, LZ10-wrapped NCGR)
        def make_narc(members: list[bytes]) -> bytes:
            btaf = bytearray(b"BTAF" + struct.pack("<II", 12 + len(members) * 8, len(members)))
            gmif = bytearray()
            for m in members:
                while len(gmif) % 4:
                    gmif.append(0)
                start = len(gmif)
                gmif.extend(m)
                btaf += struct.pack("<II", start, len(gmif))
            btnf = b"BTNF" + struct.pack("<IIHH", 16, 4, 0, 1)
            gmif_blk = b"GMIF" + struct.pack("<I", 8 + len(gmif)) + bytes(gmif)
            total = 16 + len(btaf) + len(btnf) + len(gmif_blk)
            return b"NARC" + struct.pack("<HHIHH", 0xFEFF, 0x0100, total, 16, 3) + bytes(btaf) + btnf + gmif_blk

        def lz10_literal(raw: bytes) -> bytes:
            out = bytearray(struct.pack("<I", 0x10 | (len(raw) << 8)))
            for i in range(0, len(raw), 8):
                out.append(0)
                out.extend(raw[i:i + 8])
            return bytes(out)

        # Two 8bpp tiles: tile 0 empty, tile 1 filled with color index 1 (golden yellow RGB555)
        tile_bytes = bytes(64) + bytes([1] * 64)
        rahc = b"RAHC" + struct.pack("<IHHI8sII", 32 + len(tile_bytes), 1, 2, 4, b"\0" * 8, len(tile_bytes), 24) + tile_bytes
        ncgr = b"RGCN" + struct.pack("<HHIHH", 0xFEFF, 0x0101, 16 + len(rahc), 16, 1) + rahc
        # 32x16 screen (4x2 tiles) with tile 1 placed in the middle 2x2
        entries = [0, 1, 1, 0, 0, 1, 1, 0]
        scr_data = struct.pack(f"<{len(entries)}H", *entries)
        nrcs = b"NRCS" + struct.pack("<IHHII", 20 + len(scr_data), 32, 16, 0, len(scr_data)) + scr_data
        nscr = b"RCSN" + struct.pack("<HHIHH", 0xFEFF, 0x0100, 16 + len(nrcs), 16, 1) + nrcs
        # Palette: index 0 black/transparent, index 1 RGB555 bright yellow (31, 28, 2)
        pal_data = struct.pack("<2H", 0, 31 | (28 << 5) | (2 << 10))
        ttlp = b"TTLP" + struct.pack("<IIIII", 24 + len(pal_data), 4, 0, len(pal_data), 16) + pal_data
        nclr = b"RLCN" + struct.pack("<HHIHH", 0xFEFF, 0x0100, 16 + len(ttlp), 16, 1) + ttlp
        synth_title_narc = make_narc([lz10_literal(ncgr), nscr, nclr])

        lw, lh, lrgba = title_logo.build_banner_logo_rgba(synth_title_narc)
        self.assertEqual((lw, lh), (256, 128))
        self.assertTrue(all(lrgba[i + 3] % 17 == 0 for i in range(0, len(lrgba), 4)))
        self.assertGreater(sum(1 for i in range(0, len(lrgba), 4) if lrgba[i + 3] > 0), 100)

        # End-to-end glTF -> CGFX -> CBMD banner build using a minimal synthetic single-tri model
        ident4 = [[1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0], [0.0, 0.0, 0.0, 1.0]]
        fake_model = {"materials": [{"texture": None, "diffuse": (0.2, 0.2, 0.3), "palette": None}]}
        fake_tri = (
            0,
            (
                (0, (0.0, 0.0, 0.0), (0.0, 0.0), None, (0.0, 0.0, 1.0)),
                (0, (1.0, 0.0, 0.0), (1.0, 0.0), None, (0.0, 0.0, 1.0)),
                (0, (0.0, 1.0, 0.0), (0.0, 1.0), None, (0.0, 0.0, 1.0)),
            ),
        )
        fake_keys = [scene.LOOP_FIRST, scene.LOOP_LAST]
        fake_frames = [[ident4], [ident4]]

        with mock.patch.object(make_banner, "kyurem_from_archive", return_value=("black", b"BMD0", b"BCA0", (447, 446))), \
             mock.patch.object(scene, "build_model", return_value=(fake_model, [ident4], [fake_tri], fake_keys, fake_frames, {})):
            _, rom_logo_bnr, rom_logo_meta = make_banner.make_bnr_from_archive(
                b"NARC", "black", title_logo_archive=synth_title_narc
            )
            _, stock_bnr, stock_meta = make_banner.make_bnr_from_archive(b"NARC", "black")
            _, custom_bnr, custom_meta = make_banner.make_bnr_from_archive(
                b"NARC", "black", title_art=boundless_title
            )
        with mock.patch.object(make_banner, "kyurem_from_archive", return_value=("white", b"BMD0", b"BCA0", (455, 454))), \
             mock.patch.object(scene, "build_model", return_value=(fake_model, [ident4], [fake_tri], fake_keys, fake_frames, {})):
            _, white_bnr, white_meta = make_banner.make_bnr_from_archive(
                b"NARC", "white", title_logo_archive=synth_title_narc
            )

        self.assertEqual(rom_logo_bnr[:4], b"CBMD")
        self.assertEqual(white_bnr[:4], b"CBMD")
        self.assertEqual(rom_logo_meta["title_source"], "rom-archive")
        self.assertEqual(rom_logo_meta["title_logo_archive"], "a/0/2/6")
        self.assertEqual(rom_logo_meta["backdrop"], "backdrop_black.png")
        self.assertEqual(white_meta["backdrop"], "backdrop_white.png")
        self.assertEqual(stock_meta["title_source"], "fallback-png")
        self.assertEqual(custom_meta["title_source"], "custom-png")
        # 256x128 ROM logo vs 256x64 fallback custom PNG
        self.assertEqual(custom_meta["cgfx_bytes"], stock_meta["cgfx_bytes"])
        self.assertNotEqual(rom_logo_meta["cgfx_sha256"], custom_meta["cgfx_sha256"])
        self.assertNotEqual(custom_meta["cgfx_sha256"], stock_meta["cgfx_sha256"])
        self.assertNotEqual(rom_logo_meta["art_sha256"]["vortex.png"], white_meta["art_sha256"]["vortex.png"])
        self.assertIsNone(rom_logo_meta["title_art"])
        self.assertEqual(Path(custom_meta["title_art"]).resolve(), boundless_title.resolve())
        self.assertEqual(bnr.unlz11(rom_logo_bnr[0x88:struct.unpack_from("<I", rom_logo_bnr, 0x84)[0]])[:4], b"CGFX")

    def test_title_audio_sdat_strm_extraction_and_banner_chime(self):
        import bnr
        import make_banner
        import math
        import scene
        import title_audio

        def make_synthetic_sdat(strm_payload: bytes) -> bytes:
            # Minimal valid Nitro SDAT with INFO (8 record lists, list 7 = 1 STRM -> file_id 0) + FAT + FILE
            info_off = 0x40
            # INFO header (8) + 8 list rel-offsets (32) + STRM list (count=1 + rel=1) (8) + STRM rec (file_id=0) (8) = 56
            strm_list_rel = 8 + 32
            strm_rec_rel = strm_list_rel + 8
            info = bytearray(b"INFO" + struct.pack("<I", 56))
            info += struct.pack("<8I", 0, 0, 0, 0, 0, 0, 0, strm_list_rel)
            info += struct.pack("<II", 1, strm_rec_rel)
            info += struct.pack("<HHBBBB", 0, 0, 127, 64, 0, 0)
            fat_off = info_off + len(info)
            file_off = fat_off + 28  # FAT header (12) + 1 entry (16)
            fat = b"FAT " + struct.pack("<II", 28, 1) + struct.pack("<IIII", file_off, len(strm_payload), 0, 0)
            hdr = bytearray(b"SDAT" + struct.pack("<HHIHH", 0xFEFF, 0x0100, file_off + len(strm_payload), 0x40, 3))
            hdr += struct.pack("<8I", 0, 0, info_off, len(info), fat_off, len(fat), file_off, len(strm_payload))
            hdr += bytes(0x40 - len(hdr))
            return bytes(hdr + info + fat + strm_payload)

        def make_pcm16_strm(rate: int, left: list[int], right: list[int]) -> bytes:
            n = len(left)
            ch_bytes = n * 2
            head_fields = struct.pack(
                "<BBBBHHIIIIIIII",
                1, 0, 2, 0, rate, 0, 0, n, 0x68, 1, ch_bytes, n, ch_bytes, n
            )
            head_blk = b"HEAD" + struct.pack("<I", 0x50) + head_fields + bytes(0x50 - 8 - len(head_fields))
            pcm = struct.pack(f"<{n}h", *left) + struct.pack(f"<{n}h", *right)
            data_blk = b"DATA" + struct.pack("<I", 8 + len(pcm)) + pcm
            total = 16 + len(head_blk) + len(data_blk)
            return b"STRM" + struct.pack("<HHIHH", 0xFEFF, 0x0100, total, 16, 2) + head_blk + data_blk

        # 1. Synthetic stereo PCM16 STRM (4 seconds: 1s silence + 3s sine wave) -> onset detection + fade shaping
        rate = 8000
        silent = [0] * rate
        tone = [int(16000 * math.sin(2 * math.pi * 440.0 * i / rate)) for i in range(rate * 3)]
        sdat = make_synthetic_sdat(make_pcm16_strm(rate, silent + tone, silent + tone))
        samples, out_rate = title_audio.extract_title_chime_from_sdat_bytes(sdat)
        self.assertEqual(out_rate, rate)
        self.assertEqual(len(samples), int(round(title_audio.CHIME_DURATION_SECONDS * rate)))
        # Fade-in/out keeps endpoints silent and middle audible & normalized
        self.assertEqual(samples[0], 0)
        self.assertEqual(samples[-1], 0)
        self.assertGreater(max(abs(s) for s in samples), 20000)

        # 2. Streaming .pak seek/read lookup works without loading full .pak
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pak, manifest = root / "black2.pak", root / "manifest.json"
            with pak.open("wb") as out:
                write_pak(out, [(99, sdat)], build_id="black2-nitrofs-1", rom_sha1=ROM_SHA1["black2"])
            manifest.write_text(
                json.dumps({"rom_sha1": ROM_SHA1["black2"], "files": [{"id": 99, "size": len(sdat), "path": "swan_sound_data.sdat"}]}),
                encoding="utf-8",
            )
            pak_samples, pak_rate = title_audio.extract_title_chime_from_pak(pak, manifest)
            self.assertEqual(pak_rate, rate)
            self.assertEqual(pak_samples, samples)

        # 3. End-to-end make_bnr_from_archive embeds BCWAV at extracted sample rate with chime_source='rom-sdat'
        ident4 = [[1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0], [0.0, 0.0, 0.0, 1.0]]
        fake_model = {"materials": [{"texture": None, "diffuse": (0.2, 0.2, 0.3), "palette": None}]}
        fake_tri = (
            0,
            (
                (0, (0.0, 0.0, 0.0), (0.0, 0.0), None, (0.0, 0.0, 1.0)),
                (0, (1.0, 0.0, 0.0), (1.0, 0.0), None, (0.0, 0.0, 1.0)),
                (0, (0.0, 1.0, 0.0), (0.0, 1.0), None, (0.0, 0.0, 1.0)),
            ),
        )
        with mock.patch.object(make_banner, "kyurem_from_archive", return_value=("black", b"BMD0", b"BCA0", (447, 446))), \
             mock.patch.object(scene, "build_model", return_value=(fake_model, [ident4], [fake_tri], [scene.LOOP_FIRST, scene.LOOP_LAST], [[ident4], [ident4]], {})):
            _, bnr_bytes, meta = make_banner.make_bnr_from_archive(
                b"NARC", "black", chime_samples=samples, chime_rate=out_rate, chime_source="rom-sdat"
            )
        self.assertEqual(meta["chime_source"], "rom-sdat")
        self.assertEqual(meta["chime_encoding"], "dsp_adpcm")
        self.assertEqual(meta["chime_channels"], 2)
        self.assertEqual(meta["chime_rate_hz"], rate)
        self.assertEqual(meta["chime_samples"], len(samples))
        self.assertIsNotNone(meta["chime_sha256"])
        cwav_off = struct.unpack_from("<I", bnr_bytes, 0x84)[0]
        cwav = bnr_bytes[cwav_off:]
        self.assertEqual(cwav[:4], b"CWAV")
        self.assertEqual(cwav[0x48], 2)  # DSP-ADPCM encoding
        self.assertEqual(struct.unpack_from("<I", cwav, 0x4C)[0], rate)
        self.assertEqual(struct.unpack_from("<I", cwav, 0x5C)[0], 2)  # stereo
        self.assertEqual(len(cwav) % 0x20, 0)
        self.assertEqual(meta["generator_sha256"], build_cia.banner_generator_fingerprint())

        # 4. Stereo SDAT extraction preserves distinct L/R channels, resamples >22050 Hz, and
        #    DSP-ADPCM BCWAV round-trips cleanly with high SNR and compact size
        hi_rate = 32728
        hi_n = hi_rate * 3
        left_hi = [int(18000 * math.sin(2 * math.pi * 440.0 * i / hi_rate)) for i in range(hi_n)]
        right_hi = [int(18000 * math.sin(2 * math.pi * 660.0 * i / hi_rate)) for i in range(hi_n)]
        sdat_hi = make_synthetic_sdat(make_pcm16_strm(hi_rate, left_hi, right_hi))
        (ch_l, ch_r), st_rate = title_audio.extract_title_chime_stereo_from_sdat_bytes(sdat_hi)
        self.assertEqual(st_rate, title_audio.BANNER_SAMPLE_RATE)
        self.assertEqual(len(ch_l), len(ch_r))
        self.assertNotEqual(ch_l, ch_r)
        self.assertEqual(ch_l[0], 0)
        self.assertEqual(ch_l[-1], 0)
        cwav_st = bnr.bcwav_dsp_adpcm([ch_l, ch_r], st_rate)
        self.assertLess(len(cwav_st), 90000)  # compact (~72 KB stereo vs 193 KB mono PCM16)
        self.assertEqual(len(cwav_st) % 0x20, 0)
        info_sz = struct.unpack_from("<I", cwav_st, 0x1C)[0]
        data_off = struct.unpack_from("<I", cwav_st, 0x24)[0]
        self.assertEqual(data_off, 0x40 + info_sz)
        self.assertEqual(cwav_st[data_off:data_off + 4], b"DATA")
        # Parse channel 0 & 1 references and decode back to verify SNR > 25 dB
        ref_tbl = 0x40 + 0x1C
        for c_idx, orig in enumerate((ch_l, ch_r)):
            ctype, _, cref_off = struct.unpack_from("<HHi", cwav_st, ref_tbl + 4 + c_idx * 8)
            self.assertEqual(ctype, 0x7100)
            ch_pos = ref_tbl + cref_off
            stype, _, s_rel = struct.unpack_from("<HHi", cwav_st, ch_pos)
            atype, _, a_rel = struct.unpack_from("<HHi", cwav_st, ch_pos + 8)
            self.assertEqual(stype, 0x1F00)
            self.assertEqual(atype, 0x0300)
            adpcm_info_pos = ch_pos + a_rel
            coefs = list(struct.unpack_from("<16h", cwav_st, adpcm_info_pos))
            init_ps = cwav_st[adpcm_info_pos + 32]
            raw_start = data_off + 8 + s_rel
            self.assertEqual(raw_start % 0x20, 0)
            self.assertEqual(cwav_st[raw_start], init_ps)
            n_frames = (len(orig) + 13) // 14
            dec = bnr.decode_dsp_adpcm_channel(cwav_st[raw_start:raw_start + n_frames * 8], len(orig), coefs)
            sig_p = sum(x * x for x in orig)
            err_p = sum((a - b) ** 2 for a, b in zip(orig, dec))
            snr_db = 10.0 * math.log10(sig_p / max(1, err_p))
            self.assertGreater(snr_db, 25.0)

        # 5. 3D banner scene & CGFX lock logo + backdrop as centered YAxial billboards under COMMON
        import to_cgfx
        pycgfx = to_cgfx.load_pycgfx()
        from cgfx.sobj import BillboardMode, BoneFlag

        with tempfile.TemporaryDirectory() as directory:
            with mock.patch.object(
                scene,
                "build_model",
                return_value=(fake_model, [ident4], [fake_tri], [scene.LOOP_FIRST, scene.LOOP_LAST], [[ident4], [ident4]], {}),
            ):
                gltf_path = scene.build(
                    "black", b"BMD0", b"BCA0", str(ROOT / "tools" / "port" / "banner3d" / "art"), directory, 8
                )
            gl = json.loads(Path(gltf_path).read_text(encoding="utf-8"))
            common_children = {gl["nodes"][idx]["name"] for idx in gl["nodes"][0]["children"]}
            self.assertIn("vortex", common_children)
            self.assertIn("title", common_children)
            self.assertNotIn("titledepth", common_children)
            self.assertIn("autorotate", common_children)
            # Title quad is horizontally centered with safe margins (never near screen edge)
            title_mesh = next(m for m in gl["meshes"] if m["name"] == "title")
            pos_acc = gl["accessors"][title_mesh["primitives"][0]["attributes"]["POSITION"]]
            self.assertAlmostEqual(pos_acc["min"][0], -pos_acc["max"][0], places=4)
            self.assertLessEqual(pos_acc["max"][0], 7.0)
            # Kyurem is centered on the spin axis (x=0, z=0)
            self.assertEqual(scene.KYUREM_POS[0], 0.0)
            self.assertEqual(scene.KYUREM_POS[2], 0.0)

            # Converted CGFX: backdrop and title are YAxial billboards under COMMON
            # (the extruded titledepth overlay from #13 freezes real HOME Menus)
            converted_bytes = to_cgfx.convert(gltf_path)
            self.assertEqual(converted_bytes[:4], b"CGFX")
            captured = {}
            original_write = pycgfx.write

            def capture_write(cgfx_scene):
                captured["scene"] = cgfx_scene
                return original_write(cgfx_scene)

            with mock.patch.object(pycgfx, "write", side_effect=capture_write), \
                 mock.patch.object(to_cgfx, "load_pycgfx", return_value=pycgfx):
                to_cgfx.convert(gltf_path)
            cmdl = captured["scene"].data.models["COMMON"]
            bones = cmdl.skeleton.bones
            for name in ("vortex", "title"):
                self.assertEqual(bones[name].parent.name, "COMMON")
                self.assertEqual(bones[name].billboard_mode, BillboardMode.YAxial)
                self.assertFalse(bones[name].flags & (BoneFlag.IsIdentity | BoneFlag.IsRotateZero))
            self.assertNotIn("titledepth", bones)
            self.assertEqual([m.name for m in cmdl.meshes.data.contents][-1], "title_title")
            self.assertEqual(cmdl.materials["title"].transluscency_kind, 1)

            # Check that joint animation survives and only the linear curve remains for
            # the 20-second HOME Menu spin compensation.
            art = ROOT / "tools/port/banner3d/art"
            moved = [list(row) for row in ident4]
            moved[1][3] = 5
            with mock.patch.object(scene, "build_model", return_value=(
                    fake_model, [ident4], [fake_tri], [scene.LOOP_FIRST, scene.LOOP_LAST],
                    [[ident4], [moved]], {})), \
                 mock.patch.object(pycgfx, "write", side_effect=capture_write), \
                 mock.patch.object(to_cgfx, "load_pycgfx", return_value=pycgfx):
                path = scene.build("black", b"", b"", str(art), directory,
                                   title_art=art / "emblem_boundless.png", emblem="boundless")
                raw = to_cgfx.convert(path)
            # Inspect the serialized records, not just the Python scene.
            import harness
            report = harness.validate_cgfx(raw)
            self.assertTrue(report.ok, report.findings)
            mesh = raw.index(b"\x00\x00\x00\x01SOBJ")
            field = mesh + 112
            target = field + struct.unpack_from("<i", raw, field)[0]
            self.assertEqual(raw[target:raw.index(b"\0", target)], b"blackpart0")
            self.assertEqual(raw[mesh+116:mesh+128], bytes(12))
            imag = 20 + struct.unpack_from("<I", raw, 24)[0]
            self.assertEqual(struct.unpack_from("<I", raw, imag+4)[0], len(raw)-imag)
            txob = raw.index(b"\x11\x00\x00\x20TXOB")
            image = txob + 56 + struct.unpack_from("<i", raw, txob+56)[0]
            pixels = image + 12 + struct.unpack_from("<i", raw, image+12)[0]
            self.assertEqual(pixels % 128, 0)
            for offset, value, code in (
                (mesh+116, 1, "mesh_storage"),
                (field, 4, "mesh_node_name"),
                (imag+4, len(raw)-imag-8, "imag_size"),
                (image+12, pixels-image-12+16, "texture_alignment"),
            ):
                damaged = bytearray(raw)
                struct.pack_into("<i", damaged, offset, value)
                self.assertIn(code, [f.code for f in harness.validate_cgfx(bytes(damaged)).findings])
            data = captured["scene"].data
            members = data.skeletal_animations["COMMON"].member_animations_data
            self.assertEqual(set(members), {"autorotate", "blackj0"})
            self.assertEqual([k.value for k in members["blackj0"].pos_y.segments[0].keys], [0, 5])
            keys = members["autorotate"].rot_y.segments[0].keys
            self.assertEqual(len(keys), 2)
            self.assertAlmostEqual(keys[0].value, 0)
            self.assertAlmostEqual(keys[-1].frame, 1200)
            self.assertAlmostEqual(keys[-1].value, 2 * math.tau)

    @mock.patch.object(build_cia, "boundless_scene", mock.Mock(return_value=None))
    def test_repackage_rebuilds_stale_symlinked_banner_and_nsa_guard(self):
        import importlib.util

        fp = build_cia.banner_generator_fingerprint()
        self.assertEqual(len(fp), 64)
        self.assertEqual(fp, build_cia.banner_generator_fingerprint())

        nsa_path = ROOT / ".agents" / "skills" / "install-to-3ds" / "scripts" / "nsa_tool.py"
        spec = importlib.util.spec_from_file_location("nsa_tool_mod", nsa_path)
        assert spec is not None and spec.loader is not None
        nsa_tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(nsa_tool)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            # Simulate a main checkout with an old pre-upgrade .bnr (no title_source/chime_source/generator_sha256)
            legacy_target = root / "legacy-main" / "boundless-b2.bnr"
            legacy_target.parent.mkdir(parents=True)
            legacy_bytes = b"CBMD_LEGACY_SILENT_BANNER"
            legacy_target.write_bytes(legacy_bytes)
            legacy_sha = build_cia.sha256_file(legacy_target)

            staged = root / "staged"
            (staged / "romfs").mkdir(parents=True)
            (staged / "romfs" / "black2-nitrofs-1.pak").write_bytes(b"BW2PAK_DUMMY")
            (staged / "romfs" / "manifest.json").write_text('{"files": []}\n', encoding="utf-8")
            (staged / "romfs" / "boundless_al4.bin").write_bytes(
                struct.pack("<8sIII", b"BB2AL4\0\0", 0x021FD080, 151780, 0) + bytes(151780)
            )
            (staged / "romfs" / "boundless_al6.bin").write_bytes(
                struct.pack("<8sIII", b"BB2AL6\0\0", 0x02232080, 16768, 0) + bytes(16768)
            )
            (staged / "boundless-b2.rsf").write_text('RomFs:\n  RootPath: "romfs"\n', encoding="utf-8")
            (staged / "boundless-b2.smdh").write_bytes(b"SMDH")
            staged_bnr = staged / "boundless-b2.bnr"
            staged_bnr.symlink_to(legacy_target)

            legacy_report = {
                "game_id": "black2",
                "variant_id": "boundless-b2",
                "cia_filename": "boundless-b2.cia",
                "banner_sha256": legacy_sha,
                "banner": {
                    "banner_mode": "3d",
                    "kyurem": "black",
                    "bnr_sha256": legacy_sha,
                    "chime_sha256": None,
                },
                "recipe": {
                    "compatibility": {
                        "compatibility_package": {
                            "id": "boundless-b2",
                            "mode": "compat-package",
                        }
                    }
                },
            }
            (staged / "report.json").write_text(json.dumps(legacy_report, indent=2) + "\n", encoding="utf-8")
            (staged / "boundless-b2.cia").write_bytes(b"OLD_CIA")

            # 1. Staleness detector catches legacy banner; NSA guard refuses by default
            reason = build_cia.banner_staleness_reason(legacy_report, staged_bnr)
            self.assertIsNotNone(reason)
            self.assertIn("legacy", reason)
            with self.assertRaises(SystemExit):
                nsa_tool._check_cia_banner_freshness(staged / "boundless-b2.cia", allow_stale=False)
            nsa_tool._check_cia_banner_freshness(staged / "boundless-b2.cia", allow_stale=True)

            # 2. Prepare a mock verified resident ELF + mock makerom binary
            elf_dir = root / "resident"
            elf_dir.mkdir()
            elf = elf_dir / "black2-resident.elf"
            elf.write_bytes(b"\x7fELF_FAKE_RESIDENT")
            (elf_dir / "report.json").write_text(json.dumps({"ok": True}) + "\n", encoding="utf-8")

            fresh_bnr_bytes = b"CBMD_FRESH_WITH_ROM_LOGO_AND_CHIME"
            fresh_bnr_sha = build_cia.hashlib.sha256(fresh_bnr_bytes).hexdigest()
            make_banner_calls: list[dict] = []

            def fake_make_banner(rom, banner_mode, chime, **kwargs):
                make_banner_calls.append({"rom": rom, "mode": banner_mode, **kwargs})
                out_bnr = build_cia.OUT / "boundless-b2.bnr"
                out_bnr.write_bytes(fresh_bnr_bytes)
                return out_bnr, {
                    "banner_mode": "3d",
                    "source_kind": "pack",
                    "kyurem": "black",
                    "title_source": "rom-archive",
                    "backdrop": "backdrop_black.png",
                    "chime_source": "rom-sdat",
                    "chime_rate_hz": 32728,
                    "chime_samples": 96548,
                    "chime_sha256": "a" * 64,
                    "bnr_bytes": len(fresh_bnr_bytes),
                    "bnr_sha256": fresh_bnr_sha,
                    "generator_sha256": fp,
                }

            makerom_banner_args: list[bytes] = []

            def fake_run(cmd, **kwargs):
                out_idx = cmd.index("-o") + 1
                bnr_idx = cmd.index("-banner") + 1
                bnr_used = Path(cmd[bnr_idx]).read_bytes()
                makerom_banner_args.append(bnr_used)
                Path(cmd[out_idx]).write_bytes(b"CIA:" + bnr_used)
                return subprocess.CompletedProcess(cmd, 0)

            args = build_cia.argparse.Namespace(
                repackage=staged,
                compat=None,
                output_dir=None,
                elf=elf,
                game="black2",
                banner=None,
                kyurem=None,
                title_art=None,
                chime=None,
                no_chime=False,
                force_banner=False,
                skip_tools=True,
            )

            with mock.patch.object(build_cia, "verify_resident_build", return_value=None), \
                 mock.patch.object(build_cia, "find_tool", return_value=Path("/usr/bin/true")), \
                 mock.patch.object(build_cia, "make_banner", side_effect=fake_make_banner), \
                 mock.patch.object(build_cia.subprocess, "run", side_effect=fake_run):
                cia_out = build_cia.repackage_cia(args)

            # First repackage rebuilt the stale banner, unlinked the symlink, and left legacy_target untouched
            self.assertEqual(len(make_banner_calls), 1)
            self.assertFalse(staged_bnr.is_symlink())
            self.assertEqual(staged_bnr.read_bytes(), fresh_bnr_bytes)
            self.assertEqual(legacy_target.read_bytes(), legacy_bytes)
            self.assertEqual(makerom_banner_args[0], fresh_bnr_bytes)
            self.assertEqual(cia_out.read_bytes(), b"CIA:" + fresh_bnr_bytes)

            updated_report = json.loads((staged / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(updated_report["banner_sha256"], fresh_bnr_sha)
            self.assertEqual(updated_report["banner"]["title_source"], "rom-archive")
            self.assertEqual(updated_report["banner"]["chime_source"], "rom-sdat")
            self.assertEqual(updated_report["banner"]["generator_sha256"], fp)
            self.assertEqual(updated_report["elf_sha256"], build_cia.sha256_file(elf))

            # Fresh report now passes both staleness check and NSA guard
            self.assertIsNone(build_cia.banner_staleness_reason(updated_report, staged_bnr))
            nsa_tool._check_cia_banner_freshness(cia_out, allow_stale=False)

            # 3. Second repackage with unchanged generator reuses fresh banner without calling make_banner again
            with mock.patch.object(build_cia, "verify_resident_build", return_value=None), \
                 mock.patch.object(build_cia, "find_tool", return_value=Path("/usr/bin/true")), \
                 mock.patch.object(build_cia, "make_banner", side_effect=fake_make_banner), \
                 mock.patch.object(build_cia.subprocess, "run", side_effect=fake_run):
                build_cia.repackage_cia(args)
            self.assertEqual(len(make_banner_calls), 1)

            # 4. --force-banner forces a rebuild even when fingerprint matches
            args.force_banner = True
            with mock.patch.object(build_cia, "verify_resident_build", return_value=None), \
                 mock.patch.object(build_cia, "find_tool", return_value=Path("/usr/bin/true")), \
                 mock.patch.object(build_cia, "make_banner", side_effect=fake_make_banner), \
                 mock.patch.object(build_cia.subprocess, "run", side_effect=fake_run):
                build_cia.repackage_cia(args)
            self.assertEqual(len(make_banner_calls), 2)

            # 5. Cross-directory repackage (e.g. worktree reading main repo romfs into separate out_dir)
            worktree_out = root / "wt-out"
            args.force_banner = False
            args.output_dir = worktree_out
            with mock.patch.object(build_cia, "verify_resident_build", return_value=None), \
                 mock.patch.object(build_cia, "find_tool", return_value=Path("/usr/bin/true")), \
                 mock.patch.object(build_cia, "make_banner", side_effect=fake_make_banner), \
                 mock.patch.object(build_cia.subprocess, "run", side_effect=fake_run):
                wt_cia = build_cia.repackage_cia(args)
            self.assertEqual(wt_cia, (worktree_out / "boundless-b2.cia").resolve())
            self.assertTrue((worktree_out / "boundless-b2.bnr").is_file())
            self.assertTrue((worktree_out / "report.json").is_file())
            self.assertFalse((worktree_out / "romfs").exists())
            nsa_tool._check_cia_banner_freshness(wt_cia, allow_stale=False)

            # 6. Shorthand aliases and automatic flat -> 3d banner upgrade check
            self.assertEqual(build_cia.resolve_repackage_target("boundless"), Path("build/cia-variants/boundless-b2"))
            self.assertEqual(build_cia.resolve_repackage_target("boundless-b2"), Path("build/cia-variants/boundless-b2"))
            self.assertEqual(build_cia.resolve_repackage_target("black2"), Path("build/cia"))
            self.assertEqual(build_cia.resolve_repackage_target("white2"), Path("build/cia-white2"))
            self.assertEqual(build_cia.resolve_repackage_target("auto", game="white2"), Path("build/cia-white2"))
            self.assertEqual(build_cia.resolve_repackage_target("auto", compat="boundless-b2"), Path("build/cia-variants/boundless-b2"))

            flat_report = {"banner_sha256": fresh_bnr_sha, "banner": {"banner_mode": "flat", "bnr_sha256": fresh_bnr_sha}}
            self.assertIsNotNone(build_cia.banner_staleness_reason(flat_report, staged_bnr))
            self.assertIsNone(build_cia.banner_staleness_reason(flat_report, staged_bnr, requested_mode="flat"))

            # 7. Debug .cxi builder also refreshes stale .bnr into cxi.parent without mutating cia_dir
            import replay_harness

            cxi_dir = root / "debug-cxi"
            stale_cia_dir = root / "stale-cia"
            (stale_cia_dir / "romfs").mkdir(parents=True)
            (stale_cia_dir / "romfs" / "black2-nitrofs-1.pak").write_bytes(b"BW2PAK_DUMMY")
            (stale_cia_dir / "romfs" / "manifest.json").write_text('{"files": []}\n', encoding="utf-8")
            (stale_cia_dir / "boundless-b2.rsf").write_text('RomFs:\n  RootPath: "romfs"\n', encoding="utf-8")
            (stale_cia_dir / "boundless-b2.smdh").write_bytes(b"SMDH")
            (stale_cia_dir / "boundless-b2.bnr").write_bytes(legacy_bytes)
            (stale_cia_dir / "report.json").write_text(json.dumps(legacy_report, indent=2) + "\n", encoding="utf-8")

            cxi_banner_seen: list[bytes] = []

            def fake_cxi_run(cmd, **kwargs):
                out_idx = cmd.index("-o") + 1
                bnr_idx = cmd.index("-banner") + 1
                bnr_bytes = Path(cmd[bnr_idx]).read_bytes()
                cxi_banner_seen.append(bnr_bytes)
                Path(cmd[out_idx]).write_bytes(b"NCCH:" + bnr_bytes)
                return subprocess.CompletedProcess(cmd, 0)

            target = {
                "cxi": cxi_dir / "boundless-b2-debug.cxi",
                "elf": elf,
                "cia_dir": stale_cia_dir,
                "cia_stem": "boundless-b2",
            }
            with mock.patch.object(build_cia, "find_tool", return_value=Path("/usr/bin/true")), \
                 mock.patch.object(build_cia, "make_banner", side_effect=fake_make_banner), \
                 mock.patch("tools.workspace.global_store_dir", return_value=cxi_dir), \
                 mock.patch.object(replay_harness.subprocess, "run", side_effect=fake_cxi_run):
                built_cxi = replay_harness.ensure_debug_cxi(target)

            self.assertEqual(built_cxi.parent, cxi_dir)
            self.assertRegex(built_cxi.name, r"^boundless-b2-debug-[0-9a-f]{16}\.cxi$")
            self.assertEqual(cxi_banner_seen, [fresh_bnr_bytes])
            self.assertEqual((stale_cia_dir / "boundless-b2.bnr").read_bytes(), legacy_bytes)
            self.assertEqual((cxi_dir / "boundless-b2.bnr").read_bytes(), fresh_bnr_bytes)

    def test_install_paths_match_current_titles(self):
        for target, path in (
            ("install-3ds", "boundless-b2/bb2_vol1.cia"),
            ("install-3ds-unwritten", "unwritten/unwritten.cia"),
        ):
            commands = subprocess.check_output(
                ["make", "-n", "-o", target.removeprefix("install-"), target], cwd=ROOT, text=True,
            )
            self.assertIn(f'install "build/cia-variants/{path}"', commands)

    def test_build_choices(self):
        for game, fmt, output in (
            ("vol1", "nds", "bb2_vol1.nds"),
            ("vol1", "cia", "boundless_bridge.py sync"),
            ("unwritten", "cia", "build_unwritten_cia.py"),
        ):
            commands = subprocess.check_output(
                ["make", "-n", "build", f"GAME={game}", f"FORMAT={fmt}"], cwd=ROOT, text=True,
            )
            self.assertIn(output, commands)
            self.assertNotIn("--local-3d-bgs", commands)
        result = subprocess.run(["make", "build", "GAME=unwritten", "FORMAT=nds"], cwd=ROOT, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("requires New 3DS", result.stderr)

    def test_compat_recipe_and_staged_romfs_version_guards(self):
        # 1. Stale compat-package recipe (1.0.10) is rejected against compat/boundless-b2 (1.1.0)
        example = json.loads((ROOT / "compat" / "boundless-b2" / "recipe.example.json").read_text(encoding="utf-8"))
        self.assertEqual(build_cia.verify_compat_recipe_version(example), "1.1.0-vol1")

        vol1 = {**example, "content_version": "1.1.0-vol1"}
        self.assertEqual(build_cia.verify_compat_recipe_version(vol1), "1.1.0-vol1")
        with self.assertRaisesRegex(ValueError, "content_version"):
            build_cia.verify_compat_recipe_version({**example, "content_version": "1.0.10-vol1"})

        stale = json.loads(json.dumps(example))
        stale["content_version"] = "1.0.10-vol2"
        stale["compatibility_package"]["version"] = "1.0.10-vol2"
        with self.assertRaisesRegex(ValueError, "compat package version mismatch"):
            build_cia.verify_compat_recipe_version(stale)

        # 2. verify_staged_compat_romfs catches stale report.json, mismatched compat_version.txt,
        #    and stale pre-v1.1.0 boundless_al4.bin payload sizes
        def make_al_bin(magic: bytes, base: int, payload_size: int) -> bytes:
            return struct.pack("<8sIII", magic, base, payload_size, 0) + bytes(payload_size)

        with tempfile.TemporaryDirectory() as directory:
            cia_dir = Path(directory)
            romfs = cia_dir / "romfs"
            romfs.mkdir()
            (romfs / "boundless_al4.bin").write_bytes(make_al_bin(b"BB2AL4\0\0", 0x021FD080, 146120))
            (romfs / "boundless_al6.bin").write_bytes(make_al_bin(b"BB2AL6\0\0", 0x02232080, 16800))

            # Stale AL4 alone (even without report.json or compat_version.txt) must be rejected
            with self.assertRaisesRegex(ValueError, "pre-v1.1.0"):
                build_cia.verify_staged_compat_romfs(cia_dir, "boundless-b2")

            # Stale report.json must be rejected even if AL4 were updated
            (romfs / "boundless_al4.bin").write_bytes(make_al_bin(b"BB2AL4\0\0", 0x021FD080, 151780))
            (cia_dir / "report.json").write_text(
                json.dumps({"recipe": {"content_version": "1.0.10-vol2"}}),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "1.0.10-vol2"):
                build_cia.verify_staged_compat_romfs(cia_dir, "boundless-b2")

            # Mismatched compat_version.txt must be rejected
            (cia_dir / "report.json").write_text(
                json.dumps({"recipe": {"content_version": "1.1.0-vol1"}}),
                encoding="utf-8",
            )
            (romfs / "compat_version.txt").write_text("boundless-b2 1.0.10-vol2\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "compat_version.txt"):
                build_cia.verify_staged_compat_romfs(cia_dir, "boundless-b2")

            # Matching compat_version.txt + v1.1.0 AL4/AL6 succeeds
            (romfs / "compat_version.txt").write_text("boundless-b2 1.1.0-vol1\n", encoding="utf-8")
            self.assertEqual(build_cia.verify_staged_compat_romfs(cia_dir, "boundless-b2"), "1.1.0-vol1")

            (cia_dir / "report.json").write_text(json.dumps({"recipe": {"content_version": "1.1.0-vol1"}}))
            self.assertEqual(build_cia.verify_staged_compat_romfs(cia_dir, "boundless-b2"), "1.1.0-vol1")

            # Pre-stamp v1.1.0 staged RomFS (without compat_version.txt) also succeeds
            (romfs / "compat_version.txt").unlink()
            self.assertEqual(build_cia.verify_staged_compat_romfs(cia_dir, "boundless-b2"), "1.1.0-vol1")

        # 3. stage_romfs stamps compat_version.txt when compat_id + compat_version are provided
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pack, manifest = root / "b2.pak", root / "manifest.json"
            with pack.open("wb") as out:
                write_pak(out, [(3, b"boundlessdata")], build_id="black2-nitrofs-1", rom_sha1=ROM_SHA1["black2"])
            manifest.write_text(
                json.dumps({"rom_sha1": ROM_SHA1["black2"], "files": [{"id": 3, "size": 13, "path": "a/0/0/2"}]}),
                encoding="utf-8",
            )
            with mock.patch.object(build_cia, "ROMFS", root / "romfs"):
                staged = build_cia.stage_romfs(
                    pack,
                    manifest,
                    game="black2",
                    compat_id="boundless-b2",
                    compat_version="1.1.0-vol1",
                    build_variant="bb2_vol1",
                )
                self.assertEqual(
                    (staged / "compat_version.txt").read_text(encoding="utf-8"),
                    "boundless-b2 1.1.0-vol1\n",
                )
                self.assertEqual(
                    (staged / "build_variant.txt").read_text(encoding="utf-8"),
                    "bb2_vol1\n",
                )
        self.assertEqual(build_cia.resolve_build_variant(content_version="1.1.0-vol1", compat_id="boundless-b2"), "bb2_vol1")
        self.assertEqual(build_cia.resolve_build_variant(content_version="1.1.0-vol1", compat_id="boundless-b2"), "bb2_vol1")
        self.assertEqual(build_cia.resolve_build_variant(content_version="3.0.0-alpha1", compat_id="unwritten"), "unwritten")
        self.assertEqual(build_cia.resolve_build_variant(variant_id="black2", game="black2"), "black-2")
        self.assertEqual(build_cia.resolve_build_variant(variant_id="white2", game="white2"), "white-2")

    @mock.patch.object(build_cia, "boundless_scene", mock.Mock(return_value=None))
    def test_checkpoint_rsf_savedata_size_and_repackage_upgrade(self):
        self.assertEqual(build_cia.compute_rsf_savedata_size(524288), "2MB")
        self.assertEqual(build_cia.compute_rsf_savedata_size(1048576), "4MB")
        self.assertEqual(build_cia.compute_rsf_savedata_size(None), "2MB")

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with mock.patch.object(build_cia, "OUT", root / "out"):
                rsf_b2 = build_cia.write_working_rsf(None, identity=STOCK_IDENTITIES["black2"])
                b2_text = rsf_b2.read_text(encoding="utf-8")
                self.assertEqual(build_cia.read_rsf_field(b2_text, "SaveDataSize"), "2MB")
                self.assertEqual(build_cia.read_rsf_field(b2_text, "UseExtSaveData"), "true")
                rsf_w2 = build_cia.write_working_rsf(None, identity=STOCK_IDENTITIES["white2"])
                w2_text = rsf_w2.read_text(encoding="utf-8")
                self.assertEqual(build_cia.read_rsf_field(w2_text, "SaveDataSize"), "2MB")
                self.assertEqual(build_cia.read_rsf_field(w2_text, "UseExtSaveData"), "true")
                boundless_ident = dict(STOCK_IDENTITIES["black2"])
                boundless_ident.update(
                    {
                        "variant_id": "boundless-b2",
                        "unique_id": "0xB2D61",
                        "product_code": "CTR-H-BB2C",
                        "rsf_title": "Pokemon Boundless Black 2 Vol. II",
                        "save_size_bytes": 1048576,
                    }
                )
                rsf_bb2 = build_cia.write_working_rsf(None, identity=boundless_ident)
                bb2_text = rsf_bb2.read_text(encoding="utf-8")
                self.assertEqual(build_cia.read_rsf_field(bb2_text, "SaveDataSize"), "4MB")
                self.assertEqual(build_cia.read_rsf_field(bb2_text, "UseExtSaveData"), "true")

            # Verify --repackage upgrades a legacy 0KB staged RSF without mutating the source dir
            staged = root / "staged"
            out_dir = root / "wt-out"
            romfs = staged / "romfs"
            romfs.mkdir(parents=True)
            (romfs / "boundless_al4.bin").write_bytes(
                b"BB2AL4\0\0" + struct.pack("<II", 0x021FD080, 151780) + b"\x00" * 16
            )
            (romfs / "boundless_al6.bin").write_bytes(b"BB2AL6\0\0" + b"\x00" * 16)
            (romfs / "compat_version.txt").write_text("boundless-b2 1.1.0-vol1\n", encoding="utf-8")
            legacy_rsf = staged / "boundless-b2.rsf"
            legacy_rsf_text = RSF.read_text(encoding="utf-8")
            legacy_rsf.write_text(legacy_rsf_text, encoding="utf-8")
            (staged / "boundless-b2.smdh").write_bytes(b"SMDH")
            bnr = staged / "boundless-b2.bnr"
            bnr.write_bytes(b"CBMD" + b"\x00" * 16)
            bnr_sha = build_cia.sha256_file(bnr)
            (staged / "report.json").write_text(
                json.dumps(
                    {
                        "game_id": "black2",
                        "variant_id": "boundless-b2",
                        "compat_id": "boundless-b2",
                        "compat_version": "1.1.0-vol1",
                        "cia_filename": "boundless-b2.cia",
                        "banner_sha256": bnr_sha,
                        "banner": {
                            "banner_mode": "3d",
                            "bnr_sha256": bnr_sha,
                            "title_source": "rom-archive",
                            "chime_source": "rom-sdat",
                            "generator_sha256": build_cia.banner_generator_fingerprint(),
                        },
                    }
                ),
                encoding="utf-8",
            )
            elf_dir = root / "resident"
            elf_dir.mkdir()
            elf = elf_dir / "black2-resident.elf"
            elf.write_bytes(b"\x7fELF")
            (elf_dir / "report.json").write_text("{}", encoding="utf-8")

            captured_cmd: list[str] = []

            def fake_run(cmd, check=False, cwd=None):
                captured_cmd[:] = cmd
                out_idx = cmd.index("-o") + 1
                Path(cmd[out_idx]).write_bytes(b"CIA_BYTES")
                return subprocess.CompletedProcess(cmd, 0)

            args = build_cia.argparse.Namespace(
                repackage=str(staged),
                output_dir=out_dir,
                game="black2",
                compat="boundless-b2",
                elf=elf,
                skip_tools=True,
                banner=None,
                kyurem=None,
                title_art=None,
                chime=None,
                no_chime=False,
                force_banner=False,
            )
            with (
                mock.patch.object(build_cia, "verify_resident_build", return_value={}),
                mock.patch.object(build_cia, "find_tool", return_value=Path("/usr/bin/true")),
                mock.patch.object(build_cia.subprocess, "run", side_effect=fake_run),
            ):
                build_cia.repackage_cia(args)

            # Original staged RSF untouched; out_dir RSF upgraded to 4MB + UseExtSaveData=true
            self.assertEqual(build_cia.read_rsf_field(legacy_rsf.read_text(encoding="utf-8"), "SaveDataSize"), "0KB")
            self.assertEqual(build_cia.read_rsf_field(legacy_rsf.read_text(encoding="utf-8"), "UseExtSaveData"), "false")
            upgraded_rsf = out_dir / "boundless-b2.rsf"
            self.assertTrue(upgraded_rsf.is_file())
            upgraded_text = upgraded_rsf.read_text(encoding="utf-8")
            self.assertEqual(build_cia.read_rsf_field(upgraded_text, "SaveDataSize"), "4MB")
            self.assertEqual(build_cia.read_rsf_field(upgraded_text, "UseExtSaveData"), "true")
            rsf_arg = Path(captured_cmd[captured_cmd.index("-rsf") + 1])
            self.assertEqual(rsf_arg.resolve(), upgraded_rsf.resolve())
            rep = json.loads((out_dir / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(rep["rsf_savedata_size"], "4MB")
            self.assertEqual(rep["rsf_use_ext_savedata"], True)
            self.assertEqual(rep["save_size_bytes"], 1048576)

    def test_ensure_smdh_new3ds_flag_sets_bit_preserving_existing_flags(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "icon.smdh"
            dst = root / "out" / "icon.smdh"
            buf = bytearray(build_cia.SMDH_SIZE)
            buf[0:4] = b"SMDH"
            struct.pack_into("<I", buf, build_cia.SMDH_FLAGS_OFFSET, 0x0141)
            src.write_bytes(bytes(buf))

            path, changed = build_cia.ensure_smdh_new3ds_flag(src, dest=dst)
            self.assertTrue(changed)
            self.assertEqual(path, dst)
            # Source untouched when dest is provided
            src_flags = struct.unpack_from("<I", src.read_bytes(), build_cia.SMDH_FLAGS_OFFSET)[0]
            dst_flags = struct.unpack_from("<I", dst.read_bytes(), build_cia.SMDH_FLAGS_OFFSET)[0]
            self.assertEqual(src_flags, 0x0141)
            self.assertEqual(dst_flags, 0x1141)

            # Idempotent once set
            path2, changed2 = build_cia.ensure_smdh_new3ds_flag(dst)
            self.assertFalse(changed2)
            self.assertEqual(path2, dst)


if __name__ == "__main__":
    unittest.main()
