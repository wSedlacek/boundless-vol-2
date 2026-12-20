"""Host unit tests for widescreen cutscene actor-margin engine, PICA200 float24
depth precision guard, and 3D texture cache / GX queue hardening."""
import math
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def extract_new_file_from_patch(patch_path: Path, rel_path: str) -> str:
    text = patch_path.read_text()
    marker = f"+++ bb/{rel_path}\n"
    if marker not in text:
        marker = f"+++ b/{rel_path}\n"
    start = text.index(marker) + len(marker)
    lines = []
    for line in text[start:].splitlines():
        if line.startswith("diff --git "):
            break
        if line.startswith("@@ "):
            continue
        if line.startswith("+"):
            lines.append(line[1:])
        elif line.startswith(" "):
            lines.append(line[1:])
    return "\n".join(lines) + "\n"


class WideCutsceneMarginTests(unittest.TestCase):
    def test_script_wide_margin_header_on_host(self):
        """Compile include/field/script/script_wide_margin.h with strict warnings
        and verify queue analysis, screen margin classification, Castelia Sewers
        lookahead, variable resolution, safety negatives, and queue rewriting."""
        cc = shutil.which("cc") or shutil.which("clang") or shutil.which("gcc")
        self.assertIsNotNone(cc)

        header_src = extract_new_file_from_patch(
            ROOT / "patches/pokebw2/0005-wide-field-menus-dialogue-and-banners.patch",
            "include/field/script/script_wide_margin.h",
        )

        harness = r"""
#include "script_wide_margin.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static u32 qword(u16 code, u16 count) {
    return ((u32)count << 16) | (u32)code;
}

typedef struct {
    u16 varId;
    u16 resolvedId;
} MockVar;

static u16 mock_resolve(u16 raw, void *ctx) {
    MockVar *mv = (MockVar *)ctx;
    if (mv && raw == mv->varId) {
        return mv->resolvedId;
    }
    return raw;
}

static size_t emit_u16(u8 *buf, size_t pos, u16 v) {
    buf[pos] = (u8)(v & 0xffu);
    buf[pos + 1] = (u8)(v >> 8);
    return pos + 2;
}

static size_t emit_s32(u8 *buf, size_t pos, s32 v) {
    u32 u = (u32)v;
    buf[pos] = (u8)(u & 0xffu);
    buf[pos + 1] = (u8)((u >> 8) & 0xffu);
    buf[pos + 2] = (u8)((u >> 16) & 0xffu);
    buf[pos + 3] = (u8)((u >> 24) & 0xffu);
    return pos + 4;
}

static void test_classify_actions(void) {
    s8 dx = 0, dz = 0;
    u8 dir = 0, ext = 0, isHide = 0;

    /* WALK_8F_RIGHT (0x0F = 0x0C + DIR_RIGHT) */
    assert(FieldWideMargin_ClassifyAction(0x0f, &dx, &dz, &dir, &ext, &isHide) == 1);
    assert(dx == 1 && dz == 0 && dir == DIR_RIGHT && ext == 1 && isHide == 0);

    /* DASH_LEFT (0x5A = 0x58 + DIR_LEFT) */
    assert(FieldWideMargin_ClassifyAction(0x5a, &dx, &dz, &dir, &ext, &isHide) == 1);
    assert(dx == -1 && dz == 0 && dir == DIR_LEFT && ext == 1 && isHide == 0);

    /* JUMP_2_UP (0x38 + DIR_UP) — displaces 2 tiles, NOT extendable */
    assert(FieldWideMargin_ClassifyAction(0x38, &dx, &dz, &dir, &ext, &isHide) == 1);
    assert(dx == 0 && dz == -2 && dir == DIR_UP && ext == 0 && isHide == 0);

    /* SET_HIDDEN_FLAG (0x45) — not a movement, sets isHide */
    assert(FieldWideMargin_ClassifyAction(0x45, &dx, &dz, &dir, &ext, &isHide) == 0);
    assert(isHide == 1);

    /* Non-move turn/emote */
    assert(FieldWideMargin_ClassifyAction(0x00, &dx, &dz, &dir, &ext, &isHide) == 0);
    assert(isHide == 0);
}

static void test_analyze_and_extend_queue(void) {
    u32 q[] = {
        qword(0x03, 1),   /* TURN_RIGHT */
        qword(0x0f, 7),   /* WALK_8F_RIGHT x 7 */
        qword(0x45, 1),   /* SET_HIDDEN_FLAG */
        qword(ACTION_COMMAND_END, 0),
    };
    FieldWideQueueSummary sum;
    FieldWideMargin_AnalyzeQueue(q, &sum);
    assert(sum.entryCount == 3);
    assert(sum.terminator == ACTION_COMMAND_END);
    assert(sum.totalDx == 7 && sum.totalDz == 0);
    assert(sum.firstMoveIdx == 1 && sum.firstMoveDir == DIR_RIGHT && sum.firstMoveExtendable == 1);
    assert(sum.lastMoveIdx == 1 && sum.lastMoveDir == DIR_RIGHT && sum.lastMoveExtendable == 1);
    assert(sum.endsWithHide == 1);
    assert(sum.truncated == 0);

    u32 dst[8];
    u16 written = FieldWideMargin_BuildExtendedQueue(q, &sum, sum.lastMoveIdx, 3, dst, 8);
    assert(written == 4);
    assert(dst[0] == q[0]);
    assert((dst[1] & 0xffffu) == 0x0f && (dst[1] >> 16) == 10);
    assert(dst[2] == q[2]);
    assert(dst[3] == ACTION_COMMAND_END_KEEP);
}

static void test_classify_screen(void) {
    /* 4:3 canonical mode (extraX=0, extraTop=0) must always be a no-op */
    assert(FieldWideMargin_ClassifyScreen(270, 96, 0, 0) == WIDE_MARGIN_NONE);
    assert(FieldWideMargin_ClassifyScreen(-20, 96, 0, 0) == WIDE_MARGIN_NONE);

    /* 5:3 wide mode (extraX=32, extraTop=0, pad=18 -> wide [-50..305]) */
    assert(FieldWideMargin_ClassifyScreen(128, 96, 32, 0) == WIDE_MARGIN_INSIDE_43);
    assert(FieldWideMargin_ClassifyScreen(275, 96, 32, 0) == WIDE_MARGIN_RIGHT);
    assert(FieldWideMargin_ClassifyScreen(-18, 96, 32, 0) == WIDE_MARGIN_LEFT);
    assert(FieldWideMargin_ClassifyScreen(310, 96, 32, 0) == WIDE_MARGIN_OFFSCREEN);
    assert(FieldWideMargin_ClassifyScreen(-55, 96, 32, 0) == WIDE_MARGIN_OFFSCREEN);

    /* PixelField wide mode (extraX=72, extraTop=24) */
    assert(FieldWideMargin_ClassifyScreen(320, 96, 72, 24) == WIDE_MARGIN_RIGHT);
    assert(FieldWideMargin_ClassifyScreen(128, -12, 72, 24) == WIDE_MARGIN_TOP);
    assert(FieldWideMargin_ClassifyScreen(128, 210, 72, 24) == WIDE_MARGIN_BOTTOM);
    assert(FieldWideMargin_ClassifyScreen(350, 96, 72, 24) == WIDE_MARGIN_OFFSCREEN);
}

static void test_castelia_sewers_lookahead(void) {
    /* Exact Castelia Sewers post-double-battle pattern:
     *   [Hugh ActorCommandExec already consumed; PC is right after it]
     *   0x065 ActorCommandWait
     *   0x03D ActorMessage(8 bytes)   -- Burgh speaks
     *   0x03E ActorMessageClose(0 bytes)
     *   0x064 ActorCommandExec(BURGH=12, rel=+40)
     *   0x065 ActorCommandWait
     *   0x06C ActorDelete(HUGH=11)
     *   0x06C ActorDelete(BURGH=12)
     *   0x002 VMHalt
     */
    u8 script[128];
    size_t p = 0;
    p = emit_u16(script, p, 0x065);
    p = emit_u16(script, p, 0x03d); memset(script + p, 0, 8); p += 8;
    p = emit_u16(script, p, 0x03e);
    p = emit_u16(script, p, 0x064); p = emit_u16(script, p, 12); p = emit_s32(script, p, 40);
    size_t afterBurghExec = p;
    p = emit_u16(script, p, 0x065);
    p = emit_u16(script, p, 0x06c); p = emit_u16(script, p, 11); /* Delete Hugh */
    p = emit_u16(script, p, 0x06c); p = emit_u16(script, p, 12); /* Delete Burgh */
    p = emit_u16(script, p, 0x002); /* VMHalt */

    /* Both Hugh and Burgh must be detected as exiting-and-deleted! */
    assert(FieldWideMargin_LookaheadWillRemove(script, script + p, 11, 11, DIR_RIGHT, NULL, NULL) == 1);
    assert(FieldWideMargin_LookaheadWillRemove(script + afterBurghExec, script + p, 12, 12, DIR_RIGHT, NULL, NULL) == 1);

    /* Unrelated actor 99 is NOT deleted -> must return 0 */
    assert(FieldWideMargin_LookaheadWillRemove(script, script + p, 99, 99, DIR_RIGHT, NULL, NULL) == 0);
}

static void test_lookahead_var_jump_call_and_negatives(void) {
    /* 1. Variable actor ID (0x8000 -> 15) deleted via ActorSetGPosition (0x06D) after VMJump */
    u8 s1[128];
    size_t p = 0;
    p = emit_u16(s1, p, 0x01e); /* VMJump +4 */
    p = emit_s32(s1, p, 4);
    p = emit_u16(s1, p, 0x000); p = emit_u16(s1, p, 0x000); /* skipped 4 bytes */
    p = emit_u16(s1, p, 0x06d); /* ActorSetGPosition(0x8000, x, y, z, dir) */
    p = emit_u16(s1, p, 0x8000);
    memset(s1 + p, 0, 8); p += 8;
    p = emit_u16(s1, p, 0x002);

    MockVar mv = { 0x8000, 15 };
    assert(FieldWideMargin_LookaheadWillRemove(s1, s1 + p, 15, 15, DIR_RIGHT, mock_resolve, &mv) == 1);

    /* 2. Actor walks right, then immediately walks LEFT (inward) before ActorDelete -> must return 0 */
    u8 s2[128];
    p = 0;
    p = emit_u16(s2, p, 0x065); /* ActorCommandWait */
    p = emit_u16(s2, p, 0x064); /* ActorCommandExec(7, rel) */
    p = emit_u16(s2, p, 7);
    size_t relPos = p;
    p = emit_s32(s2, p, 0);
    size_t afterExec = p;
    p = emit_u16(s2, p, 0x065);
    p = emit_u16(s2, p, 0x06c); p = emit_u16(s2, p, 7);
    p = emit_u16(s2, p, 0x002);
    /* Align to 4 bytes and append queue walking LEFT (0x0E) */
    while (p & 3u) s2[p++] = 0;
    emit_s32(s2, relPos, (s32)(p - afterExec));
    u32 leftQ[2] = { qword(0x0e, 4), qword(ACTION_COMMAND_END, 0) };
    memcpy(s2 + p, leftQ, sizeof(leftQ));
    p += sizeof(leftQ);

    assert(FieldWideMargin_LookaheadWillRemove(s2, s2 + p, 7, 7, DIR_RIGHT, NULL, NULL) == 0);

    /* 3. VMCall into local subroutine that calls ActorDelete -> must return 1 */
    u8 s3[128];
    p = 0;
    p = emit_u16(s3, p, 0x004); /* VMCall */
    size_t callRel = p;
    p = emit_s32(s3, p, 0);
    size_t afterCall = p;
    p = emit_u16(s3, p, 0x002); /* VMHalt */
    emit_s32(s3, callRel, (s32)(p - afterCall));
    p = emit_u16(s3, p, 0x06c); p = emit_u16(s3, p, 21);
    p = emit_u16(s3, p, 0x005); /* VMReturn */

    assert(FieldWideMargin_LookaheadWillRemove(s3, s3 + p, 21, 21, DIR_LEFT, NULL, NULL) == 1);
}

int main(void) {
    test_classify_actions();
    test_analyze_and_extend_queue();
    test_classify_screen();
    test_castelia_sewers_lookahead();
    test_lookahead_var_jump_call_and_negatives();
    puts("script_wide_margin: all host assertions passed");
    return 0;
}
"""
        with tempfile.TemporaryDirectory(prefix="wide-margin-") as td:
            d = Path(td)
            (d / "script_wide_margin.h").write_text(header_src)
            src = d / "test_wide_margin.c"
            src.write_text(harness)
            bin_path = d / "test_wide_margin"
            subprocess.run(
                [cc, "-std=c99", "-O2", "-Wall", "-Wextra", "-Werror",
                 f"-I{d}", str(src), "-o", str(bin_path)],
                check=True,
            )
            res = subprocess.run([str(bin_path)], check=True, capture_output=True, text=True)
            self.assertIn("all host assertions passed", res.stdout)

    def test_pica_float24_depth_guard_and_tex_hardening(self):
        """Verify PICA200 float24 depth cancellation guard (IMG_0593) and
        3D texture cache / GX queue hardening (IMG_0594) in patches 0004 & 0009."""
        p0009 = (ROOT / "patches/port/0009-resident-pica200-compositor-and-3d.patch").read_text()
        p0004 = (ROOT / "patches/port/0004-nitro-3d-geometry-engine.patch").read_text()

        # 1. Float24 depth guard invariants in port_gx3d_pica.c
        self.assertIn("0.995f*(1.0f-DEPTH_NEAR)", p0009)
        self.assertIn("fabsf(lo)*k>32.0f || fabsf(hi)*k>32.0f", p0009)

        # Mathematical verification of the exact guard condition:
        depth_near, depth_far = 0.001, 0.995
        # Tight orthographic VS cut-in cluster (lo=0.682, hi=0.685):
        lo, hi = 0.682, 0.685
        k = (depth_far - depth_near) / (hi - lo)
        self.assertGreater(abs(lo) * k, 32.0, "VS cut-in cluster must trigger CPU float32 depth remap")
        # CPU float32 remapped clip-space z/w stays safely inside [-0.995, -0.001],
        # and division-free z*k + (lo*k - depth_near)*w matches -(depth_near + (d-lo)*k)*w:
        bias = lo * k - depth_near
        for d in (lo, 0.5 * (lo + hi), hi):
            w = 4.0
            z = -d * w
            z_ndc = (z * k + bias * w) / w
            self.assertAlmostEqual(z_ndc, -(depth_near + (d - lo) * k), places=6)
            self.assertGreaterEqual(z_ndc, -depth_far - 1e-6)
            self.assertLessEqual(z_ndc, -depth_near + 1e-6)
        # Overworld perspective Z-buffer range (near=1, far=1025 -> lo=0.88, hi=0.999 -> hi*k=8.3):
        for lo_ow, hi_ow in ((0.05, 0.99), (0.88, 0.999)):
            k_ow = (depth_far - depth_near) / (hi_ow - lo_ow)
            self.assertLessEqual(max(abs(lo_ow), abs(hi_ow)) * k_ow, 32.0,
                                 "Overworld perspective scenes must keep GPU fast-path depth remap")

        # 2. White-box texture hardening invariants (IMG_0594)
        self.assertIn("#define GX_QUEUE_ENTRIES 256", p0009)
        self.assertIn("static int tex_banks_mapped(uint32_t param,uint32_t palette)", p0009)
        self.assertIn("tex!=NULL && tex!=&sCapTex", p0009)
        self.assertIn("GX_TextureCopy((u32*)buf,0,(u32*)e->tex.data,0,(u32)e->bytes,8)", p0009)
        self.assertIn("NitroPort_TexVramGenBump();", p0004)


if __name__ == "__main__":
    unittest.main()
