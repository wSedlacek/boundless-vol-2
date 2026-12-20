"""Host-only checks for the raised version emblems and local Y import."""
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tools" / "port")]
sys.path.insert(0, str(ROOT / "tools/port/banner3d"))
import build_cia
import pngio
import legacy_motion
import linalg
import scene
import title_mesh
import y_banner


class ReliefTests(unittest.TestCase):
    def test_legacy_pose_keeps_socket_and_cancels_parent_rotation(self):
        # The child is still in world space while its parent turns 90 degrees.
        neutral = [0, 0, 0, 1]
        quarter = [0, 0, 2**-0.5, 2**-0.5]
        tracks = {name: [neutral] * 161 for name, _ in legacy_motion.JOINTS.values()}
        tracks["Waist"][1] = quarter
        pose = legacy_motion.retarget(tracks, 1)
        parent = pose("pelvis", linalg.eye())
        child = pose("chest", linalg.mul(parent, linalg.trs([2, 0, 0])))
        self.assertTrue(linalg.close(linalg.point(child, [0, 0, 0]), [0, 2, 0]))
        self.assertTrue(linalg.close(linalg.upper3(child), linalg.eye(3)))

    def test_boundless_wings_fan_out_from_fixed_sockets(self):
        rest = linalg.eye()
        rest[0][3], rest[1][3] = 10, 22
        for wing, sign in (("l_wing", 1), ("r_wing", -1)):
            for frame in range(scene.LOOP_FIRST, scene.LOOP_LAST + 1, 80):
                self.assertEqual(scene.wing_pose(wing, rest, frame), rest)
            beat = scene.wing_pose(wing, rest, scene.LOOP_FIRST + 30)
            self.assertEqual(linalg.point(beat, [0, 0, 0]), [10, 22, 0])
            x, y, z = linalg.point(beat, [0, 10, 0])
            self.assertGreater(sign * (x - 10), 7)
            self.assertLess(y, 30)
            self.assertAlmostEqual(linalg.norm([x - 10, y - 22, z]), 10)
        self.assertIs(scene.wing_pose("chest", rest, scene.LOOP_FIRST + 30), rest)

    def test_title_and_ball_share_one_atlas(self):
        for emblem in title_mesh.EMBLEMS:
            positions, normals, uv, indices = title_mesh.geometry(emblem)
            self.assertEqual(len(positions) // 3, len(uv) // 2)
            self.assertEqual(set(indices), set(range(len(uv) // 2)))
            self.assertEqual(len(indices) % 3, 0)
            self.assertTrue(all(0 <= t <= 1 for t in uv))
            self.assertEqual(len(positions), len(normals))
            self.assertLessEqual(min(positions[2::3]), -1)
            self.assertIn(.34, positions[2::3])
            self.assertLessEqual(len(indices)//3, 288)
            self.assertLessEqual(len(positions)//3, 192)
            self.assertIn(0, normals[2::3])   # vertical walls
            self.assertNotIn(-1, normals[2::3])  # no invisible rear caps
            for i in range(0, len(indices), 3):
                a, b, c = (positions[3*j:3*j+3] for j in indices[i:i+3])
                u = [y-x for x,y in zip(a,b)]
                v = [y-x for x,y in zip(a,c)]
                cross = [u[j-2]*v[j-1] - u[j-1]*v[j-2] for j in range(3)]
                k = 3*indices[i]
                self.assertGreater(sum(x*y for x,y in zip(cross, normals[k:k+3])), 0)

    def test_round_ball_projects_in_front_of_wordmark(self):
        for name, (width, height, cx, cy, radius) in title_mesh.EMBLEMS.items():
            positions, _, uv, _ = title_mesh.geometry(name)
            depth = positions[2::3]
            i = depth.index(max(depth))
            self.assertAlmostEqual(depth[i], 14.4*radius/width + .34*min(1, 6*cx/width, 3*cy/height))
            self.assertAlmostEqual(uv[2*i], cx/width)
            self.assertAlmostEqual(uv[2*i+1], cy/height)
            self.assertLessEqual(max(positions[1::3])-min(positions[1::3]), 14.4*height/width)
            w, h, rgba = pngio.read(ROOT / f"tools/port/banner3d/art/emblem_{name}.png")
            self.assertEqual((w, h), (256, 128))
            self.assertEqual(rgba[3], 0)
            self.assertEqual(rgba[4*(int(cy*h/height)*w+int(cx*w/width))+3], 255)

    def test_etc1_tile_order(self):
        blocks = struct.pack("<4Q", *(v << 56 for v in (0x11, 0x22, 0x33, 0x44)))
        pixels = y_banner.decode(blocks, 8)
        self.assertEqual([pixels[4*i] for i in (0, 4, 32, 36)], [19, 36, 53, 70])

    def test_local_scene_is_boundless_only(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(build_cia, "ROOT", Path(tmp)), \
                mock.patch.dict("os.environ", {"BOUNDLESS_BANNER_Y_BACKDROP": "1"}):
            path = Path(tmp) / "build/banner3d/pokemon-y.cgfx"
            self.assertIsNone(build_cia.boundless_scene("boundless-b2"))
            path.parent.mkdir(parents=True)
            path.write_bytes(b"invalid")
            self.assertIsNone(build_cia.boundless_scene("black2"))
            self.assertIsNone(build_cia.boundless_scene("white2"))
            self.assertEqual(build_cia.boundless_scene("boundless-b2-cascade"), path)
            with self.assertRaises(ValueError):
                y_banner.backdrop(path, tmp)
            with self.assertRaises(ValueError):
                y_banner.extract(path)

    def test_scene_backdrop_is_opt_in(self):
        # Boundless keeps the ice backdrop unless the Pokémon Y one is asked for.
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(build_cia, "ROOT", Path(tmp)), \
                mock.patch.dict("os.environ", {}, clear=False):
            import os
            os.environ.pop("BOUNDLESS_BANNER_Y_BACKDROP", None)
            path = Path(tmp) / "build/banner3d/pokemon-y.cgfx"
            path.parent.mkdir(parents=True)
            path.write_bytes(b"invalid")
            self.assertIsNone(build_cia.boundless_scene("boundless-b2"))
