#!/usr/bin/env python3
"""ROM-free unit tests for tools/nds/map_pathfinder.py."""
from __future__ import annotations

import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for _p in (str(ROOT), str(ROOT / "tools"), str(ROOT / "tools" / "nds")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import map_pathfinder as mp  # noqa: E402
import testbed  # noqa: E402


def _make_grid(width: int, height: int, *, blocked: set[tuple[int, int]] | None = None, ledges: dict[tuple[int, int], int] | None = None) -> mp.MapGrid:
    tiles: dict[tuple[int, int], int] = {}
    for z in range(height):
        for x in range(width):
            fl = 0
            if blocked and (x, z) in blocked:
                fl |= mp.BLOCKED_BIT
            if ledges and (x, z) in ledges:
                fl = (fl & ~0xFF) | ledges[(x, z)]
            tiles[(x, z)] = fl
    return mp.MapGrid(zone_id=427, zone_name="Test Zone", tiles=tiles)


class TestMapPathfinder(unittest.TestCase):
    def test_shortest_path_around_wall(self) -> None:
        wall = {(2, 0), (2, 1), (2, 2), (2, 3)}
        grid = _make_grid(6, 5, blocked=wall)
        path = mp.find_path(grid, (0, 1), (4, 1))
        self.assertIsNotNone(path)
        assert path is not None
        self.assertEqual(path[0], (0, 1))
        self.assertEqual(path[-1], (4, 1))
        for p in path:
            self.assertNotIn(p, wall)
        # Must go south around z=4
        self.assertTrue(any(z == 4 for _, z in path))

    def test_static_npc_avoidance_and_adjacent_facing(self) -> None:
        grid = _make_grid(6, 6)
        grid.npcs[(2, 2)] = [{"id": 1, "x": 2, "z": 2}]
        # Path to (4, 2) must route around NPC at (2, 2)
        path = mp.find_path(grid, (0, 2), (4, 2), avoid_npcs=True)
        self.assertIsNotNone(path)
        assert path is not None
        self.assertNotIn((2, 2), path)

        # Adjacent target stops next to NPC at (2, 2) and computes facing direction
        adj_path = mp.find_path(grid, (0, 2), (2, 2), adjacent=True, avoid_npcs=True)
        self.assertIsNotNone(adj_path)
        assert adj_path is not None
        self.assertEqual(adj_path[-1], (1, 2))
        self.assertEqual(mp.facing_direction(adj_path[-1], (2, 2)), "RIGHT")

    def test_one_way_ledge_hop(self) -> None:
        # Ledge at (2, 1) jumps DOWN (+z) from (2, 0) to (2, 2); cannot go UP from (2, 2) to (2, 0)
        wall = {(0, 1), (1, 1), (3, 1), (4, 1)}
        grid = _make_grid(5, 4, blocked=wall, ledges={(2, 1): 0x75})
        down_path = mp.find_path(grid, (2, 0), (2, 2))
        self.assertEqual(down_path, [(2, 0), (2, 1), (2, 2)])
        with self.assertRaises(ValueError):
            mp.find_path(grid, (2, 2), (2, 0))

    def test_unreachable_raises_value_error(self) -> None:
        wall = {(2, z) for z in range(5)}
        grid = _make_grid(5, 5, blocked=wall)
        with self.assertRaises(ValueError):
            mp.find_path(grid, (0, 2), (4, 2))

    def test_runs_steps_and_testbed_keys_roundtrip(self) -> None:
        path = [(0, 0), (1, 0), (2, 0), (3, 0), (3, 1), (3, 2)]
        runs = mp.path_to_runs(path)
        self.assertEqual(runs, [("RIGHT", 3), ("DOWN", 2)])

        # Declarative running steps hold [direction, "B"]
        steps = mp.path_to_steps(path, run=True, face_target=(2, 2), press_a=True)
        self.assertEqual(steps[0]["hold"], ["RIGHT", "B"])

        # --keys string must parse cleanly through tools/testbed.py.parse_adhoc_keys
        keys_str = mp.path_to_keys(path, run=True, face_target=(2, 2), press_a=True)
        self.assertIn("RIGHT:", keys_str)
        self.assertIn("DOWN:", keys_str)
        self.assertIn("LEFT:4:8", keys_str)
        self.assertIn("A:6:20", keys_str)

        parsed = testbed.parse_adhoc_keys(keys_str)
        self.assertGreaterEqual(len(parsed), 4)
        self.assertEqual(parsed[0]["hold"], "RIGHT")

    def test_parse_chunk_flags_wb_and_rd(self) -> None:
        # Synthesize minimal 32x32 WB chunk (stride=8, flags at +4)
        ts = 16
        hdr = b"WB\x00\x00" + struct.pack("<III", 0, ts, 0)
        body = bytearray(4 + 1024 * 8)
        struct.pack_into("<HH", body, 0, 32, 32)
        # Set tile (3, 5) blocked + water behavior 0x10
        idx = 5 * 32 + 3
        struct.pack_into("<I", body, 4 + idx * 8 + 4, mp.BLOCKED_BIT | 0x10)
        grid: dict[tuple[int, int], int] = {}
        mp.parse_chunk_flags(hdr + bytes(body), cx=1, cz=2, out_grid=grid)
        self.assertEqual(len(grid), 1024)
        self.assertEqual(grid[(32 + 3, 64 + 5)], mp.BLOCKED_BIT | 0x10)
        self.assertEqual(grid[(32, 64)], 0)

    def test_render_ascii_contains_start_goal_and_path(self) -> None:
        grid = _make_grid(4, 3, blocked={(1, 1)})
        path = mp.find_path(grid, (0, 0), (3, 2))
        assert path is not None
        ascii_map = mp.render_ascii(grid, path)
        self.assertIn("S", ascii_map)
        self.assertIn("G", ascii_map)
        self.assertIn("#", ascii_map)


if __name__ == "__main__":
    unittest.main()
