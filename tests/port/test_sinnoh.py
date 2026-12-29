"""ROM-free checks for Platinum field event and camera conversion."""

from collections import Counter
import struct
from unittest.mock import Mock, patch
import unittest

from tools.unwritten import import_sinnoh_maps as source
from tools.unwritten import (
    hgss_to_bw2_map as maps,
    sinnoh,
    sinnoh_backgrounds,
    sinnoh_canalave,
    sinnoh_climb,
    sinnoh_coronet,
    sinnoh_items,
    sinnoh_pastoria,
    sinnoh_scripts,
    sinnoh_snowpoint,
    sinnoh_trainers,
    sinnoh_twinleaf,
)
from tools.unwritten.sinnoh_actors import walk_frames
from tools.unwritten.field_events import script_entries
from tools.unwritten.story_scripts import ScriptBuilder, parse_entity_table


class SinnohFieldTests(unittest.TestCase):
    def test_lift_flags_are_literals_after_native_hybrid_operand_resolution(self):
        sb = ScriptBuilder()
        flag = sinnoh_canalave.PLATFORM_FLAGS + 12
        sb.flag_get(flag)
        sb.flag_set(flag)
        sb.flag_reset(flag)
        sb.flag_set(0x123)
        words = list(struct.unpack(f"<{len(sb.buf) // 2}H", sb.buf))
        for opcode in (0x25, 0x23, 0x24):
            store, local, value, command, operand = words[:5]
            self.assertEqual(
                (store, value, command, operand), (0x28, flag, opcode, local)
            )
            self.assertTrue(0x8000 <= local < 0x8062)
            words = words[6 if opcode == 0x25 else 5 :]
        self.assertEqual(words, [0x23, 0x123])

    def test_canalave_lift_endpoints_share_one_flag_even_on_the_same_floor(self):
        archive = Mock()
        paths = struct.pack(
            "<I8BHH", 296, 24, 0, 13, 24, 10, 13, 0, 1, 0, 0
        ) + struct.pack("<I8BHH", 295, 10, 20, 4, 14, 20, 4, 2, 2, 1, 0)
        archive.read.side_effect = {
            "canalave/paths.bin": paths,
            "canalave/floors.bin": bytes(4096),
        }.__getitem__
        data = {
            "zones": [
                dict(matrix=0, events=0) for _ in range(sinnoh_canalave.FLOORS[1])
            ],
            "events": [dict(objects=[], warps=[])],
            "prop_models": [296, 295, 300, 301, 302],
        }
        grid = struct.pack("<HH", 32, 32) + bytes(8192)
        lands = [
            maps.pack_bw2_wb_chunk(
                b"BMD0" + bytes(16), grid, bytes(4), strip_embedded_tex=False
            )
        ]
        locations = [(1, 1, [0], [0])]
        sinnoh_canalave.floor_maps(archive, data, lands, [bytes(12)], locations, 0)
        for level, ends in enumerate(
            ([(0, 24, 13, 0)], [(0, 24, 13, 1)], [(1, 10, 4, 1), (1, 14, 4, 0)], [])
        ):
            _, terrain, props = maps.unpack_bw2_wb_chunk(lands[locations[level][3][0]])
            self.assertEqual(
                struct.unpack_from("<4sI", terrain, len(grid)), (b"LIFT", len(ends))
            )
            entries = maps.unpack_bw2_props(props)[level:]
            for j, (prop, (number, x, z, reverse)) in enumerate(
                zip(entries, ends, strict=True)
            ):
                self.assertEqual(
                    struct.unpack_from("<HH", terrain, len(grid) + 8 + 4 * j),
                    (
                        sinnoh_canalave.PLATFORM_FLAGS + number,
                        z * 32 + x + (reverse << 15),
                    ),
                )
                self.assertEqual(
                    (prop["x"], prop["y"], prop["z"]),
                    ((16 * x - 248) * 4096, level * 160 * 4096, (248 - 16 * z) * 4096),
                )

    def test_climbs_span_chunk_boundaries_and_skip_blocked_landings(self):
        tiles = {(31, 8): 0x4C, (32, 8): 0x4C, (33, 9): 0x4B, (33, 10): 0x4B}
        runs = list(sinnoh_climb.spans(tiles))
        self.assertEqual(
            runs, [((30, 8), (33, 8), (1, 0)), ((33, 8), (33, 11), (0, 1))]
        )
        table = {"bgs": []}
        layout = ((7, 8), 2, runs)

        def floor(x, z):
            return None if z == 11 else 32

        with patch.object(
            sinnoh_climb,
            "patch_gen5_dialogue_table",
            return_value=bytes(4),
        ):
            for zone in (7, 8):
                _, _, count = sinnoh_climb.install(
                    bytes.fromhex("13fd"), bytes(4), table, floor, zone, layout, 100
                )
                self.assertEqual(count, 1)
        self.assertEqual(
            [struct.unpack("<4H3i", row)[2:] for row in table["bgs"]],
            [(1, 0, 31, 8, 32), (2, 0, 32, 8, 32)],
        )

    def test_distortion_gaps_pair_opposite_permissions_across_chunks(self):
        left, right = bytearray(2048), bytearray(2048)
        left[2 * 31], right[0] = 0x5D, 0x5C
        left[2 * 14] = 0x5B
        archive = Mock()
        archive.read.side_effect = [left, right]
        table = {"bgs": []}
        sinnoh_coronet.gaps(
            archive,
            (2, 1, [1, 2], []),
            bytes.fromhex("13fd"),
            table,
            lambda x, z: 16,
            1500,
        )
        self.assertEqual(
            [struct.unpack("<4H3i", row)[2:] for row in table["bgs"]],
            [(1, 0, 31, 0, 16), (2, 0, 32, 0, 16)],
        )

    def test_snowpoint_snowballs_use_the_native_slide_collision_ids(self):
        objects = [[n, 118] + [0] * 10 + [n, 8] for n in range(1, 20)]
        table = {"npcs": []}

        def build():
            return sinnoh_snowpoint.gym(
                None,
                None,
                {"objects": objects},
                b"",
                b"",
                table,
                trainers={},
                floor=lambda x, z: 32,
            )

        with patch.object(sinnoh_snowpoint, "gym_battle", return_value=(b"", b"")):
            build()
            records = [struct.unpack("<12HIHHi", row) for row in table["npcs"]]
            self.assertEqual([row[0] for row in records], list(range(128, 147)))
            self.assertTrue(
                all(row[1] == 11118 and row[-1] == 32 * 4096 for row in records)
            )
            objects.pop()
            with self.assertRaisesRegex(ValueError, "snowball"):
                build()

    def test_reforged_map_types_and_room_overrides(self):
        scenes = sinnoh_backgrounds.terrain_scenes
        for zone, battle_type, row in (
            (47, 6, 152),
            (67, 6, 153),
            (449, 6, 80),
            (199, 9, 151),
            (510, 9, 5),
            (265, 10, 150),
            (582, 17, 21),
            (8, 7, 14),
            (335, 3, 6),
            (220, 4, 7),
            (584, 4, 7),
            (585, 4, 7),
        ):
            self.assertEqual(scenes(zone, battle_type)[:11], bytes([row] * 11), zone)
        self.assertEqual(sinnoh.battle_background(449, 4, "Celestic Town"), 8)

    def test_reforged_separates_land_water_and_sand_on_the_same_map(self):
        for zone, battle_type, expected in (
            (200, 0, (74, 74, 1, 74, 90, 1, 1, 1)),
            (203, 3, (84, 84, 6, 84, 6, 6, 6, 5)),
            (343, 0, (74, 74, 1, 74, 1, 1, 1, 1)),
            (356, 0, (71, 71, 1, 71, 87, 71, 1, 1)),
            (373, 1, (71, 71, 8, 71, 105, 108, 8, 6)),
            (406, 4, (99, 7, 7, 99, 138, 120, 7, 8)),
            (133, 6, (157, 157, 157, 157, 157, 157, 157, 4)),
            (366, 4, (71, 77, 77, 77, 77, 77, 77, 1)),
            (33, 2, (126, 126, 126, 126, 105, 126, 126, 4)),
        ):
            rows = sinnoh_backgrounds.terrain_scenes(zone, battle_type)
            self.assertEqual(
                tuple(rows[i] for i in (0, 1, 4, 5, 6, 8, 10, 11)), expected, zone
            )

    def test_pastoria_raises_only_walkway_gaps_and_preserves_the_exit(self):
        maps = sinnoh.maps
        permissions = bytearray(2048)
        permissions[2 * (32 * 4 + 6)] = 0x59
        terrain = maps.translate_per_to_bw2_sec1([[(0, 0)] * 32 for _ in range(32)])
        chunk = maps.pack_bw2_wb_chunk(
            b"BMD0" + bytes(16), terrain, strip_embedded_tex=False
        )
        for zone, level in sinnoh_pastoria.LEVELS.items():
            self.assertEqual(
                sinnoh_backgrounds.terrain_scenes(zone, 6)[:11], bytes([56] * 11)
            )
            for row in range(2):
                result = sinnoh_pastoria.water_chunk(
                    chunk, permissions, row, level, 385
                )
                _, grid, props = maps.unpack_bw2_wb_chunk(result)
                self.assertEqual(
                    round(maps.decode_bw2_sec1_tile(grid, 5, 4)["y_world"]), level
                )
                self.assertEqual(
                    maps.decode_bw2_sec1_tile(grid, 6, 4)["blocked"], level > 0
                )
                self.assertEqual(
                    round(
                        maps.decode_bw2_sec1_tile(grid, 13, 10 if row else 1)["y_world"]
                    ),
                    0,
                )
                self.assertEqual(
                    [p["y"] for p in maps.unpack_bw2_props(props)],
                    [] if row else [level * 4096],
                )

    def test_battle_terrain_preserves_special_locations_and_league_rooms(self):
        for place, kind, expected in [
            ("Eterna Forest", 3, 6),
            ("Oreburgh Mine", 3, 5),
            ("Mt. Coronet", 3, 4),
            ("Mt. Coronet", 2, 7),
            ("Route 228", 2, 10),
            ("Lake Verity", 3, 1),
            ("Twinleaf Town", 4, 9),
        ]:
            with self.subTest(place=place, kind=kind):
                self.assertEqual(sinnoh.battle_background(0, kind, place), expected)
        self.assertEqual(sinnoh.battle_background(185, 4, "Pokémon League"), 16)

    def test_distortion_upper_islands_preserve_the_lower_walkway(self):
        terrain = bytearray(
            struct.pack("<HH", 32, 32) + struct.pack("<HHI", 0, 0, 0x00810001) * 1024
        )
        struct.pack_into("<I", terrain, 8, 0x00800000)
        mask = bytearray(struct.pack("<H", 0x8000) * 1024)
        struct.pack_into("<HH", mask, 2, 0, 0x5B)
        grid, permissions = source.upper_platforms(terrain, bytes(2048), mask)
        self.assertEqual(grid[:12], terrain[:12])
        self.assertEqual(grid[28:], terrain[28:])
        self.assertEqual(permissions[4], 0x5B)
        self.assertTrue(maps.decode_bw2_sec1_tile(grid, 2, 0)["blocked"])
        island = maps.decode_bw2_sec1_tile(grid, 1, 0)
        self.assertFalse(island["blocked"])
        self.assertEqual(round(island["y_world"]), 144)
        struct.pack_into("<H", mask, 0, 0)
        with self.assertRaisesRegex(ValueError, "overlaps lower floor"):
            source.upper_platforms(terrain, bytes(2048), mask)

    def test_platform_gaps_take_nearest_original_plate_without_flooding_the_walkway(
        self,
    ):
        ground, water, gap = [
            source.maps.BdhcSample(y, 0, 1, 0, y != 0) for y in (16, 8, 0)
        ]
        heights = [[ground, gap, gap, water, gap]]
        source.platform_heights([[(0, 0)] * 4 + [(0, 128)]], heights)
        self.assertEqual(heights[0], [ground, ground, water, water, gap])

    def test_reforged_matrix_overrides_leave_shared_headers_and_variants_alone(self):
        arm9 = bytearray(0xEAEB0 + source.ZONE_COUNT * 24)
        for zone in (145, 146):
            struct.pack_into("<H", arm9, 0xEAEB0 + 24 * zone + 2, 125)
        for index, zone in enumerate((146, 198, 251, 256, 335, 458, 34127)):
            struct.pack_into("<HH", arm9, 0xEAE04 + index * 4, zone, 289 + index)
        zones = source.read_zones(arm9)
        self.assertEqual(zones[145]["matrix"], 125)
        self.assertEqual(zones[146]["matrix"], 289)
        self.assertEqual(zones[335]["matrix"], 293)
        self.assertEqual(zones[458]["matrix"], 294)
        struct.pack_into("<H", arm9, 0xEAE04, source.ZONE_COUNT)
        with self.assertRaises(ValueError):
            source.read_zones(arm9)

    def test_same_elevator_returns_to_each_entrance_and_preserves_door_indices(self):
        data = {
            "zones": [{"events": i} for i in range(4)],
            "events": [
                {"warps": [[1, 2, 1, 0, 0], [5, 6, 2, 0, 0]]},
                {"warps": [[2, 3, 2, 0, 0]]},
                {"warps": [[3, 6, 4095, 256, 0]]},
                {"warps": [[1, 1, 4095, 256, 0]]},
            ],
        }
        sinnoh.bind_return_rooms(data)
        doors = [data["events"][z["events"]]["warps"] for z in data["zones"]]
        self.assertEqual(doors[0][1][2:4], [2, 0])
        self.assertEqual(doors[2], [[3, 6, 0, 1, 0]])
        self.assertEqual(doors[1][0][2:4], [4, 0])
        self.assertEqual(doors[4], [[3, 6, 1, 0, 0]])
        self.assertEqual(doors[3], [[1, 1, 4095, 256, 0]])

    def test_actor_walk_cycle_uses_pose_numbers_instead_of_texture_order(self):
        sheet = source.maps.NitroTexSet()
        sheet.palette_data = bytes(range(32))
        sheet.texels = b"".join(bytes([i]) * 512 for i in range(1, 17))
        sheet.textures = sorted(
            (f"npc.{i + 1}", 0x2D200000 + i * 64, 0) for i in range(16)
        )
        pixels, palette = walk_frames(sheet)
        self.assertEqual(
            pixels[::512], bytes([1, 2, 4, 5, 6, 8, 9, 10, 12, 13, 14, 16])
        )
        self.assertEqual(palette, sheet.palette_data)

    def test_hero_palette_keeps_transparent_pixels_separate_from_opaque_black(self):
        sheet = source.maps.NitroTexSet()
        sheet.palette_data = bytes(64)
        sheet.textures = [(f"hero.{i + 1}", 0x31200000 + i * 128, 0) for i in range(16)]
        sheet.texels = bytes(range(32)) * 512
        pixels, palette = walk_frames(sheet)
        self.assertEqual((len(pixels), len(palette)), (6144, 32))
        for i, byte in enumerate(pixels):
            self.assertEqual(byte & 15 == 0, i % 16 == 0)
            self.assertNotEqual(byte >> 4, 0)

    def test_compressed_names_cross_word_boundaries(self):
        # Two nine-bit letters and a terminator split across 15-bit words.
        bits = 0x12B | (0x14C << 9) | (511 << 18)
        words = [0xF100, bits & 0x7FFF, bits >> 15, 0xFFFF]
        self.assertEqual(sinnoh_trainers.trainer_name(words), "Ah")
        with self.assertRaises(ValueError):
            sinnoh_trainers.trainer_name(words[:2])

    def test_reforged_party_keeps_forms_and_tr3d_profiles(self):
        header = bytes([4, 2, 0, 1]) + bytes(16)
        stats = bytes(range(1, 13))
        member = (
            struct.pack("<6H4B", 422 | 1 << 10, 155, 1, 2, 3, 4, 7, 13, 1, 0) + stats
        )
        meta, party, profile = sinnoh_trainers.convert_party(header, member)
        self.assertEqual(meta[:4], bytes((3, 2, 0, 1)))
        self.assertEqual(
            struct.unpack("<BB8H", party)[1:], (32, 7, 422, 1, 155, 1, 2, 3, 4)
        )
        self.assertEqual(profile, (bytes([7, 13]) + stats + bytes(82)) * 3)
        for traits, expected in ((4, 0x11), (5, 0x21), (8, 0x12)):
            forced = member[:14] + bytes([traits]) + member[15:]
            self.assertEqual(
                sinnoh_trainers.convert_party(header, forced)[1][1], expected
            )
        for bad in (member[:-1], member + member, bytes(28)):
            with self.assertRaises(ValueError):
                sinnoh_trainers.convert_party(header, bad)

    def test_barry_selects_from_the_same_briefcase_and_uses_native_moves(self):
        member = struct.pack("<BB8H", 255, 16, 5, 387, 0, 0, 33, 110, 0, 0)
        for team, species in ((851, 910), (852, 393), (850, 977)):
            moves = {species: struct.pack("<8H", 33, 1, 670, 5, 52, 6, 65535, 65535)}
            party = sinnoh_trainers.rival_party(team, member, moves)
            self.assertEqual(
                struct.unpack("<BB8H", party),
                (255, 16, 5, species, 0, 0, 33, 670, 0, 0),
            )
        with self.assertRaises(ValueError):
            sinnoh_trainers.rival_party(850, member * 2, {})

    def test_dawn_keeps_the_remaining_starter_in_both_tag_battles(self):
        self.assertEqual(tuple(sinnoh_trainers.AIDE_TEAMS), (618, 616, 617))
        self.assertEqual(tuple(sinnoh_trainers.WAREHOUSE_TEAMS), (624, 625, 626))
        for player, rival, aide, evolved in zip(
            sinnoh_trainers.CHOICES,
            sinnoh_trainers.BARRY_TEAMS.values(),
            sinnoh_trainers.AIDE_TEAMS.values(),
            sinnoh_trainers.WAREHOUSE_TEAMS.values(),
            strict=True,
        ):
            self.assertEqual({player, rival, aide}, set(sinnoh_trainers.CHOICES))
            self.assertEqual(evolved[0], aide[0] + 1)

    def test_rival_portrait_places_all_six_objects_without_bleeding_into_padding(self):
        from tools.port.banner3d.bnr import lz11, unlz11

        template = [lz11(bytes(3248)), lz11(bytes(16448)), *([b"cell"] * 5), bytes(72)]
        tiles = b"".join(bytes([i + 1]) * 32 for i in range(100))
        palette = bytes(range(32))
        result = sinnoh_trainers.portrait_files(template, tiles + palette)
        self.assertEqual(unlz11(result[0])[48:], tiles)
        self.assertEqual(result[2:7], template[2:7])
        self.assertEqual(result[7][40:], palette)
        pixels = unlz11(result[1])[48:16432]
        for row, first, right in ((0, 1, 65), (32, 33, 73), (64, 81, 97), (72, 85, 99)):
            line = pixels[row * 128 : (row + 1) * 128]
            self.assertEqual((line[0], line[32]), (first, right))
            self.assertEqual(line[40:], bytes(88))
        self.assertEqual(pixels[80 * 128 :], bytes(48 * 128))

    def test_route_203_changes_only_barrys_last_slot_and_uses_level_nine_moves(self):
        teammates = bytes(range(90))
        for team, original, species in (
            (248, 390, 910),
            (249, 393, 393),
            (247, 387, 977),
        ):
            member = struct.pack("<BB8H", 255, 16, 9, original, 0, 155, 33, 110, 0, 0)
            moves = {species: struct.pack("<8H", 33, 1, 45, 6, 52, 9, 99, 10)}
            party = sinnoh_trainers.rival_party(team, teammates + member, moves)
            self.assertEqual(party[:90], teammates)
            self.assertEqual(
                struct.unpack("<BB8H", party[90:]),
                (255, 16, 9, species, 0, 155, 33, 45, 52, 0),
            )
            with self.assertRaises(ValueError):
                sinnoh_trainers.rival_party(team, member + teammates, moves)

    def test_barry_keeps_the_correct_starter_at_each_evolution(self):
        for team, original, evolution, level in (
            (471, 391, 911, 27),
            (472, 394, 394, 27),
            (470, 388, 978, 27),
            (474, 392, 912, 36),
            (475, 395, 395, 36),
            (473, 389, 975, 36),
            (477, 392, 912, 38),
            (478, 395, 395, 38),
            (476, 389, 975, 38),
            (619, 392, 912, 44),
            (620, 395, 395, 44),
            (607, 389, 975, 44),
            (480, 392, 912, 51),
            (481, 395, 395, 51),
            (479, 389, 975, 51),
            (924, 392, 912, 56),
            (925, 395, 395, 56),
            (923, 389, 975, 56),
            (838, 392, 912, 65),
            (839, 395, 395, 65),
            (837, 389, 975, 65),
        ):
            member = struct.pack(
                "<BB8H", 255, 16, level, original, 0, 155, 33, 110, 0, 0
            )
            party = sinnoh_trainers.rival_party(
                team,
                bytes(90) + member,
                {evolution: struct.pack("<4H", 45, level, 50, level + 1)},
            )
            self.assertEqual(
                struct.unpack_from("<BB8H", party, 90),
                (255, 16, level, evolution, 0, 155, 45, 0, 0, 0),
            )

    def test_pickup_only_accepts_single_item_calls_to_the_common_handler(self):
        start = 328 * 4 + 2
        raw = bytearray(start + 22)
        struct.pack_into("<I", raw, 0, start - 4)
        struct.pack_into("<I", raw, 327 * 4, start + 20 - 328 * 4)
        struct.pack_into("<7HiH", raw, start, 40, 0x8008, 17, 40, 0x8009, 1, 22, 2, 2)
        self.assertEqual(sinnoh_items.pickup(raw, 0), 17)
        for offset in (0, 2, 6, 8, 10, 12, 14, 18):
            broken = raw.copy()
            broken[start + offset] ^= 1
            with self.assertRaises(ValueError):
                sinnoh_items.pickup(broken, 0)

    def test_service_detection_requires_both_counter_role_and_source_script(self):
        prefix = struct.pack("<IH", 2, 0xFD13)
        nurse = prefix + struct.pack("<6H", 40, 0x8007, 1, 20, 2002, 2)
        mart = prefix + struct.pack(
            "<11H", 73, 1500, 96, 104, 20, 2019, 53, 0x147, 1, 97, 2
        )
        for raw, model, expected in ((nurse, 26, "nurse"), (mart, 25, 25)):
            self.assertEqual(sinnoh_scripts.counter_service(raw, 1, model), expected)
            self.assertIsNone(sinnoh_scripts.counter_service(raw, 1, 51 - model))
            self.assertIsNone(sinnoh_scripts.counter_service(raw[:-2], 1, model))

    def test_solid_tile_trainer_uses_only_the_facing_tile_for_height(self):
        archive = Mock()
        archive.read.return_value = b""
        trainer = [3, 12, 15, 1, 0, 3258, 1, 4, 0, 0, 0, 0, 12, 9, 0, 0]
        floor = {(12, 10): 16, (12, 8): 32}
        actors, _, _, count, _ = sinnoh_scripts.compile_zone(
            archive,
            {"script": 0, "text": 0},
            [trainer, [*trainer[:6], 2, *trainer[7:]]],
            lambda x, z: floor.get((x, z)),
            Counter(),
            {3258: 2306},
            actor_ids={12},
        )
        self.assertEqual(count, 1)
        self.assertEqual(struct.unpack_from("<HHi", actors[0], 28), (12, 9, 16 * 4096))

    def test_route_trainer_sight_and_talk_share_one_defeat_bit(self):
        archive = Mock()
        archive.read.return_value = b""
        trainer = [0, 4, 15, 1, 0, 3002, 1, 5, 0, 0, 0, 0, 12, 15, 0, 1]
        actors, script, _, count, _ = sinnoh_scripts.compile_zone(
            archive,
            {"script": 0, "text": 0},
            [trainer],
            lambda x, z: 16,
            Counter(),
            {3002: 2050},
            actor_ids={4},
        )
        self.assertEqual(count, 1)
        self.assertEqual(
            struct.unpack_from("<7H", actors[0], 6), (1, 0, 1, 1, 5, 2050, 2)
        )
        first, second = script_entries(script)
        approach = struct.pack("<3H", 0x80, 0, 0x81)
        self.assertNotIn(approach, script[first:second])
        self.assertIn(approach, script[second:])
        for code in (script[first:second], script[second:]):
            check = code.index(struct.pack("<3H", 0x97, 2050, 0x8010))
            battle = code.index(struct.pack("<2H", 0x85, 2050))
            win = code.index(struct.pack("<2H", 0x95, 2050))
            self.assertLess(check, battle)
            self.assertLess(battle, win)

    def test_marsh_and_haunted_floors_use_land_encounters(self):
        maps = sinnoh.maps
        codes = (0x000B, 0x007B, 0x13A7, 0x3317, 0x3417, 0x1317, 0xB317, 0x93A7)
        permissions = struct.pack("<8H", *codes) + bytes(2032)
        terrain = (
            struct.pack("<2H", 32, 32)
            + b"".join(
                struct.pack("<HHI", 0, 0, 0x00810001 if code & 0x8000 else 0x00800000)
                for code in codes
            )
            + bytes(8 * (1024 - len(codes)))
        )
        wb = maps.pack_bw2_wb_chunk(
            b"BMD0" + bytes(16), terrain, strip_embedded_tex=False
        )
        for scenery in (False, True):
            grid = sinnoh.top_terrain(sinnoh.field_chunk(wb, permissions, 0, scenery))
            flags = [
                maps.decode_bw2_sec1_tile(grid, x, 0)["tile_flags"] & 7
                for x in range(8)
            ]
            self.assertEqual(flags, [1] * 8 if scenery else [4, 4, 4, 4, 4, 0, 1, 1])

    def test_surf_only_jumps_marked_banks_on_playable_chunks(self):
        maps = sinnoh.maps
        permissions = struct.pack("<4H", 0x9510, 0x9515, 0x8015, 0x9500) + bytes(2040)
        terrain = (
            struct.pack("<2H", 32, 32) + struct.pack("<HHI", 0, 0, 0x00810001) * 1024
        )
        wb = maps.pack_bw2_wb_chunk(
            b"BMD0" + bytes(16), terrain, strip_embedded_tex=False
        )
        for scenery in (False, True):
            grid = sinnoh.top_terrain(sinnoh.field_chunk(wb, permissions, 0, scenery))
            tiles = [maps.decode_bw2_sec1_tile(grid, x, 0) for x in range(4)]
            self.assertTrue(all(t["blocked"] for t in tiles))
            self.assertEqual(
                [t["tile_class"] for t in tiles],
                [1] * 4 if scenery else [0x41, 0x41, 1, 1],
            )

    def test_bridge_preserves_deck_props_and_separate_walkable_road(self):
        maps = sinnoh.maps
        model = b"BMD0" + bytes(16)
        terrain = (
            struct.pack("<2H", 32, 32) + struct.pack("<HHI", 0, 0, 0x00800000) * 1024
        )
        wb = maps.pack_bw2_wb_chunk(model, terrain, strip_embedded_tex=False)
        lower = {"17": (-32, 0, 1, 0)}
        chunk = sinnoh.field_chunk(wb, bytes(2048), 0, False, lower)
        magic, count, start, base, top, props, end = struct.unpack_from("<2sH5I", chunk)
        self.assertEqual((magic, count, start, end), (b"GC", 4, 24, len(chunk)))
        self.assertEqual(chunk[start:base], model)
        self.assertEqual(chunk[props:end], bytes(4))
        self.assertEqual(sinnoh.top_terrain(chunk), terrain)
        self.assertEqual(chunk[base:top][: 4 + 17 * 8], terrain[: 4 + 17 * 8])
        tile = maps.decode_bw2_sec1_tile(chunk[base:top], 17, 0)
        self.assertFalse(tile["blocked"])
        self.assertAlmostEqual(tile["y_world"], -32, delta=0.1)

        permissions = bytearray(2048)
        permissions[2 * 17] = 0x71
        deck = sinnoh.field_chunk(wb, permissions, 0, False, lower)
        self.assertEqual(deck[base:top], chunk[base:top])
        self.assertEqual(
            struct.unpack_from("<I", deck, top + 8 + 17 * 8)[0], 0x00800020
        )

    def test_indoor_camera_ignores_empty_space_outside_walls(self):
        permissions = bytearray(2048)
        for z in range(12):
            for x in range(13):
                if x in (0, 12) or z in (0, 11):
                    permissions[2 * (z * 32 + x) + 1] = 128
        bounds = sinnoh.camera_bounds(permissions, [(6, 10, 411, 1, 0)])
        self.assertEqual(struct.unpack("<7i", bounds), (1, 1, 0, 96, 112, 60, 132))
        self.assertIsNone(sinnoh.camera_bounds(permissions, []))

    def test_scroll_after_one_line_starts_a_full_page(self):
        self.assertEqual(
            sinnoh_scripts.dialogue([0x12B, 0x25BC, 0x12C, 0xE000, 0x12D, 0xFFFF]),
            "A[PAGE]B\nC",
        )
        with self.assertRaises(sinnoh_scripts.Unsupported):
            sinnoh_scripts.dialogue([0xFFFE, 0x12B, 0xFFFF])

    def test_name_buffers_are_local_to_each_script(self):
        words = [0xFFFE, 0x103, 2, 0, 0, 0x25BC, 0xFFFE, 0x103, 2, 1, 0, 0xFFFF]
        self.assertEqual(
            sinnoh_scripts.dialogue(words, names=("Barry", "[HILBERT]")),
            "Barry[PAGE][HILBERT]",
        )
        for names in ((), ("[HILBERT]",)):
            with self.assertRaises(sinnoh_scripts.Unsupported):
                sinnoh_scripts.dialogue(words, names=names)
        with self.assertRaises(sinnoh_scripts.Unsupported):
            sinnoh_scripts.dialogue(words[:4] + [0xFFFF], names=("Barry",))

    def test_bedroom_resolves_only_the_taken_movement_call(self):
        for value in (0, 1):
            header = struct.pack("<IH", 2, 0xFD13)
            assign = struct.pack("<3H", 40, 0x4000, value)
            call = struct.pack("<4HBi", 17, 0x4000, 1, 29, 1, 2)
            end = struct.pack("<H", 2)
            move = struct.pack("<HHiHH", 94, 0, 4, 95, 27)
            steps = struct.pack("<4H", 18, 3, 254, 0)
            raw = header + assign + call + end + move + steps
            sb = Mock()
            sinnoh_twinleaf.home_scene(sb, raw, 1, [])
            self.assertEqual(sb.actor_move.call_count, value)
            self.assertEqual(sb.actor_move_wait.call_count, value)
            sb.halt.assert_called_once()
            if value:
                self.assertEqual(sb.actor_move.call_args.args[1][0][1], 3)
                with self.assertRaises(ValueError):
                    sinnoh_twinleaf.home_scene(Mock(), raw[:-4], 1, [])

    def test_home_progression_tracks_two_distinct_downstairs_events(self):
        for value, stage in ((1, 3), (2, 4)):
            script = struct.pack("<IH6H", 2, 0xFD13, 96, 40, 0x40A4, value, 97, 2)
            sb = Mock()
            sinnoh_twinleaf.home_scene(sb, script, 1, [])
            sb.work_set_const.assert_called_once_with(sinnoh_twinleaf.OPENING, stage)
            sb.actors_unpause.assert_called_once()
            sb.halt.assert_called_once()

    def test_rival_gate_covers_every_lane_until_barry_leaves(self):
        archive = Mock()
        events = {
            "triggers": [(4, 108, 867, 8), (2, 105, 876, 1)],
            "objects": [
                [],
                [],
                [2, 148] + [0] * 10 + [105, 875],
                [3, 10] + [0] * 10 + [108, 869],
            ],
        }
        table = {"npcs": [bytes(36)], "triggers": []}

        def words(bank, index):
            if index == 0:
                return [
                    0xFFFE,
                    0xFF01,
                    1,
                    200,
                    0x12B,
                    0xFFFE,
                    0xFF01,
                    1,
                    100,
                    0x25BC,
                    0xFFFF,
                ]
            return [0x12B, 0xFFFF]

        with (
            patch.object(sinnoh_twinleaf, "message_words", words),
            patch.object(sinnoh_twinleaf, "_move_group"),
            patch.object(sinnoh_twinleaf, "entry_offset", return_value=0),
        ):
            body, _ = sinnoh_twinleaf.town(
                archive,
                {"script": 0, "text": 0},
                events,
                b"\x13\xfd",
                sinnoh_scripts._empty_text_bank(),
                table,
            )
        door, *road = [struct.unpack("<11H", record) for record in table["triggers"]]
        self.assertEqual(door[1:3], (4, sinnoh_twinleaf.OPENING))
        self.assertEqual(door[5:7], (105, 876))
        self.assertEqual(len(road), 16)
        self.assertEqual(
            {(r[1], r[5], r[6]) for r in road},
            {(stage, x, 867) for stage in (4, 5) for x in range(108, 116)},
        )
        self.assertEqual(len({r[0] for r in road}), 8)
        self.assertTrue(
            all(r[2] == sinnoh_twinleaf.OPENING and r[9] == 16 for r in road)
        )
        self.assertEqual(len(script_entries(body)), 10)

    def test_movement_relocates_only_the_expected_scene_actor(self):
        raw = struct.pack("<HHi6H", 94, 3, 0, 71, 1, 13, 1, 254, 0)
        self.assertEqual(sinnoh_twinleaf.movement(raw, 0, 3, 9), (9, [(13, 1)]))
        with self.assertRaises(ValueError):
            sinnoh_twinleaf.movement(raw, 0, 2, 9)
        with self.assertRaises(ValueError):
            sinnoh_twinleaf._move_group(Mock(), raw, 0, 3, 9)

    def test_scenery_shares_scripts_and_respects_adjacent_floor_height(self):
        archive = Mock()
        archive.read.return_value = bytes.fromhex(
            "0200000013fd4900dc0560002c00003100340061000200"
        )
        background = [
            [1, kind, x, 0, 2, 0, 0, 0, direction, 0]
            for kind, x, direction in [(0, 1, 0), (0, 2, 0), (0, 3, 4), (2, 4, 0)]
        ]
        with patch.object(
            sinnoh_scripts,
            "message_words",
            return_value=[0x12B, 0xFFFF],
        ):
            _, body, _, _, scenery = sinnoh_scripts.compile_zone(
                archive,
                {"script": 0, "text": 0},
                [],
                lambda x, z: 16 if z == 3 else 0,
                Counter(),
                {},
                background,
                actor_ids=set(),
            )
        self.assertEqual(len(script_entries(body)), 1)
        self.assertEqual(len(scenery), 2)
        for x, record in enumerate(scenery, 1):
            self.assertEqual(struct.unpack("<4H3i", record), (1, 0, 0, 0, x, 2, 16))

    def test_dialogue_cannot_drop_a_story_command_or_loop(self):
        prefix = bytes.fromhex("0200000013fd600068002c000131003400")
        self.assertEqual(
            sinnoh_scripts.conversation(prefix + bytes.fromhex("61000200"), 1),
            [96, 104, (44, 1), 49, 52, 97],
        )
        for tail in ["1e00040061000200", "1600faffffff"]:
            with self.assertRaises(sinnoh_scripts.Unsupported):
                sinnoh_scripts.conversation(prefix + bytes.fromhex(tail), 1)

    def test_encounter_slots_keep_levels_and_species(self):
        raw = bytearray(424)
        for pos, count in [(0, 12), (204, 5), (380, 5)]:
            struct.pack_into("<I", raw, pos, 15)
            for i in range(count):
                struct.pack_into(
                    "<II", raw, pos + 4 + 8 * i, 5 if not pos else 0x050A, 25 + i
                )
        struct.pack_into("<4I", raw, 108, 427, 406, 163, 41)
        table = source.convert_encounters(raw)
        for offset, pair in [(8, (27, 28)), (56, (427, 406)), (104, (163, 41))]:
            for slot in range(12):
                species = pair[slot - 2] if slot in (2, 3) else 25 + slot
                self.assertEqual(
                    struct.unpack_from("<HBB", table, offset + 4 * slot),
                    (species, 5, 5),
                )
        for invalid in (0, 494):
            struct.pack_into("<I", raw, 120, invalid)
            with self.assertRaisesRegex(ValueError, "timed encounter"):
                source.convert_encounters(raw)
        self.assertEqual(len(table), 232)
        self.assertEqual(table[:8], bytes([15, 0, 0, 15, 0, 15, 0, 0]))
        self.assertEqual(table[52:56], bytes([36, 0, 5, 5]))
        for pos in (152, 192):
            self.assertEqual(table[pos : pos + 4], bytes([25, 0, 5, 10]))

    def test_coronet_keeps_fishing_tile_order_across_gaps(self):
        tiles = list(range(576, 840)) + list(range(1400, 1664))
        lake = struct.pack("<3I528H", 2, 228, 300, *tiles)
        record = source.coronet_fishing(struct.pack("<I", 349), lake)
        self.assertLess(276 + len(record), 2 * 232)
        self.assertEqual(
            record[:22], bytes([50, 0]) + struct.pack("<HBB", 349, 10, 20) * 5
        )
        self.assertEqual(record[22:], b"\xff" * 33 + bytes(70) + b"\xff" * 33)
        tiles[132], tiles[133] = tiles[133], tiles[132]
        with self.assertRaisesRegex(ValueError, "fishing tiles"):
            source.coronet_fishing(
                struct.pack("<I", 349), struct.pack("<3I528H", 2, 228, 300, *tiles)
            )

    def test_rod_tables_keep_independent_rates_and_levels(self):
        raw = bytearray(424)
        for i, rate in enumerate((25, 55, 75)):
            at = 292 + 44 * i
            struct.pack_into("<I", raw, at, rate)
            for slot in range(5):
                struct.pack_into(
                    "<BB2xI",
                    raw,
                    at + 4 + 8 * slot,
                    15 + i,
                    5 + slot,
                    129 + 5 * i + slot,
                )
        table = source.convert_encounters(raw)
        self.assertEqual(len(table), 276)
        self.assertEqual(table[:8], bytes([0, 0, 0, 0, 0, 75, 0, 0]))
        self.assertEqual((table[232], table[254]), (25, 55))
        for i, offset in enumerate((234, 256, 192)):
            for slot in range(5):
                self.assertEqual(
                    struct.unpack_from("<HBB", table, offset + 4 * slot),
                    (129 + 5 * i + slot, 5 + slot, 15 + i),
                )

    def test_constant_lamps_preserve_season_clock_fog_and_clear(self):
        lamp = [1, 31, 0, 1, -150, 80, 0]
        row = [900] + lamp * 4 + [0, 1, 2] * 4
        block = ",".join(map(str, row)).encode()
        payload = source.constant_light(b"\r\n\r\n".join([block] * 15))
        template = bytes(range(52)) * 15
        result = sinnoh.room_light_table(template, payload)
        for pos in range(0, len(template), 52):
            self.assertEqual(result[pos : pos + 4], template[pos : pos + 4])
            self.assertEqual(result[pos + 48 : pos + 52], template[pos + 48 : pos + 52])
            self.assertEqual(struct.unpack_from("<H", result, pos + 8)[0], 1055)
            self.assertEqual(struct.unpack_from("<h", result, pos + 16)[0], -150)
            self.assertEqual(struct.unpack_from("<H", result, pos + 40)[0], 2080)
        with self.assertRaises(ValueError):
            source.constant_light(
                b"\r\n\r\n".join([block] * 14 + [block.replace(b"31", b"30")])
            )

    def test_stairs_activate_from_landing_and_warp_pads_on_contact(self):
        for behavior, direction, x, transition in [
            (0x5E, 3, 16, 2),
            (0x5F, 4, 14, 2),
            (0x67, 0, 15, 5),
        ]:
            record = sinnoh.warp_entity(15, 3, 1750, 2, behavior, -8)
            self.assertEqual(
                sinnoh.WARP.unpack(record)[:8],
                (1750, 2, direction, transition, 0, x * 16 + 8, -8, 56),
            )

    def test_door_arrives_on_walkable_side_and_preserves_warp_index(self):
        door = sinnoh.warp_entity(4, 6, 1750, 2, 0x69, 16)
        mat = sinnoh.warp_entity(4, 7, 1751, 1, 0x65, 0)
        self.assertEqual(sinnoh.WARP.unpack(door)[:8], (1750, 2, 2, 1, 0, 72, 16, 120))
        self.assertEqual(sinnoh.WARP.unpack(mat)[:8], (1751, 1, 1, 1, 0, 72, 0, 120))
        entities = sinnoh.build_entity_table(
            dict(bgs=[], npcs=[], warps=[door, mat], triggers=[], trailer=bytes(4))
        )
        self.assertEqual(parse_entity_table(entities)["warps"], [door, mat])
