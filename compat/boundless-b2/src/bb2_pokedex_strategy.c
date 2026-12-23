/*
 * Boundless Black 2 Vol. I — Native In-Game Strategy Guide Pokédex (3DS Port)
 *
 * Seamlessly integrates live Strategy Guide data into the native BW2 Pokédex
 * with a unified 5-tab bottom navigation bar [ INFO | AREA | MOVES | CRY | FORMS ],
 * authentic BW2 Summary Screen styling, seamless 400x240 widescreen support,
 * and locked 60 FPS event-driven rendering.
 */

#include "bb2_pokedex_strategy.h"
#include "bb2_ext_save.h"
#include "bb2_pml.h"

#include "types.h"
#include "app/pokedex/pokedex_detail.h"
#include "app/pokedex/pokedex_info.h"
#include "constants/arc.h"
#include "constants/items.h"
#include "constants/sound.h"
#include "constants/text_banks.h"
#include "gfl/archive/archive_arc_tool.h"
#include "gfl/archive/archive_arc_util.h"
#include "gfl/graphics/graphics_bg_system.h"
#include "gfl/graphics/graphics_bmp.h"
#include "gfl/graphics/graphics_bmp_window.h"
#include "gfl/graphics/graphics_cell_actor.h"
#include "gfl/heap/heap.h"
#include "gfl/input/input_key.h"
#include "gfl/input/input_touch_panel.h"
#include "gfl/text/text_message_data.h"
#include "gfl/text/text_string_buffer.h"
#include "nitro/gx.h"
#include "pml/pml_item.h"
#include "pml/pml_pokemon_personal.h"
#include "system/game/game_data.h"
#include "system/save_data/save_data_pokedex.h"
#include "system/sound/sound_system.h"
#include "system/ui/ui_app_menu_common.h"
#include "system/ui/ui_gf_font.h"
#include "system/ui/ui_print_system.h"

#include <string.h>

/* ============================================================================
 * Constants & Archive / Bank IDs
 * ============================================================================ */

#define DEX_RGB555(r, g, b)                                                                                            \
    ((u16)((((u32)(r) >> 3) & 31u) | ((((u32)(g) >> 3) & 31u) << 5) | ((((u32)(b) >> 3) & 31u) << 10)))

#define ARC_WAZADATA        21u   /* a/0/2/1 (raw 36B move data; preserves acc==101 always-hit) */
#define ARC_SCRIPT_MISC     65u   /* a/0/6/5 ([1017] = SCN1 Mega/Primal/Ultra table) */
#define ARC_EGG_MOVES       124u  /* a/1/2/4 */

#define BANK_ITEM_NAMES      64u
#define BANK_SPECIES_NAMES   90u
#define BANK_ABILITY_NAMES   374u
#define BANK_MOVE_DESCS      402u
#define BANK_MOVE_NAMES      403u

#define MEGA_TABLE_FILE_IDX  1017u
#define MEGA_TABLE_START_OFS 6156u
#define MEGA_TABLE_END_OFS   8586u
#define TML1_FILE_IDX        1687u

#define ICON_PLTT_DAT_ID     33u
#define ICON_CELL_DAT_ID     61u
#define ICON_ANIM_DAT_ID     64u

#define SE_DEX_CLICK         SEQ_SE_SELECT3
#define SE_DEX_BEEP          SEQ_SE_BEEP

#define EVO_FLAG_MEGA        0x01u
#define EVO_FLAG_EXPLICIT    0x02u
#define EVO_FLAG_PREEVO      0x04u
#define EVO_FLAG_BASEFORM    0x08u
#define EVO_FLAG_SEEN        0x10u
#define EVO_FLAG_SKIP_STAGE  0x20u

#define TOP_BG_FRAME         6u    /* SUB BG2 (Top physical screen) */
#define BTM_BG_FRAME         2u    /* MAIN BG2 (Bottom touch screen, above y=168..191 nav bar) */
#define PANEL_PAL_SLOT       12u

/* Native BW2 Pokédex 16-Color Palette */
#define COL_CLEAR      0u
#define COL_GRID_RED   1u
#define COL_GRID_LINE  2u
#define COL_CARD_LIGHT 3u
#define COL_CARD_LINE  4u
#define COL_CHARCOAL   5u
#define COL_INK        6u
#define COL_TEXT_SH    7u
#define COL_BLACK      8u
#define COL_WHITE      9u
#define COL_YELLOW     10u
#define COL_CRIMSON    11u
#define COL_ORANGE     12u
#define COL_GREEN      13u
#define COL_BLUE       14u
#define COL_CHAR_LIGHT 15u

#define MOVES_ROWS_PER_PAGE  6u
#define MOVES_SUB_LEVELUP    0u
#define MOVES_SUB_TMHM       1u
#define MOVES_SUB_EGG        2u
#define MOVES_SUB_TUTOR      3u

#define MAX_LV_MOVES    72u
#define MAX_EGG_MOVES   32u
#define MAX_TUT_MOVES   68u
#define MAX_TM_MOVES    224u
#define MAX_EVO_ROWS    12u
#define MAX_EVO_CHAIN   4u
#define MAX_EVO_JUMPS   16u
#define DEX_PREEVO_CAP  1600u
#define MAX_TOP_ICONS   14u
#define MAX_BTM_ICONS   6u
#define CLGRP_INVALID   0xFFFFFFFFu

#define EVO_MODAL_ROWS  6u

#define STRBUF_MAGIC    0xB6F8D2ECu
#define STRBUF_CAP      64u

/* ============================================================================
 * Types & Static State
 * ============================================================================ */

typedef struct {
    u16 size;
    u16 length;
    u32 magic;
    u16 chars[STRBUF_CAP];
} LocalStrBuf;

typedef struct {
    u16 species;
    u16 form;
    u16 egg_idx;
} EggFormEntry;

typedef struct {
    u8  hp, atk, def, spe, spa, spd;
    u8  type1, type2;
    u8  catch_rate;
    u8  form_cnt;
    u16 form_base;
    u16 abil1, abil2, abil_h;
    u16 ev_yield;
    u16 item_common;
    u16 item_rare;
    u16 item_dark;
    u16 base_exp;
    u8  gender_ratio;
    u8  hatch_cycles;
    u8  base_friend;
    u8  growth_rate;
    u8  egg_group1;
    u8  egg_group2;
    u8  tut_special;
    u8  tm_bits[13];
    u32 tut_driftveil;
    u32 tut_lentimas;
    u32 tut_humilau;
    u32 tut_nacrene;
} PersonalInfo;

typedef struct {
    u8 type;
    u8 category;
    u8 power;
    u8 accuracy;
    u8 pp;
    s8 priority;
} MoveInfo;

typedef struct {
    u16 move_id;
    u8  level;
    u8  is_egg;
} MoveRow;

typedef struct {
    u16 move_id;
    u16 num;
    u8  is_hm;
    u8  pad;
} TmRow;

typedef struct {
    u16 move_id;
    u16 num;
    u8  kind; /* 0=Level-Up, 1=TM, 2=HM, 3=Egg, 4=Tutor */
    u8  pad;
} UnifiedMoveEntry;

typedef struct {
    u16 target_sp;
    u16 method;
    u16 param;
    u8  target_form;
    u8  flags; /* bit 0: is_mega, bit 1: explicit_form, bit 2: is_pre_evo, bit 3: is_base_form */
} EvoRow;

typedef struct {
    u16 sp;
    u8  form;
    u8  pad;
} EvoChainNode;

typedef struct {
    u8  top_ready;
    u8  btm_ready;
    u8  active;
    u8  cache_valid;
    BmpWindow *win_top;
    BmpWindow *win_btm;
    Font *font;
    CellActorUnit *clact_unit;
    PokedexDetailHeadbar *headbar;
    MessageData *msg_species;
    MessageData *msg_moves;
    MessageData *msg_move_descs;
    MessageData *msg_abils;
    MessageData *msg_items;
    ArcTool *arc_personal;
    ArcTool *arc_learnsets;
    ArcTool *arc_evos;
    ArcTool *arc_moves;
    ArcTool *arc_egg;
    ArcTool *arc_tml1;
    ArcTool *arc_mega;
    ArcTool *arc_icons;
    u32 mega_file_sz;
    u32 tml1_file_sz;
    u16 tml1_entries;
    u16 tml1_stride;
    HeapID heap_id;
    u16 species;
    u8  form;
    u8  form_cnt;
    u8  seen_form_cnt;
    u8  seen_form_pos;
    u8  evo_sel;
    PokemonDexSave *zukan;
    u8  move_subtab;
    u8  move_page;
    u8  move_sel;
    u16 cache_species;
    u8  cache_form;
    u8  evo_chain_cnt;
    u8  evo_chain_cur;
    u8  evo_tail_branches;
    u8  evo_tail_all_seen;
    u8  evo_has_mega;
    u8  evo_jump_cnt;
    u8  evo_modal;
    u8  evo_modal_top;
    u8  info_page;
    int icon_ev;
    u16 icon_colors[3 * 16];
    u32 pltt_sub;
    u32 pltt_main;
    u32 cell_icons;
    u32 cat_cgr_main[3];
    u32 top_cgr[MAX_TOP_ICONS];
    CellActor *top_clwk[MAX_TOP_ICONS];
    CellActor *btm_clwk[MAX_BTM_ICONS];
    PersonalInfo cur_p;
    u16 lv_cnt;
    u16 egg_cnt;
    u16 tm_cnt;
    u16 tut_cnt;
    u16 evo_cnt;
    MoveRow  lv_cache[MAX_LV_MOVES];
    MoveRow  egg_cache[MAX_EGG_MOVES];
    TmRow    tm_cache[MAX_TM_MOVES];
    TmRow    tut_cache[MAX_TUT_MOVES];
    EvoRow   evo_cache[MAX_EVO_ROWS];
    EvoChainNode evo_chain[MAX_EVO_CHAIN];
    EvoRow   evo_jumps[MAX_EVO_JUMPS];
    UnifiedMoveEntry active_list[MAX_TM_MOVES];
    u16 active_cnt;
} DexPanelState;

static DexPanelState s_dex;
static u8  s_io_buf[540u];
static u16 s_desc_flat[224u];

/* Persistent cross-tab state */
static u8  s_is_moves_tab = 0u;
static u16 s_form_species = 0u;
static u8  s_form_override = 0u;
static u8  s_form_has_override = 0u;
static Bb2DexPromoteToNationalFn s_promote_cb = NULL;
static void *s_promote_ctx = NULL;
static PokedexDetailTouchbar *s_touchbar = NULL;
static u8  s_nav_modal_locked = 0u;
static u8  s_nav_unlock_pending = 0u;

/* Runtime-computed reverse pre-evolution table (populated once from live RomFS) */
static u16 s_preevo_tbl[DEX_PREEVO_CAP];
static u8  s_preevo_ready = 0u;

/* Cached static RomFS tables (loaded once per session to avoid 110+ FS reads/species) */
#define TML1_CACHE_CAP (32u * 1024u)
#define MEGA_CACHE_BYTES (MEGA_TABLE_END_OFS - MEGA_TABLE_START_OFS)
static u8  s_tml1_cache[TML1_CACHE_CAP];
static u32 s_tml1_cache_sz = 0u;
static u8  s_mega_cache[MEGA_CACHE_BYTES];
static u8  s_mega_cache_ready = 0u;

/* Exact regional/alternate form Egg Move index table */
static const EggFormEntry kEggFormTable[50] = {
    {   19u,  1u, 1086u }, {   20u,  1u, 1086u }, {   27u,  1u, 1087u }, {   28u,  1u, 1087u },
    {   37u,  1u, 1088u }, {   38u,  1u, 1088u }, {   50u,  1u, 1089u }, {   51u,  1u, 1089u },
    {   52u,  1u, 1090u }, {   52u,  2u, 1091u }, {   53u,  1u, 1090u }, {   58u,  1u, 1092u },
    {   59u,  1u, 1092u }, {   74u,  1u, 1093u }, {   75u,  1u, 1093u }, {   76u,  1u, 1093u },
    {   77u,  1u, 1094u }, {   78u,  1u, 1094u }, {   79u,  1u, 1095u }, {   80u,  1u, 1095u },
    {   83u,  1u, 1096u }, {   88u,  1u, 1097u }, {   89u,  1u, 1097u }, {  100u,  1u, 1098u },
    {  101u,  1u, 1098u }, {  128u,  1u, 1099u }, {  128u,  2u, 1100u }, {  128u,  3u, 1101u },
    {  194u,  1u, 1102u }, {  199u,  1u, 1095u }, {  211u,  1u, 1103u }, {  215u,  1u, 1104u },
    {  222u,  1u, 1105u }, {  263u,  1u, 1106u }, {  264u,  1u, 1106u }, {  550u,  2u, 1107u },
    {  554u,  1u, 1108u }, {  555u,  2u, 1108u }, {  562u,  1u, 1109u }, {  570u,  1u, 1110u },
    {  571u,  1u, 1110u }, {  618u,  1u, 1111u }, {  929u,  1u, 1112u }, {  929u,  2u, 1113u },
    {  929u,  3u, 1114u }, {  930u,  1u, 1115u }, {  930u,  2u, 1116u }, {  930u,  3u, 1117u },
    {  941u,  1u, 1118u }, {  941u,  2u, 1119u },
};

static const u16 kDexPanelPal[16] = {
    0x0000u,
    DEX_RGB555(186, 32, 16),
    DEX_RGB555(130, 24, 8),
    DEX_RGB555(235, 235, 235),
    DEX_RGB555(219, 219, 219),
    DEX_RGB555(56, 56, 56),
    DEX_RGB555(36, 36, 36),
    DEX_RGB555(184, 184, 184),
    DEX_RGB555(24, 24, 24),
    DEX_RGB555(251, 251, 251),
    DEX_RGB555(247, 190, 24),
    DEX_RGB555(200, 32, 24),
    DEX_RGB555(208, 104, 16),
    DEX_RGB555(40, 152, 56),
    DEX_RGB555(32, 112, 200),
    DEX_RGB555(84, 84, 88),
};

static const char *const kTypeShort[18] = {
    "NRM", "FGT", "FLY", "PSN", "GRD", "RCK",
    "BUG", "GHO", "STL", "FIR", "WTR", "GRS",
    "ELC", "PSY", "ICE", "DRG", "DRK", "FAI"
};

static const char *const kStatLabels[6] = {
    "HP", "Attack", "Defense", "Sp. Atk", "Sp. Def", "Speed"
};

static const u16 kTutorSpecial[7] = {
    518u, 519u, 520u, 338u, 307u, 308u, 434u
};
static const u16 kTutorDriftveil[15] = {
    450u, 343u, 162u, 530u, 324u, 442u, 402u, 529u, 340u, 67u, 441u, 253u, 9u, 7u, 8u
};
static const u16 kTutorLentimas[17] = {
    277u, 335u, 414u, 492u, 356u, 393u, 334u, 387u, 276u, 527u, 196u, 401u, 399u, 428u, 406u, 304u, 231u
};
static const u16 kTutorHumilau[13] = {
    20u, 173u, 282u, 235u, 257u, 272u, 215u, 366u, 143u, 220u, 202u, 409u, 355u
};
static const u16 kTutorNacrene[15] = {
    380u, 388u, 180u, 495u, 270u, 271u, 478u, 472u, 283u, 200u, 278u, 289u, 446u, 214u, 285u
};
static const char *const kTutorCityNames[5] = {
    "Special Tutor", "Driftveil", "Lentimas", "Humilau", "Nacrene"
};
static const char *const kEggGroupNames[16] = {
    "None", "Monster", "Water 1", "Bug", "Flying", "Field", "Fairy", "Grass",
    "Human-Like", "Water 3", "Mineral", "Amorphous", "Water 2", "Ditto", "Dragon", "Undiscovered"
};
static const char *const kGrowthRateNames[6] = {
    "Med. Fast", "Erratic", "Fluctuating", "Med. Slow", "Fast", "Slow"
};

/* Gen 6+ 18x18 Type Effectiveness Chart (row = attacking type, col = defending type) */
static const u8 kTypeChart[18][18] = {
    { 2,  2,  2,  2,  2,  1,  2,  0,  1,  2,  2,  2,  2,  2,  2,  2,  2,  2 },
    { 4,  2,  1,  1,  2,  4,  1,  0,  4,  2,  2,  2,  2,  1,  4,  2,  4,  1 },
    { 2,  4,  2,  2,  2,  1,  4,  2,  1,  2,  2,  4,  1,  2,  2,  2,  2,  2 },
    { 2,  2,  2,  1,  1,  1,  2,  1,  0,  2,  2,  4,  2,  2,  2,  2,  2,  4 },
    { 2,  2,  0,  4,  2,  4,  1,  2,  4,  4,  2,  1,  4,  2,  2,  2,  2,  2 },
    { 2,  1,  4,  2,  1,  2,  4,  2,  1,  4,  2,  2,  2,  2,  4,  2,  2,  2 },
    { 2,  1,  1,  1,  2,  2,  2,  1,  1,  1,  2,  4,  2,  4,  2,  2,  4,  1 },
    { 0,  2,  2,  2,  2,  2,  2,  4,  2,  2,  2,  2,  2,  4,  2,  2,  1,  2 },
    { 2,  2,  2,  2,  2,  4,  2,  2,  1,  1,  1,  2,  1,  2,  4,  2,  2,  4 },
    { 2,  2,  2,  2,  2,  1,  4,  2,  4,  1,  1,  4,  2,  2,  4,  1,  2,  2 },
    { 2,  2,  2,  2,  4,  4,  2,  2,  2,  4,  1,  1,  2,  2,  2,  1,  2,  2 },
    { 2,  2,  1,  1,  4,  4,  1,  2,  1,  1,  4,  1,  2,  2,  2,  1,  2,  2 },
    { 2,  2,  4,  2,  0,  2,  2,  2,  2,  2,  4,  1,  1,  2,  2,  1,  2,  2 },
    { 2,  4,  2,  4,  2,  2,  2,  2,  1,  2,  2,  2,  2,  1,  2,  2,  0,  2 },
    { 2,  2,  4,  2,  4,  2,  2,  2,  1,  1,  1,  4,  2,  2,  1,  4,  2,  2 },
    { 2,  2,  2,  2,  2,  2,  2,  2,  1,  2,  2,  2,  2,  2,  2,  4,  2,  0 },
    { 2,  1,  2,  2,  2,  2,  2,  4,  2,  2,  2,  2,  2,  4,  2,  2,  1,  1 },
    { 2,  4,  2,  1,  2,  2,  2,  2,  1,  1,  2,  2,  2,  2,  2,  4,  4,  2 },
};

/* ============================================================================
 * StringBuf & Low-Level Helpers
 * ============================================================================ */

static void sb_init(LocalStrBuf *sb) {
    sb->size = STRBUF_CAP;
    sb->length = 0u;
    sb->magic = STRBUF_MAGIC;
    sb->chars[0] = 0xFFFFu;
}

static void sb_push(LocalStrBuf *sb, u16 ch) {
    if (sb->length + 1u < sb->size) {
        sb->chars[sb->length++] = ch;
        sb->chars[sb->length] = 0xFFFFu;
    }
}

static void sb_append_ascii(LocalStrBuf *sb, const char *s) {
    if (!s) return;
    while (*s) {
        sb_push(sb, (u16)(u8)(*s));
        s++;
    }
}

static void sb_append_u32(LocalStrBuf *sb, u32 val) {
    u16 tmp[12];
    u32 n = 0u;
    if (val == 0u) {
        sb_push(sb, (u16)'0');
        return;
    }
    while (val > 0u && n < 12u) {
        u32 q = val / 10u;
        u32 r = val - q * 10u;
        tmp[n++] = (u16)('0' + r);
        val = q;
    }
    while (n > 0u) {
        sb_push(sb, tmp[--n]);
    }
}

static void sb_append_u32_pad(LocalStrBuf *sb, u32 val, u32 width, u16 pad_ch) {
    u32 digits = 1u;
    if (val >= 100u) digits = 3u;
    else if (val >= 10u) digits = 2u;
    while (digits < width) {
        sb_push(sb, pad_ch);
        digits++;
    }
    sb_append_u32(sb, val);
}

static void sb_append_msg(LocalStrBuf *sb, MessageData *msg_data, u32 str_id, u32 max_chars) {
    if (!msg_data) return;
    if (str_id >= GFL_MessageDataGetLineCount(msg_data)) return;
    StringBuf *loaded = GFL_MessageDataLoadStringBufferNew(msg_data, str_id);
    if (!loaded) return;
    u32 len = GFL_StringBufGetCharCount(loaded);
    const u16 *chars = GFL_StringBufGetStringPtr(loaded);
    u32 written = 0u;
    for (u32 i = 0u; i < len && written < max_chars; i++) {
        u16 c = chars[i];
        if (c == 0xFFFFu) break;
        if (c == 0xFFFEu || c == 0xF000u) {
            if (c == 0xF000u && i + 2u < len) {
                u16 argc = chars[i + 2u];
                i += 2u + argc;
            }
            continue;
        }
        sb_push(sb, c);
        written++;
    }
    GFL_StringBufFree(loaded);
}

static u32 sb_get_width(const LocalStrBuf *sb) {
    if (!s_dex.font) return 0u;
    return GFL_FontGetBlockWidth((const StringBuf *)sb, s_dex.font, 0u);
}

static void sb_fit_width(LocalStrBuf *sb, u32 max_w) {
    if (!s_dex.font || max_w == 0u) return;
    if (sb_get_width(sb) <= max_w) return;

    while (sb->length > 1u) {
        sb->length--;
        sb->chars[sb->length] = 0xFFFFu;
        while (sb->length > 1u && sb->chars[sb->length - 1u] == (u16)' ') {
            sb->length--;
            sb->chars[sb->length] = 0xFFFFu;
        }
        if (sb->length + 3u < sb->size) {
            u16 saved_len = sb->length;
            sb_push(sb, (u16)'.');
            sb_push(sb, (u16)'.');
            sb_push(sb, (u16)'.');
            if (sb_get_width(sb) <= max_w) return;
            sb->length = saved_len;
            sb->chars[sb->length] = 0xFFFFu;
        }
    }
}

/* ============================================================================
 * Runtime Reverse Pre-Evolution Table Builder (from live a/0/1/6 & a/0/1/9)
 * ============================================================================ */

static u32 read_dex_record(ArcTool *arc, Bb2ArcBatch *batch, u32 id, u8 *out, u32 limit) {
    if (id - batch->first >= batch->count && !bb2_arc_read_batch(arc, id, batch)) {
        u32 size = GFL_ArcToolGetDataLength(arc, id);
        if (size > limit) size = limit;
        if (size) GFL_ArcToolReadRange(arc, id, 0, size, out);
        return size;
    }
    u32 i = id - batch->first;
    u32 size = batch->entries[i].end - batch->entries[i].start;
    if (size > limit) size = limit;
    memcpy(out, batch->data + (batch->entries[i].start - batch->entries[0].start), size);
    return size;
}

static void ensure_preevo_table(void) {
    if (s_preevo_ready || !s_dex.arc_personal || !s_dex.arc_evos) return;
    memset(s_preevo_tbl, 0, sizeof(s_preevo_tbl));

    u32 pers_cnt = GFL_ArcToolGetDataMax(s_dex.arc_personal);
    u32 evo_cnt  = GFL_ArcToolGetDataMax(s_dex.arc_evos);
    if (pers_cnt > DEX_PREEVO_CAP) pers_cnt = DEX_PREEVO_CAP;

    static u8  s_is_alt[DEX_PREEVO_CAP];
    static u16 s_entry_sp[DEX_PREEVO_CAP];
    static u8  s_entry_fm[DEX_PREEVO_CAP];
    static u16 s_form_base[DEX_PREEVO_CAP];
    static u8  s_form_cnt[DEX_PREEVO_CAP];

    memset(s_is_alt, 0, sizeof(s_is_alt));
    memset(s_entry_sp, 0, sizeof(s_entry_sp));
    memset(s_entry_fm, 0, sizeof(s_entry_fm));
    memset(s_form_base, 0, sizeof(s_form_base));
    memset(s_form_cnt, 0, sizeof(s_form_cnt));

    static Bb2ArcBatch batch;
    batch.count = 0;
    /* Pass 1: read form_base / form_cnt and mark alt form slots */
    for (u32 sp = 1u; sp < pers_cnt; sp++) {
        if (sp >= 650u && sp <= 699u) continue;
        u8 hdr[0x24];
        if (read_dex_record(s_dex.arc_personal, &batch, sp, hdr, sizeof(hdr)) < sizeof(hdr)) continue;
        u16 fb = (u16)(hdr[0x1C] | ((u16)hdr[0x1D] << 8));
        u8  fc = hdr[0x20];
        s_form_base[sp] = fb;
        s_form_cnt[sp]  = fc > 0u ? fc : 1u;
        if (fb > 0u && fc > 1u) {
            for (u32 f = 1u; f < fc; f++) {
                u32 idx = (u32)fb + (f - 1u);
                if (idx < pers_cnt) s_is_alt[idx] = 1u;
            }
        }
    }

    /* Pass 2: 1-to-1 entry -> (species, form) map */
    for (u32 sp = 1u; sp < pers_cnt; sp++) {
        if (s_is_alt[sp] || (sp >= 650u && sp <= 699u)) continue;
        if (s_form_cnt[sp] == 0u) continue;
        s_entry_sp[sp] = (u16)sp;
        s_entry_fm[sp] = 0u;
        u16 fb = s_form_base[sp];
        u8  fc = s_form_cnt[sp];
        if (fb > 0u && fc > 1u) {
            for (u32 f = 1u; f < fc; f++) {
                u32 idx = (u32)fb + (f - 1u);
                if (idx < pers_cnt) {
                    s_entry_sp[idx] = (u16)sp;
                    s_entry_fm[idx] = (u8)f;
                }
            }
        }
    }

    batch.count = 0;
    /* Pass 3: direct reverse evolution edges from live a/0/1/9 */
    for (u32 src = 1u; src < pers_cnt && src < evo_cnt; src++) {
        u16 src_sp = s_entry_sp[src];
        if (src_sp == 0u) continue;
        u8 src_fm = s_entry_fm[src];
        u8 raw[60];
        u32 sz = read_dex_record(s_dex.arc_evos, &batch, src, raw, sizeof(raw));
        u32 slots = sz / 6u;
        for (u32 i = 0u; i < slots; i++) {
            u16 method = (u16)(raw[i * 6u] | ((u16)raw[i * 6u + 1u] << 8));
            u16 raw_t  = (u16)(raw[i * 6u + 4u] | ((u16)raw[i * 6u + 5u] << 8));
            if (method == 0u) continue;
            u16 tgt_sp = raw_t & 0x7FFu;
            if (tgt_sp == 0u || tgt_sp >= pers_cnt) continue;
            u32 ef = (raw_t >> 11) & 0x1Fu;
            u8 tgt_fm = 0u;
            if (ef > 0u) {
                tgt_fm = (u8)(ef - 1u);
            } else if (src_fm > 0u && src_fm < s_form_cnt[tgt_sp]) {
                tgt_fm = src_fm;
            }
            u32 tgt_entry = tgt_sp;
            if (tgt_fm > 0u && tgt_fm < s_form_cnt[tgt_sp] && s_form_base[tgt_sp] > 0u) {
                u32 cand = (u32)s_form_base[tgt_sp] + (tgt_fm - 1u);
                if (cand < DEX_PREEVO_CAP) tgt_entry = cand;
            }
            if (tgt_entry > 0u && tgt_entry < DEX_PREEVO_CAP && s_preevo_tbl[tgt_entry] == 0u) {
                s_preevo_tbl[tgt_entry] = (u16)((((u32)src_fm & 0x1Fu) << 11) | (src_sp & 0x7FFu));
            }
        }
    }

    /* Eevee's 8th evolution (Water Stone -> Vaporeon) */
    if (134u < DEX_PREEVO_CAP && s_preevo_tbl[134u] == 0u) {
        s_preevo_tbl[134u] = 133u;
    }

    /* Pass 4: regional evolved forms fallback to base form's pre-evo */
    for (u32 idx = 1u; idx < pers_cnt; idx++) {
        u16 sp = s_entry_sp[idx];
        u8  fm = s_entry_fm[idx];
        if (fm > 0u && sp > 0u && sp < DEX_PREEVO_CAP && s_preevo_tbl[idx] == 0u && s_preevo_tbl[sp] != 0u) {
            s_preevo_tbl[idx] = s_preevo_tbl[sp];
        }
    }

    s_preevo_ready = 1u;
}

/* ============================================================================
 * Native BW2 Type & Category OAM Sprite Manager (a/0/8/2[33..64])
 * ============================================================================ */

static void init_icon_handles(void) {
    s_dex.pltt_sub   = CLGRP_INVALID;
    s_dex.pltt_main  = CLGRP_INVALID;
    s_dex.cell_icons = CLGRP_INVALID;
    for (u32 i = 0u; i < 3u; i++) s_dex.cat_cgr_main[i] = CLGRP_INVALID;
    for (u32 i = 0u; i < MAX_TOP_ICONS; i++) {
        s_dex.top_cgr[i]  = CLGRP_INVALID;
        s_dex.top_clwk[i] = NULL;
    }
    for (u32 i = 0u; i < MAX_BTM_ICONS; i++) {
        s_dex.btm_clwk[i] = NULL;
    }
}

static void clear_top_icons(void) {
    for (u32 i = 0u; i < MAX_TOP_ICONS; i++) {
        if (s_dex.top_clwk[i]) {
            CellActor_Delete(s_dex.top_clwk[i]);
            s_dex.top_clwk[i] = NULL;
        }
        if (s_dex.top_cgr[i] != CLGRP_INVALID) {
            CellActorSystem_FreeChars(s_dex.top_cgr[i]);
            s_dex.top_cgr[i] = CLGRP_INVALID;
        }
    }
}

static void clear_btm_icons(void) {
    for (u32 i = 0u; i < MAX_BTM_ICONS; i++) {
        if (s_dex.btm_clwk[i]) {
            CellActor_Delete(s_dex.btm_clwk[i]);
            s_dex.btm_clwk[i] = NULL;
        }
    }
}

static void release_all_icon_resources(void) {
    clear_top_icons();
    clear_btm_icons();
    for (u32 i = 0u; i < 3u; i++) {
        if (s_dex.cat_cgr_main[i] != CLGRP_INVALID) {
            CellActorSystem_FreeChars(s_dex.cat_cgr_main[i]);
            s_dex.cat_cgr_main[i] = CLGRP_INVALID;
        }
    }
    if (s_dex.cell_icons != CLGRP_INVALID) {
        CellActorSystem_FreeCellAnims(s_dex.cell_icons);
        s_dex.cell_icons = CLGRP_INVALID;
    }
    if (s_dex.pltt_sub != CLGRP_INVALID) {
        CellActorSystem_FreePltt(s_dex.pltt_sub);
        s_dex.pltt_sub = CLGRP_INVALID;
    }
    if (s_dex.pltt_main != CLGRP_INVALID) {
        CellActorSystem_FreePltt(s_dex.pltt_main);
        s_dex.pltt_main = CLGRP_INVALID;
    }
    if (s_dex.arc_icons) {
        GFL_ArcToolFree(s_dex.arc_icons);
        s_dex.arc_icons = NULL;
    }
}

static void setup_icon_resources(void) {
    init_icon_handles();
    if (!s_dex.clact_unit) return;
    s_dex.arc_icons = GFL_ArcSystemCreateFileHandle(ARCID_APP_MENU_COMMON, s_dex.heap_id);
    if (!s_dex.arc_icons) return;

    s_dex.cell_icons = CellActorSystem_LoadCellAnims(s_dex.arc_icons, ICON_CELL_DAT_ID, ICON_ANIM_DAT_ID, s_dex.heap_id);
    if (s_dex.cell_icons == CLGRP_INVALID) return;

    s_dex.pltt_sub = CellActorSystem_LoadPlttRange(
        s_dex.arc_icons, ICON_PLTT_DAT_ID, CELL_ACTOR_VRAM_SUB, 0x40u, 0u, 3u, s_dex.heap_id);

    if (s_is_moves_tab) {
        NNSG2dPaletteData *palette;
        void *file = GFL_G2DIOReadNCLRArc(s_dex.arc_icons, ICON_PLTT_DAT_ID, &palette, s_dex.heap_id);
        if (!file) return;
        if (palette->szByte < sizeof(s_dex.icon_colors)) {
            GFL_HeapFree(file);
            return;
        }
        memcpy(s_dex.icon_colors, palette->pRawData, sizeof(s_dex.icon_colors));
        GFL_HeapFree(file);
        s_dex.icon_ev = -1;
        s_dex.pltt_main = CellActorSystem_LoadPlttRange(
            s_dex.arc_icons, ICON_PLTT_DAT_ID, CELL_ACTOR_VRAM_MAIN, 0x40u, 0u, 3u, s_dex.heap_id);
        if (s_dex.pltt_main != CLGRP_INVALID) {
            for (u32 c = 0u; c < 3u; c++) {
                u32 dat_id = AppMenuCommon_GetCategoryIconCharFile((u8)c);
                s_dex.cat_cgr_main[c] = CellActorSystem_LoadChars(
                    s_dex.arc_icons, dat_id, FALSE, CELL_ACTOR_VRAM_MAIN, s_dex.heap_id);
            }
        }
    }
}

static u32 add_top_icon(u32 dat_id, u32 pal_no, s32 left_x, s32 top_y) {
    if (!s_dex.clact_unit || !s_dex.arc_icons ||
        s_dex.pltt_sub == CLGRP_INVALID || s_dex.cell_icons == CLGRP_INVALID) {
        return 0u;
    }
    u32 slot = MAX_TOP_ICONS;
    for (u32 i = 0u; i < MAX_TOP_ICONS; i++) {
        if (!s_dex.top_clwk[i]) { slot = i; break; }
    }
    if (slot >= MAX_TOP_ICONS) return 0u;

    u32 cgr = CellActorSystem_LoadChars(s_dex.arc_icons, dat_id, FALSE, CELL_ACTOR_VRAM_SUB, s_dex.heap_id);
    if (cgr == CLGRP_INVALID) return 0u;

    CellActorSetup wk;
    memset(&wk, 0, sizeof(wk));
    wk.x = (s16)(left_x + 16);
    wk.y = (s16)(top_y + 8);
    wk.sequence = 0u;
    wk.priority = 0u;
    wk.bgPriority = 1u;

    CellActor *clwk = CellActor_Create(
        s_dex.clact_unit, cgr, s_dex.pltt_sub, s_dex.cell_icons, &wk, CELL_ACTOR_SURFACE_SUB, s_dex.heap_id);
    if (!clwk) {
        CellActorSystem_FreeChars(cgr);
        return 0u;
    }
    CellActor_SetPalette(clwk, pal_no, 1u);
    CellActor_SetBgPriority(clwk, 1u);
    CellActor_SetAutoAnim(clwk, FALSE);
    CellActor_SetVisible(clwk, TRUE);
    s_dex.top_cgr[slot]  = cgr;
    s_dex.top_clwk[slot] = clwk;
    return 1u;
}

static u32 add_top_type_icon(u32 type_id, s32 left_x, s32 vis_top_y) {
    if (type_id >= 18u) type_id = 0u;
    return add_top_icon(
        AppMenuCommon_GetTypeIconCharFile((u8)type_id),
        AppMenuCommon_GetTypeIconPaletteIndex((u8)type_id),
        left_x, vis_top_y - 2);
}

static u32 add_top_cat_icon(u32 cat_id, s32 left_x, s32 vis_top_y) {
    if (cat_id > 2u) cat_id = 0u;
    return add_top_icon(
        AppMenuCommon_GetCategoryIconCharFile((u8)cat_id),
        AppMenuCommon_GetCategoryIconPaletteIndex((u8)cat_id),
        left_x, vis_top_y - 1);
}

static u32 set_btm_cat_icon(u32 slot, u32 cat_id, s32 left_x, s32 vis_top_y) {
    if (slot >= MAX_BTM_ICONS || cat_id > 2u) return 0u;
    if (!s_dex.clact_unit || s_dex.pltt_main == CLGRP_INVALID ||
        s_dex.cell_icons == CLGRP_INVALID || s_dex.cat_cgr_main[cat_id] == CLGRP_INVALID) {
        return 0u;
    }
    CellActorSetup wk;
    memset(&wk, 0, sizeof(wk));
    wk.x = (s16)(left_x + 16);
    wk.y = (s16)(vis_top_y - 1 + 8);
    wk.sequence = 0u;
    wk.priority = 0u;
    wk.bgPriority = 1u;

    CellActor *clwk = CellActor_Create(
        s_dex.clact_unit, s_dex.cat_cgr_main[cat_id], s_dex.pltt_main, s_dex.cell_icons,
        &wk, CELL_ACTOR_SURFACE_MAIN, s_dex.heap_id);
    if (!clwk) return 0u;
    CellActor_SetPalette(clwk, AppMenuCommon_GetCategoryIconPaletteIndex((u8)cat_id), 1u);
    CellActor_SetBgPriority(clwk, 1u);
    CellActor_SetAutoAnim(clwk, FALSE);
    CellActor_SetVisible(clwk, TRUE);
    s_dex.btm_clwk[slot] = clwk;
    return 1u;
}

/* ============================================================================
 * Pixel-Authentic Gen 5 BW2 Pokédex Drawing Primitives
 * ============================================================================ */

static void fill_rect(GFLBitmap *bmp, u32 x, u32 y, u32 w, u32 h, u32 col) {
    if (w == 0u || h == 0u) return;
    GFL_BitmapFillArea(bmp, (s16)x, (s16)y, (u16)w, (u16)h, (u8)col);
}

static void draw_text_sb(GFLBitmap *bmp, s32 x, s32 y, const LocalStrBuf *sb, u32 fg, u32 sh) {
    if (!s_dex.font) return;
    u16 col = (u16)PRINT_COLOR(fg, sh, 0u);
    GFL_TextRendererDrawToBitmapEx(bmp, (s16)x, (s16)y, (const StringBuf *)sb, s_dex.font, col);
}

static void draw_text_sb_fit(GFLBitmap *bmp, s32 x, s32 y, u32 max_w,
                             LocalStrBuf *sb, u32 fg, u32 sh) {
    sb_fit_width(sb, max_w);
    draw_text_sb(bmp, x, y, sb, fg, sh);
}

static void draw_text(GFLBitmap *bmp, s32 x, s32 y, const char *s, u32 fg, u32 sh) {
    LocalStrBuf sb;
    sb_init(&sb);
    sb_append_ascii(&sb, s);
    draw_text_sb(bmp, x, y, &sb, fg, sh);
}

static void draw_text_right(GFLBitmap *bmp, s32 right_x, s32 y, const LocalStrBuf *sb, u32 fg, u32 sh) {
    if (!s_dex.font) return;
    u32 w = sb_get_width(sb);
    draw_text_sb(bmp, right_x - (s32)w, y, sb, fg, sh);
}

/* Bottom screen crimson 8x8 grid: start vertical lines at x=4 so col 0 is COL_GRID_RED (clean WIDE_FILL!) */
static void draw_pokedex_grid_btm(GFLBitmap *bmp, u32 y0, u32 h) {
    fill_rect(bmp, 0u, y0, 256u, h, COL_GRID_RED);
    for (u32 gx = 4u; gx < 256u; gx += 8u) {
        fill_rect(bmp, gx, y0, 1u, h, COL_GRID_LINE);
    }
    u32 y_end = y0 + h;
    u32 gy = (y0 + 7u) & ~7u;
    for (; gy < y_end; gy += 8u) {
        fill_rect(bmp, 0u, gy, 256u, 1u, COL_GRID_LINE);
    }
}

static void draw_silver_grid_lines(GFLBitmap *bmp, u32 x, u32 y, u32 w, u32 h) {
    u32 x_end = x + w;
    u32 y_end = y + h;
    for (u32 gx = (x + 7u) & ~7u; gx < x_end; gx += 8u) {
        fill_rect(bmp, gx, y, 1u, h, COL_CARD_LINE);
    }
    for (u32 gy = (y + 7u) & ~7u; gy < y_end; gy += 8u) {
        fill_rect(bmp, x, gy, w, 1u, COL_CARD_LINE);
    }
}

static void draw_summary_stat_panel(GFLBitmap *bmp, u32 lx, u32 split_x, u32 y, u32 right_w, u32 h, u32 cut) {
    u32 lw = split_x - lx;
    fill_rect(bmp, lx, y, lw, h, COL_CHARCOAL);
    for (u32 gx = (lx + 8u) & ~7u; gx < split_x; gx += 8u) {
        fill_rect(bmp, gx, y + 1u, 1u, h - 2u, COL_CHAR_LIGHT);
    }
    for (u32 gy = (y + 8u) & ~7u; gy < y + h - 1u; gy += 8u) {
        fill_rect(bmp, lx + 1u, gy, lw - 1u, 1u, COL_CHAR_LIGHT);
    }
    fill_rect(bmp, lx, y,          lw, 1u, COL_BLACK);
    fill_rect(bmp, lx, y,          1u, h,  COL_BLACK);
    fill_rect(bmp, lx, y + h - 1u, lw, 1u, COL_BLACK);
    fill_rect(bmp, lx + 1u, y + 1u, lw - 1u, 1u, COL_CHAR_LIGHT);

    for (u32 dy = 0u; dy < h; dy++) {
        u32 trim = (dy < cut) ? (cut - dy) : 0u;
        u32 row_w = (right_w > trim) ? (right_w - trim) : 0u;
        if (row_w == 0u) continue;
        fill_rect(bmp, split_x, y + dy, row_w, 1u, COL_CARD_LIGHT);
        if (((y + dy) & 7u) == 0u && dy > 0u && dy + 1u < h) {
            fill_rect(bmp, split_x + 1u, y + dy, row_w > 2u ? (row_w - 2u) : 0u, 1u, COL_CARD_LINE);
        }
    }
    for (u32 gx = (split_x + 8u) & ~7u; gx < split_x + right_w - 1u; gx += 8u) {
        u32 dx_from_r = (split_x + right_w - 1u) - gx;
        u32 y_start = (dx_from_r < cut) ? (y + (cut - dx_from_r) + 1u) : (y + 1u);
        if (y_start < y + h - 1u) {
            fill_rect(bmp, gx, y_start, 1u, (y + h - 1u) - y_start, COL_CARD_LINE);
        }
    }
    fill_rect(bmp, split_x, y, right_w - cut, 1u, COL_BLACK);
    fill_rect(bmp, split_x, y, 1u, h, COL_BLACK);
    fill_rect(bmp, split_x, y + h - 1u, right_w, 1u, COL_BLACK);
    fill_rect(bmp, split_x + right_w - 1u, y + cut, 1u, h - cut, COL_BLACK);
    for (u32 i = 0u; i <= cut; i++) {
        fill_rect(bmp, split_x + (right_w - cut) + i - 1u, y + i, 2u, 1u, COL_BLACK);
    }
}

static void draw_summary_ribbon(GFLBitmap *bmp, u32 y, u32 h, u32 tab_w, const char *label) {
    u32 half = h >> 1;
    u32 x0 = 6u;
    u32 x_end = 250u;
    u32 split = x0 + tab_w;

    for (u32 dy = 0u; dy < h; dy++) {
        u32 d = (dy < half) ? (half - dy) : (dy - half);
        u32 indent = d >> 1;
        u32 lx = x0 + indent;
        u32 rx = x_end - indent;
        u32 chevron = (half > d) ? (half - d) : 0u;
        u32 mid = split + (chevron >> 1);

        fill_rect(bmp, lx,      y + dy, 1u, 1u, COL_BLACK);
        fill_rect(bmp, rx - 1u, y + dy, 1u, 1u, COL_BLACK);

        if (mid > lx + 1u) {
            fill_rect(bmp, lx + 1u, y + dy, mid - (lx + 1u), 1u, COL_CHARCOAL);
        }
        fill_rect(bmp, mid,      y + dy, 2u, 1u, COL_CARD_LIGHT);
        fill_rect(bmp, mid + 2u, y + dy, 2u, 1u, COL_CHARCOAL);
        fill_rect(bmp, mid + 4u, y + dy, 2u, 1u, COL_CARD_LIGHT);
        fill_rect(bmp, mid + 6u, y + dy, 1u, 1u, COL_CHAR_LIGHT);
        u32 rstart = mid + 7u;
        if (rx - 1u > rstart) {
            fill_rect(bmp, rstart, y + dy, (rx - 1u) - rstart, 1u, COL_CARD_LIGHT);
            if (((y + dy) & 7u) == 0u && dy > 0u && dy + 1u < h) {
                fill_rect(bmp, rstart, y + dy, (rx - 1u) - rstart, 1u, COL_CARD_LINE);
            }
        }
    }
    fill_rect(bmp, x0 + (half >> 1), y,          (x_end - x0) - (half & ~1u), 1u, COL_BLACK);
    fill_rect(bmp, x0 + (half >> 1), y + h - 1u, (x_end - x0) - (half & ~1u), 1u, COL_BLACK);

    draw_text(bmp, (s32)x0 + 8, (s32)y, label, COL_WHITE, COL_BLACK);
}

static void draw_summary_subbox(GFLBitmap *bmp, u32 x, u32 y, u32 w, u32 h) {
    fill_rect(bmp, x, y, w, h, COL_CARD_LIGHT);
    draw_silver_grid_lines(bmp, x + 1u, y, w - 2u, h - 1u);
    fill_rect(bmp, x,          y,          1u, h,  COL_BLACK);
    fill_rect(bmp, x + w - 1u, y,          1u, h,  COL_BLACK);
    fill_rect(bmp, x,          y + h - 1u, w,  1u, COL_BLACK);
}

static void draw_bw2_metal_btn(GFLBitmap *bmp, u32 x, u32 y, u32 w, u32 h, u32 enabled) {
    u32 rim  = enabled ? COL_CARD_LIGHT : COL_CHAR_LIGHT;
    u32 fill = enabled ? COL_CHARCOAL   : COL_INK;
    fill_rect(bmp, x + 2u, y,      w - 4u, h,      COL_BLACK);
    fill_rect(bmp, x + 1u, y + 1u, w - 2u, h - 2u, COL_BLACK);
    fill_rect(bmp, x,      y + 2u, w,      h - 4u, COL_BLACK);

    fill_rect(bmp, x + 2u, y + 1u, w - 4u, h - 2u, rim);
    fill_rect(bmp, x + 1u, y + 2u, w - 2u, h - 4u, rim);

    fill_rect(bmp, x + 3u, y + 2u, w - 6u, h - 4u, fill);
    fill_rect(bmp, x + 2u, y + 3u, w - 4u, h - 6u, fill);
}

static void draw_tri_arrow(GFLBitmap *bmp, u32 x, u32 y, u32 right, u32 col) {
    if (right) {
        fill_rect(bmp, x,      y,      1u, 7u, col);
        fill_rect(bmp, x + 1u, y + 1u, 1u, 5u, col);
        fill_rect(bmp, x + 2u, y + 2u, 1u, 3u, col);
        fill_rect(bmp, x + 3u, y + 3u, 1u, 1u, col);
    } else {
        fill_rect(bmp, x + 3u, y,      1u, 7u, col);
        fill_rect(bmp, x + 2u, y + 1u, 1u, 5u, col);
        fill_rect(bmp, x + 1u, y + 2u, 1u, 3u, col);
        fill_rect(bmp, x,      y + 3u, 1u, 1u, col);
    }
}

static void draw_ds_btn_circle(GFLBitmap *bmp, u32 x, u32 y, u32 btn_id, u32 col) {
    fill_rect(bmp, x + 2u, y,      5u, 1u, col);
    fill_rect(bmp, x + 2u, y + 8u, 5u, 1u, col);
    fill_rect(bmp, x,      y + 2u, 1u, 5u, col);
    fill_rect(bmp, x + 8u, y + 2u, 1u, 5u, col);
    fill_rect(bmp, x + 1u, y + 1u, 1u, 1u, col);
    fill_rect(bmp, x + 7u, y + 1u, 1u, 1u, col);
    fill_rect(bmp, x + 1u, y + 7u, 1u, 1u, col);
    fill_rect(bmp, x + 7u, y + 7u, 1u, 1u, col);
    if (btn_id == 0u) {
        fill_rect(bmp, x + 4u, y + 2u, 1u, 1u, col);
        fill_rect(bmp, x + 3u, y + 3u, 1u, 4u, col);
        fill_rect(bmp, x + 5u, y + 3u, 1u, 4u, col);
        fill_rect(bmp, x + 4u, y + 4u, 1u, 1u, col);
    } else if (btn_id == 1u) {
        fill_rect(bmp, x + 3u, y + 2u, 1u, 2u, col);
        fill_rect(bmp, x + 5u, y + 2u, 1u, 2u, col);
        fill_rect(bmp, x + 4u, y + 4u, 1u, 3u, col);
    } else {
        fill_rect(bmp, x + 3u, y + 2u, 1u, 5u, col);
        fill_rect(bmp, x + 4u, y + 2u, 1u, 1u, col);
        fill_rect(bmp, x + 4u, y + 4u, 1u, 1u, col);
        fill_rect(bmp, x + 4u, y + 6u, 1u, 1u, col);
        fill_rect(bmp, x + 5u, y + 3u, 1u, 1u, col);
        fill_rect(bmp, x + 5u, y + 5u, 1u, 1u, col);
    }
}

static void draw_pokedex_corner_notch(GFLBitmap *bmp, u32 x, u32 y) {
    for (u32 dy = 0u; dy < 5u; dy++) {
        u32 w = 40u + dy;
        fill_rect(bmp, x, y + dy, w, 1u, COL_BLACK);
    }
    for (u32 s = 0u; s < 3u; s++) {
        u32 sx = x + 23u + s * 4u;
        fill_rect(bmp, sx + 0u, y + 1u, 2u, 1u, COL_YELLOW);
        fill_rect(bmp, sx + 1u, y + 2u, 2u, 1u, COL_YELLOW);
        fill_rect(bmp, sx + 2u, y + 3u, 2u, 1u, COL_YELLOW);
    }
}

static void draw_pokedex_dark_box(GFLBitmap *bmp, u32 x, u32 y, u32 w, u32 h) {
    draw_pokedex_corner_notch(bmp, x, y - 5u);
    fill_rect(bmp, x, y, w, h, COL_BLACK);
    fill_rect(bmp, x + 1u, y + 1u, w - 2u, h - 2u, COL_CHARCOAL);
    fill_rect(bmp, x + 1u, y + 1u, w - 2u, 1u, COL_CHAR_LIGHT);
}

static void draw_micro_tag(GFLBitmap *bmp, u32 x, u32 y, u32 fill_col, u32 is_mega) {
    fill_rect(bmp, x,      y,      17u, 11u, COL_BLACK);
    fill_rect(bmp, x + 1u, y + 1u, 15u,  9u, fill_col);
    u32 gx = x + 3u;
    u32 gy = y + 3u;
    if (!is_mega) {
        u32 hx = gx + 1u;
        fill_rect(bmp, hx,      gy,      1u, 5u, COL_WHITE);
        fill_rect(bmp, hx + 3u, gy,      1u, 5u, COL_WHITE);
        fill_rect(bmp, hx + 1u, gy + 2u, 2u, 1u, COL_WHITE);
        u32 ax = hx + 5u;
        fill_rect(bmp, ax + 1u, gy,      2u, 1u, COL_WHITE);
        fill_rect(bmp, ax,      gy + 1u, 1u, 4u, COL_WHITE);
        fill_rect(bmp, ax + 3u, gy + 1u, 1u, 4u, COL_WHITE);
        fill_rect(bmp, ax + 1u, gy + 2u, 2u, 1u, COL_WHITE);
    } else {
        fill_rect(bmp, gx + 2u, gy,      1u, 5u, COL_WHITE);
        fill_rect(bmp, gx,      gy + 2u, 5u, 1u, COL_WHITE);
        u32 mx = gx + 6u;
        fill_rect(bmp, mx,      gy,      1u, 5u, COL_WHITE);
        fill_rect(bmp, mx + 4u, gy,      1u, 5u, COL_WHITE);
        fill_rect(bmp, mx + 1u, gy + 1u, 1u, 1u, COL_WHITE);
        fill_rect(bmp, mx + 3u, gy + 1u, 1u, 1u, COL_WHITE);
        fill_rect(bmp, mx + 2u, gy + 2u, 1u, 1u, COL_WHITE);
    }
}

static void draw_pill_badge(GFLBitmap *bmp, u32 x, u32 y, u32 w, u32 h, u32 fill_col, const char *txt) {
    fill_rect(bmp, x,      y,      w,      h,      COL_BLACK);
    fill_rect(bmp, x + 1u, y + 1u, w - 2u, h - 2u, fill_col);
    LocalStrBuf sb;
    sb_init(&sb);
    sb_append_ascii(&sb, txt);
    u32 tw = s_dex.font ? sb_get_width(&sb) : (w - 4u);
    s32 tx = (s32)x + (((s32)w - (s32)tw) / 2);
    if (tx < (s32)x + 2) tx = (s32)x + 2;
    draw_text_sb(bmp, tx, (s32)y - 1, &sb, COL_WHITE, fill_col);
}

static void draw_wrapped_msg_desc(GFLBitmap *bmp, s32 x, s32 y, u32 max_w,
                                  u32 max_lines, u32 line_h,
                                  MessageData *msg_data, u32 str_id, u32 fg, u32 sh) {
    if (!msg_data || !s_dex.font) return;
    if (str_id >= GFL_MessageDataGetLineCount(msg_data)) return;
    StringBuf *loaded = GFL_MessageDataLoadStringBufferNew(msg_data, str_id);
    if (!loaded) return;
    u32 raw_len = GFL_StringBufGetCharCount(loaded);
    const u16 *raw_chars = GFL_StringBufGetStringPtr(loaded);

    u32 flen = 0u;
    for (u32 i = 0u; i < raw_len && flen < 223u; i++) {
        u16 c = raw_chars[i];
        if (c == 0xFFFFu) break;
        if (c == 0xF000u) {
            if (i + 2u < raw_len) i += 2u + raw_chars[i + 2u];
            continue;
        }
        if (c == 0xFFFEu || c == (u16)'\n' || c == (u16)'\r') {
            if (flen > 0u && s_desc_flat[flen - 1u] != (u16)' ') s_desc_flat[flen++] = (u16)' ';
            continue;
        }
        if (c == (u16)' ' && (flen == 0u || s_desc_flat[flen - 1u] == (u16)' ')) continue;
        s_desc_flat[flen++] = c;
    }
    GFL_StringBufFree(loaded);

    u32 pos = 0u;
    u32 line = 0u;
    while (pos < flen && line < max_lines) {
        while (pos < flen && s_desc_flat[pos] == (u16)' ') pos++;
        if (pos >= flen) break;

        LocalStrBuf sb;
        sb_init(&sb);
        u32 last_space_src = 0u;
        u32 last_space_len = 0u;
        u32 p = pos;
        while (p < flen && sb.length + 1u < sb.size) {
            u16 c = s_desc_flat[p];
            if (c == (u16)' ') {
                last_space_src = p;
                last_space_len = sb.length;
            }
            sb_push(&sb, c);
            u32 w = sb_get_width(&sb);
            if (w > max_w) {
                if (last_space_len > 0u) {
                    sb.length = (u16)last_space_len;
                    sb.chars[sb.length] = 0xFFFFu;
                    p = last_space_src + 1u;
                } else if (sb.length > 1u) {
                    sb.length--;
                    sb.chars[sb.length] = 0xFFFFu;
                }
                break;
            }
            p++;
        }
        if (line + 1u == max_lines && p < flen) {
            sb_push(&sb, (u16)'.');
            sb_push(&sb, (u16)'.');
            sb_push(&sb, (u16)'.');
            sb_fit_width(&sb, max_w);
        }
        draw_text_sb(bmp, x, y + (s32)(line * line_h), &sb, fg, sh);
        pos = p;
        line++;
    }
}

/* ============================================================================
 * Bounds-Safe Live ROM NARC Loaders
 * ============================================================================ */

static u32 resolve_entry_idx(u32 species, u32 form, u16 form_base, u8 form_cnt) {
    if (form > 0u && form < form_cnt && form_base > 0u) {
        return (u32)form_base + (form - 1u);
    }
    return species;
}

static u32 resolve_egg_idx(u32 species, u32 form) {
    if (form > 0u) {
        for (u32 i = 0u; i < 50u; i++) {
            if (kEggFormTable[i].species == species && kEggFormTable[i].form == form) {
                return kEggFormTable[i].egg_idx;
            }
        }
    }
    return species;
}

static void parse_personal_bytes(const u8 *raw, u32 sz, PersonalInfo *out) {
    memset(out, 0, sizeof(*out));
    if (!raw || sz < 0x35u) return;

    out->hp           = raw[0x00];
    out->atk          = raw[0x01];
    out->def          = raw[0x02];
    out->spe          = raw[0x03];
    out->spa          = raw[0x04];
    out->spd          = raw[0x05];
    out->type1        = raw[0x06] < 18u ? raw[0x06] : 0u;
    out->type2        = raw[0x07] < 18u ? raw[0x07] : out->type1;
    out->catch_rate   = raw[0x08];
    out->ev_yield     = (u16)(raw[0x0A] | ((u16)raw[0x0B] << 8));
    out->item_common  = (u16)(raw[0x0C] | ((u16)raw[0x0D] << 8));
    out->item_rare    = (u16)(raw[0x0E] | ((u16)raw[0x0F] << 8));
    out->item_dark    = (u16)(raw[0x10] | ((u16)raw[0x11] << 8));
    out->gender_ratio = raw[0x12];
    out->hatch_cycles = raw[0x13];
    out->base_friend  = raw[0x14];
    out->growth_rate  = raw[0x15];
    out->egg_group1   = raw[0x16];
    out->egg_group2   = raw[0x17];
    out->form_base    = (u16)(raw[0x1C] | ((u16)raw[0x1D] << 8));
    out->form_cnt     = raw[0x20] > 0u ? raw[0x20] : 1u;
    out->base_exp     = (u16)(raw[0x22] | ((u16)raw[0x23] << 8));

    for (u32 i = 0u; i < 13u; i++) {
        out->tm_bits[i] = raw[0x28u + i];
    }

    u32 has_ext = (sz >= 60u && raw[0x39] == 0x42u && raw[0x3A] == 0x32u && raw[0x3B] == 0x01u);
    out->abil1  = (u16)(raw[0x18] | (has_ext ? ((u16)raw[0x35] << 8) : 0u));
    out->abil2  = (u16)(raw[0x19] | (has_ext ? ((u16)raw[0x36] << 8) : 0u));
    out->abil_h = (u16)(raw[0x1A] | (has_ext ? ((u16)raw[0x37] << 8) : 0u));

    if (sz >= 0x39u) {
        out->tut_special = raw[0x38] & 0x7Fu;
    }
    if (sz >= 0x4Cu) {
        out->tut_driftveil = (u32)raw[0x3C] | ((u32)raw[0x3D] << 8) | ((u32)raw[0x3E] << 16) | ((u32)raw[0x3F] << 24);
        out->tut_lentimas  = (u32)raw[0x40] | ((u32)raw[0x41] << 8) | ((u32)raw[0x42] << 16) | ((u32)raw[0x43] << 24);
        out->tut_humilau   = (u32)raw[0x44] | ((u32)raw[0x45] << 8) | ((u32)raw[0x46] << 16) | ((u32)raw[0x47] << 24);
        out->tut_nacrene   = (u32)raw[0x48] | ((u32)raw[0x49] << 8) | ((u32)raw[0x4A] << 16) | ((u32)raw[0x4B] << 24);
    }
}

static void load_personal(u32 species, u32 form, PersonalInfo *out) {
    memset(out, 0, sizeof(*out));
    if (!s_dex.arc_personal) return;

    u32 fcnt = GFL_ArcToolGetDataMax(s_dex.arc_personal);
    if (species >= fcnt) return;

    u32 bsz = GFL_ArcToolGetDataLength(s_dex.arc_personal, species);
    if (bsz > 96u) bsz = 96u;
    if (bsz < 0x35u) return;
    GFL_ArcToolReadRange(s_dex.arc_personal, species, 0u, bsz, s_io_buf);
    parse_personal_bytes(s_io_buf, bsz, out);

    if (form > 0u && form < out->form_cnt && out->form_base > 0u) {
        u32 fidx = (u32)out->form_base + (form - 1u);
        if (fidx < fcnt) {
            u8  fcnt_saved  = out->form_cnt;
            u16 fbase_saved = out->form_base;
            u32 fsz = GFL_ArcToolGetDataLength(s_dex.arc_personal, fidx);
            if (fsz > 96u) fsz = 96u;
            if (fsz >= 0x35u) {
                GFL_ArcToolReadRange(s_dex.arc_personal, fidx, 0u, fsz, s_io_buf);
                parse_personal_bytes(s_io_buf, fsz, out);
                out->form_cnt  = fcnt_saved;
                out->form_base = fbase_saved;
            }
        }
    }
}

static void read_move_info(u32 move_id, MoveInfo *out) {
    memset(out, 0, sizeof(*out));
    if (!s_dex.arc_moves) return;
    u32 fcnt = GFL_ArcToolGetDataMax(s_dex.arc_moves);
    if (move_id >= fcnt) return;
    u32 sz = GFL_ArcToolGetDataLength(s_dex.arc_moves, move_id);
    if (sz < 8u) return;
    u8 raw[8];
    GFL_ArcToolReadRange(s_dex.arc_moves, move_id, 0u, 8u, raw);
    out->type     = raw[0] < 18u ? raw[0] : 0u;
    out->category = raw[2] <= 2u ? raw[2] : 0u;
    out->power    = raw[3];
    out->accuracy = raw[4];
    out->pp       = raw[5];
    out->priority = (s8)raw[6];
}

static u32 load_evos_and_megas(u32 species, u32 form, u32 entry_idx, EvoRow *dst, u32 max_rows) {
    u32 cnt = 0u;

    if (s_dex.arc_evos) {
        u32 fcnt = GFL_ArcToolGetDataMax(s_dex.arc_evos);
        u32 idx = (entry_idx < fcnt) ? entry_idx : species;
        if (idx < fcnt) {
            u32 sz = GFL_ArcToolGetDataLength(s_dex.arc_evos, idx);
            if (sz > 60u) sz = 60u;
            if (sz >= 6u) {
                u8 evo_raw[60];
                GFL_ArcToolReadRange(s_dex.arc_evos, idx, 0u, sz, evo_raw);
                u32 slots = sz / 6u;
                for (u32 i = 0u; i < slots && cnt < max_rows; i++) {
                    u16 method = (u16)(evo_raw[i * 6u + 0u] | ((u16)evo_raw[i * 6u + 1u] << 8));
                    u16 param  = (u16)(evo_raw[i * 6u + 2u] | ((u16)evo_raw[i * 6u + 3u] << 8));
                    u16 raw_t  = (u16)(evo_raw[i * 6u + 4u] | ((u16)evo_raw[i * 6u + 5u] << 8));
                    if (method == 0u || (raw_t & 0x7FFu) == 0u) continue;
                    u32 hi = (raw_t >> 11) & 0x1Fu;
                    u16 tsp = raw_t & 0x7FFu;
                    u8 tfm = 0u;
                    u8 flg = 0u;
                    if (hi > 0u) {
                        tfm = (u8)(hi - 1u);
                        flg = 2u;
                    } else if (form > 0u) {
                        PersonalInfo tp;
                        load_personal(tsp, 0u, &tp);
                        if (form < tp.form_cnt) tfm = (u8)form;
                    }
                    dst[cnt].method      = method;
                    dst[cnt].param       = param;
                    dst[cnt].target_sp   = tsp;
                    dst[cnt].target_form = tfm;
                    dst[cnt].flags       = flg;
                    cnt++;
                }
            }
        }
    }

    if (species == 133u && form == 0u && cnt < max_rows) {
        u32 has_vap = 0u;
        for (u32 k = 0u; k < cnt; k++) {
            if (dst[k].target_sp == 134u && (dst[k].flags & 1u) == 0u) { has_vap = 1u; break; }
        }
        if (!has_vap) {
            dst[cnt].method      = 8u;
            dst[cnt].param       = 84u;
            dst[cnt].target_sp   = 134u;
            dst[cnt].target_form = 0u;
            dst[cnt].flags       = 0u;
            cnt++;
        }
    }

    if (s_mega_cache_ready) {
        for (u32 off = 0u; off + 18u <= MEGA_CACHE_BYTES && cnt < max_rows; off += 18u) {
            const u8 *r = s_mega_cache + off;
            u16 rec_sp   = (u16)(r[0] | ((u16)r[1] << 8));
            u16 rec_item = (u16)(r[2] | ((u16)r[3] << 8));
            u8  base_fm  = r[8];
            u8  tgt_fm   = r[9];
            u16 req_mv   = (u16)(r[10] | ((u16)r[11] << 8));
            if (rec_sp == 0u || tgt_fm == 0u) continue;
            if (rec_sp == species && base_fm == form) {
                dst[cnt].target_sp   = rec_sp;
                dst[cnt].target_form = tgt_fm;
                if (rec_item > 0u) {
                    dst[cnt].method = 1u;
                    dst[cnt].param  = rec_item;
                } else if (req_mv > 0u) {
                    dst[cnt].method = 2u;
                    dst[cnt].param  = req_mv;
                } else {
                    dst[cnt].method = 0u;
                    dst[cnt].param  = 0u;
                }
                dst[cnt].flags = 1u | 2u;
                cnt++;
            }
        }
    } else if (s_dex.arc_mega && s_dex.mega_file_sz >= MEGA_TABLE_END_OFS) {
        u32 ofs = MEGA_TABLE_START_OFS;
        while (ofs + 18u <= MEGA_TABLE_END_OFS && cnt < max_rows) {
            u32 rem = MEGA_TABLE_END_OFS - ofs;
            u32 chunk = (rem > sizeof(s_io_buf)) ? (u32)sizeof(s_io_buf) : rem;
            chunk = (chunk / 18u) * 18u;
            if (chunk == 0u) break;
            GFL_ArcToolReadRange(s_dex.arc_mega, MEGA_TABLE_FILE_IDX, ofs, chunk, s_io_buf);
            for (u32 off = 0u; off + 18u <= chunk && cnt < max_rows; off += 18u) {
                const u8 *r = s_io_buf + off;
                u16 rec_sp   = (u16)(r[0] | ((u16)r[1] << 8));
                u16 rec_item = (u16)(r[2] | ((u16)r[3] << 8));
                u8  base_fm  = r[8];
                u8  tgt_fm   = r[9];
                u16 req_mv   = (u16)(r[10] | ((u16)r[11] << 8));
                if (rec_sp == 0u || tgt_fm == 0u) continue;
                if (rec_sp == species && base_fm == form) {
                    dst[cnt].target_sp   = rec_sp;
                    dst[cnt].target_form = tgt_fm;
                    if (rec_item > 0u) {
                        dst[cnt].method = 1u;
                        dst[cnt].param  = rec_item;
                    } else if (req_mv > 0u) {
                        dst[cnt].method = 2u;
                        dst[cnt].param  = req_mv;
                    } else {
                        dst[cnt].method = 0u;
                        dst[cnt].param  = 0u;
                    }
                    dst[cnt].flags = 1u | 2u;
                    cnt++;
                }
            }
            ofs += chunk;
        }
    }

    return cnt;
}

static u32 load_levelup_moves(u32 species, u32 entry_idx, MoveRow *dst, u32 max_entries) {
    u32 cnt = 0u;
    if (!s_dex.arc_learnsets) return 0u;
    u32 fcnt = GFL_ArcToolGetDataMax(s_dex.arc_learnsets);
    u32 idx = (entry_idx < fcnt) ? entry_idx : species;
    if (idx >= fcnt) return 0u;

    u32 sz = GFL_ArcToolGetDataLength(s_dex.arc_learnsets, idx);
    if (sz > sizeof(s_io_buf)) sz = (u32)sizeof(s_io_buf);
    if (sz < 4u) return 0u;
    GFL_ArcToolReadRange(s_dex.arc_learnsets, idx, 0u, sz, s_io_buf);

    u32 move_cnt = s_dex.arc_moves ? GFL_ArcToolGetDataMax(s_dex.arc_moves) : 0u;
    for (u32 off = 0u; off + 4u <= sz && cnt < max_entries; off += 4u) {
        u16 mv = (u16)(s_io_buf[off] | ((u16)s_io_buf[off + 1u] << 8));
        u16 lv = (u16)(s_io_buf[off + 2u] | ((u16)s_io_buf[off + 3u] << 8));
        if (mv == 0xFFFFu && lv == 0xFFFFu) break;
        if (mv == 0u || (move_cnt > 0u && mv >= move_cnt)) continue;
        dst[cnt].move_id = mv;
        dst[cnt].level   = (u8)(lv > 100u ? 100u : lv);
        dst[cnt].is_egg  = 0u;
        cnt++;
    }
    return cnt;
}

static u32 load_egg_moves(u32 species, u32 form, MoveRow *dst, u32 max_entries) {
    u32 cnt = 0u;
    if (!s_dex.arc_egg) return 0u;
    u32 fcnt = GFL_ArcToolGetDataMax(s_dex.arc_egg);
    u32 idx = resolve_egg_idx(species, form);
    if (idx >= fcnt) idx = species;
    if (idx >= fcnt) return 0u;

    u32 sz = GFL_ArcToolGetDataLength(s_dex.arc_egg, idx);
    if (sz > 128u) sz = 128u;
    if (sz < 4u) return 0u;
    GFL_ArcToolReadRange(s_dex.arc_egg, idx, 0u, sz, s_io_buf);

    u32 move_cnt = s_dex.arc_moves ? GFL_ArcToolGetDataMax(s_dex.arc_moves) : 0u;
    u16 egg_n = (u16)(s_io_buf[0] | ((u16)s_io_buf[1] << 8));
    for (u32 i = 0u; i < egg_n && (2u + (i + 1u) * 2u) <= sz && cnt < max_entries; i++) {
        u16 mv = (u16)(s_io_buf[2u + i * 2u] | ((u16)s_io_buf[3u + i * 2u] << 8));
        if (mv == 0u || (move_cnt > 0u && mv >= move_cnt)) continue;
        dst[cnt].move_id = mv;
        dst[cnt].level   = 0u;
        dst[cnt].is_egg  = 1u;
        cnt++;
    }
    return cnt;
}

static u32 load_tm_moves(u32 entry_idx, TmRow *dst, u32 max_tms) {
    u32 cnt = 0u;
    u32 move_cnt = s_dex.arc_moves ? GFL_ArcToolGetDataMax(s_dex.arc_moves) : 0u;

    /* TM01..TM92 */
    for (u32 bit = 0u; bit < 92u && cnt < max_tms; bit++) {
        if ((s_dex.cur_p.tm_bits[bit >> 3] & (u8)(1u << (bit & 7u))) != 0u) {
            u16 mid = PML_ItemGetTMMoveID((u16)(ITEM_TM01 + bit));
            if (mid > 0u && (move_cnt == 0u || mid < move_cnt)) {
                dst[cnt].move_id = mid;
                dst[cnt].num     = (u16)(bit + 1u);
                dst[cnt].is_hm   = 0u;
                cnt++;
            }
        }
    }
    /* TM93..TM95 */
    for (u32 bit = 92u; bit < 95u && cnt < max_tms; bit++) {
        if ((s_dex.cur_p.tm_bits[bit >> 3] & (u8)(1u << (bit & 7u))) != 0u) {
            u16 mid = PML_ItemGetTMMoveID((u16)(ITEM_TM93 + (bit - 92u)));
            if (mid > 0u && (move_cnt == 0u || mid < move_cnt)) {
                dst[cnt].move_id = mid;
                dst[cnt].num     = (u16)(bit + 1u);
                dst[cnt].is_hm   = 0u;
                cnt++;
            }
        }
    }

    /* Extended TM96..TM199 + HM07 via live AL8/AL4 extra TM table + TML1 bitmask */
    u8  hm7_compat = 0u;
    u16 hm7_move   = 0u;
    if (s_dex.arc_tml1 && s_dex.tml1_stride > 0u && s_dex.tml1_file_sz >= 8u && entry_idx < s_dex.tml1_entries) {
        uint32_t ext_cnt = 0u;
        const u8 *ext_tbl = bb2_extra_tmhm_table(&ext_cnt);
        u32 byte_in_row = entry_idx >> 3;
        u8  bit_mask    = (u8)(1u << (entry_idx & 7u));
        if (ext_tbl && byte_in_row < s_dex.tml1_stride) {
            for (u32 i = 0u; i < ext_cnt && cnt < max_tms; i++) {
                const u8 *e = ext_tbl + i * 8u;
                u16 iid = (u16)(e[0] | ((u16)e[1] << 8));
                u16 mid = (u16)(e[2] | ((u16)e[3] << 8));
                u16 nf  = (u16)(e[4] | ((u16)e[5] << 8));
                u16 tid = (u16)(e[6] | ((u16)e[7] << 8));
                if (iid == 0u || mid == 0u || tid < 101u || tid > 254u) break;
                u32 ofs = 8u + (u32)(tid - 101u) * (u32)s_dex.tml1_stride + byte_in_row;
                if (ofs >= s_dex.tml1_file_sz) continue;
                u8 b = 0u;
                if (ofs < s_tml1_cache_sz) {
                    b = s_tml1_cache[ofs];
                } else {
                    GFL_ArcToolReadRange(s_dex.arc_tml1, TML1_FILE_IDX, ofs, 1u, &b);
                }
                if ((b & bit_mask) != 0u && (move_cnt == 0u || mid < move_cnt)) {
                    if ((nf & 0x8000u) != 0u || nf == 0u || nf > 200u) {
                        hm7_compat = 1u;
                        hm7_move   = mid;
                    } else {
                        dst[cnt].move_id = mid;
                        dst[cnt].num     = (u16)(nf & 0x7FFFu);
                        dst[cnt].is_hm   = 0u;
                        cnt++;
                    }
                }
            }
        }
    }

    /* HM01..HM06 */
    for (u32 bit = 95u; bit < 101u && cnt < max_tms; bit++) {
        if ((s_dex.cur_p.tm_bits[bit >> 3] & (u8)(1u << (bit & 7u))) != 0u) {
            u16 mid = PML_ItemGetTMMoveID((u16)(ITEM_HM01 + (bit - 95u)));
            if (mid > 0u && (move_cnt == 0u || mid < move_cnt)) {
                dst[cnt].move_id = mid;
                dst[cnt].num     = (u16)(bit - 94u);
                dst[cnt].is_hm   = 1u;
                cnt++;
            }
        }
    }
    if (hm7_compat && hm7_move > 0u && cnt < max_tms) {
        dst[cnt].move_id = hm7_move;
        dst[cnt].num     = 7u;
        dst[cnt].is_hm   = 1u;
        cnt++;
    }
    return cnt;
}

static u32 load_tutor_moves(const PersonalInfo *p, TmRow *dst, u32 max_tut) {
    u32 cnt = 0u;
    u32 move_cnt = s_dex.arc_moves ? GFL_ArcToolGetDataMax(s_dex.arc_moves) : 0u;
    const u16 *const tbls[5] = {
        kTutorSpecial, kTutorDriftveil, kTutorLentimas, kTutorHumilau, kTutorNacrene
    };
    const u8 lens[5] = { 7u, 15u, 17u, 13u, 15u };
    const u32 masks[5] = {
        (u32)p->tut_special, p->tut_driftveil, p->tut_lentimas, p->tut_humilau, p->tut_nacrene
    };
    for (u32 c = 0u; c < 5u; c++) {
        u32 mask = masks[c];
        if (mask == 0u) continue;
        const u16 *t = tbls[c];
        u32 n = lens[c];
        for (u32 b = 0u; b < n && cnt < max_tut; b++) {
            if ((mask & (1u << b)) != 0u) {
                u16 mid = t[b];
                if (mid > 0u && (move_cnt == 0u || mid < move_cnt)) {
                    dst[cnt].move_id = mid;
                    dst[cnt].num     = (u16)c;
                    dst[cnt].is_hm   = 0u;
                    dst[cnt].pad     = 0u;
                    cnt++;
                }
            }
        }
    }
    return cnt;
}

static void rebuild_active_move_list(void) {
    u32 cnt = 0u;
    if (s_dex.move_subtab == MOVES_SUB_LEVELUP) {
        for (u32 i = 0u; i < s_dex.lv_cnt && cnt < MAX_TM_MOVES; i++) {
            s_dex.active_list[cnt].move_id = s_dex.lv_cache[i].move_id;
            s_dex.active_list[cnt].num     = s_dex.lv_cache[i].level;
            s_dex.active_list[cnt].kind    = 0u;
            cnt++;
        }
    } else if (s_dex.move_subtab == MOVES_SUB_TMHM) {
        for (u32 i = 0u; i < s_dex.tm_cnt && cnt < MAX_TM_MOVES; i++) {
            s_dex.active_list[cnt].move_id = s_dex.tm_cache[i].move_id;
            s_dex.active_list[cnt].num     = s_dex.tm_cache[i].num;
            s_dex.active_list[cnt].kind    = s_dex.tm_cache[i].is_hm ? 2u : 1u;
            cnt++;
        }
    } else if (s_dex.move_subtab == MOVES_SUB_EGG) {
        for (u32 i = 0u; i < s_dex.egg_cnt && cnt < MAX_TM_MOVES; i++) {
            s_dex.active_list[cnt].move_id = s_dex.egg_cache[i].move_id;
            s_dex.active_list[cnt].num     = 0u;
            s_dex.active_list[cnt].kind    = 3u;
            cnt++;
        }
    } else {
        for (u32 i = 0u; i < s_dex.tut_cnt && cnt < MAX_TM_MOVES; i++) {
            s_dex.active_list[cnt].move_id = s_dex.tut_cache[i].move_id;
            s_dex.active_list[cnt].num     = s_dex.tut_cache[i].num;
            s_dex.active_list[cnt].kind    = 4u;
            cnt++;
        }
    }
    s_dex.active_cnt = (u16)cnt;
}

static u32 lookup_entry_idx_for(u32 sp, u32 form) {
    if (form == 0u) return sp;
    PersonalInfo tp;
    load_personal(sp, 0u, &tp);
    return resolve_entry_idx(sp, form, tp.form_base, tp.form_cnt);
}

static u32 is_species_form_seen(PokemonDexSave *zukan, u16 sp, u32 form, HeapID heap_id);

static u32 has_seen_mega_for(u32 sp, u32 form) {
    if (s_mega_cache_ready) {
        for (u32 off = 0u; off + 18u <= MEGA_CACHE_BYTES; off += 18u) {
            const u8 *r = s_mega_cache + off;
            u16 rec_sp = (u16)(r[0] | ((u16)r[1] << 8));
            if (rec_sp == sp && r[8] == form && r[9] > 0u &&
                is_species_form_seen(s_dex.zukan, rec_sp, r[9], s_dex.heap_id)) {
                return 1u;
            }
        }
        return 0u;
    }
    if (!s_dex.arc_mega || s_dex.mega_file_sz < MEGA_TABLE_END_OFS) return 0u;
    u32 ofs = MEGA_TABLE_START_OFS;
    while (ofs + 18u <= MEGA_TABLE_END_OFS) {
        u32 rem = MEGA_TABLE_END_OFS - ofs;
        u32 chunk = (rem > sizeof(s_io_buf)) ? (u32)sizeof(s_io_buf) : rem;
        chunk = (chunk / 18u) * 18u;
        if (chunk == 0u) break;
        GFL_ArcToolReadRange(s_dex.arc_mega, MEGA_TABLE_FILE_IDX, ofs, chunk, s_io_buf);
        for (u32 off = 0u; off + 18u <= chunk; off += 18u) {
            const u8 *r = s_io_buf + off;
            u16 rec_sp = (u16)(r[0] | ((u16)r[1] << 8));
            if (rec_sp == sp && r[8] == form && r[9] > 0u &&
                is_species_form_seen(s_dex.zukan, rec_sp, r[9], s_dex.heap_id)) {
                return 1u;
            }
        }
        ofs += chunk;
    }
    return 0u;
}

static u32 find_mega_base_form(u32 sp, u32 form, u8 *out_base_form) {
    if (form == 0u) return 0u;
    if (s_mega_cache_ready) {
        for (u32 off = 0u; off + 18u <= MEGA_CACHE_BYTES; off += 18u) {
            const u8 *r = s_mega_cache + off;
            u16 rec_sp = (u16)(r[0] | ((u16)r[1] << 8));
            if (rec_sp == sp && r[9] == form) {
                if (out_base_form) *out_base_form = r[8];
                return 1u;
            }
        }
        return 0u;
    }
    if (!s_dex.arc_mega || s_dex.mega_file_sz < MEGA_TABLE_END_OFS) return 0u;
    u32 ofs = MEGA_TABLE_START_OFS;
    while (ofs + 18u <= MEGA_TABLE_END_OFS) {
        u32 rem = MEGA_TABLE_END_OFS - ofs;
        u32 chunk = (rem > sizeof(s_io_buf)) ? (u32)sizeof(s_io_buf) : rem;
        chunk = (chunk / 18u) * 18u;
        if (chunk == 0u) break;
        GFL_ArcToolReadRange(s_dex.arc_mega, MEGA_TABLE_FILE_IDX, ofs, chunk, s_io_buf);
        for (u32 off = 0u; off + 18u <= chunk; off += 18u) {
            const u8 *r = s_io_buf + off;
            u16 rec_sp = (u16)(r[0] | ((u16)r[1] << 8));
            if (rec_sp == sp && r[9] == form) {
                if (out_base_form) *out_base_form = r[8];
                return 1u;
            }
        }
        ofs += chunk;
    }
    return 0u;
}

static u32 load_direct_species_evos(u32 sp, u32 form, EvoChainNode *out_nodes, u32 max_nodes) {
    if (!s_dex.arc_evos) return 0u;
    u32 fcnt = GFL_ArcToolGetDataMax(s_dex.arc_evos);
    u32 entry_idx = lookup_entry_idx_for(sp, form);
    u32 idx = (entry_idx < fcnt) ? entry_idx : sp;
    if (idx >= fcnt) return 0u;

    u32 sz = GFL_ArcToolGetDataLength(s_dex.arc_evos, idx);
    if (sz > 60u) sz = 60u;
    if (sz < 6u) return 0u;
    u8 evo_raw[60];
    GFL_ArcToolReadRange(s_dex.arc_evos, idx, 0u, sz, evo_raw);

    u32 cnt = 0u;
    u32 slots = sz / 6u;
    for (u32 i = 0u; i < slots && cnt < max_nodes; i++) {
        u16 method = (u16)(evo_raw[i * 6u + 0u] | ((u16)evo_raw[i * 6u + 1u] << 8));
        u16 raw_t  = (u16)(evo_raw[i * 6u + 4u] | ((u16)evo_raw[i * 6u + 5u] << 8));
        u16 tsp    = raw_t & 0x7FFu;
        if (method == 0u || tsp == 0u) continue;
        u32 hi = (raw_t >> 11) & 0x1Fu;
        u8 tfm = 0u;
        if (hi > 0u) {
            tfm = (u8)(hi - 1u);
        } else if (form > 0u) {
            PersonalInfo tp;
            load_personal(tsp, 0u, &tp);
            if (form < tp.form_cnt) tfm = (u8)form;
        }
        u32 dup = 0u;
        for (u32 k = 0u; k < cnt; k++) {
            if (out_nodes[k].sp == tsp && out_nodes[k].form == tfm) { dup = 1u; break; }
        }
        if (!dup) {
            out_nodes[cnt].sp   = tsp;
            out_nodes[cnt].form = tfm;
            out_nodes[cnt].pad  = 0u;
            cnt++;
        }
    }
    if (sp == 133u && form == 0u && cnt < max_nodes) {
        u32 has_vap = 0u;
        for (u32 k = 0u; k < cnt; k++) {
            if (out_nodes[k].sp == 134u) { has_vap = 1u; break; }
        }
        if (!has_vap) {
            out_nodes[cnt].sp   = 134u;
            out_nodes[cnt].form = 0u;
            out_nodes[cnt].pad  = 0u;
            cnt++;
        }
    }
    return cnt;
}

static u32 is_species_form_seen(PokemonDexSave *zukan, u16 sp, u32 form, HeapID heap_id) {
    if (!zukan || sp == 0u || !PokemonDex_IsSeen(zukan, sp)) {
        return 0u;
    }
    u16 ext_fc = bb2_dex_get_ext_form_count(sp);
    u16 dex_fc = (ext_fc != 0u) ? ext_fc : getNumberOfForms(sp);
    if (dex_fc <= 1u) {
        return (form == 0u) ? 1u : 0u;
    }
    if (form >= dex_fc) {
        return 0u;
    }
    u32 sex = 0u, rare = 0u, disp_form = 0u;
    PokemonDex_GetShownSexRareForm(zukan, sp, &sex, &rare, &disp_form, heap_id);
    if (disp_form == form) {
        return 1u;
    }
    if (PokemonDex_HasSeenVariant(zukan, sp, 2u, FALSE, form) ||
        PokemonDex_HasSeenVariant(zukan, sp, 2u, TRUE, form)) {
        return 1u;
    }
    /* Match NDS AL[4] 0x021FD8B8 legacy form-0 fallback when a base species was seen before B2DEXEXT form tracking */
    if (form == 0u && ext_fc != 0u && !rom_species_is_extended(sp)) {
        bool any_alt = false;
        for (u32 f = 1u; f < dex_fc; f++) {
            if (bb2_dex_ext_has_seen_form(sp, f, false) || bb2_dex_ext_has_seen_form(sp, f, true)) {
                any_alt = true;
                break;
            }
        }
        if (!any_alt) {
            return 1u;
        }
    }
    return 0u;
}

static void resolve_seen_sex_rare_for_form(PokemonDexSave *zukan, u16 sp, u32 form, HeapID heap_id,
                                           u32 *out_sex, u32 *out_rare) {
    u32 sex = 0u, rare = 0u, disp_form = 0u;
    if (zukan && PokemonDex_IsSeen(zukan, sp)) {
        PokemonDex_GetShownSexRareForm(zukan, sp, &sex, &rare, &disp_form, heap_id);
        if (sex > 2u)  sex  = 0u;
        if (rare > 1u) rare = 0u;
        if (form != disp_form &&
            !PokemonDex_HasSeenVariant(zukan, sp, sex, rare != 0u, form) &&
            PokemonDex_HasSeenVariant(zukan, sp, sex, (rare ^ 1u) != 0u, form)) {
            rare ^= 1u;
        }
    }
    if (out_sex)  *out_sex  = sex;
    if (out_rare) *out_rare = rare;
}

static void commit_displayed_form(PokemonDexSave *zukan, u16 sp, u32 form, HeapID heap_id) {
    if (!zukan || sp == 0u || !is_species_form_seen(zukan, sp, form, heap_id)) return;
    u32 sex = 0u, rare = 0u;
    resolve_seen_sex_rare_for_form(zukan, sp, form, heap_id, &sex, &rare);

    u16 ext_fc = bb2_dex_get_ext_form_count(sp);
    if (ext_fc != 0u) {
        bb2_dex_ext_mark_form_seen(sp, ext_fc, form, rare != 0u);
        bb2_dex_ext_set_displayed_form_flags(sp, form, rare != 0u);
    }
    if (rom_species_is_extended(sp)) {
        bb2_dex_ext_set_displayed_sex_shiny(sp, sex, rare ? 1u : 0u);
    } else {
        addToDex(zukan, sp, sex, rare != 0u, form);
    }
}

static u32 evo_jump_has_target(u32 jcnt, u16 tsp, u8 tfm) {
    if (tsp == s_dex.species && tfm == s_dex.form) return 1u;
    for (u32 i = 0u; i < jcnt; i++) {
        if (s_dex.evo_jumps[i].target_sp == tsp && s_dex.evo_jumps[i].target_form == tfm) {
            return 1u;
        }
    }
    return 0u;
}

static void build_evo_line_cache(u32 cur_entry_idx) {
    ensure_preevo_table();

    s_dex.evo_chain_cnt     = 0u;
    s_dex.evo_chain_cur     = 0u;
    s_dex.evo_tail_branches = 0u;
    s_dex.evo_tail_all_seen = 0u;
    s_dex.evo_has_mega      = 0u;
    s_dex.evo_jump_cnt      = 0u;

    u8  mega_base_form = 0u;
    u32 is_mega_form   = find_mega_base_form(s_dex.species, s_dex.form, &mega_base_form);

    u16 line_sp   = s_dex.species;
    u8  line_form = is_mega_form ? mega_base_form : s_dex.form;
    u32 line_entry = is_mega_form ? lookup_entry_idx_for(line_sp, line_form) : cur_entry_idx;

    EvoChainNode anc[3];
    u32 anc_cnt = 0u;
    u32 walk_entry = line_entry;
    for (u32 step = 0u; step < 2u; step++) {
        if (walk_entry == 0u || walk_entry >= DEX_PREEVO_CAP) break;
        u16 packed = s_preevo_tbl[walk_entry];
        if (packed == 0u) break;
        u16 psp = packed & 0x7FFu;
        u8  pfm = (u8)((packed >> 11) & 0x1Fu);
        if (psp == 0u || psp == line_sp) break;
        anc[anc_cnt].sp   = psp;
        anc[anc_cnt].form = pfm;
        anc[anc_cnt].pad  = 0u;
        anc_cnt++;
        walk_entry = lookup_entry_idx_for(psp, pfm);
    }

    for (s32 i = (s32)anc_cnt - 1; i >= 0 && s_dex.evo_chain_cnt < MAX_EVO_CHAIN; i--) {
        s_dex.evo_chain[s_dex.evo_chain_cnt++] = anc[i];
    }
    s_dex.evo_chain_cur = s_dex.evo_chain_cnt;
    if (s_dex.evo_chain_cnt < MAX_EVO_CHAIN) {
        s_dex.evo_chain[s_dex.evo_chain_cnt].sp   = line_sp;
        s_dex.evo_chain[s_dex.evo_chain_cnt].form = line_form;
        s_dex.evo_chain[s_dex.evo_chain_cnt].pad  = 0u;
        s_dex.evo_chain_cnt++;
    }

    u16 f_sp = line_sp;
    u8  f_fm = line_form;
    for (u32 step = 0u; step < 2u && s_dex.evo_chain_cnt < MAX_EVO_CHAIN; step++) {
        EvoChainNode nexts[10];
        u32 n = load_direct_species_evos(f_sp, f_fm, nexts, 10u);
        if (n == 0u) break;
        if (n == 1u) {
            if (nexts[0].sp == f_sp) break;
            s_dex.evo_chain[s_dex.evo_chain_cnt++] = nexts[0];
            f_sp = nexts[0].sp;
            f_fm = nexts[0].form;
        } else {
            u32 same_sp = 1u;
            for (u32 k = 1u; k < n; k++) {
                if (nexts[k].sp != nexts[0].sp) { same_sp = 0u; break; }
            }
            if (same_sp) {
                s_dex.evo_chain[s_dex.evo_chain_cnt++] = nexts[0];
                f_sp = nexts[0].sp;
                f_fm = nexts[0].form;
            } else {
                s_dex.evo_tail_branches = (u8)n;
                u32 all_seen = 1u;
                for (u32 k = 0u; k < n; k++) {
                    if (!is_species_form_seen(s_dex.zukan, nexts[k].sp, nexts[k].form, s_dex.heap_id)) {
                        all_seen = 0u;
                        break;
                    }
                }
                s_dex.evo_tail_all_seen = (u8)all_seen;
                break;
            }
        }
    }

    if (is_mega_form || has_seen_mega_for(line_sp, line_form)) {
        s_dex.evo_has_mega = 1u;
    } else if (s_dex.evo_tail_branches == 0u && s_dex.evo_chain_cnt > 0u) {
        const EvoChainNode *tail = &s_dex.evo_chain[s_dex.evo_chain_cnt - 1u];
        if (has_seen_mega_for(tail->sp, tail->form)) {
            s_dex.evo_has_mega = 1u;
        }
    }

    /* Populate interactive jump list strictly with SEEN targets; bridge across an unseen mid-stage. */
    u32 jcnt = 0u;
    for (u32 i = 0u; i < s_dex.evo_cnt && jcnt < MAX_EVO_JUMPS; i++) {
        const EvoRow *e = &s_dex.evo_cache[i];
        if (is_species_form_seen(s_dex.zukan, e->target_sp, e->target_form, s_dex.heap_id)) {
            if (!evo_jump_has_target(jcnt, e->target_sp, e->target_form)) {
                s_dex.evo_jumps[jcnt] = *e;
                s_dex.evo_jumps[jcnt].flags |= EVO_FLAG_SEEN;
                jcnt++;
            }
        } else if ((e->flags & EVO_FLAG_MEGA) == 0u) {
            EvoChainNode nexts[10];
            u32 n2 = load_direct_species_evos(e->target_sp, e->target_form, nexts, 10u);
            for (u32 k = 0u; k < n2 && jcnt < MAX_EVO_JUMPS; k++) {
                if (is_species_form_seen(s_dex.zukan, nexts[k].sp, nexts[k].form, s_dex.heap_id) &&
                    !evo_jump_has_target(jcnt, nexts[k].sp, nexts[k].form)) {
                    s_dex.evo_jumps[jcnt].target_sp   = nexts[k].sp;
                    s_dex.evo_jumps[jcnt].target_form = nexts[k].form;
                    s_dex.evo_jumps[jcnt].method      = 0u;
                    s_dex.evo_jumps[jcnt].param       = 0u;
                    s_dex.evo_jumps[jcnt].flags       = EVO_FLAG_SEEN | EVO_FLAG_SKIP_STAGE;
                    jcnt++;
                }
            }
        }
    }
    if (is_mega_form && jcnt < MAX_EVO_JUMPS &&
        is_species_form_seen(s_dex.zukan, s_dex.species, mega_base_form, s_dex.heap_id) &&
        !evo_jump_has_target(jcnt, s_dex.species, mega_base_form)) {
        s_dex.evo_jumps[jcnt].target_sp   = s_dex.species;
        s_dex.evo_jumps[jcnt].target_form = mega_base_form;
        s_dex.evo_jumps[jcnt].method      = 0u;
        s_dex.evo_jumps[jcnt].param       = 0u;
        s_dex.evo_jumps[jcnt].flags       = EVO_FLAG_BASEFORM | EVO_FLAG_SEEN;
        jcnt++;
    }
    for (u32 step = 0u; step < anc_cnt && jcnt < MAX_EVO_JUMPS; step++) {
        if (is_species_form_seen(s_dex.zukan, anc[step].sp, anc[step].form, s_dex.heap_id)) {
            if (!evo_jump_has_target(jcnt, anc[step].sp, anc[step].form)) {
                s_dex.evo_jumps[jcnt].target_sp   = anc[step].sp;
                s_dex.evo_jumps[jcnt].target_form = anc[step].form;
                s_dex.evo_jumps[jcnt].method      = 0u;
                s_dex.evo_jumps[jcnt].param       = 0u;
                s_dex.evo_jumps[jcnt].flags       = (u8)(EVO_FLAG_PREEVO | EVO_FLAG_SEEN |
                                                         ((step > 0u) ? EVO_FLAG_SKIP_STAGE : 0u));
                jcnt++;
            }
            break;
        }
    }
    s_dex.evo_jump_cnt = (u8)jcnt;
    if (s_dex.evo_sel >= s_dex.evo_jump_cnt) {
        s_dex.evo_sel = 0u;
    }
}

static void ensure_species_caches(void) {
    if (s_dex.cache_valid && s_dex.cache_species == s_dex.species && s_dex.cache_form == s_dex.form) {
        rebuild_active_move_list();
        return;
    }

    load_personal(s_dex.species, s_dex.form, &s_dex.cur_p);
    s_dex.form_cnt = s_dex.cur_p.form_cnt;
    if (s_dex.form >= s_dex.form_cnt) {
        s_dex.form = 0u;
        load_personal(s_dex.species, 0u, &s_dex.cur_p);
    }

    u32 seen_cnt = 0u;
    u32 seen_pos = 1u;
    for (u32 f = 0u; f < s_dex.form_cnt; f++) {
        if (f == s_dex.form || is_species_form_seen(s_dex.zukan, s_dex.species, f, s_dex.heap_id)) {
            seen_cnt++;
            if (f == s_dex.form) seen_pos = seen_cnt;
        }
    }
    s_dex.seen_form_cnt = (u8)(seen_cnt > 0u ? seen_cnt : 1u);
    s_dex.seen_form_pos = (u8)seen_pos;

    u32 entry_idx = resolve_entry_idx(s_dex.species, s_dex.form, s_dex.cur_p.form_base, s_dex.cur_p.form_cnt);
    s_dex.evo_cnt = (u16)load_evos_and_megas(s_dex.species, s_dex.form, entry_idx, s_dex.evo_cache, MAX_EVO_ROWS);
    if (!s_is_moves_tab) {
        build_evo_line_cache(entry_idx);
    }
    if (s_is_moves_tab) {
        s_dex.lv_cnt  = (u16)load_levelup_moves(s_dex.species, entry_idx, s_dex.lv_cache, MAX_LV_MOVES);
        s_dex.egg_cnt = (u16)load_egg_moves(s_dex.species, s_dex.form, s_dex.egg_cache, MAX_EGG_MOVES);
        s_dex.tm_cnt  = (u16)load_tm_moves(entry_idx, s_dex.tm_cache, MAX_TM_MOVES);
        s_dex.tut_cnt = (u16)load_tutor_moves(&s_dex.cur_p, s_dex.tut_cache, MAX_TUT_MOVES);
    } else {
        s_dex.lv_cnt  = 0u;
        s_dex.egg_cnt = 0u;
        s_dex.tm_cnt  = 0u;
        s_dex.tut_cnt = 0u;
    }

    s_dex.cache_species = s_dex.species;
    s_dex.cache_form    = s_dex.form;
    s_dex.cache_valid   = 1u;
    rebuild_active_move_list();
}

/* ============================================================================
 * Evolution Formatting
 * ============================================================================ */

static void format_evo_condition(LocalStrBuf *sb, const EvoRow *e, u32 src_species) {
    if (e->flags & 1u) {
        if (e->method == 1u) {
            sb_append_ascii(sb, "Hold ");
            sb_append_msg(sb, s_dex.msg_items, e->param, 20u);
        } else if (e->method == 2u) {
            sb_append_ascii(sb, "Know ");
            sb_append_msg(sb, s_dex.msg_moves, e->param, 20u);
        } else {
            sb_append_ascii(sb, "Mega Evolution");
        }
        return;
    }

    u32 m = e->method;
    u32 p = e->param;
    switch (m) {
        case 1u:
        case 39u: sb_append_ascii(sb, "Friendship"); break;
        case 2u:
        case 36u: sb_append_ascii(sb, "Friendship (Day)"); break;
        case 3u:
        case 37u: sb_append_ascii(sb, "Friendship (Night)"); break;
        case 4u:  sb_append_ascii(sb, "Lv. "); sb_append_u32(sb, p); break;
        case 5u:  sb_append_ascii(sb, "Link Cable / Trade"); break;
        case 6u:  sb_append_ascii(sb, "Trade w/ "); sb_append_msg(sb, s_dex.msg_items, p, 18u); break;
        case 7u:
            if (p > 0u) {
                sb_append_ascii(sb, "Trade w/ ");
                sb_append_msg(sb, s_dex.msg_species, p, 16u);
            } else if (src_species == 588u) {
                sb_append_ascii(sb, "Trade w/ Shelmet");
            } else if (src_species == 616u) {
                sb_append_ascii(sb, "Trade w/ Karrablast");
            } else {
                sb_append_ascii(sb, "Link Cable / Trade");
            }
            break;
        case 8u:
        case 44u: sb_append_msg(sb, s_dex.msg_items, p, 18u); break;
        case 9u:  sb_append_ascii(sb, "Lv. "); sb_append_u32(sb, p); sb_append_ascii(sb, " Atk>Def"); break;
        case 10u: sb_append_ascii(sb, "Lv. "); sb_append_u32(sb, p); sb_append_ascii(sb, " Atk=Def"); break;
        case 11u: sb_append_ascii(sb, "Lv. "); sb_append_u32(sb, p); sb_append_ascii(sb, " Atk<Def"); break;
        case 12u:
        case 13u: sb_append_ascii(sb, "Lv. "); sb_append_u32(sb, p); break;
        case 14u: sb_append_ascii(sb, "Lv. "); sb_append_u32(sb, p); sb_append_ascii(sb, " +Slot"); break;
        case 15u: sb_append_ascii(sb, "Lv. "); sb_append_u32(sb, p); sb_append_ascii(sb, " Split"); break;
        case 16u: sb_append_ascii(sb, "High Beauty"); break;
        case 17u: sb_append_msg(sb, s_dex.msg_items, p, 16u); sb_append_ascii(sb, " (M)"); break;
        case 18u: sb_append_msg(sb, s_dex.msg_items, p, 16u); sb_append_ascii(sb, " (F)"); break;
        case 19u: sb_append_ascii(sb, "Hold "); sb_append_msg(sb, s_dex.msg_items, p, 16u); sb_append_ascii(sb, " Day"); break;
        case 20u: sb_append_ascii(sb, "Hold "); sb_append_msg(sb, s_dex.msg_items, p, 16u); sb_append_ascii(sb, " Ngt"); break;
        case 21u: sb_append_ascii(sb, "Know "); sb_append_msg(sb, s_dex.msg_moves, p, 18u); break;
        case 22u: sb_append_ascii(sb, "w/ "); sb_append_msg(sb, s_dex.msg_species, p, 16u); break;
        case 23u: sb_append_ascii(sb, "Lv. "); sb_append_u32(sb, p); sb_append_ascii(sb, " (Male)"); break;
        case 24u: sb_append_ascii(sb, "Lv. "); sb_append_u32(sb, p); sb_append_ascii(sb, " (Female)"); break;
        case 25u: sb_append_ascii(sb, "Chargestone Cave"); break;
        case 26u: sb_append_ascii(sb, "Moss Rock"); break;
        case 27u: sb_append_ascii(sb, "Ice Rock"); break;
        case 32u: sb_append_ascii(sb, "Lv. "); sb_append_u32(sb, p); sb_append_ascii(sb, " (Day)"); break;
        case 33u: sb_append_ascii(sb, "Lv. "); sb_append_u32(sb, p); sb_append_ascii(sb, " (Night)"); break;
        case 34u: sb_append_ascii(sb, "Lv. "); sb_append_u32(sb, p & 0xFFu); sb_append_ascii(sb, " +Dark"); break;
        case 35u: sb_append_ascii(sb, "Lv. "); sb_append_u32(sb, p); sb_append_ascii(sb, " (Rain)"); break;
        case 38u: sb_append_ascii(sb, "Walk 1000 / Lv. Up"); break;
        case 41u: sb_append_msg(sb, s_dex.msg_items, p, 16u); sb_append_ascii(sb, " (Night)"); break;
        case 42u: sb_append_ascii(sb, "Friend + Fairy Move"); break;
        case 43u: sb_append_ascii(sb, "Lv. "); sb_append_u32(sb, p); sb_append_ascii(sb, " (Dusk)"); break;
        case 45u:
            sb_append_ascii(sb, "Lv. ");
            sb_append_u32(sb, p & 0xFFu);
            sb_append_ascii(sb, (p & 0x100u) ? " (Low Key)" : " (Amped)");
            break;
        default:
            sb_append_ascii(sb, "Method "); sb_append_u32(sb, m); break;
    }
}

static u32 is_gmax_item(u16 item_id) {
    if (item_id == 0u || !s_dex.msg_items) return 0u;
    LocalStrBuf sb;
    sb_init(&sb);
    sb_append_msg(&sb, s_dex.msg_items, item_id, 24u);
    if (sb.length >= 2u && sb.chars[sb.length - 2u] == (u16)' ' && sb.chars[sb.length - 1u] == (u16)'G') {
        return 1u;
    }
    return 0u;
}

static void format_evo_line(LocalStrBuf *sb, const EvoRow *e, u32 src_species) {
    sb_init(sb);
    if (e->flags & 1u) {
        if (e->target_form > 0u) {
            sb_append_ascii(sb, "F");
            sb_append_u32(sb, (u32)e->target_form + 1u);
            sb_append_ascii(sb, ": ");
        }
        format_evo_condition(sb, e, src_species);
    } else {
        sb_append_msg(sb, s_dex.msg_species, e->target_sp, 14u);
        if ((e->flags & 2u) && e->target_form > 0u) {
            sb_append_ascii(sb, " [F");
            sb_append_u32(sb, (u32)e->target_form + 1u);
            sb_append_ascii(sb, "]");
        }
        sb_append_ascii(sb, "  ");
        format_evo_condition(sb, e, src_species);
    }
}

/* ============================================================================
 * INFO Page 1 Renderer — Combat Overview (Stats / Abilities / Weak / Evo)
 * ============================================================================ */

static u32 render_weakness_icons(GFLBitmap *bmp, u32 ribbon_y, u32 t1, u32 t2) {
    u8 w4[8], w2[12];
    u32 n4 = 0u, n2 = 0u;
    for (u32 atk = 0u; atk < 18u; atk++) {
        u32 m = kTypeChart[atk][t1];
        if (t2 != t1) m = m * kTypeChart[atk][t2];
        else          m = m * 2u;
        if (m >= 16u && n4 < 8u)      w4[n4++] = (u8)atk;
        else if (m >= 8u && n2 < 12u) w2[n2++] = (u8)atk;
    }

    if (n4 == 0u && n2 == 0u) {
        draw_text(bmp, 86, (s32)ribbon_y, "None", COL_INK, COL_TEXT_SH);
        return 1u;
    }

    const s32 scr_y_off = 16;
    const u32 row1_max_x = 246u;
    const u32 row2_y = ribbon_y + 16u;
    u32 used_row2 = 0u;

    u32 w4_total = (n4 > 0u) ? (15u + n4 * 33u) : 0u;
    u32 w2_total = (n2 > 0u) ? (15u + n2 * 33u) : 0u;
    u32 gap_4_2  = (n4 > 0u && n2 > 0u) ? 4u : 0u;
    u32 all_fit_row1 = (85u + w4_total + gap_4_2 + w2_total <= row1_max_x + 1u);

    u32 x = 85u;
    u32 cur_row = 0u;

    if (n4 > 0u) {
        draw_text(bmp, (s32)x, (s32)ribbon_y + 1, "4x", COL_CRIMSON, COL_TEXT_SH);
        x += 15u;
        for (u32 i = 0u; i < n4; i++) {
            if (cur_row == 0u && (x + 32u) > row1_max_x) {
                cur_row = 1u;
                used_row2 = 1u;
                draw_summary_subbox(bmp, 10u, row2_y, 236u, 15u);
                x = 15u;
            }
            if (x + 32u > 244u) break;
            s32 vis_y = (cur_row == 0u) ? ((s32)ribbon_y + 2 + scr_y_off) : ((s32)row2_y + 1 + scr_y_off);
            if (!add_top_type_icon(w4[i], (s32)x, vis_y)) {
                draw_pill_badge(bmp, x, (cur_row == 0u) ? (ribbon_y + 2u) : (row2_y + 1u), 28u, 12u, COL_CRIMSON, kTypeShort[w4[i]]);
            }
            x += 33u;
        }
        if (n2 > 0u) x += 4u;
    }

    if (n2 > 0u) {
        if (cur_row == 0u && n4 > 0u && !all_fit_row1) {
            cur_row = 1u;
            used_row2 = 1u;
            draw_summary_subbox(bmp, 10u, row2_y, 236u, 15u);
            x = 15u;
        }
        draw_text(bmp, (s32)x, (cur_row == 0u) ? ((s32)ribbon_y + 1) : (s32)row2_y, "2x", COL_INK, COL_TEXT_SH);
        x += 15u;

        for (u32 i = 0u; i < n2; i++) {
            if (cur_row == 0u && (x + 32u) > row1_max_x) {
                cur_row = 1u;
                used_row2 = 1u;
                draw_summary_subbox(bmp, 10u, row2_y, 236u, 15u);
                x = 30u;
            }
            if (x + 32u > 244u) break;
            s32 vis_y = (cur_row == 0u) ? ((s32)ribbon_y + 2 + scr_y_off) : ((s32)row2_y + 1 + scr_y_off);
            if (!add_top_type_icon(w2[i], (s32)x, vis_y)) {
                draw_pill_badge(bmp, x, (cur_row == 0u) ? (ribbon_y + 2u) : (row2_y + 1u), 28u, 12u, COL_ORANGE, kTypeShort[w2[i]]);
            }
            x += 33u;
        }
    }

    return used_row2 ? 2u : 1u;
}

static void render_info_top_screen(GFLBitmap *bmp) {
    clear_top_icons();
    const PersonalInfo *p = &s_dex.cur_p;
    u32 bst = (u32)p->hp + p->atk + p->def + p->spa + p->spd + p->spe;

    /* Transparent backdrop so Sub BG4's full-bleed 400x240 crimson 8x8 grid shines through seamlessly! */
    GFL_BitmapFill(bmp, COL_CLEAR);

    /* Split Stat Panel (y=6..80, h=75) */
    draw_summary_stat_panel(bmp, 6u, 80u, 6u, 170u, 75u, 12u);

    LocalStrBuf sb;
    const u8 stats[6] = { p->hp, p->atk, p->def, p->spa, p->spd, p->spe };
    for (u32 i = 0u; i < 6u; i++) {
        u32 y = 8u + i * 10u;
        u32 val = stats[i];

        sb_init(&sb);
        sb_append_ascii(&sb, kStatLabels[i]);
        u32 lw = s_dex.font ? sb_get_width(&sb) : 32u;
        s32 dot_x = 74 - (s32)lw - 6;
        if (dot_x > 8) fill_rect(bmp, (u32)dot_x, y + 4u, 2u, 2u, COL_TEXT_SH);
        draw_text_right(bmp, 74, (s32)y - 2, &sb, COL_WHITE, COL_BLACK);

        sb_init(&sb);
        sb_append_u32(&sb, val);
        draw_text_right(bmp, 108, (s32)y - 2, &sb, COL_INK, COL_TEXT_SH);

        u32 bar_x = 114u;
        u32 bar_w = 118u;
        fill_rect(bmp, bar_x,      y + 2u, bar_w,      6u, COL_BLACK);
        fill_rect(bmp, bar_x + 1u, y + 3u, bar_w - 2u, 4u, COL_CHARCOAL);

        u32 capped = val > 200u ? 200u : val;
        u32 fill_w = (capped * (bar_w - 2u)) / 200u;
        if (fill_w < 3u && val > 0u) fill_w = 3u;
        u32 bar_col = (val >= 120u) ? COL_BLUE
                    : (val >= 90u)  ? COL_GREEN
                    : (val >= 60u)  ? COL_ORANGE
                    : COL_CRIMSON;
        fill_rect(bmp, bar_x + 1u, y + 3u, fill_w, 4u, bar_col);
    }

    fill_rect(bmp, 81u, 68u, 168u, 1u, COL_TEXT_SH);
    sb_init(&sb);
    sb_append_ascii(&sb, "Total");
    u32 tot_w = s_dex.font ? sb_get_width(&sb) : 28u;
    fill_rect(bmp, (u32)(74 - (s32)tot_w - 6), 73u, 2u, 2u, COL_YELLOW);
    draw_text_right(bmp, 74, 67, &sb, COL_WHITE, COL_BLACK);

    sb_init(&sb);
    sb_append_u32(&sb, bst);
    draw_text_right(bmp, 108, 67, &sb, COL_INK, COL_TEXT_SH);

    draw_text(bmp, 122, 67, "SEL 1/2", COL_CHAR_LIGHT, COL_TEXT_SH);

    sb_init(&sb);
    sb_append_ascii(&sb, "Catch ");
    sb_append_u32(&sb, p->catch_rate);
    draw_text_right(bmp, 245, 67, &sb, COL_INK, COL_TEXT_SH);

    /* Ability >> Ribbon + HA Subbox */
    draw_summary_ribbon(bmp, 83u, 15u, 68u, "Ability");
    sb_init(&sb);
    if (p->abil1 > 0u) {
        sb_append_msg(&sb, s_dex.msg_abils, p->abil1, 24u);
        if (p->abil2 > 0u && p->abil2 != p->abil1) {
            sb_append_ascii(&sb, " / ");
            sb_append_msg(&sb, s_dex.msg_abils, p->abil2, 24u);
        }
    } else {
        sb_append_ascii(&sb, "None");
    }
    draw_text_sb_fit(bmp, 88, 83, 158u, &sb, COL_INK, COL_TEXT_SH);

    draw_summary_subbox(bmp, 10u, 98u, 236u, 14u);
    u32 has_unique_ha = (p->abil_h > 0u && p->abil_h != p->abil1 && p->abil_h != p->abil2);
    draw_micro_tag(bmp, 14u, 99u, has_unique_ha ? COL_CRIMSON : COL_CHAR_LIGHT, 0u);
    u32 ha_max_w = 204u;
    if (s_dex.seen_form_cnt > 1u) {
        LocalStrBuf fb;
        sb_init(&fb);
        sb_append_ascii(&fb, "Form ");
        sb_append_u32(&fb, (u32)s_dex.seen_form_pos);
        sb_append_ascii(&fb, "/");
        sb_append_u32(&fb, (u32)s_dex.seen_form_cnt);
        u32 fw = s_dex.font ? sb_get_width(&fb) : 44u;
        draw_text_right(bmp, 242, 97, &fb, COL_CHAR_LIGHT, COL_TEXT_SH);
        ha_max_w = (200u > fw) ? (200u - fw) : 130u;
    }
    sb_init(&sb);
    if (p->abil_h > 0u) {
        sb_append_msg(&sb, s_dex.msg_abils, p->abil_h, 28u);
    } else {
        sb_append_ascii(&sb, "None");
    }
    draw_text_sb_fit(bmp, 36, 97, ha_max_w, &sb, COL_INK, COL_TEXT_SH);

    /* Weak >> Ribbon */
    draw_summary_ribbon(bmp, 114u, 16u, 68u, "Weak");
    u32 weak_rows = render_weakness_icons(bmp, 114u, p->type1, p->type2);

    /* Evo >> Ribbon + Interactive Jump Subbox */
    u32 chain_cnt = s_dex.evo_chain_cnt;
    u32 jcnt      = s_dex.evo_jump_cnt;
    u32 evo_y     = (weak_rows >= 2u) ? 147u : ((jcnt > 0u) ? 135u : 140u);
    draw_summary_ribbon(bmp, evo_y, 15u, 68u, "Evo");

    if (chain_cnt <= 1u && s_dex.evo_tail_branches == 0u && !s_dex.evo_has_mega) {
        draw_text(bmp, 88, (s32)evo_y, "No Evolutions", COL_INK, COL_TEXT_SH);
    } else {
        const u32 max_chain_w = 156u;
        u32 extra_w = 0u;
        if (s_dex.evo_tail_branches > 1u) extra_w += 44u;
        if (s_dex.evo_has_mega)           extra_w += 22u;

        u32 total_w = extra_w;
        u8  node_seen_arr[MAX_EVO_CHAIN];
        for (u32 i = 0u; i < chain_cnt; i++) {
            u32 is_cur = (i == s_dex.evo_chain_cur);
            u32 seen = is_cur || is_species_form_seen(s_dex.zukan, s_dex.evo_chain[i].sp, s_dex.evo_chain[i].form, s_dex.heap_id);
            node_seen_arr[i] = (u8)seen;
            sb_init(&sb);
            if (seen) {
                sb_append_msg(&sb, s_dex.msg_species, s_dex.evo_chain[i].sp, 14u);
            } else {
                sb_append_ascii(&sb, "?????");
            }
            total_w += s_dex.font ? sb_get_width(&sb) : 40u;
            if (i > 0u) total_w += 8u;
        }

        u32 avail_names = (max_chain_w > extra_w + (chain_cnt > 1u ? (chain_cnt - 1u) * 8u : 0u))
                          ? (max_chain_w - extra_w - (chain_cnt > 1u ? (chain_cnt - 1u) * 8u : 0u))
                          : 40u;
        u32 per_node_cap = (chain_cnt > 0u) ? (avail_names / chain_cnt) : 60u;
        if (per_node_cap < 28u) per_node_cap = 28u;

        u32 cx = 87u;
        for (u32 i = 0u; i < chain_cnt; i++) {
            if (i > 0u) {
                if (cx + 10u > 246u) break;
                draw_tri_arrow(bmp, cx + 1u, evo_y + 4u, 1u, COL_CHARCOAL);
                cx += 7u;
            }
            u32 is_cur = (i == s_dex.evo_chain_cur);
            u32 node_seen = node_seen_arr[i];
            sb_init(&sb);
            if (node_seen) {
                sb_append_msg(&sb, s_dex.msg_species, s_dex.evo_chain[i].sp, 14u);
            } else {
                sb_append_ascii(&sb, "?????");
            }
            u32 cap = (total_w <= max_chain_w) ? 156u : per_node_cap;
            if (total_w > max_chain_w && is_cur && cap + 10u < avail_names) {
                cap += 6u;
            }
            if (node_seen && s_dex.font && sb_get_width(&sb) > cap) {
                while (sb.length > 2u) {
                    sb.length--;
                    sb.chars[sb.length] = (u16)'.';
                    sb.chars[sb.length + 1u] = 0xFFFFu;
                    sb.length++;
                    if (sb_get_width(&sb) <= cap) break;
                    sb.length--;
                    sb.chars[sb.length] = 0xFFFFu;
                }
            }
            u32 w = s_dex.font ? sb_get_width(&sb) : 36u;
            if (cx + w > 246u) {
                sb_fit_width(&sb, (246u > cx) ? (246u - cx) : 0u);
                w = s_dex.font ? sb_get_width(&sb) : 0u;
            }
            draw_text_sb(bmp, (s32)cx, (s32)evo_y, &sb, is_cur ? COL_CRIMSON : (node_seen ? COL_INK : COL_CHAR_LIGHT), COL_TEXT_SH);
            if (is_cur && w > 2u) {
                fill_rect(bmp, cx, evo_y + 12u, w, 1u, COL_CRIMSON);
            }
            cx += w + 2u;
        }

        if (s_dex.evo_tail_branches > 1u && cx + 38u <= 246u) {
            draw_tri_arrow(bmp, cx + 1u, evo_y + 4u, 1u, COL_CHARCOAL);
            cx += 7u;
            sb_init(&sb);
            if (s_dex.evo_tail_all_seen) {
                sb_append_u32(&sb, s_dex.evo_tail_branches);
                sb_append_ascii(&sb, " Evos");
            } else {
                sb_append_ascii(&sb, "?????");
            }
            draw_text_sb(bmp, (s32)cx, (s32)evo_y, &sb, COL_CHAR_LIGHT, COL_TEXT_SH);
            cx += (s_dex.font ? sb_get_width(&sb) : 32u) + 2u;
        }
        if (s_dex.evo_has_mega && cx + 18u <= 244u) {
            draw_micro_tag(bmp, cx + 1u, evo_y + 2u, COL_BLUE, 1u);
        }
    }

    if (jcnt > 0u) {
        const EvoRow *jt = &s_dex.evo_jumps[0];
        u32 sub_y = evo_y + 15u;
        u32 sub_h = (sub_y + 14u <= 176u) ? 14u : (176u - sub_y);
        draw_summary_subbox(bmp, 10u, sub_y, 236u, sub_h);

        u32 right_limit = 242u;
        if (jcnt >= 2u) {
            sb_init(&sb);
            sb_append_ascii(&sb, "All");
            u32 cw = s_dex.font ? sb_get_width(&sb) : 16u;
            draw_text_right(bmp, 242, (s32)sub_y - 1, &sb, COL_CRIMSON, COL_TEXT_SH);
            u32 y_icon_x = (240u > cw + 10u) ? (240u - cw - 10u) : 210u;
            draw_ds_btn_circle(bmp, y_icon_x, sub_y + 2u, 1u, COL_CRIMSON);
            right_limit = (y_icon_x > 4u) ? (y_icon_x - 4u) : 200u;
        }

        u32 a_col = (jt->flags & EVO_FLAG_MEGA) ? COL_BLUE
                  : ((jt->flags & (EVO_FLAG_PREEVO | EVO_FLAG_BASEFORM)) ? COL_CHARCOAL : COL_CRIMSON);
        draw_ds_btn_circle(bmp, 14u, sub_y + 2u, 0u, a_col);

        if (jt->flags & EVO_FLAG_MEGA) {
            sb_init(&sb);
            sb_append_ascii(&sb, (jt->method == 1u && is_gmax_item(jt->param)) ? "G-Max  " : "Mega  ");
            format_evo_condition(&sb, jt, s_dex.species);
            draw_text_sb_fit(bmp, 27, (s32)sub_y - 1, (right_limit > 27u) ? (right_limit - 27u) : 80u,
                             &sb, COL_BLUE, COL_TEXT_SH);
        } else if (jt->flags & EVO_FLAG_BASEFORM) {
            sb_init(&sb);
            sb_append_msg(&sb, s_dex.msg_species, jt->target_sp, 14u);
            sb_append_ascii(&sb, "  Base Form");
            draw_text_sb_fit(bmp, 27, (s32)sub_y - 1, (right_limit > 27u) ? (right_limit - 27u) : 80u,
                             &sb, COL_INK, COL_TEXT_SH);
        } else if (jt->flags & EVO_FLAG_PREEVO) {
            sb_init(&sb);
            sb_append_msg(&sb, s_dex.msg_species, jt->target_sp, 14u);
            sb_append_ascii(&sb, (jt->flags & EVO_FLAG_SKIP_STAGE) ? "  Base Stage" : "  Pre-Evo");
            draw_text_sb_fit(bmp, 27, (s32)sub_y - 1, (right_limit > 27u) ? (right_limit - 27u) : 80u,
                             &sb, COL_INK, COL_TEXT_SH);
        } else if (jt->flags & EVO_FLAG_SKIP_STAGE) {
            sb_init(&sb);
            sb_append_msg(&sb, s_dex.msg_species, jt->target_sp, 14u);
            sb_append_ascii(&sb, "  Stage 3");
            draw_text_sb_fit(bmp, 27, (s32)sub_y - 1, (right_limit > 27u) ? (right_limit - 27u) : 80u,
                             &sb, COL_INK, COL_TEXT_SH);
        } else {
            format_evo_line(&sb, jt, s_dex.species);
            draw_text_sb_fit(bmp, 27, (s32)sub_y - 1, (right_limit > 27u) ? (right_limit - 27u) : 80u,
                             &sb, COL_INK, COL_TEXT_SH);
        }
    }
}

/* ============================================================================
 * INFO Page 2 Renderer — Immunities, Resistances & Training / Breeding Details
 * ============================================================================ */

static u32 render_resist_icons(GFLBitmap *bmp, u32 ribbon_y, u32 t1, u32 t2) {
    u8 r4[8], r2[12];
    u32 n4 = 0u, n2 = 0u;
    for (u32 atk = 0u; atk < 18u; atk++) {
        u32 m = kTypeChart[atk][t1];
        if (t2 != t1) m = m * kTypeChart[atk][t2];
        else          m = m * 2u;
        if (m == 1u && n4 < 8u)       r4[n4++] = (u8)atk;
        else if (m == 2u && n2 < 12u) r2[n2++] = (u8)atk;
    }

    if (n4 == 0u && n2 == 0u) {
        draw_text(bmp, 88, (s32)ribbon_y, "None", COL_CHAR_LIGHT, COL_TEXT_SH);
        return 1u;
    }

    const s32 scr_y_off  = 16;
    const u32 row1_max_x = 246u;
    const u32 row2_y     = ribbon_y + 16u;
    const u32 row3_y     = row2_y + 15u;

    LocalStrBuf lb;
    sb_init(&lb); sb_append_ascii(&lb, "1/4");
    u32 w_lbl4 = (s_dex.font ? sb_get_width(&lb) : 16u) + 3u;
    sb_init(&lb); sb_append_ascii(&lb, "1/2");
    u32 w_lbl2 = (s_dex.font ? sb_get_width(&lb) : 16u) + 3u;

    u32 w4_total = (n4 > 0u) ? (w_lbl4 + n4 * 33u) : 0u;
    u32 w2_total = (n2 > 0u) ? (w_lbl2 + n2 * 33u) : 0u;
    u32 gap_4_2  = (n4 > 0u && n2 > 0u) ? 4u : 0u;
    u32 all_fit_row1 = (85u + w4_total + gap_4_2 + w2_total <= row1_max_x + 1u);

    u32 x = 85u;
    u32 cur_row = 0u;
    u32 rows_used = 1u;

    if (n4 > 0u) {
        draw_text(bmp, (s32)x, (s32)ribbon_y + 1, "1/4", COL_BLUE, COL_TEXT_SH);
        x += w_lbl4;
        for (u32 i = 0u; i < n4; i++) {
            if (cur_row == 0u && (x + 32u) > row1_max_x) {
                cur_row = 1u;
                rows_used = 2u;
                draw_summary_subbox(bmp, 10u, row2_y, 236u, 15u);
                x = 15u;
            }
            if (x + 32u > 244u) break;
            s32 vis_y = (cur_row == 0u) ? ((s32)ribbon_y + 2 + scr_y_off) : ((s32)row2_y + 1 + scr_y_off);
            if (!add_top_type_icon(r4[i], (s32)x, vis_y)) {
                draw_pill_badge(bmp, x, (cur_row == 0u) ? (ribbon_y + 2u) : (row2_y + 1u), 28u, 12u, COL_BLUE, kTypeShort[r4[i]]);
            }
            x += 33u;
        }
        if (n2 > 0u) x += 4u;
    }

    if (n2 > 0u) {
        if (cur_row == 0u && n4 > 0u && !all_fit_row1) {
            cur_row = 1u;
            rows_used = 2u;
            draw_summary_subbox(bmp, 10u, row2_y, 236u, 15u);
            x = 15u;
        }
        s32 ly = (cur_row == 0u) ? ((s32)ribbon_y + 1) : (s32)row2_y;
        draw_text(bmp, (s32)x, ly, "1/2", COL_GREEN, COL_TEXT_SH);
        x += w_lbl2;
        u32 cont_x = 15u + w_lbl2;

        for (u32 i = 0u; i < n2; i++) {
            if (cur_row == 0u && (x + 32u) > row1_max_x) {
                cur_row = 1u;
                if (rows_used < 2u) {
                    rows_used = 2u;
                    draw_summary_subbox(bmp, 10u, row2_y, 236u, 15u);
                }
                x = cont_x;
            } else if (cur_row == 1u && (x + 32u) > 244u) {
                cur_row = 2u;
                rows_used = 3u;
                draw_summary_subbox(bmp, 10u, row3_y, 236u, 15u);
                x = cont_x;
            }
            if (x + 32u > 244u) break;
            u32 box_y = (cur_row == 0u) ? (ribbon_y + 2u)
                      : (cur_row == 1u) ? (row2_y + 1u)
                      : (row3_y + 1u);
            if (!add_top_type_icon(r2[i], (s32)x, (s32)box_y + scr_y_off)) {
                draw_pill_badge(bmp, x, box_y, 28u, 12u, COL_GREEN, kTypeShort[r2[i]]);
            }
            x += 33u;
        }
    }

    return rows_used;
}

static void render_info_details_page(GFLBitmap *bmp) {
    clear_top_icons();
    const PersonalInfo *p = &s_dex.cur_p;

    GFL_BitmapFill(bmp, COL_CLEAR);

    /* Header Banner */
    fill_rect(bmp, 6u, 6u, 244u, 18u, COL_BLACK);
    fill_rect(bmp, 7u, 7u, 242u, 16u, COL_CHARCOAL);
    fill_rect(bmp, 7u, 7u, 242u, 1u,  COL_CHAR_LIGHT);
    fill_rect(bmp, 7u, 22u, 242u, 1u, COL_YELLOW);

    LocalStrBuf sb;
    sb_init(&sb);
    sb_append_msg(&sb, s_dex.msg_species, s_dex.species, 14u);
    if (s_dex.seen_form_cnt > 1u) {
        sb_append_ascii(&sb, " F");
        sb_append_u32(&sb, (u32)s_dex.seen_form_pos);
        sb_append_ascii(&sb, "/");
        sb_append_u32(&sb, (u32)s_dex.seen_form_cnt);
    }
    draw_text_sb_fit(bmp, 12, 8, 142u, &sb, COL_WHITE, COL_BLACK);

    sb_init(&sb);
    sb_append_ascii(&sb, "SEL: Stats  2/2");
    draw_text_right(bmp, 244, 8, &sb, COL_YELLOW, COL_BLACK);

    /* Immune >> Ribbon */
    draw_summary_ribbon(bmp, 26u, 16u, 68u, "Immune");
    u32 imm_cnt = 0u;
    u32 ix = 86u;
    for (u32 atk = 0u; atk < 18u; atk++) {
        u32 m = kTypeChart[atk][p->type1];
        if (p->type2 != p->type1) m = m * kTypeChart[atk][p->type2];
        else                      m = m * 2u;
        if (m == 0u && ix + 32u <= 246u) {
            if (!add_top_type_icon(atk, (s32)ix, 26 + 2 + 16)) {
                draw_pill_badge(bmp, ix, 28u, 28u, 12u, COL_CHARCOAL, kTypeShort[atk]);
            }
            ix += 33u;
            imm_cnt++;
        }
    }
    if (imm_cnt == 0u) {
        draw_text(bmp, 88, 26, "None", COL_CHAR_LIGHT, COL_TEXT_SH);
    }

    /* Resist >> Ribbon */
    draw_summary_ribbon(bmp, 44u, 16u, 68u, "Resist");
    u32 res_rows = render_resist_icons(bmp, 44u, p->type1, p->type2);

    /* Training & Breeding Split Panel */
    u32 panel_y = (res_rows >= 3u) ? 93u : ((res_rows == 2u) ? 79u : 65u);
    draw_summary_stat_panel(bmp, 6u, 80u, panel_y, 170u, 80u, 10u);

    static const char *const kDetailLbls[5] = {
        "EV Yield", "Wild Item", "Gender", "Egg Group", "Growth"
    };
    for (u32 i = 0u; i < 5u; i++) {
        u32 ry = panel_y + 3u + i * 15u;
        sb_init(&sb);
        sb_append_ascii(&sb, kDetailLbls[i]);
        u32 lw = s_dex.font ? sb_get_width(&sb) : 44u;
        s32 dot_x = 74 - (s32)lw - 6;
        if (dot_x > 8) fill_rect(bmp, (u32)dot_x, ry + 5u, 2u, 2u, COL_TEXT_SH);
        draw_text_right(bmp, 74, (s32)ry - 1, &sb, COL_WHITE, COL_BLACK);
        if (i < 4u) {
            fill_rect(bmp, 81u, ry + 12u, 168u, 1u, COL_TEXT_SH);
        }
    }

    /* Row 0: EV Yield */
    static const u8 kEvShift[6] = { 0u, 2u, 4u, 8u, 10u, 6u };
    static const char *const kEvName[6] = { "HP", "Atk", "Def", "SpA", "SpD", "Spe" };
    sb_init(&sb);
    u32 ev_any = 0u;
    for (u32 i = 0u; i < 6u; i++) {
        u32 v = ((u32)p->ev_yield >> kEvShift[i]) & 3u;
        if (v > 0u) {
            if (ev_any) sb_append_ascii(&sb, ", ");
            sb_append_ascii(&sb, "+");
            sb_append_u32(&sb, v);
            sb_append_ascii(&sb, " ");
            sb_append_ascii(&sb, kEvName[i]);
            ev_any = 1u;
        }
    }
    if (!ev_any) sb_append_ascii(&sb, "None");
    draw_text_sb_fit(bmp, 86, (s32)(panel_y + 2u), 158u, &sb, COL_INK, COL_TEXT_SH);

    /* Row 1: Wild Held Items */
    sb_init(&sb);
    if (p->item_common > 0u && p->item_common == p->item_rare) {
        sb_append_ascii(&sb, "100% ");
        sb_append_msg(&sb, s_dex.msg_items, p->item_common, 20u);
    } else if (p->item_common > 0u && p->item_rare > 0u) {
        sb_append_ascii(&sb, "50% ");
        sb_append_msg(&sb, s_dex.msg_items, p->item_common, 14u);
        sb_append_ascii(&sb, " / 5% ");
        sb_append_msg(&sb, s_dex.msg_items, p->item_rare, 14u);
    } else if (p->item_common > 0u) {
        sb_append_ascii(&sb, "50% ");
        sb_append_msg(&sb, s_dex.msg_items, p->item_common, 20u);
    } else if (p->item_rare > 0u) {
        sb_append_ascii(&sb, "5% ");
        sb_append_msg(&sb, s_dex.msg_items, p->item_rare, 20u);
    } else if (p->item_dark > 0u) {
        sb_append_ascii(&sb, "1% ");
        sb_append_msg(&sb, s_dex.msg_items, p->item_dark, 20u);
    } else {
        sb_append_ascii(&sb, "None");
    }
    draw_text_sb_fit(bmp, 86, (s32)(panel_y + 17u), 158u, &sb, COL_INK, COL_TEXT_SH);

    /* Row 2: Gender Ratio */
    sb_init(&sb);
    switch (p->gender_ratio) {
        case 255u: sb_append_ascii(&sb, "Genderless"); break;
        case 0u:   sb_append_ascii(&sb, "100% Male"); break;
        case 254u: sb_append_ascii(&sb, "100% Female"); break;
        case 31u:  sb_append_ascii(&sb, "87.5% M / 12.5% F"); break;
        case 63u:  sb_append_ascii(&sb, "75% M / 25% F"); break;
        case 127u: sb_append_ascii(&sb, "50% M / 50% F"); break;
        case 191u: sb_append_ascii(&sb, "25% M / 75% F"); break;
        case 223u: sb_append_ascii(&sb, "12.5% M / 87.5% F"); break;
        default: {
            u32 fp = ((u32)p->gender_ratio * 100u + 127u) / 254u;
            if (fp > 100u) fp = 100u;
            sb_append_u32(&sb, 100u - fp);
            sb_append_ascii(&sb, "% M / ");
            sb_append_u32(&sb, fp);
            sb_append_ascii(&sb, "% F");
            break;
        }
    }
    draw_text_sb_fit(bmp, 86, (s32)(panel_y + 32u), 158u, &sb, COL_INK, COL_TEXT_SH);

    /* Row 3: Egg Groups */
    u32 eg1 = (p->egg_group1 < 16u) ? p->egg_group1 : 0u;
    u32 eg2 = (p->egg_group2 < 16u) ? p->egg_group2 : 0u;
    sb_init(&sb);
    if (eg1 == 0u && eg2 == 0u) {
        sb_append_ascii(&sb, "None");
    } else if (eg2 == 0u || eg2 == eg1) {
        sb_append_ascii(&sb, kEggGroupNames[eg1]);
    } else {
        sb_append_ascii(&sb, kEggGroupNames[eg1]);
        sb_append_ascii(&sb, " / ");
        sb_append_ascii(&sb, kEggGroupNames[eg2]);
    }
    draw_text_sb_fit(bmp, 86, (s32)(panel_y + 47u), 158u, &sb, COL_INK, COL_TEXT_SH);

    /* Row 4: Growth Rate + Base EXP */
    u32 gr = (p->growth_rate < 6u) ? p->growth_rate : 0u;
    draw_text(bmp, 86, (s32)(panel_y + 62u), kGrowthRateNames[gr], COL_INK, COL_TEXT_SH);

    sb_init(&sb);
    sb_append_ascii(&sb, "EXP ");
    sb_append_u32(&sb, p->base_exp);
    draw_text_right(bmp, 244, (s32)(panel_y + 62u), &sb, COL_CHAR_LIGHT, COL_TEXT_SH);
}

/* ============================================================================
 * Multi-Branch EVOLUTIONS Browser Modal
 * ============================================================================ */

static void render_evo_modal_top_screen(GFLBitmap *bmp) {
    clear_top_icons();
    GFL_BitmapFill(bmp, COL_CLEAR);

    u32 jcnt = s_dex.evo_jump_cnt;
    if (jcnt == 0u) {
        s_dex.evo_modal = 0u;
        render_info_top_screen(bmp);
        return;
    }
    if (s_dex.evo_sel >= jcnt) s_dex.evo_sel = 0u;
    if (s_dex.evo_sel < s_dex.evo_modal_top) s_dex.evo_modal_top = s_dex.evo_sel;
    if (s_dex.evo_sel >= s_dex.evo_modal_top + EVO_MODAL_ROWS) {
        s_dex.evo_modal_top = (u8)(s_dex.evo_sel - EVO_MODAL_ROWS + 1u);
    }

    fill_rect(bmp, 6u, 8u, 244u, 20u, COL_BLACK);
    fill_rect(bmp, 7u, 9u, 242u, 18u, COL_CHARCOAL);
    fill_rect(bmp, 7u, 9u, 242u, 1u,  COL_CHAR_LIGHT);
    fill_rect(bmp, 7u, 26u, 242u, 1u, COL_YELLOW);

    LocalStrBuf sb;
    sb_init(&sb);
    sb_append_msg(&sb, s_dex.msg_species, s_dex.species, 14u);
    sb_append_ascii(&sb, "  Evolutions");
    draw_text_sb_fit(bmp, 12, 11, 184u, &sb, COL_WHITE, COL_BLACK);

    sb_init(&sb);
    sb_append_u32(&sb, (u32)s_dex.evo_sel + 1u);
    sb_append_ascii(&sb, " / ");
    sb_append_u32(&sb, jcnt);
    draw_text_right(bmp, 244, 11, &sb, COL_YELLOW, COL_BLACK);

    fill_rect(bmp, 6u, 30u, 244u, 116u, COL_BLACK);
    fill_rect(bmp, 7u, 31u, 242u, 114u, COL_CARD_LIGHT);
    draw_silver_grid_lines(bmp, 7u, 31u, 242u, 114u);

    u32 has_scroll = (jcnt > EVO_MODAL_ROWS) ? 1u : 0u;
    u32 row_w = has_scroll ? 236u : 242u;
    u32 cond_right = has_scroll ? 240u : 245u;

    for (u32 r = 0u; r < EVO_MODAL_ROWS; r++) {
        u32 idx = (u32)s_dex.evo_modal_top + r;
        u32 ry  = 31u + r * 19u;
        if (idx >= jcnt) continue;

        const EvoRow *e = &s_dex.evo_jumps[idx];
        u32 is_sel = (idx == s_dex.evo_sel);
        u32 can_jump = (e->flags & EVO_FLAG_SEEN) != 0u;

        if (is_sel) {
            u32 hl_col = can_jump ? COL_YELLOW : COL_TEXT_SH;
            fill_rect(bmp, 7u, ry, row_w, 19u, COL_CHARCOAL);
            fill_rect(bmp, 7u, ry, row_w, 1u, hl_col);
            fill_rect(bmp, 7u, ry + 18u, row_w, 1u, hl_col);
            fill_rect(bmp, 7u, ry, 1u, 19u, hl_col);
            fill_rect(bmp, 7u + row_w - 1u, ry, 1u, 19u, hl_col);
            draw_tri_arrow(bmp, 11u, ry + 6u, 1u, hl_col);
        } else if (r + 1u < EVO_MODAL_ROWS) {
            fill_rect(bmp, 7u, ry + 18u, row_w, 1u, COL_TEXT_SH);
        }

        u32 fg_name = is_sel ? (can_jump ? COL_WHITE : COL_TEXT_SH)
                             : (can_jump ? ((e->flags & 1u) ? COL_BLUE : COL_INK) : COL_CHAR_LIGHT);
        u32 sh_name = is_sel ? COL_BLACK : COL_TEXT_SH;
        u32 fg_cond = is_sel ? (can_jump ? COL_YELLOW : COL_TEXT_SH)
                             : (can_jump ? ((e->flags & 1u) ? COL_BLUE : COL_CHAR_LIGHT) : COL_CHAR_LIGHT);

        sb_init(&sb);
        if (e->flags & 1u) {
            u32 gmax = (e->method == 1u && is_gmax_item(e->param));
            sb_append_ascii(&sb, gmax ? "G-Max" : "Mega");
            if (!gmax && e->target_form > 1u) {
                sb_append_ascii(&sb, " F");
                sb_append_u32(&sb, (u32)e->target_form + 1u);
            }
        } else {
            sb_append_msg(&sb, s_dex.msg_species, e->target_sp, 14u);
            if ((e->flags & 2u) && e->target_form > 0u) {
                sb_append_ascii(&sb, " [F");
                sb_append_u32(&sb, (u32)e->target_form + 1u);
                sb_append_ascii(&sb, "]");
            }
        }
        draw_text_sb_fit(bmp, 19, (s32)ry + 3, 86u, &sb, fg_name, sh_name);

        sb_init(&sb);
        if (e->flags & EVO_FLAG_BASEFORM) {
            sb_append_ascii(&sb, "Base Form");
        } else if (e->flags & EVO_FLAG_PREEVO) {
            sb_append_ascii(&sb, (e->flags & EVO_FLAG_SKIP_STAGE) ? "Base Stage" : "Pre-Evo");
        } else if (e->flags & EVO_FLAG_SKIP_STAGE) {
            sb_append_ascii(&sb, "Stage 3");
        } else {
            format_evo_condition(&sb, e, s_dex.species);
        }
        sb_fit_width(&sb, (cond_right > 110u) ? (cond_right - 110u) : 120u);
        draw_text_right(bmp, (s32)cond_right, (s32)ry + 3, &sb, fg_cond, sh_name);
    }

    if (has_scroll) {
        fill_rect(bmp, 243u, 31u, 6u, 114u, COL_CHARCOAL);
        u32 thumb_h = (112u * EVO_MODAL_ROWS) / jcnt;
        if (thumb_h < 16u) thumb_h = 16u;
        u32 max_top = jcnt - EVO_MODAL_ROWS;
        u32 thumb_y = 32u + ((max_top > 0u) ? (((112u - thumb_h) * s_dex.evo_modal_top) / max_top) : 0u);
        fill_rect(bmp, 244u, thumb_y, 4u, thumb_h, COL_YELLOW);
    }

    fill_rect(bmp, 6u, 151u, 244u, 21u, COL_BLACK);
    fill_rect(bmp, 7u, 152u, 242u, 19u, COL_CHARCOAL);
    fill_rect(bmp, 7u, 152u, 242u, 1u,  COL_CHAR_LIGHT);

    if ((s_dex.evo_jumps[s_dex.evo_sel].flags & EVO_FLAG_SEEN) != 0u) {
        draw_ds_btn_circle(bmp, 16u, 157u, 0u, COL_YELLOW);
        draw_text(bmp, 29, 155, "Jump", COL_WHITE, COL_BLACK);
    } else {
        draw_text(bmp, 16, 155, "Unseen", COL_TEXT_SH, COL_BLACK);
    }
    draw_text(bmp, 94, 155, "D-Pad: Scroll", COL_TEXT_SH, COL_BLACK);
    draw_ds_btn_circle(bmp, 192u, 157u, 2u, COL_WHITE);
    draw_text(bmp, 205, 155, "Close", COL_WHITE, COL_BLACK);
}

/* ============================================================================
 * MOVES Tab — Master-Detail Move Inspector
 * ============================================================================ */

static void format_move_learn_tag(LocalStrBuf *sb, const UnifiedMoveEntry *e, u32 verbose) {
    if (e->kind == 0u) {
        if (e->num == 0u) {
            sb_append_ascii(sb, verbose ? "On Evo" : "Evo");
        } else {
            sb_append_ascii(sb, "Lv.");
            if (e->num >= 100u) {
                sb_append_u32(sb, e->num);
            } else {
                sb_append_u32_pad(sb, e->num, 2u, (u16)' ');
            }
        }
    } else if (e->kind == 1u) {
        sb_append_ascii(sb, "TM");
        sb_append_u32_pad(sb, e->num, e->num >= 100u ? 3u : 2u, (u16)'0');
    } else if (e->kind == 2u) {
        sb_append_ascii(sb, "HM");
        sb_append_u32_pad(sb, e->num, 2u, (u16)'0');
    } else if (e->kind == 4u) {
        u32 city = (e->num < 5u) ? e->num : 0u;
        sb_append_ascii(sb, verbose ? kTutorCityNames[city] : "Tut");
    } else {
        sb_append_ascii(sb, verbose ? "Egg Move" : "Egg");
    }
}

static void clamp_move_cursor(void) {
    u32 cnt = s_dex.active_cnt;
    u32 total_pages = (cnt == 0u) ? 1u : ((cnt + MOVES_ROWS_PER_PAGE - 1u) / MOVES_ROWS_PER_PAGE);
    if (s_dex.move_page >= total_pages) s_dex.move_page = 0u;
    u32 start = (u32)s_dex.move_page * MOVES_ROWS_PER_PAGE;
    u32 on_page = (cnt > start) ? (cnt - start) : 0u;
    if (on_page > MOVES_ROWS_PER_PAGE) on_page = MOVES_ROWS_PER_PAGE;
    if (on_page == 0u) s_dex.move_sel = 0u;
    else if (s_dex.move_sel >= on_page) s_dex.move_sel = (u8)(on_page - 1u);
}

static void update_moves_headbar_species(void) {
    if (!s_is_moves_tab || !s_dex.headbar) return;
    LocalStrBuf sb;
    sb_init(&sb);
    sb_append_msg(&sb, s_dex.msg_species, s_dex.species, 16u);
    if (s_dex.seen_form_cnt > 1u) {
        sb_append_ascii(&sb, " F");
        sb_append_u32(&sb, (u32)s_dex.seen_form_pos);
        sb_append_ascii(&sb, "/");
        sb_append_u32(&sb, (u32)s_dex.seen_form_cnt);
    }
    sb_fit_width(&sb, 80u);
    PokedexDetailHeadbar_SetMovesTitle(s_dex.headbar, (const StringBuf *)&sb);
}

static void render_moves_top_screen(GFLBitmap *bmp) {
    clear_top_icons();

    /* Transparent top canvas so Sub BG5 (400px full-bleed /// MOVES bar) and Sub BG4 (400x240 crimson grid) show! */
    GFL_BitmapFill(bmp, COL_CLEAR);
    update_moves_headbar_species();

    clamp_move_cursor();
    u32 cnt = s_dex.active_cnt;

    if (cnt == 0u) {
        draw_pokedex_dark_box(bmp, 6u, 72u, 244u, 48u);
        const char *msg = (s_dex.move_subtab == MOVES_SUB_EGG)
                        ? "This Pokémon has no Egg Moves."
                        : (s_dex.move_subtab == MOVES_SUB_TMHM)
                        ? "No compatible TMs or HMs."
                        : (s_dex.move_subtab == MOVES_SUB_TUTOR)
                        ? "No compatible Move Tutor moves."
                        : "No Level-Up moves found.";
        draw_text(bmp, 20, 88, msg, COL_WHITE, COL_BLACK);
        return;
    }

    u32 sel_idx = (u32)s_dex.move_page * MOVES_ROWS_PER_PAGE + (u32)s_dex.move_sel;
    if (sel_idx >= cnt) sel_idx = 0u;
    const UnifiedMoveEntry *cur = &s_dex.active_list[sel_idx];
    u16 mid = cur->move_id;

    MoveInfo mi;
    read_move_info(mid, &mi);

    /* Move Title Banner (x=6..250, y=27..45, h=18) */
    fill_rect(bmp, 6u, 27u, 244u, 18u, COL_BLACK);
    fill_rect(bmp, 7u, 28u, 242u, 16u, COL_CHARCOAL);
    fill_rect(bmp, 7u, 28u, 242u, 1u,  COL_CHAR_LIGHT);
    fill_rect(bmp, 7u, 43u, 242u, 1u,  COL_YELLOW);

    LocalStrBuf tag_sb;
    sb_init(&tag_sb);
    format_move_learn_tag(&tag_sb, cur, 1u);
    u32 tag_w = s_dex.font ? sb_get_width(&tag_sb) : 48u;
    draw_text_right(bmp, 244, 29, &tag_sb, COL_YELLOW, COL_BLACK);

    LocalStrBuf sb;
    sb_init(&sb);
    sb_append_msg(&sb, s_dex.msg_moves, mid, 24u);
    u32 max_title_w = (232u > tag_w + 16u) ? (232u - tag_w - 8u) : 140u;
    draw_text_sb_fit(bmp, 12, 29, max_title_w, &sb, COL_WHITE, COL_BLACK);

    /* Split Two-Tone Move Stats Panel (x=6..250, y=45..105, h=60) */
    draw_summary_stat_panel(bmp, 6u, 80u, 45u, 170u, 60u, 10u);

    static const char *const kMoveLbls[4] = { "Type", "Power", "Accuracy", "PP" };
    for (u32 i = 0u; i < 4u; i++) {
        u32 ry = 49u + i * 13u;
        sb_init(&sb);
        sb_append_ascii(&sb, kMoveLbls[i]);
        u32 lw = s_dex.font ? sb_get_width(&sb) : 30u;
        s32 dot_x = 74 - (s32)lw - 6;
        if (dot_x > 8) fill_rect(bmp, (u32)dot_x, ry + 5u, 2u, 2u, COL_TEXT_SH);
        draw_text_right(bmp, 74, (s32)ry - 1, &sb, COL_WHITE, COL_BLACK);
    }

    if (!add_top_type_icon(mi.type, 86, 49)) {
        draw_pill_badge(bmp, 86u, 49u, 32u, 12u, COL_CHARCOAL, kTypeShort[mi.type]);
    }
    if (!add_top_cat_icon(mi.category, 122, 48)) {
        draw_pill_badge(bmp, 122u, 49u, 28u, 12u, COL_CHARCOAL,
                        (mi.category == 1u) ? "PHY" : ((mi.category == 2u) ? "SPC" : "STA"));
    }
    const char *cat_word = (mi.category == 1u) ? "Physical" : ((mi.category == 2u) ? "Special" : "Status");
    draw_text(bmp, 156, 48, cat_word, COL_INK, COL_TEXT_SH);

    sb_init(&sb);
    if (mi.category == 0u || mi.power == 0u) sb_append_ascii(&sb, "---");
    else if (mi.power == 1u)                 sb_append_ascii(&sb, "Var");
    else                                     sb_append_u32(&sb, mi.power);
    draw_text_sb(bmp, 86, 61, &sb, COL_INK, COL_TEXT_SH);
    if (mi.category != 0u && mi.power > 1u) {
        u32 bx = 118u, bw = 122u;
        fill_rect(bmp, bx,      64u, bw,      6u, COL_BLACK);
        fill_rect(bmp, bx + 1u, 65u, bw - 2u, 4u, COL_CHARCOAL);
        u32 cap = mi.power > 150u ? 150u : mi.power;
        u32 fw = (cap * (bw - 2u)) / 150u;
        if (fw < 4u) fw = 4u;
        u32 pcol = (mi.power >= 100u) ? COL_BLUE
                 : (mi.power >= 75u)  ? COL_GREEN
                 : (mi.power >= 50u)  ? COL_ORANGE
                 : COL_CRIMSON;
        fill_rect(bmp, bx + 1u, 65u, fw, 4u, pcol);
    }

    sb_init(&sb);
    if (mi.accuracy > 0u && mi.accuracy <= 100u) {
        sb_append_u32(&sb, mi.accuracy);
        sb_append_ascii(&sb, "%");
    } else {
        sb_append_ascii(&sb, "---");
    }
    draw_text_sb(bmp, 86, 74, &sb, COL_INK, COL_TEXT_SH);
    if (mi.priority != 0) {
        sb_init(&sb);
        sb_append_ascii(&sb, mi.priority > 0 ? "Priority +" : "Priority -");
        sb_append_u32(&sb, (u32)(mi.priority > 0 ? mi.priority : -mi.priority));
        draw_text_right(bmp, 244, 74, &sb, COL_INK, COL_TEXT_SH);
    }

    sb_init(&sb);
    sb_append_u32(&sb, mi.pp);
    draw_text_sb(bmp, 86, 87, &sb, COL_INK, COL_TEXT_SH);
    if (s_dex.form_cnt > 1u) {
        draw_text(bmp, 174, 87, "START: Form", COL_INK, COL_TEXT_SH);
    }

    /* Dark-Charcoal Move Description Box */
    draw_pokedex_dark_box(bmp, 6u, 114u, 244u, 72u);
    draw_wrapped_msg_desc(bmp, 14, 119, 228u, 4u, 15u, s_dex.msg_move_descs, mid, COL_WHITE, COL_BLACK);
}

/* Bottom Screen Touch Layout */
#define SUBTAB_Y        5u
#define SUBTAB_H        19u
#define SUBTAB_W        60u
#define SUBTAB_0_X      6u
#define SUBTAB_1_X      67u
#define SUBTAB_2_X      128u
#define SUBTAB_3_X      189u

#define MLIST_Y         24u
#define MLIST_ROW_Y0    27u
#define MLIST_ROW_H     18u

#define PAGER_Y         144u
#define PAGER_H         19u
#define PAGER_PREV_X    6u
#define PAGER_PREV_W    60u
#define PAGER_NEXT_X    190u
#define PAGER_NEXT_W    60u

static void draw_move_subtab(GFLBitmap *bmp, u32 x, const char *label, u32 count, u32 active) {
    u32 y = active ? SUBTAB_Y : (SUBTAB_Y + 2u);
    u32 h = active ? (SUBTAB_H + 1u) : (SUBTAB_H - 2u);

    fill_rect(bmp, x + 2u, y,      SUBTAB_W - 4u, h,      COL_BLACK);
    fill_rect(bmp, x + 1u, y + 1u, SUBTAB_W - 2u, h - 1u, COL_BLACK);
    fill_rect(bmp, x,      y + 2u, SUBTAB_W,      h - 2u, COL_BLACK);

    if (active) {
        fill_rect(bmp, x + 2u, y + 1u, SUBTAB_W - 4u, 2u,     COL_YELLOW);
        fill_rect(bmp, x + 1u, y + 3u, SUBTAB_W - 2u, h - 2u, COL_CARD_LIGHT);
    } else {
        fill_rect(bmp, x + 2u, y + 1u, SUBTAB_W - 4u, 1u,     COL_CHAR_LIGHT);
        fill_rect(bmp, x + 1u, y + 2u, SUBTAB_W - 2u, h - 2u, COL_CHARCOAL);
    }

    LocalStrBuf sb;
    sb_init(&sb);
    sb_append_ascii(&sb, label);
    sb_append_ascii(&sb, " ");
    sb_append_u32(&sb, count);
    u32 tw = s_dex.font ? sb_get_width(&sb) : 50u;
    s32 tx = (s32)x + (((s32)SUBTAB_W - (s32)tw) / 2);
    if (active) {
        draw_text_sb(bmp, tx, (s32)y + 3, &sb, COL_INK, COL_TEXT_SH);
    } else {
        draw_text_sb(bmp, tx, (s32)y + 2, &sb, COL_WHITE, COL_BLACK);
    }
}

static void render_moves_btm_screen(GFLBitmap *bmp) {
    clear_btm_icons();

    draw_pokedex_grid_btm(bmp, 0u, 168u);

    clamp_move_cursor();
    u32 cnt = s_dex.active_cnt;
    u32 total_pages = (cnt == 0u) ? 1u : ((cnt + MOVES_ROWS_PER_PAGE - 1u) / MOVES_ROWS_PER_PAGE);

    fill_rect(bmp, 6u, MLIST_Y, 244u, 115u, COL_BLACK);
    fill_rect(bmp, 7u, MLIST_Y + 1u, 242u, 113u, COL_CARD_LIGHT);
    draw_silver_grid_lines(bmp, 7u, MLIST_Y + 1u, 242u, 113u);

    draw_move_subtab(bmp, SUBTAB_0_X, "LVL", s_dex.lv_cnt,  s_dex.move_subtab == MOVES_SUB_LEVELUP);
    draw_move_subtab(bmp, SUBTAB_1_X, "TM",  s_dex.tm_cnt,  s_dex.move_subtab == MOVES_SUB_TMHM);
    draw_move_subtab(bmp, SUBTAB_2_X, "EGG", s_dex.egg_cnt, s_dex.move_subtab == MOVES_SUB_EGG);
    draw_move_subtab(bmp, SUBTAB_3_X, "TUT", s_dex.tut_cnt, s_dex.move_subtab == MOVES_SUB_TUTOR);

    if (cnt == 0u) {
        draw_text(bmp, 22, 74, "No moves in this category.", COL_INK, COL_TEXT_SH);
    } else {
        u32 start = (u32)s_dex.move_page * MOVES_ROWS_PER_PAGE;
        for (u32 i = 0u; i < MOVES_ROWS_PER_PAGE && (start + i) < cnt; i++) {
            const UnifiedMoveEntry *e = &s_dex.active_list[start + i];
            u32 ry = MLIST_ROW_Y0 + i * MLIST_ROW_H;
            u32 selected = (i == s_dex.move_sel);

            if (selected) {
                fill_rect(bmp, 8u,  ry,      240u, 17u, COL_BLACK);
                fill_rect(bmp, 9u,  ry + 1u, 238u, 15u, COL_YELLOW);
                fill_rect(bmp, 10u, ry + 2u, 236u, 13u, COL_CHARCOAL);
                draw_tri_arrow(bmp, 13u, ry + 5u, 1u, COL_YELLOW);
            } else if ((i & 1u) != 0u) {
                fill_rect(bmp, 8u, ry, 240u, 17u, COL_CARD_LINE);
            }

            u32 fg = selected ? COL_WHITE : COL_INK;
            u32 sh = selected ? COL_BLACK : COL_TEXT_SH;

            LocalStrBuf c1;
            sb_init(&c1);
            format_move_learn_tag(&c1, e, 0u);
            draw_text_sb_fit(bmp, 19, (s32)ry + 1, 38u, &c1, selected ? COL_YELLOW : COL_INK, sh);

            LocalStrBuf nm;
            sb_init(&nm);
            sb_append_msg(&nm, s_dex.msg_moves, e->move_id, 24u);
            draw_text_sb_fit(bmp, 58, (s32)ry + 1, 122u, &nm, fg, sh);

            MoveInfo mi;
            read_move_info(e->move_id, &mi);
            if (!set_btm_cat_icon(i, mi.category, 182, (s32)ry + 2)) {
                draw_pill_badge(bmp, 184u, ry + 2u, 27u, 12u, COL_CHARCOAL,
                                (mi.category == 1u) ? "PHY" : ((mi.category == 2u) ? "SPC" : "STA"));
            }

            LocalStrBuf psb;
            sb_init(&psb);
            if (mi.category == 0u || mi.power == 0u) sb_append_ascii(&psb, "--");
            else if (mi.power == 1u)                 sb_append_ascii(&psb, "Var");
            else                                     sb_append_u32(&psb, mi.power);
            draw_text_right(bmp, 242, (s32)ry + 1, &psb, fg, sh);
        }
    }

    u32 can_page = (total_pages > 1u);
    draw_bw2_metal_btn(bmp, PAGER_PREV_X, PAGER_Y, PAGER_PREV_W, PAGER_H, can_page);
    draw_tri_arrow(bmp, PAGER_PREV_X + 10u, PAGER_Y + 6u, 0u, can_page ? COL_WHITE : COL_CHAR_LIGHT);
    draw_text(bmp, (s32)PAGER_PREV_X + 20, (s32)PAGER_Y + 2, "Prev",
              can_page ? COL_WHITE : COL_TEXT_SH, COL_BLACK);

    fill_rect(bmp, 70u, PAGER_Y + 1u, 116u, PAGER_H - 2u, COL_BLACK);
    fill_rect(bmp, 71u, PAGER_Y + 2u, 114u, PAGER_H - 4u, COL_CHARCOAL);
    LocalStrBuf pg;
    sb_init(&pg);
    sb_append_ascii(&pg, "Page ");
    sb_append_u32(&pg, (u32)s_dex.move_page + 1u);
    sb_append_ascii(&pg, " / ");
    sb_append_u32(&pg, total_pages);
    u32 pw = s_dex.font ? sb_get_width(&pg) : 56u;
    draw_text_sb(bmp, 71 + ((114 - (s32)pw) / 2), (s32)PAGER_Y + 2, &pg, COL_WHITE, COL_BLACK);

    draw_bw2_metal_btn(bmp, PAGER_NEXT_X, PAGER_Y, PAGER_NEXT_W, PAGER_H, can_page);
    draw_text(bmp, (s32)PAGER_NEXT_X + 14, (s32)PAGER_Y + 2, "Next",
              can_page ? COL_WHITE : COL_TEXT_SH, COL_BLACK);
    draw_tri_arrow(bmp, PAGER_NEXT_X + 46u, PAGER_Y + 6u, 1u, can_page ? COL_WHITE : COL_CHAR_LIGHT);
}

/* ============================================================================
 * Canvas Redraw & Card Sync Helpers
 * ============================================================================ */

static void redraw_panels(void) {
    if (!s_dex.active || !s_dex.top_ready || !s_dex.win_top) return;

    ensure_species_caches();

    GFLBitmap *top_bmp = BmpWindow_GetBitmap(s_dex.win_top);
    if (s_is_moves_tab) {
        render_moves_top_screen(top_bmp);
    } else if (s_dex.evo_modal) {
        render_evo_modal_top_screen(top_bmp);
    } else if (s_dex.info_page) {
        render_info_details_page(top_bmp);
    } else {
        render_info_top_screen(top_bmp);
    }
    BmpWindow_Transfer(s_dex.win_top);

    if (s_is_moves_tab && s_dex.btm_ready && s_dex.win_btm) {
        render_moves_btm_screen(BmpWindow_GetBitmap(s_dex.win_btm));
        BmpWindow_Transfer(s_dex.win_btm);
    }
}

static void hide_foreign_sprites(CellActor **lang_actors, u32 lang_count) {
    if (!lang_actors) return;
    for (u32 i = 0u; i < lang_count; i++) {
        if (lang_actors[i]) {
            CellActor_SetVisible(lang_actors[i], FALSE);
        }
    }
}

static void hide_bottom_card_for_moves(PokedexInfo *info_main) {
    if (info_main) {
        PokedexInfo_Hide(info_main);
    }
    GFL_BGSystemMoveBG(BTM_BG_FRAME, BG_MOVE_SET_X, 0);
    GFL_BGSystemMoveBG(BTM_BG_FRAME, BG_MOVE_SET_Y, 0);
    GFL_BGSystemSetBGEnabled(0u, FALSE);
    GFL_BGSystemSetBGEnabled(3u, FALSE);
    GFL_BGSystemSetBGPriority(BTM_BG_FRAME, 1u);
    GFL_BGSystemSetBGEnabled(BTM_BG_FRAME, TRUE);
}

static void sync_species_from_common(PokedexDetailCommon *common) {
    u16 sp = PokedexDetailCommon_GetSpecies(common);
    u8 form = 0u;
    GameData *gd = common ? PokedexDetailCommon_GetGameData(common) : NULL;
    PokemonDexSave *zukan = gd ? GameData_GetPokedex(gd) : NULL;
    s_dex.zukan = zukan;

    if (s_form_has_override && s_form_species == sp && is_species_form_seen(zukan, sp, s_form_override, s_dex.heap_id)) {
        form = s_form_override;
    } else {
        s_form_has_override = 0u;
        s_form_species = sp;
        if (zukan) {
            u32 sex = 0u, rare = 0u, disp_form = 0u;
            bb2_dex_get_display_info(zukan, sp, &sex, &rare, &disp_form, s_dex.heap_id);
            if (disp_form < 32u) form = (u8)disp_form;
        }
        s_form_override = form;
    }

    s_dex.species       = sp;
    s_dex.form          = form;
    s_dex.evo_sel       = 0u;
    s_dex.evo_modal     = 0u;
    s_dex.evo_modal_top = 0u;
    s_dex.info_page     = 0u;
    s_dex.move_page     = 0u;
    s_dex.move_sel      = 0u;
    s_dex.cache_valid   = 0u;
}

static void refresh_bottom_card(PokedexInfo *info_main, PokedexDetailCommon *common, u16 sp, u8 form) {
    if (!info_main || !common || s_is_moves_tab) return;

    u32 sex = 0u, rare = 0u, pid = 0u;
    BOOL is_caught = FALSE;
    GameData *gd = PokedexDetailCommon_GetGameData(common);
    if (gd) {
        PokemonDexSave *zukan = GameData_GetPokedex(gd);
        if (zukan) {
            is_caught = PokemonDex_IsCaught(zukan, sp);
            resolve_seen_sex_rare_for_form(zukan, sp, form, s_dex.heap_id, &sex, &rare);
            if (sp == 327u) {
                pid = PokemonDex_GetSpindaPersonality(zukan, 0u);
            }
        }
    }
    PokedexInfo_SetPokemon(info_main, sp, form, (u16)sex, (u16)rare, pid, is_caught);
}

static void jump_to_evo_target(PokedexInfo *info_main, PokedexDetailCommon *common,
                               CellActor **lang_actors, u32 lang_count,
                               void (*on_mon_change)(void *ctx), void *ctx,
                               const EvoRow *jt) {
    if (!jt || jt->target_sp == 0u || !common) return;

    u16 tsp = jt->target_sp;
    u8  tfm = jt->target_form;
    GameData *gd = PokedexDetailCommon_GetGameData(common);
    PokemonDexSave *zukan = gd ? GameData_GetPokedex(gd) : NULL;
    if (!is_species_form_seen(zukan, tsp, tfm, s_dex.heap_id)) {
        GFL_SoundSEPlay(SE_DEX_BEEP);
        return;
    }

    clear_top_icons();

    /* Persist the chosen seen form into the Pokédex save (same as selecting it in FORMS tab) */
    commit_displayed_form(zukan, tsp, tfm, s_dex.heap_id);

    if (tsp == s_dex.species) {
        s_dex.form          = tfm;
        s_form_species      = tsp;
        s_form_override     = tfm;
        s_form_has_override = 1u;
        s_dex.evo_sel       = 0u;
        s_dex.move_page     = 0u;
        s_dex.move_sel      = 0u;
        s_dex.cache_valid   = 0u;
        refresh_bottom_card(info_main, common, tsp, tfm);
        GFL_SoundSEPlay(SE_DEX_CLICK);
        redraw_panels();
        return;
    }

    u32 synced_to_list = 0u;
    if (common->list && common->index) {
        for (u32 i = 0u; i < common->count; i++) {
            if (common->list[i] == tsp) {
                *common->index = (u16)i;
                synced_to_list = 1u;
                break;
            }
        }
    }
    if (!synced_to_list && s_promote_cb) {
        if (s_promote_cb(s_promote_ctx, tsp, common)) {
            synced_to_list = 1u;
            if (s_touchbar) {
                PokedexDetailTouchbar_EnableNationalMode(s_touchbar, common->count > 1u ? TRUE : FALSE);
                if (s_nav_modal_locked) {
                    PokedexDetailTouchbar_SetModalLock(s_touchbar, TRUE);
                }
            }
        }
    }
    if (!synced_to_list) {
        GFL_SoundSEPlay(SE_DEX_BEEP);
        redraw_panels();
        return;
    }

    PokemonDex_SetLastSpecies(zukan, tsp);
    s_form_species      = tsp;
    s_form_override     = tfm;
    s_form_has_override = 1u;

    if (on_mon_change) {
        /* PokedexDetailInfo_ChangePokemon updates infoMain with exact caught/seen details and calls
         * bb2_dex_info_on_mon_change -> hide_foreign_sprites + sync_species_from_common + redraw_panels. */
        on_mon_change(ctx);
        GFL_SoundSEPlay(SE_DEX_CLICK);
    } else {
        refresh_bottom_card(info_main, common, tsp, tfm);
        hide_foreign_sprites(lang_actors, lang_count);
        sync_species_from_common(common);
        GFL_SoundSEPlay(SE_DEX_CLICK);
        redraw_panels();
    }
}

static void nav_set_modal_lock(BOOL lock) {
    if (!s_touchbar) return;
    if (lock) {
        s_nav_unlock_pending = 0u;
        if (!s_nav_modal_locked) {
            PokedexDetailTouchbar_SetModalLock(s_touchbar, TRUE);
            s_nav_modal_locked = 1u;
        }
    } else if (s_nav_modal_locked) {
        PokedexDetailTouchbar_SetModalLock(s_touchbar, FALSE);
        s_nav_modal_locked = 0u;
        s_nav_unlock_pending = 0u;
    }
}

/* ============================================================================
 * Public Hook Entry Points
 * ============================================================================ */

void bb2_dex_on_open(PokemonDexSave *pokedex) {
    s_form_has_override = 0u;
    if (pokedex) {
        /* Drop Unova Dex completely and always default to Habitat Dex */
        PokemonDex_SetMode(pokedex, DEX_HABITAT);
    }
}

void bb2_dex_set_promote_cb(Bb2DexPromoteToNationalFn cb, void *ctx) {
    s_promote_cb  = cb;
    s_promote_ctx = ctx;
}

bool bb2_dex_is_moves_tab(void) {
    return s_is_moves_tab != 0u;
}

bool bb2_dex_is_active(void) {
    return s_dex.active != 0u;
}

void bb2_dex_on_start_page(int *page) {
    if (!page) return;
    if (*page == POKEDEX_DETAIL_PAGE_MOVES) {
        s_is_moves_tab = 1u;
        *page = POKEDEX_DETAIL_PAGE_INFO;
    } else {
        s_is_moves_tab = 0u;
        if (*page == POKEDEX_DETAIL_PAGE_FORM) {
            s_form_has_override = 0u;
        }
    }
}

void bb2_dex_register_touchbar(PokedexDetailTouchbar *touchbar) {
    s_touchbar = touchbar;
    s_nav_modal_locked = 0u;
    s_nav_unlock_pending = 0u;
}

bool bb2_dex_is_nav_locked(void) {
    if (s_nav_unlock_pending) {
        if ((GCTX_HIDGetHeldKeys() & (PAD_BUTTON_B | PAD_KEY_UP | PAD_KEY_DOWN)) == 0u) {
            nav_set_modal_lock(FALSE);
        }
        return true;
    }
    if (s_dex.active && !s_is_moves_tab && s_dex.evo_modal) {
        return true;
    }
    return false;
}

bool bb2_dex_on_command(PokedexDetailCommon *common, int *command, int *nextPage) {
    (void)common;
    if (!command) return false;
    int cmd = *command;

    if (s_dex.active && !s_is_moves_tab && s_dex.evo_modal) {
        if (cmd == POKEDEX_DETAIL_COMMAND_NONE ||
            cmd == POKEDEX_DETAIL_COMMAND_RETURN || cmd == POKEDEX_DETAIL_COMMAND_RETURN_TOUCH ||
            cmd == POKEDEX_DETAIL_COMMAND_CUR_D || cmd == POKEDEX_DETAIL_COMMAND_CUR_D_TOUCH ||
            cmd == POKEDEX_DETAIL_COMMAND_CUR_U || cmd == POKEDEX_DETAIL_COMMAND_CUR_U_TOUCH) {
            return true; /* swallowed while modal is active */
        }
        s_dex.evo_modal = 0u;
        nav_set_modal_lock(FALSE);
    }

    if (cmd == POKEDEX_DETAIL_COMMAND_CLOSE || cmd == POKEDEX_DETAIL_COMMAND_RETURN ||
        cmd == POKEDEX_DETAIL_COMMAND_CUR_D || cmd == POKEDEX_DETAIL_COMMAND_CUR_U ||
        cmd == POKEDEX_DETAIL_COMMAND_CUR_D_TOUCH || cmd == POKEDEX_DETAIL_COMMAND_CUR_U_TOUCH) {
        s_form_has_override = 0u;
    }

    /* Touch commands precede the actual page transition. Keep the move
     * icons visible until the page actually starts fading. */
    if (cmd == POKEDEX_DETAIL_COMMAND_CHECK && nextPage) {
        *nextPage = POKEDEX_DETAIL_PAGE_MOVES;
    }

    if (s_is_moves_tab) {
        if (cmd == POKEDEX_DETAIL_COMMAND_CHECK)            *command = POKEDEX_DETAIL_COMMAND_INFO;
        else if (cmd == POKEDEX_DETAIL_COMMAND_INFO)        *command = POKEDEX_DETAIL_COMMAND_CHECK;
        else if (cmd == POKEDEX_DETAIL_COMMAND_CHECK_TOUCH) *command = POKEDEX_DETAIL_COMMAND_INFO_TOUCH;
        else if (cmd == POKEDEX_DETAIL_COMMAND_INFO_TOUCH)  *command = POKEDEX_DETAIL_COMMAND_CHECK_TOUCH;
    }

    return false;
}

u16 bb2_dex_get_species_override(u16 list_species) {
    return list_species;
}

void bb2_dex_get_display_info(PokemonDexSave *pokedex, u16 species,
                              u32 *out_sex, u32 *out_rare, u32 *out_form, HeapID heap_id) {
    u32 def_sex = 0u;
    PersonalData *prec = PML_PersonalLoad(species, 0u, heap_id);
    if (prec) {
        u32 gr = PML_PersonalGetParam(prec, PERSONAL_SEX_RATIO);
        PML_PersonalFree(prec);
        if (gr == 254u)      def_sex = 1u;
        else if (gr == 255u) def_sex = 2u;
    }
    if (out_sex)  *out_sex  = def_sex;
    if (out_rare) *out_rare = 0u;
    if (out_form) *out_form = 0u;

    if (pokedex && PokemonDex_IsSeen(pokedex, species)) {
        PokemonDex_GetShownSexRareForm(pokedex, species, out_sex, out_rare, out_form, heap_id);
        if (out_sex  && *out_sex  > 2u)   *out_sex  = def_sex;
        if (out_rare && *out_rare > 1u)   *out_rare = 0u;
        if (out_form && *out_form >= 32u) *out_form = 0u;
    }
    if (out_form && s_form_has_override && s_form_species == species &&
        is_species_form_seen(pokedex, species, s_form_override, heap_id)) {
        *out_form = s_form_override;
        if (out_rare) {
            u32 sex = out_sex ? *out_sex : def_sex;
            if (!PokemonDex_HasSeenVariant(pokedex, species, sex, *out_rare != 0u, s_form_override) &&
                PokemonDex_HasSeenVariant(pokedex, species, sex, (*out_rare ^ 1u) != 0u, s_form_override)) {
                *out_rare ^= 1u;
            }
        }
    }
}

void bb2_dex_info_init(HeapID heap_id,
                       PokedexInfo *info_main,
                       PokedexInfo *info_sub,
                       PokedexDetailBlend *blend_sub,
                       Font *font,
                       PokedexDetailCommon *common,
                       CellActor **lang_actors,
                       u32 lang_count) {
    (void)info_sub;
    memset(&s_dex, 0, sizeof(s_dex));
    init_icon_handles();
    if (!common || !font) return;

    s_dex.heap_id = heap_id;
    s_dex.font    = font;
    s_dex.headbar = PokedexDetailCommon_GetHeadbar(common);

    if (s_is_moves_tab) {
        s_dex.win_top = BmpWindow_CreateDynamic(TOP_BG_FRAME, 0, 0, 32, 24, PANEL_PAL_SLOT, TRUE);
        if (s_dex.win_top) {
            s_dex.win_btm = BmpWindow_CreateDynamic(BTM_BG_FRAME, 0, 0, 32, 21, PANEL_PAL_SLOT, TRUE);
        }
    } else {
        s_dex.win_top = BmpWindow_CreateDynamic(TOP_BG_FRAME, 0, 2, 32, 22, PANEL_PAL_SLOT, TRUE);
    }

    if (!s_dex.win_top || (s_is_moves_tab && !s_dex.win_btm)) {
        if (s_dex.win_top) BmpWindow_Free(s_dex.win_top);
        if (s_dex.win_btm) BmpWindow_Free(s_dex.win_btm);
        memset(&s_dex, 0, sizeof(s_dex));
        init_icon_handles();
        return;
    }

    s_dex.top_ready = 1u;
    s_dex.btm_ready = s_is_moves_tab ? 1u : 0u;

    hide_foreign_sprites(lang_actors, lang_count);

    /* Keep Sub BG4 (infoSub->backBG, scrolled to -0x100 crimson 8x8 grid with WIDE_SHOW) VISIBLE
     * for seamless full-bleed 400x240 widescreen behind our centered Strategy Guide panels!
     * Replace the bottom 3 footer rows (0x35..0x37) with crimson grid rows (0x32..0x34) so the
     * crimson 8x8 grid runs uniformly edge-to-edge across the entire 400x240 top screen. */
    {
        u16 *scr = (u16 *)GFL_BGSystemIsScriptHeapExists(4u);
        if (scr) {
            memcpy(scr + 1024u + 21u * 32u, scr + 1024u + 18u * 32u, 3u * 32u * sizeof(u16));
            GFL_BGSystemQueueScriptLoad(4u);
        }
    }
    GFL_BGSystemSetBGEnabled(4u, TRUE);
    GFL_BGSystemSetBGEnabled(5u, TRUE); /* Native 400px widescreen headbar (/// INFO or /// MOVES)! */
    GFL_BGSystemSetBGEnabled(7u, FALSE);
    GFL_BGSystemMoveBG(TOP_BG_FRAME, BG_MOVE_SET_X, 0);
    GFL_BGSystemMoveBG(TOP_BG_FRAME, BG_MOVE_SET_Y, 0);
    GFL_BGSystemSetBGPriority(TOP_BG_FRAME, 1u);
    GFL_BGSystemSetBGEnabled(TOP_BG_FRAME, TRUE);
    GFL_BGSystemClearBG(TOP_BG_FRAME);

    GFL_BGSystemUploadStdPalette(TOP_BG_FRAME, kDexPanelPal, sizeof(kDexPanelPal), PANEL_PAL_SLOT * 32u);

    if (s_is_moves_tab) {
        hide_bottom_card_for_moves(info_main);
        GFL_BGSystemClearBG(BTM_BG_FRAME);
        GFL_BGSystemUploadStdPalette(BTM_BG_FRAME, kDexPanelPal, sizeof(kDexPanelPal), PANEL_PAL_SLOT * 32u);
    }

    PokedexDetailGraphic *graphic = PokedexDetailCommon_GetGraphic(common);
    if (graphic) {
        s_dex.clact_unit = PokedexDetailGraphic_GetCellActorUnit(graphic);
    }
    setup_icon_resources();

    s_dex.msg_species    = GFL_MessageSystemLoadData(FALSE, ARCID_SYSTEM_MESSAGE, BANK_SPECIES_NAMES, heap_id);
    s_dex.msg_moves      = GFL_MessageSystemLoadData(FALSE, ARCID_SYSTEM_MESSAGE, BANK_MOVE_NAMES,    heap_id);
    if (s_is_moves_tab) s_dex.msg_move_descs = GFL_MessageSystemLoadData(FALSE, ARCID_SYSTEM_MESSAGE, BANK_MOVE_DESCS, heap_id);
    s_dex.msg_abils      = GFL_MessageSystemLoadData(FALSE, ARCID_SYSTEM_MESSAGE, BANK_ABILITY_NAMES, heap_id);
    s_dex.msg_items      = GFL_MessageSystemLoadData(FALSE, ARCID_SYSTEM_MESSAGE, BANK_ITEM_NAMES,    heap_id);
    s_dex.arc_personal   = GFL_ArcSystemCreateFileHandle(ARCID_PERSONAL,   heap_id);
    s_dex.arc_learnsets  = GFL_ArcSystemCreateFileHandle(ARCID_LEARNSETS,  heap_id);
    s_dex.arc_evos       = GFL_ArcSystemCreateFileHandle(ARCID_EVOLUTIONS, heap_id);
    s_dex.arc_moves      = GFL_ArcSystemCreateFileHandle(ARC_WAZADATA,     heap_id);
    s_dex.arc_egg        = GFL_ArcSystemCreateFileHandle(ARC_EGG_MOVES,    heap_id);
    s_dex.arc_tml1       = GFL_ArcSystemCreateFileHandle(ARCID_ITEMGRA,    heap_id);
    s_dex.arc_mega       = GFL_ArcSystemCreateFileHandle(ARC_SCRIPT_MISC,  heap_id);

    if (s_dex.arc_tml1 && TML1_FILE_IDX < GFL_ArcToolGetDataMax(s_dex.arc_tml1)) {
        u32 tsz = GFL_ArcToolGetDataLength(s_dex.arc_tml1, TML1_FILE_IDX);
        if (tsz >= 8u) {
            u8 thdr[8];
            memset(thdr, 0, sizeof(thdr));
            GFL_ArcToolReadRange(s_dex.arc_tml1, TML1_FILE_IDX, 0u, 8u, thdr);
            if (thdr[0] == 'T' && thdr[1] == 'M' && thdr[2] == 'L' && thdr[3] == '1') {
                s_dex.tml1_file_sz = tsz;
                s_dex.tml1_entries = (u16)(thdr[4] | ((u16)thdr[5] << 8));
                s_dex.tml1_stride  = (u16)(thdr[6] | ((u16)thdr[7] << 8));
                if (s_tml1_cache_sz == 0u && tsz <= TML1_CACHE_CAP) {
                    GFL_ArcToolReadRange(s_dex.arc_tml1, TML1_FILE_IDX, 0u, tsz, s_tml1_cache);
                    s_tml1_cache_sz = tsz;
                }
            }
        }
    }

    if (s_dex.arc_mega && MEGA_TABLE_FILE_IDX < GFL_ArcToolGetDataMax(s_dex.arc_mega)) {
        u32 msz = GFL_ArcToolGetDataLength(s_dex.arc_mega, MEGA_TABLE_FILE_IDX);
        if (msz >= MEGA_TABLE_END_OFS) {
            u8 mhdr[4];
            memset(mhdr, 0, sizeof(mhdr));
            GFL_ArcToolReadRange(s_dex.arc_mega, MEGA_TABLE_FILE_IDX, 0u, 4u, mhdr);
            if (mhdr[0] == 'S' && mhdr[1] == 'C' && mhdr[2] == 'N' && mhdr[3] == '1') {
                s_dex.mega_file_sz = msz;
                if (!s_mega_cache_ready) {
                    GFL_ArcToolReadRange(s_dex.arc_mega, MEGA_TABLE_FILE_IDX, MEGA_TABLE_START_OFS,
                                         MEGA_CACHE_BYTES, s_mega_cache);
                    s_mega_cache_ready = 1u;
                }
            }
        }
    }

    if (blend_sub) {
        blend_sub->plane1 |= GX_BLEND_PLANEMASK_OBJ;
    }

    s_dex.active = 1u;
    sync_species_from_common(common);
    redraw_panels();
}

void bb2_dex_info_on_mon_change(PokedexInfo *info_main, PokedexDetailCommon *common,
                                CellActor **lang_actors, u32 lang_count) {
    clear_top_icons();
    if (!s_dex.active) return;

    hide_foreign_sprites(lang_actors, lang_count);
    if (s_is_moves_tab) {
        hide_bottom_card_for_moves(info_main);
    }
    sync_species_from_common(common);
    redraw_panels();
}

bool bb2_dex_info_touch(PokedexInfo *info_main, PokedexDetailCommon *common) {
    (void)info_main;
    (void)common;
    if (!s_dex.active || !s_is_moves_tab) return false;

    u32 tx = 0u, ty = 0u;
    if (!GFL_HIDGetTouchPressedPoint(&tx, &ty)) return false;

    if (ty >= SUBTAB_Y && ty < (SUBTAB_Y + SUBTAB_H)) {
        u8 new_tab = s_dex.move_subtab;
        if (tx >= SUBTAB_0_X && tx < (SUBTAB_0_X + SUBTAB_W))      new_tab = MOVES_SUB_LEVELUP;
        else if (tx >= SUBTAB_1_X && tx < (SUBTAB_1_X + SUBTAB_W)) new_tab = MOVES_SUB_TMHM;
        else if (tx >= SUBTAB_2_X && tx < (SUBTAB_2_X + SUBTAB_W)) new_tab = MOVES_SUB_EGG;
        else if (tx >= SUBTAB_3_X && tx < (SUBTAB_3_X + SUBTAB_W)) new_tab = MOVES_SUB_TUTOR;
        if (new_tab != s_dex.move_subtab) {
            s_dex.move_subtab = new_tab;
            s_dex.move_page   = 0u;
            s_dex.move_sel    = 0u;
            GFL_SoundSEPlay(SE_DEX_CLICK);
            redraw_panels();
            return true;
        }
        return false;
    }

    if (ty >= MLIST_ROW_Y0 && ty < (MLIST_ROW_Y0 + MOVES_ROWS_PER_PAGE * MLIST_ROW_H) && tx >= 8u && tx < 248u) {
        u32 row = (ty - MLIST_ROW_Y0) / MLIST_ROW_H;
        u32 start = (u32)s_dex.move_page * MOVES_ROWS_PER_PAGE;
        if (row < MOVES_ROWS_PER_PAGE && (start + row) < s_dex.active_cnt) {
            if (s_dex.move_sel != (u8)row) {
                s_dex.move_sel = (u8)row;
                GFL_SoundSEPlay(SE_DEX_CLICK);
                redraw_panels();
            }
            return true;
        }
        return false;
    }

    if (ty >= PAGER_Y && ty < (PAGER_Y + PAGER_H)) {
        u32 cnt = s_dex.active_cnt;
        u32 pages = (cnt == 0u) ? 1u : ((cnt + MOVES_ROWS_PER_PAGE - 1u) / MOVES_ROWS_PER_PAGE);
        if (pages <= 1u) return false;
        if (tx >= PAGER_PREV_X && tx < (PAGER_PREV_X + PAGER_PREV_W)) {
            s_dex.move_page = (s_dex.move_page == 0u) ? (u8)(pages - 1u) : (u8)(s_dex.move_page - 1u);
            s_dex.move_sel = 0u;
            GFL_SoundSEPlay(SE_DEX_CLICK);
            redraw_panels();
            return true;
        } else if (tx >= PAGER_NEXT_X && tx < (PAGER_NEXT_X + PAGER_NEXT_W)) {
            s_dex.move_page = (u8)(s_dex.move_page + 1u);
            if (s_dex.move_page >= pages) s_dex.move_page = 0u;
            s_dex.move_sel = 0u;
            GFL_SoundSEPlay(SE_DEX_CLICK);
            redraw_panels();
            return true;
        }
    }
    return false;
}

void bb2_dex_info_keys(PokedexInfo *info_main, PokedexDetailCommon *common,
                       CellActor **lang_actors, u32 lang_count,
                       void (*on_mon_change)(void *ctx), void *ctx) {
    if (!s_dex.active) return;

    u32 keys = GCTX_HIDGetPressedKeys();
    u32 rep  = GCTX_HIDGetTypedKeys();
    if (keys == 0u && rep == 0u) return;

    if (!s_is_moves_tab && s_dex.evo_modal) {
        u32 jcnt = s_dex.evo_jump_cnt;
        if (jcnt == 0u) {
            s_dex.evo_modal = 0u;
            s_nav_unlock_pending = 1u;
            redraw_panels();
            return;
        }
        if (keys & (PAD_BUTTON_Y | PAD_BUTTON_B)) {
            s_dex.evo_modal = 0u;
            s_nav_unlock_pending = 1u;
            GFL_SoundSEPlay(SE_DEX_CLICK);
            redraw_panels();
            return;
        }
        if (keys & PAD_BUTTON_A) {
            if (s_dex.evo_sel >= jcnt) s_dex.evo_sel = 0u;
            EvoRow target = s_dex.evo_jumps[s_dex.evo_sel];
            if ((target.flags & EVO_FLAG_SEEN) == 0u) {
                GFL_SoundSEPlay(SE_DEX_BEEP);
                return;
            }
            s_dex.evo_modal = 0u;
            s_nav_unlock_pending = 1u;
            jump_to_evo_target(info_main, common, lang_actors, lang_count, on_mon_change, ctx, &target);
            return;
        }
        if (rep & PAD_KEY_DOWN) {
            s_dex.evo_sel = (u8)((s_dex.evo_sel + 1u) >= jcnt ? 0u : (s_dex.evo_sel + 1u));
            GFL_SoundSEPlay(SE_DEX_CLICK);
            redraw_panels();
            return;
        }
        if (rep & PAD_KEY_UP) {
            s_dex.evo_sel = (u8)((s_dex.evo_sel == 0u) ? (jcnt - 1u) : (s_dex.evo_sel - 1u));
            GFL_SoundSEPlay(SE_DEX_CLICK);
            redraw_panels();
            return;
        }
        if (rep & (PAD_KEY_RIGHT | PAD_BUTTON_R)) {
            u32 n = (u32)s_dex.evo_sel + EVO_MODAL_ROWS;
            s_dex.evo_sel = (u8)((n >= jcnt) ? (jcnt - 1u) : n);
            GFL_SoundSEPlay(SE_DEX_CLICK);
            redraw_panels();
            return;
        }
        if (rep & (PAD_KEY_LEFT | PAD_BUTTON_L)) {
            s_dex.evo_sel = (u8)((s_dex.evo_sel >= EVO_MODAL_ROWS) ? (s_dex.evo_sel - EVO_MODAL_ROWS) : 0u);
            GFL_SoundSEPlay(SE_DEX_CLICK);
            redraw_panels();
            return;
        }
        return;
    }

    if (keys == 0u) return;

    if ((keys & PAD_BUTTON_START) && s_dex.form_cnt > 1u) {
        u8 next_form = s_dex.form;
        for (u32 step = 1u; step < s_dex.form_cnt; step++) {
            u8 cand = (u8)(((u32)s_dex.form + step) % s_dex.form_cnt);
            if (is_species_form_seen(s_dex.zukan, s_dex.species, cand, s_dex.heap_id)) {
                next_form = cand;
                break;
            }
        }
        if (next_form == s_dex.form) return;
        commit_displayed_form(s_dex.zukan, s_dex.species, next_form, s_dex.heap_id);
        s_dex.form          = next_form;
        s_form_species      = s_dex.species;
        s_form_override     = next_form;
        s_form_has_override = 1u;
        s_dex.evo_sel       = 0u;
        s_dex.evo_modal     = 0u;
        s_dex.evo_modal_top = 0u;
        s_dex.move_page     = 0u;
        s_dex.move_sel      = 0u;
        s_dex.cache_valid   = 0u;
        clear_top_icons();
        refresh_bottom_card(info_main, common, s_dex.species, s_dex.form);
        GFL_SoundSEPlay(SE_DEX_CLICK);
        redraw_panels();
        return;
    }

    if (!s_is_moves_tab) {
        if (keys & PAD_BUTTON_SELECT) {
            s_dex.info_page ^= 1u;
            GFL_SoundSEPlay(SE_DEX_CLICK);
            redraw_panels();
            return;
        }
        if ((keys & PAD_BUTTON_Y) && s_dex.evo_jump_cnt >= 2u) {
            s_dex.info_page = 0u;
            s_dex.evo_modal = 1u;
            s_dex.evo_modal_top = 0u;
            nav_set_modal_lock(TRUE);
            GFL_SoundSEPlay(SE_DEX_CLICK);
            redraw_panels();
            return;
        }
        if ((keys & PAD_BUTTON_A) && !s_dex.info_page && s_dex.evo_jump_cnt > 0u) {
            if (s_dex.evo_jump_cnt >= 2u) {
                s_dex.evo_modal = 1u;
                s_dex.evo_modal_top = 0u;
                nav_set_modal_lock(TRUE);
                GFL_SoundSEPlay(SE_DEX_CLICK);
                redraw_panels();
                return;
            }
            EvoRow target = s_dex.evo_jumps[0];
            if ((target.flags & EVO_FLAG_SEEN) == 0u) {
                GFL_SoundSEPlay(SE_DEX_BEEP);
                return;
            }
            jump_to_evo_target(info_main, common, lang_actors, lang_count, on_mon_change, ctx, &target);
            return;
        }
        return;
    }

    if (keys & (PAD_BUTTON_X | PAD_BUTTON_SELECT)) {
        s_dex.move_subtab = (u8)(s_dex.move_subtab + 1u);
        if (s_dex.move_subtab > MOVES_SUB_TUTOR) s_dex.move_subtab = MOVES_SUB_LEVELUP;
        s_dex.move_page = 0u;
        s_dex.move_sel  = 0u;
        GFL_SoundSEPlay(SE_DEX_CLICK);
        redraw_panels();
        return;
    }

    u32 cnt = s_dex.active_cnt;
    if (cnt == 0u) return;
    u32 pages = (cnt + MOVES_ROWS_PER_PAGE - 1u) / MOVES_ROWS_PER_PAGE;

    if (keys & PAD_BUTTON_A) {
        u32 abs_idx = (u32)s_dex.move_page * MOVES_ROWS_PER_PAGE + (u32)s_dex.move_sel + 1u;
        if (abs_idx >= cnt) abs_idx = 0u;
        s_dex.move_page = (u8)(abs_idx / MOVES_ROWS_PER_PAGE);
        s_dex.move_sel  = (u8)(abs_idx - (u32)s_dex.move_page * MOVES_ROWS_PER_PAGE);
        GFL_SoundSEPlay(SE_DEX_CLICK);
        redraw_panels();
        return;
    }
    if ((keys & PAD_BUTTON_Y) && pages > 1u) {
        s_dex.move_page = (u8)(s_dex.move_page + 1u);
        if (s_dex.move_page >= pages) s_dex.move_page = 0u;
        s_dex.move_sel = 0u;
        GFL_SoundSEPlay(SE_DEX_CLICK);
        redraw_panels();
        return;
    }
}

void bb2_dex_info_start_out(PokedexDetailBlend *blend_main, bool closing) {
    if (!s_dex.active || !s_is_moves_tab) return;

    /* The list uses MAIN sprites on the lower LCD. Only fade the whole OBJ
     * plane when leaving the screen, since tabs share it with the touchbar. */
    if (closing) {
        blend_main->plane1 |= GX_BLEND_PLANEMASK_OBJ;
    }
}

void bb2_dex_info_sync_icons(const PokedexDetailBlend *blend_main) {
    /* The touchbar shares MAIN OBJ but stays lit during tab changes. Apply
     * the page's exact RGB555 darkening only to the list's own palettes.
     * When closing the entire screen the hardware already fades OBJ. */
    if (!s_dex.active || s_dex.pltt_main == CLGRP_INVALID ||
        (blend_main->plane1 & GX_BLEND_PLANEMASK_OBJ)) return;
    int ev = blend_main->ev;
    if (ev == s_dex.icon_ev) return;
    s_dex.icon_ev = ev;
    u16 colors[3 * 16];
    int darkness = 16 - ev;
    for (u32 i = 0; i < 3 * 16; ++i) {
        u16 c = s_dex.icon_colors[i];
        int r = c & 31, g = (c >> 5) & 31, b = (c >> 10) & 31;
        r -= (r * darkness) >> 4;
        g -= (g * darkness) >> 4;
        b -= (b * darkness) >> 4;
        colors[i] = (u16)(r | (g << 5) | (b << 10));
    }
    GX_LoadOBJPltt(colors, CellActorSystem_GetPlttVramAddr(s_dex.pltt_main, FALSE), sizeof(colors));
}

void bb2_dex_info_end(PokedexDetailBlend *blend_sub) {
    s_touchbar           = NULL;
    s_nav_modal_locked   = 0u;
    s_nav_unlock_pending = 0u;
    release_all_icon_resources();

    if (s_dex.top_ready && s_dex.win_top) {
        BmpWindow_Free(s_dex.win_top);
        s_dex.win_top = NULL;
        s_dex.top_ready = 0u;
    }
    if (s_dex.btm_ready && s_dex.win_btm) {
        BmpWindow_Free(s_dex.win_btm);
        s_dex.win_btm = NULL;
        s_dex.btm_ready = 0u;
    }

    if (s_dex.active) {
        if (s_dex.msg_species)    GFL_MessageDataFree(s_dex.msg_species);
        if (s_dex.msg_moves)      GFL_MessageDataFree(s_dex.msg_moves);
        if (s_dex.msg_move_descs) GFL_MessageDataFree(s_dex.msg_move_descs);
        if (s_dex.msg_abils)      GFL_MessageDataFree(s_dex.msg_abils);
        if (s_dex.msg_items)      GFL_MessageDataFree(s_dex.msg_items);
        if (s_dex.arc_personal)   GFL_ArcToolFree(s_dex.arc_personal);
        if (s_dex.arc_learnsets)  GFL_ArcToolFree(s_dex.arc_learnsets);
        if (s_dex.arc_evos)       GFL_ArcToolFree(s_dex.arc_evos);
        if (s_dex.arc_moves)      GFL_ArcToolFree(s_dex.arc_moves);
        if (s_dex.arc_egg)        GFL_ArcToolFree(s_dex.arc_egg);
        if (s_dex.arc_tml1)       GFL_ArcToolFree(s_dex.arc_tml1);
        if (s_dex.arc_mega)       GFL_ArcToolFree(s_dex.arc_mega);

        GFL_BGSystemClearBG(TOP_BG_FRAME);
        GFL_BGSystemQueueScriptLoad(TOP_BG_FRAME);
        if (s_is_moves_tab) {
            GFL_BGSystemClearBG(BTM_BG_FRAME);
            GFL_BGSystemQueueScriptLoad(BTM_BG_FRAME);
            GFL_BGSystemMoveBG(BTM_BG_FRAME, BG_MOVE_SET_X, 0);
            GFL_BGSystemMoveBG(BTM_BG_FRAME, BG_MOVE_SET_Y, 0);
            GFL_BGSystemSetBGEnabled(0u, TRUE);
            GFL_BGSystemSetBGEnabled(2u, TRUE);
            GFL_BGSystemSetBGEnabled(3u, TRUE);
        }
        GFL_BGSystemSetBGEnabled(4u, TRUE);
        GFL_BGSystemSetBGEnabled(5u, TRUE);
        GFL_BGSystemSetBGEnabled(7u, TRUE);

        memset(&s_dex, 0, sizeof(s_dex));
        init_icon_handles();
    }

    if (blend_sub) {
        blend_sub->plane1 &= ~GX_BLEND_PLANEMASK_OBJ;
    }
}
