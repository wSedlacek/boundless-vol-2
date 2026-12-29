#include "bb2_battle_info.h"
#include "bb2_battle.h"
#include "bb2_collection.h"
#include "bb2_mega.h"
#include "bb2_mega_pokedex.h"
#include "bb2_nuzlocke.h"
#include "bb2_ext_save.h"

extern int bb2_ai_is_sound_or_bulletproof_blocked(u32 moveId, u32 abil);

#include "types.h"
#include "battle/battle_main.h"
#include "battle/battle_field.h"
#include "constants/types.h"
#include "battle_ai_policy.h"
#include "gym_field_rules.h"
#include "battle/battle_pokemon_param.h"
#include "battle/server/server_calculation.h"
#include "battle/view/view_core.h"
#include "battle/view/view_input.h"
#include "constants/arc.h"
#include "constants/battle.h"
#include "constants/moves.h"
#include "constants/sound.h"
#include "constants/text_banks.h"
#include "gfl/archive/archive_arc_tool.h"
#include "gfl/graphics/graphics_bmp.h"
#include "gfl/graphics/graphics_cell_actor.h"
#include "gfl/input/input_key.h"
#include "gfl/input/input_touch_panel.h"
#include "gfl/text/text_message_data.h"
#include "gfl/text/text_string_buffer.h"
#include "move_effect/move_effect_battle_view_effect.h"
#include "pml/pml_item.h"
#include "pml/pml_move_tool.h"
#include "pml/pml_pokemon_party.h"
#include "system/save_data/save_data_bag.h"
#include "system/sound/sound_system.h"
#include "system/ui/ui_app_menu_common.h"
#include "system/ui/ui_info_window.h"
#include "system/ui/ui_palette_anim.h"

#include <string.h>

/* Thin helpers exposed from private battle translation units via compat patch */
extern BOOL BB2_BattleViewCore_IsTypeIconActive(BattleViewCore *core);
extern BattleMainModule *BB2_BattleViewCore_GetMainModule(BattleViewCore *core);
extern StringBuf *BB2_BattleViewCore_GetStringBuffer(BattleViewCore *core);

extern HeapID BB2_BattleViewGauge_GetHeapId(void *gauge);
extern BOOL BB2_BattleViewGauge_IsNormalMode(void *gauge);
extern BOOL BB2_BattleViewGauge_GetSlotInfo(void *gauge, int viewPos, CellActor **outNameActor);
extern void BB2_BattleViewGauge_GetNamePlacement(void *gauge, int viewPos, int *outNameLeftX, BOOL *outCaught);

extern int BB2_BattleServer_ComputeCatchPct(BattleMainModule *mm, u16 ballItem);

#define BB2_RGB555(r, g, b) \
    ((u16)((((u32)(r) >> 3) & 31u) | ((((u32)(g) >> 3) & 31u) << 5) | ((((u32)(b) >> 3) & 31u) << 10)))

/* ============================================================================
 * Compact 9x9 Rounded Type Icons with Crisp 1px Dark Rim & '/' Dual-Type Split
 * ============================================================================ */

/*
 * Dynamic 3-palette layout (48 RGB555 colors at CELL_ACTOR_VRAM_MAIN + 0x140):
 * Up to 6 active battle slots map to sub-slots (vp % 6) = 0..5, two slots per
 * 16-color palette (p = subSlot / 2, half = subSlot & 1):
 *   0       = transparent
 *   1       = dark Gen 5 outline & '/' diagonal seam (#14161E)
 *   2       = crisp white emblem (#FFFFFF)
 *   3       = soft cool highlight / anti-alias (#E0E8F4)
 *   4..9    = half 0: [hi1, main1, shade1, hi2, main2, shade2]
 *   10..15  = half 1: [hi1, main1, shade1, hi2, main2, shade2]
 * Supports all 18x18 dual-type combinations in one compact 9x9 sprite per
 * Pokémon, aligned dead-level 2px left of the Pokémon's name.
 */
static const u16 kTypeTriplets[18][3] = {
    /*  0: Normal   */ { BB2_RGB555(206, 210, 202), BB2_RGB555(162, 166, 156), BB2_RGB555(104, 108, 100) },
    /*  1: Fighting */ { BB2_RGB555(248, 122, 108), BB2_RGB555(214,  68,  56), BB2_RGB555(140,  34,  30) },
    /*  2: Flying   */ { BB2_RGB555(172, 206, 255), BB2_RGB555(122, 166, 240), BB2_RGB555( 70, 108, 184) },
    /*  3: Poison   */ { BB2_RGB555(212, 128, 240), BB2_RGB555(168,  76, 204), BB2_RGB555(108,  40, 140) },
    /*  4: Ground   */ { BB2_RGB555(248, 192, 114), BB2_RGB555(220, 146,  62), BB2_RGB555(146,  86,  32) },
    /*  5: Rock     */ { BB2_RGB555(224, 204, 142), BB2_RGB555(188, 164,  96), BB2_RGB555(124, 104,  52) },
    /*  6: Bug      */ { BB2_RGB555(192, 232,  92), BB2_RGB555(148, 196,  40), BB2_RGB555( 94, 134,  18) },
    /*  7: Ghost    */ { BB2_RGB555(156, 136, 224), BB2_RGB555(108,  88, 180), BB2_RGB555( 62,  48, 120) },
    /*  8: Steel    */ { BB2_RGB555(172, 204, 220), BB2_RGB555(122, 160, 178), BB2_RGB555( 72, 104, 122) },
    /*  9: Fire     */ { BB2_RGB555(255, 148,  92), BB2_RGB555(242,  96,  40), BB2_RGB555(174,  48,  16) },
    /* 10: Water    */ { BB2_RGB555(112, 192, 255), BB2_RGB555( 54, 148, 240), BB2_RGB555( 26,  94, 176) },
    /* 11: Grass    */ { BB2_RGB555(132, 228, 132), BB2_RGB555( 76, 190,  76), BB2_RGB555( 40, 126,  42) },
    /* 12: Electric */ { BB2_RGB555(255, 230,  96), BB2_RGB555(246, 198,  28), BB2_RGB555(182, 130,  10) },
    /* 13: Psychic  */ { BB2_RGB555(255, 140, 186), BB2_RGB555(244,  86, 142), BB2_RGB555(174,  42,  92) },
    /* 14: Ice      */ { BB2_RGB555(150, 238, 250), BB2_RGB555( 84, 210, 228), BB2_RGB555( 40, 146, 168) },
    /* 15: Dragon   */ { BB2_RGB555(142, 152, 252), BB2_RGB555( 90, 100, 228), BB2_RGB555( 48,  54, 162) },
    /* 16: Dark     */ { BB2_RGB555(132, 120, 162), BB2_RGB555( 84,  74, 108), BB2_RGB555( 44,  38,  64) },
    /* 17: Fairy    */ { BB2_RGB555(255, 184, 224), BB2_RGB555(242, 136, 198), BB2_RGB555(176,  76, 136) },
};

/* Crisp 5x5 Pokémon HOME-style white emblems for 9x9 badges:
 * '.' = background, 'W' = white(2), 'a' = soft highlight(3), 'd' = shade detail */
static const char kTypeEmblems5[18][5][6] = {
    /*  0: Normal   */ { ".WWW.", "W...W", "W.W.W", "W...W", ".WWW." },
    /*  1: Fighting */ { ".WdW.", "WWdWW", "W.WWW", ".WWWW", "..WW." },
    /*  2: Flying   */ { "..WWW", ".WWd.", "WWWWW", ".WWd.", "..a.." },
    /*  3: Poison   */ { ".WWW.", "WWWWW", "WdWdW", ".WWW.", "..W.." },
    /*  4: Ground   */ { "..W..", ".WWd.", "WWdWW", "WWWWW", ".WWW." },
    /*  5: Rock     */ { ".WWW.", "WWWdW", "WWdWW", ".dW.W", "...W." },
    /*  6: Bug      */ { "W...W", ".WWW.", "WWdWW", "WWdWW", ".WWW." },
    /*  7: Ghost    */ { ".WWW.", "WWWWW", "WdWdW", "WWWWW", "W.W.W" },
    /*  8: Steel    */ { ".WWW.", "WW.WW", "W...W", "WW.WW", ".WWW." },
    /*  9: Fire     */ { "..W..", ".WWW.", "WW.WW", "WWWWW", ".WWW." },
    /* 10: Water    */ { "..W..", ".WWW.", "WWWWW", "WW.WW", ".WWW." },
    /* 11: Grass    */ { "..WWW", ".WWWW", "WW.WW", "W.WW.", "W...." },
    /* 12: Electric */ { ".WWW.", "WWWW.", "..WW.", ".WW..", ".W..." },
    /* 13: Psychic  */ { ".aWa.", "W.W.W", "WWdWW", "W.W.W", ".aWa." },
    /* 14: Ice      */ { "..W..", "W.W.W", ".WdW.", "W.W.W", "..W.." },
    /* 15: Dragon   */ { "WW.W.", "WWWW.", ".aWW.", "WWWW.", ".WW.." },
    /* 16: Dark     */ { ".aWW.", "WWWa.", "WW...", "WWWa.", ".aWW." },
    /* 17: Fairy    */ { "..W..", ".WWW.", "WWWWW", ".WWW.", "..W.." },
};

static void tile_set_px4(uint8_t tileBuf[256], int x, int y, uint8_t color)
{
    if (x < 0 || x >= 32 || y < 0 || y >= 16) {
        return;
    }
    /* AppMenuCommon 32x16 OBJ layout: 4 tiles across (0x00, 0x20, 0x40, 0x60),
     * second row at 0x80, 0xA0, 0xC0, 0xE0. */
    int tileOff = (y >= 8 ? 0x80 : 0x00) + ((x >> 3) * 0x20);
    int lx = x & 7;
    int ly = y & 7;
    int byteOff = tileOff + ly * 4 + (lx >> 1);
    if (lx & 1) {
        tileBuf[byteOff] = (uint8_t)((tileBuf[byteOff] & 0x0Fu) | ((color & 0x0Fu) << 4));
    } else {
        tileBuf[byteOff] = (uint8_t)((tileBuf[byteOff] & 0xF0u) | (color & 0x0Fu));
    }
}

/* Crisp 9x9 Gen 6-style iridescent Mega Evolution DNA orb:
 * '.' = transparent, '1' = dark rim, 'C' = Mega Cyan (colorBase+0),
 * 'M' = Mega Magenta (colorBase+3), 'W' = white DNA helix (2), '3' = highlight (3) */
static const char kMegaDnaIcon9[9][10] = {
    "..11111..",
    ".1C333M1.",
    "1CWW1WWM1",
    "1CCW1WMM1",
    "1CCCWMMM1",
    "1CCW1WMM1",
    "1CWW1WWM1",
    ".1C333M1.",
    "..11111..",
};

static void draw_mega_dna_badge(uint8_t tileBuf[256], int ox, int oy, uint8_t colorBase)
{
    uint8_t cyan = colorBase;
    uint8_t mag  = (uint8_t)(colorBase + 3u);
    for (int y = 0; y < 9; y++) {
        for (int x = 0; x < 9; x++) {
            char ch = kMegaDnaIcon9[y][x];
            if (ch == '.') continue;
            uint8_t col = 1u;
            if (ch == 'C') col = cyan;
            else if (ch == 'M') col = mag;
            else if (ch == 'W') col = 2u;
            else if (ch == '3') col = 3u;
            tile_set_px4(tileBuf, ox + x, oy + y, col);
        }
    }
}

static void build_slash_type_icon_tiles(uint8_t tileBuf[256], uint32_t t1, uint32_t t2, uint8_t colorBase, BOOL isMega)
{
    memset(tileBuf, 0, 256);
    if (t1 > 17u) {
        return;
    }
    int ox = 0;
    if (isMega) {
        draw_mega_dna_badge(tileBuf, 0, 0, colorBase);
        ox = 10;
    }
    BOOL isDual = (t2 <= 17u && t2 != t1);
    uint8_t main1 = (uint8_t)(colorBase + 1u);
    uint8_t shade1 = (uint8_t)(colorBase + 2u);
    uint8_t main2 = (uint8_t)(colorBase + 4u);
    uint8_t shade2 = (uint8_t)(colorBase + 5u);

    /* 9x9 true-rounded badge (2px corner chamfer) with 1px dark rim & '/' seam */
    for (int y = 0; y < 9; y++) {
        for (int x = 0; x < 9; x++) {
            int dx = (x < 8 - x) ? x : (8 - x);
            int dy = (y < 8 - y) ? y : (8 - y);
            if (dx + dy <= 1) {
                continue; /* smooth 2px rounded corner */
            }
            if (dx == 0 || dy == 0 || (dx == 1 && dy == 1)) {
                tile_set_px4(tileBuf, ox + x, y, 1u);
                continue;
            }
            uint8_t col;
            if (!isDual) {
                col = (y >= 7) ? shade1 : main1;
                int ex = x - 2;
                int ey = y - 2;
                if (ex >= 0 && ex < 5 && ey >= 0 && ey < 5) {
                    char ch = kTypeEmblems5[t1][ey][ex];
                    if (ch == 'W') {
                        col = 2u;
                    } else if (ch == 'a') {
                        col = 3u;
                    } else if (ch == 'd') {
                        col = shade1;
                    }
                }
            } else {
                int diag = x + y - 8; /* '/' diagonal from (7,1) to (1,7) */
                if (diag == 0) {
                    col = 1u; /* crisp 1px dark '/' separator */
                } else if (diag < 0) {
                    col = main1;
                    int ex = x - 1;
                    int ey = y - 1;
                    if (ex >= 0 && ex < 5 && ey >= 0 && ey < 5) {
                        char ch = kTypeEmblems5[t1][ey][ex];
                        if (ch == 'W') {
                            col = 2u;
                        } else if (ch == 'a') {
                            col = 3u;
                        } else if (ch == 'd') {
                            col = shade1;
                        }
                    }
                } else {
                    col = (y >= 7) ? shade2 : main2;
                    int ex = x - 3;
                    int ey = y - 3;
                    if (ex >= 0 && ex < 5 && ey >= 0 && ey < 5) {
                        char ch = kTypeEmblems5[t2][ey][ex];
                        if (ch == 'W') {
                            col = 2u;
                        } else if (ch == 'a') {
                            col = 3u;
                        } else if (ch == 'd') {
                            col = shade2;
                        }
                    }
                }
            }
            tile_set_px4(tileBuf, ox + x, y, col);
        }
    }
}

/* ============================================================================
 * Active BattleViewCore & Type Icon Overlay State
 * ============================================================================ */

typedef struct {
    void *gauge;
    CellActorUnit *unit;
    u32 pltt_res;
    u32 cell_anim_res;
    u32 char_res[8];
    CellActor *actors[8];
    uint8_t built[8];
    uint8_t types[8][2];
    uint8_t mega[8];
    u16 palBuf[48];
} Bb2TypeIconOverlay;

static BattleViewCore *sActiveViewCore = NULL;
static Bb2TypeIconOverlay sTypeOverlay;
static uint16_t sTargetMove = MOVE_NONE;

static void type_overlay_upload_pals(void)
{
    if (sTypeOverlay.pltt_res == 0u) {
        return;
    }
    NNSG2dPaletteData palData;
    memset(&palData, 0, sizeof(palData));
    palData.fmt = GX_TEXFMT_PLTT16;
    palData.bExtendedPlt = FALSE;
    palData.szByte = sizeof(sTypeOverlay.palBuf);
    palData.pRawData = (void *)sTypeOverlay.palBuf;
    CellActorSystem_ReplacePlttData(sTypeOverlay.pltt_res, &palData, 3);

    PaletteFade *pf = BattleViewEffect_GetPaletteFade();
    if (pf != NULL) {
        u32 vramAddr = CellActorSystem_GetPlttVramAddr(sTypeOverlay.pltt_res, FALSE);
        PaletteFade_LoadFromVRAM(pf, PALFADE_BUFFER_MAIN_OBJ, (u16)(vramAddr >> 1),
                                 sizeof(sTypeOverlay.palBuf));
    }
}

static void type_overlay_free_slot(int vp)
{
    if (sTypeOverlay.actors[vp] != NULL) {
        CellActor_Delete(sTypeOverlay.actors[vp]);
        sTypeOverlay.actors[vp] = NULL;
    }
    if (sTypeOverlay.char_res[vp] != 0u) {
        CellActorSystem_FreeChars(sTypeOverlay.char_res[vp]);
        sTypeOverlay.char_res[vp] = 0u;
    }
    sTypeOverlay.types[vp][0] = 0xFFu;
    sTypeOverlay.types[vp][1] = 0xFFu;
    sTypeOverlay.mega[vp] = 0u;
    sTypeOverlay.built[vp] = 0u;
}

static void type_overlay_free(void)
{
    if (sTypeOverlay.gauge == NULL) {
        return;
    }
    for (int vp = 0; vp < 8; vp++) {
        type_overlay_free_slot(vp);
    }
    if (sTypeOverlay.unit != NULL) {
        CellActorUnit_Delete(sTypeOverlay.unit);
        sTypeOverlay.unit = NULL;
    }
    if (sTypeOverlay.cell_anim_res != 0u) {
        CellActorSystem_FreeCellAnims(sTypeOverlay.cell_anim_res);
        sTypeOverlay.cell_anim_res = 0u;
    }
    if (sTypeOverlay.pltt_res != 0u) {
        CellActorSystem_FreePltt(sTypeOverlay.pltt_res);
        sTypeOverlay.pltt_res = 0u;
    }
    sTypeOverlay.gauge = NULL;
}

void bb2_battle_info_set_view_core(void *view_core)
{
    sActiveViewCore = (BattleViewCore *)view_core;
}

void bb2_battle_info_on_effect_exit(void)
{
    bb2_quick_throw_clear();
    type_overlay_free();
    sActiveViewCore = NULL;
    sTargetMove = MOVE_NONE;
}

void bb2_battle_info_set_target_move(uint16_t move)
{
    sTargetMove = move;
}

void bb2_battle_info_on_gauge_update(void *gauge)
{
    if (gauge == NULL || !bb2_col_is_battle_info() || sActiveViewCore == NULL ||
        !BB2_BattleViewGauge_IsNormalMode(gauge)) {
        type_overlay_free();
        return;
    }

    HeapID heapId = BB2_BattleViewGauge_GetHeapId(gauge);
    BOOL palDirty = FALSE;

    if (sTypeOverlay.gauge != gauge) {
        type_overlay_free();
        ArcTool *arc = GFL_ArcSystemCreateFileHandle(getUINarcIdx(), HEAPID_TAIL(heapId));
        if (arc == NULL) {
            return;
        }
        memset(sTypeOverlay.palBuf, 0, sizeof(sTypeOverlay.palBuf));
        for (int p = 0; p < 3; p++) {
            sTypeOverlay.palBuf[p * 16 + 0] = 0x0000;
            sTypeOverlay.palBuf[p * 16 + 1] = BB2_RGB555(20, 22, 30);
            sTypeOverlay.palBuf[p * 16 + 2] = BB2_RGB555(255, 255, 255);
            sTypeOverlay.palBuf[p * 16 + 3] = BB2_RGB555(224, 232, 244);
        }
        /* Rows 13..15 (0x1A0..0x1FF) are completely unused in normal battles
         * (rows 10..12 at 0x140..0x180 are used by BattleViewCellActor move
         * effect actors, and row 13 at 0x1A0 is Pokestar Studios film mode
         * only, which IsNormalMode excludes). */
        sTypeOverlay.pltt_res = CellActorSystem_LoadPlttRange(
            arc, AppMenuCommon_GetTypeIconPaletteFile(), CELL_ACTOR_VRAM_MAIN, 0x1A0, 0, 3, heapId);
        type_overlay_upload_pals();
        sTypeOverlay.cell_anim_res = CellActorSystem_LoadCellAnims(
            arc, AppMenuCommon_GetTypeIconCellFile(1), AppMenuCommon_GetTypeIconAnimFile(1), heapId);
        GFL_ArcToolFree(arc);
        sTypeOverlay.unit = CellActorUnit_Create(8, 0, heapId);
        sTypeOverlay.gauge = gauge;
        for (int i = 0; i < 8; i++) {
            sTypeOverlay.types[i][0] = 0xFFu;
            sTypeOverlay.types[i][1] = 0xFFu;
        }
    }

    for (int vp = 0; vp < 8; vp++) {
        CellActor *nameActor = NULL;
        if (!BB2_BattleViewGauge_GetSlotInfo(gauge, vp, &nameActor) || nameActor == NULL) {
            if (sTypeOverlay.built[vp]) {
                type_overlay_free_slot(vp);
            }
            continue;
        }

        BattleMon *mon = BattleViewCore_GetMonAtViewPosition(sActiveViewCore, (u32)vp);
        uint8_t curT[2] = { 18u, 18u };
        uint8_t curMega = 0u;
        if (mon != NULL) {
            if (bb2_mega_is_mon_mega(GetMonID(mon))) {
                curMega = 1u;
            }
            if (mon->form > 0u) {
                const PartyPkm *src = GetSrcData(mon);
                bool is_shiny = (src != NULL) && (PokemonParty_IsRare((PartyPkm *)src) != FALSE);
                bb2_mega_dex_register_seen(mon->core.species, mon->form, is_shiny);
            }
            PokemonTypePair tp = GetPokemonType(mon);
            uint32_t t0 = PokemonTypePair_GetType1(tp);
            uint32_t t1 = PokemonTypePair_GetType2(tp);
            if (t0 == t1) {
                t1 = 18u;
            }
            if (t0 > 17u) {
                t0 = t1;
                t1 = 18u;
            }
            curT[0] = (uint8_t)(t0 <= 17u ? t0 : 18u);
            curT[1] = (uint8_t)(t1 <= 17u ? t1 : 18u);
        }

        int subSlot = vp % 6;
        int palIdx = subSlot >> 1;
        uint8_t colorBase = (uint8_t)((subSlot & 1) ? 10u : 4u);

        if (!sTypeOverlay.built[vp] || sTypeOverlay.types[vp][0] != curT[0] ||
            sTypeOverlay.types[vp][1] != curT[1] || sTypeOverlay.mega[vp] != curMega) {
            if (sTypeOverlay.built[vp]) {
                type_overlay_free_slot(vp);
            }
            sTypeOverlay.built[vp] = 1u;
            sTypeOverlay.types[vp][0] = curT[0];
            sTypeOverlay.types[vp][1] = curT[1];
            sTypeOverlay.mega[vp] = curMega;

            if (curT[0] <= 17u) {
                uint32_t t0 = curT[0];
                uint32_t t1 = (curT[1] <= 17u) ? curT[1] : t0;
                u16 *slotPal = &sTypeOverlay.palBuf[palIdx * 16 + colorBase];
                slotPal[0] = BB2_RGB555( 56, 224, 255); /* Mega Cyan */
                slotPal[1] = kTypeTriplets[t0][1];
                slotPal[2] = kTypeTriplets[t0][2];
                slotPal[3] = BB2_RGB555(255,  80, 210); /* Mega Magenta */
                slotPal[4] = kTypeTriplets[t1][1];
                slotPal[5] = kTypeTriplets[t1][2];
                palDirty = TRUE;

                uint8_t tileBuf[256];
                build_slash_type_icon_tiles(tileBuf, curT[0], curT[1], colorBase, curMega != 0u);

                u32 ch = CellActorSystem_AllocChars(256, CELL_ACTOR_VRAM_MAIN, heapId);
                CellActorSystem_WriteCharData(ch, tileBuf, 256, 0, CELL_ACTOR_VRAM_MAIN);
                sTypeOverlay.char_res[vp] = ch;

                CellActorSetup setup;
                memset(&setup, 0, sizeof(setup));
                setup.bgPriority = 1;
                sTypeOverlay.actors[vp] = CellActor_Create(
                    sTypeOverlay.unit, ch, sTypeOverlay.pltt_res, sTypeOverlay.cell_anim_res,
                    &setup, CELL_ACTOR_SURFACE_MAIN, heapId);
                if (sTypeOverlay.actors[vp] != NULL) {
                    CellActor_SetPalette(sTypeOverlay.actors[vp], (u32)palIdx, CELL_ACTOR_PALETTE_REPLACE);
                    CellActor_SetDrawAnim(sTypeOverlay.actors[vp], FALSE);
                }
            }
        }

        if (sTypeOverlay.actors[vp] != NULL) {
            BOOL visible = CellActor_IsVisible(nameActor);
            int nameLeftX = (vp & 1) ? -32 : -48;
            BOOL caught = FALSE;
            BB2_BattleViewGauge_GetNamePlacement(gauge, vp, &nameLeftX, &caught);

            /* Place 9x9 icon 2px left of the Pokémon's first letter, vertically centered
             * on the 7px uppercase name text (icon bright interior namePos.y - 8 .. -2,
             * 1px dark rim namePos.y - 9 .. -1, leaving 1px clear gap above the HP bar).
             * AppMenuCommon TypeIcon cell (0x3c) has OAM origin (-16, -8), so
             * actorPos = (iconLeft + 16, iconTop + 8).
             * For caught wild foes, the native Pokéball tile sits at -56..-49 and
             * BattleViewGauge_DrawName shifts the name to -36 (xText=12), so placing
             * the type icon at -47..-39 yields [Ball] [Type] Name with zero gauge shift. */
            int iconLeftOff = caught ? -47 : (nameLeftX - 11);
            if (sTypeOverlay.mega[vp]) {
                iconLeftOff -= 10;
            }
            CellActorPosition pos;
            CellActor_GetSurfacePosition(nameActor, &pos, CELL_ACTOR_SURFACE_MAIN);
            pos.x += iconLeftOff + 16;
            pos.y += -9 + 8;

            CellActor_SetVisible(sTypeOverlay.actors[vp], visible);
            CellActor_SetSurfacePosition(sTypeOverlay.actors[vp], &pos, CELL_ACTOR_SURFACE_MAIN);
        }
    }

    if (palDirty) {
        type_overlay_upload_pals();
    }
}

/* ============================================================================
 * Polished Rounded Gen 5 Move Effectiveness Pills (BattleViewInput_SetScreen)
 * ============================================================================ */

/*
 * Loaded into unused Palette 13 slots 11..15 of PALFADE_BUFFER_SUB_BG (0xD0+11):
 *   11 = Deep Gen 5 charcoal border & text shadow (#161A24)
 *   12 = Vibrant Gen 5 emerald fill for 2x (#20A860)
 *   13 = Warm Gen 5 coral-crimson fill for 1/2 (#D03444)
 *   14 = Sleek Gen 5 metallic slate fill for 0x (#545C6C)
 *   15 = Radiant Gen 5 gold fill for 4x (#E2A618)
 */
static const u16 kEffPalSlots11To15[5] = {
    BB2_RGB555( 24,  24,  24), /* 11: dark border & shadow (matches native status bar) */
    BB2_RGB555( 32, 168,  96), /* 12: emerald 2x fill */
    BB2_RGB555(208,  52,  68), /* 13: coral-crimson 1/2 fill */
    BB2_RGB555( 84,  92, 108), /* 14: slate 0x fill */
    BB2_RGB555(226, 166,  24), /* 15: radiant gold 4x fill */
};

enum {
    EFF_G_UP = 0,
    EFF_G_DN,
    EFF_G_NO,
    EFF_G_X,
    EFF_G_0,
    EFF_G_1,
    EFF_G_2,
    EFF_G_3,
    EFF_G_4,
    EFF_G_5,
    EFF_G_6,
    EFF_G_7,
    EFF_G_8,
    EFF_G_9,
    EFF_G_SLASH,
    EFF_G_PCT,
    EFF_G_BALL,
    EFF_G_COUNT,
};

/* Crisp 5px-tall bold proportional glyphs (MSB-aligned in low `width` bits) */
static const uint8_t kEffGlyphRows[EFF_G_COUNT][5] = {
    { 0x00, 0x04, 0x0E, 0x1F, 0x00 }, /* up triangle (w=5) */
    { 0x00, 0x1F, 0x0E, 0x04, 0x00 }, /* down triangle (w=5) */
    { 0x11, 0x0A, 0x04, 0x0A, 0x11 }, /* X cross (w=5) */
    { 0x00, 0x05, 0x02, 0x05, 0x00 }, /* 'x' (w=3) */
    { 0x06, 0x09, 0x09, 0x09, 0x06 }, /* '0' (w=4) */
    { 0x02, 0x06, 0x02, 0x02, 0x07 }, /* '1' (w=3) */
    { 0x0E, 0x01, 0x06, 0x08, 0x0F }, /* '2' (w=4) */
    { 0x0E, 0x01, 0x06, 0x01, 0x0E }, /* '3' (w=4) */
    { 0x09, 0x09, 0x0F, 0x01, 0x01 }, /* '4' (w=4) */
    { 0x0F, 0x08, 0x0E, 0x01, 0x0E }, /* '5' (w=4) */
    { 0x06, 0x08, 0x0E, 0x09, 0x06 }, /* '6' (w=4) */
    { 0x0F, 0x01, 0x02, 0x04, 0x04 }, /* '7' (w=4) */
    { 0x06, 0x09, 0x06, 0x09, 0x06 }, /* '8' (w=4) */
    { 0x06, 0x09, 0x07, 0x01, 0x06 }, /* '9' (w=4) */
    { 0x01, 0x01, 0x02, 0x04, 0x04 }, /* '/' (w=3) */
    { 0x19, 0x1A, 0x04, 0x0B, 0x13 }, /* '%' (w=5) */
    { 0x0E, 0x1F, 0x1B, 0x1F, 0x0E }, /* Poke Ball emblem (w=5) */
};
static const uint8_t kEffGlyphW[EFF_G_COUNT] = {
    5, 5, 5, 3,
    4, 3, 4, 4, 4, 4, 4, 4, 4, 4,
    3, 5, 5,
};

static void eff_draw_glyph(GFLBitmap *bmp, int x, int y, uint8_t g, uint8_t color)
{
    if (bmp == NULL || g >= EFF_G_COUNT) {
        return;
    }
    uint8_t w = kEffGlyphW[g];
    for (int row = 0; row < 5; row++) {
        uint8_t bits = kEffGlyphRows[g][row];
        for (int col = 0; col < (int)w; col++) {
            if ((bits >> (w - 1u - (uint8_t)col)) & 1u) {
                GFL_BitmapFillArea(bmp, (u16)(x + col), (u16)(y + row), 1, 1, color);
            }
        }
    }
}

static void eff_draw_capsule_ex(GFLBitmap *bmp, int x0, int y0, int w, int h,
                                uint8_t fillCol, uint8_t hiCol, uint8_t shadeCol,
                                uint8_t borderCol, uint8_t textCol,
                                const uint8_t *tokens, int tokenCount)
{
    /* Rounded Gen 5 capsule pill (2px corners cut smoothly, 1px dark rim, glossy top bevel) */
    for (int y = 0; y < h; y++) {
        int dy = (y < h - 1 - y) ? y : (h - 1 - y);
        int cut = (dy == 0) ? 2 : (dy == 1 ? 1 : 0);
        if (h <= 8 && dy == 1) {
            cut = 0;
        }
        int lx = x0 + cut;
        int rx = x0 + w - 1 - cut;
        if (lx > rx) {
            continue;
        }
        if (y == 0 || y == h - 1) {
            GFL_BitmapFillArea(bmp, (u16)lx, (u16)(y0 + y), (u16)(rx - lx + 1), 1, borderCol);
        } else {
            uint8_t body = fillCol;
            if (y == 1) {
                body = hiCol;
            } else if (y == h - 2) {
                body = shadeCol;
            }
            GFL_BitmapFillArea(bmp, (u16)lx, (u16)(y0 + y), 1, 1, borderCol);
            GFL_BitmapFillArea(bmp, (u16)rx, (u16)(y0 + y), 1, 1, borderCol);
            if (dy == 1 && cut == 1) {
                GFL_BitmapFillArea(bmp, (u16)(lx + 1), (u16)(y0 + y), 1, 1, borderCol);
                GFL_BitmapFillArea(bmp, (u16)(rx - 1), (u16)(y0 + y), 1, 1, borderCol);
                if (rx - lx - 3 > 0) {
                    GFL_BitmapFillArea(bmp, (u16)(lx + 2), (u16)(y0 + y), (u16)(rx - lx - 3), 1, body);
                }
            } else if (rx - lx - 1 > 0) {
                GFL_BitmapFillArea(bmp, (u16)(lx + 1), (u16)(y0 + y), (u16)(rx - lx - 1), 1, body);
            }
        }
    }

    int totalW = 0;
    for (int i = 0; i < tokenCount; i++) {
        totalW += kEffGlyphW[tokens[i]];
        if (i + 1 < tokenCount) {
            totalW += (tokens[i] == EFF_G_BALL) ? 2 : 1;
        }
    }
    int curX = x0 + (w - totalW) / 2;
    int curY = y0 + (h - 5) / 2;

    /* Crisp 1px vertical drop-shadow */
    int tx = curX;
    for (int i = 0; i < tokenCount; i++) {
        eff_draw_glyph(bmp, tx, curY + 1, tokens[i], borderCol);
        tx += kEffGlyphW[tokens[i]] + ((tokens[i] == EFF_G_BALL) ? 2 : 1);
    }
    /* Crisp foreground */
    tx = curX;
    for (int i = 0; i < tokenCount; i++) {
        eff_draw_glyph(bmp, tx, curY, tokens[i], textCol);
        tx += kEffGlyphW[tokens[i]] + ((tokens[i] == EFF_G_BALL) ? 2 : 1);
    }
}

static void eff_draw_capsule(GFLBitmap *bmp, int x0, int y0, int w, int h,
                             uint8_t fillCol, uint8_t hiCol, uint8_t shadeCol, uint8_t borderCol,
                             const uint8_t *tokens, int tokenCount)
{
    eff_draw_capsule_ex(bmp, x0, y0, w, h, fillCol, hiCol, shadeCol, borderCol, 1u, tokens, tokenCount);
}

static void eff_load_palette(void)
{
    PaletteFade *pf = BattleViewEffect_GetPaletteFade();
    if (pf != NULL) {
        PaletteFade_LoadData(pf, kEffPalSlots11To15, PALFADE_BUFFER_SUB_BG, 0xD0 + 11,
                             sizeof(kEffPalSlots11To15));
    }
}

static bool eff_resolve_pill(s32 eff, const uint8_t **outToks, int *outTokCount,
                             uint8_t *outFill, uint8_t *outHi, uint8_t *outShade, int *outW)
{
    static const uint8_t kTImmune[]  = { EFF_G_NO, EFF_G_0, EFF_G_X };
    static const uint8_t kTQuarter[] = { EFF_G_DN, EFF_G_1, EFF_G_SLASH, EFF_G_4 };
    static const uint8_t kTHalf[]    = { EFF_G_DN, EFF_G_1, EFF_G_SLASH, EFF_G_2 };
    static const uint8_t kTDouble[]  = { EFF_G_UP, EFF_G_2, EFF_G_X };
    static const uint8_t kTQuad[]    = { EFF_G_UP, EFF_G_4, EFF_G_X };

    switch (eff) {
    case 0: /* Immune (0x) */
        *outFill = 14u; *outHi = 2u;  *outShade = 11u;
        *outToks = kTImmune;  *outTokCount = 3; *outW = 22;
        return true;
    case 1: /* 1/4x */
        *outFill = 8u;  *outHi = 13u; *outShade = 11u;
        *outToks = kTQuarter; *outTokCount = 4; *outW = 25;
        return true;
    case 2: /* 1/2x */
        *outFill = 13u; *outHi = 7u;  *outShade = 8u;
        *outToks = kTHalf;    *outTokCount = 4; *outW = 25;
        return true;
    case 4: /* 2x */
        *outFill = 12u; *outHi = 9u;  *outShade = 10u;
        *outToks = kTDouble;  *outTokCount = 3; *outW = 22;
        return true;
    case 5: /* 4x */
        *outFill = 15u; *outHi = 3u;  *outShade = 4u;
        *outToks = kTQuad;    *outTokCount = 3; *outW = 22;
        return true;
    default:
        return false;
    }
}

static u32 eff_single_type(u32 moveType, u16 moveId, u32 defType, u32 aab, u32 defItem)
{
    if (moveId == 573u /* Freeze-Dry */ && defType == 10u /* Water */) return TYPE_EFFECTIVENESS_DOUBLE;
    if (moveId == 614u /* Thousand Arrows */ && defType == 2u /* Flying */) return TYPE_EFFECTIVENESS_NORMAL;
    if (moveType == 4u /* Ground */ && defType == 2u /* Flying */ && defItem == 278u /* Iron Ball */) {
        return TYPE_EFFECTIVENESS_NORMAL;
    }
    if ((aab == 113u /* Scrappy */ || aab == 299u /* Mind's Eye */) &&
        (moveType == 0u || moveType == 1u) && defType == 7u /* Ghost */) {
        return TYPE_EFFECTIVENESS_NORMAL;
    }
    u32 e = (u32)GetTypeEffectiveness((u8)moveType, (u8)defType);
    if (e == 0u && defItem == 543u /* Ring Target */) return TYPE_EFFECTIVENESS_NORMAL;
    return e;
}

static s32 eff_apply_immunity(BattleMon *mon, u16 moveId, u32 moveType, s32 eff)
{
    static const uint16_t kAbImm[12] = {
        ( 4u << 10) |  26u, /* Levitate */
        ( 4u << 10) | 297u, /* Earth Eater */
        ( 4u << 10) | 312u, /* Eelevate (Mega Eelektross) */
        ( 9u << 10) |  18u, /* Flash Fire */
        ( 9u << 10) | 273u, /* Well-Baked Body */
        (10u << 10) |  11u, /* Water Absorb */
        (10u << 10) |  87u, /* Dry Skin */
        (10u << 10) | 114u, /* Storm Drain */
        (11u << 10) | 157u, /* Sap Sipper */
        (12u << 10) |  10u, /* Volt Absorb */
        (12u << 10) |  31u, /* Lightningrod */
        (12u << 10) |  78u, /* Motor Drive */
    };
    BattleMon *atk = bb2_get_current_move_input_mon();
    u32 aab = (atk != NULL) ? GetBattleMonStat(atk, BATTLEMON_EFFECTIVE_ABILITY) : 0u;
    u32 defItem = GetBattleMonHeldItem(mon);
    if (moveType == TYPE_GROUND && IsFieldEffectActive(2)) defItem = 278u;

    if (moveId == 573u /* Freeze-Dry */ || moveId == 614u /* Thousand Arrows */ ||
        moveId == 560u /* Flying Press */ || defItem == 543u /* Ring Target */ ||
        defItem == 278u /* Iron Ball */ || aab == 113u || aab == 299u) {
        PokemonTypePair tp = GetPokemonType(mon);
        u32 t1 = PokemonTypePair_GetType1(tp);
        u32 t2 = PokemonTypePair_GetType2(tp);
        u32 e1 = eff_single_type(moveType, moveId, t1, aab, defItem);
        u32 e2 = PokemonTypePair_IsMonotype(tp) ? TYPE_EFFECTIVENESS_NORMAL : eff_single_type(moveType, moveId, t2, aab, defItem);
        eff = (s32)GetTypeEffectivenessMultiplier(e1, e2);
        if (moveId == 560u /* Flying Press: Fighting + Flying */ && eff > 0) {
            u32 f1 = eff_single_type(2u, 0u, t1, aab, defItem);
            u32 f2 = PokemonTypePair_IsMonotype(tp) ? TYPE_EFFECTIVENESS_NORMAL : eff_single_type(2u, 0u, t2, aab, defItem);
            eff = (s32)GetTypeEffectivenessMultiplier((u32)eff, GetTypeEffectivenessMultiplier(f1, f2));
        }
    }
    if (eff == 0) return 0;
    if (bai_balloon_blocks(moveType, moveId, defItem)) return 0;
    if (aab == 104u || aab == 163u || aab == 164u) return eff; /* Mold Breaker / Teravolt / Turboblaze */
    u32 ab = GetBattleMonStat(mon, BATTLEMON_EFFECTIVE_ABILITY);
    if (ab == 25u /* Wonder Guard */) return (eff >= 4) ? eff : 0;
    if (bb2_ai_is_sound_or_bulletproof_blocked(moveId, ab)) return 0;
    if (moveType == 4u && (defItem == 278u || moveId == 614u) && (ab == 26u || ab == 312u)) return eff;
    uint16_t key = (uint16_t)((moveType << 10) | ab);
    for (uint32_t i = 0u; i < 12u; i++) {
        if (kAbImm[i] == key) return 0;
    }
    return eff;
}

void bb2_battle_info_draw_move_effectiveness(void *bitmap, uint32_t battle_rule,
                                             const uint16_t moves[4])
{
    GFLBitmap *bmp = (GFLBitmap *)bitmap;
    if (bmp == NULL || !bb2_col_is_battle_info() || sActiveViewCore == NULL) {
        return;
    }

    eff_load_palette();

    int targetCount = 1;
    uint32_t startViewPos = 1u;
    int pillH = 10;
    int yOff[3] = { 10, 0, 0 };

    if (battle_rule == BTL_STYLE_DOUBLE) {
        targetCount = 2;
        startViewPos = 3u;
        pillH = 9;
        yOff[0] = 6;
        yOff[1] = 16;
    } else if (battle_rule == BTL_STYLE_TRIPLE) {
        targetCount = 3;
        startViewPos = 3u;
        pillH = 8;
        yOff[0] = 4;
        yOff[1] = 13;
        yOff[2] = 22;
    } else if (battle_rule == BTL_STYLE_ROTATION) {
        startViewPos = 3u; /* Front active foe in Rotation battles */
    }

    for (int m = 0; m < 4; m++) {
        uint16_t move = moves[m];
        if (move == MOVE_NONE) {
            continue;
        }
        if (PML_MoveGetParam(move, MOVE_PARAM_CATEGORY) == 0 /* MOVE_CATEGORY_STATUS */) {
            continue;
        }
        uint32_t moveType = bb2_get_dynamic_move_type_for_mon(move, NULL);
        /* Right-aligned cleanly INSIDE the move button's dark grid (border starts at x=117/245) */
        int xRight = (m & 1) ? 242 : 114;
        int yBase  = (m >= 2) ? 48 : 0;
        BattleMainModule *mm = BB2_BattleViewCore_GetMainModule(sActiveViewCore);
        BattleMon *atk = bb2_get_current_move_input_mon();

        for (int t = 0; t < targetCount; t++) {
            BattleMon *foe = BattleViewCore_GetMonAtViewPosition(sActiveViewCore, startViewPos + (uint32_t)t * 2u);
            if (foe == NULL || IsFainted(foe)) {
                continue;
            }
            s32 eff = eff_apply_immunity(
                foe, move, moveType,
                BattleCalculation_GetTypePairEffectiveness((u8)moveType, GetPokemonType(foe)));
            const uint8_t *toks = NULL;
            int tokCount = 0;
            uint8_t fillC = 14u, hiC = 2u, shC = 11u;
            int pillW = 22;
            int effRight = xRight;
            if (eff_resolve_pill(eff, &toks, &tokCount, &fillC, &hiC, &shC, &pillW)) {
                int x0 = xRight - pillW;
                int y0 = yBase + yOff[t];
                eff_draw_capsule(bmp, x0, y0, pillW, pillH, fillC, hiC, shC, 11u, toks, tokCount);
                effRight = x0 - 1;
            }
            if (eff > 0) {
                uint32_t gfr = bb2_gym_field_eval_ratio(mm, atk, foe, move, (uint8_t)moveType, eff);
                if (gfr != GFR_RATIO_ONE) {
                    static const uint8_t kFldUp[] = { EFF_G_UP };
                    static const uint8_t kFldDn[] = { EFF_G_DN };
                    int fw = 9;
                    int fx = effRight - fw;
                    int fy = yBase + yOff[t];
                    if (gfr > GFR_RATIO_ONE) {
                        eff_draw_capsule(bmp, fx, fy, fw, pillH, 15u, 3u, 4u, 11u, kFldUp, 1);
                    } else {
                        eff_draw_capsule(bmp, fx, fy, fw, pillH, 13u, 7u, 8u, 11u, kFldDn, 1);
                    }
                }
            }
        }
    }
}

static bool target_slot_pill(uint32_t battle_rule, const BattleViewInputTargetParam *tp, int i,
                             const uint8_t **outToks, int *outTokCount,
                             uint8_t *outFill, uint8_t *outHi, uint8_t *outShade, int *outW)
{
    int count = (battle_rule == BTL_STYLE_TRIPLE) ? 6 : 4;
    if (tp == NULL || !bb2_col_is_battle_info() || sActiveViewCore == NULL ||
        sTargetMove == MOVE_NONE || i < 0 || i >= count) {
        return false;
    }
    if (PML_MoveGetParam(sTargetMove, MOVE_PARAM_CATEGORY) == 0 /* MOVE_CATEGORY_STATUS */) {
        return false;
    }
    if (tp->mons[i].hp == 0 || !tp->mons[i].selectable) {
        return false;
    }
    BattleMon *targetMon = BattleViewCore_GetMonAtViewPosition(sActiveViewCore, (uint32_t)(i + 2));
    if (targetMon == NULL || IsFainted(targetMon)) {
        return false;
    }
    uint32_t moveType = bb2_get_dynamic_move_type_for_mon(sTargetMove, NULL);
    s32 eff = eff_apply_immunity(
        targetMon, sTargetMove, moveType,
        BattleCalculation_GetTypePairEffectiveness((u8)moveType, GetPokemonType(targetMon)));
    return eff_resolve_pill(eff, outToks, outTokCount, outFill, outHi, outShade, outW);
}

bool bb2_battle_info_target_slot_has_pill(uint32_t battle_rule, const void *target_param, int slot)
{
    const uint8_t *toks = NULL;
    int tokCount = 0, pillW = 0;
    uint8_t fillC = 0, hiC = 0, shC = 0;
    return target_slot_pill(battle_rule, (const BattleViewInputTargetParam *)target_param, slot,
                            &toks, &tokCount, &fillC, &hiC, &shC, &pillW);
}

void bb2_battle_info_draw_target_effectiveness(void *bitmap, uint32_t battle_rule,
                                               const void *target_param)
{
    static const int kTargetCenterX[2][6] = {
        { 64, 192, 192, 64, 0, 0 },
        { 48, 208, 128, 128, 208, 48 },
    };
    GFLBitmap *bmp = (GFLBitmap *)bitmap;
    const BattleViewInputTargetParam *tp = (const BattleViewInputTargetParam *)target_param;
    if (bmp == NULL || tp == NULL || !bb2_col_is_battle_info() || sActiveViewCore == NULL ||
        sTargetMove == MOVE_NONE) {
        return;
    }
    if (PML_MoveGetParam(sTargetMove, MOVE_PARAM_CATEGORY) == 0 /* MOVE_CATEGORY_STATUS */) {
        return;
    }

    eff_load_palette();

    int triple = (battle_rule == BTL_STYLE_TRIPLE) ? 1 : 0;
    int count = triple ? 6 : 4;

    for (int i = 0; i < count; i++) {
        const uint8_t *toks = NULL;
        int tokCount = 0;
        uint8_t fillC = 14u, hiC = 2u, shC = 11u;
        int pillW = 22;
        if (!target_slot_pill(battle_rule, tp, i, &toks, &tokCount, &fillC, &hiC, &shC, &pillW)) {
            continue;
        }

        /* Foe panels (odd i) are taller: name at y=20..32, 10px pill at y=35..44.
         * Ally panels (even i) shift their name up 4px to y=64..75 so a 9px pill
         * sits cleanly at y=78..86 with 2px margin above the green frame border. */
        int isFoe = (i & 1);
        int pillH = (triple || !isFoe) ? 9 : 10;
        int x0 = kTargetCenterX[triple][i] - pillW / 2;
        int y0 = isFoe ? 35 : 78;
        eff_draw_capsule(bmp, x0, y0, pillW, pillH, fillC, hiC, shC, 11u, toks, tokCount);
    }
}

/* ============================================================================
 * Native Gen 5 Poké Ball Catch % Capsule Pills in Battle Bag (List & Detail)
 * 4 color-coded tiers packed into unused Sub BG Palette 12 slots 3..14:
 *   - 100%    : Cyan-Teal (Guaranteed)
 *   - 70..99% : Emerald Green (High)
 *   - 35..69% : Warm Amber-Gold (Medium)
 *   - 0..34%  : Crimson Red (Low)
 * ============================================================================ */

static const u16 kCatchPalSlots3To14[12] = {
    /* 3..5: 100% Guaranteed — Gen 5 Cyan-Teal */
    BB2_RGB555(118, 240, 232), BB2_RGB555( 26, 178, 176), BB2_RGB555( 14, 114, 118),
    /* 6..8: 70..99% High — Gen 5 Emerald Green */
    BB2_RGB555(132, 232, 116), BB2_RGB555( 54, 178,  62), BB2_RGB555( 28, 116,  38),
    /* 9..11: 35..69% Medium — Gen 5 Warm Amber-Gold */
    BB2_RGB555(248, 212,  92), BB2_RGB555(216, 148,  24), BB2_RGB555(148,  92,  12),
    /* 12..14: 0..34% Low — Gen 5 Crimson Red */
    BB2_RGB555(248, 128, 120), BB2_RGB555(212,  56,  56), BB2_RGB555(136,  28,  32),
};

static int catch_build_tokens(int pct, bool withBallIcon, uint8_t outToks[5], int padX, int *outW)
{
    int n = 0;
    if (withBallIcon) {
        outToks[n++] = EFF_G_BALL;
    }
    if (pct >= 100) {
        outToks[n++] = EFF_G_1;
        outToks[n++] = EFF_G_0;
        outToks[n++] = EFF_G_0;
    } else if (pct >= 10) {
        outToks[n++] = (uint8_t)(EFF_G_0 + pct / 10);
        outToks[n++] = (uint8_t)(EFF_G_0 + pct % 10);
    } else {
        outToks[n++] = (uint8_t)(EFF_G_0 + pct);
    }
    outToks[n++] = EFF_G_PCT;
    int w = 0;
    for (int i = 0; i < n; i++) {
        w += kEffGlyphW[outToks[i]];
        if (i + 1 < n) {
            w += (outToks[i] == EFF_G_BALL) ? 2 : 1;
        }
    }
    *outW = w + padX * 2;
    return n;
}

void bb2_battle_info_draw_ball_catch_pct(void *palette_fade, void *bitmap, uint16_t ball_item, bool is_detail)
{
    GFLBitmap *bmp = (GFLBitmap *)bitmap;
    if (bmp == NULL || !bb2_col_is_battle_info() || sActiveViewCore == NULL || ball_item == 0u) {
        return;
    }
    BattleMainModule *mm = BB2_BattleViewCore_GetMainModule(sActiveViewCore);
    if (mm == NULL) {
        return;
    }
    int pct = BB2_BattleServer_ComputeCatchPct(mm, ball_item);
    if (pct < 0) {
        return;
    }
    if (pct > 100) {
        pct = 100;
    }
    if (palette_fade != NULL) {
        PaletteFade_LoadData((PaletteFade *)palette_fade, kCatchPalSlots3To14, PALFADE_BUFFER_SUB_BG,
                             0xC0 + 3, sizeof(kCatchPalSlots3To14));
    }

    uint32_t tier = (pct >= 100) ? 0u : ((pct >= 70) ? 1u : ((pct >= 35) ? 2u : 3u));
    uint8_t hiC   = (uint8_t)(3u + tier * 3u);
    uint8_t fillC = (uint8_t)(hiC + 1u);
    uint8_t shC   = (uint8_t)(hiC + 2u);

    uint8_t toks[5];
    int pillW = 0;
    int n = catch_build_tokens(pct, is_detail, toks, is_detail ? 4 : 3, &pillW);
    int pillH = 11;
    int xRight = is_detail ? 78 : 47;
    int y0 = is_detail ? 2 : 6;
    int x0 = xRight - pillW;
    if (x0 < 0) {
        x0 = 0;
    }

    eff_draw_capsule_ex(bmp, x0, y0, pillW, pillH,
                        fillC, hiC, shC,
                        1u /* native shadow border */, 15u /* native white text */,
                        toks, n);
}

/* ============================================================================
 * Quick Throw Last Used Poké Ball (EventWork 0x5016, Root Menu InfoWindow Strip)
 * ============================================================================ */

#define BB2_WORK_LAST_POKEBALL 0x5016u
#define QT_STRIP_W             16u
#define QT_STRIP_W_PX          128

static struct {
    uint16_t ball_id;
    uint8_t  visible;
} sQtState;

/* Packed 3x5 bitmaps: 0..9 (10), A..Z (26), 'x' (36), '%' (37) */
#define M35(r0,r1,r2,r3,r4) ((uint16_t)(((r0)<<12)|((r1)<<9)|((r2)<<6)|((r3)<<3)|(r4)))
static const uint16_t kQtMiniFont[38] = {
    M35(7,5,5,5,7), M35(2,6,2,2,7), M35(7,1,7,4,7), M35(7,1,7,1,7), M35(5,5,7,1,1),
    M35(7,4,7,1,7), M35(7,4,7,5,7), M35(7,1,2,2,2), M35(7,5,7,5,7), M35(7,5,7,1,7),
    M35(2,5,7,5,5), M35(6,5,6,5,6), M35(3,4,4,4,3), M35(6,5,5,5,6), M35(7,4,6,4,7),
    M35(7,4,6,4,4), M35(3,4,5,5,3), M35(5,5,7,5,5), M35(7,2,2,2,7), M35(1,1,1,5,2),
    M35(5,5,6,5,5), M35(4,4,4,4,7), M35(5,7,7,5,5), M35(6,5,5,5,5), M35(2,5,5,5,2),
    M35(6,5,6,4,4), M35(2,5,5,7,3), M35(6,5,6,5,5), M35(3,4,2,1,6), M35(7,2,2,2,2),
    M35(5,5,5,5,2), M35(5,5,5,5,2), M35(5,5,7,7,5), M35(5,5,2,5,5), M35(5,5,2,2,2),
    M35(7,1,2,4,7), M35(0,5,2,5,0), M35(5,1,2,4,5),
};
#undef M35

static void qt_tile_px(uint8_t *tiles, int x, int y, uint8_t col)
{
    if ((uint32_t)x >= (uint32_t)QT_STRIP_W_PX || (uint32_t)y >= 16u) {
        return;
    }
    uint32_t ti = ((uint32_t)y >> 3) * QT_STRIP_W + ((uint32_t)x >> 3);
    uint8_t *dst = &tiles[ti * 32u + ((uint32_t)y & 7u) * 4u + (((uint32_t)x & 7u) >> 1)];
    if (x & 1) {
        *dst = (uint8_t)((*dst & 0x0Fu) | (col << 4));
    } else {
        *dst = (uint8_t)((*dst & 0xF0u) | (col & 0x0Fu));
    }
}

static void qt_tile_glyph35(uint8_t *tiles, int x, uint8_t gi, uint8_t col)
{
    if (gi >= 38u) {
        return;
    }
    uint16_t bits = kQtMiniFont[gi];
    for (int r = 0; r < 5; r++) {
        uint32_t row = (bits >> (12 - r * 3)) & 7u;
        for (int c = 0; c < 3; c++) {
            if ((row >> (2 - c)) & 1u) {
                qt_tile_px(tiles, x + c, 4 + r, col);
            }
        }
    }
}

static int qt_append_dec(uint8_t *dst, int n, uint32_t v)
{
    if (v >= 100u) {
        dst[n++] = 1u;
        dst[n++] = 0u;
        dst[n++] = 0u;
    } else if (v >= 10u) {
        dst[n++] = (uint8_t)(v / 10u);
        dst[n++] = (uint8_t)(v % 10u);
    } else {
        dst[n++] = (uint8_t)v;
    }
    return n;
}

void bb2_quick_throw_save_last_ball(uint16_t item_id)
{
    if (item_id == 0u || ItemGetParam(item_id, ITEM_PARAM_KIND) != ITEM_KIND_BALL) {
        return;
    }
    uint16_t *w = bb2_event_work_get_work_ptr(BB2_WORK_LAST_POKEBALL);
    if (w != NULL) {
        *w = item_id;
    }
}

void bb2_quick_throw_clear(void)
{
    bool was_vis = (sQtState.visible != 0u);
    sQtState.visible = 0u;
    sQtState.ball_id = 0u;
    if (was_vis) {
        InfoWindow_ClearQuickThrowStrip();
    }
}

void bb2_quick_throw_on_root_start(void *main_module, void *pokemon_con, void *view_core,
                                   void *proc_mon, uint32_t bag_mode, bool is_first_action,
                                   bool target_hiding, int heap_id)
{
    BattleMainModule *mm = (BattleMainModule *)main_module;
    BattlePokemonCon *con = (BattlePokemonCon *)pokemon_con;
    BattleMon *pmon = (BattleMon *)proc_mon;
    (void)view_core;

    bb2_quick_throw_clear();
    if (mm == NULL || con == NULL || pmon == NULL) {
        return;
    }
    if (BattleSetup_GetBattleType(mm) != BTL_TYPE_WILD) {
        return;
    }
    if (bag_mode != 0u /* BATTLE_BAG_MODE_NORMAL */ || !is_first_action || target_hiding) {
        return;
    }
    if (CheckCondition(pmon, CONDITION_SKY_DROP)) {
        return;
    }
    if (bb2_nuzlocke_check_ball_blocked(mm, false)) {
        return;
    }

    /* Must have exactly 1 alive foe on the enemy side */
    u8 myPos = MonIDToBattlePosition(mm, con, GetMonID(pmon));
    if (myPos > 5u) {
        return;
    }
    u8 foeIds[6];
    u8 foeCount = ExpandPositionFlagsToMonIDs(mm, con, (u16)(0x0600u | myPos), foeIds);
    u32 alive = 0u;
    for (u8 i = 0; i < foeCount && i < 6u; i++) {
        BattleMon *foe = GetPokemonParam(con, foeIds[i]);
        if (foe != NULL && !IsFainted(foe)) {
            alive++;
        }
    }
    if (alive != 1u) {
        return;
    }

    BagSave *bag = GetBagSave(mm);
    if (bag == NULL) {
        return;
    }
    u32 cap = 0u;
    BagItem *slots = BagSave_GetPocketItems(bag, 0u /* BAG_POCKET_ITEMS */, &cap);
    if (slots == NULL || cap == 0u) {
        return;
    }

    uint16_t *lp = bb2_event_work_get_work_ptr(BB2_WORK_LAST_POKEBALL);
    uint16_t want = (lp != NULL) ? *lp : 0u;
    uint16_t ball_id = 0u;
    uint16_t qty = 0u;
    uint16_t first_ball = 0u;
    uint16_t first_qty = 0u;

    for (u32 i = 0; i < cap; i++) {
        uint16_t id = slots[i].item;
        uint16_t c = slots[i].count;
        if (id == 0u || c == 0u) {
            continue;
        }
        if (ItemGetParam(id, ITEM_PARAM_KIND) != ITEM_KIND_BALL) {
            continue;
        }
        if (id == want) {
            ball_id = id;
            qty = c;
            break;
        }
        if (first_ball == 0u) {
            first_ball = id;
            first_qty = c;
        }
    }
    if (ball_id == 0u) {
        if (first_ball == 0u) {
            return;
        }
        ball_id = first_ball;
        qty = first_qty;
    }

    /* Render 16x2 native 4bpp tiles matching Infowin 0x0F (top) & 0x1F (bottom metallic bevel) */
    uint32_t tiles32[QT_STRIP_W * 16u];
    uint8_t *tiles = (uint8_t *)tiles32;
    for (uint32_t i = 0u; i < QT_STRIP_W * 16u; i++) {
        tiles32[i] = 0x11111111u;
    }
    for (uint32_t t = 0u; t < QT_STRIP_W; t++) {
        uint32_t *bot = &tiles32[(QT_STRIP_W + t) * 8u];
        bot[4] = 0xFFFFFFFFu;
        bot[5] = 0xEEEEEEEEu;
        bot[6] = 0x22222222u;
    }

    /* Build glyph sequence: "<BALL NAME> xNN  XX%" (0xFF = space) */
    uint8_t seq[28];
    int n = 0;
    int sp = 1;
    MessageData *msg = GFL_MessageSystemLoadData(FALSE, ARCID_SYSTEM_MESSAGE, TEXT_BANK_ITEM_NAMES, (HeapID)heap_id);
    if (msg != NULL) {
        StringBuf *nameBuf = GFL_MessageDataLoadStringBufferNew(msg, ball_id);
        if (nameBuf != NULL) {
            const u16 *src = GFL_StringBufGetStringPtr(nameBuf);
            for (int i = 0; src != NULL && src[i] != 0xFFFFu && n < 14; i++) {
                u16 ch = src[i];
                if (ch == (u16)' ') {
                    seq[n++] = 0xFFu;
                    sp++;
                } else {
                    if (ch == 0x00E9u || ch == 0x00C9u) ch = (u16)'E';
                    else if (ch >= (u16)'a' && ch <= (u16)'z') ch = (u16)(ch - 32u);
                    if (ch >= (u16)'A' && ch <= (u16)'Z') {
                        seq[n++] = (uint8_t)(10u + ch - (u16)'A');
                    }
                }
            }
            GFL_StringBufFree(nameBuf);
        }
        GFL_MessageDataFree(msg);
    }

    seq[n++] = 0xFFu;
    seq[n++] = 36u; /* 'x' */
    n = qt_append_dec(seq, n, (qty > 99u) ? 99u : (uint32_t)qty);

    int pct = bb2_col_is_battle_info() ? BB2_BattleServer_ComputeCatchPct(mm, ball_id) : -1;
    int pctStart = n;
    if (pct >= 0) {
        if (pct > 100) pct = 100;
        seq[n++] = 0xFFu;
        sp--;
        n = qt_append_dec(seq, n, (uint32_t)pct);
        seq[n++] = 37u; /* '%' */
    }

    int totalW = 14 + n * 4 - sp;
    int curX = (QT_STRIP_W_PX - totalW) >> 1;

    /* Native 9x9 round (X) button */
    static const uint16_t kBtnX[5] = { 0x07Cu, 0x0FEu, 0x1BBu, 0x1D7u, 0x1EFu };
    for (int r = 0; r < 9; r++) {
        uint16_t fill = kBtnX[(r < 5) ? r : (8 - r)];
        for (int c = 0; c < 9; c++) {
            if ((fill >> (8 - c)) & 1u) {
                qt_tile_px(tiles, curX + c, 2 + r, 3u);
            }
        }
    }
    curX += 15;

    for (int i = 0; i < n; i++) {
        if (i == pctStart) curX += 2;
        if (seq[i] == 0xFFu) {
            curX--;
        } else {
            qt_tile_glyph35(tiles, curX, seq[i], (i >= pctStart) ? 4u : 3u);
        }
        curX += 4;
    }

    InfoWindow_SetQuickThrowStrip(tiles, (u32)sizeof(tiles32));
    sQtState.ball_id = ball_id;
    sQtState.visible = 1u;
}

uint16_t bb2_quick_throw_poll(void)
{
    if (!sQtState.visible || sQtState.ball_id == 0u) {
        return 0u;
    }
    bool triggered = ((GCTX_HIDGetPressedKeys() & PAD_BUTTON_X) != 0u);
    if (!triggered) {
        u32 tx = 0u, ty = 0u;
        if (GFL_HIDGetTouchPressedPoint(&tx, &ty) && tx >= 64u && tx <= 215u && ty <= 14u) {
            triggered = true;
        }
    }
    if (!triggered) {
        return 0u;
    }
    uint16_t ball_id = sQtState.ball_id;
    GFL_SoundSEPlay(SEQ_SE_DECIDE2);
    bb2_quick_throw_clear();
    return ball_id;
}

/* ============================================================================
 * Wild Shiny Escape Confirmation (BattleClient_ActionSelectEscape)
 * ============================================================================ */

bool bb2_battle_try_shiny_escape_prompt(void *main_module, void *pokemon_con,
                                        void *proc_mon, void *view_core)
{
    BattleMainModule *mm = (BattleMainModule *)main_module;
    BattlePokemonCon *con = (BattlePokemonCon *)pokemon_con;
    BattleMon *pmon = (BattleMon *)proc_mon;
    BattleViewCore *vc = (BattleViewCore *)view_core;

    if (mm == NULL || con == NULL || pmon == NULL || vc == NULL) {
        return false;
    }
    u8 myPos = MonIDToBattlePosition(mm, con, GetMonID(pmon));
    if (myPos > 5u) {
        return false;
    }
    u8 foeIds[6];
    u8 foeCount = ExpandPositionFlagsToMonIDs(mm, con, (u16)(0x0600u | myPos), foeIds);
    bool hasShiny = false;
    for (u8 i = 0; i < foeCount && i < 6u; i++) {
        BattleMon *foe = GetPokemonParam(con, foeIds[i]);
        if (foe != NULL && PokemonParty_IsRare(GetSrcData(foe))) {
            hasShiny = true;
            break;
        }
    }
    if (!hasShiny) {
        return false;
    }

    StringBuf *sb = BB2_BattleViewCore_GetStringBuffer(vc);
    if (sb == NULL) {
        return false;
    }
    static const u16 kShinyRunMsg[] = {
        'A',' ','w','i','l','d',' ','s','h','i','n','y',' ',
        'P','o','k',0x00E9,'m','o','n','!',0xFFFE,
        'R','u','n',' ','a','w','a','y',' ','a','n','y','w','a','y','?',0xFFFF
    };
    GFL_StringBufLoadString(sb, kShinyRunMsg);
    BattleViewCore_StartMessageString(vc, sb, 0xFF, NULL);
    return true;
}
