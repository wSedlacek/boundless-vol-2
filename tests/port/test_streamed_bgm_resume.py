from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
PATCH_0002 = ROOT / "compat/boundless-b2/patches/0002-arm9-sdat-arc-billboard-area.patch"


def _extract_streamed_bgm_c(patch_text: str) -> str:
    """Extract the added bb2_* streamed BGM helpers directly from compat patch 0002."""
    lines = []
    in_game_main = False
    recording = False
    for raw in patch_text.splitlines():
        if raw.startswith("diff --git "):
            in_game_main = "a/src/system/game/game_main.c" in raw
            recording = False
            continue
        if not in_game_main:
            continue
        if raw.startswith("+") and not raw.startswith("+++"):
            line = raw[1:]
            if "#define BB2_BGM_STRM_BUFFER_PER_CH" in line:
                recording = True
            if recording:
                lines.append(line)
                if line == "}" and any("bb2_updateStreamedBgm(void)" in l for l in lines):
                    break
    src = "\n".join(lines)
    assert "bb2_updateStreamedBgm(void)" in src, "Failed to extract bb2_updateStreamedBgm from patch 0002"
    return src


HARNESS_HEAD = r"""
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef int16_t s16;
typedef int32_t s32;
typedef int BOOL;
#define TRUE 1
#define FALSE 0
#define ATTRIBUTE_ALIGN(x)
#define NNS_SND_HEAP_INVALID_HANDLE ((void *)0)

typedef struct { int playerNo; } NNSSndArcStrmInfo;
typedef struct { int dummy; } NNSSndStrmPlayer;
typedef struct { NNSSndStrmPlayer *player; } NNSSndStrmHandle;
typedef void *NNSSndHandle;
typedef void *NNSSndHeapHandle;

static NNSSndStrmPlayer sMockPlayer;
static BOOL sStreamInit = FALSE;
static s32 sDepth = 0;
static u32 sSeqNo = 0;
static int sPlayingCount = 0;
static u32 sMockPosMs = 0;
static int sMockVol = 127;
static u16 sMockJbTrack = 0;
static s32 sMockJbDepth = -1;
static BOOL sMockJbMeAbove = FALSE;

static int sStartCalls = 0;
static int sLastStartStrm = -1;
static u32 sLastStartOffsetMs = 0;
static int sStopCalls = 0;

static BOOL sVir8Active = FALSE;
static u32 sMockVir8Frame = 0;
static int sVir8StartCalls = 0;
static u32 sLastVir8Seq = 0;
static u32 sLastVir8StartFrame = 0;
static int sVir8StopCalls = 0;
static int sLastVir8Vol = -1;

static BOOL bb2_vir8_is_seq(u32 seqNo) {
    return seqNo == 2974u || seqNo == 3003u;
}
static BOOL bb2_vir8_player_start(u32 seqNo, u32 resumeFrame) {
    sVir8StartCalls++;
    sLastVir8Seq = seqNo;
    sLastVir8StartFrame = resumeFrame;
    sVir8Active = TRUE;
    return TRUE;
}
static u32 bb2_vir8_player_stop(void) {
    sVir8StopCalls++;
    sVir8Active = FALSE;
    return sMockVir8Frame;
}
static void bb2_vir8_player_set_volume(int vol) { sLastVir8Vol = vol; }
static BOOL bb2_vir8_player_is_active(void) { return sVir8Active; }

static BOOL GFL_SoundStreamCheckInit(void) { return sStreamInit; }
static s32 GFL_SoundBGMStack_GetDepth(void) { return sDepth; }
static u32 GFL_SoundGetLastResourceID(void) { return sSeqNo; }
static int NNS_SndPlayerCountPlayingSeqBySeqNo(int seqNo) { return seqNo != 0 ? sPlayingCount : 0; }
static NNSSndHandle GFL_SoundBGMGetHandle(void) { return (void *)1; }
static int NNS_SndPlayerGetCurrentVolume(NNSSndHandle h) { (void)h; return sMockVol; }
static u16 bb2_jukebox_get_track(void) { return sMockJbTrack; }
static s32 GFL_SoundBGMStack_FindSeq(u32 seq) { return (sMockJbTrack != 0 && seq == sMockJbTrack) ? sMockJbDepth : -1; }
static BOOL GFL_SoundBGMStack_HasMeAbove(s32 depth) { (void)depth; return sMockJbMeAbove; }
static NNSSndHandle *GFL_SoundBGMStack_GetEntryHandle(s32 depth) {
    static NNSSndHandle sMockHandle = (void *)1;
    (void)depth;
    return &sMockHandle;
}

static s16 bb2_bgm_seq_to_stream(u32 seqNo) {
    if (seqNo == 2964u) return 12;
    if (seqNo == 2965u) return 15;
    return -1;
}

static const NNSSndArcStrmInfo *NNS_SndArcGetStrmInfo(int strmNo) {
    static NNSSndArcStrmInfo info = { 0 };
    return strmNo >= 0 ? &info : NULL;
}
static void NNS_SndArcStrmInit(u32 prio, NNSSndHeapHandle heap) { (void)prio; (void)heap; }
static void NNS_SndStrmHandleInit(NNSSndStrmHandle *h) { h->player = NULL; }
static BOOL NNS_SndArcStrmSetPlayerBuffer(int playerNo, void *buf, u32 size) {
    (void)playerNo; (void)buf; (void)size; return TRUE;
}
static BOOL NNS_SndArcStrmStart(NNSSndStrmHandle *h, int strmNo, u32 offsetMs) {
    sStartCalls++;
    sLastStartStrm = strmNo;
    sLastStartOffsetMs = offsetMs;
    h->player = &sMockPlayer;
    return TRUE;
}
static void NNS_SndArcStrmStop(NNSSndStrmHandle *h, int fade) {
    (void)fade;
    sStopCalls++;
    h->player = NULL;
}
static u32 NNS_SndArcStrmGetCurrentPlayingPos(NNSSndStrmHandle *h) {
    return h->player != NULL ? sMockPosMs : 0u;
}
static void NNS_SndArcStrmSetVolume(NNSSndStrmHandle *h, int vol) { (void)h; (void)vol; }
"""

HARNESS_MAIN = r"""
int main(void) {
    /* 1. Battle starts with streamed track 12 at depth 0 -> starts at 0 ms. */
    sDepth = 0; sSeqNo = 2964u; sPlayingCount = 1; sMockPosMs = 0;
    bb2_updateStreamedBgm();
    assert(sStartCalls == 1 && sLastStartStrm == 12 && sLastStartOffsetMs == 0u);

    /* 2. 25.4s in, SEQ_ME_LVUP pushes onto BGM stack (depth 1). */
    sMockPosMs = 25400u;
    sDepth = 1; sSeqNo = 0x515u; sPlayingCount = 1;
    bb2_updateStreamedBgm();
    assert(sStopCalls == 1);
    /* Multiple frames while fanfare plays must keep saved offset intact. */
    bb2_updateStreamedBgm();
    bb2_updateStreamedBgm();
    assert(sStartCalls == 1);

    /* 3. Fanfare ends & pops back to depth 0 -> resumes stream 12 at 25400 ms! */
    sDepth = 0; sSeqNo = 2964u; sPlayingCount = 1;
    bb2_updateStreamedBgm();
    assert(sStartCalls == 2 && sLastStartStrm == 12 && sLastStartOffsetMs == 25400u);

    /* 4. Back-to-back move-learned jingle at 28100 ms -> resumes at 28100 ms! */
    sMockPosMs = 28100u;
    sDepth = 1; sSeqNo = 0x515u;
    bb2_updateStreamedBgm();
    sDepth = 0; sSeqNo = 2964u;
    bb2_updateStreamedBgm();
    assert(sStartCalls == 3 && sLastStartStrm == 12 && sLastStartOffsetMs == 28100u);

    /* 5. Nested push: streamed track 12 (depth 0 @ 31000 ms) -> streamed track 15 (depth 1 @ 9500 ms) -> ME (depth 2). */
    sMockPosMs = 31000u;
    sDepth = 1; sSeqNo = 2965u;
    bb2_updateStreamedBgm();
    assert(sStartCalls == 4 && sLastStartStrm == 15 && sLastStartOffsetMs == 0u);

    sMockPosMs = 9500u;
    sDepth = 2; sSeqNo = 0x515u;
    bb2_updateStreamedBgm();
    /* Pop to depth 1 -> resumes track 15 at 9500 ms. */
    sDepth = 1; sSeqNo = 2965u;
    bb2_updateStreamedBgm();
    assert(sStartCalls == 5 && sLastStartStrm == 15 && sLastStartOffsetMs == 9500u);
    /* Pop to depth 0 -> resumes track 12 at 31000 ms. */
    sDepth = 0; sSeqNo = 2964u;
    bb2_updateStreamedBgm();
    assert(sStartCalls == 6 && sLastStartStrm == 12 && sLastStartOffsetMs == 31000u);

    /* 6. Battle ends -> victory theme (non-streamed) at depth 0 clears saved offset; next battle starts at 0 ms! */
    sMockPosMs = 42000u;
    sDepth = 0; sSeqNo = 0x410u; sPlayingCount = 1;
    bb2_updateStreamedBgm();
    sDepth = 0; sSeqNo = 2964u; sPlayingCount = 1;
    bb2_updateStreamedBgm();
    assert(sStartCalls == 7 && sLastStartStrm == 12 && sLastStartOffsetMs == 0u);

    /* 7. Title stream init clears saved state. */
    sMockPosMs = 15000u;
    sDepth = 1; sSeqNo = 0x515u;
    bb2_updateStreamedBgm();
    sStreamInit = TRUE;
    bb2_updateStreamedBgm();
    sStreamInit = FALSE;
    sDepth = 0; sSeqNo = 2964u;
    bb2_updateStreamedBgm();
    assert(sStartCalls == 8 && sLastStartStrm == 12 && sLastStartOffsetMs == 0u);

    /* 8. Jukebox streamed track at depth 0 persists while battle slot pushed at depth 1, pauses on ME, resumes on pop. */
    sMockJbTrack = 2964u; sMockJbDepth = 0; sMockJbMeAbove = FALSE;
    sDepth = 1; sSeqNo = 0xFFFFu; sPlayingCount = 0; sMockPosMs = 18500u;
    bb2_updateStreamedBgm();
    assert(sStartCalls == 8); /* stays continuously playing! */
    sMockJbMeAbove = TRUE; sDepth = 1; sSeqNo = 0x515u; sPlayingCount = 1;
    bb2_updateStreamedBgm();
    assert(sStopCalls > 0);
    sMockJbMeAbove = FALSE; sDepth = 0; sSeqNo = 2964u;
    bb2_updateStreamedBgm();
    assert(sStartCalls == 9 && sLastStartStrm == 12 && sLastStartOffsetMs == 18500u);

    /* 9. VIR8 custom OST track starts, pauses across ME fanfare saving frame, resumes at saved frame, and updates volume. */
    sMockJbTrack = 0; sMockJbDepth = -1; sMockJbMeAbove = FALSE;
    sDepth = 0; sSeqNo = 2974u; sPlayingCount = 1; sMockVir8Frame = 0; sMockVol = 96;
    bb2_updateStreamedBgm();
    assert(sVir8StartCalls == 1 && sLastVir8Seq == 2974u && sLastVir8StartFrame == 0u && sLastVir8Vol == 96);

    sMockVir8Frame = 420u;
    sDepth = 1; sSeqNo = 0x515u; sPlayingCount = 1;
    bb2_updateStreamedBgm();
    assert(sVir8StopCalls == 1 && !sVir8Active);

    sMockVol = 127;
    sDepth = 0; sSeqNo = 2974u; sPlayingCount = 1;
    bb2_updateStreamedBgm();
    assert(sVir8StartCalls == 2 && sLastVir8Seq == 2974u && sLastVir8StartFrame == 420u && sLastVir8Vol == 127);

    /* Stopping to normal non-VIR8 BGM at depth 0 stops VIR8 and clears saved resume frame. */
    sMockVir8Frame = 999u;
    sDepth = 0; sSeqNo = 0x410u; sPlayingCount = 1;
    bb2_updateStreamedBgm();
    assert(sVir8StopCalls == 2 && !sVir8Active);
    sDepth = 0; sSeqNo = 2974u; sPlayingCount = 1;
    bb2_updateStreamedBgm();
    assert(sVir8StartCalls == 3 && sLastVir8Seq == 2974u && sLastVir8StartFrame == 0u);

    printf("streamed_bgm_resume: all 9 scenarios passed\n");
    return 0;
}
"""


class StreamedBgmResumeTests(unittest.TestCase):
    def test_streamed_bgm_resumes_offset_across_level_up_and_nested_pushes(self):
        patch_text = PATCH_0002.read_text()
        extracted = _extract_streamed_bgm_c(patch_text)
        with tempfile.TemporaryDirectory() as tmpdir:
            src_path = Path(tmpdir) / "test_resume.c"
            bin_path = Path(tmpdir) / "test_resume"
            src_path.write_text(HARNESS_HEAD + "\n" + extracted + "\n" + HARNESS_MAIN)
            subprocess.run(
                ["cc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", str(src_path), "-o", str(bin_path)],
                check=True,
            )
            res = subprocess.run([str(bin_path)], check=True, text=True, capture_output=True)
            self.assertIn("all 9 scenarios passed", res.stdout)


if __name__ == "__main__":
    unittest.main()
