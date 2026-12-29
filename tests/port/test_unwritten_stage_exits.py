import unittest

from tools.story.cinematic_director import walk_cmd
from tools.unwritten.stage_exits import Line, _exit_faults, load_cues
from tools.unwritten.story_scripts import CMP_NE, DIR_DOWN, DIR_LEFT, ScriptBuilder

GRUNT = 40


def _faults(after_line, **kw) -> set[str]:
    sb = ScriptBuilder()
    sb.actor_msg(0, GRUNT)
    sb.last_key_wait()
    sb.actor_msg_close()
    after_line(sb)
    sb.halt()
    return _exit_faults(sb.finalize(0), Line(0, 1, 0, "POST", GRUNT), GRUNT, **kw)


class StageExitTests(unittest.TestCase):
    def test_every_cue_names_a_spoken_line(self) -> None:
        exits, stays = load_cues()
        self.assertIn("GATE_GRUNT_POST_TEXT", exits)
        self.assertFalse(exits.keys() & stays.keys())

    def test_walks_off(self) -> None:
        def leaves(sb) -> None:
            sb.actor_move(GRUNT, (walk_cmd(DIR_LEFT, 1), walk_cmd(DIR_DOWN, 4)))
            sb.actor_move_wait()
            sb.actor_delete(GRUNT)
            sb.actor_msg(1, 41)
        self.assertEqual(_faults(leaves), set())

    def test_steps_aside(self) -> None:
        def steps_aside(sb) -> None:
            sb.actor_move(GRUNT, (walk_cmd(DIR_LEFT, 5),))
            sb.actor_move_wait()
            sb.actor_msg(1, 41)
        self.assertRegex(" ".join(_faults(steps_aside)), "next line")
        self.assertEqual(_faults(lambda sb: None), {"is still there when the scene ends"})

    def test_vanishes(self) -> None:
        def door(sb) -> None:
            sb.actor_move(GRUNT, (walk_cmd(DIR_DOWN, 1),))
            sb.actor_delete(GRUNT)
        self.assertEqual(_faults(door), {"vanishes after 1 tiles"})
        self.assertEqual(_faults(door, min_walk=1), set())

    def test_every_path_leaves(self) -> None:
        def one_path(sb) -> None:
            sb.work_cmp_const(0x8010, 10)
            sb.jump_if(CMP_NE, "end")
            sb.actor_move(GRUNT, (walk_cmd(DIR_DOWN, 4),))
            sb.actor_delete(GRUNT)
            sb.label("end")
        self.assertEqual(_faults(one_path), {"is still there when the scene ends"})

    def test_a_no_keeps_them_waiting(self) -> None:
        def asks(sb) -> None:
            sb.yes_no(0x8020)
            sb.work_cmp_const(0x8020, 0)
            sb.jump_if(CMP_NE, "wait")
            sb.actor_move(GRUNT, (walk_cmd(DIR_DOWN, 4),))
            sb.actor_delete(GRUNT)
            sb.label("wait")
        self.assertEqual(_faults(asks), set())


if __name__ == "__main__":
    unittest.main()
