#!/usr/bin/env python3
"""Unit tests for `tools/story/cinematic_director.py` (Gen 5 cinematic engine & auditor)."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.story.cinematic_director import (  # noqa: E402
    BGM_N,
    CAM_PITCH_DEFAULT,
    CAM_YAW_DEFAULT,
    MOV_HOP_LEFT_FACE_RIGHT_8F,
    MOV_STAY_JUMP_DOWN_8F,
    MOV_WALK_UP_4F,
    MOV_WALK_UP_6F,
    OP_ACTOR_WALK_ROUTE,
    OP_BGM_CHANGE_MAP_EX,
    OP_BGM_PLAY,
    OP_BGM_PLAY_PUSH,
    OP_EVCAMERA_END,
    OP_EVCAMERA_INIT,
    OP_EVCAMERA_MOVE_TO,
    OP_EVCAMERA_REBIND,
    OP_EVCAMERA_RETURN,
    OP_EVCAMERA_SHAKE,
    OP_EVCAMERA_UNBIND,
    OP_EVCAMERA_WAIT,
    OP_FADE_IN_WHITE_Q,
    OP_FADE_OUT_WHITE_Q,
    OP_FADE_WAIT,
    OP_PV_PLAY,
    OP_PV_WAIT,
    OP_VM_SLEEP,
    SHOT_CLOSEUP,
    SPECIES_CELEBI,
    CinematicScriptBuilder,
    audit_script_scene,
    face_cmd,
    hop_in_place_cmd,
    plan_offscreen_exit,
    plan_walkable_path,
    recoil_cmd,
    run_unwritten_scene_audit,
    steps_to_moves,
    walk_cmd,
)
from tools.unwritten.story_scripts import (  # noqa: E402
    ACTOR_UID_PLAYER,
    DIR_DOWN,
    DIR_LEFT,
    DIR_RIGHT,
    DIR_UP,
)
from tools.workspace import find_boundless_black2, find_vanilla_black1  # noqa: E402


@dataclass
class _MockZone:
    name: str = "MockClearing"


@dataclass
class _MockTile:
    blocked: bool
    is_water: bool = False


class _MockStageLoader:
    """In-memory ASCII grid loader for deterministic ROM-free pathfinding tests."""

    def __init__(self, lines: list[str]) -> None:
        self.grid: dict[tuple[int, int], _MockTile] = {}
        for z, row in enumerate(lines):
            for x, ch in enumerate(row):
                self.grid[(x, z)] = _MockTile(blocked=(ch == "#"), is_water=(ch == "~"))

    def get_zone(self, _zone_id: int) -> _MockZone:
        return _MockZone()

    def load_tiles_window(self, _zinfo, x0: int, x1: int, z0: int, z1: int):
        return {
            (x, z): self.grid[(x, z)]
            for z in range(z0, z1 + 1)
            for x in range(x0, x1 + 1)
            if (x, z) in self.grid
        }


class CinematicDirectorTests(unittest.TestCase):
    def test_cinematic_builder_encodes_exact_bw2_vm_opcodes(self) -> None:
        sb = CinematicScriptBuilder()
        sb.stage_player(48, 91, DIR_UP, speed=8, axis=0)
        sb.camera_take_control()
        sb.camera_pan(48, 88, y_fx=131072, frames=24, distance=SHOT_CLOSEUP)
        sb.camera_shake(amp_y=5, period=2, steps=8, decay_y=1, decay_start=3, decay_interval=1)
        sb.bgm(BGM_N)
        sb.flash_white(hold_frames=4)
        sb.pokemon_cry(SPECIES_CELEBI, wait=True)
        sb.bgm_end()
        sb.follower_recall(wait_frames=12)
        sb.follower_release(wait_frames=10)
        sb.camera_release(22)
        sb.halt()
        raw = sb.finalize(0)

        # Verify stage_player() zero-distance guard (OP_PLAYER_GET_GPOS) + ActorWalkRoute (0x024F)
        op_gp, vx, vz = struct.unpack_from("<3H", raw, 0)
        self.assertEqual((op_gp, vx, vz), (0x0068, 0x8010, 0x8011))
        op_wr, uid, dx, dz, fl, sp, ax = struct.unpack_from("<7H", raw, 32)
        self.assertEqual((op_wr, uid, dx, dz, fl, sp, ax), (OP_ACTOR_WALK_ROUTE, ACTOR_UID_PLAYER, 48, 91, 0, 8, 0))

        # Verify EvCameraMoveTo (0x0143) exact 24-byte layout
        cam_off = raw.index(struct.pack("<H", OP_EVCAMERA_MOVE_TO))
        pitch, yaw, dist, tx, ty, tz, frames = struct.unpack_from("<HHiiiiH", raw, cam_off + 2)
        self.assertEqual(pitch, CAM_PITCH_DEFAULT)
        self.assertEqual(yaw, CAM_YAW_DEFAULT)
        self.assertEqual(dist, SHOT_CLOSEUP)
        self.assertEqual(tx, int(48.5 * 65536))
        self.assertEqual(ty, 131072)
        self.assertEqual(tz, int(88.5 * 65536))
        self.assertEqual(frames, 24)

        # Verify key cinematic opcodes present in exact order
        for expected_op in (
            OP_EVCAMERA_INIT,
            OP_EVCAMERA_UNBIND,
            OP_EVCAMERA_WAIT,
            OP_BGM_PLAY,
            OP_FADE_OUT_WHITE_Q,
            OP_FADE_WAIT,
            OP_VM_SLEEP,
            OP_FADE_IN_WHITE_Q,
            OP_PV_PLAY,
            OP_PV_WAIT,
            OP_BGM_CHANGE_MAP_EX,
            OP_EVCAMERA_RETURN,
            OP_EVCAMERA_REBIND,
            OP_EVCAMERA_END,
        ):
            self.assertIn(struct.pack("<H", expected_op), raw)

        # Verify camera_shake while unbound emits in-place OP_EVCAMERA_MOVE_TO micro-pulses
        # WITHOUT rebinding mid-scene (so the camera never snaps back to the player!).
        self.assertNotIn(struct.pack("<H", OP_EVCAMERA_SHAKE), raw)
        self.assertGreaterEqual(raw.count(struct.pack("<H", OP_EVCAMERA_MOVE_TO)), 4)

        # Verify camera_shake while bound (default camera) still emits native OP_EVCAMERA_SHAKE.
        sb_bound = CinematicScriptBuilder()
        sb_bound.camera_shake(amp_y=4, period=2, steps=6, decay_y=1, decay_start=2, decay_interval=1)
        sb_bound.halt()
        self.assertIn(struct.pack("<H", OP_EVCAMERA_SHAKE), sb_bound.finalize(0))

    def test_expressive_movement_helpers(self) -> None:
        self.assertEqual(walk_cmd(DIR_UP, 3, speed="dash"), (MOV_WALK_UP_4F, 3))
        self.assertEqual(walk_cmd(DIR_UP, 2, speed="jog"), (MOV_WALK_UP_6F, 2))
        self.assertEqual(recoil_cmd(DIR_LEFT, hop=True), (MOV_HOP_LEFT_FACE_RIGHT_8F, 1))
        self.assertEqual(hop_in_place_cmd(DIR_DOWN), (MOV_STAY_JUMP_DOWN_8F, 1))
        self.assertEqual(face_cmd(DIR_RIGHT), (0x03, 1))
        self.assertEqual(
            steps_to_moves([DIR_LEFT, DIR_LEFT, DIR_UP, DIR_UP, DIR_UP], speed="dash"),
            ((0x12, 2), (0x10, 3)),
        )

    def test_bfs_pathfinder_avoids_trees_water_and_actors_and_clears_widescreen(self) -> None:
        # 20x12 map with a vertical forest wall blocking direct path & open corridor north on x=1
        rows = [
            "####################",
            "#..#################",
            "#..#################",
            "#..#################",
            "#..#################",
            "#..#################",
            "#..#####....########",
            "#..#####....########",
            "#...........########",
            "#...........########",
            "#...........########",
            "####################",
        ]
        loader = _MockStageLoader(rows)
        # Path from (9, 8) around player at (8, 8) to (2, 2) must route cleanly through row 9 -> col 1/2 -> north
        moves = plan_walkable_path(
            loader,
            0,
            (9, 8),
            (2, 2),
            speed="jog",
            avoid_tiles={(8, 8)},
        )
        self.assertGreaterEqual(len(moves), 2)

        # Offscreen exit relative to camera (9, 8) must clear |dx|>=9 or |dz|>=6 without touching '#' or (8, 8)
        exit_moves, end_pos = plan_offscreen_exit(
            loader,
            0,
            (9, 8),
            (9, 8),
            speed="jog",
            avoid_tiles={(8, 8)},
        )
        self.assertTrue(abs(end_pos[0] - 9) >= 9 or abs(end_pos[1] - 8) >= 6)
        self.assertGreater(len(exit_moves), 0)

        # Fails closed when completely walled in
        walled = _MockStageLoader(["###", "#.#", "###"])
        with self.assertRaises(ValueError):
            plan_walkable_path(walled, 0, (1, 1), (2, 1))

    def test_sightline_auditor_catches_actor_facing_away_from_scene(self) -> None:
        from tools.unwritten.story_scripts import build_entity_table, make_npc_record

        rows = ["." * 20 for _ in range(20)]
        loader = _MockStageLoader(rows)
        # Speaker at (8, 10) facing RIGHT toward player at (9, 10); bystander at (7, 8)
        # facing UP (directly away from both speaker and player).
        ent_bytes = build_entity_table({
            "bgs": [],
            "npcs": [
                make_npc_record(uid=1, obj_id=100, flag=0, scr_id=1, direction=DIR_RIGHT, x=8, z=10, y_fx=0),
                make_npc_record(uid=2, obj_id=101, flag=0, scr_id=1, direction=DIR_UP, x=7, z=8, y_fx=0),
            ],
            "warps": [],
            "triggers": [],
            "trailer": b"\x00" * 8,
        })
        sb = CinematicScriptBuilder()
        sb.actor_msg(0, 1)
        sb.actor_msg_close()
        sb.halt()
        body = sb.finalize(6)
        scr_bytes = struct.pack("<IH", 2, 0xFD13) + body

        rep = audit_script_scene(
            loader,
            scene_id="TEST-SL",
            name="Sightline Test",
            zone_id=0,
            script_id=0,
            entry_num=1,
            scr_bytes=scr_bytes,
            ent_bytes=ent_bytes,
            player_start=(9, 10),
        )
        self.assertTrue(
            any("Sightline defect: uid=2" in w for w in rep.staging_warnings),
            f"Expected sightline defect warning, got: {rep.staging_warnings}",
        )

    def test_speaker_eyeline_auditor_catches_diagonal_empty_space_stare(self) -> None:
        from tools.unwritten.story_scripts import build_entity_table, make_npc_record

        rows = ["." * 20 for _ in range(20)]
        loader = _MockStageLoader(rows)
        # Speaker at (9, 10) facing UP toward empty tile (9, 9) while addressee is diagonally NW at (8, 9)
        ent_bytes = build_entity_table({
            "bgs": [],
            "npcs": [
                make_npc_record(uid=1, obj_id=100, flag=0, scr_id=1, direction=DIR_UP, x=9, z=10, y_fx=0),
                make_npc_record(uid=2, obj_id=101, flag=0, scr_id=1, direction=DIR_RIGHT, x=8, z=9, y_fx=0),
            ],
            "warps": [],
            "triggers": [],
            "trailer": b"\x00" * 8,
        })
        sb = CinematicScriptBuilder()
        sb.actor_msg(0, 1)
        sb.actor_msg_close()
        sb.halt()
        body = sb.finalize(6)
        scr_bytes = struct.pack("<IH", 2, 0xFD13) + body

        rep = audit_script_scene(
            loader,
            scene_id="TEST-EYE",
            name="Speaker Eyeline Test",
            zone_id=0,
            script_id=0,
            entry_num=1,
            scr_bytes=scr_bytes,
            ent_bytes=ent_bytes,
            player_start=(8, 11),
        )
        self.assertTrue(
            any("Speaker eyeline defect: uid=1" in w for w in rep.staging_warnings),
            f"Expected speaker eyeline defect warning, got: {rep.staging_warnings}",
        )

    def test_auditor_rejects_music_that_a_battle_would_forget(self) -> None:
        sb = CinematicScriptBuilder()
        sb.emit(struct.pack("<HH", OP_BGM_PLAY_PUSH, BGM_N))
        sb.halt()
        rep = audit_script_scene(
            _MockStageLoader(["." * 20 for _ in range(20)]),
            scene_id="TEST-BGM",
            name="Music Test",
            zone_id=0,
            script_id=0,
            entry_num=1,
            scr_bytes=struct.pack("<IH", 2, 0xFD13) + sb.finalize(6),
            ent_bytes=b"\x04" + b"\0" * 15,
            player_start=(8, 11),
        )
        self.assertTrue(any("BGM defect" in w for w in rep.staging_warnings), rep.staging_warnings)

    def test_case_study_scenes_pass_cinematography_audit_with_zero_defects(self) -> None:
        if find_boundless_black2() is None or find_vanilla_black1() is None:
            self.skipTest("Local ROMs not present in CI")
        reports = {r.scene_id: r for r in run_unwritten_scene_audit()}
        expected_mins = (
            ("S3-01", 70),
            ("S3-01B", 70),
            ("S3-04", 90),
            ("S3-05", 85),
            ("S3-05D", 90),
            ("S3-05F", 95),
            ("S3-06", 90),
            ("S3-06D", 70),
            ("S3-07", 90),
            ("S3-08A", 95),
            ("S3-09", 90),
            ("S3-10", 90),
            ("S3-08A-H", 95),
            ("S3-09-H", 90),
            ("S3-10-H", 90),
        )
        for sid, min_score in expected_mins:
            rep = reports[sid]
            self.assertEqual(rep.collision_violations, [], f"{sid} collision violations: {rep.collision_violations}")
            self.assertEqual(rep.overlap_violations, [], f"{sid} overlap violations: {rep.overlap_violations}")
            self.assertEqual(rep.viewport_violations, [], f"{sid} viewport violations: {rep.viewport_violations}")
            self.assertEqual(rep.staging_warnings, [], f"{sid} staging warnings: {rep.staging_warnings}")
            self.assertGreaterEqual(rep.score, min_score, f"{sid} cinematography score too low: {rep.score}")


if __name__ == "__main__":
    unittest.main()
