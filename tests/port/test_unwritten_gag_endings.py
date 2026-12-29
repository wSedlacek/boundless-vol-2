import struct
import unittest

from tools.unwritten import gag_endings as gag
from tools.unwritten.story_dialogue import ROOT
from tools.unwritten.story_scripts import OP_ACTOR_MSG, OP_JUMP, OP_JUMP_IF, OP_YES_NO, UNWRITTEN_WORK_STORY_ACTION


def ask(msg: int, answer: int) -> bytes:
    return struct.pack("<8H", OP_ACTOR_MSG, gag.MSGFILE_SCRIPT, msg, 0, 1, 0, OP_YES_NO, answer)


class GagEndings(unittest.TestCase):
    def hooked(self, script: bytes, site: int) -> tuple[int, bytes]:
        op, rel = struct.unpack_from("<Hi", script, site)
        self.assertEqual(op, OP_JUMP)
        return site + 6 + rel, script[site + 6 + rel:]

    def test_second_no_ends_the_game_and_yes_goes_back_to_the_loop(self):
        loop = b"\x09\x00\x20\x80" * 2
        question = ask(3, 0x8020)
        script = loop + question + struct.pack("<Hi", OP_JUMP, -(len(loop) + len(question) + 6)) + b"\x02\x00"
        scripts, texts = [script], [gag_bank()]
        gag._patch_second_no(scripts, texts, (0, 0, 3, "GAG_MOM_TEXT"))
        at, routine = self.hooked(scripts[0], len(loop) + len(question))
        self.assertEqual(scripts[0][:len(loop) + len(question)], loop + question)
        # work_cmp_const (6), jump_if (7), then the Yes jump
        self.assertEqual(struct.unpack_from("<H", routine, 6)[0], OP_JUMP_IF)
        op, rel = struct.unpack_from("<Hi", routine, 13)
        self.assertEqual((op, at + 13 + 6 + rel), (OP_JUMP, 0))
        self.assertIn(struct.pack("<HH", UNWRITTEN_WORK_STORY_ACTION, 11), routine)

    def test_a_question_that_does_not_loop_is_refused(self):
        with self.assertRaises(ValueError):
            gag._patch_second_no([ask(3, 0x8020) + struct.pack("<Hi", OP_JUMP, 4)], [gag_bank()],
                                 (0, 0, 3, "GAG_MOM_TEXT"))

    def test_loss_messages_fill_the_slots_the_runtime_reads(self):
        banks = [b""] * gag.LOSS_BANK + [gag_bank(gag.LOSS_FIRST_MSG)]
        gag.add_loss_messages(banks)
        header = (ROOT / "compat/unwritten/src/unwritten_campaign.h").read_text()
        self.assertIn(f"UNWRITTEN_LOSS_N = {gag.LOSS_FIRST_MSG},", header)
        names = [line.strip(" ,") for line in header.split("UNWRITTEN_LOSS_NONE = 0,")[1].split("}")[0].splitlines()]
        names = [n.split(" =")[0] for n in names if n]
        self.assertEqual([k.removeprefix("GAG_").removesuffix("_TEXT") for k in gag.LOSS_KEYS],
                         [n.removeprefix("UNWRITTEN_") for n in names])


def gag_bank(count: int = 1) -> bytes:
    table = b"".join(struct.pack("<IHH", 4 + count * 8 + i * 2, 1, 0) for i in range(count))
    words = b"".join(struct.pack("<H", 0xFFFF ^ (((i + 3) * 0x2983) & 0xFFFF)) for i in range(count))
    section = struct.pack("<I", 4 + len(table) + len(words)) + table + words
    return struct.pack("<HHIII", 1, count, len(section), 0, 16) + section


if __name__ == "__main__":
    unittest.main()
