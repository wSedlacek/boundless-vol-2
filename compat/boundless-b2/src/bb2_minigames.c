/*
 * bb2_minigames.c — Native 60 FPS Widescreen Game Corner Mini-Apps using
 * genuine Pokémon Black 2 ROM graphics & hardware OAM sprites:
 *   - Real 32x32 Pokémon sprites from ARCID_POKEICON (Pikachu, Clefairy,
 *     Meowth, Voltorb) and real 24x24 item sprites from ARCID_ITEMGRA
 *     (Poké Ball, Star Piece, Cheri Berry, Amulet Coin) via CellActorSystem.
 *   - Official Black 2 metallic bottom TouchBar & Return button from
 *     ARCID_APP_MENU_COMMON (AppMenuCommon_LoadBarScreen + TOUCHBAR_SEQUENCE_RETURN).
 *   - Native Black 2 proportional GFL_Font (ARCID_FONT file 0 & compact numeric file 3).
 *   - Full 400x240 widescreen crimson velvet / emerald felt backdrop with
 *     edge-to-edge native Black 2 headbar on the 3DS top screen.
 *
 *   1. Voltorb Flip (Field Script Command 0x16b) — Authentic HGSS Levels 1..8
 *   2. Game Corner Slots (Field Script Command 0x171) — Platinum / Black 2 Cabinet
 *
 * Coins are persisted directly in Boundless EventWork 0x5012 (max 50,000).
 */

#include "bb2_minigames.h"
#include "bb2_ext_save.h"

#include "app/ui/ui_touch_bar.h"
#include "constants/arc.h"
#include "constants/sound.h"
#include "field/script/script.h"
#include "gfl/archive/archive_arc_tool.h"
#include "gfl/archive/archive_arc_util.h"
#include "gfl/gfl_graphics.h"
#include "gfl/graphics/graphics_bg_system.h"
#include "gfl/graphics/graphics_bmp.h"
#include "gfl/graphics/graphics_bmp_window.h"
#include "gfl/graphics/graphics_cell_actor.h"
#include "gfl/graphics/graphics_gx_layers.h"
#include "gfl/heap/heap.h"
#include "gfl/input/input_key.h"
#include "gfl/input/input_touch_panel.h"
#include "gfl/task/task_proc_system.h"
#include "gfl/task/task_tcb.h"
#include "gfl/text/text_string_buffer.h"
#include "nitro/gx.h"
#include "nitro/mi.h"
#include "pml/pml_item.h"
#include "pml/pml_pokemon_icon.h"
#include "system/game/game_data.h"
#include "system/game/game_field_event.h"
#include "system/game/game_system.h"
#include "system/sound/sound_system.h"
#include "system/ui/ui_app_menu_common.h"
#include "system/ui/ui_gf_font.h"
#include "system/ui/ui_print_system.h"
#include "system/ui/ui_wipe.h"

#if defined(SDK_PORT_3DS)
#include "port_wide_layout.h"
#endif

#include <string.h>

#define BB2_MINIGAME_HEAP  0x51u
#define BB2_COINS_WORK_ID  0x5012u
#define BB2_MAX_COINS      50000u

#define MG_RGB555(r, g, b) \
    ((u16)((((u32)(r) >> 3) & 31u) | ((((u32)(g) >> 3) & 31u) << 5) | ((((u32)(b) >> 3) & 31u) << 10)))

/* Mode 1: Authentic Platinum / Black 2 Game Corner Slots Palette */
enum {
    SC_TRANS   = 0,
    SC_INK     = 1,  /* Deep charcoal outline & main text */
    SC_SLATE   = 2,  /* Dark metallic console / recessed LED glass */
    SC_METAL   = 3,  /* Mid brushed steel */
    SC_SILVER  = 4,  /* Light chrome bevel / text shadow */
    SC_WHITE   = 5,  /* Crisp pure white */
    SC_IVORY   = 6,  /* Warm reel paper */
    SC_REELSH  = 7,  /* Cylindrical reel curve shade */
    SC_VELV_DK = 8,  /* Deep ruby casino velvet */
    SC_VELV_MD = 9,  /* Mid crimson casino velvet */
    SC_RED     = 10, /* Glossy arcade crimson */
    SC_BRASS   = 11, /* Brushed brass bevel shadow */
    SC_GOLD    = 12, /* Gleaming casino gold */
    SC_GLINT   = 13, /* Specular cream-gold glint */
    SC_GREEN   = 14, /* Illuminated emerald arcade dome */
    SC_GREEN_D = 15, /* Deep emerald dome shadow / accent */
};

static const u16 kPalSlots[16] = {
    0x0000,
    MG_RGB555( 22,  24,  34), /* 1  SC_INK */
    MG_RGB555( 40,  46,  60), /* 2  SC_SLATE */
    MG_RGB555( 82,  92, 114), /* 3  SC_METAL */
    MG_RGB555(166, 178, 198), /* 4  SC_SILVER */
    MG_RGB555(255, 255, 255), /* 5  SC_WHITE */
    MG_RGB555(252, 248, 238), /* 6  SC_IVORY */
    MG_RGB555(204, 196, 176), /* 7  SC_REELSH */
    MG_RGB555( 94,  18,  38), /* 8  SC_VELV_DK */
    MG_RGB555(134,  28,  54), /* 9  SC_VELV_MD */
    MG_RGB555(224,  44,  58), /* 10 SC_RED */
    MG_RGB555(176, 116,  24), /* 11 SC_BRASS */
    MG_RGB555(246, 198,  44), /* 12 SC_GOLD */
    MG_RGB555(255, 244, 172), /* 13 SC_GLINT */
    MG_RGB555( 44, 194, 102), /* 14 SC_GREEN */
    MG_RGB555( 22, 124,  66), /* 15 SC_GREEN_D */
};

/* Mode 0: Authentic HGSS Voltorb Flip Palette (Emerald Felt + 5-Color Clue Tiles) */
enum {
    VC_TRANS   = 0,
    VC_INK     = 1,
    VC_FELT_DK = 2,
    VC_FELT_MD = 3,
    VC_CARD_GN = 4,
    VC_WHITE   = 5,
    VC_IVORY   = 6,
    VC_SHADOW  = 7,
    VC_WOOD    = 8,
    VC_GOLD    = 9,
    VC_RED     = 10,
    VC_GREEN   = 11,
    VC_AMBER   = 12,
    VC_BLUE    = 13,
    VC_PURPLE  = 14,
    VC_SLATE   = 15,
};

static const u16 kPalVoltorb[16] = {
    0x0000,
    MG_RGB555( 26,  30,  36), /* 1  VC_INK */
    MG_RGB555( 20,  94,  58), /* 2  VC_FELT_DK */
    MG_RGB555( 32, 128,  78), /* 3  VC_FELT_MD */
    MG_RGB555( 56, 172, 108), /* 4  VC_CARD_GN */
    MG_RGB555(255, 255, 255), /* 5  VC_WHITE */
    MG_RGB555(250, 244, 224), /* 6  VC_IVORY */
    MG_RGB555(198, 188, 156), /* 7  VC_SHADOW */
    MG_RGB555( 16,  64,  40), /* 8  VC_WOOD */
    MG_RGB555(248, 204,  48), /* 9  VC_GOLD */
    MG_RGB555(224,  64,  58), /* 10 VC_RED */
    MG_RGB555( 58, 172,  76), /* 11 VC_GREEN */
    MG_RGB555(234, 152,  42), /* 12 VC_AMBER */
    MG_RGB555( 58, 138, 226), /* 13 VC_BLUE */
    MG_RGB555(156,  92, 218), /* 14 VC_PURPLE */
    MG_RGB555( 44,  52,  66), /* 15 VC_SLATE */
};

static const u8 kClueColors[5] = { VC_RED, VC_GREEN, VC_AMBER, VC_BLUE, VC_PURPLE };

/* Full 512 KiB VRAM: BG + 128 KiB OBJ on BOTH Top (Sub) & Bottom (Main) screens! */
static const BGSystemVRAMConfig kMinigameVRAM = {
    GX_VRAM_BG_128_A,  GX_VRAM_BGEXTPLTT_NONE,  GX_VRAM_SUB_BG_128_C,        GX_VRAM_SUB_BGEXTPLTT_NONE,
    GX_VRAM_OBJ_128_B, GX_VRAM_OBJEXTPLTT_NONE, GX_VRAM_SUB_OBJ_128_D,       GX_VRAM_SUB_OBJEXTPLTT_NONE,
    GX_VRAM_TEX_NONE,  GX_VRAM_TEXPLTT_NONE,    GX_OBJVRAMMODE_CHAR_1D_128K, GX_OBJVRAMMODE_CHAR_1D_128K,
};

#if defined(SDK_PORT_3DS)
static const short kMinigameWideMain[][8] = {
    WIDE_MOVE(WIDE_BG(0) | WIDE_BG(1) | WIDE_BG(2) | WIDE_BG(3), 0, 256, 0, 256, 0),
};
static const short kMinigameWideSub[][8] = {
    WIDE_SHOW(WIDE_BG(3), 0, 192, 0, 256, 0),
    WIDE_MOVE(WIDE_BG(0) | WIDE_BG(1), 0, 192, 0, 256, 0),
};
#endif

/* ============================================================================
 * Native Black 2 GFL_Font StringBuf Helper & Crisp Drawing Primitives
 * ============================================================================ */

#define MG_STRBUF_MAGIC 0xB6F8D2ECu
#define MG_STRBUF_CAP   96u

typedef struct {
    u16 size;
    u16 length;
    u32 magic;
    u16 chars[MG_STRBUF_CAP];
} MgStrBuf;

static void mg_sb_set(MgStrBuf *sb, const char *s) {
    sb->size = MG_STRBUF_CAP;
    sb->length = 0u;
    sb->magic = MG_STRBUF_MAGIC;
    if (s) {
        while (*s && sb->length + 1u < sb->size) {
            sb->chars[sb->length++] = (u16)(u8)(*s++);
        }
    }
    sb->chars[sb->length] = 0xFFFFu;
}

static void mg_u32_to_str(u32 v, char *buf, int minDigits) {
    char tmp[12];
    int n = 0;
    do {
        tmp[n++] = (char)('0' + (v % 10u));
        v /= 10u;
    } while (v > 0u || n < minDigits);
    for (int i = 0; i < n; i++) buf[i] = tmp[n - 1 - i];
    buf[n] = '\0';
}

static void mg_print(GFLBitmap *bmp, Font *font, int x, int y, const char *text, u8 fg, u8 sh) {
    if (!bmp || !font || !text) return;
    MgStrBuf sb;
    mg_sb_set(&sb, text);
    GFL_TextRendererDrawToBitmapEx(bmp, (s16)x, (s16)y, (const StringBuf *)&sb, font, PRINT_COLOR(fg, sh, 0));
}

static int mg_text_width(Font *font, const char *text) {
    if (!font || !text) return 0;
    MgStrBuf sb;
    mg_sb_set(&sb, text);
    return (int)GFL_FontGetBlockWidth((const StringBuf *)&sb, font, 0u);
}

static void mg_print_centered(GFLBitmap *bmp, Font *font, int cx, int y, const char *text, u8 fg, u8 sh) {
    int w = mg_text_width(font, text);
    mg_print(bmp, font, cx - (w >> 1), y, text, fg, sh);
}

static inline void mg_px(GFLBitmap *bmp, int x, int y, u8 col) {
    if (!bmp || x < 0 || y < 0 || x >= (int)bmp->width || y >= (int)bmp->height) return;
    int tx = x >> 3;
    int ty = y >> 3;
    int tw = bmp->width >> 3;
    int px = x & 7;
    int py = y & 7;
    u8 *p = (u8 *)bmp->pixels + (ty * tw + tx) * 32 + py * 4 + (px >> 1);
    if (px & 1) *p = (u8)((*p & 0x0Fu) | ((col & 0x0Fu) << 4));
    else        *p = (u8)((*p & 0xF0u) | (col & 0x0Fu));
}

static void mg_rect(GFLBitmap *bmp, int x, int y, int w, int h, u8 col) {
    for (int yy = y; yy < y + h; yy++) {
        for (int xx = x; xx < x + w; xx++) {
            mg_px(bmp, xx, yy, col);
        }
    }
}

/* Rounded 3D bevelled Gen 4/5 panel */
static void mg_panel(GFLBitmap *bmp, int x, int y, int w, int h,
                     u8 fill, u8 hi, u8 lo, u8 outline) {
    if (w < 4 || h < 4) return;
    mg_rect(bmp, x + 1, y + 1, w - 2, h - 2, fill);
    mg_rect(bmp, x + 1, y, w - 2, 1, outline);
    mg_rect(bmp, x + 1, y + h - 1, w - 2, 1, outline);
    mg_rect(bmp, x, y + 1, 1, h - 2, outline);
    mg_rect(bmp, x + w - 1, y + 1, 1, h - 2, outline);
    if (hi != fill) {
        mg_rect(bmp, x + 2, y + 1, w - 4, 1, hi);
        mg_rect(bmp, x + 1, y + 2, 1, h - 4, hi);
    }
    if (lo != fill) {
        mg_rect(bmp, x + 2, y + h - 2, w - 4, 1, lo);
        mg_rect(bmp, x + w - 2, y + 2, 1, h - 4, lo);
    }
}

/* Authentic Black 2 octagonal chamfered button (matches Battle FIGHT! / Move Select geometry!) */
static void mg_gen5_octagon(GFLBitmap *bmp, int x, int y, int w, int h, int cut,
                            u8 fill, u8 hi, u8 lo, u8 rim, u8 ink) {
    for (int dy = 0; dy < h; dy++) {
        int indent = 0;
        if (dy < cut) indent = cut - dy;
        else if (dy >= h - cut) indent = dy - (h - 1 - cut);
        int x0 = x + indent;
        int x1 = x + w - 1 - indent;
        if (x0 >= x1) continue;
        for (int xx = x0; xx <= x1; xx++) {
            BOOL onEdge = (dy == 0 || dy == h - 1 || xx == x0 || xx == x1);
            BOOL onRim  = (dy == 1 || dy == h - 2 || xx == x0 + 1 || xx == x1 - 1);
            u8 col = fill;
            if (onEdge) col = ink;
            else if (onRim) col = (dy < (h >> 1)) ? hi : rim;
            else if (dy <= 4) col = hi;
            else if (dy >= h - 4) col = lo;
            mg_px(bmp, xx, y + dy, col);
        }
    }
}

/* Genuine 3D Circular Glossy Arcade Dome Button (recessed chrome bezel + curved specular dome!) */
static void mg_arcade_dome_btn(GFLBitmap *bmp, int cx, int cy, int rad,
                               u8 bodyCol, u8 hiCol, u8 shadeCol, BOOL pressed) {
    int dyOff = pressed ? 2 : 0;
    int rOuter = rad + 3;
    int rOuter2 = rOuter * rOuter;
    int rRim2   = (rad + 1) * (rad + 1);
    int rInner2 = (rad - 1) * (rad - 1);
    /* Outer recessed chrome collar ring */
    for (int dy = -rOuter; dy <= rOuter + 2; dy++) {
        for (int dx = -rOuter; dx <= rOuter; dx++) {
            int d2 = dx * dx + dy * dy;
            if (d2 <= rOuter2) {
                u8 c;
                if (d2 > (rOuter - 1) * (rOuter - 1)) c = SC_INK;
                else if (d2 > rRim2) c = (dy < 0) ? SC_SILVER : SC_METAL;
                else c = SC_INK;
                mg_px(bmp, cx + dx, cy + dy, c);
            } else if (dy > 0 && dx * dx + (dy - 2) * (dy - 2) <= rOuter2) {
                mg_px(bmp, cx + dx, cy + dy, SC_INK);
            }
        }
    }
    /* Raised glossy button cap */
    for (int dy = -rad; dy <= rad; dy++) {
        for (int dx = -rad; dx <= rad; dx++) {
            int d2 = dx * dx + dy * dy;
            if (d2 > rInner2) continue;
            u8 c = bodyCol;
            if (d2 > (rad - 2) * (rad - 2)) {
                c = (dy < 0) ? hiCol : shadeCol;
            } else if (dy > rad / 2) {
                c = shadeCol;
            }
            mg_px(bmp, cx + dx, cy + dy + dyOff - 1, c);
        }
    }
    /* Smooth curved specular highlight arc on upper-left of dome */
    mg_rect(bmp, cx - 8, cy - rad + 4 + dyOff, 11, 2, hiCol);
    mg_rect(bmp, cx - 10, cy - rad + 6 + dyOff, 5, 2, hiCol);
    mg_rect(bmp, cx - 6, cy - rad + 4 + dyOff, 7, 1, SC_WHITE);
    mg_rect(bmp, cx - 9, cy - rad + 6 + dyOff, 3, 1, SC_WHITE);
}

/* Authentic Black 2 white double-bordered speech / status window */
static void mg_gen5_textbox(GFLBitmap *bmp, int x, int y, int w, int h,
                            u8 fill, u8 innerRim, u8 outerInk) {
    mg_panel(bmp, x, y, w, h, fill, innerRim, innerRim, outerInk);
    mg_rect(bmp, x + 2, y + 2, w - 4, h - 4, fill);
    mg_px(bmp, x + 2, y + 2, innerRim);
    mg_px(bmp, x + w - 3, y + 2, innerRim);
    mg_px(bmp, x + 2, y + h - 3, innerRim);
    mg_px(bmp, x + w - 3, y + h - 3, innerRim);
}

/* Sleek Gen 5 Black 2 headbar strip ("/// TITLE") */
static void mg_gen5_headbar(GFLBitmap *bmp, Font *font, const char *title, const char *rightTag,
                            u8 barBg, u8 slashCol, u8 trimCol, u8 textCol, u8 textSh, u8 ink) {
    mg_rect(bmp, 0, 0, 256, 17, barBg);
    mg_rect(bmp, 0, 17, 256, 1, trimCol);
    mg_rect(bmp, 0, 18, 256, 1, ink);
    for (int s = 0; s < 3; s++) {
        int sx = 6 + s * 6;
        for (int dy = 0; dy < 13; dy++) {
            int dx = (12 - dy) / 3;
            mg_px(bmp, sx + dx, 2 + dy, slashCol);
            mg_px(bmp, sx + dx + 1, 2 + dy, slashCol);
        }
    }
    mg_print(bmp, font, 28, 2, title, textCol, textSh);
    if (rightTag && rightTag[0]) {
        int tw = mg_text_width(font, rightTag);
        mg_print(bmp, font, 248 - tw, 2, rightTag, trimCol, ink);
    }
}

/* Crisp 7-segment glowing LED digit (7x11px) */
static void mg_led_digit(GFLBitmap *bmp, int x, int y, int d, u8 lit, u8 dim) {
    static const u8 kSeg[10] = { 0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F };
    u8 m = (d >= 0 && d <= 9) ? kSeg[d] : 0;
    mg_rect(bmp, x + 1, y + 0, 5, 1, (m & 0x01) ? lit : dim);
    mg_rect(bmp, x + 6, y + 1, 1, 4, (m & 0x02) ? lit : dim);
    mg_rect(bmp, x + 6, y + 6, 1, 4, (m & 0x04) ? lit : dim);
    mg_rect(bmp, x + 1, y + 10, 5, 1, (m & 0x08) ? lit : dim);
    mg_rect(bmp, x + 0, y + 6, 1, 4, (m & 0x10) ? lit : dim);
    mg_rect(bmp, x + 0, y + 1, 1, 4, (m & 0x20) ? lit : dim);
    mg_rect(bmp, x + 1, y + 5, 5, 1, (m & 0x40) ? lit : dim);
}

static void mg_led_number(GFLBitmap *bmp, int x, int y, u32 val, int digits, u8 lit, u8 dim) {
    char buf[12];
    mg_u32_to_str(val, buf, digits);
    int len = (int)strlen(buf);
    int start = (len > digits) ? (len - digits) : 0;
    for (int i = 0; i < digits; i++) {
        mg_led_digit(bmp, x + i * 9, y, buf[start + i] - '0', lit, dim);
    }
}

/* ============================================================================
 * Mini-App Work State & Hardware CellActor Pools
 * ============================================================================ */

enum {
    MG_SEQ_FADE_IN  = 0,
    MG_SEQ_PLAY     = 1,
    MG_SEQ_FADE_OUT = 2,
};

enum {
    SYM_7      = 0, /* 300 (custom shaded arcade 7 on reel drum) */
    SYM_BALL   = 1, /* 100 (ROM ARCID_ITEMGRA Poké Ball item 4) */
    SYM_PIKA   = 2, /* 50  (ROM ARCID_POKEICON Pikachu 25) */
    SYM_CLEF   = 3, /* 15  (ROM ARCID_POKEICON Clefairy 35) */
    SYM_MEOW   = 4, /* 10  (ROM ARCID_POKEICON Meowth 52) */
    SYM_STAR   = 5, /* 8   (ROM ARCID_ITEMGRA Star Piece item 90) */
    SYM_CHERRY = 6, /* 2/4 (ROM ARCID_ITEMGRA Cheri Berry item 149) */
    SYM_COUNT  = 7,
};

#define SL_POOL_PER_SYM 5
#define VF_MAX_BOMBS    10

typedef struct {
    GameData      *gameData;
    HeapID         heapId;
    TCB           *vblankTcb;
    BmpWindow     *topWin;
    BmpWindow     *topDrumWin; /* Sub BG5: curved reel drum paper + Lucky 7 behind OBJ sprites */
    BmpWindow     *botWin;
    Font          *font;
    Font          *smallFont;
    CellActorUnit *actorUnit;

    /* Shared TouchBar Return sprite (Main OBJ, official AppMenuCommon) */
    u32        tbChars;
    u32        tbPltt;
    u32        tbCell;
    CellActor *backActor;

    /* Shared PokeIcon & ItemIcon CellActor resources */
    u32 pokePlttSub;
    u32 pokePlttMain;
    u32 pokeCellSub;
    u32 pokeCellMain;
    u32 itemCell;

    /* Slots symbol resources (indices 1..6 = Ball, Pika, Clef, Meow, Star, Cherry) */
    u32        symCharsSub[SYM_COUNT];
    u32        symCharsMain[SYM_COUNT];
    u32        symPlttSub[SYM_COUNT];
    u32        symPlttMain[SYM_COUNT];
    CellActor *reelPool[SYM_COUNT][SL_POOL_PER_SYM];
    CellActor *payIcons[SYM_COUNT];

    /* Voltorb Flip sprites (real Voltorb 100 + Amulet Coin 223) */
    u32        vfVolCharsSub;
    u32        vfVolCharsMain;
    u32        vfCoinCharsSub;
    u32        vfCoinPlttSub;
    CellActor *vfMascotActor;
    CellActor *vfCoinActor;
    CellActor *vfBombActors[VF_MAX_BOMBS];

    u8   mode; /* 0 = Voltorb Flip, 1 = Slots */
    u8   seq;
    u32  rng;
    u32  frame;

    /* Voltorb Flip state */
    u8   vfLevel;
    u8   vfConsecutiveWins;
    u8   vfBoard[5][5];
    u8   vfRevealed[5][5];
    u8   vfMemo[5][5];
    u8   vfRowSum[5];
    u8   vfRowVol[5];
    u8   vfColSum[5];
    u8   vfColVol[5];
    u8   vfCurR;
    u8   vfCurC;
    u8   vfMemoMode;
    u8   vfMemoBrush;
    u8   vfState;
    u16  vfRoundCoins;
    u8   vfMultipliersLeft;
    u8   vfMultipliersTotal;
    char vfStatus[48];

    /* Slots state */
    u8   slBet;
    u8   slState;
    u8   slFreeReplay;
    u8   slWinMask;
    u16  slLastWin;
    u16  slReelPix[3];
    u8   slReelStop[3];
    u8   slReelSpeed[3];
    char slStatus[52];

    u8   dirtyTop;
    u8   dirtyDrum;
    u8   dirtyBot;
} MinigameWork;

static u32 mg_rand(MinigameWork *w) {
    w->rng = w->rng * 1664525u + 1013904223u;
    return w->rng >> 16;
}

static u16 mg_get_coins(MinigameWork *w) {
    (void)w;
    u16 *ptr = bb2_event_work_get_work_ptr(BB2_COINS_WORK_ID);
    return ptr ? *ptr : 0u;
}

static void mg_set_coins(MinigameWork *w, u32 val) {
    (void)w;
    if (val > BB2_MAX_COINS) val = BB2_MAX_COINS;
    u16 *ptr = bb2_event_work_get_work_ptr(BB2_COINS_WORK_ID);
    if (ptr) *ptr = (u16)val;
}

static void mg_place_actor(CellActor *a, int x, int y, u32 surface, BOOL visible) {
    if (!a) return;
    CellActor_SetVisible(a, visible);
    if (visible) {
        CellActorPosition pos;
        pos.x = (s16)x;
        pos.y = (s16)y;
        CellActor_SetSurfacePosition(a, &pos, surface);
    }
}

/* ============================================================================
 * 1. Voltorb Flip (Authentic HGSS Board + Real ROM Voltorb & Amulet Coin)
 * ============================================================================ */

static void vf_new_board(MinigameWork *w) {
    static const u8 kLvlCfg[8][3] = {
        { 3, 1, 6 }, { 4, 1, 7 }, { 5, 1, 8 }, { 4, 2, 8 },
        { 5, 2, 10 }, { 4, 3, 10 }, { 5, 3, 10 }, { 3, 5, 10 },
    };
    u8 lv = (w->vfLevel >= 1 && w->vfLevel <= 8) ? (u8)(w->vfLevel - 1) : 0;
    u8 n2 = kLvlCfg[lv][0], n3 = kLvlCfg[lv][1], nv = kLvlCfg[lv][2];

    u8 pool[25];
    int idx = 0;
    for (int i = 0; i < nv && idx < 25; i++) pool[idx++] = 0;
    for (int i = 0; i < n2 && idx < 25; i++) pool[idx++] = 2;
    for (int i = 0; i < n3 && idx < 25; i++) pool[idx++] = 3;
    while (idx < 25) pool[idx++] = 1;

    for (int i = 24; i > 0; i--) {
        int j = (int)(mg_rand(w) % (u32)(i + 1));
        u8 tmp = pool[i]; pool[i] = pool[j]; pool[j] = tmp;
    }

    w->vfMultipliersTotal = (u8)(n2 + n3);
    w->vfMultipliersLeft  = (u8)(n2 + n3);
    w->vfRoundCoins = 0;
    w->vfState = 0;
    for (int r = 0; r < 5; r++) {
        w->vfRowSum[r] = 0; w->vfRowVol[r] = 0;
        w->vfColSum[r] = 0; w->vfColVol[r] = 0;
    }
    for (int r = 0; r < 5; r++) {
        for (int c = 0; c < 5; c++) {
            u8 v = pool[r * 5 + c];
            w->vfBoard[r][c] = v;
            w->vfRevealed[r][c] = 0;
            w->vfMemo[r][c] = 0;
            w->vfRowSum[r] += v;
            w->vfColSum[c] += v;
            if (v == 0) { w->vfRowVol[r]++; w->vfColVol[c]++; }
        }
    }
    strcpy(w->vfStatus, "Flip cards to find all 2x & 3x Coins!");
    w->dirtyTop = 1;
    w->dirtyBot = 1;
}

static void vf_flip_tile(MinigameWork *w, int r, int c) {
    if (w->vfState != 0 || w->vfRevealed[r][c]) return;
    w->vfRevealed[r][c] = 1;
    u8 v = w->vfBoard[r][c];
    if (v == 0) {
        for (int rr = 0; rr < 5; rr++)
            for (int cc = 0; cc < 5; cc++)
                w->vfRevealed[rr][cc] = 1;
        w->vfRoundCoins = 0;
        w->vfState = 2;
        w->vfConsecutiveWins = 0;
        if (w->vfLevel > 1) w->vfLevel--;
        GFL_SoundSEPlay(SEQ_SE_BEEP);
        strcpy(w->vfStatus, "Oh no! Voltorb! Press A for next round.");
    } else {
        if (w->vfRoundCoins == 0) w->vfRoundCoins = v;
        else {
            u32 next = (u32)w->vfRoundCoins * (u32)v;
            w->vfRoundCoins = (next > BB2_MAX_COINS) ? BB2_MAX_COINS : (u16)next;
        }
        GFL_SoundSEPlay(SEQ_SE_DECIDE1);
        if (v >= 2 && w->vfMultipliersLeft > 0) {
            w->vfMultipliersLeft--;
            if (w->vfMultipliersLeft == 0) {
                for (int rr = 0; rr < 5; rr++)
                    for (int cc = 0; cc < 5; cc++)
                        w->vfRevealed[rr][cc] = 1;
                mg_set_coins(w, (u32)mg_get_coins(w) + (u32)w->vfRoundCoins);
                w->vfState = 1;
                w->vfConsecutiveWins++;
                if (w->vfLevel < 8) w->vfLevel++;
                GFL_SoundSEPlay(SEQ_SE_DECIDE2);
                strcpy(w->vfStatus, "Game Clear! Coins added to Coin Case!");
            }
        }
    }
    w->dirtyTop = 1;
    w->dirtyBot = 1;
}

static void vf_draw_tiny_voltorb(GFLBitmap *bmp, int cx, int cy) {
    for (int dy = -3; dy <= 3; dy++) {
        for (int dx = -3; dx <= 3; dx++) {
            int d2 = dx * dx + dy * dy;
            if (d2 > 10) continue;
            u8 col = (d2 > 5 || dy == 0) ? VC_INK : ((dy < 0) ? VC_RED : VC_WHITE);
            mg_px(bmp, cx + dx, cy + dy, col);
        }
    }
    mg_px(bmp, cx - 1, cy - 1, VC_WHITE);
    mg_px(bmp, cx + 1, cy - 1, VC_WHITE);
}

static void vf_draw_top(MinigameWork *w) {
    GFLBitmap *b = BmpWindow_GetBitmap(w->topWin);
    GFL_BitmapFill(b, VC_TRANS);

    char lvTag[12] = "LV. ";
    mg_u32_to_str(w->vfLevel, lvTag + 4, 1);
    mg_gen5_headbar(b, w->font, "VOLTORB FLIP", lvTag,
                    VC_SLATE, VC_GOLD, VC_GOLD, VC_WHITE, VC_INK, VC_INK);

    /* Left HGSS Level & Real Game Freak Voltorb Mascot Card */
    mg_panel(b, 8, 26, 118, 114, VC_IVORY, VC_WHITE, VC_SHADOW, VC_INK);
    mg_panel(b, 12, 30, 110, 20, VC_FELT_MD, VC_CARD_GN, VC_FELT_DK, VC_INK);
    mg_print_centered(b, w->font, 67, 32, lvTag, VC_WHITE, VC_INK);

    /* Real ROM Voltorb sprite positioned cleanly at (38, 82) */
    mg_place_actor(w->vfMascotActor, 38, 82, CELL_ACTOR_SURFACE_SUB, TRUE);

    mg_print(b, w->font, 64, 58, "2x/3x", VC_INK, VC_SHADOW);
    mg_print(b, w->font, 64, 72, "LEFT:", VC_INK, VC_SHADOW);
    char remBuf[12];
    mg_u32_to_str(w->vfMultipliersLeft, remBuf, 1);
    mg_panel(b, 66, 90, 48, 22, VC_FELT_DK, VC_FELT_MD, VC_WOOD, VC_INK);
    mg_print_centered(b, w->font, 90, 93, remBuf, VC_GOLD, VC_INK);

    for (int i = 0; i < w->vfMultipliersTotal && i < 10; i++) {
        BOOL found = (i < (int)(w->vfMultipliersTotal - w->vfMultipliersLeft));
        mg_rect(b, 16 + i * 10, 124, 7, 7, VC_INK);
        mg_rect(b, 17 + i * 10, 125, 5, 5, found ? VC_GOLD : VC_SHADOW);
    }

    /* Right HGSS Coin Scoreboards + Real ROM Amulet Coin Sprite */
    mg_panel(b, 134, 26, 114, 54, VC_IVORY, VC_WHITE, VC_SHADOW, VC_INK);
    mg_place_actor(w->vfCoinActor, 151, 39, CELL_ACTOR_SURFACE_SUB, TRUE);
    mg_print(b, w->font, 166, 30, "COINS", VC_INK, VC_SHADOW);
    mg_panel(b, 142, 50, 98, 24, VC_SLATE, VC_WOOD, VC_INK, VC_INK);
    mg_led_number(b, 168, 56, mg_get_coins(w), 5, VC_GOLD, VC_WOOD);

    mg_panel(b, 134, 86, 114, 54, VC_IVORY, VC_WHITE, VC_SHADOW, VC_INK);
    mg_print(b, w->font, 142, 89, "ROUND COINS", VC_INK, VC_SHADOW);
    mg_panel(b, 142, 108, 98, 24, VC_SLATE, VC_WOOD, VC_INK, VC_INK);
    mg_led_number(b, 168, 114, w->vfRoundCoins, 5, VC_GREEN, VC_WOOD);

    mg_gen5_textbox(b, 8, 148, 240, 38, VC_WHITE, VC_SHADOW, VC_INK);
    mg_print(b, w->font, 16, 159, w->vfStatus, VC_INK, VC_SHADOW);

    BmpWindow_Transfer(w->topWin);
    w->dirtyTop = 0;
}

static void vf_draw_clue_tile(GFLBitmap *b, Font *sf, int x, int y, u8 color, u8 sum, u8 vols) {
    mg_panel(b, x, y, 24, 24, color, VC_WHITE, VC_INK, VC_INK);
    mg_rect(b, x + 2, y + 2, 20, 9, VC_IVORY);
    mg_rect(b, x + 2, y + 11, 20, 1, VC_INK);
    char sbuf[4];
    mg_u32_to_str(sum, sbuf, 2);
    mg_print(b, sf, x + 5, y + 3, sbuf, VC_INK, VC_SHADOW);
    vf_draw_tiny_voltorb(b, x + 7, y + 17);
    mg_u32_to_str(vols, sbuf, 1);
    mg_print(b, sf, x + 14, y + 14, sbuf, VC_WHITE, VC_INK);
}

static void vf_draw_bot(MinigameWork *w) {
    GFLBitmap *b = BmpWindow_GetBitmap(w->botWin);
    /* Woven HGSS baize felt above the official Black 2 bottom touch bar (y=0..167) */
    for (int y = 0; y < 168; y++) {
        for (int x = 0; x < 256; x++) {
            u8 col = (((x ^ y) & 3) == 0) ? VC_FELT_DK : VC_FELT_MD;
            mg_px(b, x, y, col);
        }
    }
    mg_rect(b, 0, 168, 256, 24, VC_TRANS); /* Leave rows 21..23 clear for official AppMenuCommon TouchBar */

    const int ox = 10, oy = 4, step = 27;
    for (int i = 0; i < 5; i++) {
        mg_rect(b, ox + 11, oy + i * step + 11, 5 * step, 2, kClueColors[i]);
        mg_rect(b, ox + i * step + 11, oy + 11, 2, 5 * step, kClueColors[i]);
    }

    int bombIdx = 0;
    for (int r = 0; r < 5; r++) {
        for (int c = 0; c < 5; c++) {
            int cx = ox + c * step;
            int cy = oy + r * step;
            mg_rect(b, cx + 2, cy + 2, 24, 24, VC_WOOD);
            if (!w->vfRevealed[r][c]) {
                mg_panel(b, cx, cy, 24, 24, VC_CARD_GN, VC_WHITE, VC_FELT_DK, VC_INK);
                for (int dy = 4; dy < 20; dy += 4) {
                    for (int dx = 4; dx < 20; dx += 4) {
                        if (((dx + dy) & 4) == 0) mg_rect(b, cx + dx, cy + dy, 2, 2, VC_FELT_MD);
                    }
                }
                u8 mm = w->vfMemo[r][c];
                if (mm & 1u) mg_rect(b, cx + 3,  cy + 3,  5, 5, VC_RED);
                if (mm & 2u) mg_rect(b, cx + 16, cy + 3,  5, 5, VC_WHITE);
                if (mm & 4u) mg_rect(b, cx + 3,  cy + 16, 5, 5, VC_GOLD);
                if (mm & 8u) mg_rect(b, cx + 16, cy + 16, 5, 5, VC_AMBER);
            } else {
                u8 v = w->vfBoard[r][c];
                mg_panel(b, cx, cy, 24, 24, VC_IVORY, VC_WHITE, VC_SHADOW, VC_INK);
                if (v == 0) {
                    if (bombIdx < VF_MAX_BOMBS) {
                        mg_place_actor(w->vfBombActors[bombIdx++], cx + 12, cy + 10,
                                       CELL_ACTOR_SURFACE_MAIN, TRUE);
                    }
                } else {
                    char nb[2] = { (char)('0' + v), '\0' };
                    u8 ncol = (v == 3) ? VC_RED : ((v == 2) ? VC_GREEN : VC_INK);
                    mg_print_centered(b, w->font, cx + 12, cy + 5, nb, ncol, VC_SHADOW);
                }
            }
            if (r == (int)w->vfCurR && c == (int)w->vfCurC) {
                u8 cCol = ((w->frame >> 3) & 1) ? VC_GOLD : VC_WHITE;
                mg_rect(b, cx - 1, cy - 1, 26, 2, cCol);
                mg_rect(b, cx - 1, cy + 23, 26, 2, cCol);
                mg_rect(b, cx - 1, cy - 1, 2, 26, cCol);
                mg_rect(b, cx + 23, cy - 1, 2, 26, cCol);
            }
        }
        vf_draw_clue_tile(b, w->smallFont, ox + 5 * step, oy + r * step,
                          kClueColors[r], w->vfRowSum[r], w->vfRowVol[r]);
    }
    while (bombIdx < VF_MAX_BOMBS) {
        mg_place_actor(w->vfBombActors[bombIdx++], 0, 0, CELL_ACTOR_SURFACE_MAIN, FALSE);
    }
    for (int c = 0; c < 5; c++) {
        vf_draw_clue_tile(b, w->smallFont, ox + c * step, oy + 5 * step,
                          kClueColors[c], w->vfColSum[c], w->vfColVol[c]);
    }

    /* Right Sidebar: HGSS Open Memo Drawer */
    mg_gen5_octagon(b, 184, 8, 64, 42, 4,
                    w->vfMemoMode ? VC_AMBER : VC_SLATE,
                    w->vfMemoMode ? VC_GOLD : VC_SHADOW, VC_INK, VC_INK, VC_INK);
    mg_print_centered(b, w->font, 216, 13, w->vfMemoMode ? "CLOSE" : "OPEN", VC_WHITE, VC_INK);
    mg_print_centered(b, w->font, 216, 28, "MEMO", w->vfMemoMode ? VC_WHITE : VC_GOLD, VC_INK);

    if (w->vfMemoMode) {
        static const char *kMLbl[4] = { "V", "1", "2", "3" };
        static const u8 kMCol[4] = { VC_RED, VC_WHITE, VC_GOLD, VC_AMBER };
        mg_panel(b, 184, 56, 64, 102, VC_IVORY, VC_WHITE, VC_SHADOW, VC_INK);
        for (int i = 0; i < 4; i++) {
            int bx = 191 + (i & 1) * 26;
            int by = 68 + (i >> 1) * 40;
            BOOL sel = (w->vfMemoBrush == (u8)i);
            mg_panel(b, bx, by, 24, 30, sel ? kMCol[i] : VC_SLATE, VC_WHITE, VC_INK, VC_INK);
            mg_print_centered(b, w->font, bx + 12, by + 8, kMLbl[i],
                              sel ? VC_INK : VC_WHITE, sel ? VC_WHITE : VC_INK);
        }
    } else {
        mg_panel(b, 184, 56, 64, 102, VC_WOOD, VC_FELT_MD, VC_INK, VC_INK);
        mg_print_centered(b, w->font, 216, 72, "A:FLIP", VC_WHITE, VC_INK);
        mg_print_centered(b, w->font, 216, 98, "X:MEMO", VC_GOLD, VC_INK);
        mg_print_centered(b, w->font, 216, 124, "B:QUIT", VC_SHADOW, VC_INK);
    }

    BmpWindow_Transfer(w->botWin);
    w->dirtyBot = 0;
}

static BOOL vf_update(MinigameWork *w) {
    u32 trg = GCTX_HIDGetPressedKeys();
    u32 tx = 0, ty = 0;
    if (GFL_HIDGetTouchPressedPoint(&tx, &ty)) {
        if (ty >= 168 && tx >= 216) {
            trg |= PAD_BUTTON_B;
        } else if (tx >= 184 && tx <= 248) {
            if (ty >= 8 && ty <= 50) {
                w->vfMemoMode ^= 1;
                GFL_SoundSEPlay(SEQ_SE_SELECT1);
                w->dirtyBot = 1;
            } else if (w->vfMemoMode && ty >= 56 && ty <= 158) {
                int col = (tx >= 216) ? 1 : 0;
                int row = (ty >= 106) ? 1 : 0;
                w->vfMemoBrush = (u8)(row * 2 + col);
                GFL_SoundSEPlay(SEQ_SE_SELECT1);
                w->dirtyBot = 1;
            }
        } else if (tx >= 10 && tx < 145 && ty >= 4 && ty < 139) {
            int c = (int)((tx - 10) / 27);
            int r = (int)((ty - 4) / 27);
            if (r >= 0 && r < 5 && c >= 0 && c < 5) {
                w->vfCurR = (u8)r;
                w->vfCurC = (u8)c;
                trg |= PAD_BUTTON_A;
            }
        }
    }

    if (w->vfState != 0) {
        if (trg & PAD_BUTTON_A) {
            GFL_SoundSEPlay(SEQ_SE_DECIDE1);
            vf_new_board(w);
        } else if (trg & PAD_BUTTON_B) {
            GFL_SoundSEPlay(SEQ_SE_CANCEL1);
            return TRUE;
        }
        return FALSE;
    }

    if (trg & PAD_BUTTON_B) {
        if (w->vfRoundCoins > 0) mg_set_coins(w, (u32)mg_get_coins(w) + (u32)w->vfRoundCoins);
        GFL_SoundSEPlay(SEQ_SE_CANCEL1);
        return TRUE;
    }
    if (trg & PAD_BUTTON_X) { w->vfMemoMode ^= 1; GFL_SoundSEPlay(SEQ_SE_SELECT1); w->dirtyBot = 1; }
    if (trg & PAD_BUTTON_Y) { w->vfMemoBrush = (u8)((w->vfMemoBrush + 1) & 3); GFL_SoundSEPlay(SEQ_SE_SELECT1); w->dirtyBot = 1; }
    if (trg & PAD_KEY_UP)    { w->vfCurR = (w->vfCurR == 0) ? 4 : (u8)(w->vfCurR - 1); GFL_SoundSEPlay(SEQ_SE_SELECT1); w->dirtyBot = 1; }
    if (trg & PAD_KEY_DOWN)  { w->vfCurR = (w->vfCurR >= 4) ? 0 : (u8)(w->vfCurR + 1); GFL_SoundSEPlay(SEQ_SE_SELECT1); w->dirtyBot = 1; }
    if (trg & PAD_KEY_LEFT)  { w->vfCurC = (w->vfCurC == 0) ? 4 : (u8)(w->vfCurC - 1); GFL_SoundSEPlay(SEQ_SE_SELECT1); w->dirtyBot = 1; }
    if (trg & PAD_KEY_RIGHT) { w->vfCurC = (w->vfCurC >= 4) ? 0 : (u8)(w->vfCurC + 1); GFL_SoundSEPlay(SEQ_SE_SELECT1); w->dirtyBot = 1; }
    if (trg & PAD_BUTTON_A) {
        if (w->vfMemoMode) {
            if (!w->vfRevealed[w->vfCurR][w->vfCurC]) {
                w->vfMemo[w->vfCurR][w->vfCurC] ^= (u8)(1u << w->vfMemoBrush);
                GFL_SoundSEPlay(SEQ_SE_SELECT3);
                w->dirtyBot = 1;
            }
        } else {
            vf_flip_tile(w, w->vfCurR, w->vfCurC);
        }
    }
    if ((w->frame & 7u) == 0u) w->dirtyBot = 1;
    return FALSE;
}

/* ============================================================================
 * 2. Game Corner Slots (Real Game Freak ROM Sprites + Hardware-Clipped Reels)
 * ============================================================================ */

#define SL_CELL_H    30
#define SL_STRIP_LEN 16
#define SL_STRIP_PX  (SL_STRIP_LEN * SL_CELL_H)

static const u8 kReelStrips[3][SL_STRIP_LEN] = {
    { 0, 6, 5, 2, 3, 4, 5, 6, 1, 2, 3, 5, 6, 4, 2, 3 },
    { 0, 2, 3, 6, 5, 1, 2, 4, 5, 6, 3, 2, 5, 4, 6, 3 },
    { 0, 5, 6, 3, 2, 4, 5, 1, 6, 2, 3, 5, 4, 6, 2, 3 },
};

static u8 sl_sym_at(int reel, int stopIdx) {
    return kReelStrips[reel][((stopIdx % SL_STRIP_LEN) + SL_STRIP_LEN) % SL_STRIP_LEN];
}

static void sl_draw_lucky7_clipped(GFLBitmap *b, int cx, int cy, int minY, int maxY) {
    /* Bold multi-shaded glossy Lucky 7 drawn onto the ivory reel drum (Sub BG5) */
    for (int dy = -10; dy <= -6; dy++) {
        int y = cy + dy;
        if (y < minY || y >= maxY) continue;
        mg_rect(b, cx - 10, y, 20, 1, (dy == -10 || dy == -6) ? SC_INK : SC_RED);
        if (dy == -9) mg_rect(b, cx - 9, y, 18, 1, SC_GOLD);
        if (dy == -8) mg_rect(b, cx - 8, y, 16, 1, SC_GLINT);
    }
    for (int i = 0; i < 15; i++) {
        int y = cy - 5 + i;
        if (y < minY || y >= maxY) continue;
        int sx = cx + 4 - (i * 9) / 15;
        mg_rect(b, sx - 1, y, 8, 1, SC_INK);
        mg_rect(b, sx,     y, 6, 1, SC_RED);
        mg_px(b, sx + 1, y, (i < 6) ? SC_GLINT : SC_GOLD);
        mg_px(b, sx + 2, y, SC_GOLD);
    }
    if (cy + 10 >= minY && cy + 10 < maxY) {
        mg_rect(b, cx - 6, cy + 10, 8, 1, SC_INK);
    }
}

/* Sub BG5 (Priority 2): Curved 3D ivory reel paper + Lucky 7, positioned behind the real ROM OBJ sprites */
static void sl_draw_drum_and_sprites(MinigameWork *w) {
    GFLBitmap *d = BmpWindow_GetBitmap(w->topDrumWin);
    GFL_BitmapFill(d, SC_TRANS);

    const int drumY0 = 49;
    const int drumH  = 90;
    const int drumY1 = drumY0 + drumH;

    int usedPool[SYM_COUNT] = { 0 };

    for (int reel = 0; reel < 3; reel++) {
        int rx = 26 + reel * 46;
        /* 3D cylindrical shaded ivory drum paper */
        mg_rect(d, rx, drumY0,            42, 8,  SC_REELSH);
        mg_rect(d, rx, drumY0 + 8,        42, 74, SC_IVORY);
        mg_rect(d, rx, drumY1 - 8,        42, 8,  SC_REELSH);
        mg_rect(d, rx + 1, drumY0 + 8,    2,  74, SC_WHITE);
        mg_rect(d, rx + 40, drumY0 + 8,   2,  74, SC_REELSH);

        int pix = (int)w->slReelPix[reel];
        int topIdx = pix / SL_CELL_H;
        int subOff = pix % SL_CELL_H;
        for (int k = -1; k <= 3; k++) {
            u8 sym = sl_sym_at(reel, topIdx + k);
            int cy = drumY0 + k * SL_CELL_H - subOff + (SL_CELL_H >> 1);
            if (cy < drumY0 - 4 || cy > drumY1 + 4) continue;
            if (sym == SYM_7) {
                sl_draw_lucky7_clipped(d, rx + 21, cy, drumY0, drumY1);
            } else if (sym < SYM_COUNT && usedPool[sym] < SL_POOL_PER_SYM) {
                /* Position real Game Freak Pokémon/Item sprite inside the reel!
                 * BG4 (priority 0) hardware-clips the sprite at the cabinet window edge! */
                int yBias = (sym == SYM_PIKA || sym == SYM_CLEF || sym == SYM_MEOW) ? -3 : 0;
                mg_place_actor(w->reelPool[sym][usedPool[sym]++], rx + 21, cy + yBias,
                               CELL_ACTOR_SURFACE_SUB, TRUE);
            }
        }
    }

    /* Hide any unused pool sprites */
    for (int s = 1; s < SYM_COUNT; s++) {
        while (usedPool[s] < SL_POOL_PER_SYM) {
            mg_place_actor(w->reelPool[s][usedPool[s]++], 0, 0, CELL_ACTOR_SURFACE_SUB, FALSE);
        }
    }

    BmpWindow_Transfer(w->topDrumWin);
    w->dirtyDrum = 0;
}

/* Sub BG4 (Priority 0): Gold Casino Cabinet Bezel (transparent reel cutouts!) + LEDs + Black 2 Textbox */
static void sl_draw_top(MinigameWork *w) {
    GFLBitmap *b = BmpWindow_GetBitmap(w->topWin);
    GFL_BitmapFill(b, SC_TRANS);

    mg_gen5_headbar(b, w->font, "GAME CORNER SLOTS", w->slFreeReplay ? "FREE SPIN!" : "ALLEY ARCADE",
                    SC_SLATE, SC_RED, SC_GOLD, SC_WHITE, SC_INK, SC_INK);

    /* Left/Center: Gold & Brass Mechanical Slot Cabinet + 4px velvet shadow mask below */
    mg_panel(b, 8, 22, 170, 128, SC_GOLD, SC_GLINT, SC_BRASS, SC_INK);
    mg_rect(b, 8, 150, 170, 4, SC_VELV_DK);

    /* Top Marquee with 9 Animated Twinkling Bulbs */
    mg_panel(b, 14, 26, 158, 15, SC_VELV_DK, SC_RED, SC_INK, SC_INK);
    for (int i = 0; i < 9; i++) {
        int bx = 21 + i * 18;
        BOOL lit = (((w->frame / 10u) + (u32)i) & 1u) == 0u;
        mg_rect(b, bx - 1, 30, 5, 7, SC_INK);
        mg_rect(b, bx,     31, 3, 5, lit ? SC_GLINT : SC_BRASS);
        if (lit) mg_px(b, bx + 1, 32, SC_WHITE);
    }

    /* Recessed Steel Reel Frame with TRANSPARENT cutouts over the 3 reel drums! */
    mg_panel(b, 22, 45, 142, 98, SC_INK, SC_METAL, SC_INK, SC_INK);
    for (int reel = 0; reel < 3; reel++) {
        int rx = 26 + reel * 46;
        /* Cutout reveals BG5 ivory drum + Priority-1 Game Freak OBJ sprites! */
        mg_rect(b, rx, 49, 42, 90, SC_TRANS);
        if (reel < 2) {
            mg_rect(b, rx + 42, 49, 4, 90, SC_INK);
            mg_rect(b, rx + 43, 49, 2, 90, SC_METAL);
        }
    }

    /* Glowing Payline Lamps flanking both sides of the reel drum */
    BOOL flashOn = ((w->frame >> 3) & 1u) != 0u;
    {
        BOOL win = (w->slWinMask & 1u) != 0u;
        u8 col = (win && flashOn) ? SC_WHITE : SC_GOLD;
        mg_panel(b, 11, 89, 10, 10, col, SC_GLINT, SC_BRASS, SC_INK);
        mg_panel(b, 165, 89, 10, 10, col, SC_GLINT, SC_BRASS, SC_INK);
        if (win && flashOn) mg_rect(b, 24, 93, 138, 2, SC_GOLD);
    }
    {
        BOOL act = (w->slBet >= 2);
        u8 cTop = act ? (((w->slWinMask & 2u) && flashOn) ? SC_WHITE : SC_GREEN) : SC_SLATE;
        u8 cBot = act ? (((w->slWinMask & 4u) && flashOn) ? SC_WHITE : SC_GREEN) : SC_SLATE;
        mg_panel(b, 11, 59, 10, 10, cTop, SC_WHITE, SC_INK, SC_INK);
        mg_panel(b, 165, 59, 10, 10, cTop, SC_WHITE, SC_INK, SC_INK);
        mg_panel(b, 11, 119, 10, 10, cBot, SC_WHITE, SC_INK, SC_INK);
        mg_panel(b, 165, 119, 10, 10, cBot, SC_WHITE, SC_INK, SC_INK);
    }
    {
        BOOL act = (w->slBet >= 3);
        u8 cD1 = act ? (((w->slWinMask & 8u) && flashOn) ? SC_WHITE : SC_RED) : SC_SLATE;
        u8 cD2 = act ? (((w->slWinMask & 16u) && flashOn) ? SC_WHITE : SC_RED) : SC_SLATE;
        mg_panel(b, 11, 47, 10, 10, cD1, SC_WHITE, SC_INK, SC_INK);
        mg_panel(b, 165, 131, 10, 10, cD1, SC_WHITE, SC_INK, SC_INK);
        mg_panel(b, 11, 131, 10, 10, cD2, SC_WHITE, SC_INK, SC_INK);
        mg_panel(b, 165, 47, 10, 10, cD2, SC_WHITE, SC_INK, SC_INK);
    }

    /* Right Cabinet Column: Recessed Digital LED Scoreboards */
    mg_panel(b, 184, 22, 66, 40, SC_SLATE, SC_METAL, SC_INK, SC_INK);
    mg_print_centered(b, w->font, 217, 23, "CREDIT", SC_WHITE, SC_INK);
    mg_panel(b, 188, 38, 58, 20, SC_INK, SC_SLATE, SC_INK, SC_BRASS);
    mg_led_number(b, 195, 42, mg_get_coins(w), 5, SC_GOLD, SC_VELV_DK);

    mg_panel(b, 184, 66, 66, 40, SC_SLATE, SC_METAL, SC_INK, SC_INK);
    mg_print_centered(b, w->font, 217, 67, "PAYOUT", SC_WHITE, SC_INK);
    mg_panel(b, 188, 82, 58, 20, SC_INK, SC_SLATE, SC_INK, SC_BRASS);
    mg_led_number(b, 200, 86, w->slLastWin, 4, SC_GREEN, SC_VELV_DK);

    mg_panel(b, 184, 110, 66, 40, SC_SLATE, SC_METAL, SC_INK, SC_INK);
    mg_print_centered(b, w->font, 217, 111, "BET", SC_WHITE, SC_INK);
    for (int i = 0; i < 3; i++) {
        BOOL lit = (i < (int)w->slBet);
        mg_panel(b, 192 + i * 18, 128, 14, 14, lit ? SC_GOLD : SC_INK,
                 lit ? SC_GLINT : SC_METAL, SC_BRASS, SC_INK);
    }

    /* Authentic Black 2 Rounded White Dialogue Window */
    mg_gen5_textbox(b, 8, 154, 240, 34, SC_WHITE, SC_SILVER, SC_INK);
    mg_print(b, w->font, 16, 163, w->slStatus, SC_INK, SC_SILVER);

    BmpWindow_Transfer(w->topWin);
    w->dirtyTop = 0;
}

/* Bottom Screen (Main BG0 + Official AppMenuCommon TouchBar on BG1 + Real ROM Mini Sprites!) */
static void sl_draw_bot(MinigameWork *w) {
    GFLBitmap *b = BmpWindow_GetBitmap(w->botWin);

    /* Integrated Ruby-Velvet & Brushed-Gold Lower Casino Console (y=0..167) */
    for (int y = 0; y < 168; y++) {
        for (int x = 0; x < 256; x++) {
            int d = ((x + y) & 7) == 0 || (((7 - x) + y) & 7) == 0;
            mg_px(b, x, y, d ? SC_VELV_MD : SC_VELV_DK);
        }
    }
    /* Clear bottom 24px (y=168..191) so official Black 2 AppMenuCommon TouchBar on BG1 shines cleanly! */
    mg_rect(b, 0, 168, 256, 24, SC_TRANS);

    /* Gold Brushed Casino Console Bezel wrapping the entire lower deck */
    mg_panel(b, 4, 4, 248, 160, SC_SLATE, SC_GOLD, SC_BRASS, SC_INK);
    mg_rect(b, 6, 6, 244, 156, SC_SLATE);
    /* Subtle brushed steel horizontal sheen on console deck */
    for (int y = 8; y < 160; y += 4) {
        mg_rect(b, 8, y, 240, 1, SC_INK);
    }

    /* Top Illuminated Paytable Plaque (y=7..57, h=50) with REAL Game Freak ROM Sprites! */
    mg_panel(b, 10, 7, 236, 50, SC_INK, SC_BRASS, SC_METAL, SC_GOLD);
    /* Row 1: Lucky 7 (300), Poké Ball (100), Pikachu (50), Clefairy (15) — crisp main GFL_Font! */
    mg_rect(b, 18, 17, 10, 2, SC_RED);
    mg_rect(b, 19, 17, 8,  1, SC_GOLD);
    mg_rect(b, 24, 19, 3,  3, SC_RED);
    mg_rect(b, 22, 22, 3,  3, SC_RED);
    mg_rect(b, 20, 25, 3,  3, SC_RED);
    mg_print(b, w->font, 32, 15, "300", SC_GOLD, SC_BRASS);

    mg_place_actor(w->payIcons[SYM_BALL],   80, 24, CELL_ACTOR_SURFACE_MAIN, TRUE);
    mg_print(b, w->font, 94, 15, "100", SC_WHITE, SC_METAL);

    mg_place_actor(w->payIcons[SYM_PIKA],  140, 20, CELL_ACTOR_SURFACE_MAIN, TRUE);
    mg_print(b, w->font, 156, 15, "50", SC_GOLD, SC_BRASS);

    mg_place_actor(w->payIcons[SYM_CLEF],  196, 20, CELL_ACTOR_SURFACE_MAIN, TRUE);
    mg_print(b, w->font, 212, 15, "15", SC_WHITE, SC_METAL);

    /* Row 2: Meowth (10), Star Piece (8), Cheri Berry (2/4) */
    mg_place_actor(w->payIcons[SYM_MEOW],   26, 42, CELL_ACTOR_SURFACE_MAIN, TRUE);
    mg_print(b, w->font, 42, 37, "10", SC_WHITE, SC_METAL);

    mg_place_actor(w->payIcons[SYM_STAR],  100, 44, CELL_ACTOR_SURFACE_MAIN, TRUE);
    mg_print(b, w->font, 115, 37, "8", SC_GLINT, SC_BRASS);

    mg_place_actor(w->payIcons[SYM_CHERRY], 168, 45, CELL_ACTOR_SURFACE_MAIN, TRUE);
    mg_print(b, w->font, 184, 37, "2/4", SC_RED, SC_VELV_DK);

    /* Center Arcade Deck (y=60..116): 3 Glossy 3D Circular Arcade Dome STOP Buttons! */
    mg_panel(b, 10, 60, 236, 56, SC_METAL, SC_SILVER, SC_INK, SC_INK);
    for (int i = 0; i < 3; i++) {
        int cx = 50 + i * 78;
        int cy = 88;
        BOOL active  = (w->slState == 1 && !w->slReelStop[i]);
        BOOL stopped = (w->slState == 1 && w->slReelStop[i]);
        mg_arcade_dome_btn(b, cx, cy, 19,
                           active ? SC_GREEN : (stopped ? SC_SLATE : SC_RED),
                           active ? SC_GLINT : (stopped ? SC_SILVER : SC_VELV_MD),
                           active ? SC_GREEN_D : (stopped ? SC_INK : SC_VELV_DK),
                           stopped);
        char numLbl[2] = { (char)('1' + i), '\0' };
        mg_print_centered(b, w->font, cx, cy - 7 + (stopped ? 2 : 0),
                          numLbl, active ? SC_INK : SC_WHITE, active ? SC_WHITE : SC_INK);
    }

    /* Lower Control Deck (y=119..159): Brass Coin Slot + Black 2 Octagonal SPIN Trigger */
    mg_panel(b, 12, 120, 94, 38, SC_GOLD, SC_GLINT, SC_BRASS, SC_INK);
    /* Vertical recessed dark coin chute on left */
    mg_panel(b, 18, 126, 12, 26, SC_METAL, SC_SILVER, SC_INK, SC_INK);
    mg_rect(b, 23, 130, 2, 18, SC_INK);
    /* BET label + 3 coin indicator LEDs */
    mg_print(b, w->font, 36, 122, "BET +1", SC_INK, SC_GLINT);
    for (int i = 0; i < 3; i++) {
        BOOL lit = (i < (int)w->slBet);
        mg_panel(b, 38 + i * 20, 140, 14, 12,
                 lit ? SC_RED : SC_BRASS,
                 lit ? SC_GLINT : SC_GOLD, SC_INK, SC_INK);
    }

    /* Right: Sleek Black 2 45°-Chamfered Octagonal Arcade SPIN / STOP Trigger (x=114..244) */
    BOOL spinning = (w->slState == 1);
    mg_gen5_octagon(b, 114, 120, 130, 38, 6,
                    spinning ? SC_GREEN : SC_RED,
                    spinning ? SC_GLINT : SC_GOLD,
                    spinning ? SC_GREEN_D : SC_VELV_DK,
                    SC_BRASS, SC_INK);
    mg_print_centered(b, w->font, 179, 124,
                      spinning ? "STOP REEL" : "SPIN REELS",
                      spinning ? SC_INK : SC_WHITE, spinning ? SC_WHITE : SC_INK);
    mg_print_centered(b, w->font, 179, 140,
                      spinning ? "TAP 1-3 OR A" : "PRESS A",
                      spinning ? SC_SLATE : SC_GLINT, SC_INK);

    BmpWindow_Transfer(w->botWin);
    w->dirtyBot = 0;
}

static void sl_evaluate_payout(MinigameWork *w) {
    u8 grid[3][3];
    for (int reel = 0; reel < 3; reel++) {
        int topIdx = (int)(w->slReelPix[reel] / SL_CELL_H);
        for (int row = 0; row < 3; row++) {
            grid[row][reel] = sl_sym_at(reel, topIdx + row);
        }
    }

    static const int kLines[5][3] = {
        { 1, 1, 1 }, { 0, 0, 0 }, { 2, 2, 2 }, { 0, 1, 2 }, { 2, 1, 0 },
    };
    int activeLines = (w->slBet == 1) ? 1 : ((w->slBet == 2) ? 3 : 5);
    u32 totalWin = 0;
    u8 winMask = 0;

    for (int l = 0; l < activeLines; l++) {
        u8 a = grid[kLines[l][0]][0];
        u8 b = grid[kLines[l][1]][1];
        u8 c = grid[kLines[l][2]][2];
        u32 linePay = 0;
        if (a == b && b == c) {
            switch (a) {
            case SYM_7:      linePay = 300; break;
            case SYM_BALL:   linePay = 100; break;
            case SYM_PIKA:   linePay = 50;  break;
            case SYM_CLEF:   linePay = 15;  break;
            case SYM_MEOW:   linePay = 10;  break;
            case SYM_STAR:   linePay = 8;   break;
            case SYM_CHERRY: linePay = 8;   break;
            default: break;
            }
        } else if (a == SYM_CHERRY && b == SYM_CHERRY) {
            linePay = 4;
        } else if (a == SYM_CHERRY) {
            linePay = 2;
        }
        if (linePay > 0) {
            totalWin += linePay;
            winMask |= (u8)(1u << l);
        }
    }

    w->slLastWin = (u16)totalWin;
    w->slWinMask = winMask;
    if (totalWin >= 300u) {
        mg_set_coins(w, (u32)mg_get_coins(w) + totalWin);
        GFL_SoundSEPlay(SEQ_SE_DECIDE2);
        strcpy(w->slStatus, "JACKPOT! 7-7-7 pays 300 Coins!");
    } else if (totalWin > 0u) {
        mg_set_coins(w, (u32)mg_get_coins(w) + totalWin);
        GFL_SoundSEPlay(SEQ_SE_DECIDE2);
        strcpy(w->slStatus, "Winner! Coins added to Coin Case!");
    } else {
        strcpy(w->slStatus, "No luck! Press A to spin again.");
    }
    w->slState = 0;
    w->dirtyTop = 1;
    w->dirtyBot = 1;
}

static void sl_stop_reel(MinigameWork *w, u8 r) {
    if (r >= 3 || w->slReelStop[r]) return;
    w->slReelStop[r] = 1;
    u16 idx = (u16)((w->slReelPix[r] + (SL_CELL_H / 2)) / SL_CELL_H) % SL_STRIP_LEN;
    w->slReelPix[r] = (u16)(idx * SL_CELL_H);
    GFL_SoundSEPlay(SEQ_SE_SELECT3);
    w->dirtyDrum = 1;
    w->dirtyBot  = 1;
    if (w->slReelStop[0] && w->slReelStop[1] && w->slReelStop[2]) {
        sl_evaluate_payout(w);
    }
}

static BOOL sl_update(MinigameWork *w) {
    u32 trg = GCTX_HIDGetPressedKeys();
    u32 tx = 0, ty = 0;
    if (GFL_HIDGetTouchPressedPoint(&tx, &ty)) {
        if (ty >= 168 && tx >= 216) {
            trg |= PAD_BUTTON_B;
        } else if (ty >= 62 && ty <= 112 && w->slState == 1) {
            if (tx >= 24 && tx <= 76)        { sl_stop_reel(w, 0); return FALSE; }
            else if (tx >= 102 && tx <= 154) { sl_stop_reel(w, 1); return FALSE; }
            else if (tx >= 180 && tx <= 232) { sl_stop_reel(w, 2); return FALSE; }
        } else if (ty >= 118 && ty <= 160) {
            if (tx >= 12 && tx <= 106)       trg |= PAD_KEY_UP;
            else if (tx >= 114 && tx <= 244) trg |= PAD_BUTTON_A;
        }
    }

    if (w->slState == 0) {
        if (trg & PAD_BUTTON_B) {
            if (w->backActor) CellActor_SetSequence(w->backActor, TOUCHBAR_SEQUENCE_RETURN_PRESSED);
            GFL_SoundSEPlay(SEQ_SE_CANCEL1);
            return TRUE;
        }
        if (trg & (PAD_KEY_UP | PAD_KEY_RIGHT)) {
            w->slBet = (w->slBet >= 3) ? 1 : (u8)(w->slBet + 1);
            w->slWinMask = 0;
            GFL_SoundSEPlay(SEQ_SE_SELECT1);
            w->dirtyTop = 1; w->dirtyBot = 1;
        }
        if (trg & (PAD_KEY_DOWN | PAD_KEY_LEFT)) {
            w->slBet = (w->slBet <= 1) ? 3 : (u8)(w->slBet - 1);
            w->slWinMask = 0;
            GFL_SoundSEPlay(SEQ_SE_SELECT1);
            w->dirtyTop = 1; w->dirtyBot = 1;
        }
        if (trg & PAD_BUTTON_A) {
            u16 coins = mg_get_coins(w);
            if (!w->slFreeReplay && coins < w->slBet) {
                GFL_SoundSEPlay(SEQ_SE_BEEP);
                strcpy(w->slStatus, "Not enough Coins! Buy more at booth.");
                w->dirtyTop = 1;
            } else {
                if (w->slFreeReplay) w->slFreeReplay = 0;
                else mg_set_coins(w, (u32)(coins - w->slBet));
                w->slState = 1;
                w->slWinMask = 0;
                for (int i = 0; i < 3; i++) {
                    w->slReelStop[i] = 0;
                    w->slReelSpeed[i] = (u8)(7 + i * 2);
                    w->slReelPix[i] = (u16)((mg_rand(w) % SL_STRIP_LEN) * SL_CELL_H);
                }
                GFL_SoundSEPlay(SEQ_SE_DECIDE1);
                strcpy(w->slStatus, "Tap the 1-2-3 dome buttons or press A!");
                w->dirtyTop = 1; w->dirtyDrum = 1; w->dirtyBot = 1;
            }
        }
        if ((w->frame % 10u) == 0u || (w->slWinMask != 0 && (w->frame & 7u) == 0u)) {
            w->dirtyTop = 1;
        }
    } else if (w->slState == 1) {
        for (int i = 0; i < 3; i++) {
            if (!w->slReelStop[i]) {
                w->slReelPix[i] = (u16)((w->slReelPix[i] + w->slReelSpeed[i]) % SL_STRIP_PX);
            }
        }
        w->dirtyDrum = 1;
        if (trg & PAD_BUTTON_A) {
            for (u8 r = 0; r < 3; r++) {
                if (!w->slReelStop[r]) { sl_stop_reel(w, r); break; }
            }
        }
    }
    return FALSE;
}

/* ============================================================================
 * ROM Sprite & Official AppMenuCommon TouchBar Loader
 * ============================================================================ */

static void mg_init_sprites(MinigameWork *w) {
    HeapID h = w->heapId;
    CellActorSystemSetup setup = { 0, 0, 0, 512, 4, 124, 4, 124, 0, 48, 48, 48, 48, 16, 16 };
    CellActorSystem_Create(&setup, &kMinigameVRAM, h);
    w->actorUnit = CellActorUnit_Create(96, 1, h);
    CellActorUnit_UseSystemRenderer(w->actorUnit);
    GFL_BGSystemSetBGEnabledA(GX_PLANEMASK_OBJ, TRUE);
    GFL_BGSystemSetBGEnabledB(GX_PLANEMASK_OBJ, TRUE);

    /* 1. Official Pokémon Icon & Item Icon Archives (loaded first with exact palette counts!) */
    ArcTool *pokeArc = GFL_ArcSystemCreateFileHandle(ARCID_POKEICON, h);
    ArcTool *itemArc = GFL_ArcSystemCreateFileHandle(PML_ItemGetIconArcID(), h);
    w->pokePlttSub  = CellActorSystem_LoadPlttRange(pokeArc, PokemonIcon_GetPaletteFile(), CELL_ACTOR_VRAM_SUB,  0, 0, 3, h);
    w->pokePlttMain = CellActorSystem_LoadPlttRange(pokeArc, PokemonIcon_GetPaletteFile(), CELL_ACTOR_VRAM_MAIN, 0, 0, 3, h);
    w->pokeCellSub  = CellActorSystem_LoadCellAnims(pokeArc, PokemonIcon_GetCellFile_Sub(),  getOBJTileMapping_SubEng(),  h);
    w->pokeCellMain = CellActorSystem_LoadCellAnims(pokeArc, PokemonIcon_GetCellFile_Main(), getOBJTileMapping_MainEng(), h);
    w->itemCell     = CellActorSystem_LoadCellAnims(itemArc, PML_ItemGetIconCellDataID(), PML_ItemGetIconAnimDataID(), h);

    CellActorSetup as;
    if (w->mode == 1) {
        /* Slots: Load real Game Freak Pokémon & Item symbols */
        static const struct { u8 isItem; u16 id; u16 plttOff; } kSymSrc[SYM_COUNT] = {
            { 0,   0, 0x00 }, /* 0: SYM_7 (drawn on BG5 drum) */
            { 1,   4, 0x60 }, /* 1: SYM_BALL   = Poké Ball (slot 3) */
            { 0,  25, 0x00 }, /* 2: SYM_PIKA   = Pikachu (slots 0..2) */
            { 0,  35, 0x00 }, /* 3: SYM_CLEF   = Clefairy (slots 0..2) */
            { 0,  52, 0x00 }, /* 4: SYM_MEOW   = Meowth (slots 0..2) */
            { 1,  91, 0x80 }, /* 5: SYM_STAR   = Star Piece (slot 4) */
            { 1, 149, 0xA0 }, /* 6: SYM_CHERRY = Cheri Berry (slot 5) */
        };
        for (int s = 1; s < SYM_COUNT; s++) {
            u32 cellSub, cellMain, plttSub, plttMain;
            u8 palRow = 0;
            if (kSymSrc[s].isItem) {
                u16 chId = GetItemGraphicsDataID(kSymSrc[s].id, ITEM_FILE_ICON_CHAR);
                u16 plId = GetItemGraphicsDataID(kSymSrc[s].id, ITEM_FILE_ICON_PLTT);
                w->symCharsSub[s]  = CellActorSystem_LoadChars(itemArc, chId, FALSE, CELL_ACTOR_VRAM_SUB,  h);
                w->symCharsMain[s] = CellActorSystem_LoadChars(itemArc, chId, FALSE, CELL_ACTOR_VRAM_MAIN, h);
                w->symPlttSub[s]   = CellActorSystem_LoadPlttRange(itemArc, plId, CELL_ACTOR_VRAM_SUB,  kSymSrc[s].plttOff, 0, 1, h);
                w->symPlttMain[s]  = CellActorSystem_LoadPlttRange(itemArc, plId, CELL_ACTOR_VRAM_MAIN, kSymSrc[s].plttOff, 0, 1, h);
                cellSub = cellMain = w->itemCell;
                plttSub  = w->symPlttSub[s];
                plttMain = w->symPlttMain[s];
            } else {
                u32 idx = PokemonParty_GetIconIndex(kSymSrc[s].id, 0, 0, FALSE);
                palRow  = PokemonIcon_GetPalette(kSymSrc[s].id, 0, 0, FALSE);
                w->symCharsSub[s]  = CellActorSystem_LoadChars(pokeArc, idx, FALSE, CELL_ACTOR_VRAM_SUB,  h);
                w->symCharsMain[s] = CellActorSystem_LoadChars(pokeArc, idx, FALSE, CELL_ACTOR_VRAM_MAIN, h);
                cellSub  = w->pokeCellSub;
                cellMain = w->pokeCellMain;
                plttSub  = w->pokePlttSub;
                plttMain = w->pokePlttMain;
            }

            /* Top screen reel pool (bgPriority = 1 so BG4 cabinet bezel hardware-clips!) */
            for (int k = 0; k < SL_POOL_PER_SYM; k++) {
                MI_CpuFill8(&as, 0, sizeof(as));
                as.bgPriority = 1;
                as.priority = 1;
                CellActor *a = CellActor_Create(w->actorUnit, w->symCharsSub[s], plttSub, cellSub,
                                                &as, CELL_ACTOR_SURFACE_SUB, h);
                if (a) {
                    if (!kSymSrc[s].isItem) CellActor_SetPalette(a, palRow, CELL_ACTOR_PALETTE_REPLACE);
                    CellActor_SetDrawAnim(a, FALSE);
                    CellActor_SetVisible(a, FALSE);
                }
                w->reelPool[s][k] = a;
            }

            /* Bottom screen paytable legend icon */
            MI_CpuFill8(&as, 0, sizeof(as));
            as.bgPriority = 0;
            as.priority = 1;
            CellActor *pa = CellActor_Create(w->actorUnit, w->symCharsMain[s], plttMain, cellMain,
                                             &as, CELL_ACTOR_SURFACE_MAIN, h);
            if (pa) {
                if (!kSymSrc[s].isItem) CellActor_SetPalette(pa, palRow, CELL_ACTOR_PALETTE_REPLACE);
                CellActor_SetDrawAnim(pa, FALSE);
                CellActor_SetVisible(pa, FALSE);
            }
            w->payIcons[s] = pa;
        }
    } else {
        /* Voltorb Flip: Load real Game Freak Voltorb (100) + Amulet Coin (223) */
        u32 volIdx = PokemonParty_GetIconIndex(100, 0, 0, FALSE);
        u8  volPal = PokemonIcon_GetPalette(100, 0, 0, FALSE);
        w->vfVolCharsSub  = CellActorSystem_LoadChars(pokeArc, volIdx, FALSE, CELL_ACTOR_VRAM_SUB,  h);
        w->vfVolCharsMain = CellActorSystem_LoadChars(pokeArc, volIdx, FALSE, CELL_ACTOR_VRAM_MAIN, h);

        u16 coinCh = GetItemGraphicsDataID(223, ITEM_FILE_ICON_CHAR);
        u16 coinPl = GetItemGraphicsDataID(223, ITEM_FILE_ICON_PLTT);
        w->vfCoinCharsSub = CellActorSystem_LoadChars(itemArc, coinCh, FALSE, CELL_ACTOR_VRAM_SUB, h);
        w->vfCoinPlttSub  = CellActorSystem_LoadPlttRange(itemArc, coinPl, CELL_ACTOR_VRAM_SUB, 0x80, 0, 1, h);

        MI_CpuFill8(&as, 0, sizeof(as));
        as.bgPriority = 0;
        as.priority = 0;
        w->vfMascotActor = CellActor_Create(w->actorUnit, w->vfVolCharsSub, w->pokePlttSub, w->pokeCellSub,
                                            &as, CELL_ACTOR_SURFACE_SUB, h);
        if (w->vfMascotActor) {
            CellActor_SetPalette(w->vfMascotActor, volPal, CELL_ACTOR_PALETTE_REPLACE);
            CellActor_SetDrawAnim(w->vfMascotActor, FALSE);
        }
        w->vfCoinActor = CellActor_Create(w->actorUnit, w->vfCoinCharsSub, w->vfCoinPlttSub, w->itemCell,
                                          &as, CELL_ACTOR_SURFACE_SUB, h);
        if (w->vfCoinActor) CellActor_SetDrawAnim(w->vfCoinActor, FALSE);

        for (int i = 0; i < VF_MAX_BOMBS; i++) {
            CellActor *ba = CellActor_Create(w->actorUnit, w->vfVolCharsMain, w->pokePlttMain, w->pokeCellMain,
                                             &as, CELL_ACTOR_SURFACE_MAIN, h);
            if (ba) {
                CellActor_SetPalette(ba, volPal, CELL_ACTOR_PALETTE_REPLACE);
                CellActor_SetDrawAnim(ba, FALSE);
                CellActor_SetVisible(ba, FALSE);
            }
            w->vfBombActors[i] = ba;
        }
    }

    GFL_ArcToolFree(itemArc);
    GFL_ArcToolFree(pokeArc);

    /* 2. Official Black 2 TouchBar Return Arrow Sprite (Main OBJ slots 8..10, loaded last!) */
    ArcTool *menuArc = GFL_ArcSystemCreateFileHandle(getUINarcIdx(), h);
    w->tbCell  = CellActorSystem_LoadCellAnims(menuArc,
                                               AppMenuCommon_GetTouchBarCellFile(2),
                                               AppMenuCommon_GetTouchBarAnimFile(2), h);
    w->tbPltt  = CellActorSystem_LoadPlttRange(menuArc,
                                               AppMenuCommon_GetTouchBarPaletteFile(),
                                               CELL_ACTOR_VRAM_MAIN, 8 * 0x20, 0, 3, h);
    w->tbChars = CellActorSystem_LoadChars(menuArc,
                                           AppMenuCommon_GetTouchBarCharFile(),
                                           FALSE, CELL_ACTOR_VRAM_MAIN, h);
    GFL_ArcToolFree(menuArc);

    MI_CpuFill8(&as, 0, sizeof(as));
    as.x = 232;
    as.y = 168;
    as.sequence = TOUCHBAR_SEQUENCE_RETURN;
    as.bgPriority = 0;
    as.priority = 0;
    w->backActor = CellActor_Create(w->actorUnit, w->tbChars, w->tbPltt, w->tbCell,
                                    &as, CELL_ACTOR_SURFACE_MAIN, h);
    if (w->backActor) {
        CellActor_SetAutoAnim(w->backActor, TRUE);
        CellActor_SetVisible(w->backActor, TRUE);
    }
}

/* ============================================================================
 * GameProc Lifecycle (60 FPS, Full Widescreen + Official Black 2 TouchBar)
 * ============================================================================ */

static void mg_vblank(TCB *tcb, void *data) {
    (void)tcb;
    (void)data;
    GFL_BGSystemUpdate();
    CellActorSystem_VBlank();
}

static void mg_fill_top_backdrop(u8 bg, u8 mode) {
    u8 tiles[3][32];
    u8 barCol  = (mode == 1) ? SC_SLATE : VC_SLATE;
    u8 trimCol = (mode == 1) ? SC_GOLD  : VC_GOLD;
    u8 inkCol  = (mode == 1) ? SC_INK   : VC_INK;
    for (int y = 0; y < 8; y++) {
        for (int x = 0; x < 8; x += 2) {
            u8 c0, c1;
            if (mode == 1) {
                int d0 = ((x + y) & 7) == 0 || (((7 - x) + y) & 7) == 0;
                int d1 = (((x + 1) + y) & 7) == 0 || (((6 - x) + y) & 7) == 0;
                c0 = d0 ? SC_VELV_MD : SC_VELV_DK;
                c1 = d1 ? SC_VELV_MD : SC_VELV_DK;
            } else {
                c0 = (((x ^ y) & 3) == 0) ? VC_FELT_DK : VC_FELT_MD;
                c1 = ((((x + 1) ^ y) & 3) == 0) ? VC_FELT_DK : VC_FELT_MD;
            }
            u8 wpByte = (u8)((c0 & 0xFu) | ((c1 & 0xFu) << 4));
            tiles[0][y * 4 + (x >> 1)] = wpByte;
            tiles[1][y * 4 + (x >> 1)] = (u8)((barCol & 0xFu) | ((barCol & 0xFu) << 4));
            u8 rCol = (y == 0) ? barCol : ((y == 1) ? trimCol : ((y == 2) ? inkCol : 0xFFu));
            tiles[2][y * 4 + (x >> 1)] = (rCol == 0xFFu)
                ? wpByte
                : (u8)((rCol & 0xFu) | ((rCol & 0xFu) << 4));
        }
    }
    GFL_BGSystemLoadChar(bg, tiles, sizeof(tiles), 1);
    GFL_BGSystemFillScriptArea(bg, 2, 0, 0, 32, 2, 0);
    GFL_BGSystemFillScriptArea(bg, 3, 0, 2, 32, 1, 0);
    GFL_BGSystemFillScriptArea(bg, 1, 0, 3, 32, 21, 0);
    GFL_BGSystemLoadScript(bg);
}

static BOOL mg_proc_init(GameProc *proc, u32 *state, void *param, void *data) {
    (void)state; (void)data;
    const Bb2MinigameParam *mp = (const Bb2MinigameParam *)param;

    GFL_HeapCreateChild(HEAPID_USER, BB2_MINIGAME_HEAP, 0x60000);
    MinigameWork *w = (MinigameWork *)GFL_ProcInitSubsystem(proc, sizeof(MinigameWork), BB2_MINIGAME_HEAP);
    memset(w, 0, sizeof(*w));
    w->heapId   = BB2_MINIGAME_HEAP;
    w->gameData = mp ? mp->gameData : NULL;
    w->mode     = mp ? mp->mode : 0;
    w->rng      = 0x2026B23Du ^ ((u32)w->mode * 0x9E3779B9u) ^ ((u32)mg_get_coins(w) * 131u);
    w->vfLevel  = 1;
    w->slBet    = 1;
    strcpy(w->slStatus, "Select your Bet, then press A to spin!");

    GFL_BGSystemSetEnabledBGsA(0);
    GFL_BGSystemSetEnabledBGsB(0);
    G2_BlendNone();
    G2S_BlendNone();
    GX_SetMasterBrightness(-16);
    GXS_SetMasterBrightness(-16);
    GFL_BGSystemSetDisplayLayout(GX_DISP_SELECT_SUB_MAIN);
    GX_SetDispSelect(GX_DISP_SELECT_SUB_MAIN);

    GFL_BGSystemSetVRAMBanks(&kMinigameVRAM);
    GFL_BGSystemCreate(w->heapId);
    {
        BGSystemLCDConfig cfg = { GX_DISPMODE_GRAPHICS, GX_BGMODE_0, GX_BGMODE_0, GX_BG0_AS_2D };
        GFL_BGSystemSetLCDConfig(&cfg);
    }

    /* Main BG0 (Priority 2): 32x24 bottom console / Voltorb Flip board */
    {
        BGSetup s0 = { 0, 0, 0x800, 0, BGRES_256x256, GX_BG_COLORMODE_16,
                       GX_BG_SCRBASE(0x0000), GX_BG_CHARBASE(0x04000), 0x8000,
                       GX_BG_EXTPLTT_01, 2, GX_BG_AREAOVER_XLU, FALSE };
        GFL_BGSystemCreateBG(0, &s0, BGMODE_TEXT);
        GFL_BGSystemClearScript(0);
        GFL_BGSystemSetBGEnabled(0, TRUE);
    }
    /* Main BG1 (Priority 1): Official Black 2 AppMenuCommon metallic bottom touch bar! */
    {
        BGSetup s1 = { 0, 0, 0x800, 0, BGRES_256x256, GX_BG_COLORMODE_16,
                       GX_BG_SCRBASE(0x0800), GX_BG_CHARBASE(0x0C000), 0x2000,
                       GX_BG_EXTPLTT_01, 1, GX_BG_AREAOVER_XLU, FALSE };
        GFL_BGSystemCreateBG(1, &s1, BGMODE_TEXT);
        GFL_BGSystemClearScript(1);
        GFL_BGSystemSetBGEnabled(1, TRUE);
    }
    /* Sub BG4 (Priority 0): Top cabinet bezel (hardware-clips Priority-1 OBJ sprites!) */
    {
        BGSetup s4 = { 0, 0, 0x800, 0, BGRES_256x256, GX_BG_COLORMODE_16,
                       GX_BG_SCRBASE(0x0000), GX_BG_CHARBASE(0x04000), 0x8000,
                       GX_BG_EXTPLTT_01, 0, GX_BG_AREAOVER_XLU, FALSE };
        GFL_BGSystemCreateBG(4, &s4, BGMODE_TEXT);
        GFL_BGSystemClearScript(4);
        GFL_BGSystemSetBGEnabled(4, TRUE);
    }
    /* Sub BG5 (Priority 2): 3D-shaded ivory reel paper behind OBJ sprites (Slots mode) */
    {
        BGSetup s5 = { 0, 0, 0x800, 0, BGRES_256x256, GX_BG_COLORMODE_16,
                       GX_BG_SCRBASE(0x0800), GX_BG_CHARBASE(0x0C000), 0x8000,
                       GX_BG_EXTPLTT_01, 2, GX_BG_AREAOVER_XLU, FALSE };
        GFL_BGSystemCreateBG(5, &s5, BGMODE_TEXT);
        GFL_BGSystemClearScript(5);
        GFL_BGSystemSetBGEnabled(5, w->mode == 1);
    }
    /* Sub BG7 (Priority 3): Full-400px widescreen velvet/felt wallpaper + edge-to-edge headbar */
    {
        BGSetup s7 = { 0, 0, 0x800, 0, BGRES_256x256, GX_BG_COLORMODE_16,
                       GX_BG_SCRBASE(0x1000), GX_BG_CHARBASE(0x14000), 0x2000,
                       GX_BG_EXTPLTT_01, 3, GX_BG_AREAOVER_XLU, FALSE };
        GFL_BGSystemCreateBG(7, &s7, BGMODE_TEXT);
        GFL_BGSystemClearScript(7);
        GFL_BGSystemSetBGEnabled(7, TRUE);
    }

#if defined(SDK_PORT_3DS)
    WIDE_LAYOUT(WIDE_ENGINE_MAIN, kMinigameWideMain);
    WIDE_LAYOUT(WIDE_ENGINE_SUB,  kMinigameWideSub);
#endif

    const u16 *pal = (w->mode == 1) ? kPalSlots : kPalVoltorb;
    GFL_BGSystemUploadStdPalette(0, pal, 32, 0);
    GFL_BGSystemUploadStdPalette(4, pal, 32, 0);
    mg_fill_top_backdrop(7, w->mode);

    /* Load Official Black 2 AppMenuCommon Bottom TouchBar onto Main BG1 (palette 12)! */
    {
        ArcTool *menuArc = GFL_ArcSystemCreateFileHandle(getUINarcIdx(), w->heapId);
        GFL_BGSystemLoadArcNCGRStatic(menuArc, AppMenuCommon_GetBarBgCharFile(), 1, 0, 0, FALSE, w->heapId);
        AppMenuCommon_LoadBarScreen(menuArc, 1, w->heapId, 0, 12);
        GFL_BGSystemLoadNCLRDefault(getUINarcIdx(), AppMenuCommon_GetBarBgPaletteFile(), PALTYPE_MAIN_BG, 12 * 0x20, 0x20, w->heapId);
        GFL_ArcToolFree(menuArc);
        GFL_BGSystemLoadScript(1);
    }

    /* Load authentic Black 2 native fonts */
    w->font      = GFL_FontCreate(ARCID_FONT, 0, 0, FALSE, w->heapId);
    w->smallFont = GFL_FontCreate(ARCID_FONT, 3, 0, FALSE, w->heapId);

    /* Initialize hardware CellActor sprites (real Pokémon/Item ROM sprites + TouchBar Return!) */
    mg_init_sprites(w);

    BmpWindow_InitAllocator(w->heapId);
    w->botWin = BmpWindow_CreateDynamic(0, 0, 0, 32, 24, 0, FALSE);
    w->topWin = BmpWindow_CreateDynamic(4, 0, 0, 32, 24, 0, FALSE);
    BmpWindow_FlushMap(w->botWin);
    BmpWindow_FlushMap(w->topWin);
    if (w->mode == 1) {
        w->topDrumWin = BmpWindow_CreateDynamic(5, 0, 0, 32, 24, 0, FALSE);
        BmpWindow_FlushMap(w->topDrumWin);
    }

    if (w->mode == 0) {
        vf_new_board(w);
        vf_draw_top(w);
        vf_draw_bot(w);
    } else {
        sl_draw_drum_and_sprites(w);
        sl_draw_top(w);
        sl_draw_bot(w);
    }
    CellActorSystem_Draw();

    w->vblankTcb = GFL_VBlankTCBAdd(mg_vblank, w, 0);
    GFL_WipeSet(WIPE_MODE_BOTH, WIPE_TYPE_FADE_IN, WIPE_TYPE_FADE_IN, WIPE_COLOR_BLACK, 6, 1, w->heapId);
    w->seq = MG_SEQ_FADE_IN;
    return TRUE;
}

static BOOL mg_proc_main(GameProc *proc, u32 *state, void *param, void *data) {
    (void)proc; (void)state; (void)param;
    MinigameWork *w = (MinigameWork *)data;
    if (!w) return TRUE;
    w->frame++;

    if (w->seq == MG_SEQ_FADE_IN) {
        CellActorSystem_Draw();
        if (GFL_WipeIsFinished()) w->seq = MG_SEQ_PLAY;
        return FALSE;
    }
    if (w->seq == MG_SEQ_FADE_OUT) {
        CellActorSystem_Draw();
        return GFL_WipeIsFinished() ? TRUE : FALSE;
    }

    BOOL exitNow = (w->mode == 0) ? vf_update(w) : sl_update(w);
    if (w->mode == 1 && w->dirtyDrum) {
        sl_draw_drum_and_sprites(w);
    }
    if (w->dirtyTop) {
        if (w->mode == 0) vf_draw_top(w);
        else              sl_draw_top(w);
    }
    if (w->dirtyBot) {
        if (w->mode == 0) vf_draw_bot(w);
        else              sl_draw_bot(w);
    }
    CellActorSystem_Draw();

    if (exitNow) {
        if (w->backActor) {
            CellActor_SetSequence(w->backActor, TOUCHBAR_SEQUENCE_RETURN_PRESSED);
        }
        GFL_WipeSet(WIPE_MODE_BOTH, WIPE_TYPE_FADE_OUT, WIPE_TYPE_FADE_OUT, WIPE_COLOR_BLACK, 6, 1, w->heapId);
        w->seq = MG_SEQ_FADE_OUT;
    }
    return FALSE;
}

static BOOL mg_proc_exit(GameProc *proc, u32 *state, void *param, void *data) {
    (void)state; (void)param;
    MinigameWork *w = (MinigameWork *)data;
    if (w) {
        if (w->vblankTcb) GFL_TCBRemove(w->vblankTcb);
        if (w->actorUnit) CellActorUnit_Delete(w->actorUnit);
        CellActorSystem_Delete();
        if (w->botWin)     BmpWindow_Free(w->botWin);
        if (w->topWin)     BmpWindow_Free(w->topWin);
        if (w->topDrumWin) BmpWindow_Free(w->topDrumWin);
        BmpWindow_FreeAllocator();
        if (w->smallFont) GFL_FontFree(w->smallFont);
        if (w->font)      GFL_FontFree(w->font);
        GFL_BGSystemReleaseBG(0);
        GFL_BGSystemReleaseBG(1);
        GFL_BGSystemReleaseBG(4);
        GFL_BGSystemReleaseBG(5);
        GFL_BGSystemReleaseBG(7);
        GFL_BGSystemFree();
    }
    GX_SetMasterBrightness(-16);
    GXS_SetMasterBrightness(-16);
    G2_BlendNone();
    G2S_BlendNone();
    GFL_BGSystemSetEnabledBGsA(0);
    GFL_BGSystemSetEnabledBGsB(0);
    GFL_BGSystemSetDisplayLayout(GX_DISP_SELECT_MAIN_SUB);
    GX_SetDispSelect(GX_DISP_SELECT_MAIN_SUB);
    GFL_ProcReleaseSubsystem(proc);
    GFL_HeapDelete(BB2_MINIGAME_HEAP);
    return TRUE;
}

const GameProcFunctions kBb2MinigameProcFunctions = {
    mg_proc_init,
    mg_proc_main,
    mg_proc_exit,
};

static Bb2MinigameParam sLaunchParam;

static BOOL bb2_minigame_launch(FieldScriptEnv *env, u8 mode) {
    GameSystem *gsys = FieldScriptEnv_GetGameSystem(env);
    Field *field = GSYS_GetField(gsys);
    ScriptWork *scriptWork = FieldScriptEnv_GetScriptWork(env);
    if (!gsys || !field || !scriptWork) return FALSE;
    sLaunchParam.gameData = GSYS_GetGameData(gsys);
    sLaunchParam.mode = mode;
    ScriptWork_CallEvent(scriptWork,
                         EventFieldSubprocessTransition_Create(gsys, field, -1, &kBb2MinigameProcFunctions,
                                                               &sLaunchParam));
    return TRUE;
}

BOOL bb2_minigame_launch_voltorb_flip(FieldScriptEnv *env) {
    return bb2_minigame_launch(env, 0);
}

BOOL bb2_minigame_launch_slots(FieldScriptEnv *env) {
    return bb2_minigame_launch(env, 1);
}
