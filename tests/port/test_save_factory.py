"""Host unit tests for tools/port/save_factory.py (512 KiB vanilla & 1 MiB Boundless saves)."""
from __future__ import annotations

import hashlib
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tools" / "port")]

import save_factory  # noqa: E402
import save_image  # noqa: E402
import settings_registry  # noqa: E402


def _make_synthetic_vanilla_512k() -> bytes:
    buf = bytearray(save_factory.SAVE_SIZE_VANILLA)
    for base in (0, save_image.COPY_BYTES):
        # Put 1 valid party mon (220 bytes) with max_hp=50, cur_hp=20
        party_off = base + save_image.BLOCKS[save_factory.BLK_PARTY][0]
        buf[party_off + 4] = 1
        pid = 0x12345678
        mon_off = party_off + 8
        struct.pack_into("<I", buf, mon_off, pid)
        struct.pack_into("<H", buf, mon_off + 6, 0xABCD)
        struct.pack_into("<HH", buf, mon_off + 0x8E, 20, 50)
        save_factory._pk5_crypt_range(buf, mon_off + 0x88, 0x54, pid)

        for idx, (off, sz) in enumerate(save_image.BLOCKS):
            csum = save_image.crc(buf[base + off : base + off + sz])
            struct.pack_into("<H", buf, base + off + sz + 2, csum)
            struct.pack_into("<H", buf, base + save_image.CRC_OFFSET + idx * 2, csum)
        struct.pack_into("<III", buf, base + save_image.SAVE_BYTES - 16, 1, save_image.SAVE_BYTES, save_image.MAGIC)
        tbl = buf[base + save_image.CRC_OFFSET : base + save_image.CRC_OFFSET + save_image.CRC_BYTES]
        struct.pack_into("<H", buf, base + save_image.SAVE_BYTES - 2, save_image.crc(tbl))
    return bytes(buf)


def _make_synthetic_boundless_1m() -> bytes:
    buf = bytearray(b"\xFF" * save_factory.SAVE_SIZE_BOUNDLESS)
    for base in (save_factory.BB2_MAIN_OFFSET, save_factory.BB2_BACKUP_OFFSET):
        buf[base : base + save_factory.BB2_TOTAL_SIZE] = bytes(save_factory.BB2_TOTAL_SIZE)
        # Seed 1 valid party mon (220 bytes)
        party_off = base + save_factory.BB2_BLOCKS[save_factory.BLK_PARTY][0]
        buf[party_off + 4] = 1
        pid = 0x2468ACE0
        mon_off = party_off + 8
        struct.pack_into("<I", buf, mon_off, pid)
        struct.pack_into("<H", buf, mon_off + 6, 0x1234)
        struct.pack_into("<HH", buf, mon_off + 0x8E, 30, 60)
        save_factory._pk5_crypt_range(buf, mon_off + 0x88, 0x54, pid)
        struct.pack_into(
            "<III",
            buf,
            base + save_factory.BB2_FOOTER_OFFSET,
            7,
            save_factory.BB2_TOTAL_SIZE,
            save_factory.BB2_MAGIC,
        )
    scount, main_sha = save_factory._compute_bb2_main_sha256(buf, save_factory.BB2_MAIN_OFFSET)
    save_factory._compute_bb2_main_sha256(buf, save_factory.BB2_BACKUP_OFFSET)

    # Populate valid B2DEXEXT slot 0 at 0x80000
    slot = save_factory.BB2_DEXEXT_SLOTS[0]
    payload_size = 0x4500
    hdr = bytearray(save_factory.BB2_DEXEXT_HEADER_SIZE)
    hdr[0:8] = save_factory.BB2_DEXEXT_MAGIC
    struct.pack_into("<HHI", hdr, 8, 1, save_factory.BB2_DEXEXT_HEADER_SIZE, payload_size)
    struct.pack_into("<II", hdr, 16, 0x1000, scount)
    hdr[36:52] = bytes.fromhex("9331c9a0cdb746259048c48a276ce1af")
    hdr[0x34:0x54] = main_sha
    payload = bytes(payload_size)
    hdr[0x54:0x74] = hashlib.sha256(bytes(hdr) + payload).digest()
    buf[slot : slot + len(hdr)] = hdr
    buf[slot + len(hdr) : slot + len(hdr) + payload_size] = payload
    buf[slot + save_factory.BB2_DEXEXT_COMMIT_OFFSET : slot + save_factory.BB2_DEXEXT_COMMIT_OFFSET + 16] = (
        save_factory.BB2_DEXEXT_COMMIT
    )
    return bytes(buf)


class BackdropOptionTest(unittest.TestCase):
    def test_backdrops_off_bit_is_inverted(self):
        buf = bytearray(struct.pack("<HH", 0x55AA, 0xA001))
        for setting, expected in [("off", 0xE001), ("on", 0xA001)]:
            values, _ = settings_registry.partition_settings({"backdrops_3d": setting})
            settings_registry.apply_save_settings_to_config(buf, 0, values)
            self.assertEqual(struct.unpack("<HH", buf), (0x55AA, expected))


class TestSaveFactory(unittest.TestCase):
    def test_vanilla_512k_conditions_and_crc_integrity(self):
        raw = _make_synthetic_vanilla_512k()
        patched, summary = save_factory.apply_conditions(
            raw,
            {
                "preset": "rich-tester",
                "badges": 6,
                "field_weather": 2,
                "party_hp": {"0": 1},
                "party_status": {"0": "par"},
                "flags": {"0x18F": 1},
                "vars": {"0x4010": 42},
                "battle_style": "set",
            },
        )
        self.assertEqual(summary["schema"], "bw2-vanilla-512k")
        self.assertEqual(len(patched), save_factory.SAVE_SIZE_VANILLA)
        copies = save_image.inspect(patched)
        self.assertTrue(all(c["layout"] == "cartridge" and not c["bad_blocks"] for c in copies))

        for bank in (0, save_image.COPY_BYTES):
            player = bank + save_image.BLOCKS[save_factory.BLK_PLAYER][0]
            self.assertEqual(patched[player + 0x74], 2)
            self.assertEqual(patched[player + 0x73], raw[player + 0x73])
        with self.assertRaises(ValueError):
            save_factory.apply_conditions(raw, {"field_weather": 15})

        # Verify money & badges written in Block 52
        m_off = save_image.BLOCKS[save_factory.BLK_MISC_MONEY][0]
        self.assertEqual(struct.unpack_from("<I", patched, m_off)[0], 999999)
        self.assertEqual(patched[m_off + 4], 0x3F)

        # Verify EventFlag & EventVar written in Block 45
        ev_off = save_image.BLOCKS[save_factory.BLK_EVENT_WORK][0]
        self.assertEqual(struct.unpack_from("<H", patched, ev_off + 0x10 * 2)[0], 42)
        self.assertTrue(bool(patched[ev_off + 0x35E + (0x18F >> 3)] & (1 << (0x18F & 7))))

        # Verify party[0] decrypted battle stats show 1 HP and PAR (0x40)
        p_off = save_image.BLOCKS[save_factory.BLK_PARTY][0] + 8
        buf = bytearray(patched[p_off : p_off + 220])
        pid = struct.unpack_from("<I", buf, 0)[0]
        save_factory._pk5_crypt_range(buf, 0x88, 0x54, pid)
        self.assertEqual(buf[0x88], save_factory.STATUS_CODES["par"])
        self.assertEqual(struct.unpack_from("<H", buf, 0x8E)[0], 1)

    def test_boundless_1m_reseals_crcs_and_dexext_sha256(self):
        raw = _make_synthetic_boundless_1m()
        patched, summary = save_factory.apply_conditions(
            raw,
            {
                "preset": "postgame-8badges",
                "ui_theme": "w2",
                "bag_autosort": False,
                "instant_ui": True,
                "battle_info": True,
                "items": ["items:1:50"],
            },
        )
        self.assertEqual(summary["schema"], "boundless-1m")
        self.assertEqual(summary["banks_sealed"], 2)
        self.assertEqual(summary["dexext_slots_resigned"], 1)

        # Independently verify B2DEXEXT main_save_sha256 & slot_sha256 match main bank!
        check_buf = bytearray(patched)
        _, expected_main_sha = save_factory._compute_bb2_main_sha256(check_buf, save_factory.BB2_MAIN_OFFSET)
        slot = save_factory.BB2_DEXEXT_SLOTS[0]
        hdr = bytearray(patched[slot : slot + save_factory.BB2_DEXEXT_HEADER_SIZE])
        self.assertEqual(bytes(hdr[0x34:0x54]), expected_main_sha)
        recorded_slot_sha = bytes(hdr[0x54:0x74])
        hdr[0x54:0x74] = bytes(32)
        payload_size = struct.unpack_from("<I", hdr, 12)[0]
        calc_slot_sha = hashlib.sha256(
            bytes(hdr) + patched[slot + len(hdr) : slot + len(hdr) + payload_size]
        ).digest()
        self.assertEqual(recorded_slot_sha, calc_slot_sha)

    def test_zone_override_clears_stale_donor_field_actors(self):
        raw = bytearray(_make_synthetic_boundless_1m())
        act_off, act_sz = save_factory.BB2_BLOCKS[save_factory.BLK_FIELD_ACTORS]
        loc_off = save_factory.BB2_BLOCKS[save_factory.BLK_PLAYER][0] + 0x80
        for base in (save_factory.BB2_MAIN_OFFSET, save_factory.BB2_BACKUP_OFFSET):
            struct.pack_into("<H", raw, base + loc_off, 100)
            raw[base + act_off : base + act_off + 16] = b"\x01\x00\x55\xAA" * 4
        save_factory._reseal_boundless_1m(raw)

        # Teleporting within the same zone preserves its actors
        same_zone, _ = save_factory.apply_conditions(bytes(raw), {"zone": 100, "tile": "8,8"})
        self.assertEqual(
            same_zone[save_factory.BB2_MAIN_OFFSET + act_off : save_factory.BB2_MAIN_OFFSET + act_off + 4],
            b"\x01\x00\x55\xAA",
        )

        # Teleporting to a different zone clears BLK_FIELD_ACTORS on both banks
        other_zone, _ = save_factory.apply_conditions(bytes(raw), {"zone": 1671, "tile": "8,7"})
        for base in (save_factory.BB2_MAIN_OFFSET, save_factory.BB2_BACKUP_OFFSET):
            self.assertEqual(other_zone[base + act_off : base + act_off + act_sz], bytes(act_sz))

    def test_rail_replay_selects_the_saved_line_in_both_banks(self):
        raw = _make_synthetic_boundless_1m()
        cond = {"zone": 249, "rail_position": [14, 1, 0, -2, 12]}
        updated, _ = save_factory.apply_conditions(raw, cond)
        offset = save_factory.BB2_BLOCKS[save_factory.BLK_PLAYER][0] + 0x80
        for base in (save_factory.BB2_MAIN_OFFSET, save_factory.BB2_BACKUP_OFFSET):
            self.assertEqual(struct.unpack_from("<HBBhHhBB", updated, base + offset + 16),
                             (14, 1, 0, -2, 12, 0, 1, 0))
        with self.assertRaises(ValueError):
            save_factory.apply_conditions(raw, dict(cond, tile=[1, 2]))

    def test_settings_registry_auto_discovers_3ds_and_scales_to_new_options(self):
        # 1. Verify live auto-discovery from patches/port/0002-nitro-platform-fs-os-options.patch
        pdefs = settings_registry.load_port_settings(use_cache=False)
        for expected in ("fps_counter", "smooth3d", "sprite_style", "ui_theme", "accent_theme", "livesync_autostart"):
            self.assertIn(expected, pdefs)

        # 2. Verify a hypothetical newly-added C option scales automatically with zero Python edits
        fake_patch = """
+    TAG_FUTURE_SHADER = 0x0099u,
+    [NITRO_OPT_FUTURE_SHADER] = { "future_shader", TAG_FUTURE_SHADER, 4, 1 },
"""
        parsed = settings_registry.parse_port_settings_from_text(fake_patch)
        self.assertIn("future_shader", parsed)
        self.assertEqual(parsed["future_shader"].tag, 0x0099)
        self.assertEqual(parsed["future_shader"].values, 4)

        save_vals, port_vals = settings_registry.partition_settings(
            {"future_shader": "3", "ui_theme": "w2", "bag_autosort": "off"},
            port_defs={**pdefs, **parsed},
        )
        self.assertEqual(port_vals["future_shader"], 3)
        self.assertEqual(save_vals["ui_theme"], 1)
        self.assertEqual(port_vals["ui_theme"], 1)
        self.assertEqual(save_vals["bag_autosort"], 0)

        # 3. Verify CRC32 binary settings.bin round-trip
        blob = settings_registry.encode_settings_bin(port_vals, port_defs={**pdefs, **parsed})
        decoded = settings_registry.decode_settings_bin(blob, port_defs={**pdefs, **parsed})
        self.assertEqual(decoded["future_shader"], 3)
        self.assertEqual(decoded["ui_theme"], 1)

    def test_full_pk5_party_slot_decrypt_edit_checksum_and_roundtrip(self):
        raw = _make_synthetic_boundless_1m()
        sk, spec = save_factory.parse_party_slot_spec(
            "0:species=248:ability=45:item=270:moves=444,242,89,349:level=55:nature=3:ivs=31:max_hp=220:hp=180:atk=190"
        )
        self.assertEqual(sk, "0")
        patched, summary = save_factory.apply_conditions(raw, {"party_slots": {sk: spec}})
        self.assertEqual(summary["dexext_slots_resigned"], 1)

        # Decrypt party[0] in main bank and verify every Block A / Block B / battle-stats field + u16 checksum!
        p_off = save_factory.BB2_MAIN_OFFSET + save_factory.BB2_BLOCKS[save_factory.BLK_PARTY][0] + 8
        buf = bytearray(patched[p_off : p_off + 220])
        pid, blocks = save_factory._pk5_decrypt_blocks(buf, 0)
        self.assertEqual(struct.unpack_from("<H", blocks["A"], 0x00)[0], 248)  # Tyranitar
        self.assertEqual(struct.unpack_from("<H", blocks["A"], 0x02)[0], 270)  # Life Orb
        self.assertEqual(blocks["A"][0x0D], 45)                                 # Sand Stream
        self.assertEqual(list(struct.unpack_from("<4H", blocks["B"], 0x00)), [444, 242, 89, 349])
        self.assertEqual(blocks["B"][0x19], 3)                                  # Adamant
        self.assertEqual(struct.unpack_from("<I", blocks["B"], 0x10)[0] & 0x3FFFFFFF, (31 << 0) | (31 << 5) | (31 << 10) | (31 << 15) | (31 << 20) | (31 << 25))

        # Independently check pk5 u16 checksum matches stored checksum @ +0x06
        stored_csum = struct.unpack_from("<H", buf, 6)[0]
        raw_dec = bytearray(buf[0x08:0x88])
        save_factory._pk5_crypt_range(raw_dec, 0, 0x80, stored_csum)
        self.assertEqual(sum(struct.unpack("<64H", raw_dec)) & 0xFFFF, stored_csum)

        # Verify battle stats block
        save_factory._pk5_crypt_range(buf, 0x88, 0x54, pid)
        self.assertEqual(buf[0x8C], 55)
        self.assertEqual(struct.unpack_from("<HH", buf, 0x8E), (180, 220))
        self.assertEqual(struct.unpack_from("<H", buf, 0x92)[0], 190)

    def test_fast_battles_and_instant_ui_toggle_independently_with_speed_master(self):
        raw = _make_synthetic_boundless_1m()
        cfg_off = save_factory.BB2_MAIN_OFFSET + save_factory.BB2_BLOCKS[save_factory.BLK_TRAINER][0]

        def _opts(save_bytes: bytes) -> int:
            pad2 = struct.unpack_from("<H", save_bytes, cfg_off + 2)[0]
            self.assertEqual(pad2 & 7, 1)
            return (pad2 >> 3) & 0x1FFF

        p_ui_only, _ = save_factory.apply_conditions(raw, {"instant_ui": True, "fast_battles": False})
        self.assertEqual(_opts(p_ui_only) & 0x003F, 0x000F)  # master + instant text/HP/EXP, fast battles OFF

        p_default_touched, _ = save_factory.apply_conditions(raw, {"battle_info": True})
        self.assertEqual(_opts(p_default_touched) & 0x003F, 0x0021)  # Fast Battles defaults ON (master + bit 5), Instant UI OFF

        p_both, _ = save_factory.apply_conditions(p_ui_only, {"fast_battles": True})
        self.assertEqual(_opts(p_both) & 0x003F, 0x002F)  # master + instant UI + fast battles ON, overworld OFF

        p_fast_only, _ = save_factory.apply_conditions(p_both, {"instant_ui": False})
        self.assertEqual(_opts(p_fast_only) & 0x003F, 0x0021)  # master + fast battles ON only

        p_neither, _ = save_factory.apply_conditions(p_fast_only, {"fast_battles": False})
        self.assertEqual(_opts(p_neither) & 0x003F, 0x0000)  # master cleared when both are OFF


if __name__ == "__main__":
    unittest.main()
