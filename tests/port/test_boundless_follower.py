"""Exercise the native follower trail and replay with the renderer stubbed out."""
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "compat/boundless-b2/src/bb2_follower.c"


class FollowerHealRecallScriptTest(unittest.TestCase):
    def test_patch_heal_follower_recall_wraps_fade_and_chime_heals(self):
        from tools.nds.build_patch import _FOLLOWER_HEAL_PATTERNS, patch_heal_follower_recall

        for pat in _FOLLOWER_HEAL_PATTERNS:
            prefix = b"\x2e\x00\x3f\x00"  # ActorsPauseAll; MessageWindowCloseAll
            suffix = b"\x30\x00\x2f\x00\x02\x00"  # FinishAllEvents; ActorsUnpauseAll; VMHalt
            orig = prefix + pat + suffix
            patched = patch_heal_follower_recall(orig)
            # Zero-shift: suffix stays at exact original offset.
            self.assertEqual(patched[len(prefix) + len(pat) : len(orig)], suffix)
            # Patched site calls appended helper.
            op, rel = struct.unpack_from("<Hi", patched, len(prefix))
            self.assertEqual(op, 0x0004)
            helper = len(prefix) + 6 + rel
            self.assertEqual(helper, len(orig))
            # Helper pushes 0x5004, conditionally sets 1 + sleeps 8, runs pat, pops 0x5004, returns.
            expected_helper = (
                struct.pack("<HH", 0x0009, 0x5004)
                + struct.pack("<HHH", 0x0019, 0x5004, 0)
                + struct.pack("<HBi", 0x001F, 5, 10)
                + struct.pack("<HHH", 0x0028, 0x5004, 1)
                + struct.pack("<HH", 0x0003, 8)
                + pat
                + struct.pack("<HH", 0x000A, 0x5004)
                + struct.pack("<H", 0x0005)
            )
            self.assertEqual(patched[helper:], expected_helper)
            # When pat >= 12 bytes, the second instruction skips straight to suffix.
            if len(pat) >= 12:
                jop, jrel = struct.unpack_from("<Hi", patched, len(prefix) + 6)
                self.assertEqual(jop, 0x001E)
                self.assertEqual(len(prefix) + 12 + jrel, len(prefix) + len(pat))

    def test_patch_blackout_follower_recall_wraps_recovery(self):
        from tools.nds.build_patch import patch_blackout_follower_recall

        buf = bytearray(0x0120)
        buf[0x0060:0x0066] = bytes.fromhex("270021800200")
        buf[0x0111:0x0117] = bytes.fromhex("280020800000")
        patched = patch_blackout_follower_recall(bytes(buf))
        push_op, push_rel = struct.unpack_from("<Hi", patched, 0x0060)
        pop_op, pop_rel = struct.unpack_from("<Hi", patched, 0x0111)
        self.assertEqual((push_op, pop_op), (0x0004, 0x0004))
        push_off = 0x0066 + push_rel
        pop_off = 0x0117 + pop_rel
        self.assertEqual(
            patched[push_off:pop_off],
            struct.pack("<HHHHH", 0x0009, 0x5004, 0x0028, 0x5004, 1)
            + bytes.fromhex("270021800200")
            + struct.pack("<H", 0x0005),
        )
        self.assertEqual(
            patched[pop_off:],
            struct.pack("<HH", 0x000A, 0x5004)
            + bytes.fromhex("280020800000")
            + struct.pack("<H", 0x0005),
        )

    def test_unwritten_act1_pokecenter_recalls_and_restores_follower(self):
        from tools.workspace import find_vanilla_black1
        from tools.unwritten.build_unwritten_pak import fast_pokecenter_script
        import ndspy.narc
        import ndspy.rom

        bw1_path = find_vanilla_black1()
        if bw1_path is None:
            self.skipTest("Vanilla Black 1 ROM not available")
        bw1 = ndspy.rom.NintendoDSRom.fromFile(str(bw1_path))
        scr = bytes(ndspy.narc.NARC(bw1.getFileByName("a/0/5/7")).files[855])
        patched = fast_pokecenter_script(scr)
        self.assertEqual(len(patched), len(scr))
        # Recall at 0x11E: VMStackPush(0x5004); WorkSetConst(0x5004, 1); VMJump(0x144)
        self.assertEqual(patched[0x11E:0x128], struct.pack("<HHHHH", 0x0009, 0x5004, 0x0028, 0x5004, 1))
        op, rel = struct.unpack_from("<Hi", patched, 0x128)
        self.assertEqual((op, 0x12E + rel), (0x001E, 0x144))
        # Both normal farewell (0x1AB) and Pokérus (0x19F) land at 0x1B5 -> VMStackPop(0x5004) -> 0x1C1
        op_f, rel_f = struct.unpack_from("<Hi", patched, 0x1AB)
        self.assertEqual((op_f, 0x1B1 + rel_f), (0x001E, 0x1B5))
        self.assertEqual(patched[0x1B5:0x1B9], struct.pack("<HH", 0x000A, 0x5004))
        op_e, rel_e = struct.unpack_from("<Hi", patched, 0x1B9)
        self.assertEqual((op_e, 0x1BF + rel_e), (0x001E, 0x1C1))


class FollowerLedgeTest(unittest.TestCase):
    def test_landing_cannot_restart_jump(self):
        code = SOURCE.read_text()

        def section(start, end):
            a = code.index(start)
            return code[a:code.index(end, a)]

        source = """
#include <assert.h>
#include <stdint.h>
#include <string.h>
typedef uint32_t u32;
typedef uint16_t u16;
typedef uint8_t u8;
typedef int16_t s16;
typedef int fx32, BOOL;
enum { FALSE, TRUE };
typedef struct { fx32 x, y, z; } VecFx32;
""" + section("typedef struct {\n    s16 x;\n    s16 z;", "} Bb2PlayerTrailSample;") + """
} Bb2PlayerTrailSample;
typedef struct {
    Bb2GridXZ gPos, initGPosition;
    VecFx32 wPosition, wPositionOffset;
    u32 movementFlags, nextActionCommand, faceDirection, drawStatus;
} FieldActor;
static FieldActor actor;
static struct {
    FieldActor *actor;
    Bb2PlayerTrailSample playerTrail[64];
    u32 trailWriteSeq, ledgeReadSeq, ledgeReplaySeq, pendingLedgeSeq;
    Bb2GridXZ stepStart, stepDest;
    int isMoving, jumpArcOffsetY;
} sFollower = { .actor = &actor };
static int landings;
#define follower_set_world_pos_with_pushback(p) (actor.wPosition = *(p))
#define SetActorFaceDirection(a,d) ((void)0)
#define FieldActor_SetDrawStatus(a,d) ((void)0)
#define follower_sync_terrain_and_lights() ((void)0)
#define follower_sync_billboard_pos(a) ((void)0)
#define follower_init_queue(g) (++landings)
#define follower_update_interp() assert(0)
""" + section("static void follower_record_player_trail(", "/* ===") + """
static void tick(FieldActor *player) {
    follower_record_player_trail(player);
""" + section("/* Active 2-tile ledge", "/* Normal grid queue") + section(
            "/* Check ledge jump takeoff", "    if (follower_is_valid())"
        ) + """
}
int main(void) {
    FieldActor player = {0};
    // Place the first arc across the circular buffer boundary.
    for (int i = 0; i < 63; ++i) {
        player.wPosition.x = i;
        follower_record_player_trail(&player);
    }
    for (int jump = 1; jump <= 2; ++jump) {
        actor.gPos.z = 5;
        player.nextActionCommand = 0x39;
        player.movementFlags = 0;
        for (int i = 0; i < 8; ++i) {
            player.gPos.z = i < 4 ? 5 : 7;
            player.wPosition.z = 50 + i;
            player.wPositionOffset.y = i + 1;
            follower_record_player_trail(&player);
        }
        player.movementFlags = 0x400;
        player.wPosition.z = 70;
        player.wPositionOffset.y = 0;
        for (int i = 0; i < 180; ++i) tick(&player);
        assert(landings == jump);
        assert(actor.gPos.z == 7 && actor.wPosition.z == 70);
        assert(!sFollower.ledgeReplaySeq && !sFollower.pendingLedgeSeq);
        assert(!follower_find_ledge_takeoff_seq((Bb2GridXZ){0, 5}));
        assert(!follower_find_ledge_takeoff_seq((Bb2GridXZ){0, 7}));
        fx32 y, offset;
        assert(follower_lookup_trail_height(62, 53, &y, &offset) && offset == 4);
    }
}
"""
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "ledge"
            subprocess.run(["cc", "-std=c11", "-Wall", "-Werror", "-x", "c",
                            "-", "-o", exe], input=source, text=True, check=True)
            subprocess.run([exe], check=True, cwd=tmp)
