#include "dexnav_common.h"

/* ============================================================================
 * Overworld Bottom-Screen DexNav Radar Panel (a/2/9/6[59] "DXNP",
 * loaded at 0x021EA860, max 0x4420 = 17,440 bytes, Subscreen ID 13).
 * Backported from 3DS Boundless Black 2 native Dowsing Machine + Pokédex HUD.
 *
 * 32 KB Field Sub BG VRAM Layout (0x0000..0x7FFF, 100% disjoint):
 *   - BG7 (prio 3, charBase 0x00000, scrBase 0x6000):
 *       Genuine BW2 Dowsing Machine Emerald CRT Radar BG (ARCID_DOWSING[2]+[7],
 *       64 tiles @ tile 416 = 0x3400..0x3BFF, pal 1)
 *   - BG6 (prio 2, charBase 0x00000, scrBase 0x6800):
 *       Opaque BW2 Pokédex-style dark-header + off-white paper cards
 *       (tiles 480..495 @ 0x3C00..0x3DFF, pal 6, rows 4..18 clear of bezels)
 *   - BG4 (prio 1, charBase 0x00000, size 0x3400, scrBase 0x7000):
 *       3 transparent BmpWindows (pal 7 = ARCID_FONT[5]):
 *         * radar_hdr_win  (cols 2..11,  rows 4..5)   — "DEXNAV"
 *         * radar_stat_win (cols 2..11,  rows 14..18) — Distance / compass / steps
 *         * hud_win        (cols 14..29, rows 4..18)  — Species, Lv, SLv, Chain,
 *                                                       Potential, Ability, Move, Item, Shiny
 *   - BG5 (prio 0, charBase 0x04000, size 0x2000, scrBase 0x7800):
 *         * 0x4000..0x41FF: Official AppMenuCommon glossy bottom bar (rows 21..23, pal 14)
 *         * 0x4200..0x461F: Animated 32x32 Pokémon Icon centered in Left Radar Scope (pals 2..5)
 *         * 0x5000..0x5FFF: Official InfoWindow clock/wireless/battery (rows 0..1, pal 15)
 *   - Sub OBJ (32K mapping 0):
 *         * Official AppMenuCommon [X] Close button (x=232, y=168)
 *         * 3 Official Marking Stars (seq 9 = filled, seq 8 = empty) + Shiny Star (seq 12)
 *         * Official Dowsing Machine 4-way pulsing target reticle (file 12/6/10)
 * ============================================================================ */

#define DXNP_DOWSING_BASE_TILE 416u
#define DXNP_CARD_BASE_TILE    480u
#define DXNP_BAR_BASE_TILE     0u
#define DXNP_BAR_MAX_TILES     16u
#define DXNP_EMPTY_TILE        16u
#define DXNP_ICON_F0           17u
#define DXNP_ICON_F1           33u

typedef struct {
    HeapID heap_id;
    Bb2DexNavState *dn_state;
    u8   *dexnav_buf;
    void *font;
    void *str_buf;
    void *radar_hdr_win;
    void *radar_stat_win;
    void *hud_win;

    u16   loaded_species;
    u8    loaded_form;
    u8    icon_pal;
    u8    anim_tick;
    u8    anim_frame;
    u32   last_sig;

    bool  info_window_init;
    u8    close_state;

    void *obj_unit;
    u32   close_pal;
    u32   close_chars;
    u32   close_cell;
    void *close_btn;

    u32   star_pal;
    u32   star_chars;
    u32   star_cell;
    void *star_actors[3];
    void *shiny_star;

    u32   radar_pal;
    u32   close_sig_chars;
    u32   close_sig_cell;
    void *close_sig_actor;
} DexNavPanelWork;

static void load_radar_hud_cards(u8 bg, u16 base_tile, u8 pal_slot, HeapID heap_id) {
    static const u16 kCardPal[16] = {
        0u,
        RGB555(238, 238, 238),
        RGB555(24, 24, 24),
        RGB555(57, 57, 57),
        RGB555(204, 204, 212),
        RGB555(84, 84, 90),
        RGB555(246, 222, 24),
        0, 0, 0, 0, 0, 0, 0, 0, 0
    };
    FN_BGSystemUploadStdPalette(bg, kCardPal, sizeof(kCardPal), (u16)(pal_slot * 32u));

    /* Allocate in Main RAM (not DTCM stack) because NDS DMA cannot read DTCM! */
    u8 *tiles = (u8 *)FN_HeapAllocate(heap_id, 16u * 32u, TRUE, "dxcard", 1);
    if (tiles == NULL) return;
    dn_zero(tiles, 16u * 32u);

    for (int t = 0; t < 16; t++) {
        for (int y = 0; y < 8; y++) {
            for (int x = 0; x < 8; x++) {
                u8 c = 1u;
                switch (t) {
                case 0: c = 1u; break;
                case 1: c = (y == 0) ? 2u : ((y == 1) ? 4u : 1u); break;
                case 2: c = (y == 7) ? 2u : ((y == 6) ? 4u : 1u); break;
                case 3: c = (x == 0) ? 2u : ((x == 1) ? 4u : 1u); break;
                case 4: c = (x == 7) ? 2u : ((x == 6) ? 4u : 1u); break;
                case 5:
                    if (x == 0 && y == 7) c = 0u;
                    else if (x == 0 || y == 7 || (x == 1 && y == 6)) c = 2u;
                    else if (x == 1 || y == 6) c = 4u;
                    else c = 1u;
                    break;
                case 6:
                    if (x == 7 && y == 7) c = 0u;
                    else if (x == 7 || y == 7 || (x == 6 && y == 6)) c = 2u;
                    else if (x == 6 || y == 6) c = 4u;
                    else c = 1u;
                    break;
                case 7:
                    c = (y == 4) ? 4u : 1u;
                    break;
                case 8:
                    c = 3u;
                    break;
                case 9:
                    if (x == 0 && y == 0) c = 0u;
                    else if (x == 0 || y == 0 || (x == 1 && y == 1)) c = 2u;
                    else if (y == 1) c = 5u;
                    else c = 3u;
                    break;
                case 10:
                    if (x == 7 && y == 0) c = 0u;
                    else if (x == 7 || y == 0 || (x == 6 && y == 1)) c = 2u;
                    else if (y == 1) c = 5u;
                    else c = 3u;
                    break;
                case 11:
                    c = (y == 0) ? 2u : ((y == 1) ? 5u : 3u);
                    break;
                case 12:
                    c = (x == 0) ? 2u : 3u;
                    break;
                case 13:
                    c = (x == 7) ? 2u : 3u;
                    break;
                case 14:
                    if (y < 6) c = 3u;
                    else if (y == 6) c = 6u;
                    else c = 2u;
                    break;
                case 15:
                    c = (y == 7) ? 2u : 3u;
                    break;
                }
                if (x & 1) {
                    tiles[t * 32 + y * 4 + (x >> 1)] |= (u8)(c << 4);
                } else {
                    tiles[t * 32 + y * 4 + (x >> 1)] |= (u8)(c & 0x0Fu);
                }
            }
        }
    }
    FN_DC_FlushRange(tiles, 16u * 32u);
    FN_BGSystemLoadChar(bg, tiles, 16u * 32u, base_tile);
    FN_HeapFree(tiles);

    u16 pb = (u16)((u16)pal_slot << 12);

    /* Right Data Card (cols 13..29, rows 4..18) */
    for (u32 ty = 4u; ty <= 18u; ty++) {
        for (u32 tx = 13u; tx <= 29u; tx++) {
            u16 tid = base_tile;
            if (ty == 4u) {
                if (tx == 13u) tid = (u16)(base_tile + 9u);
                else if (tx == 29u) tid = (u16)(base_tile + 10u);
                else tid = (u16)(base_tile + 11u);
            } else if (ty == 5u) {
                if (tx == 13u) tid = (u16)(base_tile + 12u);
                else if (tx == 29u) tid = (u16)(base_tile + 13u);
                else tid = (u16)(base_tile + 14u);
            } else if (ty == 18u) {
                if (tx == 13u) tid = (u16)(base_tile + 5u);
                else if (tx == 29u) tid = (u16)(base_tile + 6u);
                else tid = (u16)(base_tile + 2u);
            } else {
                if (tx == 13u) tid = (u16)(base_tile + 3u);
                else if (tx == 29u) tid = (u16)(base_tile + 4u);
                else if (ty == 8u) tid = (u16)(base_tile + 7u);
                else tid = base_tile;
            }
            FN_BGSystemSetScriptTile(bg, tx, ty, (u16)(pb | tid));
        }
    }

    /* Left Top Badge (cols 2..11, rows 4..5) */
    for (u32 ty = 4u; ty <= 5u; ty++) {
        for (u32 tx = 2u; tx <= 11u; tx++) {
            u16 tid = (u16)(base_tile + 8u);
            if (ty == 4u) {
                if (tx == 2u)       tid = (u16)(base_tile + 9u);
                else if (tx == 11u) tid = (u16)(base_tile + 10u);
                else                tid = (u16)(base_tile + 11u);
            } else {
                if (tx == 2u)       tid = (u16)((base_tile + 9u) | 0x0800u);
                else if (tx == 11u) tid = (u16)((base_tile + 10u) | 0x0800u);
                else                tid = (u16)(base_tile + 15u);
            }
            FN_BGSystemSetScriptTile(bg, tx, ty, (u16)(pb | tid));
        }
    }

    /* Left Bottom Status Card (cols 2..11, rows 14..18) */
    for (u32 ty = 14u; ty <= 18u; ty++) {
        for (u32 tx = 2u; tx <= 11u; tx++) {
            u16 tid = base_tile;
            if (ty == 14u) {
                if (tx == 2u)       tid = (u16)((base_tile + 5u) | 0x0800u);
                else if (tx == 11u) tid = (u16)((base_tile + 6u) | 0x0800u);
                else                tid = (u16)(base_tile + 1u);
            } else if (ty == 18u) {
                if (tx == 2u)       tid = (u16)(base_tile + 5u);
                else if (tx == 11u) tid = (u16)(base_tile + 6u);
                else                tid = (u16)(base_tile + 2u);
            } else {
                if (tx == 2u)       tid = (u16)(base_tile + 3u);
                else if (tx == 11u) tid = (u16)(base_tile + 4u);
                else                tid = base_tile;
            }
            FN_BGSystemSetScriptTile(bg, tx, ty, (u16)(pb | tid));
        }
    }
    FN_BGSystemLoadScript(bg);
}

static void load_native_dowsing_radar_bg(u8 bg, u16 base_tile, HeapID heap_id) {
    void *arc = FN_ArcSystemCreateFileHandle(ARCID_DOWSING, heap_id);
    if (arc == NULL) return;

    FN_G2DIOLoadArcNCLR(arc, 0u, PALTYPE_SUB_BG, 0u, 0u, 0x40u, heap_id);

    NNSG2dCharacterData *ch = NULL;
    void *ch_file = FN_G2DIOReadBGNCGRArc(arc, 2u, FALSE, &ch, heap_id);
    if (ch_file != NULL && ch != NULL && ch->pRawData != NULL && ch->szByte <= 64u * 32u) {
        FN_BGSystemLoadChar(bg, ch->pRawData, ch->szByte, base_tile);
    }
    if (ch_file != NULL) FN_HeapFree(ch_file);

    NNSG2dScreenData *scr = NULL;
    void *scr_file = FN_G2DIOReadNSCRArc(arc, 7u, FALSE, &scr, heap_id);
    if (scr_file != NULL && scr != NULL) {
        const u16 *src = (const u16 *)scr->rawData;
        for (u32 ty = 0u; ty < 24u; ty++) {
            for (u32 tx = 0u; tx < 32u; tx++) {
                u16 entry = src[ty * 32u + tx];
                u16 flags = (u16)(entry & 0x0C00u);
                u16 tid   = (u16)((entry & 0x03FFu) + base_tile);
                FN_BGSystemSetScriptTile(bg, tx, ty, (u16)((1u << 12) | flags | tid));
            }
        }
        FN_BGSystemLoadScript(bg);
    }
    if (scr_file != NULL) FN_HeapFree(scr_file);
    FN_ArcToolFree(arc);
}

static void dexnav_panel_load_icon(DexNavPanelWork *pw, u16 species, u8 form) {
    void *icon_arc = FN_ArcSystemCreateFileHandle(ARCID_POKEICON, pw->heap_id);
    if (icon_arc != NULL) {
        dn_upload_pokeicon_palettes(5, icon_arc, 2u, 5u, RGB555(16, 48, 46), pw->heap_id);
        dn_load_pokeicon_frames(icon_arc, species, form, 5, DXNP_ICON_F0, DXNP_ICON_F1, pw->heap_id);
        FN_ArcToolFree(icon_arc);
    }
    u8 p = FN_PokemonIcon_GetPalette(species, form, 0u, FALSE);
    if (p > 2u) p = 0u;
    pw->icon_pal       = (u8)(2u + p);
    pw->loaded_species = species;
    pw->loaded_form    = form;
    dn_place_icon_tiles_4x4(5, 5, 8, DXNP_ICON_F0, pw->icon_pal);
    FN_BGSystemQueueScriptLoad(5);
}

static const char *dexnav_compass_label(int dx, int dz) {
    if (dx == 0 && dz == 0) return "HERE";
    if (dz < 0 && dx == 0)  return "N";
    if (dz > 0 && dx == 0)  return "S";
    if (dx > 0 && dz == 0)  return "E";
    if (dx < 0 && dz == 0)  return "W";
    if (dz < 0 && dx > 0)   return "NE";
    if (dz < 0 && dx < 0)   return "NW";
    if (dz > 0 && dx > 0)   return "SE";
    return "SW";
}

static void dexnav_panel_redraw(DexNavPanelWork *pw, void *field, int dx, int dz, int dist, bool spot_active) {
    Bb2DexNavState *dn = pw->dn_state;
    if (dn == NULL) return;
    void *gsys = (field != NULL) ? FN_OV36_Field_GetGameSystem(field) : NULL;
    void *gd   = (gsys != NULL) ? FN_GSYS_GetGameData(gsys) : NULL;

    void *rh = FN_BmpWindow_GetBitmap(pw->radar_hdr_win);
    void *rs = FN_BmpWindow_GetBitmap(pw->radar_stat_win);
    void *hb = FN_BmpWindow_GetBitmap(pw->hud_win);

    FN_BitmapFill(rh, 0u);
    FN_BitmapFill(rs, 0u);
    FN_BitmapFill(hb, 0u);

    char buf[48];
    char *bp;
    char *bend = buf + sizeof(buf) - 1;

    /* Left Radar Scope Header Pill */
    {
        s16 dw = dn_measure_ascii(pw->font, pw->str_buf, "DEXNAV");
        dn_draw_ascii(rh, pw->font, pw->str_buf, (s16)((80 - dw) / 2), 0, "DEXNAV", DEX_COL_WHITE);
    }

    /* Left Radar Status Card */
    if (spot_active) {
        const char *dir = dexnav_compass_label(dx, dz);
        if (dist <= 1) {
            s16 w0 = dn_measure_ascii(pw->font, pw->str_buf, "RIGHT HERE!");
            dn_draw_ascii(rs, pw->font, pw->str_buf, (s16)((80 - w0) / 2), 5, "RIGHT HERE!", DEX_COL_RED);
        } else {
            bp = dn_append_u32(buf, bend, (u32)dist);
            bp = dn_append_str(bp, bend, " tiles ");
            dn_append_str(bp, bend, dir);
            s16 w0 = dn_measure_ascii(pw->font, pw->str_buf, buf);
            dn_draw_ascii(rs, pw->font, pw->str_buf, (s16)((80 - w0) / 2), 5, buf, DEX_COL_DARK);
        }

        bp = dn_append_str(buf, bend, "Steps: ");
        dn_append_u32(bp, bend, dn->step_timer);
        s16 w1 = dn_measure_ascii(pw->font, pw->str_buf, buf);
        dn_draw_ascii(rs, pw->font, pw->str_buf, (s16)((80 - w1) / 2), 20, buf,
                      (dn->step_timer <= 5u) ? DEX_COL_RED : DEX_COL_DARK);
    } else {
        s16 w0 = dn_measure_ascii(pw->font, pw->str_buf, "SCANNING");
        dn_draw_ascii(rs, pw->font, pw->str_buf, (s16)((80 - w0) / 2), 5, "SCANNING", DEX_COL_DARK);
        s16 w1 = dn_measure_ascii(pw->font, pw->str_buf, "Walk nearby");
        dn_draw_ascii(rs, pw->font, pw->str_buf, (s16)((80 - w1) / 2), 20, "Walk nearby", DEX_COL_DARK);
    }

    /* Right BW2 Pokédex-Style Data Card: Dark Header Strip */
    if (dn->species != 0u) {
        dn_draw_msg_id(hb, pw->font, pw->str_buf, 2, 0, TEXT_BANK_SPECIES_NAMES,
                       dn->species, DEX_COL_WHITE, pw->heap_id);
    }
    if (dn->rolled_lv > 0u) {
        bp = dn_append_str(buf, bend, "Lv.");
        dn_append_u32(bp, bend, dn->rolled_lv);
    } else {
        dn_append_str(buf, bend, "Lv.--");
    }
    s16 lw = dn_measure_ascii(pw->font, pw->str_buf, buf);
    dn_draw_ascii(hb, pw->font, pw->str_buf, (s16)(124 - lw), 0, buf, DEX_COL_WHITE);

    /* White Card Body */
    u16 slv = dn_get_search_level(pw->dexnav_buf, dn->species);
    u16 chain = (dn_get_chain_species(pw->dexnav_buf) == dn->species) ? dn_get_chain_count(pw->dexnav_buf) : 0u;

    bp = dn_append_str(buf, bend, "SLv ");
    dn_append_u32(bp, bend, slv);
    dn_draw_ascii(hb, pw->font, pw->str_buf, 2, 20, buf, DEX_COL_DARK);

    bp = dn_append_str(buf, bend, "Chain ");
    dn_append_u32(bp, bend, chain);
    s16 cw = dn_measure_ascii(pw->font, pw->str_buf, buf);
    dn_draw_ascii(hb, pw->font, pw->str_buf, (s16)(124 - cw), 20, buf, DEX_COL_DARK);

    /* Potential + 3 Marking Stars */
    dn_draw_ascii(hb, pw->font, pw->str_buf, 2, 40, "Potential", DEX_COL_DARK);
    for (int s = 0; s < 3; s++) {
        if (pw->star_actors[s] != NULL) {
            FN_CellActor_SetSequence(pw->star_actors[s], (s < (int)dn->rolled_perfect_ivs) ? 9u : 8u);
            FN_CellActor_SetVisible(pw->star_actors[s], TRUE);
        }
    }

    /* Ability / Hidden Ability */
    u32 abil_id = 0u;
    if (dn->species != 0u) {
        if (dn->rolled_ha != 0u) {
            abil_id = FN_PML_PersonalGetParamSingle(dn->species, dn->form, PERSONAL_ABILITY_HIDDEN);
        } else if (dn->rolled_ability_slot == 2u) {
            abil_id = FN_PML_PersonalGetParamSingle(dn->species, dn->form, PERSONAL_ABILITY_2);
        } else {
            abil_id = FN_PML_PersonalGetParamSingle(dn->species, dn->form, PERSONAL_ABILITY_1);
        }
    }
    dn_draw_ascii(hb, pw->font, pw->str_buf, 2, 55, dn->rolled_ha ? "Hidden!" : "Ability",
                  dn->rolled_ha ? DEX_COL_RED : DEX_COL_DARK);
    if (abil_id != 0u) {
        dn_draw_msg_id(hb, pw->font, pw->str_buf, 48, 55, TEXT_BANK_ABILITY_NAMES, abil_id,
                       dn->rolled_ha ? DEX_COL_RED : DEX_COL_DARK, pw->heap_id);
    } else {
        dn_draw_ascii(hb, pw->font, pw->str_buf, 48, 55, "???", DEX_COL_DARK);
    }

    /* Egg Move */
    dn_draw_ascii(hb, pw->font, pw->str_buf, 2, 70, "Move", DEX_COL_DARK);
    if (dn->rolled_egg_move != 0u) {
        dn_draw_msg_id(hb, pw->font, pw->str_buf, 48, 70, TEXT_BANK_MOVE_NAMES,
                       dn->rolled_egg_move, DEX_COL_DARK, pw->heap_id);
    } else {
        dn_draw_ascii(hb, pw->font, pw->str_buf, 48, 70, "---", DEX_COL_DARK);
    }

    /* Held Item */
    dn_draw_ascii(hb, pw->font, pw->str_buf, 2, 85, "Item", DEX_COL_DARK);
    if (dn->rolled_item != 0u) {
        dn_draw_msg_id(hb, pw->font, pw->str_buf, 48, 85, TEXT_BANK_ITEM_NAMES,
                       dn->rolled_item, DEX_COL_DARK, pw->heap_id);
    } else {
        dn_draw_ascii(hb, pw->font, pw->str_buf, 48, 85, "---", DEX_COL_DARK);
    }

    /* Shiny Odds + Red Shiny Star */
    if (gd != NULL) {
        bool has_charm = false;
        void *bag = FN_GameData_GetBag(gd);
        if (bag != NULL) {
            has_charm = (FN_BagSave_CheckAmount(bag, ITEM_SHINY_CHARM, 1u, pw->heap_id) != FALSE);
        }
        u32 next_slv = (slv < 999u) ? (u32)slv + 1u : 999u;
        u32 next_ch  = (chain < 999u) ? (u32)chain + 1u : 999u;
        u32 denom = dn_calc_shiny_denom((u16)next_slv, next_ch, has_charm ? 3u : 1u, has_charm);
        dn_draw_ascii(hb, pw->font, pw->str_buf, 2, 100, "Shiny", DEX_COL_DARK);
        bp = dn_append_str(buf, bend, "1/");
        dn_append_u32(bp, bend, denom);
        s16 sw = dn_measure_ascii(pw->font, pw->str_buf, buf);
        dn_draw_ascii(hb, pw->font, pw->str_buf, (s16)(124 - sw), 100, buf, DEX_COL_DARK);
        if (pw->shiny_star != NULL) {
            CellActorPosition pos;
            pos.x = (s16)(112 + 124 - sw - 8);
            pos.y = 138;
            FN_CellActor_SetSurfacePosition(pw->shiny_star, &pos, CELL_ACTOR_SURFACE_SUB);
            FN_CellActor_SetVisible(pw->shiny_star, TRUE);
        }
    } else if (pw->shiny_star != NULL) {
        FN_CellActor_SetVisible(pw->shiny_star, FALSE);
    }

    if (pw->close_sig_actor != NULL) {
        FN_CellActor_SetVisible(pw->close_sig_actor, spot_active ? TRUE : FALSE);
    }

    dn_BmpWindow_Transfer(pw->radar_hdr_win);
    dn_BmpWindow_Transfer(pw->radar_stat_win);
    dn_BmpWindow_Transfer(pw->hud_win);
}

/* ============================================================================
 * DXNP Entry Points (called by BB2 v1.1.0 AL[4] @ 0x02214a14 / 4a4c / 4850)
 * ============================================================================ */

void dxnp_init(FieldSubscreen *subscreen, Bb2DexNavState *dn_state, u8 *dexnav_buf) {
    if (subscreen == NULL) return;
    HeapID heap_id = subscreen->heapId;
    void  *field   = subscreen->field;

    DexNavPanelWork *pw = (DexNavPanelWork *)FN_HeapAllocate(heap_id, sizeof(DexNavPanelWork), TRUE, "dxnp", 1);
    dn_zero(pw, sizeof(*pw));
    subscreen->work = pw;

    pw->heap_id    = heap_id;
    pw->dn_state   = dn_state;
    pw->dexnav_buf = dexnav_buf;
    pw->last_sig   = 0xFFFFFFFFu;

    void *gsys = (field != NULL) ? FN_OV36_Field_GetGameSystem(field) : NULL;
    void *gd   = (gsys != NULL) ? FN_GSYS_GetGameData(gsys) : NULL;

    for (u8 bg = 4u; bg <= 7u; bg++) {
        FN_BGSystemSetBGEnabled(bg, FALSE);
    }

    {
        BGSetup s7 = { 0, 0, 0x800, 0, BGRES_256x256, GX_BG_COLORMODE_16,
                       GX_BG_SCRBASE(0x6000), GX_BG_CHARBASE(0x00000), 0x4000,
                       GX_BG_EXTPLTT_01, 3, GX_BG_AREAOVER_XLU, FALSE };
        FN_BGSystemCreateBG(7, &s7, BGMODE_TEXT);
        FN_BGSystemSetBGPriority(7, 3);
        FN_BGSystemClearScript(7);
        FN_BGSystemSetBGEnabled(7, TRUE);
    }
    {
        BGSetup s6 = { 0, 0, 0x800, 0, BGRES_256x256, GX_BG_COLORMODE_16,
                       GX_BG_SCRBASE(0x6800), GX_BG_CHARBASE(0x00000), 0x4000,
                       GX_BG_EXTPLTT_01, 2, GX_BG_AREAOVER_XLU, FALSE };
        FN_BGSystemCreateBG(6, &s6, BGMODE_TEXT);
        FN_BGSystemSetBGPriority(6, 2);
        FN_BGSystemClearScript(6);
        FN_BGSystemSetBGEnabled(6, TRUE);
    }
    {
        BGSetup s4 = { 0, 0, 0x800, 0, BGRES_256x256, GX_BG_COLORMODE_16,
                       GX_BG_SCRBASE(0x7000), GX_BG_CHARBASE(0x00000), 0x3400,
                       GX_BG_EXTPLTT_01, 1, GX_BG_AREAOVER_XLU, FALSE };
        FN_BGSystemCreateBG(4, &s4, BGMODE_TEXT);
        FN_BGSystemSetBGPriority(4, 1);
        FN_BGSystemFillChar(4, 0, 1, 0);
        FN_BGSystemFillScriptArea(4, 0, 0, 0, 32, 24, 0);
        FN_BGSystemLoadScript(4);
        FN_BGSystemSetBGEnabled(4, TRUE);
    }
    {
        BGSetup s5 = { 0, 0, 0x800, 0, BGRES_256x256, GX_BG_COLORMODE_16,
                       GX_BG_SCRBASE(0x7800), GX_BG_CHARBASE(0x04000), 0x2000,
                       GX_BG_EXTPLTT_01, 0, GX_BG_AREAOVER_XLU, FALSE };
        static const u8 kZeroTile[32] = { 0 };
        FN_BGSystemCreateBG(5, &s5, BGMODE_TEXT);
        FN_BGSystemSetBGPriority(5, 0);
        FN_BGSystemLoadChar(5, kZeroTile, sizeof(kZeroTile), DXNP_EMPTY_TILE);
        FN_BGSystemFillScriptArea(5, DXNP_EMPTY_TILE, 0, 0, 32, 24, 0);
        FN_BGSystemLoadScript(5);
        FN_BGSystemSetBGEnabled(5, TRUE);
    }

    load_native_dowsing_radar_bg(7, DXNP_DOWSING_BASE_TILE, heap_id);
    load_radar_hud_cards(6, DXNP_CARD_BASE_TILE, 6u, heap_id);
    dn_G2S_BlendNone();

    FN_BGSystemLoadNCLRDefault(ARCID_FONT, 5, PALTYPE_SUB_BG, 7u * 32u, 32u, heap_id);

    FN_InfoWindow_Init(5, 15, gd, heap_id);
    pw->info_window_init = true;

    dn_load_native_touch_bar_bg(5, DXNP_BAR_BASE_TILE, DXNP_BAR_MAX_TILES, 14u, heap_id);

    pw->obj_unit = FN_CellActorUnit_Create(12, 0, heap_id);
    if (pw->obj_unit != NULL) {
        FN_CellActorUnit_UseSystemRenderer(pw->obj_unit);
        FN_BGSystemSetBGEnabledB(GX_PLANEMASK_OBJ, TRUE);

        void *arc = FN_ArcSystemCreateFileHandle(FN_getUINarcIdx(), heap_id);
        if (arc != NULL) {
            pw->close_pal   = FN_CellActorSystem_LoadPlttRange(arc, FN_AppMenuCommon_GetTouchBarPaletteFile(),
                                                               CELL_ACTOR_VRAM_SUB, 0x20u, 0u, 3u, heap_id);
            pw->close_chars = FN_CellActorSystem_LoadChars(arc, FN_AppMenuCommon_GetTouchBarCharFile(), FALSE,
                                                           CELL_ACTOR_VRAM_SUB, heap_id);
            pw->close_cell  = FN_CellActorSystem_LoadCellAnims(arc, FN_AppMenuCommon_GetTouchBarCellFile(0u),
                                                               FN_AppMenuCommon_GetTouchBarAnimFile(0u), heap_id);

            pw->star_pal   = FN_CellActorSystem_LoadPlttRange(arc, FN_AppMenuCommon_GetMarkingIconPaletteFile(),
                                                              CELL_ACTOR_VRAM_SUB, 0xA0u, 0u, 1u, heap_id);
            pw->star_chars = FN_CellActorSystem_LoadChars(arc, FN_AppMenuCommon_GetMarkingIconCharFile(0u), FALSE,
                                                          CELL_ACTOR_VRAM_SUB, heap_id);
            pw->star_cell  = FN_CellActorSystem_LoadCellAnims(arc, FN_AppMenuCommon_GetMarkingIconCellFile(0u),
                                                              FN_AppMenuCommon_GetMarkingIconAnimFile(0u), heap_id);
            FN_ArcToolFree(arc);

            CellActorSetup setup;
            dn_zero(&setup, sizeof(setup));
            setup.x = 232;
            setup.y = 168;
            setup.sequence = TOUCHBAR_SEQUENCE_CLOSE;
            setup.priority = 0;
            setup.bgPriority = 0;
            pw->close_btn = FN_CellActor_Create(pw->obj_unit, pw->close_chars, pw->close_pal, pw->close_cell,
                                                &setup, CELL_ACTOR_SURFACE_SUB, heap_id);
            if (pw->close_btn != NULL) {
                FN_CellActor_SetAutoAnim(pw->close_btn, TRUE);
                FN_CellActor_SetAutoAnimSpeed(pw->close_btn, 1 << 13);
            }

            for (int s = 0; s < 3; s++) {
                dn_zero(&setup, sizeof(setup));
                setup.x = (s16)(202 + s * 12);
                setup.y = 78;
                setup.sequence = 8;
                setup.priority = 1;
                setup.bgPriority = 0;
                pw->star_actors[s] = FN_CellActor_Create(pw->obj_unit, pw->star_chars, pw->star_pal, pw->star_cell,
                                                         &setup, CELL_ACTOR_SURFACE_SUB, heap_id);
            }

            dn_zero(&setup, sizeof(setup));
            setup.x = 180;
            setup.y = 138;
            setup.sequence = 12;
            setup.priority = 1;
            setup.bgPriority = 0;
            pw->shiny_star = FN_CellActor_Create(pw->obj_unit, pw->star_chars, pw->star_pal, pw->star_cell,
                                                 &setup, CELL_ACTOR_SURFACE_SUB, heap_id);
            if (pw->shiny_star != NULL) FN_CellActor_SetVisible(pw->shiny_star, FALSE);
        }

        void *dow = FN_ArcSystemCreateFileHandle(ARCID_DOWSING, heap_id);
        if (dow != NULL) {
            pw->radar_pal       = FN_CellActorSystem_LoadPlttRange(dow, 1u, CELL_ACTOR_VRAM_SUB,
                                                                   0xC0u, 0u, 1u, heap_id);
            pw->close_sig_chars = FN_CellActorSystem_LoadChars(dow, 12u, FALSE, CELL_ACTOR_VRAM_SUB, heap_id);
            pw->close_sig_cell  = FN_CellActorSystem_LoadCellAnims(dow, 6u, 10u, heap_id);
            FN_ArcToolFree(dow);

            CellActorSetup setup;
            dn_zero(&setup, sizeof(setup));
            setup.x = 56;
            setup.y = 82;
            setup.priority = 2;
            setup.bgPriority = 1;
            pw->close_sig_actor = FN_CellActor_Create(pw->obj_unit, pw->close_sig_chars, pw->radar_pal,
                                                      pw->close_sig_cell, &setup, CELL_ACTOR_SURFACE_SUB, heap_id);
            if (pw->close_sig_actor != NULL) {
                FN_CellActor_SetAutoAnim(pw->close_sig_actor, TRUE);
                FN_CellActor_SetVisible(pw->close_sig_actor, FALSE);
            }
        }
    } else {
        FN_BGSystemSetBGEnabledB(GX_PLANEMASK_OBJ, FALSE);
    }

    pw->radar_hdr_win  = FN_BmpWindow_CreateDynamic(4, 2,  4,  10, 2,  7, FALSE);
    pw->radar_stat_win = FN_BmpWindow_CreateDynamic(4, 2,  14, 10, 5,  7, FALSE);
    pw->hud_win        = FN_BmpWindow_CreateDynamic(4, 14, 4,  16, 15, 7, FALSE);
    FN_BmpWindow_FlushMap(pw->radar_hdr_win);
    FN_BmpWindow_FlushMap(pw->radar_stat_win);
    FN_BmpWindow_FlushMap(pw->hud_win);

    pw->font    = FN_FontCreate(ARCID_FONT, 0u, 0u, FALSE, heap_id);
    pw->str_buf = FN_StringBufCreate(128u, heap_id);

    if (dn_state != NULL && dn_state->species != 0u) {
        dexnav_panel_load_icon(pw, dn_state->species, dn_state->form);
    }
    dexnav_panel_redraw(pw, field, 0, 0, 0, false);
}

void dxnp_update(FieldSubscreen *subscreen, BOOL active) {
    if (subscreen == NULL) return;
    DexNavPanelWork *pw = (DexNavPanelWork *)subscreen->work;
    void *field = subscreen->field;
    if (pw == NULL || field == NULL || pw->dn_state == NULL) return;

    if (pw->info_window_init) {
        FN_InfoWindow_Update();
    }

    Bb2DexNavState *dn = pw->dn_state;

    if (pw->close_state == 1u) {
        if (pw->close_btn == NULL || !FN_CellActor_IsAnimActive(pw->close_btn)) {
            pw->close_state = 2u;
            void *enc_sys = FN_OV36_Field_GetEncounterSystem(field);
            if (enc_sys != NULL) FN_OV36_Encounter_CancelPhenomenon(enc_sys);
            dn->active_mode = 0u;
            dn->status      = 0u;
            if (FN_OV36_FieldSubscreen_IsReady(subscreen)) {
                FN_OV36_FieldSubscreen_RequestChg(subscreen, FIELD_SUBSCREEN_ID_DEFAULT);
            }
        }
        return;
    } else if (pw->close_state == 2u) {
        return;
    }

    if (active && pw->close_btn != NULL) {
        u32 tx = 0u, ty = 0u;
        if (FN_HIDGetTouchPressedPoint(&tx, &ty) && tx >= 232u && ty >= 168u) {
            pw->close_state = 1u;
            FN_CellActor_SetSequence(pw->close_btn, TOUCHBAR_SEQUENCE_CLOSE_PRESSED);
            FN_SoundSEPlay(DEXNAV_SE_CLOSE);
            return;
        }
    }

    void *gsys = FN_OV36_Field_GetGameSystem(field);
    void *gd   = (gsys != NULL) ? FN_GSYS_GetGameData(gsys) : NULL;
    bool zone_ok = (dn->active_mode != 0u && gd != NULL &&
                    FN_PlayerState_GetZoneID(FN_GameData_GetPlayerState(gd)) == dn->zone_id);
    if (!zone_ok) {
        if (FN_OV36_FieldSubscreen_IsReady(subscreen)) {
            FN_OV36_FieldSubscreen_RequestChg(subscreen, FIELD_SUBSCREEN_ID_DEFAULT);
        }
        return;
    }

    if (dn->species != 0u && (pw->loaded_species != dn->species || pw->loaded_form != dn->form)) {
        dexnav_panel_load_icon(pw, dn->species, dn->form);
        pw->last_sig = 0xFFFFFFFFu;
    }

    if (pw->loaded_species != 0u) {
        pw->anim_tick++;
        if (pw->anim_tick >= 8u) {
            pw->anim_tick = 0u;
            pw->anim_frame ^= 1u;
            dn_place_icon_tiles_4x4(5, 5, 8, (pw->anim_frame == 0u) ? DXNP_ICON_F0 : DXNP_ICON_F1, pw->icon_pal);
            FN_BGSystemQueueScriptLoad(5);
        }
    }

    EncounterState *es = (gd != NULL) ? FN_GameData_GetEncounterState(gd) : NULL;
    bool spot_active = (es != NULL && es->rareSpot.active != 0u);
    int dx = 0, dz = 0, dist = 0;
    if (spot_active) {
        GridPosition gpos;
        void *player = FN_OV36_Field_GetPlayer(field);
        void *actor  = FN_OV36_FieldPlayer_GetActor(player);
        FN_OV12_FieldActor_GetGPosition(actor, &gpos);
        dx = (int)es->rareSpot.x - (int)gpos.x;
        dz = (int)es->rareSpot.z - (int)gpos.z;
        int adx = (dx < 0) ? -dx : dx;
        int adz = (dz < 0) ? -dz : dz;
        dist = (adx >= adz) ? adx : adz;
    }

    u32 sig = ((u32)dn->species) ^ ((u32)dn->rolled << 12) ^ ((u32)dn->rolled_lv << 14) ^
              ((u32)dn->step_timer << 20) ^ ((u32)(dist & 15) << 25) ^
              ((u32)((dx > 0) ? 1u : ((dx < 0) ? 2u : 0u)) << 29) ^
              ((u32)((dz > 0) ? 1u : ((dz < 0) ? 2u : 0u)) << 30) ^
              ((u32)(spot_active ? 1u : 0u) << 31);
    if (sig != pw->last_sig) {
        pw->last_sig = sig;
        dexnav_panel_redraw(pw, field, dx, dz, dist, spot_active);
    }
}

void dxnp_terminate(FieldSubscreen *subscreen) {
    DexNavPanelWork *pw = (subscreen != NULL) ? (DexNavPanelWork *)subscreen->work : NULL;
    if (pw != NULL) {
        if (pw->close_sig_actor != NULL) FN_CellActor_Delete(pw->close_sig_actor);
        if (pw->close_sig_cell != 0u)    FN_CellActorSystem_FreeCellAnims(pw->close_sig_cell);
        if (pw->close_sig_chars != 0u)   FN_CellActorSystem_FreeChars(pw->close_sig_chars);
        if (pw->radar_pal != 0u)         FN_CellActorSystem_FreePltt(pw->radar_pal);

        for (int s = 0; s < 3; s++) {
            if (pw->star_actors[s] != NULL) FN_CellActor_Delete(pw->star_actors[s]);
        }
        if (pw->shiny_star != NULL) FN_CellActor_Delete(pw->shiny_star);
        if (pw->star_cell != 0u)    FN_CellActorSystem_FreeCellAnims(pw->star_cell);
        if (pw->star_chars != 0u)   FN_CellActorSystem_FreeChars(pw->star_chars);
        if (pw->star_pal != 0u)     FN_CellActorSystem_FreePltt(pw->star_pal);

        if (pw->close_btn != NULL) {
            FN_CellActor_Delete(pw->close_btn);
            pw->close_btn = NULL;
        }
        if (pw->close_cell != 0u)  FN_CellActorSystem_FreeCellAnims(pw->close_cell);
        if (pw->close_chars != 0u) FN_CellActorSystem_FreeChars(pw->close_chars);
        if (pw->close_pal != 0u)   FN_CellActorSystem_FreePltt(pw->close_pal);
        if (pw->obj_unit != NULL) {
            FN_CellActorUnit_Delete(pw->obj_unit);
            pw->obj_unit = NULL;
        }
        if (pw->info_window_init) {
            FN_InfoWindow_Exit();
            pw->info_window_init = false;
        }
        if (pw->str_buf != NULL) FN_StringBufFree(pw->str_buf);
        if (pw->font != NULL)    FN_FontFree(pw->font);
        if (pw->radar_hdr_win != NULL)  FN_BmpWindow_Free(pw->radar_hdr_win);
        if (pw->radar_stat_win != NULL) FN_BmpWindow_Free(pw->radar_stat_win);
        if (pw->hud_win != NULL)        FN_BmpWindow_Free(pw->hud_win);
        FN_HeapFree(pw);
        subscreen->work = NULL;
    }
    FN_BGSystemFreeFilledChar(4, 0, 0);
    for (u8 bg = 4u; bg <= 7u; bg++) {
        FN_BGSystemReleaseBG(bg);
        FN_BGSystemSetBGEnabled(bg, FALSE);
    }
    dn_G2S_BlendNone();
}

typedef struct {
    u32  magic;
    void (*init)(FieldSubscreen *, Bb2DexNavState *, u8 *);
    void (*update)(FieldSubscreen *, BOOL);
    void (*terminate)(FieldSubscreen *);
} DxnpHeader;

__attribute__((section(".dexnav_header"), used))
const DxnpHeader kDxnpHeader = {
    0x504E5844u, /* "DXNP" */
    dxnp_init,
    dxnp_update,
    dxnp_terminate,
};
