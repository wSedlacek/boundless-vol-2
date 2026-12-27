#include "bb2_dexnav.h"
#include "bb2_species_ids.h"
#include "bb2_collection.h"
#include "bb2_overworld.h"
#include "bb2_ui.h"

#include "types.h"
#include "app/ui/ui_touch_bar.h"
#include "constants/arc.h"
#include "constants/items.h"
#include "constants/species.h"
#include "constants/text_banks.h"
#include "constants/types.h"
#include "field/actor/actor.h"
#include "field/encounter/encounter.h"
#include "field/map/map.h"
#include "field/menu/menu_subscreen.h"
#include "field/player/player.h"
#include "field/player/player_state.h"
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
#include "gfl/net/net_gfl_net.h"
#include "gfl/task/task_proc_system.h"
#include "gfl/task/task_tcb.h"
#include "gfl/text/text_message_data.h"
#include "gfl/text/text_string_buffer.h"
#include "nitro/gx.h"
#include "nitro/hw.h"
#include "nitro/mi.h"
#include "pml/pml_pokemon_graphic.h"
#include "pml/pml_pokemon_icon.h"
#include "pml/pml_pokemon_party.h"
#include "pml/pml_pokemon_personal.h"
#include "system/game/game_data.h"
#include "system/game/game_system.h"
#include "system/save_data/save_data_bag.h"
#include "system/sound/sound_system.h"
#include "system/ui/ui_app_menu_common.h"
#include "system/ui/ui_app_task_menu.h"
#include "system/ui/ui_blink_palette_anim.h"
#include "system/ui/ui_gf_font.h"
#include "system/ui/ui_info_window.h"
#include "system/ui/ui_print_system.h"
#include "system/ui/ui_wipe.h"
#include "system/zone/zone_data.h"

#if defined(SDK_PORT_3DS)
#include "nitro_port_options.h"
#include "port_wide_layout.h"
#endif

#include <string.h>

/* ============================================================================
 * Shared Helpers & Constants
 * ============================================================================ */

#define RGB555(r, g, b) \
    ((u16)((((u32)(r) >> 3) & 31u) | ((((u32)(g) >> 3) & 31u) << 5) | ((((u32)(b) >> 3) & 31u) << 10)))

#define DEXNAV_SE_MOVE   0x0548u
#define DEXNAV_SE_SELECT 0x054Cu
#define DEXNAV_SE_CANCEL 0x0551u
#define DEXNAV_SE_CLOSE  0x0556u
#define DEXNAV_SE_FAIL   0x0557u
#define DEXNAV_SE_TAB    0x054Eu

/* Footprints archive IDs (matching src/app/pokedex/pokedex_info.c) */
#define ARCID_POKEMON_FOOTPRINT      165u
#define ARCID_POKEMON_FOOTPRINT_FORM 229u
#define FOOTPRINT_FORM_NONE          0xFFFFu

/* Official BW2 ARCID_FONT[5] palette colors (matching pokedex_info.c COLOR_LABEL / COLOR_TEXT):
 *   On light/white cards:   PRINT_COLOR(1, 2, 0)  = dark charcoal (90,82,82) + soft gray shadow (164,164,172)
 *   On dark charcoal bars:  PRINT_COLOR(15, 2, 0) = pure white (255,255,255) + visible silver shadow (164,164,172)
 *   Semantic accents (only on white cards, matching Summary/Battle):
 *     PRINT_COLOR(3, 4, 0)  = crimson red + soft coral shadow (Hidden Ability / low-step warning)
 *     PRINT_COLOR(5, 6, 0)  = cobalt blue + soft sky shadow   (Egg Move / Held Item highlight)
 */
#define DEX_COL_DARK        PRINT_COLOR(1, 2, 0)    /* Native BW2 dark ink + soft gray shadow on white card */
#define DEX_COL_RED         PRINT_COLOR(3, 4, 0)    /* Native BW2 crimson accent on white card */
#define DEX_COL_BLUE        PRINT_COLOR(5, 6, 0)    /* Native BW2 cobalt accent on white card */
#define DEX_COL_WHITE       PRINT_COLOR(15, 2, 0)   /* Exact pokedex_info.c COLOR_TEXT on dark charcoal bar */
#define DEX_COL_TASKBTN     PRINT_COLOR(14, 15, 3)  /* AppTaskMenuWindow native button text */

static char *append_str(char *dst, char *end, const char *src)
{
    while (*src != '\0' && dst < end) {
        *dst++ = *src++;
    }
    *dst = '\0';
    return dst;
}

static char *append_u32(char *dst, char *end, u32 val)
{
    char tmp[12];
    int n = 0;
    if (val == 0u) {
        tmp[n++] = '0';
    } else {
        while (val > 0u && n < 11) {
            tmp[n++] = (char)('0' + (val % 10u));
            val /= 10u;
        }
    }
    while (n > 0 && dst < end) {
        *dst++ = tmp[--n];
    }
    *dst = '\0';
    return dst;
}

static char *append_u32_pad3(char *dst, char *end, u32 val)
{
    if (val < 100u && dst < end) {
        *dst++ = '0';
    }
    if (val < 10u && dst < end) {
        *dst++ = '0';
    }
    return append_u32(dst, end, val);
}

static void load_ascii_strbuf(StringBuf *sb, const char *text)
{
    u16 buf[120];
    u32 n = 0u;
    while (text[n] != '\0' && n < 119u) {
        if (text[n] == '\n') {
            buf[n] = 0xFFFEu; /* Official GFL UTF-16 newline */
        } else {
            buf[n] = (u16)(uint8_t)text[n];
        }
        n++;
    }
    buf[n] = 0xFFFFu;
    GFL_StringBufLoadString(sb, buf);
}

static void draw_ascii(GFLBitmap *bmp, Font *font, StringBuf *sb, s16 x, s16 y, const char *text, u16 color)
{
    load_ascii_strbuf(sb, text);
    GFL_TextRendererDrawToBitmapEx(bmp, x, y, sb, font, color);
}

static s16 measure_ascii(Font *font, StringBuf *sb, const char *text)
{
    load_ascii_strbuf(sb, text);
    return (s16)GFL_FontGetBlockWidth(sb, font, 0);
}

static s16 draw_msg_id(GFLBitmap *bmp, Font *font, StringBuf *sb, s16 x, s16 y,
                       u16 text_bank, u32 msg_id, u16 color, HeapID heap_id)
{
    s16 width = 0;
    MessageData *md = GFL_MessageSystemLoadData(FALSE, ARCID_SYSTEM_MESSAGE, text_bank, heap_id);
    if (md == NULL) {
        return 0;
    }
    GFL_MessageDataLoadStringBuffer(md, msg_id, sb);
    width = (s16)GFL_FontGetBlockWidth(sb, font, 0);
    GFL_TextRendererDrawToBitmapEx(bmp, x, y, sb, font, color);
    GFL_MessageDataFree(md);
    return width;
}

static bool draw_pokedex_entry(GFLBitmap *bmp, Font *font, s16 x, s16 y,
                               u16 species, u8 form, u16 color, HeapID heap_id)
{
    MessageData *md = GFL_MessageSystemLoadData(FALSE, ARCID_SYSTEM_MESSAGE, TEXT_BANK_POKEDEX_ENTRIES, heap_id);
    if (md == NULL) {
        return false;
    }
    u32 msg_id = bb2_dex_entry_msg_id(species, form, species);
    bool drawn = false;
    if (msg_id > 0u && msg_id < GFL_MessageDataGetLineCount(md)) {
        StringBuf *entry_sb = GFL_MessageDataLoadStringBufferNew(md, msg_id);
        if (entry_sb != NULL) {
            if (GFL_FontGetBlockWidth(entry_sb, font, 0) > 0) {
                GFL_TextRendererDrawToBitmapEx(bmp, x, y, entry_sb, font, color);
                drawn = true;
            }
            GFL_StringBufFree(entry_sb);
        }
    }
    GFL_MessageDataFree(md);
    return drawn;
}

/* Load genuine AppMenuCommon bottom glossy touch bar onto rows 21..23 (4 tiles = 128 bytes) */
static void load_native_touch_bar_bg(u8 bg, u16 base_tile, u16 max_tiles, u8 pal_slot, HeapID heap_id)
{
    ArcTool *arc = GFL_ArcSystemCreateFileHandle(getUINarcIdx(), heap_id);
    if (arc == NULL) {
        return;
    }
    u32 pal_type = (bg < 4u) ? PALTYPE_MAIN_BG : PALTYPE_SUB_BG;
    GFL_G2DIOLoadArcNCLRDefault(arc, AppMenuCommon_GetBarBgPaletteFile(), pal_type,
                                (u32)pal_slot * 32u, 32u, heap_id);

    NNSG2dCharacterData *ch = NULL;
    void *ch_file = GFL_G2DIOReadBGNCGRArc(arc, AppMenuCommon_GetBarBgCharFile(), FALSE, &ch, heap_id);
    bool loaded_chars = false;
    if (ch_file != NULL && ch != NULL && ch->pRawData != NULL && ch->szByte <= (u32)max_tiles * 32u) {
        GFL_BGSystemLoadChar(bg, ch->pRawData, ch->szByte, base_tile);
        loaded_chars = true;
    }
    if (ch_file != NULL) {
        GFL_HeapFree(ch_file);
    }

    if (loaded_chars) {
        NNSG2dScreenData *scr = NULL;
        void *scr_file = GFL_G2DIOReadNSCRArc(arc, AppMenuCommon_GetBarScreenFile(), FALSE, &scr, heap_id);
        if (scr_file != NULL && scr != NULL) {
            const u16 *src = (const u16 *)scr->rawData;
            for (u32 ty = 21u; ty < 24u; ty++) {
                for (u32 tx = 0u; tx < 32u; tx++) {
                    u16 entry = src[ty * 32u + tx];
                    u16 flags = (u16)(entry & 0x0C00u);
                    u16 tid   = (u16)((entry & 0x03FFu) + base_tile);
                    GFL_BGSystemSetScriptTile(bg, tx, ty, (u16)(((u16)pal_slot << 12) | flags | tid));
                }
            }
            GFL_BGSystemLoadScript(bg);
        }
        if (scr_file != NULL) {
            GFL_HeapFree(scr_file);
        }
    }
    GFL_ArcToolFree(arc);
}

/* Official Pokémon 32x32 Icon helpers */
static void upload_pokeicon_palettes(u8 bg, ArcTool *icon_arc, u8 base_pal, u8 sil_pal,
                                     u16 sil_color, HeapID heap_id)
{
    NNSG2dPaletteData *pal_data = NULL;
    void *pal_file = GFL_G2DIOReadNCLRArc(icon_arc, PokemonIcon_GetPaletteFile(), &pal_data, heap_id);
    if (pal_file != NULL && pal_data != NULL && pal_data->pRawData != NULL) {
        const u16 *src = (const u16 *)pal_data->pRawData;
        GFL_BGSystemUploadStdPalette(bg, src, 3u * 32u, (u16)(base_pal * 32u));

        if (sil_pal < 16u) {
            u16 sil[16];
            sil[0] = 0u;
            for (int i = 1; i < 16; i++) {
                sil[i] = sil_color;
            }
            GFL_BGSystemUploadStdPalette(bg, sil, 32u, (u16)(sil_pal * 32u));
        }
    }
    if (pal_file != NULL) {
        GFL_HeapFree(pal_file);
    }
}

static void place_icon_tiles_4x4(u8 bg, u32 tx, u32 ty, u16 base_tile, u8 pal_slot)
{
    for (u32 r = 0u; r < 4u; r++) {
        for (u32 c = 0u; c < 4u; c++) {
            u16 map = (u16)(((u16)pal_slot << 12) | (base_tile + r * 4u + c));
            GFL_BGSystemSetScriptTile(bg, tx + c, ty + r, map);
        }
    }
}

static void load_pokeicon_frames(ArcTool *icon_arc, u16 species, u8 form, u8 bg,
                                 u32 dst_tile_f0, u32 dst_tile_f1, HeapID heap_id)
{
    NNSG2dCharacterData *ch = NULL;
    u32 file_id = PokemonParty_GetIconIndex(species, form, 0, FALSE);
    void *file = GFL_G2DIOReadOBJNCGRArc(icon_arc, file_id, FALSE, &ch, heap_id);
    if (file != NULL && ch != NULL && ch->pRawData != NULL) {
        const u8 *raw = (const u8 *)ch->pRawData;
        if (ch->szByte >= 0x200u) {
            GFL_BGSystemLoadChar(bg, raw, 0x200u, dst_tile_f0);
        }
        if (dst_tile_f1 != 0xFFFFFFFFu) {
            if (ch->szByte >= 0x400u) {
                GFL_BGSystemLoadChar(bg, raw + 0x200u, 0x200u, dst_tile_f1);
            } else if (ch->szByte >= 0x200u) {
                GFL_BGSystemLoadChar(bg, raw, 0x200u, dst_tile_f1);
            }
        }
    }
    if (file != NULL) {
        GFL_HeapFree(file);
    }
}

static u8 get_icon_palette_for_entry(const Bb2DexNavZoneEntry *e, u8 base_pal, u8 sil_pal)
{
    if (!e->caught && !e->seen) {
        return sil_pal;
    }
    u8 p = PokemonIcon_GetPalette(e->species, e->form, 0, FALSE);
    if (p > 2u) p = 0u;
    return (u8)(base_pal + p);
}

static u32 dexnav_get_footprint_form_file(u32 species, u32 form)
{
    if (species == SPECIES_GIRATINA && form == 1u) return 0u;
    if (species == SPECIES_SHAYMIN  && form == 1u) return 1u;
    if (species == SPECIES_KYUREM   && form == 1u) return 2u;
    if (species == SPECIES_KYUREM   && form == 2u) return 3u;
    if (species == SPECIES_KELDEO   && form == 1u) return 4u;
    if (species == SPECIES_TORNADUS && form == 1u) return 5u;
    if (species == SPECIES_THUNDURUS && form == 1u) return 6u;
    if (species == SPECIES_LANDORUS && form == 1u) return 7u;
    return FOOTPRINT_FORM_NONE;
}

/* ============================================================================
 * Part 1: Full-Screen DexNav App (First-Party BW2 Pokédex + Habitat UI)
 *
 * Top Screen (Sub Engine, 400x240 Widescreen) — Authentic BW2 Pokédex Detail:
 *   - Sub BG7 (prio 3): ARCID_POKEDEX_GRA[0x20] scrolling crimson grid (pal 0)
 *   - Sub BG6 (prio 2): ARCID_POKEDEX_GRA[0x29] metallic stage + white data card
 *                       + charcoal header & footer with yellow /// accents (pals 0..1)
 *   - Sub BG4 (prio 0): Full-screen transparent BmpWindow (pal 15 = ARCID_FONT[5])
 *   - Sub OBJ:
 *       * Full-size 96x96 Pokémon Front Sprite (silhouetted cleanly if unseen!)
 *       * Real Pokémon Footprint (ARCID_POKEMON_FOOTPRINT) in the footprint box
 *       * Full-color official Gen 5 Type Icons (AppMenuCommon)
 *       * Official Caught Poké Ball mark (ARCID_POKEDEX_GRA[53/57/63/73])
 *       * Official Shiny Star icon (AppMenuCommon MarkingIcon seq 12)
 *
 * Bottom Screen (Main Engine, Touch) — Authentic BW2 Pokédex Habitat List:
 *   - Main BG3 (prio 3): ARCID_POKEDEX_GRA[115] scrolling red/orange grid (pals 0,1,4)
 *   - Main BG2 (prio 2): ARCID_POKEDEX_GRA[128] official 5x4 Habitat List card
 *                        (Land pal 49 / Water pal 50 + BlinkPaletteAnim cursor!)
 *   - Main BG1 (prio 1): Official 32x32 2-frame Pokémon icons (pals 5..8)
 *                        + Official AppMenuCommon glossy bottom bar (pal 14)
 *   - Main BG0 (prio 0): Top white banner BmpWindow (pal 15 = ARCID_FONT[5])
 *                        + Official AppTaskMenuWindow "Search" button (pals 2..3)
 *   - Main OBJ:
 *       * Official Land & Water Habitat Tabs (ARCID_POKEDEX_GRA seq 16/19 & 17/20)
 *       * Official Caught Poké Ball & Seen marks per cell (seq 9 & 10)
 *       * Official Habitat Complete Stamp (seq 27) when all habitat species caught
 *       * Official AppMenuCommon Return [U] TouchBar button (x=232, y=168)
 * ============================================================================ */

#define DEXNAV_APP_HEAP HEAPID_TRAINER_CARD
#define DEXNAV_HAB_MAX_SLOTS 20u

enum {
    DEXNAV_SEQ_FADE_IN,
    DEXNAV_SEQ_MAIN,
    DEXNAV_SEQ_FLASH_SEARCH,
    DEXNAV_SEQ_FLASH_BACK,
    DEXNAV_SEQ_FADE_OUT,
};

typedef struct {
    GameSystem *gsys;
    GameData *game_data;
    HeapID heap_id;
    u32 seq;
    u32 anim_tick;
    u32 anim_frame;
    u32 scroll_tick;
    u32 alert_timer;
    char alert_text[48];

    uint16_t zone_id;
    uint32_t entry_count;
    uint32_t land_count;
    uint32_t water_count;
    Bb2DexNavZoneEntry entries[BB2_DEXNAV_MAX_ZONE_SPECIES];

    /* Active habitat tab: 0 = Land (mode 1), 1 = Water (mode 2) */
    u8 active_tab;
    uint32_t tab_count;
    uint32_t tab_entries[DEXNAV_HAB_MAX_SLOTS]; /* indices into entries[] */
    int32_t cursor;      /* index into tab_entries[0..tab_count-1] */
    int32_t prev_cursor;
    int32_t top_loaded_entry;

    ArcTool *icon_arc;
    ArcTool *pkmgra_arc;
    ArcTool *footprint_arc;
    ArcTool *footprint_form_arc;
    Font *font;
    StringBuf *str_buf;
    PrintQueue *print_queue;
    TCB *vblank_tcb;
    BlinkPaletteAnim *cell_blink;

    /* Main BG0 windows & AppTaskMenu "Search" button */
    BmpWindow *bot_banner_win;
    AppTaskMenuResource *task_res;
    AppTaskMenuItem search_item;
    AppTaskMenuWindow *search_btn;

    /* Sub BG4 full-screen transparent text window */
    BmpWindow *top_text_win;

    /* CellActorSystem unit */
    CellActorUnit *obj_unit;

    /* Main OBJ: Habitat marks/tabs/stamp + TouchBar Return [U] button */
    u32 hab_pal;
    u32 hab_chars;
    u32 hab_cell;
    CellActor *mark_actors[DEXNAV_HAB_MAX_SLOTS];
    CellActor *tab_land_actor;
    CellActor *tab_water_actor;
    CellActor *stamp_actor;

    u32 bar_pal;
    u32 bar_chars;
    u32 bar_cell;
    CellActor *return_btn;

    /* Sub OBJ: 96x96 Pokémon front sprite */
    u32 sprite_pal;
    u32 sprite_chars;
    u32 sprite_cell;
    CellActor *sprite_actor;

    /* Sub OBJ: Official Pokémon Footprint */
    u32 fp_pal;
    u32 fp_cell_old;
    u32 fp_cell_new;
    u32 fp_chars;
    CellActor *fp_actor;

    /* Sub OBJ: Official Gen 5 Type Icons (full color!) */
    u32 type_pal;
    u32 type_cell;
    u32 type_chars[2];
    CellActor *type_actors[2];
    u8 loaded_types[2];

    /* Sub OBJ: Official Shiny Star + Caught Poké Ball on top card */
    u32 mark_sub_pal;
    u32 mark_sub_chars;
    u32 mark_sub_cell;
    CellActor *shiny_star_actor;

    u32 top_hab_pal;
    u32 top_hab_chars;
    u32 top_hab_cell;
    CellActor *top_ball_actor;
} DexNavAppWork;

static const BGSystemVRAMConfig kDexNavVRAMConfig = {
    GX_VRAM_BG_128_A,  GX_VRAM_BGEXTPLTT_NONE,  GX_VRAM_SUB_BG_128_C,        GX_VRAM_SUB_BGEXTPLTT_NONE,
    GX_VRAM_OBJ_128_B, GX_VRAM_OBJEXTPLTT_NONE, GX_VRAM_SUB_OBJ_128_D,       GX_VRAM_SUB_OBJEXTPLTT_NONE,
    GX_VRAM_TEX_NONE,  GX_VRAM_TEXPLTT_NONE,    GX_OBJVRAMMODE_CHAR_1D_128K, GX_OBJVRAMMODE_CHAR_1D_128K,
};

#if defined(SDK_PORT_3DS)
/* Bottom Screen (Main Engine): authentic 4:3 centered Pokédex Habitat List */
static const short kDexNavWideMain[][8] = {
    WIDE_MOVE(WIDE_BG(0) | WIDE_BG(1) | WIDE_BG(2) | WIDE_BG(3), 0, 256, 0, 256, 0),
    WIDE_OBJS(0, 192, -128, 384, 0),
};

/* Top Screen (Sub Engine, 400x240 Widescreen): seamless Pokédex Detail Scanner!
 *  - BG3 (Sub BG7): Scrolling crimson Pokédex grid wraps edge-to-edge via WIDE_SHOW
 *  - BG2 (Sub BG6): Top charcoal header docks /// left & angle right; middle silver
 *                   stage extends left & right seamlessly; dark footer spans full 400px!
 *  - BG0 (Sub BG4): Header text docks left with header bar; card & footer text centered. */
static const short kDexNavWideSub[][8] = {
    /* Scrolling crimson grid (Sub BG7 = WIDE_BG(3)) fills all 400px seamlessly */
    WIDE_SHOW(WIDE_BG(3), 0, 192, 0, 256, 0),

    /* Top header bar (y=0..24): dock /// & title left, angled corner & shiny odds right */
    WIDE_MOVE(WIDE_BG(2), 0, 24, 0, 224, -32),
    WIDE_MOVE(WIDE_BG(2), 0, 24, 224, 256, 32),
    WIDE_FILL(WIDE_BG(2), 0, 24, 192, 256, 160),
    WIDE_MOVE(WIDE_BG(0), 0, 24, 0, 176, -32),
    WIDE_MOVE(WIDE_BG(0), 0, 24, 176, 256, 32),

    /* Middle metallic stage & white info card (y=24..128): center card, extend clean stage edges */
    WIDE_COPY(WIDE_BG(2), 24, 128, 48, 64, -80),
    WIDE_COPY(WIDE_BG(2), 24, 128, 48, 64, -64),
    WIDE_FILL(WIDE_BG(2), 24, 128, 256, 288, 252),
    WIDE_MOVE(WIDE_BG(2), 24, 128, 0, 256, 0),
    WIDE_MOVE(WIDE_BG(0), 24, 128, 0, 256, 0),

    /* Bottom charcoal footer (y=128..192): keep single native /// decal, extend clean red+charcoal */
    WIDE_FILL(WIDE_BG(2), 128, 192, -32, 0, 8),
    WIDE_MOVE(WIDE_BG(2), 128, 192, 0, 256, 0),
    WIDE_FILL(WIDE_BG(2), 128, 192, 256, 288, 252),
    WIDE_MOVE(WIDE_BG(0), 128, 192, 0, 256, 0),

    /* Top header Shiny Star docks right with odds; card & specimen stage sprites stay centered */
    WIDE_OBJS(0, 24, 0, 256, 32),
    WIDE_OBJS(24, 192, -128, 384, 0),
};
#endif

static void dexnav_app_vblank(TCB *tcb, void *data)
{
    (void)tcb;
    (void)data;
    GFL_BGSystemUpdate();
    CellActorSystem_VBlank();
}

static const Bb2DexNavZoneEntry *dexnav_app_current_entry(const DexNavAppWork *w)
{
    if (w->tab_count == 0u || w->cursor < 0 || (uint32_t)w->cursor >= w->tab_count) {
        return NULL;
    }
    return &w->entries[w->tab_entries[w->cursor]];
}

static void dexnav_app_free_top_sprite(DexNavAppWork *w)
{
    if (w->sprite_actor != NULL) {
        CellActor_Delete(w->sprite_actor);
        w->sprite_actor = NULL;
    }
    if (w->sprite_pal != 0u) {
        CellActorSystem_FreePltt(w->sprite_pal);
        w->sprite_pal = 0u;
    }
    if (w->sprite_chars != 0u) {
        CellActorSystem_FreeChars(w->sprite_chars);
        w->sprite_chars = 0u;
    }
    if (w->sprite_cell != 0u) {
        CellActorSystem_FreeCellAnims(w->sprite_cell);
        w->sprite_cell = 0u;
    }
}

static void dexnav_app_free_top_footprint(DexNavAppWork *w)
{
    if (w->fp_actor != NULL) {
        CellActor_Delete(w->fp_actor);
        w->fp_actor = NULL;
    }
    if (w->fp_chars != 0u) {
        CellActorSystem_FreeChars(w->fp_chars);
        w->fp_chars = 0u;
    }
}

static void dexnav_app_load_top_sprite_and_fp(DexNavAppWork *w, const Bb2DexNavZoneEntry *e)
{
    dexnav_app_free_top_sprite(w);
    dexnav_app_free_top_footprint(w);
    if (e == NULL || w->pkmgra_arc == NULL || w->obj_unit == NULL) {
        return;
    }

    /* Full-size 96x96 official Gen 5 Pokémon front sprite on Sub OBJ (slot 0) */
    w->sprite_chars = PokemonGraphic_LoadCellActorChars(
        w->pkmgra_arc, e->species, e->form, 0, FALSE,
        POKEMON_GRAPHIC_DIRECTION_FRONT, FALSE, 0u, CELL_ACTOR_VRAM_SUB, w->heap_id);
    w->sprite_pal = PokemonGraphic_LoadCellActorPalette(
        w->pkmgra_arc, e->species, e->form, 0, FALSE,
        POKEMON_GRAPHIC_DIRECTION_FRONT, FALSE, CELL_ACTOR_VRAM_SUB, 0u, w->heap_id);
    w->sprite_cell = PokemonGraphic_LoadCellActorCellAnims(
        e->species, e->form, 0, FALSE,
        POKEMON_GRAPHIC_DIRECTION_FRONT, FALSE, 2u /* 128K */, CELL_ACTOR_VRAM_SUB, w->heap_id);

    /* Silhouette unseen species cleanly by replacing Sub OBJ palette slot 0 */
    if (!e->caught && !e->seen) {
        u16 sil[16];
        sil[0] = 0u;
        for (int i = 1; i < 16; i++) {
            sil[i] = RGB555(36, 40, 48);
        }
        GXS_LoadOBJPltt(sil, 0u, sizeof(sil));
    }

    CellActorSetup setup;
    memset(&setup, 0, sizeof(setup));
    setup.x = 50; /* Official Pokédex Detail stage center (0x32, 0x48) */
    setup.y = 72;
    setup.priority = 1;
    setup.bgPriority = 1;
    w->sprite_actor = CellActor_Create(w->obj_unit, w->sprite_chars, w->sprite_pal, w->sprite_cell,
                                       &setup, CELL_ACTOR_SURFACE_SUB, w->heap_id);
    if (w->sprite_actor != NULL) {
        if (PML_PersonalGetParamSingle(e->species, e->form, PERSONAL_NO_FLIP) == 0u) {
            CellActor_SetFlip(w->sprite_actor, 1, TRUE);
        }
    }

    /* Official Pokémon Footprint inside the official Pokédex Detail footprint box (120, 88) */
    if ((e->caught || e->seen) && e->species >= 1u && e->species <= 649u &&
        w->footprint_arc != NULL && w->fp_pal != 0u) {
        u32 form_file = dexnav_get_footprint_form_file(e->species, e->form);
        if (form_file == FOOTPRINT_FORM_NONE) {
            w->fp_chars = CellActorSystem_LoadChars(w->footprint_arc, e->species + 5u, TRUE,
                                                    CELL_ACTOR_VRAM_SUB, w->heap_id);
        } else if (w->footprint_form_arc != NULL) {
            w->fp_chars = CellActorSystem_LoadChars(w->footprint_form_arc, form_file, TRUE,
                                                    CELL_ACTOR_VRAM_SUB, w->heap_id);
        }
        if (w->fp_chars != 0u) {
            u32 cell_anim = (e->species <= SPECIES_ARCEUS && form_file != FOOTPRINT_FORM_NONE)
                            ? w->fp_cell_old : w->fp_cell_new;
            memset(&setup, 0, sizeof(setup));
            setup.x = 120;
            setup.y = 88;
            setup.priority = 1;
            setup.bgPriority = 1;
            w->fp_actor = CellActor_Create(w->obj_unit, w->fp_chars, w->fp_pal, cell_anim,
                                           &setup, CELL_ACTOR_SURFACE_SUB, w->heap_id);
        }
    }
}

/* Load full-color official Gen 5 Type Icon(s) onto Sub OBJ using relative palette offset (TRUE!) */
static void dexnav_app_set_type_icons(DexNavAppWork *w, u8 t1, u8 t2, bool visible)
{
    u8 types[2] = { t1, (t2 == t1) ? (u8)TYPE_NULL : t2 };
    ArcTool *ui_arc = NULL;

    for (int s = 0; s < 2; s++) {
        if (!visible || types[s] >= TYPE_NULL) {
            if (w->type_actors[s] != NULL) {
                CellActor_SetVisible(w->type_actors[s], FALSE);
            }
            continue;
        }
        if (w->loaded_types[s] != types[s] || w->type_actors[s] == NULL) {
            if (w->type_actors[s] != NULL) {
                CellActor_Delete(w->type_actors[s]);
                w->type_actors[s] = NULL;
            }
            if (w->type_chars[s] != 0u) {
                CellActorSystem_FreeChars(w->type_chars[s]);
                w->type_chars[s] = 0u;
            }
            if (ui_arc == NULL) {
                ui_arc = GFL_ArcSystemCreateFileHandle(getUINarcIdx(), w->heap_id);
            }
            if (ui_arc != NULL) {
                w->type_chars[s] = CellActorSystem_LoadChars(
                    ui_arc, AppMenuCommon_GetTypeIconCharFile(types[s]), FALSE,
                    CELL_ACTOR_VRAM_SUB, w->heap_id);
                CellActorSetup setup;
                memset(&setup, 0, sizeof(setup));
                setup.x = (s16)(168 + s * 40);
                setup.y = 80;
                setup.priority = 1;
                setup.bgPriority = 0;
                w->type_actors[s] = CellActor_Create(w->obj_unit, w->type_chars[s], w->type_pal, w->type_cell,
                                                     &setup, CELL_ACTOR_SURFACE_SUB, w->heap_id);
                if (w->type_actors[s] != NULL) {
                    /* Official Gen 5 + Boundless Fairy 18-type palette indices (0..2 inside type_pal @ 0x40) */
                    static const u8 kTypePal[18] = {
                        0, 0, 1, 1, 0, 0, 2, 1, 0, 0, 1, 2, 0, 1, 1, 2, 0, 2
                    };
                    u8 pal_idx = (types[s] < 18u) ? kTypePal[types[s]] : 0u;
                    CellActor_SetPalette(w->type_actors[s], pal_idx, CELL_ACTOR_PALETTE_ADD);
                }
                w->loaded_types[s] = types[s];
            }
        }
        if (w->type_actors[s] != NULL) {
            CellActor_SetVisible(w->type_actors[s], TRUE);
        }
    }
    if (ui_arc != NULL) {
        GFL_ArcToolFree(ui_arc);
    }
}

/* Redraw Bottom Screen top white banner (selected Pokémon name + habitat + caught progress) */
static void dexnav_app_redraw_bottom_banner(DexNavAppWork *w)
{
    GFLBitmap *bmp = BmpWindow_GetBitmap(w->bot_banner_win);
    GFL_BitmapFill(bmp, 0u);

    const Bb2DexNavZoneEntry *e = dexnav_app_current_entry(w);

    /* Count caught in active habitat tab */
    uint32_t tab_caught = 0u;
    for (uint32_t i = 0u; i < w->tab_count; i++) {
        if (w->entries[w->tab_entries[i]].caught) {
            tab_caught++;
        }
    }

    if (e == NULL) {
        draw_ascii(bmp, w->font, w->str_buf, 10, 10, "No wild Pokemon in this area.", DEX_COL_DARK);
    } else {
        /* Line 1 (y=4): Selected Pokémon Name (or ??? if unseen) */
        if (e->caught || e->seen) {
            draw_msg_id(bmp, w->font, w->str_buf, 10, 4, TEXT_BANK_SPECIES_NAMES,
                        e->species, DEX_COL_DARK, w->heap_id);
        } else {
            draw_ascii(bmp, w->font, w->str_buf, 10, 4, "???", DEX_COL_DARK);
        }

        /* Line 2 (y=20): Habitat kind & Caught progress (calm native dark ink on white banner) */
        const char *hab_lbl = (w->active_tab == 0u) ? "Grass / Cave" : "Water / Surf";
        draw_ascii(bmp, w->font, w->str_buf, 10, 20, hab_lbl, DEX_COL_DARK);

        char cnt_buf[32];
        char *p = append_str(cnt_buf, cnt_buf + sizeof(cnt_buf) - 1, "Caught ");
        p = append_u32(p, cnt_buf + sizeof(cnt_buf) - 1, tab_caught);
        p = append_str(p, cnt_buf + sizeof(cnt_buf) - 1, "/");
        append_u32(p, cnt_buf + sizeof(cnt_buf) - 1, w->tab_count);
        s16 cw = measure_ascii(w->font, w->str_buf, cnt_buf);
        s16 right_x = (tab_caught == w->tab_count && w->tab_count > 0u) ? 202 : 230;
        draw_ascii(bmp, w->font, w->str_buf, (s16)(right_x - cw), 20, cnt_buf, DEX_COL_DARK);
    }

    /* Official Habitat Complete Stamp (seq 27) when all species in this habitat are caught */
    if (w->stamp_actor != NULL) {
        bool complete = (w->tab_count > 0u && tab_caught == w->tab_count);
        CellActor_SetVisible(w->stamp_actor, complete);
    }

    BmpWindow_Transfer(w->bot_banner_win);
}

/* Redraw Top Screen Pokédex Scanner (400x240 widescreen, 96x96 sprite + footprint + types + stats) */
static void dexnav_app_redraw_top(DexNavAppWork *w)
{
    GFLBitmap *bmp = BmpWindow_GetBitmap(w->top_text_win);
    GFL_BitmapFill(bmp, 0u);

    /* ---- Top Dark Charcoal Header Bar (y=0..23, exact pokedex_info.c white+silver shadow) ---- */
    {
        s16 prefix_w = measure_ascii(w->font, w->str_buf, "DEXNAV - ");
        draw_ascii(bmp, w->font, w->str_buf, 26, 4, "DEXNAV - ", DEX_COL_WHITE);
        draw_msg_id(bmp, w->font, w->str_buf, (s16)(26 + prefix_w), 4, TEXT_BANK_PLACE_NAMES,
                    ZoneData_GetPlaceNameID(w->zone_id), DEX_COL_WHITE, w->heap_id);
    }

    const Bb2DexNavZoneEntry *e = dexnav_app_current_entry(w);
    int32_t entry_idx = (e != NULL) ? (int32_t)w->tab_entries[w->cursor] : -1;

    if (entry_idx != w->top_loaded_entry) {
        w->top_loaded_entry = entry_idx;
        dexnav_app_load_top_sprite_and_fp(w, e);
    }

    if (w->top_ball_actor != NULL) {
        CellActor_SetVisible(w->top_ball_actor, (e != NULL && e->caught));
    }

    char buf[64];
    char *p;
    char *end = buf + sizeof(buf) - 1;

    if (e == NULL) {
        dexnav_app_set_type_icons(w, TYPE_NULL, TYPE_NULL, false);
        if (w->shiny_star_actor != NULL) {
            CellActor_SetVisible(w->shiny_star_actor, FALSE);
        }
        draw_ascii(bmp, w->font, w->str_buf, 144, 48, "No Wild Pokemon", DEX_COL_DARK);
        draw_ascii(bmp, w->font, w->str_buf, 144, 68, "Move to a route", DEX_COL_DARK);
        draw_ascii(bmp, w->font, w->str_buf, 144, 84, "or cave to scan.", DEX_COL_DARK);
        draw_ascii(bmp, w->font, w->str_buf, 18, 152, "No wild Pokemon inhabit this area.", DEX_COL_WHITE);
        BmpWindow_Transfer(w->top_text_win);
        return;
    }

    /* ---- Right White Pokédex Detail Card (x=128..247, y=32..135) ---- */
    /* Row 1 (y=35): National # + Species Name (with Caught Poké Ball OBJ at x=136, y=40) */
    if (e->caught || e->seen) {
        u16 national_dex = bb2_rom_species_to_national_dex(e->species);
        if (national_dex == 0u) {
            national_dex = e->species;
        }
        p = append_str(buf, end, "#");
        append_u32_pad3(p, end, national_dex);
        draw_ascii(bmp, w->font, w->str_buf, 144, 35, buf, DEX_COL_DARK);
        draw_msg_id(bmp, w->font, w->str_buf, (national_dex >= 1000u) ? 184 : 178, 35, TEXT_BANK_SPECIES_NAMES,
                    e->species, DEX_COL_DARK, w->heap_id);
    } else {
        draw_ascii(bmp, w->font, w->str_buf, 144, 35, "#???  ???", DEX_COL_DARK);
    }

    /* Row 2 (y=51): Habitat & Wild Level Range (calm native dark ink on white card) */
    p = append_str(buf, end, (e->mode == 1u) ? "Land   Lv." : "Water  Lv.");
    p = append_u32(p, end, e->min_lv);
    if (e->max_lv != e->min_lv) {
        p = append_str(p, end, "-");
        append_u32(p, end, e->max_lv);
    }
    draw_ascii(bmp, w->font, w->str_buf, 144, 51, buf, DEX_COL_DARK);

    /* Row 3 (y=68..92): Official Full-Color Gen 5 Type Icons (or Unseen indicator) */
    if (e->caught || e->seen) {
        u8 t1 = (u8)PML_PersonalGetParamSingle(e->species, e->form, PERSONAL_TYPE_1);
        u8 t2 = (u8)PML_PersonalGetParamSingle(e->species, e->form, PERSONAL_TYPE_2);
        dexnav_app_set_type_icons(w, t1, t2, true);
    } else {
        dexnav_app_set_type_icons(w, TYPE_NULL, TYPE_NULL, false);
        draw_ascii(bmp, w->font, w->str_buf, 152, 73, "Unseen Pokemon", DEX_COL_DARK);
    }

    /* Rows 4 & 5 (y=100 & y=116): Two silver-underlined DexNav stat rows */
    uint16_t slv = bb2_dexnav_get_search_level(e->species);
    uint16_t chain = (bb2_dexnav_get_chain_species() == e->species) ? bb2_dexnav_get_chain_count() : 0u;

    draw_ascii(bmp, w->font, w->str_buf, 144, 99, "Search Lv.", DEX_COL_DARK);
    append_u32(buf, end, slv);
    s16 vw = measure_ascii(w->font, w->str_buf, buf);
    draw_ascii(bmp, w->font, w->str_buf, (s16)(240 - vw), 99, buf, DEX_COL_DARK);

    draw_ascii(bmp, w->font, w->str_buf, 144, 115, "Chain", DEX_COL_DARK);
    append_u32(buf, end, chain);
    vw = measure_ascii(w->font, w->str_buf, buf);
    draw_ascii(bmp, w->font, w->str_buf, (s16)(240 - vw), 115, buf, DEX_COL_DARK);

    /* ---- Top-Right Header Shiny Odds (★ 1/4200, right-docked in header charcoal bar) ---- */
    bool show_shiny = bb2_col_is_shiny_odds() && (w->game_data != NULL);
    if (show_shiny) {
        bool has_charm = false;
        BagSave *bag = GameData_GetBag(w->game_data);
        if (bag != NULL) {
            has_charm = BagSave_CheckAmount(bag, ITEM_SHINY_CHARM, 1, w->heap_id) != FALSE;
        }
        uint32_t next_slv = (slv < 999u) ? (uint32_t)slv + 1u : 999u;
        uint32_t next_ch  = (chain < 999u) ? (uint32_t)chain + 1u : 999u;
        uint32_t denom = bb2_col_dexnav_calc_shiny_denom((uint16_t)next_slv, next_ch,
                                                         has_charm ? 3u : 1u, has_charm);
        p = append_str(buf, end, "1/");
        append_u32(p, end, denom);
        s16 sw = measure_ascii(w->font, w->str_buf, buf);
        s16 sx = (s16)(220 - sw);
        draw_ascii(bmp, w->font, w->str_buf, sx, 4, buf, DEX_COL_WHITE);
        if (w->shiny_star_actor != NULL) {
            CellActorPosition pos;
            pos.x = (s16)(sx - 8);
            pos.y = 9;
            CellActor_SetSurfacePosition(w->shiny_star_actor, &pos, CELL_ACTOR_SURFACE_SUB);
            CellActor_SetVisible(w->shiny_star_actor, TRUE);
        }
    } else if (w->shiny_star_actor != NULL) {
        CellActor_SetVisible(w->shiny_star_actor, FALSE);
    }

    /* ---- Bottom Dark Charcoal Pokédex Entry Box (y=140..188, exact pokedex_info.c layout) ---- */
    if (w->alert_timer > 0u) {
        draw_ascii(bmp, w->font, w->str_buf, 18, 150, w->alert_text, DEX_COL_WHITE);
    } else {
        Bb2DexNavState *dn = bb2_dexnav_get_state();
        if (dn->status == 1u) {
            draw_ascii(bmp, w->font, w->str_buf, 18, 150, "It got away! Your chain was broken.", DEX_COL_WHITE);
        } else if (dn->status == 2u) {
            draw_ascii(bmp, w->font, w->str_buf, 18, 150, "It couldn't be found nearby. Try moving!", DEX_COL_WHITE);
        } else if (dn->status == 3u) {
            draw_ascii(bmp, w->font, w->str_buf, 18, 150, "You ran away. Your chain was broken.", DEX_COL_WHITE);
        } else if (e->caught || e->seen) {
            if (!draw_pokedex_entry(bmp, w->font, 18, 141, e->species, e->form, DEX_COL_WHITE, w->heap_id)) {
                draw_ascii(bmp, w->font, w->str_buf, 18, 152, "Detected in this area's habitat.", DEX_COL_WHITE);
            }
        } else {
            draw_ascii(bmp, w->font, w->str_buf, 18, 148,
                       "No data recorded for this Pokemon yet.\nSearch the area to investigate.",
                       DEX_COL_WHITE);
        }
    }

    BmpWindow_Transfer(w->top_text_win);
}

/* Refresh Main BG2 official Habitat List cell palettes (9=filled, 10=cursor blink, 11=empty) */
static void dexnav_app_refresh_habitat_cells(DexNavAppWork *w)
{
    for (uint32_t cell = 0u; cell < DEXNAV_HAB_MAX_SLOTS; cell++) {
        u8 x = (u8)((cell % 5u) * 5u + 4u);
        u8 y = (u8)((cell / 5u) * 4u + 6u);
        u8 pal = 11u; /* Empty slot */
        if (cell < w->tab_count) {
            pal = ((int32_t)cell == w->cursor) ? 10u : 9u;
        }
        GFL_BGSystemSetScriptPaletteNumber(2, x, y, 5, 4, pal);
    }
    GFL_BGSystemQueueScriptLoad(2);
}

/* Bounce the currently selected Pokémon icon on Main BG1 */
static void dexnav_app_update_selected_anim(DexNavAppWork *w)
{
    if (w->tab_count == 0u || w->cursor < 0 || (uint32_t)w->cursor >= w->tab_count) {
        return;
    }
    if (w->prev_cursor >= 0 && w->prev_cursor != w->cursor && (uint32_t)w->prev_cursor < w->tab_count) {
        uint32_t p = (uint32_t)w->prev_cursor;
        u32 tx = (p % 5u) * 5u + 4u;
        u32 ty = (p / 5u) * 4u + 5u;
        u16 f0 = (u16)(16u + p * 32u);
        place_icon_tiles_4x4(1, tx, ty, f0, get_icon_palette_for_entry(&w->entries[w->tab_entries[p]], 5u, 8u));
    }
    w->prev_cursor = w->cursor;

    uint32_t cur = (uint32_t)w->cursor;
    u32 tx = (cur % 5u) * 5u + 4u;
    u32 ty = (cur / 5u) * 4u + 5u;
    u16 f0 = (u16)(16u + cur * 32u);
    u16 tile = (w->anim_frame == 0u) ? f0 : (u16)(f0 + 16u);
    place_icon_tiles_4x4(1, tx, ty, tile, get_icon_palette_for_entry(&w->entries[w->tab_entries[cur]], 5u, 8u));
    GFL_BGSystemQueueScriptLoad(1);
}

/* Switch between Land (tab 0) and Water (tab 1) Habitat List views cleanly */
static void dexnav_app_populate_tab(DexNavAppWork *w, u8 tab, int32_t select_entry_idx)
{
    w->active_tab = tab;
    w->tab_count = 0u;
    w->cursor = 0;
    w->prev_cursor = -1;
    w->anim_tick = 0u;
    w->anim_frame = 0u;

    u8 wanted_mode = (tab == 0u) ? 1u : 2u;
    for (uint32_t i = 0u; i < w->entry_count && w->tab_count < DEXNAV_HAB_MAX_SLOTS; i++) {
        if (w->entries[i].mode == wanted_mode) {
            if ((int32_t)i == select_entry_idx) {
                w->cursor = (int32_t)w->tab_count;
            }
            w->tab_entries[w->tab_count++] = i;
        }
    }

    /* Load official Land (file 49, pals 9..11) or Water (file 50, pals 0..2) Habitat palette */
    ArcTool *pd_arc = GFL_ArcSystemCreateFileHandle(ARCID_POKEDEX_GRA, w->heap_id);
    if (pd_arc != NULL) {
        if (tab == 0u) {
            GFL_G2DIOLoadArcNCLR(pd_arc, 49u, PALTYPE_MAIN_BG, 0x120u, 0x120u, 0x60u, w->heap_id);
        } else {
            GFL_G2DIOLoadArcNCLR(pd_arc, 50u, PALTYPE_MAIN_BG, 0x000u, 0x120u, 0x60u, w->heap_id);
        }
        /* Reload official BlinkPaletteAnim pulsing glow on cursor cell palette 10 (offset 0xA0) */
        if (w->cell_blink != NULL) {
            BlinkPaletteAnim_Free(w->cell_blink);
            w->cell_blink = NULL;
        }
        w->cell_blink = BlinkPaletteAnim_Create(0xA0u, 5u, 2u, w->heap_id);
        if (w->cell_blink != NULL) {
            if (tab == 0u) {
                BlinkPaletteAnim_SetPaletteBufferArcTool(w->cell_blink, pd_arc, 49u, 0x90u, 0xA0u);
            } else {
                BlinkPaletteAnim_SetPaletteBufferArcTool(w->cell_blink, pd_arc, 50u, 0x00u, 0x10u);
            }
        }
        GFL_ArcToolFree(pd_arc);
    }

    /* Clear icon area (rows 0..20) on Main BG1 while preserving bottom touch bar (rows 21..23) */
    GFL_BGSystemFillScriptArea(1, 0, 0, 0, 32, 21, 0);

    /* Load 2-frame icons into Main BG1 tiles 16..655 & update Caught/Seen OBJ marks */
    for (uint32_t cell = 0u; cell < DEXNAV_HAB_MAX_SLOTS; cell++) {
        if (cell < w->tab_count) {
            const Bb2DexNavZoneEntry *e = &w->entries[w->tab_entries[cell]];
            u32 tx = (cell % 5u) * 5u + 4u;
            u32 ty = (cell / 5u) * 4u + 5u;
            u16 f0 = (u16)(16u + cell * 32u);
            u16 f1 = (u16)(f0 + 16u);
            load_pokeicon_frames(w->icon_arc, e->species, e->form, 1, f0, f1, w->heap_id);
            place_icon_tiles_4x4(1, tx, ty, f0, get_icon_palette_for_entry(e, 5u, 8u));

            if (w->mark_actors[cell] != NULL) {
                if (e->caught) {
                    CellActor_SetSequence(w->mark_actors[cell], 9);
                    CellActor_SetVisible(w->mark_actors[cell], TRUE);
                } else if (e->seen) {
                    CellActor_SetSequence(w->mark_actors[cell], 10);
                    CellActor_SetVisible(w->mark_actors[cell], TRUE);
                } else {
                    CellActor_SetVisible(w->mark_actors[cell], FALSE);
                }
            }
        } else if (w->mark_actors[cell] != NULL) {
            CellActor_SetVisible(w->mark_actors[cell], FALSE);
        }
    }
    GFL_BGSystemQueueScriptLoad(1);

    /* Update official Land / Water Habitat Tab OBJ states (active seq 19/20, inactive 16/17) */
    if (w->tab_land_actor != NULL) {
        CellActor_SetVisible(w->tab_land_actor, w->land_count > 0u);
        CellActor_SetSequence(w->tab_land_actor, (tab == 0u) ? 19 : 16);
    }
    if (w->tab_water_actor != NULL) {
        CellActor_SetVisible(w->tab_water_actor, w->water_count > 0u);
        CellActor_SetSequence(w->tab_water_actor, (tab == 1u) ? 20 : 17);
    }

    if (w->search_btn != NULL) {
        AppTaskMenuWindow_SetActive(w->search_btn, w->tab_count > 0u);
    }

    dexnav_app_refresh_habitat_cells(w);
    dexnav_app_redraw_bottom_banner(w);
    dexnav_app_redraw_top(w);
    dexnav_app_update_selected_anim(w);
}

static bool dexnav_app_begin_search(DexNavAppWork *w)
{
    const Bb2DexNavZoneEntry *e = dexnav_app_current_entry(w);
    if (e == NULL) {
        GFL_SoundSEPlay(DEXNAV_SE_FAIL);
        return false;
    }

    Bb2DexNavState *dn = bb2_dexnav_get_state();
    if (bb2_dexnav_get_chain_species() != e->species) {
        bb2_dexnav_reset_chain();
    }
    dn->species = e->species;
    dn->form = e->form;
    dn->min_lv = e->min_lv;
    dn->max_lv = e->max_lv;
    dn->zone_id = w->zone_id;
    dn->active_mode = e->mode;
    dn->last_mode = e->mode;
    dn->pending_spawn = 1u;
    dn->rolled = 0u;
    dn->status = 0u;
    dn->egg_move_file = bb2_dexnav_lookup_egg_move_file(e->species);
    dn->saved_gsys = w->gsys;

    GFL_SoundSEPlay(DEXNAV_SE_SELECT);
    if (w->search_btn != NULL) {
        AppTaskMenuWindow_SetFlashing(w->search_btn, TRUE);
        w->seq = DEXNAV_SEQ_FLASH_SEARCH;
    } else {
        GFL_WipeSet(WIPE_MODE_BOTH, WIPE_TYPE_FADE_OUT, WIPE_TYPE_FADE_OUT, WIPE_COLOR_BLACK, 6, 1, w->heap_id);
        w->seq = DEXNAV_SEQ_FADE_OUT;
    }
    return true;
}

static void dexnav_app_init_obj(DexNavAppWork *w)
{
    CellActorSystem_Create(&gCellActorSystemSetupSplitScreens, &kDexNavVRAMConfig, w->heap_id);
    w->obj_unit = CellActorUnit_Create(64, 0, w->heap_id);
    CellActorUnit_UseSystemRenderer(w->obj_unit);
    GFL_BGSystemSetBGEnabledA(GX_PLANEMASK_OBJ, TRUE);
    GFL_BGSystemSetBGEnabledB(GX_PLANEMASK_OBJ, TRUE);

    /* Main OBJ: Official Pokédex Habitat List sprites (marks, tabs, complete stamp) */
    ArcTool *pd_arc = GFL_ArcSystemCreateFileHandle(ARCID_POKEDEX_GRA, w->heap_id);
    if (pd_arc != NULL) {
        w->hab_pal   = CellActorSystem_LoadPlttRange(pd_arc, 53u, CELL_ACTOR_VRAM_MAIN, 0u, 0u, 8u, w->heap_id);
        w->hab_chars = CellActorSystem_LoadChars(pd_arc, 57u, FALSE, CELL_ACTOR_VRAM_MAIN, w->heap_id);
        w->hab_cell  = CellActorSystem_LoadCellAnims(pd_arc, 63u, 73u, w->heap_id);

        /* Sub OBJ copy for crisp official Caught Poké Ball on the Top Screen Pokédex Detail card */
        w->top_hab_pal   = CellActorSystem_LoadPlttRange(pd_arc, 53u, CELL_ACTOR_VRAM_SUB, 0x100u, 0u, 8u, w->heap_id);
        w->top_hab_chars = CellActorSystem_LoadChars(pd_arc, 57u, FALSE, CELL_ACTOR_VRAM_SUB, w->heap_id);
        w->top_hab_cell  = CellActorSystem_LoadCellAnims(pd_arc, 63u, 73u, w->heap_id);
        GFL_ArcToolFree(pd_arc);

        CellActorSetup setup;
        /* 20 Caught/Seen mark actors matching exact Habitat List coordinates (pos.x+10, pos.y-2) */
        for (uint32_t cell = 0u; cell < DEXNAV_HAB_MAX_SLOTS; cell++) {
            memset(&setup, 0, sizeof(setup));
            setup.x = (s16)((cell % 5u) * 40u + 58u);
            setup.y = (s16)((cell / 5u) * 32u + 54u);
            setup.sequence = 9;
            setup.priority = 0;
            setup.bgPriority = 1;
            w->mark_actors[cell] = CellActor_Create(w->obj_unit, w->hab_chars, w->hab_pal, w->hab_cell,
                                                    &setup, CELL_ACTOR_SURFACE_MAIN, w->heap_id);
            if (w->mark_actors[cell] != NULL) {
                CellActor_SetVisible(w->mark_actors[cell], FALSE);
            }
        }

        /* Official Land & Water Habitat Tabs on the bottom bar left */
        memset(&setup, 0, sizeof(setup));
        setup.x = 28;
        setup.y = 183;
        setup.sequence = 19;
        setup.priority = 0;
        setup.bgPriority = 0;
        w->tab_land_actor = CellActor_Create(w->obj_unit, w->hab_chars, w->hab_pal, w->hab_cell,
                                             &setup, CELL_ACTOR_SURFACE_MAIN, w->heap_id);

        memset(&setup, 0, sizeof(setup));
        setup.x = (s16)(w->land_count > 0u ? 68 : 28);
        setup.y = 183;
        setup.sequence = 17;
        setup.priority = 0;
        setup.bgPriority = 0;
        w->tab_water_actor = CellActor_Create(w->obj_unit, w->hab_chars, w->hab_pal, w->hab_cell,
                                              &setup, CELL_ACTOR_SURFACE_MAIN, w->heap_id);

        /* Official Habitat Complete Stamp in top-right of white banner */
        memset(&setup, 0, sizeof(setup));
        setup.x = 226;
        setup.y = 20;
        setup.sequence = 27;
        setup.priority = 0;
        setup.bgPriority = 0;
        w->stamp_actor = CellActor_Create(w->obj_unit, w->hab_chars, w->hab_pal, w->hab_cell,
                                          &setup, CELL_ACTOR_SURFACE_MAIN, w->heap_id);
        if (w->stamp_actor != NULL) {
            CellActor_SetVisible(w->stamp_actor, FALSE);
        }

        /* Top Screen Caught Poké Ball beside #XXX Species Name */
        memset(&setup, 0, sizeof(setup));
        setup.x = 136;
        setup.y = 40;
        setup.sequence = 9;
        setup.priority = 0;
        setup.bgPriority = 0;
        w->top_ball_actor = CellActor_Create(w->obj_unit, w->top_hab_chars, w->top_hab_pal, w->top_hab_cell,
                                             &setup, CELL_ACTOR_SURFACE_SUB, w->heap_id);
        if (w->top_ball_actor != NULL) {
            CellActor_SetVisible(w->top_ball_actor, FALSE);
        }
    }

    /* Main OBJ: Official AppMenuCommon TouchBar Return [U] button (x=232, y=168, slots 8..10)
     * Sub  OBJ: Official Type Icons (slots 2..4 @ 0x40) & Shiny Star (slot 6 @ 0xC0) */
    ArcTool *ui_arc = GFL_ArcSystemCreateFileHandle(getUINarcIdx(), w->heap_id);
    if (ui_arc != NULL) {
        w->bar_pal   = CellActorSystem_LoadPlttRange(ui_arc, AppMenuCommon_GetTouchBarPaletteFile(),
                                                     CELL_ACTOR_VRAM_MAIN, 0x100u, 0u, 3u, w->heap_id);
        w->bar_chars = CellActorSystem_LoadChars(ui_arc, AppMenuCommon_GetTouchBarCharFile(), FALSE,
                                                 CELL_ACTOR_VRAM_MAIN, w->heap_id);
        w->bar_cell  = CellActorSystem_LoadCellAnims(ui_arc, AppMenuCommon_GetTouchBarCellFile(2),
                                                     AppMenuCommon_GetTouchBarAnimFile(2), w->heap_id);

        CellActorSetup setup;
        memset(&setup, 0, sizeof(setup));
        setup.x = 232;
        setup.y = 168;
        setup.sequence = TOUCHBAR_SEQUENCE_RETURN;
        setup.priority = 0;
        setup.bgPriority = 0;
        w->return_btn = CellActor_Create(w->obj_unit, w->bar_chars, w->bar_pal, w->bar_cell,
                                         &setup, CELL_ACTOR_SURFACE_MAIN, w->heap_id);
        if (w->return_btn != NULL) {
            CellActor_SetAutoAnim(w->return_btn, TRUE);
            CellActor_SetAutoAnimSpeed(w->return_btn, 1 << 13);
        }

        /* Sub OBJ: Official Type Icon palette (0x40, 3 slots) & cell/anim (128K mapping 2) */
        w->type_pal  = CellActorSystem_LoadPlttRange(ui_arc, AppMenuCommon_GetTypeIconPaletteFile(),
                                                     CELL_ACTOR_VRAM_SUB, 0x40u, 0u, 3u, w->heap_id);
        w->type_cell = CellActorSystem_LoadCellAnims(ui_arc, AppMenuCommon_GetTypeIconCellFile(2),
                                                     AppMenuCommon_GetTypeIconAnimFile(2), w->heap_id);
        w->loaded_types[0] = 0xFFu;
        w->loaded_types[1] = 0xFFu;

        /* Sub OBJ: Official Shiny Star (slot 6 @ 0xC0) */
        w->mark_sub_pal   = CellActorSystem_LoadPltt(ui_arc, AppMenuCommon_GetMarkingIconPaletteFile(),
                                                     CELL_ACTOR_VRAM_SUB, 0xC0u, w->heap_id);
        w->mark_sub_chars = CellActorSystem_LoadChars(ui_arc, AppMenuCommon_GetMarkingIconCharFile(2), FALSE,
                                                      CELL_ACTOR_VRAM_SUB, w->heap_id);
        w->mark_sub_cell  = CellActorSystem_LoadCellAnims(ui_arc, AppMenuCommon_GetMarkingIconCellFile(2),
                                                          AppMenuCommon_GetMarkingIconAnimFile(2), w->heap_id);

        memset(&setup, 0, sizeof(setup));
        setup.x = 200;
        setup.y = 172;
        setup.sequence = 12; /* Official BW2 Shiny Star */
        setup.priority = 0;
        setup.bgPriority = 0;
        w->shiny_star_actor = CellActor_Create(w->obj_unit, w->mark_sub_chars, w->mark_sub_pal, w->mark_sub_cell,
                                               &setup, CELL_ACTOR_SURFACE_SUB, w->heap_id);
        if (w->shiny_star_actor != NULL) {
            CellActor_SetVisible(w->shiny_star_actor, FALSE);
        }
        GFL_ArcToolFree(ui_arc);
    }

    /* Sub OBJ: Official Pokémon Footprint palette (slot 5 @ 0xA0) & cell/anims */
    if (w->footprint_arc != NULL) {
        w->fp_pal      = CellActorSystem_LoadPlttRange(w->footprint_arc, 0u, CELL_ACTOR_VRAM_SUB,
                                                       0xA0u, 0u, 1u, w->heap_id);
        w->fp_cell_old = CellActorSystem_LoadCellAnims(w->footprint_arc, 2u, 1u, w->heap_id);
        w->fp_cell_new = CellActorSystem_LoadCellAnims(w->footprint_arc, 4u, 3u, w->heap_id);
    }
}

static BOOL dexnav_proc_init(GameProc *proc, u32 *state, void *param, void *work)
{
    (void)state;
    (void)work;
    GameSystem *gsys = (GameSystem *)param;
    GFL_HeapCreateChild(HEAPID_USER, DEXNAV_APP_HEAP, 0x90000);
    DexNavAppWork *w = (DexNavAppWork *)GFL_ProcInitSubsystem(proc, sizeof(DexNavAppWork), DEXNAV_APP_HEAP);
    memset(w, 0, sizeof(*w));
    w->gsys = gsys;
    w->game_data = GSYS_GetGameData(gsys);
    w->heap_id = DEXNAV_APP_HEAP;
    w->zone_id = PlayerState_GetZoneID(GameData_GetPlayerState(w->game_data));
    w->prev_cursor = -1;
    w->top_loaded_entry = -1;

    GFL_BGSystemSetEnabledBGsA(0);
    GFL_BGSystemSetEnabledBGsB(0);
    G2_BlendNone();
    G2S_BlendNone();
    GX_SetMasterBrightness(-16);
    GXS_SetMasterBrightness(-16);
    /* Sub = Top Screen, Main = Bottom Touch Screen */
    GFL_BGSystemSetDisplayLayout(GX_DISP_SELECT_SUB_MAIN);
    GX_SetDispSelect(GX_DISP_SELECT_SUB_MAIN);

    GFL_BGSystemSetVRAMBanks(&kDexNavVRAMConfig);
    GFL_BGSystemCreate(w->heap_id);
    {
        BGSystemLCDConfig cfg = { GX_DISPMODE_GRAPHICS, GX_BGMODE_0, GX_BGMODE_0, GX_BG0_AS_2D };
        GFL_BGSystemSetLCDConfig(&cfg);
    }

    /* ---- Main Screen BGs (disjoint 128 KB layout: scrBases 0x0000..0x1FFF, charBases 0x04000..0x1BFFF) ---- */
    /* Main BG0 (prio 0): Dynamic BmpWindow (top white banner) + AppTaskMenu "Search" button */
    {
        BGSetup s0 = { 0, 0, 0x800, 0, BGRES_256x256, GX_BG_COLORMODE_16,
                       GX_BG_SCRBASE(0x0000), GX_BG_CHARBASE(0x04000), 0x4000,
                       GX_BG_EXTPLTT_01, 0, GX_BG_AREAOVER_XLU, FALSE };
        GFL_BGSystemCreateBG(0, &s0, BGMODE_TEXT);
        GFL_BGSystemClearScript(0);
        GFL_BGSystemClearCharCore(0, 0x20, 0, w->heap_id);
        GFL_BGSystemSetBGEnabled(0, TRUE);
    }
    /* Main BG1 (prio 1): Static AppMenuCommon glossy bottom bar (tiles 1..4) + 20 2-frame Pokémon icons (16..655) */
    {
        BGSetup s1 = { 0, 0, 0x800, 0, BGRES_256x256, GX_BG_COLORMODE_16,
                       GX_BG_SCRBASE(0x0800), GX_BG_CHARBASE(0x08000), 0x8000,
                       GX_BG_EXTPLTT_01, 1, GX_BG_AREAOVER_XLU, FALSE };
        GFL_BGSystemCreateBG(1, &s1, BGMODE_TEXT);
        GFL_BGSystemClearScript(1);
        GFL_BGSystemClearCharCore(1, 0x20, 0, w->heap_id);
        GFL_BGSystemSetBGEnabled(1, TRUE);
    }
    /* Main BG2 (prio 2): Official Pokédex Habitat List 5x4 card (ARCID_POKEDEX_GRA[58] + [128]) */
    {
        BGSetup s2 = { 0, 0, 0x800, 0, BGRES_256x256, GX_BG_COLORMODE_16,
                       GX_BG_SCRBASE(0x1000), GX_BG_CHARBASE(0x10000), 0x4000,
                       GX_BG_EXTPLTT_01, 2, GX_BG_AREAOVER_XLU, FALSE };
        GFL_BGSystemCreateBG(2, &s2, BGMODE_TEXT);
        GFL_BGSystemClearScript(2);
        GFL_BGSystemSetBGEnabled(2, TRUE);
    }
    /* Main BG3 (prio 3): Official Pokédex Habitat List scrolling grid (ARCID_POKEDEX_GRA[58] + [115]) */
    {
        BGSetup s3 = { 0, 0, 0x800, 0, BGRES_256x256, GX_BG_COLORMODE_16,
                       GX_BG_SCRBASE(0x1800), GX_BG_CHARBASE(0x18000), 0x4000,
                       GX_BG_EXTPLTT_01, 3, GX_BG_AREAOVER_XLU, FALSE };
        GFL_BGSystemCreateBG(3, &s3, BGMODE_TEXT);
        GFL_BGSystemClearScript(3);
        GFL_BGSystemSetBGEnabled(3, TRUE);
    }

    /* ---- Sub Screen BGs (Top Widescreen Screen, disjoint 128 KB layout) ---- */
    /* Sub BG4 (prio 0): Full-screen transparent BmpWindow for all Pokédex scanner text */
    {
        BGSetup s4 = { 0, 0, 0x800, 0, BGRES_256x256, GX_BG_COLORMODE_16,
                       GX_BG_SCRBASE(0x0000), GX_BG_CHARBASE(0x04000), 0x8000,
                       GX_BG_EXTPLTT_01, 0, GX_BG_AREAOVER_XLU, FALSE };
        GFL_BGSystemCreateBG(4, &s4, BGMODE_TEXT);
        GFL_BGSystemClearScript(4);
        GFL_BGSystemClearCharCore(4, 0x20, 0, w->heap_id);
        GFL_BGSystemSetBGEnabled(4, TRUE);
    }
    /* Sub BG6 (prio 2): Official Pokédex Info Detail chrome (ARCID_POKEDEX_GRA[0x1a] + [0x29]) */
    {
        BGSetup s6 = { 0, 0, 0x800, 0, BGRES_256x256, GX_BG_COLORMODE_16,
                       GX_BG_SCRBASE(0x1000), GX_BG_CHARBASE(0x10000), 0x4000,
                       GX_BG_EXTPLTT_01, 2, GX_BG_AREAOVER_XLU, FALSE };
        GFL_BGSystemCreateBG(6, &s6, BGMODE_TEXT);
        GFL_BGSystemClearScript(6);
        GFL_BGSystemSetBGEnabled(6, TRUE);
    }
    /* Sub BG7 (prio 3): Official Pokédex Info Detail scrolling crimson grid (ARCID_POKEDEX_GRA[0x1a] + [0x20]) */
    {
        BGSetup s7 = { 0, 0, 0x800, 0, BGRES_256x256, GX_BG_COLORMODE_16,
                       GX_BG_SCRBASE(0x1800), GX_BG_CHARBASE(0x18000), 0x4000,
                       GX_BG_EXTPLTT_01, 3, GX_BG_AREAOVER_XLU, FALSE };
        GFL_BGSystemCreateBG(7, &s7, BGMODE_TEXT);
        GFL_BGSystemClearScript(7);
        GFL_BGSystemSetBGEnabled(7, TRUE);
    }

#if defined(SDK_PORT_3DS)
    WIDE_LAYOUT(WIDE_ENGINE_MAIN, kDexNavWideMain);
    WIDE_LAYOUT(WIDE_ENGINE_SUB, kDexNavWideSub);
#endif

    /* Load Official Pokédex Habitat List (Main BG2/BG3) & Pokédex Detail (Sub BG6/BG7) */
    {
        ArcTool *pd = GFL_ArcSystemCreateFileHandle(ARCID_POKEDEX_GRA, w->heap_id);
        if (pd != NULL) {
            /* Main BG palettes 0, 1, 4, 9, 10, 11 (leave 2,3 for AppTaskMenu, 5..8 for icons, 14 bar, 15 font) */
            GFL_G2DIOLoadArcNCLR(pd, 49u, PALTYPE_MAIN_BG, 0x000u, 0x000u, 0x040u, w->heap_id); /* pals 0..1 */
            GFL_G2DIOLoadArcNCLR(pd, 49u, PALTYPE_MAIN_BG, 0x080u, 0x080u, 0x020u, w->heap_id); /* pal 4 */
            GFL_G2DIOLoadArcNCLR(pd, 49u, PALTYPE_MAIN_BG, 0x120u, 0x120u, 0x060u, w->heap_id); /* pals 9..11 */
            GFL_BGSystemLoadArcNCGRStatic(pd, 58u, 2, 0u, 0u, FALSE, w->heap_id);
            loadBGScreenToVramByFileNoReserveNegAlign(pd, 128u, 2, 0u, 0u, FALSE, w->heap_id);
            GFL_BGSystemLoadArcNCGRStatic(pd, 58u, 3, 0u, 0u, FALSE, w->heap_id);
            loadBGScreenToVramByFileNoReserveNegAlign(pd, 115u, 3, 0u, 0u, FALSE, w->heap_id);
            /* Rows 21..23 on Main BG3 are 100% occluded by the glossy bottom bar (Main BG1/BG0). */
            GFL_BGSystemFillScriptArea(3, 0, 0, 21, 32, 3, 0);
            GFL_BGSystemLoadScript(3);

            /* Sub BG Pokédex Info Detail (pal 9 -> pals 0..1, ncgr 0x1a, nscr 0x29 & 0x20) */
            GFL_G2DIOLoadArcNCLR(pd, 9u, PALTYPE_SUB_BG, 0x000u, 0x000u, 0x040u, w->heap_id);
            GFL_BGSystemLoadArcNCGRStatic(pd, 0x1Au, 6, 0u, 0u, FALSE, w->heap_id);
            loadBGScreenToVramByFileNoReserveNegAlign(pd, 0x29u, 6, 0u, 0u, FALSE, w->heap_id);
            GFL_BGSystemLoadArcNCGRStatic(pd, 0x1Au, 7, 0u, 0u, FALSE, w->heap_id);
            loadBGScreenToVramByFileNoReserveNegAlign(pd, 0x20u, 7, 0u, 0u, FALSE, w->heap_id);
            /* Rows 18..22 (behind dark charcoal footer) on Sub BG7 are 100% occluded by
             * opaque Sub BG6 chrome across the full 400px width. (Rows 6..11 already use a
             * uniform solid tile backing the metallic stage, skipped by ScrollOnlyLines.) */
            GFL_BGSystemFillScriptArea(7, 0, 0, 18, 32, 5, 0);
            GFL_BGSystemLoadScript(7);
            GFL_ArcToolFree(pd);
        }
    }

    /* Official BW2 Font palette (ARCID_FONT[5]) in slot 15 on both Main & Sub */
    GFL_BGSystemLoadNCLRDefault(ARCID_FONT, 5, PALTYPE_MAIN_BG, 15u * 32u, 32u, w->heap_id);
    GFL_BGSystemLoadNCLRDefault(ARCID_FONT, 5, PALTYPE_SUB_BG,  15u * 32u, 32u, w->heap_id);

    /* Official AppMenuCommon glossy bottom touch bar on Main BG1 rows 21..23 (tiles 1..4, pal 14) */
    load_native_touch_bar_bg(1, 1u, 12u, 14u, w->heap_id);

    /* Open Pokémon icon, 96x96 front sprite, and footprint archives */
    w->icon_arc           = GFL_ArcSystemCreateFileHandle(ARCID_POKEICON, w->heap_id);
    w->pkmgra_arc         = MakePokemonGraphicArcHandle(w->heap_id);
    w->footprint_arc      = GFL_ArcSystemCreateFileHandle(ARCID_POKEMON_FOOTPRINT, w->heap_id);
    w->footprint_form_arc = GFL_ArcSystemCreateFileHandle(ARCID_POKEMON_FOOTPRINT_FORM, w->heap_id);
    upload_pokeicon_palettes(1, w->icon_arc, 5u, 8u, RGB555(44, 52, 56), w->heap_id);

    BmpWindow_InitAllocator(w->heap_id);
    w->font = GFL_FontCreate(ARCID_FONT, 0, 0, 0, w->heap_id);
    w->str_buf = GFL_StringBufCreate(128, w->heap_id);
    w->print_queue = PrintQueue_CreateDefault(w->heap_id);

    /* Collect zone species & determine initial tab & selection */
    w->entry_count = bb2_dexnav_collect_zone_species(w->game_data, w->entries, BB2_DEXNAV_MAX_ZONE_SPECIES);
    w->land_count = 0u;
    w->water_count = 0u;
    for (uint32_t i = 0u; i < w->entry_count; i++) {
        if (w->entries[i].mode == 1u) w->land_count++;
        else w->water_count++;
    }

    u8 init_tab = (w->land_count > 0u) ? 0u : ((w->water_count > 0u) ? 1u : 0u);
    int32_t init_entry = -1;
    Bb2DexNavState *dn = bb2_dexnav_get_state();
    for (uint32_t i = 0u; i < w->entry_count; i++) {
        if (dn->species != 0u && w->entries[i].species == dn->species && w->entries[i].form == dn->form) {
            init_tab = (w->entries[i].mode == 2u) ? 1u : 0u;
            init_entry = (int32_t)i;
            break;
        }
    }

    /* Bottom screen top white banner BmpWindow (Main BG0, pal 15) */
    w->bot_banner_win = BmpWindow_CreateDynamic(0, 1, 0, 30, 5, 15, FALSE);
    BmpWindow_FlushMap(w->bot_banner_win);
    GFL_BitmapFill(BmpWindow_GetBitmap(w->bot_banner_win), 0u);
    BmpWindow_FlushChar(w->bot_banner_win);

    /* Official BW2 AppTaskMenuWindow "Search" hexagonal button on Main BG0 (pals 2..3, rows 21..23) */
    w->task_res = AppTaskMenuResource_Create(0, 2, w->font, w->print_queue, w->heap_id);
    w->search_item.str   = GFL_StringBufCreate(24, w->heap_id);
    w->search_item.color = DEX_COL_TASKBTN;
    w->search_item.type  = 0;
    load_ascii_strbuf(w->search_item.str, "Search");
    w->search_btn = AppTaskMenuWindow_CreateEx(w->task_res, &w->search_item, 14, 21, 13, 3, 1, TRUE, w->heap_id);

    /* Top screen full-canvas transparent text BmpWindow (Sub BG4, pal 15) */
    w->top_text_win = BmpWindow_CreateDynamic(4, 0, 0, 32, 24, 15, FALSE);
    BmpWindow_FlushMap(w->top_text_win);
    GFL_BitmapFill(BmpWindow_GetBitmap(w->top_text_win), 0u);
    BmpWindow_FlushChar(w->top_text_win);

    dexnav_app_init_obj(w);
    /* Reload the wireless icon after swapping engines and replacing OBJ palettes. */
    GFL_NetSetIconScreen(TRUE, w->heap_id);
    dexnav_app_populate_tab(w, init_tab, init_entry);

    /* Flush AppTaskMenuWindow immediately so "Search" is rendered on frame 1 */
    for (int f = 0; f < 4; f++) {
        PrintQueue_Main(w->print_queue);
        AppTaskMenuWindow_Update(w->search_btn);
    }
    CellActorSystem_Draw();
    GFL_BGSystemUpdate();
    w->vblank_tcb = GFL_VBlankTCBAdd(dexnav_app_vblank, w, 0);

    GFL_WipeSet(WIPE_MODE_BOTH, WIPE_TYPE_FADE_IN, WIPE_TYPE_FADE_IN, WIPE_COLOR_BLACK, 6, 1, w->heap_id);
    w->seq = DEXNAV_SEQ_FADE_IN;
    return TRUE;
}

static BOOL dexnav_proc_main(GameProc *proc, u32 *state, void *param, void *work)
{
    (void)proc;
    (void)state;
    (void)param;
    DexNavAppWork *w = (DexNavAppWork *)work;

    PrintQueue_Main(w->print_queue);
    if (w->search_btn != NULL) {
        AppTaskMenuWindow_Update(w->search_btn);
    }
    if (w->cell_blink != NULL && w->tab_count > 0u) {
        BlinkPaletteAnim_Main(w->cell_blink);
    }

    /* Gentle Pokédex grid scroll on both screens (identical 15 px/s cadence to Habitat List,
     * staggered by 2 frames so Main/Sub never spike or wake the compositor on the same VBlank). */
    w->scroll_tick = (w->scroll_tick + 1u) & 3u;
    if (w->scroll_tick == 0u) {
        GFL_BGSystemMoveBGRequest(3, BG_MOVE_RIGHT, 1);
    } else if (w->scroll_tick == 2u) {
        GFL_BGSystemMoveBGRequest(7, BG_MOVE_RIGHT, 1);
    }

    CellActorSystem_Draw();

    if (w->seq == DEXNAV_SEQ_FADE_IN) {
        if (GFL_WipeIsFinished()) {
            w->seq = DEXNAV_SEQ_MAIN;
        }
        return FALSE;
    }

    if (w->seq == DEXNAV_SEQ_FLASH_SEARCH) {
        if (w->search_btn == NULL || AppTaskMenuWindow_IsFlashFinished(w->search_btn)) {
            GFL_WipeSet(WIPE_MODE_BOTH, WIPE_TYPE_FADE_OUT, WIPE_TYPE_FADE_OUT, WIPE_COLOR_BLACK, 6, 1, w->heap_id);
            w->seq = DEXNAV_SEQ_FADE_OUT;
        }
        return FALSE;
    }

    if (w->seq == DEXNAV_SEQ_FLASH_BACK) {
        if (w->return_btn == NULL || !CellActor_IsAnimActive(w->return_btn)) {
            GFL_WipeSet(WIPE_MODE_BOTH, WIPE_TYPE_FADE_OUT, WIPE_TYPE_FADE_OUT, WIPE_COLOR_BLACK, 6, 1, w->heap_id);
            w->seq = DEXNAV_SEQ_FADE_OUT;
        }
        return FALSE;
    }

    if (w->seq == DEXNAV_SEQ_FADE_OUT) {
        if (GFL_WipeIsFinished()) {
            return TRUE;
        }
        return FALSE;
    }

    if (w->alert_timer > 0u) {
        w->alert_timer--;
        if (w->alert_timer == 0u) {
            dexnav_app_redraw_top(w);
        }
    }

    /* Bounce selected Pokémon icon every 8 frames, phase-aligned with Main BG3's
     * 4-frame scroll tick so both Engine A updates coalesce into a single 2D draw. */
    if (w->tab_count > 0u) {
        w->anim_tick++;
        if (w->anim_tick >= 8u && w->scroll_tick == 0u) {
            w->anim_tick = 0u;
            w->anim_frame ^= 1u;
            dexnav_app_update_selected_anim(w);
        }
    }

    u32 trg = GCTX_HIDGetPressedKeys();
    bool moved = false;

    /* Touch handling: Return [U] button, Search button, Land/Water tabs, or 5x4 habitat cells */
    u32 tx = 0u, ty = 0u;
    if (GFL_HIDGetTouchPressedPoint(&tx, &ty)) {
        if (ty >= 168u && tx >= 224u) {
            trg |= PAD_BUTTON_B;
        } else if (ty >= 168u && tx >= 112u && tx < 224u && w->tab_count > 0u) {
            trg |= PAD_BUTTON_A;
        } else if (ty >= 168u && tx >= 8u && tx < 48u && w->land_count > 0u) {
            if (w->active_tab != 0u) {
                GFL_SoundSEPlay(DEXNAV_SE_TAB);
                dexnav_app_populate_tab(w, 0u, -1);
                return FALSE;
            }
        } else if (ty >= 168u && tx >= 48u && tx < 88u && w->water_count > 0u) {
            if (w->active_tab != 1u) {
                GFL_SoundSEPlay(DEXNAV_SE_TAB);
                dexnav_app_populate_tab(w, 1u, -1);
                return FALSE;
            }
        } else if (ty >= 40u && ty < 168u) {
            for (uint32_t cell = 0u; cell < w->tab_count; cell++) {
                u32 x0 = (cell % 5u) * 40u + 28u;
                u32 y0 = (cell / 5u) * 32u + 44u;
                if (tx >= x0 && tx < x0 + 38u && ty >= y0 && ty < y0 + 30u) {
                    if ((int32_t)cell == w->cursor) {
                        trg |= PAD_BUTTON_A;
                    } else {
                        w->cursor = (int32_t)cell;
                        moved = true;
                        GFL_SoundSEPlay(DEXNAV_SE_MOVE);
                    }
                    break;
                }
            }
        }
    }

    /* L / R shoulder buttons switch between Land and Water Habitat tabs */
    if ((trg & (PAD_BUTTON_L | PAD_BUTTON_R)) && w->land_count > 0u && w->water_count > 0u) {
        GFL_SoundSEPlay(DEXNAV_SE_TAB);
        dexnav_app_populate_tab(w, (u8)(w->active_tab ^ 1u), -1);
        return FALSE;
    }

    /* D-Pad navigation within the official 5x4 Habitat List grid */
    if (w->tab_count > 1u && !moved) {
        int32_t next = w->cursor;
        if (trg & PAD_KEY_RIGHT) {
            next = (w->cursor + 1) % (int32_t)w->tab_count;
        } else if (trg & PAD_KEY_LEFT) {
            next = (w->cursor + (int32_t)w->tab_count - 1) % (int32_t)w->tab_count;
        } else if (trg & PAD_KEY_DOWN) {
            if (w->cursor + 5 < (int32_t)w->tab_count) {
                next = w->cursor + 5;
            }
        } else if (trg & PAD_KEY_UP) {
            if (w->cursor >= 5) {
                next = w->cursor - 5;
            }
        }
        if (next != w->cursor) {
            w->cursor = next;
            moved = true;
            GFL_SoundSEPlay(DEXNAV_SE_MOVE);
        }
    }

    if (moved) {
        w->alert_timer = 0u;
        w->anim_tick = 0u;
        w->anim_frame = 0u;
        dexnav_app_refresh_habitat_cells(w);
        dexnav_app_redraw_bottom_banner(w);
        dexnav_app_redraw_top(w);
        dexnav_app_update_selected_anim(w);
    }

    if (trg & PAD_BUTTON_A) {
        if (dexnav_app_begin_search(w)) {
            return FALSE;
        }
    } else if (trg & PAD_BUTTON_B) {
        GFL_SoundSEPlay(DEXNAV_SE_CANCEL);
        if (w->return_btn != NULL) {
            CellActor_SetSequence(w->return_btn, TOUCHBAR_SEQUENCE_RETURN_PRESSED);
            w->seq = DEXNAV_SEQ_FLASH_BACK;
        } else {
            GFL_WipeSet(WIPE_MODE_BOTH, WIPE_TYPE_FADE_OUT, WIPE_TYPE_FADE_OUT, WIPE_COLOR_BLACK, 6, 1, w->heap_id);
            w->seq = DEXNAV_SEQ_FADE_OUT;
        }
        return FALSE;
    }

    return FALSE;
}

static BOOL dexnav_proc_exit(GameProc *proc, u32 *state, void *param, void *work)
{
    (void)state;
    (void)param;
    DexNavAppWork *w = (DexNavAppWork *)work;

    if (w->vblank_tcb != NULL) {
        GFL_TCBRemove(w->vblank_tcb);
        w->vblank_tcb = NULL;
    }

#if defined(SDK_PORT_3DS)
    WIDE_LAYOUT_NONE(WIDE_ENGINE_MAIN);
    WIDE_LAYOUT_NONE(WIDE_ENGINE_SUB);
#endif

    if (w->cell_blink != NULL) {
        BlinkPaletteAnim_Free(w->cell_blink);
        w->cell_blink = NULL;
    }

    if (w->search_btn != NULL) {
        AppTaskMenuWindow_Free(w->search_btn);
        w->search_btn = NULL;
    }
    if (w->search_item.str != NULL) {
        GFL_StringBufFree(w->search_item.str);
        w->search_item.str = NULL;
    }
    if (w->task_res != NULL) {
        AppTaskMenuResource_Free(w->task_res);
        w->task_res = NULL;
    }

    dexnav_app_free_top_sprite(w);
    dexnav_app_free_top_footprint(w);
    if (w->fp_cell_old != 0u) CellActorSystem_FreeCellAnims(w->fp_cell_old);
    if (w->fp_cell_new != 0u) CellActorSystem_FreeCellAnims(w->fp_cell_new);
    if (w->fp_pal != 0u)      CellActorSystem_FreePltt(w->fp_pal);

    for (uint32_t i = 0u; i < DEXNAV_HAB_MAX_SLOTS; i++) {
        if (w->mark_actors[i] != NULL) CellActor_Delete(w->mark_actors[i]);
    }
    if (w->tab_land_actor != NULL)  CellActor_Delete(w->tab_land_actor);
    if (w->tab_water_actor != NULL) CellActor_Delete(w->tab_water_actor);
    if (w->stamp_actor != NULL)     CellActor_Delete(w->stamp_actor);
    if (w->hab_cell != 0u)  CellActorSystem_FreeCellAnims(w->hab_cell);
    if (w->hab_chars != 0u) CellActorSystem_FreeChars(w->hab_chars);
    if (w->hab_pal != 0u)   CellActorSystem_FreePltt(w->hab_pal);

    if (w->top_ball_actor != NULL) CellActor_Delete(w->top_ball_actor);
    if (w->top_hab_cell != 0u)  CellActorSystem_FreeCellAnims(w->top_hab_cell);
    if (w->top_hab_chars != 0u) CellActorSystem_FreeChars(w->top_hab_chars);
    if (w->top_hab_pal != 0u)   CellActorSystem_FreePltt(w->top_hab_pal);

    if (w->return_btn != NULL) CellActor_Delete(w->return_btn);
    if (w->bar_cell != 0u)  CellActorSystem_FreeCellAnims(w->bar_cell);
    if (w->bar_chars != 0u) CellActorSystem_FreeChars(w->bar_chars);
    if (w->bar_pal != 0u)   CellActorSystem_FreePltt(w->bar_pal);

    for (int s = 0; s < 2; s++) {
        if (w->type_actors[s] != NULL) CellActor_Delete(w->type_actors[s]);
        if (w->type_chars[s] != 0u)    CellActorSystem_FreeChars(w->type_chars[s]);
    }
    if (w->type_cell != 0u) CellActorSystem_FreeCellAnims(w->type_cell);
    if (w->type_pal != 0u)  CellActorSystem_FreePltt(w->type_pal);

    if (w->shiny_star_actor != NULL) CellActor_Delete(w->shiny_star_actor);
    if (w->mark_sub_cell != 0u)  CellActorSystem_FreeCellAnims(w->mark_sub_cell);
    if (w->mark_sub_chars != 0u) CellActorSystem_FreeChars(w->mark_sub_chars);
    if (w->mark_sub_pal != 0u)   CellActorSystem_FreePltt(w->mark_sub_pal);

    if (w->obj_unit != NULL) {
        CellActorUnit_Delete(w->obj_unit);
        w->obj_unit = NULL;
    }
    CellActorSystem_Delete();

    if (w->print_queue != NULL) {
        PrintQueue_Clear(w->print_queue);
        PrintQueue_Free(w->print_queue);
    }
    if (w->str_buf != NULL) GFL_StringBufFree(w->str_buf);
    if (w->font != NULL)    GFL_FontFree(w->font);

    if (w->bot_banner_win != NULL) BmpWindow_Free(w->bot_banner_win);
    if (w->top_text_win != NULL)   BmpWindow_Free(w->top_text_win);
    BmpWindow_FreeAllocator();

    if (w->footprint_form_arc != NULL) GFL_ArcToolFree(w->footprint_form_arc);
    if (w->footprint_arc != NULL)      GFL_ArcToolFree(w->footprint_arc);
    if (w->pkmgra_arc != NULL)         GFL_ArcToolFree(w->pkmgra_arc);
    if (w->icon_arc != NULL)           GFL_ArcToolFree(w->icon_arc);

    for (u8 bg = 0; bg <= 7; bg++) {
        if (bg == 5u) continue;
        GFL_BGSystemReleaseBG(bg);
    }
    GFL_BGSystemFree();

    GX_SetMasterBrightness(-16);
    GXS_SetMasterBrightness(-16);
    G2_BlendNone();
    G2S_BlendNone();
    GFL_BGSystemSetEnabledBGsA(0);
    GFL_BGSystemSetEnabledBGsB(0);
    GFL_BGSystemSetDisplayLayout(GX_DISP_SELECT_MAIN_SUB);
    GX_SetDispSelect(GX_DISP_SELECT_MAIN_SUB);

    GFL_ProcReleaseSubsystem(proc);
    GFL_HeapDelete(DEXNAV_APP_HEAP);
    return TRUE;
}

const GameProcFunctions kBb2DexNavProcFunctions = {
    dexnav_proc_init,
    dexnav_proc_main,
    dexnav_proc_exit,
};

/* ============================================================================
 * Part 2: Overworld Bottom-Screen DexNav Radar Panel (DXNP, Subscreen ID 13)
 *
 * Authentic BW2 Dowsing Machine CRT Radar + Semi-Transparent Scanner HUD
 * inside 32 KB Field Sub BG VRAM (0x0000..0x7FFF):
 *   - BG7 (prio 3, charBase 0x00000, scrBase 0x6000):
 *       Genuine BW2 Dowsing Machine Emerald CRT Radar BG (ARCID_DOWSING[2] + [7],
 *       64 tiles @ tile 416 = 0x3400..0x3BFF, pal 1)
 *   - BG6 (prio 2, charBase 0x00000, scrBase 0x6800):
 *       Hardware alpha-blended (G2S_SetBlendAlpha) dark-emerald HUD glass panel
 *       over the right readout zone (tiles 480..489 @ 0x3C00..0x3D3F, pal 6)
 *   - BG4 (prio 1, charBase 0x00000, size 0x3400, scrBase 0x7000):
 *       3 transparent BmpWindows (334 dynamic tiles < 416, pal 7 crisp radar ink):
 *         * radar_hdr_win  (cols 2..12, rows 3..4)  — "DEXNAV RADAR"
 *         * radar_stat_win (cols 2..12, rows 14..19)— Live distance/compass/steps
 *         * hud_win        (cols 13..29, rows 3..19)— Species, Lv, Potential, Ability,
 *                                                     Move, Item, Chain & Shiny Odds
 *   - BG5 (prio 0, charBase 0x04000, size 0x2000, scrBase 0x7800):
 *         * 0x4000..0x41FF: Official AppMenuCommon glossy bottom bar (rows 21..23, pal 14)
 *         * 0x4200..0x461F: Animated 32x32 Pokémon Icon centered in Left Radar Scope (pals 2..5)
 *         * 0x5000..0x5FFF: Official InfoWindow clock/wireless/battery (rows 0..1, pal 15)
 *   - Sub OBJ (32K mapping 0):
 *         * Official AppMenuCommon [X] Close button (x=232, y=168)
 *         * 3 Official Marking Stars (seq 8 = LIT, seq 9 = UNLIT!) + Shiny Star (seq 12)
 *         * Official Dowsing Machine live directional signal chevron (file 11/5/9)
 *           and pulsing closest target diamond (file 12/6/10) around the Pokémon!
 * ============================================================================ */

#define DXNP_DOWSING_BASE_TILE 416u /* 0x3400 inside charBase 0x00000 (64 tiles) */
#define DXNP_GLASS_BASE_TILE   480u /* 0x3C00 inside charBase 0x00000 (10 tiles) */
#define DXNP_BAR_BASE_TILE     0u   /* 0x4000 inside charBase 0x04000 (4 tiles) */
#define DXNP_BAR_MAX_TILES     16u
#define DXNP_EMPTY_TILE        16u  /* 0x4200 */
#define DXNP_ICON_F0           17u
#define DXNP_ICON_F1           33u

typedef struct {
    HeapID heap_id;
    Font *font;
    StringBuf *str_buf;
    BmpWindow *radar_hdr_win;
    BmpWindow *radar_stat_win;
    BmpWindow *hud_win;

    u16 loaded_species;
    u8 loaded_form;
    u8 icon_pal;
    u8 anim_tick;
    u8 anim_frame;
    u32 last_sig;

    bool info_window_init;
    u8 close_state;

    CellActorUnit *obj_unit;
    u32 close_pal;
    u32 close_chars;
    u32 close_cell;
    CellActor *close_btn;

    u32 star_pal;
    u32 star_chars;
    u32 star_cell;
    CellActor *star_actors[3];
    CellActor *shiny_star;

    u32 radar_pal;
    u32 close_sig_chars;
    u32 close_sig_cell;
    CellActor *close_sig_actor;
} DexNavPanelWork;

/* Build crisp opaque BW2 Pokédex-style data cards (dark charcoal header + crisp off-white paper body
 * with clean 1px charcoal outline & subtle silver bevels) on BG6 over the Dowsing Machine radar. */
static void load_radar_hud_cards(u8 bg, u16 base_tile, u8 pal_slot)
{
    /* Exact BW2 Pokédex Detail card colors (ARCID_POKEDEX_GRA[9]):
     *  1: crisp off-white body (238,238,238)   2: dark charcoal outline (24,24,24)
     *  3: dark charcoal header (57,57,57)      4: soft silver bevel/divider (206,206,214)
     *  5: subtle header highlight (82,82,86)   6: Pokédex yellow accent rule (246,222,24) */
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
    GFL_BGSystemUploadStdPalette(bg, kCardPal, sizeof(kCardPal), (u16)(pal_slot * 32u));

    /* 16 clean 8x8 tiles for opaque BW2 dark-header + white-body cards:
     *  0: white fill      1: white top       2: white bottom    3: white left      4: white right
     *  5: white BL corner 6: white BR corner 7: white divider
     *  8: dark fill       9: dark TL corner 10: dark TR corner 11: dark top       12: dark left
     * 13: dark right     14: dark bottom w/ yellow rule        15: dark BL/BR pill bottom */
    u8 tiles[16][32];
    memset(tiles, 0, sizeof(tiles));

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
                case 5: /* white BL */
                    if (x == 0 && y == 7) c = 0u;
                    else if (x == 0 || y == 7 || (x == 1 && y == 6)) c = 2u;
                    else if (x == 1 || y == 6) c = 4u;
                    else c = 1u;
                    break;
                case 6: /* white BR */
                    if (x == 7 && y == 7) c = 0u;
                    else if (x == 7 || y == 7 || (x == 6 && y == 6)) c = 2u;
                    else if (x == 6 || y == 6) c = 4u;
                    else c = 1u;
                    break;
                case 7: /* subtle horizontal row divider on white card */
                    c = (y == 4) ? 4u : 1u;
                    break;
                case 8: /* dark header fill */
                    c = 3u;
                    break;
                case 9: /* dark TL */
                    if (x == 0 && y == 0) c = 0u;
                    else if (x == 0 || y == 0 || (x == 1 && y == 1)) c = 2u;
                    else if (y == 1) c = 5u;
                    else c = 3u;
                    break;
                case 10: /* dark TR */
                    if (x == 7 && y == 0) c = 0u;
                    else if (x == 7 || y == 0 || (x == 6 && y == 1)) c = 2u;
                    else if (y == 1) c = 5u;
                    else c = 3u;
                    break;
                case 11: /* dark top */
                    c = (y == 0) ? 2u : ((y == 1) ? 5u : 3u);
                    break;
                case 12: /* dark left */
                    c = (x == 0) ? 2u : 3u;
                    break;
                case 13: /* dark right */
                    c = (x == 7) ? 2u : 3u;
                    break;
                case 14: /* dark-to-white seam with iconic Pokédex 1px yellow rule */
                    if (y < 6) c = 3u;
                    else if (y == 6) c = 6u;
                    else c = 2u;
                    break;
                case 15: /* dark pill bottom (clean charcoal + crisp black rim) */
                    c = (y == 7) ? 2u : 3u;
                    break;
                }
                if (x & 1) {
                    tiles[t][y * 4 + (x >> 1)] |= (u8)(c << 4);
                } else {
                    tiles[t][y * 4 + (x >> 1)] |= (u8)(c & 0x0Fu);
                }
            }
        }
    }
    GFL_BGSystemLoadChar(bg, tiles, sizeof(tiles), base_tile);

    u16 pb = (u16)((u16)pal_slot << 12);

    /* Right Data Card (cols 13..29, rows 4..18 — 100% clear of top/bottom Dowsing bezel notches!):
     *  - rows 4..5: dark charcoal header bar (Species + Lv.) with yellow accent seam at bottom of row 5
     *  - rows 6..18: crisp opaque off-white Pokédex paper body */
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
            GFL_BGSystemSetScriptTile(bg, tx, ty, (u16)(pb | tid));
        }
    }

    /* Left Top Badge (cols 2..11, rows 4..5): clean rounded dark charcoal "DEXNAV" pill */
    for (u32 ty = 4u; ty <= 5u; ty++) {
        for (u32 tx = 2u; tx <= 11u; tx++) {
            u16 tid = (u16)(base_tile + 8u);
            if (ty == 4u) {
                if (tx == 2u)       tid = (u16)(base_tile + 9u);
                else if (tx == 11u) tid = (u16)(base_tile + 10u);
                else                tid = (u16)(base_tile + 11u);
            } else {
                if (tx == 2u)       tid = (u16)((base_tile + 9u) | 0x0800u);  /* V-flipped TL -> crisp BL */
                else if (tx == 11u) tid = (u16)((base_tile + 10u) | 0x0800u); /* V-flipped TR -> crisp BR */
                else                tid = (u16)(base_tile + 15u);
            }
            GFL_BGSystemSetScriptTile(bg, tx, ty, (u16)(pb | tid));
        }
    }

    /* Left Bottom Status Card (cols 2..11, rows 14..18): crisp opaque white BW2 readout card */
    for (u32 ty = 14u; ty <= 18u; ty++) {
        for (u32 tx = 2u; tx <= 11u; tx++) {
            u16 tid = base_tile;
            if (ty == 14u) {
                if (tx == 2u)       tid = (u16)((base_tile + 5u) | 0x0800u); /* V-flipped BL -> crisp TL */
                else if (tx == 11u) tid = (u16)((base_tile + 6u) | 0x0800u); /* V-flipped BR -> crisp TR */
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
            GFL_BGSystemSetScriptTile(bg, tx, ty, (u16)(pb | tid));
        }
    }
    GFL_BGSystemLoadScript(bg);
}

/* Load genuine BW2 Dowsing Machine Emerald CRT Radar BG onto BG7 (tiles 416..479, pal 1) */
static void load_native_dowsing_radar_bg(u8 bg, u16 base_tile, HeapID heap_id)
{
    ArcTool *arc = GFL_ArcSystemCreateFileHandle(ARCID_DOWSING, heap_id);
    if (arc == NULL) {
        return;
    }
    GFL_G2DIOLoadArcNCLR(arc, 0u, PALTYPE_SUB_BG, 0u, 0u, 0x40u, heap_id);

    NNSG2dCharacterData *ch = NULL;
    void *ch_file = GFL_G2DIOReadBGNCGRArc(arc, 2u, FALSE, &ch, heap_id);
    if (ch_file != NULL && ch != NULL && ch->pRawData != NULL && ch->szByte <= 64u * 32u) {
        GFL_BGSystemLoadChar(bg, ch->pRawData, ch->szByte, base_tile);
    }
    if (ch_file != NULL) {
        GFL_HeapFree(ch_file);
    }

    NNSG2dScreenData *scr = NULL;
    void *scr_file = GFL_G2DIOReadNSCRArc(arc, 7u, FALSE, &scr, heap_id);
    if (scr_file != NULL && scr != NULL) {
        const u16 *src = (const u16 *)scr->rawData;
        for (u32 ty = 0u; ty < 24u; ty++) {
            for (u32 tx = 0u; tx < 32u; tx++) {
                u16 entry = src[ty * 32u + tx];
                u16 flags = (u16)(entry & 0x0C00u);
                u16 tid   = (u16)((entry & 0x03FFu) + base_tile);
                GFL_BGSystemSetScriptTile(bg, tx, ty, (u16)((1u << 12) | flags | tid));
            }
        }
        GFL_BGSystemLoadScript(bg);
    }
    if (scr_file != NULL) {
        GFL_HeapFree(scr_file);
    }
    GFL_ArcToolFree(arc);
}

static void dexnav_panel_load_icon(DexNavPanelWork *pw, u16 species, u8 form)
{
    ArcTool *icon_arc = GFL_ArcSystemCreateFileHandle(ARCID_POKEICON, pw->heap_id);
    if (icon_arc != NULL) {
        upload_pokeicon_palettes(5, icon_arc, 2u, 5u, RGB555(16, 48, 46), pw->heap_id);
        load_pokeicon_frames(icon_arc, species, form, 5, DXNP_ICON_F0, DXNP_ICON_F1, pw->heap_id);
        GFL_ArcToolFree(icon_arc);
    }
    u8 p = PokemonIcon_GetPalette(species, form, 0, FALSE);
    if (p > 2u) p = 0u;
    pw->icon_pal = (u8)(2u + p);
    pw->loaded_species = species;
    pw->loaded_form = form;
    /* Centered inside the Left Emerald Radar Scope: tiles (5..8, 8..11) = screen (40..71, 64..95) */
    place_icon_tiles_4x4(5, 5, 8, DXNP_ICON_F0, pw->icon_pal);
    GFL_BGSystemQueueScriptLoad(5);
}

static const char *dexnav_compass_label(int dx, int dz)
{
    /* dx = spot.x - player.x (+East, -West), dz = spot.z - player.z (+South, -North) */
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

static void dexnav_panel_update_radar_obj(DexNavPanelWork *pw, bool spot_active)
{
    if (pw->close_sig_actor != NULL) {
        CellActor_SetVisible(pw->close_sig_actor, spot_active);
    }
}

static void dexnav_panel_redraw(DexNavPanelWork *pw, Field *field, int dx, int dz, int dist, bool spot_active)
{
    Bb2DexNavState *dn = bb2_dexnav_get_state();
    GameSystem *gsys = Field_GetGameSystem(field);
    GameData *gd = GSYS_GetGameData(gsys);

    GFLBitmap *rh = BmpWindow_GetBitmap(pw->radar_hdr_win);
    GFLBitmap *rs = BmpWindow_GetBitmap(pw->radar_stat_win);
    GFLBitmap *hb = BmpWindow_GetBitmap(pw->hud_win);

    GFL_BitmapFill(rh, 0u);
    GFL_BitmapFill(rs, 0u);
    GFL_BitmapFill(hb, 0u);

    char buf[48];
    char *bp;
    char *bend = buf + sizeof(buf) - 1;

    /* ---- Left Radar Scope Header Pill (dark charcoal bar -> native white+silver) ---- */
    {
        s16 dw = measure_ascii(pw->font, pw->str_buf, "DEXNAV");
        draw_ascii(rh, pw->font, pw->str_buf, (s16)((80 - dw) / 2), 0, "DEXNAV", DEX_COL_WHITE);
    }

    /* ---- Left Radar Status Card (cols 2..11, rows 14..18 = 80x40 px) ---- */
    if (spot_active) {
        const char *dir = dexnav_compass_label(dx, dz);
        if (dist <= 1) {
            s16 w0 = measure_ascii(pw->font, pw->str_buf, "RIGHT HERE!");
            draw_ascii(rs, pw->font, pw->str_buf, (s16)((80 - w0) / 2), 5, "RIGHT HERE!", DEX_COL_RED);
        } else {
            bp = append_u32(buf, bend, (u32)dist);
            bp = append_str(bp, bend, " tiles ");
            append_str(bp, bend, dir);
            s16 w0 = measure_ascii(pw->font, pw->str_buf, buf);
            draw_ascii(rs, pw->font, pw->str_buf, (s16)((80 - w0) / 2), 5, buf, DEX_COL_DARK);
        }

        bp = append_str(buf, bend, "Steps: ");
        append_u32(bp, bend, dn->step_timer);
        s16 w1 = measure_ascii(pw->font, pw->str_buf, buf);
        draw_ascii(rs, pw->font, pw->str_buf, (s16)((80 - w1) / 2), 20, buf,
                   (dn->step_timer <= 5u) ? DEX_COL_RED : DEX_COL_DARK);
    } else {
        s16 w0 = measure_ascii(pw->font, pw->str_buf, "SCANNING");
        draw_ascii(rs, pw->font, pw->str_buf, (s16)((80 - w0) / 2), 5, "SCANNING", DEX_COL_DARK);
        s16 w1 = measure_ascii(pw->font, pw->str_buf, "Walk nearby");
        draw_ascii(rs, pw->font, pw->str_buf, (s16)((80 - w1) / 2), 20, "Walk nearby", DEX_COL_DARK);
    }

    /* ---- Right BW2 Pokédex-Style Data Card (cols 14..29, rows 4..18 = 128x120 px) ---- */
    /* Dark Charcoal Header Strip (y=0..15): Species Name + Lv.XX in native white+silver */
    if (dn->species != 0u) {
        draw_msg_id(hb, pw->font, pw->str_buf, 2, 0, TEXT_BANK_SPECIES_NAMES,
                    dn->species, DEX_COL_WHITE, pw->heap_id);
    }
    if (dn->rolled_lv > 0u) {
        bp = append_str(buf, bend, "Lv.");
        append_u32(bp, bend, dn->rolled_lv);
    } else {
        append_str(buf, bend, "Lv.--");
    }
    s16 lw = measure_ascii(pw->font, pw->str_buf, buf);
    draw_ascii(hb, pw->font, pw->str_buf, (s16)(124 - lw), 0, buf, DEX_COL_WHITE);

    /* Crisp White Card Body (y=17..118): 100% native BW2 dark ink + soft gray shadow */
    uint16_t slv = bb2_dexnav_get_search_level(dn->species);
    uint16_t chain = (bb2_dexnav_get_chain_species() == dn->species) ? bb2_dexnav_get_chain_count() : 0u;

    bp = append_str(buf, bend, "SLv ");
    append_u32(bp, bend, slv);
    draw_ascii(hb, pw->font, pw->str_buf, 2, 20, buf, DEX_COL_DARK);

    bp = append_str(buf, bend, "Chain ");
    append_u32(bp, bend, chain);
    s16 cw = measure_ascii(pw->font, pw->str_buf, buf);
    draw_ascii(hb, pw->font, pw->str_buf, (s16)(124 - cw), 20, buf, DEX_COL_DARK);

    /* Row 1 (y=40): Potential + 3 Unmodified Native Marking Stars (seq 9 = bold filled, seq 8 = pale empty!) */
    draw_ascii(hb, pw->font, pw->str_buf, 2, 40, "Potential", DEX_COL_DARK);
    for (int s = 0; s < 3; s++) {
        if (pw->star_actors[s] != NULL) {
            CellActor_SetSequence(pw->star_actors[s], (s < (int)dn->rolled_perfect_ivs) ? 9 : 8);
            CellActor_SetVisible(pw->star_actors[s], TRUE);
        }
    }

    /* Row 2 (y=55): Ability / Hidden Ability */
    u32 abil_id = 0u;
    if (dn->species != 0u) {
        if (dn->rolled_ha != 0u) {
            abil_id = PML_PersonalGetParamSingle(dn->species, dn->form, PERSONAL_ABILITY_HIDDEN);
        } else if (dn->rolled_ability_slot == 2u) {
            abil_id = PML_PersonalGetParamSingle(dn->species, dn->form, PERSONAL_ABILITY_2);
        } else {
            abil_id = PML_PersonalGetParamSingle(dn->species, dn->form, PERSONAL_ABILITY_1);
        }
    }
    draw_ascii(hb, pw->font, pw->str_buf, 2, 55, dn->rolled_ha ? "Hidden!" : "Ability",
               dn->rolled_ha ? DEX_COL_RED : DEX_COL_DARK);
    if (abil_id != 0u) {
        draw_msg_id(hb, pw->font, pw->str_buf, 48, 55, TEXT_BANK_ABILITY_NAMES, abil_id,
                    dn->rolled_ha ? DEX_COL_RED : DEX_COL_DARK, pw->heap_id);
    } else {
        draw_ascii(hb, pw->font, pw->str_buf, 48, 55, "???", DEX_COL_DARK);
    }

    /* Row 3 (y=70): Egg Move */
    draw_ascii(hb, pw->font, pw->str_buf, 2, 70, "Move", DEX_COL_DARK);
    if (dn->rolled_egg_move != 0u) {
        draw_msg_id(hb, pw->font, pw->str_buf, 48, 70, TEXT_BANK_MOVE_NAMES,
                    dn->rolled_egg_move, DEX_COL_DARK, pw->heap_id);
    } else {
        draw_ascii(hb, pw->font, pw->str_buf, 48, 70, "---", DEX_COL_DARK);
    }

    /* Row 4 (y=85): Held Item */
    draw_ascii(hb, pw->font, pw->str_buf, 2, 85, "Item", DEX_COL_DARK);
    if (dn->rolled_item != 0u) {
        draw_msg_id(hb, pw->font, pw->str_buf, 48, 85, TEXT_BANK_ITEM_NAMES,
                    dn->rolled_item, DEX_COL_DARK, pw->heap_id);
    } else {
        draw_ascii(hb, pw->font, pw->str_buf, 48, 85, "---", DEX_COL_DARK);
    }

    /* Row 5 (y=100): Shiny Odds + Official Red Shiny Star (seq 12) */
    bool show_shiny = bb2_col_is_shiny_odds() && (gd != NULL);
    if (show_shiny) {
        bool has_charm = false;
        BagSave *bag = GameData_GetBag(gd);
        if (bag != NULL) {
            has_charm = BagSave_CheckAmount(bag, ITEM_SHINY_CHARM, 1, pw->heap_id) != FALSE;
        }
        uint32_t next_slv = (slv < 999u) ? (uint32_t)slv + 1u : 999u;
        uint32_t next_ch  = (chain < 999u) ? (uint32_t)chain + 1u : 999u;
        uint32_t denom = bb2_col_dexnav_calc_shiny_denom((uint16_t)next_slv, next_ch,
                                                         has_charm ? 3u : 1u, has_charm);
        draw_ascii(hb, pw->font, pw->str_buf, 2, 100, "Shiny", DEX_COL_DARK);
        bp = append_str(buf, bend, "1/");
        append_u32(bp, bend, denom);
        s16 sw = measure_ascii(pw->font, pw->str_buf, buf);
        draw_ascii(hb, pw->font, pw->str_buf, (s16)(124 - sw), 100, buf, DEX_COL_DARK);
        if (pw->shiny_star != NULL) {
            CellActorPosition pos;
            pos.x = (s16)(112 + 124 - sw - 8);
            pos.y = 138;
            CellActor_SetSurfacePosition(pw->shiny_star, &pos, CELL_ACTOR_SURFACE_SUB);
            CellActor_SetVisible(pw->shiny_star, TRUE);
        }
    } else if (pw->shiny_star != NULL) {
        CellActor_SetVisible(pw->shiny_star, FALSE);
    }

    dexnav_panel_update_radar_obj(pw, spot_active);

    BmpWindow_Transfer(pw->radar_hdr_win);
    BmpWindow_Transfer(pw->radar_stat_win);
    BmpWindow_Transfer(pw->hud_win);
}

void *bb2_dexnav_subscreen_init(FieldSubscreen *subscreen, Field *field, HeapID heap_id)
{
    (void)subscreen;
    DexNavPanelWork *pw = (DexNavPanelWork *)GFL_HeapAllocate(heap_id, sizeof(DexNavPanelWork), TRUE, "bb2_dexnav", 1);
    memset(pw, 0, sizeof(*pw));
    pw->heap_id = heap_id;
    pw->last_sig = 0xFFFFFFFFu;

    GameSystem *gsys = (field != NULL) ? Field_GetGameSystem(field) : NULL;
    GameData *gd = (gsys != NULL) ? GSYS_GetGameData(gsys) : NULL;

    for (u8 bg = 4; bg <= 7; bg++) {
        GFL_BGSystemSetBGEnabled(bg, FALSE);
    }

    /* ---- 32 KB Field Sub BG VRAM Layout (0x0000..0x7FFF, 100% disjoint) ---- */
    /* BG7 (prio 3): Genuine BW2 Dowsing Machine Emerald CRT Radar BG (tiles 416..479, scrBase 0x6000) */
    {
        BGSetup s7 = { 0, 0, 0x800, 0, BGRES_256x256, GX_BG_COLORMODE_16,
                       GX_BG_SCRBASE(0x6000), GX_BG_CHARBASE(0x00000), 0x4000,
                       GX_BG_EXTPLTT_01, 3, GX_BG_AREAOVER_XLU, FALSE };
        GFL_BGSystemCreateBG(7, &s7, BGMODE_TEXT);
        GFL_BGSystemSetBGPriority(7, 3);
        GFL_BGSystemClearScript(7);
        GFL_BGSystemSetBGEnabled(7, TRUE);
    }
    /* BG6 (prio 2): Semi-transparent dark-emerald HUD glass cards (tiles 480..489, scrBase 0x6800) */
    {
        BGSetup s6 = { 0, 0, 0x800, 0, BGRES_256x256, GX_BG_COLORMODE_16,
                       GX_BG_SCRBASE(0x6800), GX_BG_CHARBASE(0x00000), 0x4000,
                       GX_BG_EXTPLTT_01, 2, GX_BG_AREAOVER_XLU, FALSE };
        GFL_BGSystemCreateBG(6, &s6, BGMODE_TEXT);
        GFL_BGSystemSetBGPriority(6, 2);
        GFL_BGSystemClearScript(6);
        GFL_BGSystemSetBGEnabled(6, TRUE);
    }
    /* BG4 (prio 1): 3 transparent text BmpWindows (charBase 0x00000, size 0x3400 = 416 tiles, scrBase 0x7000) */
    {
        BGSetup s4 = { 0, 0, 0x800, 0, BGRES_256x256, GX_BG_COLORMODE_16,
                       GX_BG_SCRBASE(0x7000), GX_BG_CHARBASE(0x00000), 0x3400,
                       GX_BG_EXTPLTT_01, 1, GX_BG_AREAOVER_XLU, FALSE };
        GFL_BGSystemCreateBG(4, &s4, BGMODE_TEXT);
        GFL_BGSystemSetBGPriority(4, 1);
        GFL_BGSystemFillChar(4, 0, 1, 0);
        GFL_BGSystemFillScriptArea(4, 0, 0, 0, 32, 24, 0);
        GFL_BGSystemLoadScript(4);
        GFL_BGSystemSetBGEnabled(4, TRUE);
    }
    /* BG5 (prio 0): charBase 0x04000, size 0x2000 (0x4000..0x5FFF), scrBase 0x7800:
     *   - 0x4000..0x41FF: Official AppMenuCommon glossy bottom bar (rows 21..23, pal 14)
     *   - 0x4200..0x461F: Empty tile + 2-frame 32x32 Pokémon Icon (pals 2..5)
     *   - 0x5000..0x5FFF: Official InfoWindow live top bar (rows 0..1, pal 15) */
    {
        BGSetup s5 = { 0, 0, 0x800, 0, BGRES_256x256, GX_BG_COLORMODE_16,
                       GX_BG_SCRBASE(0x7800), GX_BG_CHARBASE(0x04000), 0x2000,
                       GX_BG_EXTPLTT_01, 0, GX_BG_AREAOVER_XLU, FALSE };
        static const u8 kZeroTile[32] = { 0 };
        GFL_BGSystemCreateBG(5, &s5, BGMODE_TEXT);
        GFL_BGSystemSetBGPriority(5, 0);
        GFL_BGSystemLoadChar(5, kZeroTile, sizeof(kZeroTile), DXNP_EMPTY_TILE);
        GFL_BGSystemFillScriptArea(5, DXNP_EMPTY_TILE, 0, 0, 32, 24, 0);
        GFL_BGSystemLoadScript(5);
        GFL_BGSystemSetBGEnabled(5, TRUE);
    }

    /* Load genuine BW2 Dowsing Machine Radar BG (BG7) + crisp opaque BW2 Pokédex-style data cards (BG6) */
    load_native_dowsing_radar_bg(7, DXNP_DOWSING_BASE_TILE, heap_id);
    load_radar_hud_cards(6, DXNP_GLASS_BASE_TILE, 6u);
    G2S_BlendNone();

    /* Official BW2 Font palette (ARCID_FONT[5]) in Sub BG slot 7 — identical to Pokédex & Habitat List! */
    GFL_BGSystemLoadNCLRDefault(ARCID_FONT, 5, PALTYPE_SUB_BG, 7u * 32u, 32u, heap_id);

    /* Official BW2 InfoWindow (live clock, IR/Online/Wireless, battery) on BG5 rows 0..1 */
    InfoWindow_Init(5, 15, gd, heap_id);
    pw->info_window_init = true;

    /* Official BW2 AppMenuCommon glossy bottom bar on BG5 rows 21..23 */
    load_native_touch_bar_bg(5, DXNP_BAR_BASE_TILE, DXNP_BAR_MAX_TILES, 14u, heap_id);

    /* Official Sub OBJ actors (Field Sub OBJ uses 32K mapping 0) */
    pw->obj_unit = CellActorUnit_Create(12, 0, heap_id);
    if (pw->obj_unit != NULL) {
        CellActorUnit_UseSystemRenderer(pw->obj_unit);
        GFL_BGSystemSetBGEnabledB(GX_PLANEMASK_OBJ, TRUE);

        ArcTool *arc = GFL_ArcSystemCreateFileHandle(getUINarcIdx(), heap_id);
        if (arc != NULL) {
            pw->close_pal   = CellActorSystem_LoadPlttRange(arc, AppMenuCommon_GetTouchBarPaletteFile(),
                                                            CELL_ACTOR_VRAM_SUB, 0x20u, 0u, 3u, heap_id);
            pw->close_chars = CellActorSystem_LoadChars(arc, AppMenuCommon_GetTouchBarCharFile(), FALSE,
                                                        CELL_ACTOR_VRAM_SUB, heap_id);
            pw->close_cell  = CellActorSystem_LoadCellAnims(arc, AppMenuCommon_GetTouchBarCellFile(0),
                                                            AppMenuCommon_GetTouchBarAnimFile(0), heap_id);

            pw->star_pal   = CellActorSystem_LoadPltt(arc, AppMenuCommon_GetMarkingIconPaletteFile(),
                                                      CELL_ACTOR_VRAM_SUB, 0xA0u, heap_id);
            pw->star_chars = CellActorSystem_LoadChars(arc, AppMenuCommon_GetMarkingIconCharFile(0), FALSE,
                                                       CELL_ACTOR_VRAM_SUB, heap_id);
            pw->star_cell  = CellActorSystem_LoadCellAnims(arc, AppMenuCommon_GetMarkingIconCellFile(0),
                                                           AppMenuCommon_GetMarkingIconAnimFile(0), heap_id);
            GFL_ArcToolFree(arc);

            CellActorSetup setup;
            memset(&setup, 0, sizeof(setup));
            setup.x = 232;
            setup.y = 168;
            setup.sequence = TOUCHBAR_SEQUENCE_CLOSE;
            setup.priority = 0;
            setup.bgPriority = 0;
            pw->close_btn = CellActor_Create(pw->obj_unit, pw->close_chars, pw->close_pal, pw->close_cell,
                                             &setup, CELL_ACTOR_SURFACE_SUB, heap_id);
            if (pw->close_btn != NULL) {
                CellActor_SetAutoAnim(pw->close_btn, TRUE);
                CellActor_SetAutoAnimSpeed(pw->close_btn, 1 << 13);
            }

            /* 3 Official Marking Stars next to "Potential" in hud_win (screen y = 32 + 40 + 6 = 78) */
            for (int s = 0; s < 3; s++) {
                memset(&setup, 0, sizeof(setup));
                setup.x = (s16)(202 + s * 12);
                setup.y = 78;
                setup.sequence = 8; /* Official BW2 Unset/Empty Star on white card */
                setup.priority = 1;
                setup.bgPriority = 0;
                pw->star_actors[s] = CellActor_Create(pw->obj_unit, pw->star_chars, pw->star_pal, pw->star_cell,
                                                      &setup, CELL_ACTOR_SURFACE_SUB, heap_id);
            }

            /* Official Shiny Star (seq 12) */
            memset(&setup, 0, sizeof(setup));
            setup.x = 180;
            setup.y = 138;
            setup.sequence = 12;
            setup.priority = 1;
            setup.bgPriority = 0;
            pw->shiny_star = CellActor_Create(pw->obj_unit, pw->star_chars, pw->star_pal, pw->star_cell,
                                              &setup, CELL_ACTOR_SURFACE_SUB, heap_id);
            if (pw->shiny_star != NULL) {
                CellActor_SetVisible(pw->shiny_star, FALSE);
            }
        }

        /* Official Dowsing Machine 4-way pulsing target reticle (file 12/6/10) centered on the Pokémon */
        ArcTool *dow = GFL_ArcSystemCreateFileHandle(ARCID_DOWSING, heap_id);
        if (dow != NULL) {
            pw->radar_pal       = CellActorSystem_LoadPlttRange(dow, 1u, CELL_ACTOR_VRAM_SUB,
                                                                0xC0u, 0u, 1u, heap_id);
            pw->close_sig_chars = CellActorSystem_LoadChars(dow, 12u, FALSE, CELL_ACTOR_VRAM_SUB, heap_id);
            pw->close_sig_cell  = CellActorSystem_LoadCellAnims(dow, 6u, 10u, heap_id);
            GFL_ArcToolFree(dow);

            CellActorSetup setup;
            memset(&setup, 0, sizeof(setup));
            setup.x = 56;
            setup.y = 82;
            setup.priority = 2;
            setup.bgPriority = 1;
            pw->close_sig_actor = CellActor_Create(pw->obj_unit, pw->close_sig_chars, pw->radar_pal,
                                                   pw->close_sig_cell, &setup, CELL_ACTOR_SURFACE_SUB, heap_id);
            if (pw->close_sig_actor != NULL) {
                CellActor_SetAutoAnim(pw->close_sig_actor, TRUE);
                CellActor_SetVisible(pw->close_sig_actor, FALSE);
            }
        }
    } else {
        GFL_BGSystemSetBGEnabledB(GX_PLANEMASK_OBJ, FALSE);
    }

    /* 3 transparent BmpWindows on BG4 (pal 7, rows 4..18 — strictly inside Dowsing radar bezel!) */
    pw->radar_hdr_win  = BmpWindow_CreateDynamic(4, 2,  4,  10, 2,  7, FALSE);
    pw->radar_stat_win = BmpWindow_CreateDynamic(4, 2,  14, 10, 5,  7, FALSE);
    pw->hud_win        = BmpWindow_CreateDynamic(4, 14, 4,  16, 15, 7, FALSE);
    BmpWindow_FlushMap(pw->radar_hdr_win);
    BmpWindow_FlushMap(pw->radar_stat_win);
    BmpWindow_FlushMap(pw->hud_win);

    pw->font = GFL_FontCreate(ARCID_FONT, 0, 0, 0, heap_id);
    pw->str_buf = GFL_StringBufCreate(128, heap_id);

    Bb2DexNavState *dn = bb2_dexnav_get_state();
    if (dn->species != 0u) {
        dexnav_panel_load_icon(pw, dn->species, dn->form);
    }
    dexnav_panel_redraw(pw, field, 0, 0, 0, false);
    return pw;
}

void bb2_dexnav_subscreen_update(void *work, FieldSubscreen *subscreen, Field *field, BOOL active)
{
    DexNavPanelWork *pw = (DexNavPanelWork *)work;
    if (pw == NULL || field == NULL) {
        return;
    }

    if (pw->info_window_init) {
        InfoWindow_Update();
    }

    /* Handle touch-only native [X] Close button to cancel active DexNav search */
    if (pw->close_state == 1u) {
        if (pw->close_btn == NULL || !CellActor_IsAnimActive(pw->close_btn)) {
            pw->close_state = 2u;
            EncounterSystem *enc_sys = Field_GetEncounterSystem(field);
            if (enc_sys != NULL) {
                EncounterSystem_CancelPhenomenon(enc_sys);
            }
            Bb2DexNavState *dn = bb2_dexnav_get_state();
            dn->active_mode = 0u;
            dn->status = 0u;
            if (subscreen != NULL && FieldSubscreen_IsReady(subscreen)) {
                FieldSubscreen_RequestChange(subscreen, FIELD_SUBSCREEN_ID_DEFAULT);
            }
        }
        return;
    } else if (pw->close_state == 2u) {
        return;
    }

    if (active && pw->close_btn != NULL) {
        u32 tx = 0u, ty = 0u;
        if (GFL_HIDGetTouchPressedPoint(&tx, &ty) && tx >= 232u && ty >= 168u) {
            pw->close_state = 1u;
            CellActor_SetSequence(pw->close_btn, TOUCHBAR_SEQUENCE_CLOSE_PRESSED);
            GFL_SoundSEPlay(DEXNAV_SE_CLOSE);
            return;
        }
    }

    GameSystem *gsys = Field_GetGameSystem(field);
    if (!bb2_dexnav_is_active_in_current_zone(gsys)) {
        if (subscreen != NULL && FieldSubscreen_IsReady(subscreen)) {
            FieldSubscreen_RequestChange(subscreen, FIELD_SUBSCREEN_ID_DEFAULT);
        }
        return;
    }

    Bb2DexNavState *dn = bb2_dexnav_get_state();
    if (dn->species != 0u && (pw->loaded_species != dn->species || pw->loaded_form != dn->form)) {
        dexnav_panel_load_icon(pw, dn->species, dn->form);
        pw->last_sig = 0xFFFFFFFFu;
    }

    /* Animate 2-frame Pokémon icon bounce every 8 frames */
    if (pw->loaded_species != 0u) {
        pw->anim_tick++;
        if (pw->anim_tick >= 8u) {
            pw->anim_tick = 0u;
            pw->anim_frame ^= 1u;
            place_icon_tiles_4x4(5, 5, 8, (pw->anim_frame == 0u) ? DXNP_ICON_F0 : DXNP_ICON_F1, pw->icon_pal);
            GFL_BGSystemQueueScriptLoad(5);
        }
    }

    /* Compute live direction vector & distance to active shaking spot */
    GameData *gd = GSYS_GetGameData(gsys);
    EncounterState *es = (gd != NULL) ? GameData_GetEncounterState(gd) : NULL;
    bool spot_active = (es != NULL && es->rareSpot.active != 0u);
    int dx = 0, dz = 0, dist = 0;
    if (spot_active) {
        GridPosition gpos;
        FieldActor_GetGPosition(FieldPlayer_GetActor(Field_GetPlayer(field)), &gpos);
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
              ((u32)spot_active << 31);
    if (sig != pw->last_sig) {
        pw->last_sig = sig;
        dexnav_panel_redraw(pw, field, dx, dz, dist, spot_active);
    }
}

void bb2_dexnav_subscreen_terminate(void *work)
{
    DexNavPanelWork *pw = (DexNavPanelWork *)work;
    if (pw != NULL) {
        if (pw->close_sig_actor != NULL) CellActor_Delete(pw->close_sig_actor);
        if (pw->close_sig_cell != 0u)  CellActorSystem_FreeCellAnims(pw->close_sig_cell);
        if (pw->close_sig_chars != 0u) CellActorSystem_FreeChars(pw->close_sig_chars);
        if (pw->radar_pal != 0u)       CellActorSystem_FreePltt(pw->radar_pal);

        for (int s = 0; s < 3; s++) {
            if (pw->star_actors[s] != NULL) CellActor_Delete(pw->star_actors[s]);
        }
        if (pw->shiny_star != NULL) CellActor_Delete(pw->shiny_star);
        if (pw->star_cell != 0u)  CellActorSystem_FreeCellAnims(pw->star_cell);
        if (pw->star_chars != 0u) CellActorSystem_FreeChars(pw->star_chars);
        if (pw->star_pal != 0u)   CellActorSystem_FreePltt(pw->star_pal);

        if (pw->close_btn != NULL) {
            CellActor_Delete(pw->close_btn);
            pw->close_btn = NULL;
        }
        if (pw->close_cell != 0u)  CellActorSystem_FreeCellAnims(pw->close_cell);
        if (pw->close_chars != 0u) CellActorSystem_FreeChars(pw->close_chars);
        if (pw->close_pal != 0u)   CellActorSystem_FreePltt(pw->close_pal);
        if (pw->obj_unit != NULL) {
            CellActorUnit_Delete(pw->obj_unit);
            pw->obj_unit = NULL;
        }
        if (pw->info_window_init) {
            InfoWindow_Exit();
            pw->info_window_init = false;
        }
        if (pw->str_buf != NULL) GFL_StringBufFree(pw->str_buf);
        if (pw->font != NULL)    GFL_FontFree(pw->font);
        if (pw->radar_hdr_win != NULL)  BmpWindow_Free(pw->radar_hdr_win);
        if (pw->radar_stat_win != NULL) BmpWindow_Free(pw->radar_stat_win);
        if (pw->hud_win != NULL)        BmpWindow_Free(pw->hud_win);
        GFL_HeapFree(pw);
    }
    GFL_BGSystemFreeFilledChar(4, 0, 0);
    for (u8 bg = 4; bg <= 7; bg++) {
        GFL_BGSystemReleaseBG(bg);
        GFL_BGSystemSetBGEnabled(bg, FALSE);
    }
    G2S_BlendNone();
}
