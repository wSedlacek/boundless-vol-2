/*
 * bb2_mega.c — Native 3DS In-Battle Mega Evolution, Primal Reversion,
 * Ultra Burst, and Crowned Form engine for Boundless Black 2 Vol. I + Vol. II.
 *
 * Reads the official 135-entry SCN1 transformation table directly from
 * a/0/6/5[1017] (offsets 6156..8586, 18 bytes/entry) so all Mega Stones,
 * G-Max-as-Mega forms, Primal Orbs, Rusted Sword/Shield, Ultranecrozium Z,
 * and Rayquaza's Dragon Ascent stay 100% synced with the ROM data.
 */

#include "bb2_mega.h"
#include "bb2_species_ids.h"
#include "bb2_battle.h"
#include "bb2_mega_pokedex.h"
#ifdef __3DS__
#include <nitro_port_gx3d.h>
#include <nitro_port_otel.h>
#endif

#include "battle/battle_action.h"
#include "battle/battle_event.h"
#include "battle/battle_handler.h"
#include "battle/battle_main.h"
#include "battle/battle_pokemon_param.h"
#include "battle/handler/handler_ability_handlers.h"
#include "battle/server/server_command.h"
#include "battle/server/server_flow.h"
#include "battle/view/view_camera.h"
#include "battle/view/view_core.h"
#include "battle/view/view_multi_cell_sprite.h"
#include "constants/battle.h"
#include "constants/pokemon.h"
#include "constants/sound.h"
#include "gfl/archive/archive_arc_tool.h"
#include "gfl/graphics/graphics_bg_system.h"
#include "gfl/graphics/graphics_bmp.h"
#include "gfl/graphics/graphics_bmp_window.h"
#include "gfl/heap/heap.h"
#include "gfl/input/input_key.h"
#include "gfl/input/input_touch_panel.h"
#include "move_effect/move_effect_battle_view_effect.h"
#include "nitro/fx.h"
#include "pml/pml_pokemon_party.h"
#include "pml/pml_pokemon_personal.h"
#include "system/battle/battle_setup.h"
#include "system/save_data/save_data_bag.h"
#include "system/sound/sound_system.h"
#include "system/ui/ui_palette_anim.h"

#define BB2_ARC_SCRIPT_MISC     65u
#define BB2_MEGA_TBL_FILE       1017u
#define BB2_MEGA_TBL_OFS        6156u
#define BB2_MEGA_TBL_END        8586u
#define BB2_MEGA_REC_BYTES      18u
#define BB2_MEGA_MAX_ENTRIES    144u

#define BB2_ITEM_KEY_STONE      1001u
#define BB2_ITEM_RED_ORB        534u
#define BB2_ITEM_BLUE_ORB       535u
#define BB2_ITEM_ULTRANECROZIUM 886u

#define BB2_SPECIES_KYOGRE      382u
#define BB2_SPECIES_GROUDON     383u
#define BB2_SPECIES_RAYQUAZA    384u
#define BB2_SPECIES_NECROZMA    1054u

/* Official BB2 Bank 18 (SC_MESSAGE_SET) message IDs */
#define BB2_MSG_TRANSFORMED     0x00DEu /* "[Mon] transformed!" */
#define BB2_MSG_MEGA_REACTING   0x04BAu /* "[Mon]'s [Item] is reacting to the Key Stone!" */
#define BB2_MSG_MEGA_EVOLVED    0x04BDu /* "[Mon] has Mega Evolved!" */

typedef struct {
    u16 species;
    u16 item;
    u16 weight;
    u16 ability;
    u8  srcForm;
    u8  dstForm;
    u16 moveReq;
    u16 moveFrom;
    u16 moveTo;
    u16 flags;
} Bb2MegaEntry;

static Bb2MegaEntry sMegaTable[BB2_MEGA_MAX_ENTRIES];
static u16  sMegaCount = 0;
static bool sMegaLoaded = false;

/* Per-battle runtime state */
static u8  sMegaSideUsed[2];
static u32 sMegaArmedMask;
static u32 sMegaActiveMask;
static u32 sMegaPendingAnimMask;
#ifdef __3DS__
typedef struct {
    BOOL    active;
    BOOL    frontSwapped;
    BOOL    bystandersHidden;
    u8      viewPos;
    u8      monId;
    u8      dstForm;
    u8      side;
    u8      lingerParity;
    u16     gaugeMask;
    int     frame;
    VecFx32 savedCamPos;
    VecFx32 savedCamTarget;
    VecFx32 frontClosePos;
    VecFx32 frontCloseTgt;
    VecFx32 frontPullPos;
    VecFx32 frontPullTgt;
    VecFx32 monPos;
} Bb2MegaAnimState;

static Bb2MegaAnimState sMegaAnim;
#endif
static u8  sMegaBaseForm[24];
static u8  sMegaDstForm[24];
static u16 sMegaBaseAbility[24];
static u16 sMegaDstAbility[24];
static u16 sMegaDstWeight[24];
static u16 sMegaMoveFrom[24];
static u16 sMegaMoveTo[24];

/* Active Move Select UI state (PR #37 Gen 5 hex twin / Rotation medallion on Sub BG2 pal 14) */
static bool       sUiActive = false;
static u8         sUiMonId = 0xFFu;
static bool       sUiIsUltra = false;
static bool       sUiIsRotation = false;
static BmpWindow *sUiWin = NULL;
static int        sUiAnimStep = 0; /* 0 = OFF (metallic steel) .. 16 = ON (luminous Mega) */
static int        sUiLastPalStep = -1;

/* ============================================================================
 * 1. SCN1 Table Loader (a/0/6/5[1017] @ 6156..8586)
 * ============================================================================ */

static inline u16 rd_u16_le(const u8 *p) {
    return (u16)((u16)p[0] | ((u16)p[1] << 8));
}

static void bb2_mega_ensure_table(void) {
    if (sMegaLoaded) return;
    sMegaLoaded = true;
    sMegaCount = 0;

    ArcTool *arc = GFL_ArcSystemCreateFileHandle(BB2_ARC_SCRIPT_MISC, HEAPID_SYSTEM);
    if (!arc) return;

    u32 fsz = GFL_ArcToolGetDataLength(arc, BB2_MEGA_TBL_FILE);
    if (fsz >= BB2_MEGA_TBL_END) {
        u8 raw[BB2_MEGA_TBL_END - BB2_MEGA_TBL_OFS];
        GFL_ArcToolReadRange(arc, BB2_MEGA_TBL_FILE, BB2_MEGA_TBL_OFS, sizeof(raw), raw);
        u32 n = sizeof(raw) / BB2_MEGA_REC_BYTES;
        if (n > BB2_MEGA_MAX_ENTRIES) n = BB2_MEGA_MAX_ENTRIES;
        for (u32 i = 0; i < n; i++) {
            const u8 *r = raw + i * BB2_MEGA_REC_BYTES;
            u16 sp = rd_u16_le(r + 0);
            if (sp == 0) continue;
            u16 forms = rd_u16_le(r + 8);
            Bb2MegaEntry *e = &sMegaTable[sMegaCount++];
            e->species  = sp;
            e->item     = rd_u16_le(r + 2);
            e->weight   = rd_u16_le(r + 4);
            e->ability  = rd_u16_le(r + 6);
            e->srcForm  = (u8)(forms & 0xFFu);
            e->dstForm  = (u8)((forms >> 8) & 0xFFu);
            e->moveReq  = rd_u16_le(r + 10);
            e->moveFrom = rd_u16_le(r + 12);
            e->moveTo   = rd_u16_le(r + 14);
            e->flags    = rd_u16_le(r + 16);
        }
    }
    GFL_ArcToolFree(arc);
}

static bool bb2_mega_is_auto_entry(const Bb2MegaEntry *e) {
    if (!e) return false;
    if (e->species == BB2_SPECIES_KYOGRE && e->item == BB2_ITEM_BLUE_ORB) return true;
    if (e->species == BB2_SPECIES_GROUDON && e->item == BB2_ITEM_RED_ORB) return true;
    if ((e->flags & 1u) != 0u && e->moveFrom != 0u && e->moveTo != 0u) return true; /* Crowned Zacian/Zamazenta */
    return false;
}

static const Bb2MegaEntry *bb2_mega_find_entry(BattleMon *mon, bool autoOnly) {
    if (!mon || IsFainted(mon) || TransformCheck(mon)) return NULL;
    bb2_mega_ensure_table();

    u16 species = mon->core.species;
    u8  form = mon->form;
    u16 held = GetBattleMonHeldItem(mon);

    for (u16 i = 0; i < sMegaCount; i++) {
        const Bb2MegaEntry *e = &sMegaTable[i];
        if (e->species != species || e->srcForm != form) continue;
        bool isAuto = bb2_mega_is_auto_entry(e);
        if (autoOnly != isAuto) continue;
        if (e->item != 0u && held != e->item) continue;
        if (e->moveReq != 0u && BattleMon_FindMoveSlot(mon, e->moveReq) == MOVE_SLOT_NONE) continue;
        return e;
    }
    return NULL;
}

/* ============================================================================
 * 2. Battle Move-Select Mega Evolve Button (pokemon-unwritten PR #37 parity)
 *    - Standard battles: 80x48 (10x6 tile) Gen 5 hexagonal twin of Back button
 *      at bottom-left (Sub BG2 tile x=0, y=18 -> px 0..79, 144..191; pal 14)
 *    - Rotation battles: 32x32 (4x4 tile) Gen 5 octagonal Mega Medallion at
 *      (Sub BG2 tile x=18, y=18 -> px 144..175, 144..175; pal 14)
 *    - Smooth 16-frame BGR555 crossfade between brushed steel (OFF) and
 *      luminous Mega magenta/cyan/sapphire + cosmic indigo (ON).
 * ============================================================================ */

#define MEGA_RGB555(r, g, b) \
    ((u16)((((r) >> 3) & 31) | ((((g) >> 3) & 31) << 5) | ((((b) >> 3) & 31) << 10)))

static const u16 sMegaPalOff[16] = {
    MEGA_RGB555(  0,   0,   0), /* 0: transparent */
    MEGA_RGB555( 16,  18,  24), /* 1: Deep obsidian outline / text drop shadow */
    MEGA_RGB555( 36,  38,  44), /* 2: Center pill face & carbon plate base (matches Back) */
    MEGA_RGB555( 54,  58,  66), /* 3: Carbon grid 2x2 dots / pill top sheen */
    MEGA_RGB555( 72,  82,  98), /* 4: Frame bevel dark steel */
    MEGA_RGB555(126, 138, 156), /* 5: Frame wings brushed steel */
    MEGA_RGB555(188, 198, 214), /* 6: Frame top highlight silver */
    MEGA_RGB555(204, 212, 226), /* 7: Text 'MEGA' (crisp silver-white) */
    MEGA_RGB555(234, 238, 246), /* 8: Gem specular crystal glint */
    MEGA_RGB555(170, 176, 192), /* 9: Gem top facet (frosted silver) */
    MEGA_RGB555(138, 146, 162), /* 10: Gem upper-mid facet */
    MEGA_RGB555( 96, 106, 122), /* 11: Gem mid-deep facet */
    MEGA_RGB555(114, 124, 140), /* 12: Gem lower facet */
    MEGA_RGB555(150, 158, 172), /* 13: Gem bottom rim */
    MEGA_RGB555( 28,  32,  44), /* 14: DNA Helix core */
    MEGA_RGB555( 72,  80,  96), /* 15: DNA Helix soft edge */
};

static const u16 sMegaPalOn[16] = {
    MEGA_RGB555(  0,   0,   0), /* 0: transparent */
    MEGA_RGB555( 16,  10,  34), /* 1: Deep cosmic outline / shadow */
    MEGA_RGB555( 32,  18,  72), /* 2: Center pill face & carbon base (cosmic indigo) */
    MEGA_RGB555( 64,  40, 128), /* 3: Carbon grid glow / pill top luminous violet */
    MEGA_RGB555( 36, 124, 224), /* 4: Frame bevel electric sapphire */
    MEGA_RGB555( 78, 218, 255), /* 5: Frame wings radiant Mega cyan */
    MEGA_RGB555(255, 132, 236), /* 6: Frame top highlight vivid Mega magenta-pink */
    MEGA_RGB555(255, 255, 255), /* 7: Text 'MEGA' (pure radiant white) */
    MEGA_RGB555(255, 255, 255), /* 8: Gem specular pure crystal white */
    MEGA_RGB555(255, 108, 218), /* 9: Gem top (vivid Key Stone rose-magenta) */
    MEGA_RGB555( 82, 230, 255), /* 10: Gem upper-mid (luminous sky-cyan) */
    MEGA_RGB555( 40, 118, 234), /* 11: Gem mid-deep (rich cobalt sapphire) */
    MEGA_RGB555( 60, 226, 108), /* 12: Gem lower (vibrant emerald) */
    MEGA_RGB555(255, 224,  56), /* 13: Gem bottom rim (radiant warm gold) */
    MEGA_RGB555( 20,  16,  74), /* 14: DNA Helix deep royal indigo */
    MEGA_RGB555( 66,  48, 174), /* 15: DNA Helix violet highlight */
};

static const char *const sMegaOrb18[18] = {
    "......111111......",
    "....1199999911....",
    "...198899999aa1...",
    "..1988899e99aaa1..",
    ".19889aa9ee99eab1.",
    ".1999aaaeefeeabb1.",
    "199aaaaeeaaeebbbb1",
    "1aaaaaeeaaaeebbbb1",
    "1aaaaeeaaaaeebbbb1",
    "1bbbbeeaaaaeebbbb1",
    "1bbbbeeaaaeebbbbc1",
    "1bbccaeeaaeeccccc1",
    ".1bcceefeeaccccc1.",
    ".1ccecccecdccccc1.",
    "..1ccddedddddcc1..",
    "...1ccddddddcc1...",
    "....11dddddd11....",
    "......111111......",
};

static const char *const sMegaOrb22[22] = {
    ".......11111111.......",
    ".....119999999911.....",
    "...119889999999aa11...",
    "..198888999e999aaaa1..",
    "..19888999ee999eaaa1..",
    ".19889aaaaeee9eeaaab1.",
    ".1999aaaaaeefeeaaaab1.",
    "1999aaaaaeeaaaeebbbbb1",
    "1aaaaaaaeeaaaaeebbbbb1",
    "1aaaaaaeeaaaaaeebbbbb1",
    "1aaaaaaeeaaaaaeebbbbb1",
    "1bbbbbbeeaaaaaeebbbbb1",
    "1bbbbbbeeaaaaaeebbbbc1",
    "1bbbbbbbeeaaaaeebbbcc1",
    "1bbbccaaeeaaaeeabbccc1",
    ".1bbbccaeefeeaaccccc1.",
    ".1bbccceeceeeccccccc1.",
    "..1cccceccceccccccc1..",
    "..1cccdddddeddddccc1..",
    "...11cddddddddddcc11..",
    ".....11dddddddd11.....",
    ".......11111111.......",
};

static u8 mega_hex_nibble(char ch) {
    if (ch >= '1' && ch <= '9') return (u8)(ch - '0');
    if (ch >= 'a' && ch <= 'f') return (u8)(10 + (ch - 'a'));
    return 0u;
}

static void mega_bmp_px(GFLBitmap *bmp, int x, int y, u8 col) {
    if (!bmp || x < 0 || y < 0 || x >= (int)bmp->width || y >= (int)bmp->height) return;
    int tx = x >> 3;
    int ty = y >> 3;
    int tw = (int)bmp->width >> 3;
    int px = x & 7;
    int py = y & 7;
    u8 *p = (u8 *)bmp->pixels + (ty * tw + tx) * 32 + py * 4 + (px >> 1);
    if (px & 1) {
        *p = (u8)((*p & 0x0Fu) | ((col & 0x0Fu) << 4));
    } else {
        *p = (u8)((*p & 0xF0u) | (col & 0x0Fu));
    }
}

static void bb2_mega_upload_palette(int step) {
    if (step < 0) step = 0;
    if (step > 16) step = 16;
    if (step == sUiLastPalStep) return;
    sUiLastPalStep = step;

    u16 cur[16];
    cur[0] = 0;
    for (int i = 1; i < 16; i++) {
        int r0 = sMegaPalOff[i] & 31;
        int g0 = (sMegaPalOff[i] >> 5) & 31;
        int b0 = (sMegaPalOff[i] >> 10) & 31;
        int r1 = sMegaPalOn[i] & 31;
        int g1 = (sMegaPalOn[i] >> 5) & 31;
        int b1 = (sMegaPalOn[i] >> 10) & 31;
        int r = r0 + ((r1 - r0) * step) / 16;
        int g = g0 + ((g1 - g0) * step) / 16;
        int b = b0 + ((b1 - b0) * step) / 16;
        cur[i] = (u16)((r & 31) | ((g & 31) << 5) | ((b & 31) << 10));
    }
    PaletteFade *pf = BattleViewEffect_GetPaletteFade();
    if (pf != NULL) {
        PaletteFade_LoadData(pf, cur, PALFADE_BUFFER_SUB_BG, 14 * 16, sizeof(cur));
    }
    GFL_BGSystemUploadStdPalette(6, cur, sizeof(cur), 14 * 32);
}

static void bb2_mega_draw_wide_button(GFLBitmap *bmp) {
    GFL_BitmapFill(bmp, 0);

    for (int ly = 0; ly < 48; ly++) {
        int y = 144 + ly;
        if (y < 146 || y > 189) continue;
        int x0, x1;
        if (y == 146 || y == 147 || y == 188 || y == 189)      { x0 = 13; x1 = 66; }
        else if (y == 148 || y == 149 || y == 186 || y == 187) { x0 = 12; x1 = 67; }
        else if (y == 150 || y == 151 || y == 184 || y == 185) { x0 = 11; x1 = 68; }
        else if (y == 152 || y == 153 || y == 182 || y == 183) { x0 = 10; x1 = 69; }
        else if (y == 154 || y == 155 || y == 180 || y == 181) { x0 =  9; x1 = 70; }
        else if (y == 156 || y == 157 || y == 178 || y == 179) { x0 =  8; x1 = 71; }
        else if (y == 158 || y == 177)                         { x0 =  7; x1 = 72; }
        else if (y == 159 || y == 176)                         { x0 =  5; x1 = 74; }
        else if (y == 160 || y == 175)                         { x0 =  4; x1 = 75; }
        else if (y == 161 || y == 162 || y == 173 || y == 174) { x0 =  3; x1 = 76; }
        else if (y == 163 || y == 164 || y == 171 || y == 172) { x0 =  2; x1 = 77; }
        else if (y == 165 || y == 166 || y == 169 || y == 170) { x0 =  1; x1 = 78; }
        else                                                   { x0 =  0; x1 = 79; }

        for (int lx = x0; lx <= x1; lx++) {
            u8 c;
            if (y == 146 || y == 189 || lx == x0 || lx == x1) {
                c = 1; /* crisp 1px outer obsidian rim */
            } else if (y == 147) {
                c = 6; /* bright top frame line */
            } else if (y == 188) {
                c = 4; /* shaded bottom frame line */
            } else if (y == 148 || y == 187) {
                if (lx <= x0 + 3 || lx >= x1 - 3) {
                    c = (lx == x0 + 2 || lx == x0 + 3 || lx == x1 - 2 || lx == x1 - 3) ? 5 : 4;
                } else {
                    c = 1;
                }
            } else if (y == 159 || y == 176) {
                if (lx <= x0 + 2 || lx >= x1 - 2) {
                    c = 1;
                } else if (lx <= x0 + 5 || lx >= x1 - 5) {
                    c = (y == 159) ? 5 : 4;
                } else {
                    c = 1;
                }
            } else if (y == 160) {
                c = 6; /* bright top border of center hex band */
            } else if (y == 175) {
                c = 4; /* shaded bottom border of center hex band */
            } else if (y >= 161 && y <= 174) {
                if (lx <= x0 + 4 || lx >= x1 - 4) {
                    c = (y <= 168) ? 5 : 4;
                } else if (lx == x0 + 5 || lx == x1 - 5 || y == 174) {
                    c = 1;
                } else if (y == 161) {
                    c = 3; /* subtle top inner bevel sheen */
                } else {
                    c = 2; /* center pill face */
                }
            } else {
                /* Upper (149..158) & lower (177..186) carbon-grid trapezoid plates */
                if (lx <= x0 + 3 || lx >= x1 - 3) {
                    c = (lx == x0 + 1 || lx == x1 - 1 || y >= 160) ? 4 : 5;
                } else if (lx == x0 + 4 || lx == x1 - 4) {
                    c = 1;
                } else {
                    int gy = (y - 149) % 3;
                    int gx = (lx - 14) % 3;
                    if (gx < 0) gx += 3;
                    c = ((gy == 1 || gy == 2) && (gx == 0 || gx == 1)) ? 3 : 2;
                }
            }
            mega_bmp_px(bmp, lx, ly, c);
        }
    }

    /* Mount 18x18 Key Stone orb centered vertically on center band (lx=12..29, ly=15..32) */
    for (int ry = 0; ry < 18; ry++) {
        for (int rx = 0; rx < 18; rx++) {
            u8 c = mega_hex_nibble(sMegaOrb18[ry][rx]);
            if (c != 0) mega_bmp_px(bmp, 12 + rx, 15 + ry, c);
        }
    }

    /* Stamp crisp drop-shadowed Gen 5 'MEGA' lettering inside center pill (lx=34..61, ly=20..26) */
    static const struct { u8 w; const char *rows[7]; } kFontMega[4] = {
        { 7, { "1100011", "1110111", "1111111", "1101011", "1100011", "1100011", "1100011" } }, /* M */
        { 5, { "11111",   "11000",   "11000",   "11110",   "11000",   "11000",   "11111"   } }, /* E */
        { 5, { "01111",   "11000",   "11000",   "11011",   "11001",   "11001",   "01110"   } }, /* G */
        { 5, { "01110",   "11011",   "11011",   "11111",   "11011",   "11011",   "11011"   } }, /* A */
    };
    int tx = 34, ty = 20;
    for (int gi = 0; gi < 4; gi++) {
        int cw = kFontMega[gi].w;
        for (int ry = 0; ry < 7; ry++) {
            for (int rx = 0; rx < cw; rx++) {
                if (kFontMega[gi].rows[ry][rx] == '1') {
                    mega_bmp_px(bmp, tx + rx,     ty + ry + 1, 1);
                    mega_bmp_px(bmp, tx + rx + 1, ty + ry + 1, 1);
                }
            }
        }
        for (int ry = 0; ry < 7; ry++) {
            for (int rx = 0; rx < cw; rx++) {
                if (kFontMega[gi].rows[ry][rx] == '1') {
                    mega_bmp_px(bmp, tx + rx, ty + ry, 7);
                }
            }
        }
        tx += cw + 2;
    }
}

static void bb2_mega_draw_rotation_medallion(GFLBitmap *bmp) {
    u8 g[32][32];
    for (int y = 0; y < 32; y++) {
        for (int x = 0; x < 32; x++) g[y][x] = 0;
    }
    for (int y = 1; y < 31; y++) {
        int dy = (y - 1 < 30 - y) ? (y - 1) : (30 - y);
        int ins = (7 - dy > 0) ? (7 - dy) : 0;
        for (int x = 1 + ins; x < 31 - ins; x++) g[y][x] = 2;
    }
    u8 rim[32][32];
    for (int y = 0; y < 32; y++) {
        for (int x = 0; x < 32; x++) {
            rim[y][x] = (g[y][x] == 2 &&
                         (y == 0 || y == 31 || x == 0 || x == 31 ||
                          g[y - 1][x] == 0 || g[y + 1][x] == 0 ||
                          g[y][x - 1] == 0 || g[y][x + 1] == 0)) ? 1 : 0;
        }
    }
    for (int y = 0; y < 32; y++) {
        for (int x = 0; x < 32; x++) {
            if (rim[y][x]) g[y][x] = 1;
        }
    }
    u8 bz[32][32];
    for (int y = 0; y < 32; y++) {
        for (int x = 0; x < 32; x++) bz[y][x] = 0;
    }
    for (int y = 1; y < 31; y++) {
        for (int x = 1; x < 31; x++) {
            if (g[y][x] == 2 &&
                (g[y - 1][x] == 1 || g[y + 1][x] == 1 || g[y][x - 1] == 1 || g[y][x + 1] == 1)) {
                bz[y][x] = 1;
            }
        }
    }
    for (int y = 1; y < 31; y++) {
        for (int x = 1; x < 31; x++) {
            if (bz[y][x]) {
                g[y][x] = (y <= 4) ? 6 : ((y >= 27) ? 4 : 5);
            } else if (y >= 2 && y < 30 && x >= 2 && x < 30 && g[y][x] == 2) {
                if (y <= 5) g[y][x] = 3;
                else if (y == 29) g[y][x] = 1;
            }
        }
    }
    for (int ry = 0; ry < 22; ry++) {
        for (int rx = 0; rx < 22; rx++) {
            u8 c = mega_hex_nibble(sMegaOrb22[ry][rx]);
            if (c != 0) g[5 + ry][5 + rx] = c;
        }
    }

    GFL_BitmapFill(bmp, 0);
    for (int y = 0; y < 32; y++) {
        for (int x = 0; x < 32; x++) {
            if (g[y][x] != 0) mega_bmp_px(bmp, x, y, g[y][x]);
        }
    }
}

static void bb2_mega_destroy_button_window(void) {
    if (sUiWin != NULL) {
        BmpWindow_ClearScreenNow(sUiWin);
        BmpWindow_Free(sUiWin);
        sUiWin = NULL;
        GFL_BGSystemLoadScript(6);
    }
    sUiLastPalStep = -1;
}

static void bb2_mega_create_button_window(void) {
    if (sUiWin != NULL || !sUiActive || sUiMonId >= 24) return;

    if (sUiIsRotation) {
        sUiWin = BmpWindow_CreateDynamic(6, 18, 18, 4, 4, 14, TRUE);
    } else {
        sUiWin = BmpWindow_CreateDynamic(6, 0, 18, 10, 6, 14, TRUE);
    }
    if (!sUiWin) return;

    GFLBitmap *bmp = BmpWindow_GetBitmap(sUiWin);
    if (sUiIsRotation) {
        bb2_mega_draw_rotation_medallion(bmp);
    } else {
        bb2_mega_draw_wide_button(bmp);
    }

    bool armed = (sMegaArmedMask & (1u << sUiMonId)) != 0u;
    sUiAnimStep = armed ? 16 : 0;
    sUiLastPalStep = -1;
    bb2_mega_upload_palette(sUiAnimStep);
    BmpWindow_Transfer(sUiWin);
    GFL_BGSystemLoadScript(6);
}

/* ============================================================================
 * 3. Public Battle Lifecycle & Move Select UI Hooks
 * ============================================================================ */

void bb2_mega_init_battle(void) {
    sMegaSideUsed[0] = 0;
    sMegaSideUsed[1] = 0;
    sMegaArmedMask = 0;
    sMegaActiveMask = 0;
    sMegaPendingAnimMask = 0;
#ifdef __3DS__
    sMegaAnim.active = FALSE;
    NitroPort_MegaAnimEnd();
#endif
    for (int i = 0; i < 24; i++) {
        sMegaBaseForm[i] = 0;
        sMegaDstForm[i] = 0;
        sMegaBaseAbility[i] = 0;
        sMegaDstAbility[i] = 0;
        sMegaDstWeight[i] = 0;
        sMegaMoveFrom[i] = 0;
        sMegaMoveTo[i] = 0;
    }
    sUiActive = false;
    sUiMonId = 0xFFu;
    sUiIsUltra = false;
    sUiIsRotation = false;
    sUiWin = NULL;
    sUiAnimStep = 0;
    sUiLastPalStep = -1;
}

static bool bb2_mega_player_has_keystone(BattleMainModule *mainModule) {
    if (!mainModule) return false;
    BagSave *bag = GetBagSave(mainModule);
    if (!bag) return false;
    return BagSave_GetExistingItemCount(bag, BB2_ITEM_KEY_STONE) > 0u;
}

void bb2_mega_on_move_select_start(BattleMainModule *mainModule, BattleMon *mon) {
    bb2_mega_destroy_button_window();
    sUiActive = false;
    sUiMonId = 0xFFu;
    sUiIsRotation = false;

    if (!mainModule || !mon) return;
    u8 monId = GetMonID(mon);
    if (monId >= 24) return;
    u8 side = GetSideFromMonID(monId);
    if (side >= 2 || sMegaSideUsed[side] != 0) return;
    if ((sMegaActiveMask & (1u << monId)) != 0u) return;

    const Bb2MegaEntry *e = bb2_mega_find_entry(mon, false);
    if (!e) return;

    bool isUltra = (e->species == BB2_SPECIES_NECROZMA && e->item == BB2_ITEM_ULTRANECROZIUM);
    if (!isUltra && !bb2_mega_player_has_keystone(mainModule)) return;

    sUiActive = true;
    sUiMonId = monId;
    sUiIsUltra = isUltra;
    sUiIsRotation = (BattleSetup_GetBattleStyle(mainModule) == BTL_STYLE_ROTATION);
    sUiAnimStep = ((sMegaArmedMask & (1u << monId)) != 0u) ? 16 : 0;
    sUiLastPalStep = -1;
}

void bb2_mega_on_move_select_poll(BOOL screenIdle) {
    if (!sUiActive || sUiMonId >= 24) return;

    if (sUiWin == NULL) {
        if (!screenIdle) return;
        bb2_mega_create_button_window();
        if (sUiWin == NULL) return;
    }

    bool toggle = false;
    if ((GCTX_HIDGetPressedKeys() & PAD_BUTTON_START) != 0u) {
        toggle = true;
    } else {
        u32 tx = 0, ty = 0;
        if (GFL_HIDGetTouchPressedPoint(&tx, &ty)) {
            if (sUiIsRotation) {
                if (tx >= 145u && tx <= 174u && ty >= 145u && ty <= 174u) {
                    toggle = true;
                }
            } else {
                if (tx <= 79u && ty >= 146u && ty <= 189u) {
                    toggle = true;
                }
            }
        }
    }

    if (toggle) {
        sMegaArmedMask ^= (1u << sUiMonId);
        bool armed = (sMegaArmedMask & (1u << sUiMonId)) != 0u;
        GFL_SoundSEPlay(armed ? SEQ_SE_DECIDE1 : SEQ_SE_CANCEL1);
    }

    int target = ((sMegaArmedMask & (1u << sUiMonId)) != 0u) ? 16 : 0;
    if (sUiAnimStep < target) {
        sUiAnimStep++;
    } else if (sUiAnimStep > target) {
        sUiAnimStep--;
    }
    bb2_mega_upload_palette(sUiAnimStep);
}

void bb2_mega_on_move_select_end(BOOL cancelled) {
    if (sUiActive || sUiWin != NULL) {
        if (cancelled && sUiMonId < 24) {
            sMegaArmedMask &= ~(1u << sUiMonId);
        }
        bb2_mega_destroy_button_window();
        sUiActive = false;
        sUiMonId = 0xFFu;
        sUiIsRotation = false;
    }
}

/* ============================================================================
 * 4. In-Battle Form Transformation & Server Execution
 * ============================================================================ */

static void bb2_mega_swap_mon_move(BattleMon *mon, u16 fromMove, u16 toMove) {
    if (!mon || fromMove == 0u || toMove == 0u) return;
    u8 cnt = mon->moveCount;
    if (cnt > 4) cnt = 4;
    for (u8 i = 0; i < cnt; i++) {
        if (mon->moves[i].surface.id == fromMove) {
            mon->moves[i].surface.id = toMove;
        }
        if (mon->moves[i].truth.id == fromMove) {
            mon->moves[i].truth.id = toMove;
        }
    }
}

static void bb2_mega_apply_transform(BattleServerFlow *flow, BattleMon *mon, const Bb2MegaEntry *e, bool isMegaMsg) {
    if (!flow || !mon || !e) return;
    u8 monId = GetMonID(mon);
    if (monId >= 24) return;
    if (mon->form == e->dstForm) return;

    u8 oldForm = mon->form;
    u16 oldAbil = (u16)GetBattleMonStat(mon, BATTLEMON_ABILITY);
    u16 heldItem = GetBattleMonHeldItem(mon);

    /* 1. Pre-transform message */
    if (isMegaMsg && heldItem != 0u && e->species != BB2_SPECIES_NECROZMA) {
        BattleServerCommandQueue_PutMessage(flow->queue, SC_MESSAGE_SET, BB2_MSG_MEGA_REACTING,
                                            monId, heldItem, SC_MESSAGE_ARG_END);
    }

    /* 2. Remove old ability handlers before switching form/ability */
    AbilityEvent_RemoveItem(mon);

    /* 3. Record active state for switch-out preservation & battle-end reversion */
    sMegaActiveMask |= (1u << monId);
    sMegaBaseForm[monId] = oldForm;
    sMegaDstForm[monId] = e->dstForm;
    sMegaBaseAbility[monId] = oldAbil;
    sMegaDstAbility[monId] = e->ability;
    sMegaDstWeight[monId] = e->weight;
    sMegaMoveFrom[monId] = e->moveFrom;
    sMegaMoveTo[monId] = e->moveTo;

    /* 4. Apply form change (updates stats/types/form), ability, weight, and signature move swap */
    bb2_change_form_wrapped(mon, e->dstForm, FALSE);
    if (e->ability != 0u) {
        ChangeAbility(mon, e->ability);
    }
    if (e->weight != 0u) {
        SetWeight(mon, e->weight);
    }
    if (e->moveFrom != 0u && e->moveTo != 0u) {
        bb2_mega_swap_mon_move(mon, e->moveFrom, e->moveTo);
    }

    /* 5. Queue Mega Evolution animation + form change + completion message.
     *    On 3DS, Mega Evolutions (isMegaMsg) run the full PC-port layered
     *    cutscene inside SC_CHANGE_FORM; Primal/Crowned keep the quick burst. */
#ifdef __3DS__
    if (isMegaMsg) {
        sMegaPendingAnimMask |= (1u << monId);
    } else {
        if (heldItem != 0u) {
            BattleServerCommandQueue_Put(flow->queue, SC_USE_HELD_ITEM, monId);
        }
        BattleServerCommandQueue_Put(flow->queue, SC_STAT_UP_EFFECT, monId, 0, 1);
    }
#else
    if (heldItem != 0u) {
        BattleServerCommandQueue_Put(flow->queue, SC_USE_HELD_ITEM, monId);
    }
    BattleServerCommandQueue_Put(flow->queue, SC_STAT_UP_EFFECT, monId, 0, 1);
#endif
    BattleServerCommandQueue_Put(flow->queue, SC_CHANGE_FORM, monId, e->dstForm);
    BattleServerCommandQueue_PutMessage(flow->queue, SC_MESSAGE_SET,
                                        isMegaMsg ? BB2_MSG_MEGA_EVOLVED : BB2_MSG_TRANSFORMED,
                                        monId, SC_MESSAGE_ARG_END);

    /* 6. Register seen Mega/Primal/Ultra form in Mega Pokédex */
    if (mon->core.src != NULL) {
        bool isShiny = PokemonParty_IsRare(mon->core.src) != FALSE;
        bb2_mega_dex_register_seen(mon->core.species, e->dstForm, isShiny);
    }

#ifdef __3DS__
    {
        NitroOtelAttr attrs[6];
        uint16_t nationalDex = bb2_rom_species_to_national_dex((uint16_t)mon->core.species);
        NitroOtel_AttrInt(&attrs[0], "game.battle.mon_id", (int64_t)monId);
        NitroOtel_AttrInt(&attrs[1], "game.pokemon.species", (int64_t)nationalDex);
        NitroOtel_AttrInt(&attrs[2], "game.pokemon.form_prev", (int64_t)oldForm);
        NitroOtel_AttrInt(&attrs[3], "game.pokemon.form", (int64_t)e->dstForm);
        NitroOtel_AttrInt(&attrs[4], "game.battle.ability_id", (int64_t)e->ability);
        NitroOtel_AttrInt(&attrs[5], "game.battle.item_id", (int64_t)heldItem);
        NitroPort_OtelLogAttrsF(NITRO_OTEL_SEV_INFO, "battle.mega", attrs, 6u,
                                "mega transform mon=%u species=%u form=%u->%u ability=%u item=%u",
                                (unsigned)monId, (unsigned)nationalDex, (unsigned)oldForm, (unsigned)e->dstForm,
                                (unsigned)e->ability, (unsigned)heldItem);
    }
#endif

    /* 7. Re-register new ability & fire switch-in trigger (Intimidate, Drought, Primordial Sea, etc.) */
    AbilityEvent_AddItem(mon);
    ServerEvent_AbilityMemberIn(flow, mon);
}

void bb2_mega_on_member_in(BattleServerFlow *flow, BattleMon *mon) {
    if (!flow || !mon) return;
    u8 monId = GetMonID(mon);
    if (monId >= 24) return;
    if ((sMegaActiveMask & (1u << monId)) != 0u) return;

    const Bb2MegaEntry *e = bb2_mega_find_entry(mon, true);
    if (e != NULL) {
        bb2_mega_apply_transform(flow, mon, e, false);
    }
}

void bb2_mega_process_turn_evolutions(BattleServerFlow *flow) {
    if (!flow) return;
    bool isTrainerBattle = (BattleSetup_GetBattleType(flow->mainModule) != BTL_TYPE_WILD);
    bool anyEvolved = false;

    for (u8 i = 0; i < flow->actionOrderCount && i < 6u; i++) {
        ActionOrderEntry *ao = &flow->actionOrder[i];
        if (ao->mon == NULL) continue;
        if (ao->action.bits.action != BATTLE_ACTION_FIGHT) continue;

        BattleMon *mon = ao->mon;
        if (IsFainted(mon) || TransformCheck(mon)) continue;
        u8 monId = GetMonID(mon);
        if (monId >= 24) continue;
        if ((sMegaActiveMask & (1u << monId)) != 0u) continue;

        u8 side = GetSideFromMonID(monId);
        if (side >= 2 || sMegaSideUsed[side] != 0) continue;

        bool shouldEvolve = false;
        if (side == 0) {
            shouldEvolve = (sMegaArmedMask & (1u << monId)) != 0u;
        } else if (isTrainerBattle) {
            /* AI Trainer automatically Mega Evolves its Mega Stone carrier once per battle */
            shouldEvolve = true;
        }
        if (!shouldEvolve) continue;

        const Bb2MegaEntry *e = bb2_mega_find_entry(mon, false);
        if (!e) continue;

        sMegaSideUsed[side] = 1;
        sMegaArmedMask &= ~(1u << monId);
        bool isUltra = (e->species == BB2_SPECIES_NECROZMA && e->item == BB2_ITEM_ULTRANECROZIUM);
        bb2_mega_apply_transform(flow, mon, e, !isUltra);
        anyEvolved = true;
    }

    sMegaArmedMask = 0;

    /* Gen 7+ dynamic Mega speed: refresh remaining fight action priorities by updated Speed */
    if (anyEvolved) {
        for (u8 i = 0; i < flow->actionOrderCount && i < 6u; i++) {
            ActionOrderEntry *a = &flow->actionOrder[i];
            if (a->done || a->mon == NULL || a->action.bits.action != BATTLE_ACTION_FIGHT) continue;
            for (u8 j = (u8)(i + 1u); j < flow->actionOrderCount && j < 6u; j++) {
                ActionOrderEntry *b = &flow->actionOrder[j];
                if (b->done || b->mon == NULL || b->action.bits.action != BATTLE_ACTION_FIGHT) continue;
                /* Preserve move priority (upper bits of key), re-order equal-priority fights by new Speed */
                if ((a->key & 0xFFC00000u) == (b->key & 0xFFC00000u)) {
                    u32 spdA = GetBattleMonStat(a->mon, BATTLEMON_SPEED);
                    u32 spdB = GetBattleMonStat(b->mon, BATTLEMON_SPEED);
                    if (spdB > spdA) {
                        ActionOrderEntry tmp = *a;
                        *a = *b;
                        *b = tmp;
                    }
                }
            }
        }
    }
}

/* ============================================================================
 * 5. Switch-Out Preservation & Faint / Battle-End Reversion
 * ============================================================================ */

BOOL bb2_mega_is_mon_mega(u8 monId) {
    if (monId >= 24u) return FALSE;
#ifdef __3DS__
    /* Do not reveal the Mega symbol on the HP gauge before the Mega cutscene finishes. */
    if ((sMegaPendingAnimMask & (1u << monId)) != 0u) return FALSE;
    if (sMegaAnim.active && sMegaAnim.monId == monId) return FALSE;
#endif
    return ((sMegaActiveMask & (1u << monId)) != 0u) ? TRUE : FALSE;
}

BOOL bb2_mega_get_active_form(u8 monId, u8 *outForm) {
    if (monId < 24 && (sMegaActiveMask & (1u << monId)) != 0u) {
        if (outForm) *outForm = sMegaDstForm[monId];
        return TRUE;
    }
    return FALSE;
}

void bb2_mega_on_switch_in_restore(BattleMon *mon) {
    if (!mon || mon->core.transformed) return;
    u8 id = mon->core.monId;
    if (id < 24 && (sMegaActiveMask & (1u << id)) != 0u) {
        mon->core.baseForm = sMegaBaseForm[id];
        if (sMegaDstAbility[id] != 0u) {
            ChangeAbility(mon, sMegaDstAbility[id]);
        }
        if (sMegaDstWeight[id] != 0u) {
            SetWeight(mon, sMegaDstWeight[id]);
        }
        if (sMegaMoveFrom[id] != 0u && sMegaMoveTo[id] != 0u) {
            bb2_mega_swap_mon_move(mon, sMegaMoveFrom[id], sMegaMoveTo[id]);
        }
    }
}

void bb2_mega_on_fainted_revert(BattleMon *mon) {
    if (!mon || mon->core.transformed) return;
    u8 id = mon->core.monId;
    if (id < 24 && (sMegaActiveMask & (1u << id)) != 0u) {
        if (sMegaMoveFrom[id] != 0u && sMegaMoveTo[id] != 0u) {
            bb2_mega_swap_mon_move(mon, sMegaMoveTo[id], sMegaMoveFrom[id]);
        }
        mon->core.baseForm = sMegaBaseForm[id];
        mon->form = sMegaBaseForm[id];
        if (mon->core.src != NULL) {
            PokemonParty_SetParam(mon->core.src, PKM_PARAM_FORM, sMegaBaseForm[id]);
        }
        sMegaActiveMask &= ~(1u << id);
    }
}

void bb2_mega_on_write_to_src_revert(BattleMon *mon) {
    if (!mon || mon->core.transformed) return;
    u8 id = mon->core.monId;
    if (id < 24 && (sMegaActiveMask & (1u << id)) != 0u) {
        if (sMegaMoveFrom[id] != 0u && sMegaMoveTo[id] != 0u) {
            bb2_mega_swap_mon_move(mon, sMegaMoveTo[id], sMegaMoveFrom[id]);
        }
        if (mon->core.src != NULL) {
            PokemonParty_SetParam(mon->core.src, PKM_PARAM_FORM, sMegaBaseForm[id]);
            if (sMegaBaseAbility[id] != 0u) {
                PokemonParty_SetParam(mon->core.src, PKM_PARAM_ABILITY, sMegaBaseAbility[id]);
            }
        }
        sMegaActiveMask &= ~(1u << id);
    }
}

/* ============================================================================
 * 6. Client-Side PC-Port Mega Evolution Cutscene Choreography (3DS)
 * ============================================================================ */

#ifdef __3DS__
static void bb2_mega_anim_compute_cam(const VecFx32 *monPos, u8 side, BOOL pulledBack,
                                      VecFx32 *outPos, VecFx32 *outTarget) {
    /* Frame the evolving Pokemon dead-center on the 400x240 top screen so it
     * sits directly inside the swirling vortex & cocoon and right beneath the
     * gleaming Rainbow Mega DNA Helix Crest. For player Megas (side 0), turn
     * the camera 180 degrees around to face the Pokemon from the front! */
    outTarget->x = monPos->x;
    outTarget->y = monPos->y + (pulledBack ? FX32_CONST(3.1) : FX32_CONST(2.5));
    outTarget->z = monPos->z;

    if (side == 0u) {
        outPos->x = monPos->x + (pulledBack ? FX32_CONST(1.9) : FX32_CONST(1.5));
        outPos->y = monPos->y + (pulledBack ? FX32_CONST(4.7) : FX32_CONST(3.7));
        outPos->z = monPos->z - (pulledBack ? FX32_CONST(16.4) : FX32_CONST(13.6));
    } else {
        outPos->x = monPos->x + (pulledBack ? FX32_CONST(1.9) : FX32_CONST(1.4));
        outPos->y = monPos->y + (pulledBack ? FX32_CONST(4.7) : FX32_CONST(3.7));
        outPos->z = monPos->z + (pulledBack ? FX32_CONST(16.4) : FX32_CONST(13.4));
    }
}

static void bb2_mega_orbit_cam(const VecFx32 *monPos,
                               const VecFx32 *fromPos, const VecFx32 *fromTgt,
                               const VecFx32 *toPos,   const VecFx32 *toTgt,
                               int step, int totalSteps, BOOL toFront,
                               VecFx32 *outPos, VecFx32 *outTgt) {
    if (step < 0) step = 0;
    if (step > totalSteps) step = totalSteps;
    /* Smoothstep ease-in-out in fx32: u^2 * (3 - 2u) */
    fx32 u = FX_Div(FX32_CONST(step), FX32_CONST(totalSteps));
    fx32 u2 = FX_Mul(u, u);
    fx32 s = FX_Mul(u2, FX32_CONST(3) - 2 * u);

    /* Lock look-at target rapidly onto monPos when orbiting to front (first 1/4 of
     * orbit) and keep it locked on monPos until the final 1/3 of the return orbit,
     * so the Pokemon stays centered on screen throughout the entire 180-degree arc. */
    fx32 uTgt;
    if (toFront) {
        int tgtSteps = totalSteps / 4;
        if (tgtSteps < 1) tgtSteps = 1;
        uTgt = (step >= tgtSteps) ? FX32_ONE : FX_Div(FX32_CONST(step), FX32_CONST(tgtSteps));
    } else {
        int hold = (totalSteps * 2) / 3;
        int span = totalSteps - hold;
        if (span < 1) span = 1;
        uTgt = (step <= hold) ? 0 : FX_Div(FX32_CONST(step - hold), FX32_CONST(span));
    }
    fx32 sTgt = FX_Mul(FX_Mul(uTgt, uTgt), FX32_CONST(3) - 2 * uTgt);

    fx32 fx0 = fromPos->x - monPos->x;
    fx32 fz0 = fromPos->z - monPos->z;
    fx32 fx1 = toPos->x - monPos->x;
    fx32 fz1 = toPos->z - monPos->z;

    /* Compute radii using 64-bit intermediate to avoid fx32 overflow */
    fx32 r0 = FX_Sqrt((fx32)(((s64)fx0 * fx0 + (s64)fz0 * fz0) >> FX32_SHIFT));
    fx32 r1 = FX_Sqrt((fx32)(((s64)fx1 * fx1 + (s64)fz1 * fz1) >> FX32_SHIFT));

    /* Azimuth in 0..65535 (0 = +Z behind player, 0x4000 = +X right, 0x8000 = -Z front) */
    s32 a0 = (s32)FX_Atan2Idx(fx0, fz0);
    s32 a1 = (s32)FX_Atan2Idx(fx1, fz1);
    s32 da = a1 - a0;
    if (toFront) {
        while (da < 0) da += 0x10000;
    } else {
        while (da > 0) da -= 0x10000;
    }

    fx32 r = r0 + FX_Mul(r1 - r0, s);
    int a = (int)((u16)(a0 + (s32)(((s64)da * s) >> FX32_SHIFT)));

    outPos->x = monPos->x + FX_Mul(FX_SinIdx(a), r);
    outPos->y = fromPos->y + FX_Mul(toPos->y - fromPos->y, s);
    outPos->z = monPos->z + FX_Mul(FX_CosIdx(a), r);

    outTgt->x = fromTgt->x + FX_Mul(toTgt->x - fromTgt->x, sTgt);
    outTgt->y = fromTgt->y + FX_Mul(toTgt->y - fromTgt->y, sTgt);
    outTgt->z = fromTgt->z + FX_Mul(toTgt->z - fromTgt->z, sTgt);
}

static void bb2_mega_load_front_sprite(BattleViewMultiCellSprite *mcss, BattleMon *mon,
                                       u8 viewPos, int overrideForm) {
    if (!mcss || !mon) return;
    PartyPkm *pkm = GetSrcData(mon);
    if (!pkm) return;

    u32 savedForm = 0;
    if (overrideForm >= 0) {
        savedForm = PokemonParty_GetParam(pkm, PKM_PARAM_FORM, NULL);
        PokemonParty_SetParam(pkm, PKM_PARAM_FORM, (u32)overrideForm);
    }
    MultiCellSpriteLoadInfo frontInfo;
    /* Odd pos tells SetupPokemonLoadInfo to load the front-facing animated sprite. */
    BattleViewMultiCellSprite_SetupPokemonLoadInfo(mcss, pkm, &frontInfo, (int)(viewPos | 1u));
    if (overrideForm >= 0) {
        PokemonParty_SetParam(pkm, PKM_PARAM_FORM, savedForm);
    }
    BattleViewMultiCellSprite_ReloadSprite(mcss, viewPos, &frontInfo);
    sMegaAnim.frontSwapped = TRUE;
}

static void bb2_mega_anim_finish(BattleViewMultiCellSprite *mcss, BattleViewCamera *cam,
                                 BattlePokemonCon *pokemonCon) {
    NitroPort_MegaAnimEnd();
    if (mcss != NULL) {
        if (sMegaAnim.frontSwapped && pokemonCon != NULL) {
            BattleMon *mon = GetPokemonParam(pokemonCon, sMegaAnim.monId);
            if (mon != NULL) {
                BattleViewEffect_ChangeSprite(GetSrcData(mon), sMegaAnim.viewPos);
            }
            sMegaAnim.frontSwapped = FALSE;
        }
        BattleViewMultiCellSprite_StartPaletteFade(mcss, sMegaAnim.viewPos, 0, 0, 0, 0x7FFFu);
        BattleViewMultiCellSprite_SetPosition(mcss, sMegaAnim.viewPos,
                                              sMegaAnim.monPos.x, sMegaAnim.monPos.y, sMegaAnim.monPos.z);
        {
            VecFx32 oneScale = { FX32_ONE, FX32_ONE, FX32_ONE };
            BattleViewMultiCellSprite_MoveScaleOffset(mcss, sMegaAnim.viewPos, BATTLE_VIEW_EFFTOOL_MOVE_STEP,
                                                      &oneScale, 1, 0, 1);
        }
        if (sMegaAnim.bystandersHidden) {
            BattleViewMultiCellSprite_RestoreVanish(mcss);
            sMegaAnim.bystandersHidden = FALSE;
        }
        BattleViewMultiCellSprite_SetVanish(mcss, sMegaAnim.viewPos, BATTLE_VIEW_MULTI_CELL_SPRITE_VANISH_SHOW);
    }
    if (cam != NULL) {
        BattleViewCamera_SetPositionTarget(cam, &sMegaAnim.savedCamPos, &sMegaAnim.savedCamTarget);
    }
    for (u32 p = 0; p < 8u; p++) {
        if ((sMegaAnim.gaugeMask & (1u << p)) != 0u) {
            BattleViewEffect_SetGaugeDrawEnable(TRUE, p);
        }
    }
    sMegaAnim.active = FALSE;
}
#endif

int bb2_mega_sc_change_form_step(BattleMainModule *mainModule, BattlePokemonCon *pokemonCon,
                                 BattleViewCore *viewCore, s32 *seq, u8 monId, u8 dstForm,
                                 BOOL chapterSkipping) {
#ifdef __3DS__
    if (monId >= 24u) return -1;

    if (*seq == 0) {
        if ((sMegaPendingAnimMask & (1u << monId)) == 0u) {
            return -1;
        }
        sMegaPendingAnimMask &= ~(1u << monId);

        /* Note: pokebw2's IsBattleSceneOff() returns non-zero when Battle Scene is ON. */
        if (chapterSkipping || !IsBattleSceneOff(mainModule)) {
            return -1;
        }
        if (!NitroPort_MegaAnimBegin()) {
            return -1;
        }

        u8 bpos = MonIDToBattlePosition(mainModule, pokemonCon, monId);
        u8 vpos = BattlePositionToViewPosition(mainModule, bpos);
        BattleViewMultiCellSprite *mcss = BattleViewEffect_GetMultiCellSprite();
        BattleViewCamera *cam = BattleViewEffect_GetCamera();
        if (!mcss || !cam) {
            NitroPort_MegaAnimEnd();
            return -1;
        }

        sMegaAnim.active = TRUE;
        sMegaAnim.frontSwapped = FALSE;
        sMegaAnim.bystandersHidden = FALSE;
        sMegaAnim.viewPos = vpos;
        sMegaAnim.monId = monId;
        sMegaAnim.dstForm = dstForm;
        sMegaAnim.side = GetSideFromMonID(monId);
        sMegaAnim.lingerParity = 0;
        sMegaAnim.frame = 0;
        sMegaAnim.gaugeMask = 0;

        BattleViewCamera_GetPositionTarget(cam, &sMegaAnim.savedCamPos, &sMegaAnim.savedCamTarget);
        BattleViewMultiCellSprite_GetDefaultPosition(mcss, &sMegaAnim.monPos, vpos);
        bb2_mega_anim_compute_cam(&sMegaAnim.monPos, sMegaAnim.side, FALSE,
                                  &sMegaAnim.frontClosePos, &sMegaAnim.frontCloseTgt);
        bb2_mega_anim_compute_cam(&sMegaAnim.monPos, sMegaAnim.side, TRUE,
                                  &sMegaAnim.frontPullPos, &sMegaAnim.frontPullTgt);

        /* Hide battle message box and HP gauges; bystander Pokemon stay visible
         * until the camera pans past them (t=24) so they never pop out on screen. */
        BattleViewCore_StartHideMessageWindow(viewCore);
        for (u32 p = 0; p < 8u; p++) {
            if (BattleViewEffect_CheckGaugeExist(p)) {
                sMegaAnim.gaugeMask |= (u16)(1u << p);
                BattleViewEffect_SetGaugeDrawEnable(FALSE, p);
            }
        }

        /* Opponent Pokemon already face the player: glide directly into close-up.
         * Player Pokemon orbit 180 degrees around the +X side across t=0..48. */
        if (sMegaAnim.side != 0u) {
            BattleViewCamera_MoveTo(cam, &sMegaAnim.frontClosePos, &sMegaAnim.frontCloseTgt, 26, 0, 10);
        }

        NitroPort_MegaAnimSetFrame(0);
        *seq = 100; /* Dedicated Mega cutscene sequence state */
        return 0;
    }

    if (*seq != 100 || !sMegaAnim.active) {
        return -1;
    }

    BattleViewMultiCellSprite *mcss = BattleViewEffect_GetMultiCellSprite();
    BattleViewCamera *cam = BattleViewEffect_GetCamera();
    int prev = sMegaAnim.frame;
    /* BattleClient runs at 60Hz: advance 1 curve frame per tick (authentic 1.0x
     * 6.9s pacing), and linger at half-speed across the peak Rainbow Mega DNA Helix
     * Crest showcase (t=276..312, +0.6s extra shimmer) before the shockwave! */
    int step = 1;
    if (prev >= 276 && prev < 312) {
        sMegaAnim.lingerParity ^= 1u;
        step = (sMegaAnim.lingerParity != 0u) ? 1 : 0;
    }
    int t = prev + step;
    sMegaAnim.frame = t;
    NitroPort_MegaAnimSetFrame(t);

    /* Player Pokemon: smoothly swing 3D camera around to face the Pokemon front-on */
    if (sMegaAnim.side == 0u && cam != NULL && t <= 48) {
        VecFx32 cPos, cTgt;
        bb2_mega_orbit_cam(&sMegaAnim.monPos,
                           &sMegaAnim.savedCamPos, &sMegaAnim.savedCamTarget,
                           &sMegaAnim.frontClosePos, &sMegaAnim.frontCloseTgt,
                           t, 48, TRUE, &cPos, &cTgt);
        BattleViewCamera_SetPositionTarget(cam, &cPos, &cTgt);
    }
    if (prev < 24 && t >= 24 && mcss != NULL) {
        /* Bystanders have now left the frame: hide them for the close-up hero shot. */
        if (!sMegaAnim.bystandersHidden) {
            BattleViewMultiCellSprite_SaveVanish(mcss);
            for (int p = 0; p < 8; p++) {
                if (p != (int)sMegaAnim.viewPos && BattleViewMultiCellSprite_Exists(mcss, p)) {
                    BattleViewMultiCellSprite_SetVanish(mcss, p, BATTLE_VIEW_MULTI_CELL_SPRITE_VANISH_HIDE);
                }
            }
            sMegaAnim.bystandersHidden = TRUE;
        }
        if (sMegaAnim.side == 0u) {
            /* Past the 90-degree flank: switch player sprite to its front-facing base form */
            BattleMon *mon = GetPokemonParam(pokemonCon, sMegaAnim.monId);
            bb2_mega_load_front_sprite(mcss, mon, sMegaAnim.viewPos, (int)sMegaBaseForm[sMegaAnim.monId]);
        }
    }

    /* Sound beats synced to visual keyframes */
    if (prev < 60 && t >= 60) {
        GFL_SoundSEPlay(SEQ_SE_SHINKA_W060C); /* Key Stone starburst */
    }
    if (prev < 100 && t >= 100) {
        GFL_SoundSEPlay(SEQ_SE_SHINKA_W062);  /* Swirling vortex & cocoon */
    }
    if (prev < 156 && t >= 156) {
        GFL_SoundSEPlay(SEQ_SE_SHINKA_W080);  /* Cocoon cracking swell */
    }
    if (prev < 192 && t >= 192) {
        GFL_SoundSEPlay(SEQ_SE_SHINKA_W025);  /* Cocoon shatter burst! */
    }
    if (prev < 260 && t >= 260) {
        GFL_SoundSEPlay(SEQ_SE_W465_01);      /* Rainbow DNA Helix Crest gleam! */
    }

    /* Pokemon sprite choreography (pure-white glow is driven frame-accurately on GPU
     * via mega_anim.bin's monWhite curve in port_gx3d_pica.c, with zero async lag). */
    if (mcss != NULL) {
        if (prev < 96 && t >= 96) {
            /* Smoothly shrink the glowing-white Pokemon dead-center into the swirling ball */
            VecFx32 shrinkScale = { FX32_CONST(0.14), FX32_CONST(0.14), FX32_ONE };
            VecFx32 ballCenter = sMegaAnim.monPos;
            ballCenter.x += (sMegaAnim.side == 0u) ? -FX32_CONST(0.70) : FX32_CONST(0.70);
            ballCenter.y += FX32_CONST(0.15);
            BattleViewMultiCellSprite_MoveScaleOffset(mcss, sMegaAnim.viewPos, BATTLE_VIEW_EFFTOOL_MOVE_STEP,
                                                      &shrinkScale, 20, 0, 1);
            BattleViewMultiCellSprite_MovePosition(mcss, sMegaAnim.viewPos, BATTLE_VIEW_EFFTOOL_MOVE_STEP,
                                                   &ballCenter, 20, 0, 1);
        }
        if (prev < 116 && t >= 116) {
            /* Fully shrunk inside the swirling purple/white Mega ball: hide & reset scale for shatter */
            VecFx32 oneScale = { FX32_ONE, FX32_ONE, FX32_ONE };
            BattleViewMultiCellSprite_SetVanish(mcss, sMegaAnim.viewPos, BATTLE_VIEW_MULTI_CELL_SPRITE_VANISH_HIDE);
            BattleViewMultiCellSprite_MoveScaleOffset(mcss, sMegaAnim.viewPos, BATTLE_VIEW_EFFTOOL_MOVE_STEP,
                                                      &oneScale, 1, 0, 1);
        }
        if (prev < 192 && t >= 192) {
            /* Exact shatter frame: swap form instantly & reveal immediately — GPU monWhite
             * is already 1.0 on frame 192 so the very first visible pixel is pure radiant white! */
            BattleMon *mon = GetPokemonParam(pokemonCon, sMegaAnim.monId);
            bb2_change_form_wrapped(mon, sMegaAnim.dstForm, FALSE);
            if (sMegaAnim.side == 0u) {
                /* Keep facing the front of the newly Mega Evolved player Pokemon! */
                BattleViewMultiCellSprite_ChangePokemon(mcss, sMegaAnim.viewPos, GetSrcData(mon));
                bb2_mega_load_front_sprite(mcss, mon, sMegaAnim.viewPos, -1);
            } else {
                BattleViewEffect_ChangeSprite(GetSrcData(mon), sMegaAnim.viewPos);
            }
            {
                VecFx32 oneScale = { FX32_ONE, FX32_ONE, FX32_ONE };
                BattleViewMultiCellSprite_MoveScaleOffset(mcss, sMegaAnim.viewPos, BATTLE_VIEW_EFFTOOL_MOVE_STEP,
                                                          &oneScale, 1, 0, 1);
            }
            BattleViewMultiCellSprite_SetPosition(mcss, sMegaAnim.viewPos,
                                                  sMegaAnim.monPos.x, sMegaAnim.monPos.y, sMegaAnim.monPos.z);
            BattleViewMultiCellSprite_SetVanish(mcss, sMegaAnim.viewPos, BATTLE_VIEW_MULTI_CELL_SPRITE_VANISH_SHOW);
            if (cam != NULL) {
                BattleViewCamera_MoveTo(cam, &sMegaAnim.frontPullPos, &sMegaAnim.frontPullTgt, 24, 0, 10);
                BattleViewCamera_Shake(cam, 0, FX32_CONST(0.35), 0, 3, 0, 4);
            }
        }
        if (prev < 216 && t >= 216) {
            /* Dramatic Mega Roar! */
            BattleViewMultiCellSprite_PlayCry(mcss, sMegaAnim.viewPos, 0, 127, 0, 0, 0);
        }
    }

    /* Return camera to standard battle view during the sweeping crimson/dark shockwave
     * (t=320..372) so the camera is already back on the -Z skybox side before it clears! */
    if (sMegaAnim.side == 0u) {
        if (cam != NULL && t >= 320 && t <= 372) {
            VecFx32 cPos, cTgt;
            bb2_mega_orbit_cam(&sMegaAnim.monPos,
                               &sMegaAnim.frontPullPos, &sMegaAnim.frontPullTgt,
                               &sMegaAnim.savedCamPos, &sMegaAnim.savedCamTarget,
                               t - 320, 52, FALSE, &cPos, &cTgt);
            BattleViewCamera_SetPositionTarget(cam, &cPos, &cTgt);
        }
        if (prev < 346 && t >= 346 && mcss != NULL) {
            /* Past the 90-degree return flank (while bystanders are still off-screen):
             * restore Mega form's back sprite and unhide bystanders so they glide back in smoothly! */
            if (sMegaAnim.frontSwapped) {
                BattleMon *mon = GetPokemonParam(pokemonCon, sMegaAnim.monId);
                BattleViewEffect_ChangeSprite(GetSrcData(mon), sMegaAnim.viewPos);
                sMegaAnim.frontSwapped = FALSE;
            }
            if (sMegaAnim.bystandersHidden) {
                BattleViewMultiCellSprite_RestoreVanish(mcss);
                BattleViewMultiCellSprite_SetVanish(mcss, sMegaAnim.viewPos, BATTLE_VIEW_MULTI_CELL_SPRITE_VANISH_SHOW);
                sMegaAnim.bystandersHidden = FALSE;
            }
        }
    } else if (prev < 328 && t >= 328 && cam != NULL) {
        if (sMegaAnim.bystandersHidden && mcss != NULL) {
            BattleViewMultiCellSprite_RestoreVanish(mcss);
            BattleViewMultiCellSprite_SetVanish(mcss, sMegaAnim.viewPos, BATTLE_VIEW_MULTI_CELL_SPRITE_VANISH_SHOW);
            sMegaAnim.bystandersHidden = FALSE;
        }
        BattleViewCamera_MoveTo(cam, &sMegaAnim.savedCamPos, &sMegaAnim.savedCamTarget, 26, 0, 10);
    }

    if (t >= 414) {
        bb2_mega_anim_finish(mcss, cam, pokemonCon);
        return 1;
    }
    return 0;
#else
    (void)mainModule; (void)pokemonCon; (void)viewCore; (void)seq;
    (void)monId; (void)dstForm; (void)chapterSkipping;
    return -1;
#endif
}
