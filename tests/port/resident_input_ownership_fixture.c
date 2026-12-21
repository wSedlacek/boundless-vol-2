#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
typedef uint32_t u32;
typedef uint8_t u8;
u8 NitroPort_IoReg[0x1100];
static int sAOnTop = 1;
static void NitroPort_ComposeTraceRegisters(int kind, int screen, uint32_t frame, uint32_t display, int bright) {
    (void)kind; (void)screen; (void)frame; (void)display; (void)bright;
}
#define KEY_TOUCH 0x10000u
#define KEY_ZL (1u << 14)
#define NitroPort_Log(...) ((void)0)
#define NitroPort_OtelFlush() ((void)0)
static volatile bool sZlFastForward;
static struct ScriptStep { uint32_t frames; uint16_t held; uint8_t touch, tx, ty; } step = {1, 0x400, 0, 0, 0}, *sScript = &step;
static int sScriptSteps = 1, sScriptAt;
static uint32_t sScriptLeft = 1, sGameFrames;
static volatile int sScriptOwnsInput;
static int sRemaster = 1;
static uint16_t buttons, touchX, touchY;
static int touchDown, physicalPolls;
typedef struct { uint16_t px, py; } touchPosition;
static void hidScanInput(void) { physicalPolls++; }
static u32 hidKeysHeld(void) { return KEY_TOUCH | 1; }
static void hidTouchRead(touchPosition *p) { p->px = 200; p->py = 100; }
static uint16_t DsButtons(u32 held) { return held & 0xFFF; }
static void NitroPort_SetButtons(uint16_t held, int lid) { (void)lid; buttons = held; }
static void NitroPort_SetTouch(int down, uint16_t x, uint16_t y) {
    touchDown = down; touchX = x; touchY = y;
}
static int NitroPort_LowerMenuOn(void) { return 0; }
static int NitroPort_LowerMenuKeptShown(void) { return 0; }
static int NitroPort_ComposeLowerMenuShown(void) { return 0; }
static int NitroPort_LowerMenuTouch(int down, int x, int y, int *ox, int *oy) {
    (void)down; (void)x; (void)y; (void)ox; (void)oy; return 0;
}
static void ScriptLoad(void) { assert(!"already loaded"); }
static void CaptureStep(void) {}
static void ShotStep(int isDone) { (void)isDone; }
#include "../../3ds_port/nitro/include/nitro_port_testbed.h"
void NitroPort_TestbedSetGameFrame(uint32_t frame) { assert(frame == sGameFrames); }
void NitroPort_TestbedWaitFrameGate(void) {}
void NitroPort_TestbedMaybeCaptureAnimFrame(void) {}
int NitroPort_TestbedIsActive(void) { return 0; }
int NitroPort_TestbedApplyInput(uint16_t *buttonsOut, uint8_t *touch, uint8_t *tx, uint8_t *ty, int *zl) {
    (void)buttonsOut; (void)touch; (void)tx; (void)ty; (void)zl;
    assert(!"remote testbed is inactive");
    return 0;
}
#include "resident_input.inc"

int main(void) {
    ReadPhysicalGameInput();
    assert(buttons == 1 && touchDown && touchX == 160 && touchY == 80);
    NitroPort_GameFrameInput();
    assert(buttons == 0x400 && !touchDown && sScriptAt == 1);
    /* A V-blank between injection and the SDK read must not erase the
     * scripted key, even though the script's final step has completed. */
    ReadPhysicalGameInput();
    assert(buttons == 0x400 && !touchDown && physicalPolls == 1);
    NitroPort_GameFrameInput();
    ReadPhysicalGameInput();
    assert(buttons == 1 && touchDown && physicalPolls == 2);
    return 0;
}
