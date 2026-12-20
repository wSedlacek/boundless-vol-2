#!/usr/bin/env python3
"""ROM-free unit tests for save_converter.py, save_editor.py, and collect_saves.py."""
from __future__ import annotations

import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for _p in (str(ROOT), str(ROOT / "tools"), str(ROOT / "tools" / "port")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import collect_saves  # noqa: E402
import save_converter  # noqa: E402
import save_editor  # noqa: E402
import save_factory  # noqa: E402
import save_image  # noqa: E402


def _make_synthetic_vanilla_512k(*, save_count: int = 7) -> bytes:
    """Build a minimal, CRC-valid 512 KiB vanilla BW2 save completely ROM-free."""
    buf = bytearray(b"\xFF" * save_factory.SAVE_SIZE_VANILLA)
    for bank_i, base in enumerate((0, save_image.COPY_BYTES)):
        sc = save_count - bank_i
        buf[base : base + save_image.SAVE_BYTES] = bytes(save_image.SAVE_BYTES)
        # Trainer block (27): OT name "HILBERT", TID=12345, SID=54321
        tr_off = base + save_image.BLOCKS[save_factory.BLK_TRAINER][0]
        buf[tr_off + 0x04 : tr_off + 0x14] = save_editor.encode_gen5_str("HILBERT", 0x10)
        struct.pack_into("<HH", buf, tr_off + 0x14, 12345, 54321)

        # Player location (28): Aspertia City (427) @ (15.5, 0, 20.5)
        loc_off = base + save_image.BLOCKS[save_factory.BLK_PLAYER][0] + 0x80
        struct.pack_into("<H", buf, loc_off, 427)
        struct.pack_into("<iii", buf, loc_off + 4, int(15.5 * 65536), 0, int(20.5 * 65536))

        # Party (26): 1 Snivy Lv 5
        party_off = base + save_image.BLOCKS[save_factory.BLK_PARTY][0]
        buf[party_off + 4] = 1
        mon = save_editor.build_pk5(495, level=5, moves=[33, 43], tid=12345, sid=54321)
        buf[party_off + 8 : party_off + 8 + 220] = mon

        # Stock Pokédex (54): mark Bulbasaur (#1) and Snivy (#495) seen/owned
        dex_off = base + save_converter.STOCK_DEX_OFFSET
        buf[dex_off + 8 + 0] |= 1 << 0          # species 1 bit 0
        buf[dex_off + 8 + (494 >> 3)] |= 1 << (494 & 7)  # species 495 bit 494

        # Seal all 73 blocks + footer
        for idx, (off, sz) in enumerate(save_image.BLOCKS):
            csum = save_image.crc(buf[base + off : base + off + sz])
            struct.pack_into("<HH", buf, base + off + sz, sc & 0xFFFF, csum)
            struct.pack_into("<H", buf, base + save_image.CRC_OFFSET + idx * 2, csum)
        table = buf[base + save_image.CRC_OFFSET : base + save_image.CRC_OFFSET + save_image.CRC_BYTES]
        footer_crc = save_image.crc(table)
        struct.pack_into(
            "<IIIHH",
            buf,
            base + save_image.SAVE_BYTES - 16,
            sc,
            save_image.SAVE_BYTES,
            save_image.MAGIC,
            0,
            footer_crc,
        )
    return bytes(buf)


class TestSaveEditorAndConverter(unittest.TestCase):
    def setUp(self) -> None:
        self.vanilla_512k = _make_synthetic_vanilla_512k()

    def test_convert_vanilla_512k_to_boundless_1m_and_back_and_dsv(self) -> None:
        ver512 = save_converter.verify_save(self.vanilla_512k)
        self.assertTrue(ver512["valid"])
        self.assertEqual(ver512["format"], "vanilla-512k")

        # 512 KiB -> 1 MiB Boundless
        bb2_1m, rep_up = save_converter.convert_save(self.vanilla_512k, "boundless-1m")
        self.assertEqual(len(bb2_1m), save_factory.SAVE_SIZE_BOUNDLESS)
        self.assertTrue(rep_up["verification"]["valid"])
        self.assertTrue(rep_up["verification"]["dexext_slots"][0]["valid"])
        self.assertEqual(rep_up["verification"]["dexext_slots"][1]["state"], "erased")

        # Confirm stock dex bits synced into B2DEXEXT payload (bit sp, not sp-1)
        dexext_payload = bb2_1m[0x80000 + 0x80 : 0x80000 + 0x80 + 0x44E0]
        self.assertTrue((dexext_payload[1 >> 3] >> (1 & 7)) & 1)       # Bulbasaur
        self.assertTrue((dexext_payload[495 >> 3] >> (495 & 7)) & 1)   # Snivy

        # 1 MiB -> DeSmuME .dsv -> 1 MiB round-trip
        dsv_1m, rep_dsv = save_converter.convert_save(bb2_1m, "dsv-1m")
        self.assertEqual(len(dsv_1m), save_factory.SAVE_SIZE_BOUNDLESS + save_converter.DESMUME_FOOTER_SIZE)
        self.assertTrue(dsv_1m.endswith(save_converter.DESMUME_FOOTER_MAGIC))
        self.assertTrue(rep_dsv["verification"]["valid"])

        raw_back, _ = save_converter.convert_save(dsv_1m, "3ds")
        self.assertEqual(raw_back, bb2_1m)

        # 1 MiB -> 512 KiB vanilla downgrade
        back_512k, rep_down = save_converter.convert_save(bb2_1m, "vanilla-512k")
        self.assertEqual(len(back_512k), save_factory.SAVE_SIZE_VANILLA)
        self.assertTrue(rep_down["verification"]["valid"])

    def test_v1010_to_v110_migration_strips_legacy_tm_ids(self) -> None:
        bb2_1m, _ = save_converter.convert_save(self.vanilla_512k, "boundless-1m")
        # Inject a legacy >=639 item ID into stock TM pocket + a valid TM01 (328)
        buf = bytearray(bb2_1m)
        bag_off = save_factory.BB2_MAIN_OFFSET + save_factory.BB2_BLOCKS[save_factory.BLK_BAG][0]
        tm_off = bag_off + save_factory.BAG_POCKETS["tms"][0]
        struct.pack_into("<HH", buf, tm_off, 328, 1)
        struct.pack_into("<HH", buf, tm_off + 4, 700, 1)
        save_factory._reseal_boundless_1m(buf)

        migrated, rep = save_converter.convert_save(bytes(buf), "boundless-1m", from_v1010=True)
        self.assertTrue(rep["verification"]["valid"])
        info = save_editor.inspect_save(migrated)
        tm_ids = [e["id"] for e in info["bag"]["tms"]]
        self.assertEqual(tm_ids, [328])

    def test_pk5_roundtrip_and_shiny_gen9_species(self) -> None:
        idx = save_editor.get_index()
        spec = save_editor.parse_mon_spec(
            "Garchomp:lv=65:moves=Earthquake,Dragon Claw,Swords Dance,Rock Slide:"
            "item=Life Orb:nature=Jolly:ability=Rough Skin:ivs=31:evs=0,252,0,0,4,252:shiny=1",
            idx,
        )
        raw_mon = save_editor.build_pk5(
            species=spec["species"],
            level=spec["level"],
            moves=spec["moves"],
            ability=spec["ability"],
            item=spec["item"],
            nature=spec["nature"],
            ivs=spec["ivs"],
            evs=spec["evs"],
            shiny=spec["shiny"],
            tid=12345,
            sid=54321,
            index=idx,
        )
        self.assertEqual(len(raw_mon), 220)
        dec = save_editor.decode_pk5(raw_mon, 0, idx)
        self.assertEqual(dec["species"], 445)
        self.assertEqual(dec["level"], 65)
        self.assertTrue(dec["shiny"])
        self.assertEqual(dec["nature_name"], "Jolly")
        self.assertEqual(dec["item"], 270)
        self.assertEqual(dec["ability"], 24)
        self.assertEqual(dec["moves"], [89, 337, 14, 157])
        self.assertEqual(dec["ivs"], [31, 31, 31, 31, 31, 31])
        self.assertEqual(dec["evs"], [0, 252, 0, 0, 4, 252])
        self.assertGreater(dec["max_hp"], 200)

    def test_save_editor_location_party_bag_and_reseal(self) -> None:
        bb2_1m, _ = save_converter.convert_save(self.vanilla_512k, "boundless-1m")
        idx = save_editor.get_index()

        edited, summary = save_editor.edit_save(
            bb2_1m,
            zone="Castelia City",
            pos=(22.5, 0.0, 31.5),
            direction=1,
            add_mons=[
                save_editor.parse_mon_spec("Dragapult:lv=70:moves=Dragon Darts,Shadow Ball:item=Choice Scarf:nature=Timid", idx),
            ],
            set_mons={
                0: save_editor.parse_mon_spec("lv=20:shiny=1", idx),
            },
            give_items=[
                save_editor.parse_give_item_spec("Master Ball:10", idx),
                save_editor.parse_give_item_spec("Rare Candy:50", idx),
                save_editor.parse_give_item_spec("Sitrus Berry:15", idx),
            ],
            factory_conditions={"badges": 6, "money": 333333},
        )
        self.assertEqual(summary["banks_sealed"], 2)
        self.assertEqual(summary["dexext_slots_resigned"], 1)

        info = save_editor.inspect_save(edited)
        self.assertTrue(info["verification"]["valid"])
        self.assertEqual(info["location"]["pos"], [22.5, 0.0, 31.5])
        self.assertEqual(info["location"]["dir"], 1)
        self.assertEqual(info["badges"], 6)
        self.assertEqual(info["money"], 333333)
        self.assertEqual(info["party_count"], 2)
        self.assertEqual(info["party"][0]["level"], 20)
        self.assertTrue(info["party"][0]["shiny"])
        self.assertEqual(info["party"][1]["species_name"], "Dragapult")
        self.assertEqual(info["party"][1]["level"], 70)

        bag_items = {e["id"]: e["qty"] for e in info["bag"]["items"]}
        bag_meds = {e["id"]: e["qty"] for e in info["bag"]["medicine"]}
        bag_berries = {e["id"]: e["qty"] for e in info["bag"]["berries"]}
        self.assertEqual(bag_items[1], 10)
        self.assertEqual(bag_meds[50], 50)
        self.assertEqual(bag_berries[158], 15)

        # Remove slot 0 and confirm party compacts cleanly
        compacted, _ = save_editor.edit_save(edited, remove_slots=[0])
        info2 = save_editor.inspect_save(compacted)
        self.assertEqual(info2["party_count"], 1)
        self.assertEqual(info2["party"][0]["species_name"], "Dragapult")

    def test_collect_saves_register_in_temp_dir(self) -> None:
        bb2_1m, _ = save_converter.convert_save(self.vanilla_512k, "boundless-1m")
        with tempfile.TemporaryDirectory() as td:
            col_dir = Path(td)
            entry = collect_saves.register_save_bytes(
                col_dir,
                slug="unit-test-save",
                data=bb2_1m,
                source="unit-test",
                description="Temp test save",
                tags=["test", "boundless"],
            )
            self.assertEqual(entry["id"], "unit-test-save")
            self.assertEqual(entry["size_bytes"], save_factory.SAVE_SIZE_BOUNDLESS)
            self.assertTrue((col_dir / "unit-test-save.sav").is_file())
            cat = collect_saves.load_catalog(col_dir)
            self.assertIn("unit-test-save", cat["saves"])


if __name__ == "__main__":
    unittest.main()
