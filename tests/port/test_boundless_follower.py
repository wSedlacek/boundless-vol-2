"""Exercise the native follower trail and replay with the renderer stubbed out."""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "compat/boundless-b2/src/bb2_follower.c"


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
